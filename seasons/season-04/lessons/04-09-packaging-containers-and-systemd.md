# Chapter 04-09: Packaging — Containers and systemd

```
Chapter:      04-09
Title:        Packaging — Containers and systemd — the Fleet Becomes an Artifact
Est. time:    5–7 hours
Prerequisites: Season 03 (the fleet: monitoring-mcp, linux-ops-mcp, fleet-client; logsearch-lab), Season 04 chapters 04-01..04-08 (the envelope 04-07; the governor layer 04-08)
Lesson file:  seasons/season-04/lessons/04-09-packaging-containers-and-systemd.md
Exercises:    seasons/season-04/exercises/exercise-04-09.md
Quiz:         assessments/season-04/quizzes/quiz-04-09.md
SDK pin:      Python mcp 2.4.0 (PyPI) — `uv add "mcp[cli]"`; Python 3.12, pydantic v2; uv for builds; Docker or Podman; systemd on Linux
Spec revision: 2026-07-28 (primary; 2025-11-25 interop)
```

## 1. Chapter Introduction

Everything so far in Season 04 has been *behavior*: sandboxing, audit,
limits. This chapter is *artifact*: turning the Season 03 fleet into
things you can deploy, roll back, and hand to a platform — container
images for the deployable servers, systemd units for the host-local
one, and an Ansible role to keep a small fleet of either consistent.

The SDK has an unusually honest position here, and it shapes the whole
chapter: "An `MCPServer` is a protocol implementation, not an
application server... **No `workers=`. No health-check route. No
production settings object.** ... Multi-process is
`streamable_http_app()` handed to whatever you already deploy ASGI
with" (`docs_run_deploy.md`). The SDK's contribution to deployment is
one method — `streamable_http_app()` returns a Starlette app — and one
security gate, the Host allowlist. Everything else is the packaging you
have done for fifteen years. So this chapter moves fast on the
container mechanics and spends its time on the MCP-specific decisions:

- the **ASGI entrypoint** (`app.py`) that owns `/health`, the Host
  allowlist, and the 04-08 middleware;
- **what goes in the image** — code, a read-only data DB, and nothing
  else; secrets are *never* in layers, and we prove where they leak;
- the **systemd unit as the 04-07 envelope, written down** —
  `ProtectSystem=strict`, `NoNewPrivileges`, `PrivateTmp`,
  `RestrictAddressFamilies`, `IPAddressDeny` — each knob mapped to a
  tool behavior;
- the **logsearch payoff**: Season 03's Rust lab was built to end as a
  single static binary, and a `scratch`/distroless image is the
  two-line Dockerfile that proves why that mattered;
- **tag hygiene** — the naming contract 04-11's pipeline will enforce.

Podman/Docker parity is assumed at the CLI level (you run both); the
chapter flags the two places where the difference is real (rootless
UID mapping, healthcheck execution).

