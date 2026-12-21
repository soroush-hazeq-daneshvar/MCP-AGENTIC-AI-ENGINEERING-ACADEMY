# Architecture 04 — Deployment Topologies

> Season 04 architecture reference · Spec revision: **`2026-07-28`** · SDK: Python `mcp` **2.4.0** (deploy/ASGI documentation verified 2026-12-21) · Platform docs: kubernetes.io, docs.gitlab.com/ee/ci
> Companion lessons: 04-09 (packaging, containers, systemd), 04-10 (Kubernetes), 04-11 (CI/CD). The season project deploys through all three topologies.

---

## 1. Three topologies, one service

The same MCP server — the Secure Remote Monitoring MCP — ships in three shapes, and the choice between them is a *security* decision before it is a scaling decision:

| | **A — local stdio** | **B — host-local HTTP** | **C — cluster (Kubernetes)** |
|---|---|---|---|
| Transport | stdio (subprocess pipes) | Streamable HTTP on localhost/LAN | Streamable HTTP behind ingress |
| Authorization | **None (by spec):** STDIO **SHOULD NOT** follow the authorization spec — credentials come from the environment | OAuth 2.1 resource server (full stack) | OAuth 2.1 resource server (full stack) |
| Boundary | the process that launched the server | the host + the Host/Origin allowlist | the namespace + NetworkPolicies + the auth stack |
| Secrets | environment variables | systemd `EnvironmentFile=` / credentials | Kubernetes Secrets → env |
| Who is it for | one operator, one machine, tools that touch local state | a small team, one box, on-call access | the real service: many clients, HA, scaling |

The spec rule that shapes topology A, quoted exactly: implementations using an STDIO transport **SHOULD NOT** follow the authorization specification, and instead retrieve credentials from the environment. The SDK's authorization page is blunter: a pipe has no `Authorization` header, so `token_verifier` is never consulted there — *a stdio server's security boundary is the process that launched it.* That is why the season's hardened server is the HTTP one, and why the stdio variant (kept for local tooling) gets its hardening from process-level controls instead.

---

## 2. Topology A — local stdio

```text
┌────────────────────────────── host ─────────────────────────────┐
│  operator shell / agent host                                     │
│      │  spawns subprocess, env: API keys, paths, DB URL         │
│      ▼                                                            │
│  ┌──────────────────┐    stdin (JSON-RPC)   ┌─────────────────┐ │
│  │   MCP client     │ ────────────────────▶ │  MCP server     │ │
│  │   (host app)     │ ◀──────────────────── │  (stdio)        │ │
│  └──────────────────┘    stdout (JSON-RPC)  └────────┬────────┘ │
│                            stderr = logs            │           │
│                                                   local FS /   │
│                                                   subprocesses │
└──────────────────────────────────────────────────────────────────┘
   security boundary = the launching process; credentials = env
```

```mermaid
flowchart LR
    HOST["operator shell / agent host"] -->|"spawn + env credentials"| SRV["MCP server (stdio)"]
    CLI["MCP client (host app)"] <-->|"JSON-RPC over stdin/stdout<br/>stderr = logs"| SRV
    SRV --> FS["local filesystem / subprocesses"]
```