> **Doc sources for this chapter** (local corpus, downloaded 2026-12-21):
> `mcp-sdks/py/docs_run_deploy.md` (Host allowlist, proxy headers,
> workers, "what the SDK does not give you"), `mcp-sdks/py/docs_run_
> asgi.md` (`streamable_http_app()`, custom routes — "never
> authenticated"), `mcp-sdks/py/docs_run_index.md` (transport options
> belong to `run()`/the app, not `MCPServer(...)`),
> `mcp-sdks/py/docs_handlers_logging.md` (stderr logging — the
> container's log stream). Signatures verified against the installed
> `mcp` 2.4.0 package (`streamable_http_app(...)`,
> `TransportSecuritySettings` in `mcp.server.transport_security`).

## 2. Learning Objectives

After completing this chapter you can:

1. Write the **ASGI entrypoint** for monitoring-mcp: build the server,
   register `@server.custom_route("/health", methods=["GET"])`, pass
   `transport_security=TransportSecuritySettings(allowed_hosts=...)`
   into `streamable_http_app()`, and hand the app to uvicorn — and
   explain why the health route is deliberately unauthenticated.
2. Build a **multi-stage image** for the Python fleet with uv: a
   builder stage that resolves and compiles dependencies, a minimal
   runtime stage with a non-root `USER`, a baked read-only data DB,
   and a `HEALTHCHECK` that hits `/health`.
3. Explain **why secrets never enter image layers** — `docker
   history`/`docker inspect` as the proof — and use the two safe
   channels instead: runtime env injection (`--env-file`, k8s Secrets
   in 04-10) and root-owned `EnvironmentFile=` for systemd.
4. Write the **hardened systemd unit** for host-local linux-ops-mcp and
   map every sandboxing directive to the 04-07 control it enforces
   (`ProtectSystem=strict` → filesystem envelope;
   `NoNewPrivileges` → the setuid gate; `IPAddressDeny=any` +
   `IPAddressAllow=localhost` → the egress allowlist; `SystemCallFilter`
   → the seccomp rung).
5. Package the **logsearch binary** as a scratch/distroless image and
   articulate the operational payoff of a static artifact (no base
   image CVE feed, no package manager, `USER` + one `COPY`).
6. Write an **idempotent Ansible role** for the fleet's host-local
   servers — user, directories, unit template, `systemd_daemon`-reload,
   handler-triggered restart — with check-mode cleanliness.
7. Apply **image/tag hygiene**: registry path + semver + git SHA,
   no `:latest` in deployment manifests, digest pinning for third
   -party bases, `.dockerignore` as attack-surface reduction.
8. Run the same images under **Docker and Podman** and name the two
   behavioral differences that matter (rootless UID mapping;
   healthcheck execution model).

## 3. Prerequisites

- **Season 03**: the three fleet projects build and pass tests; the
  logsearch-mcp binary builds with `cargo build --release`.
- **Season 04**: 04-07 (the envelope — the unit file is its written
  form), 04-08 (middleware — the entrypoint wires it).
- Tooling on your workstation: Docker **or** Podman (either works for
  every lab), `uv`, Ansible 2.16+. The systemd lab needs a Linux box or
  container (`docker run --rm -it -v "$PWD:/app" ubuntu:24.04 bash`);
  macOS note: systemd does not run on darwin — the exercise documents
  the container path.
- No cluster yet — that is 04-10. No paid registries: the labs use a
  local registry (`registry:2` container) or `localhost/` names.

## 4. Theory: Detailed Explanation

### 4.1 The SDK's deployment surface, exactly

Three facts from `docs_run_deploy.md` define the seam this chapter
builds on:

1. **`streamable_http_app()` is the deployment artifact.** It returns
   a Starlette app with the `/mcp` route and a lifespan that starts
   `mcp.session_manager`. Any ASGI host can run it: uvicorn, gunicorn,
   your platform. The constructor takes the same keyword arguments as
   `run(transport="streamable-http", ...)` minus `port` — including
   `transport_security=` (verified in the installed package:
   `streamable_http_app(*, streamable_http_path="/mcp", ...,
   transport_security: TransportSecuritySettings | None = None,
   host="127.0.0.1")`).
2. **The Host allowlist is the go-live gate.** With no
   `transport_security=`, the app "switches on DNS-rebinding protection
   and accepts a request only if its `Host` header is
   `127.0.0.1:<port>`, `localhost:<port>`, or `[::1]:<port>`" — deployed
   behind a real hostname, "that same default rejects **every
   request**" with `421 Misdirected Request` (bad Host) or `403
   Forbidden` (bad Origin). Behind a reverse proxy that owns the
   `Host` header, `validate_host=False` is the documented switch;
   `Origin` is still checked, and the spec requires servers to
   validate it.
3. **There is no health route on purpose.** "`@mcp.custom_route
   ("/health", methods=["GET"])` is the whole answer, and it is never
   authenticated even when the rest of the server is. That is right
   for a liveness probe, wrong for anything private." Custom routes
   are the documented home for "a health check, an OAuth callback" —
   and the warning is part of the contract: put nothing private
   behind one.

One more seam from `docs_run_deploy.md` that bites everyone once:
behind a TLS-terminating proxy, uvicorn needs `--proxy-headers
--forwarded-allow-ips='<proxy>'` or its redirects point at `http://`
and the Python client refuses the downgrade. In the container, the
entrypoint hard-codes the right flags for the 04-10 topology.

### 4.2 The image: what an MCP server actually needs

Run the dependency argument from the tool list, exactly like 04-07's
envelope derivation. monitoring-mcp needs: the Python interpreter, the
installed dependencies (mcp, pydantic, anyio), its own package, the
seeded `metrics.db` (read-only — every tool carries
`read_only_hint=True`), and a port. It does **not** need: a shell user
with a password, a package manager at runtime, build toolchain, or
write access to its own filesystem.

That derivation produces the multi-stage shape:

```text
stage 1 (builder):  python:3.12-slim + uv → resolve+build .venv
stage 2 (runtime): python:3.12-slim + .venv + src + sample_data
                   USER mcp (uid 10001), WORKDIR /app
                   HEALTHCHECK → GET /health
```

Two MCP-specific choices inside that shape:

- **Bake the read-only DB.** The S03 server resolves its DB path as
  arg > `MONITORING_DB_PATH` env > project default
  (`resolve_db_path`). Baking `sample_data/metrics.db` into the image
  and pointing `MONITORING_DB_PATH` at it makes the image
  self-contained, and because every tool is read-only, the DB is
  genuinely immutable data. Writes (04-08's `acknowledge_breach`)
  would move the DB to a volume — the exercise makes that change.
- **Logs are stderr; the container is the collector.** The verified
  logging model: "log output goes to `sys.stderr` by default"
  (`docs_handlers_logging.md`), and `log_level=None` lets the
  entrypoint own logging (04-12's JSON formatter). No log files in the
  image, no logrotate sidecar: `docker logs`/`journald` is the sink.

### 4.3 Secrets: the layer rule

An image layer is a tarball in a public-ish registry; anything in it
is effectively published. The three leak channels, in order of how
often they burn people:

1. `ENV SECRET=...` in the Dockerfile — visible in `docker inspect`
   and in the image config, forever.
2. `ARG SECRET` + `RUN` that uses it — the *value* is not in the final
   config, but it **is** in the build cache and in the history of the
   layer that consumed it (`docker history --no-trunc`).
3. `COPY .env .` — the .env travels with the image.

The rule: **build args may select *what* to build (a version, a
feature flag), never carry *credentials*.** Runtime channels only:

```text
container:   docker run --env-file /run/secrets/monitoring.env ...
systemd:     EnvironmentFile=/etc/mcp-monitor/monitoring.env   (root:root 0600)
k8s (04-10): Secret → env, or projected volume
```

And the STDIO-credentials rule from the spec corpus applies to the
*host* side: STDIO servers "retrieve credentials from the environment"
(`spec_auth_index.mdx`) — which is exactly why the unit file's
`EnvironmentFile=` is root-owned 0600: the environment of a stdio
server *is* its credential store.

### 4.4 The systemd unit as the written envelope

For host-local linux-ops-mcp (fleet-client talks to it on
`127.0.0.1:8100`), the unit file is where 04-07 stops being slides:

| Directive | 04-07 control it enforces |
|---|---|
| `User=mcp-ops` / `Group=mcp-ops` | The identity theorem |
| `NoNewPrivileges=true` | The setuid gate (`PR_SET_NO_NEW_PRIVS`) |
| `ProtectSystem=strict` | Filesystem envelope: the whole /usr,/boot,/etc is read-only |
| `ReadWritePaths=/srv/linux-ops/data` | The one writable path, if any |
| `ProtectHome=true` | No user homes in reach |
| `PrivateTmp=true` | Private /tmp — no cross-service temp sniffing |
| `RestrictAddressFamilies=AF_INET AF_INET6` | No UNIX/packet sockets |
| `IPAddressDeny=any` + `IPAddressAllow=localhost` | The egress allowlist, kernel-side |
| `SystemCallFilter=@system-service` | The seccomp rung (mention: tighten per-unit only with tests) |
| `CapabilityBoundingSet=` (empty) | cap_drop ALL, host flavor |
| `MemoryDenyWriteExecute=true` | W^X for a process that never JITs |

`Type=simple` is correct for the streamable-http transport — the
process is the service; readiness is the `/health` route (or a
`Type=notify` integration, out of scope). `Restart=on-failure` with
`RestartSec` gives the crash-restart posture; `OOMScoreAdjust` and
resource ceilings belong to the platform when containerized.

### 4.5 The logsearch payoff: single static binary

Season 03's logsearch-lab was a deliberate contrast to the Python
fleet: one Rust binary, no interpreter, no dependency tree. The
packaging payoff arrives now. A `cargo build --release --target
x86_64-unknown-linux-musl` produces a static binary, and the image
is:

```dockerfile
FROM scratch
COPY --from=build /out/logsearch-mcp /usr/local/bin/logsearch-mcp
USER 10001:10001
ENTRYPOINT ["/usr/local/bin/logsearch-mcp"]
```

No base image means: no base-image CVE feed to track, no `apt`
upgrade chore, no shell for an attacker who lands inside, and an
image measured in megabytes. The same argument, weaker, is the
TypeScript fleet's `node:22-alpine` runtime stage (the interpreter
stays, the build tooling leaves). This is why the academy built the
same server three ways: the deployment story is part of the SDK
comparison.

### 4.6 Tag hygiene and the promotion contract

Tags are a *naming contract* between this chapter and 04-11's
pipeline:

```text
registry.example.com/mcp-academy/monitoring-mcp:0.2.1          semver, by hand on release
registry.example.com/mcp-academy/monitoring-mcp:0.2.1-3f8c2d0  semver + git SHA (CI-built)
registry.example.com/mcp-academy/monitoring-mcp@sha256:abc…    digest — the immutable form
```

Rules: CI builds the SHA tag; a release promotes (re-tags or
re-builds) to the semver; deployment manifests reference **digests or
SHA tags, never `:latest`** — `:latest` is a race between the cluster
and the registry. Third-party bases are pinned by digest in the
Dockerfile (`FROM python:3.12-slim@sha256:…`), which turns base-image
drift into a deliberate, reviewed change. 04-11's scanner gates the
tag; 04-10's rollback is "deploy the previous SHA tag".

## 5. Fundamental Concepts

| Concept | Definition | Where it lives |
|---|---|---|
| ASGI entrypoint | `app.py`: server + `/health` + `transport_security` + middleware | repo root |
| `streamable_http_app()` | SDK method returning the deployable Starlette app | SDK (verified signature) |
| Host allowlist | `TransportSecuritySettings(allowed_hosts=…)`; the 421/403 gate | entrypoint |
| Custom route | `@server.custom_route(path, methods=[...])`; never authenticated | entrypoint |
| Multi-stage build | Builder (toolchain) → runtime (interpreter + venv only) | Dockerfile |
| Non-root USER | Numeric UID in the image; matches k8s `runAsNonRoot` (04-10) | Dockerfile |
| Layer rule | Secrets never in layers; runtime injection only | build + deploy |
| HEALTHCHECK | Container-level probe against `/health` | Dockerfile |
| Unit hardening | ProtectSystem/NoNewPrivileges/IPAddressDeny/… | systemd unit |
| EnvironmentFile | Root-owned 0600 env file for the unit's credentials | host |
| Static binary | logsearch's musl build → scratch image | Rust lab |
| Tag contract | semver + SHA tags; digests in manifests; no `:latest` | registry + CI |

## 6. Technical Architecture

The fleet's target packaging topology after this chapter:

```text
workstation / CI (04-11)
   │ builds + pushes
   ▼
registry.example.com/mcp-academy/
   ├── monitoring-mcp:0.2.1-3f8c2d0     (Python, multi-stage, uv)
   ├── linux-ops-mcp:0.2.0-9a1b2c3     (Python, same shape)
   └── logsearch-mcp:0.1.0-5d4e6f7     (scratch, static binary)
                 │
   ┌─────────────┴───────────────────────────────────┐
   ▼ container hosts / k8s (04-10)                   ▼ host-local (systemd)
 monitoring-mcp as a container:                     linux-ops-mcp as a unit:
   USER 10001, read-only rootfs,                       User=mcp-ops, ProtectSystem=strict,
   /health probe, env-injected secrets                EnvironmentFile= (0600, root),
   logs → stderr → journald/collector                 logs → stderr → journald
```

Two deployment shapes, one envelope philosophy: the container and the
unit file are the same controls in two dialects — `USER` ↔ `User=`,
`cap_drop` ↔ `CapabilityBoundingSet=`, `no-new-privileges` ↔
`NoNewPrivileges=`, the NetworkPolicy (04-10) ↔ `IPAddressDeny=`.

The entrypoint owns the seams the SDK defines; the image owns the
envelope; Ansible owns the host's consistency. Nothing else — no
supervisor inside the container (PID 1 is the server via uvicorn; the
*platform* restarts), no log shipping inside the image (stderr is the
contract), no configuration files baked per-environment (env vars
only, so one image serves every environment).

## 7. Internal Execution Details

**`streamable_http_app()` and the lifespan.** The returned app carries
"a lifespan that starts `mcp.session_manager`, the object that owns
every live session's background work" (`docs_run_asgi.md`). Run the
app directly with uvicorn and it just works; *mount* it inside
another Starlette/FastAPI app and "a mounted sub-application's
lifespan never runs" — the host app must enter
`mcp.session_manager.run()` itself. The entrypoint pattern in §9
avoids the trap by serving the app the SDK returns, not mounting it.

**The 421 you will hit.** Deploy the image behind a hostname without
`transport_security=` and every request — "including from a plain
`curl`" — comes back `421 Misdirected Request`, and "a `421` is a
plain-text HTTP response, not a JSON-RPC error, so the MCP client
raises a generic transport error; the hostname it didn't like appears
only in the **server's** log". The runbook entry in 04-12 starts
exactly there.

**Custom routes ride along.** `streamable_http_app()` "picks up every
custom route" — `app.routes` is `/mcp` and `/health`
(`docs_run_asgi.md`). The handler is "plain Starlette: an `async`
function from `Request` to `Response`" (verified in the installed
package: `custom_route(path, methods, ...)` decorates such a
function).

**uvicorn flags in the container.** `--proxy-headers
--forwarded-allow-ips` for the TLS-terminating-proxy topology;
`--no-access-log` when the audit middleware already records every
message (04-08) — access logs duplicate the audit trail at lower
fidelity. `FORWARDED_ALLOW_IPS` is the env spelling.

**Python's buffering.** The SDK's logging handler flushes each record
to stderr as it happens (`docs_handlers_logging.md`) — the property
that makes `docker logs` trustworthy without a `--flush` dance. A
`print()` that stays buffered until exit is the documented failure
mode; the entrypoint sets `PYTHONUNBUFFERED=1` as a belt-and-braces.

**Rootless Podman and the UID.** Under rootless Podman the container
`USER 10001` maps to an unprivileged host UID via user namespaces —
the identity theorem holds, but `--userns=keep-id` changes the
*host-side* ownership of bind mounts. The exercise hits it
deliberately; the fix is `podman unshare chown` or named volumes.

## 8. Diagrams

The multi-stage image, layer by layer:

```text
┌──────────────── builder (discarded) ────────────────┐
│ python:3.12-slim                                     │
│ + uv  + pyproject.toml + uv.lock                     │
│ + RUN uv sync --frozen --no-dev   → /app/.venv       │
└──────────────────────────┬───────────────────────────┘
                           │ COPY --from=builder /app/.venv /app/.venv
┌──────────────────────────▼───────────────────────────┐
│ runtime: python:3.12-slim (digest-pinned)            │
│ + /app/.venv  + /app/src  + /app/sample_data         │
│ + USER 10001:10001  + ENV MONITORING_DB_PATH=…        │
│ + HEALTHCHECK python … /health                        │
│ + ENTRYPOINT ["uvicorn", …]                           │
└───────────────────────────────────────────────────────┘
   no shell user · no pip cache · no build toolchain · no secrets
```

The secret paths (and the one that is not a path):

```text
BUILD TIME (image)                RUNTIME (host/cluster)
  ENV SECRET=x   ✗ in config        --env-file /run/secrets/x   ✓
  ARG+RUN       ✗ in cache/history  systemd EnvironmentFile=    ✓ (root 0600)
  COPY .env     ✗ in layer          k8s Secret → env (04-10)    ✓
  ───────────────────────────────    stdio server: the env IS the
                                     credential store (spec rule)
```

The systemd envelope for linux-ops-mcp:

```text
        systemd (PID 1)
          └─ linux-ops-mcp.service  User=mcp-ops
                │  NoNewPrivileges ───────── no setuid, ever
                │  ProtectSystem=strict ──── /usr,/etc,/boot read-only
                │  ProtectHome=true ───────── /home/* invisible
                │  PrivateTmp=true ────────── private /tmp
                │  IPAddressDeny=any ──────── egress: none
                │  IPAddressAllow=localhost ─ except loopback (fleet-client)
                │  CapabilityBoundingSet= ── no capabilities
                │  SystemCallFilter=@system-service
                └─ binds 127.0.0.1:8100, reads /srv/linux-ops/data (ro)
```

## 9. Code Examples

### 9.1 The ASGI entrypoint (`app.py`)

The deployable artifact's front door: server, health route, Host
allowlist, 04-08 middleware, uvicorn invocation.

```python
"""app.py — the ASGI entrypoint for monitoring-mcp.

Served by uvicorn (container ENTRYPOINT or `uvicorn app:app`).
The SDK's deployment docs own the seams: streamable_http_app() is
the app; the Host allowlist is the go-live gate; custom routes are
the health-check home and are never authenticated.
"""
from __future__ import annotations

import os

from starlette.requests import Request
from starlette.responses import JSONResponse

from mcp.server.transport_security import TransportSecuritySettings

from monitoring_mcp.audit import AuditMiddleware
from monitoring_mcp.ratelimit import IdentityRateLimitMiddleware
from monitoring_mcp.governors import TenantGovernorsMiddleware, install_output_cap
from monitoring_mcp.server import build_server

server = build_server(log_level=None)  # we own logging (04-12: JSON to stderr)

# 04-08's governor layer — order: audit outermost (of ours), then
# limiters, then governors. The built-in tracing middleware is
# already first on the SDK's list and stays there.
server.middleware.append(AuditMiddleware())
server.middleware.append(IdentityRateLimitMiddleware(burst=20, rate=5.0))
server.middleware.append(TenantGovernorsMiddleware(max_concurrent=5, timeout_seconds=30.0))
install_output_cap(server, max_bytes=64 * 1024)


@server.custom_route("/health", methods=["GET"])
async def health(request: Request) -> JSONResponse:
    """Liveness/readiness probe.

    Custom routes are never authenticated (docs: run/asgi.md) —
    deliberate, so probes work before any token exists. Returns
    nothing private: status and version only.
    """
    return JSONResponse({"status": "ok", "service": "monitoring-mcp"})


# The Host allowlist: what we actually serve. Behind a proxy that
# owns the Host header, the documented switch is validate_host=False
# (Origin is still checked).
app = server.streamable_http_app(
    transport_security=TransportSecuritySettings(
        allowed_hosts=[
            "monitoring-mcp.internal",        # bare Host
            "monitoring-mcp.internal:*",      # any port
            "127.0.0.1:8200", "localhost:8200",  # local debugging
        ],
        allowed_origins=[],  # no browser clients in this fleet
    ),
    max_request_body_size=4 * 1024 * 1024,  # SDK default, stated
)

if __name__ == "__main__":  # local runs; containers use uvicorn CLI
    import uvicorn

    uvicorn.run(
        app,
        host=os.environ.get("MCP_BIND_HOST", "127.0.0.1"),
        port=int(os.environ.get("MCP_BIND_PORT", "8200")),
        log_config=None,  # 04-12's JSON logging owns the output
    )
```

### 9.2 The multi-stage Dockerfile (monitoring-mcp)

```dockerfile
# syntax=docker/dockerfile:1
# --- builder: resolve + build, then leave ---------------------------
FROM python:3.12-slim@sha256:<pin-me> AS builder
COPY --from=ghcr.io/astral-sh/uv:latest /uv /usr/local/bin/uv
WORKDIR /app
COPY pyproject.toml uv.lock ./
# --frozen: the lockfile is the contract; no resolution at build time
RUN uv sync --frozen --no-dev --no-install-project

# --- runtime: interpreter + venv + code + data, nothing else --------
FROM python:3.12-slim@sha256:<pin-me>
# Numeric UID/GID: matches k8s runAsNonRoot checks (04-10) and
# survives environments where the name is not in /etc/passwd.
RUN groupadd -g 10001 mcp && useradd -u 10001 -g mcp -s /usr/sbin/nologin mcp
WORKDIR /app
COPY --from=builder /app/.venv /app/.venv
COPY src/ /app/src/
COPY sample_data/ /app/sample_data/
ENV PATH="/app/.venv/bin:${PATH}" \
    PYTHONUNBUFFERED=1 \
    MONITORING_DB_PATH=/app/sample_data/metrics.db
USER 10001:10001
EXPOSE 8200
# curl is not in slim; the stdlib is the probe (and /health is the
# SDK-documented custom-route home, never authenticated).
HEALTHCHECK --interval=30s --timeout=3s --start-period=5s --retries=3 \
  CMD ["python", "-c", "import urllib.request;urllib.request.urlopen('http://127.0.0.1:8200/health', timeout=2)"]
ENTRYPOINT ["uvicorn", "app:app", "--host", "0.0.0.0", "--port", "8200", \
            "--no-access-log", "--proxy-headers", "--forwarded-allow-ips=10.42.0.1"]
```

### 9.3 The hardened systemd unit (linux-ops-mcp)

```ini
# /etc/systemd/system/linux-ops-mcp.service
[Unit]
Description=linux-ops-mcp — host-local MCP server (Season 03 fleet)
Documentation=file:///opt/linux-ops-mcp/README.md
After=network-online.target
Wants=network-online.target

[Service]
Type=simple
User=mcp-ops
Group=mcp-ops
ExecStart=/opt/linux-ops-mcp/.venv/bin/linux-ops-mcp \
    --transport streamable-http --host 127.0.0.1 --port 8100
WorkingDirectory=/srv/linux-ops
Environment=LINUX_OPS_DATA_DIR=/srv/linux-ops/data
Environment=PYTHONUNBUFFERED=1
# Credentials: root-owned, 0600, never in the unit file itself.
# (STDIO servers get credentials from the environment — spec rule —
#  and the environment of a unit IS its credential store.)
EnvironmentFile=/etc/mcp-ops/linux-ops.env

# --- the 04-07 envelope, written down -------------------------------
NoNewPrivileges=true
ProtectSystem=strict
ProtectHome=true
PrivateTmp=true
ProtectKernelTunables=true
RestrictAddressFamilies=AF_INET AF_INET6
IPAddressDeny=any
IPAddressAllow=localhost
CapabilityBoundingSet=
AmbientCapabilities=
SystemCallArchitectures=native
SystemCallFilter=@system-service
MemoryDenyWriteExecute=true
LockPersonality=true
# The one read path the tools need (04-07's allowed root):
ReadOnlyPaths=/srv/linux-ops/data

Restart=on-failure
RestartSec=2

[Install]
WantedBy=multi-user.target
```

### 9.4 The Ansible role (idempotent, check-mode clean)

```yaml
# roles/linux_ops_mcp/tasks/main.yml
---
- name: Dedicated user (04-07 identity theorem)
  ansible.builtin.user:
    name: mcp-ops
    system: true
    shell: /usr/sbin/nologin
    create_home: false

- name: Directories
  ansible.builtin.file:
    path: "{{ item.path }}"
    state: directory
    owner: "{{ item.owner }}"
    group: mcp-ops
    mode: "{{ item.mode }}"
  loop:
    - { path: /opt/linux-ops-mcp, owner: root, mode: "0755" }
    - { path: /srv/linux-ops/data, owner: mcp-ops, mode: "0750" }
    - { path: /etc/mcp-ops, owner: root, mode: "0700" }

- name: Credentials file (vaulted; 0600, root-owned)
  ansible.builtin.copy:
    dest: /etc/mcp-ops/linux-ops.env
    content: "{{ linux_ops_env }}"
    owner: root
    group: root
    mode: "0600"
  no_log: true   # never let the secret into Ansible's own logs

- name: Unit file
  ansible.builtin.template:
    src: linux-ops-mcp.service.j2
    dest: /etc/systemd/system/linux-ops-mcp.service
    owner: root
    group: root
    mode: "0644"
  notify: restart linux-ops-mcp

- name: Service enabled and started
  ansible.builtin.systemd_service:
    name: linux-ops-mcp
    enabled: true
    state: started
    daemon_reload: true
```

```yaml
# roles/linux_ops_mcp/handlers/main.yml
---
- name: restart linux-ops-mcp
  ansible.builtin.systemd_service:
    name: linux-ops-mcp
    state: restarted
```

Idempotence is the whole point: a second run changes nothing, a
changed unit file restarts exactly once (handler), and `--check
--diff` previews both. That is the property 04-11's deploy stage
borrows when it reuses the role from CI.

## 10. Practical Engineering Scenarios

1. **"The deployed server refuses every connection."** Fresh cluster,
   first pod running, every request a transport error. The 421
   signature in the server log names the Host header; the fix is the
   `transport_security=` allowlist — this is the SDK docs' own
   troubleshooting order, and 04-12's runbook starts with it.
2. **The security review asks "where are the DB credentials?"** The
   answer is a diagram: baked image has none; the DB is in-image and
   read-only; the write path (if enabled) uses a mounted volume; the
   AS client secret (04-02/03) arrives via `--env-file` at runtime and
   appears in `docker inspect` only as a name, not a value.
3. **A pen test drops into the container.** No shell (`USER` with
   `nologin`, no `sh` in slim's runtime stage beyond the interpreter),
   read-only rootfs, dropped capabilities — the 04-07 envelope, now
   enforced by the runtime. The report says "no privilege escalation
   path"; the unit file says the same for the host-local server.
4. **Base image CVE sweep.** Digest-pinned bases turn the weekly
   "is python:3.12-slim patched?" question into a one-line, reviewed
   change; the scanner (04-11) diffs the digest, not the tag.
5. **The Rust server's first deploy.** logsearch ships as a 4 MB
   scratch image; the platform team asks why it has no logrotate, no
   package updates, and no CVE feed — and the answer is the Season 03
   design decision paying out.

## 11. Common Mistakes

1. **`ENV SECRET=` in the Dockerfile.** In the image config, visible
   to anyone who can pull. The layer rule has no exceptions.
2. **Building with `pip install` at deploy time.** The image is the
   artifact; resolving dependencies at runtime reintroduces drift and
   needs network + toolchain in the runtime stage. `uv sync --frozen`
   in the builder, `COPY --from` to the runtime.
3. **`--privileged` to "make the healthcheck work".** The healthcheck
   needs `urlopen` on localhost, not capabilities. If a probe needs
   privileges, the probe is wrong.
4. **Mounting the SDK app inside another app and forgetting the
   lifespan.** "A mounted sub-application's lifespan never runs" —
   the first request fails with `RuntimeError: Task group is not
   initialized`; the host must enter `mcp.session_manager.run()`.
5. **`:latest` in the deployment.** A silent race between the
   registry and the reconciler; rollback becomes undefined. SHA tags
   or digests, always.
6. **Running as root with a `USER` comment.** The identity theorem
   does not read comments; `USER 10001:10001` (numeric — named users
   break `runAsNonRoot` checks in some admission controllers).
7. **Log files inside the container.** A growing layer-adjacent file
   plus a sidecar plus a cron — versus stderr, which the runtime
   already collects. The SDK's logging model is the contract.
8. **`Type=forking` or `Type=oneshot` for the unit.** The
   streamable-http server is a foreground process: `Type=simple` (or
   `notify` with an integration). Wrong types produce phantom
   "active" states.

## 12. Security Implications

- **The image is the enforceable 04-07 artifact.** Non-root USER,
  read-only rootfs, dropped capabilities, and no shell shrink the
  container's kernel surface to the tool list's actual needs — the
  same derivation, now checked by the runtime on every start.
- **Secrets hygiene is binary.** One `ENV` line converts a registry
  into a secret-sharing service; the runtime-injection channels keep
  credentials off the artifact entirely, and `no_log: true` keeps
  them out of the *automation's* logs too.
- **Digest pinning is supply-chain control.** `FROM ...@sha256:` makes
  base-image drift a reviewed change rather than a silent one — the
  foundation 04-11's scan-and-sign stages build on.
- **The unit file is a security document.** `IPAddressDeny=any` +
  `IPAddressAllow=localhost` makes the egress allowlist a kernel
  fact; `NoNewPrivileges` closes the setuid path 04-07 identified;
  `ProtectSystem=strict` makes "the server wrote somewhere it
  shouldn't" a *kernel error*, not an audit finding.
- **Small images are a security control.** scratch/distroless and
  slim-minus-toolchain shrink both the CVE feed and the post-
  exploitation toolkit. The logsearch image is the limit case: one
  binary, one user, zero packages.

## 13. Performance Considerations

- Multi-stage builds keep the runtime image near the interpreter's
  floor (~120–180 MB for slim + venv; ~4 MB for logsearch). Smaller
  images pull faster on scale-up (04-10's HPA) and cold-start pods
  faster — image size is a *latency* property, not just storage.
- `uv sync --frozen` with the lockfile cached in the builder makes CI
  builds ~seconds; the layer cache keys on `pyproject.toml` +
  `uv.lock`, so code-only changes do not reinstall the world.
- `--no-access-log` removes per-request log noise the audit
  middleware already captures at higher fidelity; at high QPS the
  access log is measurable I/O for zero information.
- The HEALTHCHECK probe is one stdlib HTTP GET per 30 s; use
  `--start-period` so slow first imports (pydantic model building)
  do not flap the container into restart loops.
- `PYTHONUNBUFFERED=1` costs nothing measurable and buys honest logs;
  the SDK's flushing handler already does this for `logging` records.

## 14. Engineering Trade-offs

| Decision | For | Against | Verdict |
|---|---|---|---|
| Baked read-only DB vs mounted volume | Self-contained image; immutable data; fast scale-up | Writes need a volume | Bake for read-only servers; volume when 04-08 writes land |
| slim vs distroless (Python) | apt for debugging; smaller step from slim | distroless has no shell at all | slim + `USER nologin` now; distroless is the next tightening |
| scratch (logsearch) vs alpine | Zero CVE feed, tiny | No debug tools — ever | scratch for the static binary; debugging via `docker cp` out |
| systemd host-local vs containerizing linux-ops too | The fleet-client contract is loopback; unit hardening is mature | Two deployment dialects | Keep both deliberately: they teach the same controls twice |
| `validate_host=False` vs allowlist behind proxy | Simpler config | Trusts the proxy's Host hygiene | Allowlist when you own the header; `False` only behind a known proxy |
| ENV-in-image for config (non-secret) | One image, many envs | Config drift invisible in `docker history` | Fine for *paths and flags*; secrets never |

## 15. Official References

All URLs accessed 2026-12-21. Local corpus files verified the same
day; SDK signatures verified against the installed `mcp` 2.4.0.

- Python SDK deploy & scale (Host allowlist, 421/403, proxy headers,
  workers, "what the SDK does not give you"):
  https://github.com/modelcontextprotocol/python-sdk — local:
  `mcp-sdks/py/docs_run_deploy.md`.
- Python SDK ASGI (`streamable_http_app()`, custom routes "never
  authenticated", mounting + lifespan):
  local: `mcp-sdks/py/docs_run_asgi.md`.
- Python SDK running your server (transport options on `run()`/app,
  not the constructor): local: `mcp-sdks/py/docs_run_index.md`.
- Python SDK logging (stderr default, flushing handler):
  local: `mcp-sdks/py/docs_handlers_logging.md`.
- MCP spec rev `2026-07-28`, authorization (STDIO credentials from the
  environment): https://modelcontextprotocol.io/specification/2026-07-28 —
  local: `mcp-auth/spec_auth_index.mdx`.
- Dockerfile reference (multi-stage, `COPY --from`, HEALTHCHECK):
  https://docs.docker.com/reference/dockerfile/
- Docker run reference (`--read-only`, `--cap-drop`, `--security-opt`):
  https://docs.docker.com/reference/cli/docker/container/run/
- Podman documentation (rootless, healthchecks):
  https://docs.podman.io/
- systemd.exec — sandboxing directives (ProtectSystem,
  NoNewPrivileges, RestrictAddressFamilies, IPAddressDeny,
  SystemCallFilter): https://www.freedesktop.org/software/systemd/man/latest/systemd.exec.html
- systemd.service — Type semantics:
  https://www.freedesktop.org/software/systemd/man/latest/systemd.service.html
- uv (lockfile-driven installs, `uv sync --frozen`):
  https://docs.astral.sh/uv/
- Ansible `ansible.builtin.systemd_service` module:
  https://docs.ansible.com/ansible/latest/collections/ansible/builtin/systemd_service_module.html
- distroless images: https://github.com/GoogleContainerTools/distroless

## 16. Practical Exercises

Work the exercises in `seasons/season-04/exercises/exercise-04-09.md`:

1. Build the entrypoint and image for monitoring-mcp; prove the Host
   allowlist's 421 and the health route's behavior.
2. Break the secrets rule on purpose, find it with `docker
   history`/`inspect`, then fix it with runtime injection.
3. Ship logsearch as a scratch image and compare the CVE surface with
   the Python image.
4. Deploy linux-ops-mcp under the hardened unit (Linux container) and
   verify each directive with a deliberate violation.
5. **Debug**: an image that fails only in CI, and a unit that is
   "active" but not serving.
6. **Design**: the packaging plan for the write-enabled monitoring
   server (volumes, secrets, rollback).

## 17. Knowledge Review

**Q1. What does `streamable_http_app()` return, and what does the SDK
explicitly not provide for deployment?**
A1. A Starlette application with the `/mcp` route and a lifespan that
starts `mcp.session_manager`; any ASGI host can run it. The docs list
what is deliberately missing: no `workers=` (multi-process is your
ASGI host's job), no health-check route (`@mcp.custom_route` is the
whole answer), and no production settings object — timeouts, TLS,
connection limits belong to uvicorn/your platform.

**Q2. Why does a freshly deployed server return 421 to everything,
and what is the fix?**
A2. With no `transport_security=`, the app arms DNS-rebinding
protection and accepts only `Host: 127.0.0.1:<port>`, `localhost:
<port>`, `[::1]:<port>`; behind a real hostname every request is
rejected — `421 Misdirected Request` for a bad Host, `403 Forbidden`
for a bad Origin — before anything MCP-shaped runs. The fix is
`TransportSecuritySettings(allowed_hosts=[...], allowed_origins=[...])`
(case-insensitive exact matches; `"host:*"` for any port), or
`validate_host=False` behind a proxy that owns the Host header.

**Q3. Why are custom routes never authenticated, and what does that
forbid?**
A3. Because health checks and OAuth callbacks "have to be reachable
before any token exists" (`docs_run_asgi.md`). It forbids putting
anything private behind one: the health handler returns status and
version, not data, not config, not arguments.

**Q4. Name the two secret-leak channels in image builds and the
runtime alternatives.**
A4. `ENV SECRET=…` lands in the image config (`docker inspect`);
`ARG` + `RUN` lands in build cache and layer history
(`docker history --no-trunc`). Alternatives: runtime env injection
(`--env-file`, k8s Secrets in 04-10) and, for systemd units, a
root-owned 0600 `EnvironmentFile=` — with the spec's STDIO rule in
mind: the environment of a stdio server *is* its credential store,
so its permissions are the credential's permissions.

**Q5. Map three container knobs to their systemd equivalents.**
A5. `USER 10001:10001` ↔ `User=`/`Group=` (the identity theorem);
`cap_drop: ALL` ↔ `CapabilityBoundingSet=` (empty); `--security-opt
no-new-privileges` ↔ `NoNewPrivileges=true`; and the 04-10
NetworkPolicy ↔ `IPAddressDeny=any` + `IPAddressAllow=localhost`.
Two dialects, one envelope — the mapping is the review checklist.

## 18. Chapter Examination

Take the chapter quiz: `assessments/season-04/quizzes/quiz-04-09.md`
(10 questions: the SDK's deployment surface, the 421 gate, custom
routes, multi-stage design, the layer rule, unit hardening
directives, static-binary packaging, tag/digest hygiene, Podman
differences). Then continue to chapter 04-10: Kubernetes deployment
and scaling — where the image meets a cluster, and the 2026-07-28
stateless design pays its first operational dividend.