**What is true here:** one client, launched by a trusted parent; logging goes to stderr (the deprecated-features registry's own migration guidance for logging: log to stderr for stdio transports); no network exposure, no Origin, no Host, no tokens.

**What still matters (the S03 `linux-ops-mcp` discipline):** argv-only subprocess execution, path containment, output caps, and cancellation — the catalog's T15/T16/T20 threats do not care that there is no network. Environment variables are the credential channel: they must be injected at spawn time by the parent (never baked into images or dotfiles), and the server must never echo them back.

**When to choose it:** a server that exists to operate on the host it runs on. Not a deployment target for anything multi-user — there is no authentication to add later; the boundary is the process.

---

## 3. Topology B — host-local HTTP with systemd

The single-box production posture: the server runs as a system service behind systemd, optionally behind a TLS-terminating proxy.

```text
                ┌─────────────────────── host ───────────────────────────────┐
   client       │  ┌─────────┐  :443 TLS   ┌──────────┐  :8000 plain HTTP   │
   (HTTP) ──────┼─▶│  proxy  │────────────▶│ uvicorn  │  Starlette app:     │
                │  │ (Caddy/ │   X-Forwarded│ (1+ proc)│   /mcp              │
                │  │  nginx) │   -Proto/-For└──────────┘   /.well-known/     │
                │  └─────────┘                │             oauth-protected- │
                │                             │             resource/mcp    │
                │  systemd: unit file,        ▼             /health (custom  │
                │  hardening options,   sqlite / PG                        │  route, never auth)
                │  EnvironmentFile                                     │
                └───────────────────────────────────────────────────────────┘
```

```mermaid
flowchart LR
    C["client"] -->|"HTTPS :443"| P["TLS-terminating proxy"]
    P -->|"HTTP :8000 · X-Forwarded-For/-Proto"| U["uvicorn (systemd service)"]
    U --> APP["Starlette app<br/>/mcp · PRM well-known · /health"]
    APP --> DB[("sqlite / PostgreSQL")]
    SYSD["systemd unit<br/>hardening + EnvironmentFile"] -.->|"supervises"| U
```

**The pieces the SDK documentation fixes:**

- **The Host allowlist is the go-live gate.** Out of the box the app answers only requests addressed to localhost; deployed behind a real hostname it rejects *every* request with `421 Misdirected Request` until `transport_security=TransportSecuritySettings(allowed_hosts=[...], allowed_origins=[...])` allowlists what you actually serve. `allowed_hosts` entries match exactly apart from case; `"mcp.example.com:*"` matches any port. Behind a reverse proxy that already controls the `Host` header, `validate_host=False` is legitimate — but `validate_origin=False` switches off a check the spec requires, so you must then do it yourself.
- **Proxy headers.** If TLS ends at the proxy, run uvicorn with `--proxy-headers --forwarded-allow-ips='<proxy address>'`, or redirects point at `http://` and the Python client refuses the downgrade. `FORWARDED_ALLOW_IPS='*'` trusts every hop — only correct when nothing but the proxy can reach uvicorn.
- **Custom routes.** `@mcp.custom_route("/health", methods=["GET"])` is the health-check answer — and custom routes are **never authenticated**, even when the rest of the server is. Right for a liveness probe, wrong for anything private.
- **Workers.** There is no `workers=` on the server object; multi-process is the ASGI app handed to `uvicorn --workers N` or your process manager. On the `2026-07-28` protocol there is no session, so any worker serves any request (§5's statelessness payoff still applies to a single host).

**The systemd layer (04-09's territory):** the unit supervises the service and enforces the process-level defense-in-depth the SDK does not ship — `NoNewPrivileges`, `PrivateTmp`, `ProtectSystem=strict` with `ReadWritePaths=` limited to the data directory, `ProtectHome`, `DynamicUser`, `CapabilityBoundingSet=` (empty), `RestrictAddressFamilies=`, `IPAddressDeny=any` plus `IPAddressAllow=` for the proxy and the database, `SystemCallFilter=@system-service`, `MemoryDenyWriteExecute`, `Restart=on-failure` with sane limits. The directory layout is one read-only app tree, one writable data tree, and one secrets channel (`EnvironmentFile=` or systemd credentials), which is the whole secrets story for this topology.

---

## 4. Topology C — the cluster (Kubernetes)

```text
                     ┌─────────── ingress (TLS terminates) ───────────┐
                     │  Host: mcp.example.com → Service :8000          │
                     └───────────────────────┬─────────────────────────┘
                                             │
              ┌──────────────────────────────┴──────────────────────────────┐
              │  Deployment: secure-monitoring-mcp  (HPA: 3→10 replicas)    │
              │  ┌────────────┐ ┌────────────┐ ┌────────────┐               │
              │  │  pod       │ │  pod       │ │  pod       │               │
              │  │ uvicorn    │ │ uvicorn    │ │ uvicorn    │               │
              │  │ + /health  │ │ + /health  │ │ + /health  │               │
              │  │ probes     │ │ probes     │ │ probes     │               │
              │  │ SA: mcp-sa │ │            │ │            │               │
              │  └─────┬──────┘ └─────┬──────┘ └─────┬──────┘               │
              │        │   NetworkPolicy: default-deny; allow ingress + DB   │
              │        ▼                ▼             ▼                      │
              │  Secret (token-signing keys, requestState keys, DB DSN)      │
              │  ConfigMap (allowlists, policy config)                       │
              │        │                                                    │
              │        ▼                                                    │
              │  PostgreSQL (or sqlite-vol for the lab)                      │
              └──────────────────────────────────────────────────────────────┘
```

```mermaid
flowchart TB
    ING["ingress (TLS)"] --> SVC["Service"]
    SVC --> P1["pod: uvicorn + /health"]
    SVC --> P2["pod: uvicorn + /health"]
    SVC --> P3["pod: uvicorn + /health"]
    HPA["HPA: 3→10 replicas"] -.->|"scales"| SVC
    NP["NetworkPolicy: default-deny<br/>allow ingress + DB egress only"] --- P1
    SEC["Secret: signing keys · requestState keys · DB DSN"] --> P1
    CM["ConfigMap: allowlists · policy"] --> P1
    P1 --> DB[("PostgreSQL")]
```

**The statelessness payoff.** This is the part that is genuinely MCP-specific. On the `2026-07-28` protocol a modern request is one self-contained POST: no `initialize` handshake, no `Mcp-Session-Id`, nothing for a second request to come back to. Any replica serves any request — no sticky sessions, no session replication, no `stateless_http` knob (that flag is legacy-leg-only; the modern path routes and answers before it is ever read). The load balancer is dumb, and that is the reward for the protocol work of Season 02.

**What statelessness does *not* buy you (the two seams, straight from the SDK's deploy documentation):**

1. **`requestState` across replicas.** A multi-round-trip tool (the season project's approval gate!) mints a sealed `requestState` token. The default key is `os.urandom(32)` *per process* — four pods, four keys. The retry lands on a sibling pod and fails with `-32602` "Invalid or expired requestState". The fix has two halves: `RequestStateSecurity(keys=[...])` with the same ≥32-byte secret on every instance (keys[0] seals, every key unseals — the rotation ring) **and** the same server name on every instance (the name is the token's audience claim; name the pods apart for observability *and* set an explicit shared `audience=`). Same keys, same name.
2. **Change notifications across replicas.** A `subscriptions/listen` stream is one long-lived response pinned to one replica for its life; publishes from other replicas must reach it. The `SubscriptionBus` is a two-method protocol (`publish`/`subscribe`) the SDK does not implement across processes — you implement it over your existing pub/sub (Redis, NATS). Streams are not resumable; losing a replica drops its streams and clients re-listen.

**The Kubernetes-specific controls (04-10):**

| Concern | Control |
|---|---|
| Liveness/readiness | probes on `/health` — the custom route that is never authenticated; readiness gates Service membership, liveness restarts the pod |
| Scaling | HPA on CPU/memory (or a custom per-request metric); the stateless protocol means scale-out is a non-event |
| Network | NetworkPolicy: default-deny ingress and egress; allow ingress only from the ingress controller, egress only to the DB — the SSRF backstop at L1 |
| Identity | a dedicated ServiceAccount with no extra permissions; no `default` SA, no RBAC grants it doesn't use |
| Secrets | Kubernetes Secrets → env (or mounted files); `requestState`/sealing keys are cluster-wide shared values — they are the *anti-pattern* for per-pod secrets, deliberately |
| Images | read-only root filesystem, dropped capabilities, a non-root user — the container-level twin of the systemd hardening |

**Lab and project basis:** kind (Kubernetes-in-Docker) on the same 8–16 GB laptop; the manifests are validated client-side (schema/dry-run) in CI and smoke-deployed to kind. No cloud cluster is required by any lab.

---

## 5. The proxy/ASGI path

All HTTP topologies share one internal shape: `streamable_http_app()` returns a **Starlette application** — one `/mcp` route plus a lifespan that starts the session manager — which any ASGI host (uvicorn, gunicorn, FastAPI) can serve. When the MCP server is one piece of a larger app, it goes inside a `Mount`, and **the host app's lifespan must enter `mcp.session_manager.run()`** — a mounted sub-application's lifespan never runs, and the first request fails with `RuntimeError: Task group is not initialized` if you forget. Two more rules from the ASGI documentation: `Mount("/")` matches every path, so your own routes go before it; and browser clients need CORS on the host app — `allow_headers` for the `Mcp-*` request headers (the half everyone forgets) and an origin allowlist that mirrors `allowed_origins`.

One proxy detail with MCP teeth: SSE responses want `X-Accel-Buffering: no` — the server **SHOULD** include it so reverse proxies do not buffer progress notifications into latency. Your nginx/ingress configuration must not defeat it.

---

## 6. Secrets flow, per topology

| Secret | A — stdio | B — host-local | C — cluster |
|---|---|---|---|
| Upstream API keys / DB DSN | environment at spawn | `EnvironmentFile=` / systemd credentials (mode 600, root-owned) | Secret → env |
| Token verification keys (JWKS) | n/a (no auth) | fetched from the AS at startup; cache per HTTP headers | same, via egress-allowed route |
| `requestState` / handle sealing keys | single process default is fine | one shared value across workers (`keys=[...]` + same name) | one shared Secret value across all replicas |
| CI credentials | — | deploy key / GitLab runner to the host | deploy token to the cluster |
| Where they never live | images, dotfiles, logs, tool results, git — in every topology | | |

The one cluster-specific inversion worth stating twice: per-pod secrets are the norm, but **sealing keys must be fleet-shared** — per-pod keys are exactly the T19/T20 failure mode the SDK documents as `-32602` "Invalid or expired requestState".

---

## 7. The CI pipeline

The pipeline that carries the service from commit to cluster (04-11; GitLab CI is the reference runner — `stages:` in `.gitlab-ci.yml` map one-to-one to the diagram):

```text
 commit ──▶ lint ──▶ test ──▶ build ──▶ scan ──▶ deploy ──▶ (staging: kind) ──▶ release
            │        │        │        │        │
            ruff,    unit +   image    image    kubectl apply (dry-run),
            schema   integra- build    vulner-  GitLab environment rollout
            checks,  tion +   (multi-  ability  + kind smoke + probes green
            md lint  SECURITY stage    + dep   + the project's security
                     tests    cache)   scan     tests re-run against the
                     (injec-  keys                deployed endpoint
                     tion,SSRF,
                     forged
                     tokens)
```

```mermaid
flowchart LR
    C(["commit"]) --> L["stage: lint<br/>ruff · schema/markdown checks"]
    L --> T["stage: test<br/>pytest: unit + integration + SECURITY tests"]
    T --> B["stage: build<br/>container image, cached layers"]
    B --> S["stage: scan<br/>image vulnerability + dependency scan<br/>+ manifest validation (schema / dry-run)"]
    S --> D["stage: deploy<br/>apply to kind staging · smoke test<br/>· security tests against the live endpoint"]
    D --> R(["release gate"])
```

Two properties make this an MCP pipeline rather than a generic one: the **security tests are first-class pipeline citizens** — the project's injection/SSRF/forged-token/scope-bypass suite runs in `test` and again in `deploy` against the running endpoint — and the **manifests validate before rollout** (client-side schema validation and a dry-run apply), because a broken NetworkPolicy or a missing probe is a security regression, not a cosmetic one.

---

## 8. Choosing, and moving between them

- **Start at A** when the server's job is the machine it runs on. Accept that there is no authentication layer to grow into.
- **Graduate to B** when a second consumer appears or the box needs to be on-call reachable. The auth stack, the audit trail, and the Host allowlist all become real here — and systemd gives you process containment for free.
- **Graduate to C** for HA, scale-out, or when the MCP service joins the rest of the estate's delivery machinery. The protocol is already stateless; you are paying for the two seams (`requestState` keys, subscription bus) and getting dumb load balancing in return.
- The direction of travel is one-way in practice: A→B is a rewrite of the entry point (env → tokens); B→C is packaging. The season project does all three on purpose — the same tools, three threat models.

---

*SDK claims above are from the Python SDK's `run/deploy`, `run/asgi`, and `run/authorization` documentation (verified 2026-12-21 against the repository snapshot); the `2026-07-28` statelessness and cancellation rules from the Streamable HTTP page; the stdio credentials rule from the Authorization overview. Platform behavior (systemd directives, Kubernetes objects, GitLab CI stages) is cited at documentation-root level in [`../references/official-sources.md`](../references/official-sources.md) — the lessons and the project's manifests carry the working specifics.*
