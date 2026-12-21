# Architecture 03 — The Defense-in-Depth Stack

> Season 04 architecture reference · Threat IDs refer to [`01-threat-model-catalog.md`](01-threat-model-catalog.md) · Spec revision: **`2026-07-28`** · Corpus verification: **2026-12-21**
> Companion lessons: 04-04 through 04-08 (each layer's chapter); the season project implements the whole stack.

---

## 1. Why layers

Every control in this stack fails sometimes: TLS is misconfigured, a token verifier has a bug, an allowlist misses a range, a model believes an injected instruction. Defense in depth is the discipline of assuming **each control will fail exactly once** and asking what the next layer catches. The stack below is ordered so that the cheapest, most mechanical checks run first (network edge) and the most expensive, most judgment-dependent checks run last (governance) — a request that dies at layer 1 costs nothing; a request that reaches layer 7 has already been authenticated, authorized, contained, shaped, and recorded.

The stack has one hard rule inherited from the catalog: **no layer silently compensates for a disabled layer.** The SDK's own deploy documentation makes the point concrete — `validate_origin=False` switches off the Origin check, and *the spec requires servers to validate Origin, so you must then do it yourself*. A layer turned off is a layer turned off.

---

## 2. The stack

```text
 ┌────────────────────────────────────────────────────────────────────────┐
 │ L7  GOVERNANCE          read-only-first · approval gates · policy      │  04-07, 04-08, project
 ├────────────────────────────────────────────────────────────────────────┤
 │ L6  OPERATIONS          audit trails · rate limits · timeouts · caps   │  04-08
 ├────────────────────────────────────────────────────────────────────────┤
 │ L5  DATA                structured outputs · provenance marking ·      │  04-05, 03-05
 │                         output caps · no secrets in results           │
 ├────────────────────────────────────────────────────────────────────────┤
 │ L4  EXECUTION           sandboxing · path containment · argv-only ·    │  04-07
 │                         privilege reduction                           │
 ├────────────────────────────────────────────────────────────────────────┤
 │ L3  AUTHORIZATION       scopes · action-time checks · step-up ·        │  04-03
 │                         least privilege                                │
 ├────────────────────────────────────────────────────────────────────────┤
 │ L2  AUTHENTICATION      bearer tokens · issuer/audience/expiry        │  04-02, 04-03
 │                         validation · JWKS / introspection              │
 ├────────────────────────────────────────────────────────────────────────┤
 │ L1  NETWORK             TLS · Origin validation (spec MUST) ·          │  04-04
 │                         Host allowlist / DNS-rebinding · egress        │
 │                         allowlists · NetworkPolicies                   │
 └────────────────────────────────────────────────────────────────────────┘
        request flow: enters at L1, survives downward; results climb back up
        and are re-treated as UNTRUSTED DATA at L5 on the way out.
```

```mermaid
flowchart TB
    REQ(["inbound request"]) --> L1["L1 NETWORK<br/>TLS · Origin validation · Host allowlist<br/>egress allowlists · NetworkPolicies"]
    L1 --> L2["L2 AUTHENTICATION<br/>Bearer token · issuer/audience/expiry<br/>JWKS / introspection"]
    L2 --> L3["L3 AUTHORIZATION<br/>scopes · action-time checks<br/>step-up · least privilege"]
    L3 --> L4["L4 EXECUTION<br/>sandbox · path containment<br/>argv-only · dropped privileges"]
    L4 --> L5["L5 DATA<br/>structured outputs · provenance marking<br/>output caps · no secrets"]
    L5 --> L6["L6 OPERATIONS<br/>audit · rate limits · timeouts"]
    L6 --> L7["L7 GOVERNANCE<br/>read-only-first · approval gates"]
    L7 --> OUT(["result — untrusted data to the host"])
    L2 -. "401" .-> REJ(["rejected"])
    L3 -. "403 insufficient_scope" .-> REJ
    L4 -. "contained error" .-> REJ
```

---

## 3. The layers, one by one

### L1 — Network

The transport edge, and the only layer that runs before any MCP code is consulted.

| Control | What it does | Anchored where |
|---|---|---|
| TLS everywhere | closes in-transit tampering and token theft | OAuth 2.1 §1.5: AS endpoints **MUST** be HTTPS; redirect URIs **MUST** be localhost or HTTPS; the Python client refuses HTTPS→HTTP downgrades |
| Origin validation | rejects cross-site browser calls into the server | Streamable HTTP: servers **MUST** validate `Origin` on all incoming connections (DNS-rebinding defense); invalid → `403` |
| Host allowlist / DNS-rebinding protection | rejects requests addressed to a hostname you don't serve | SDK default: only `127.0.0.1`/`localhost`/`[::1]` Hosts accepted; a real hostname gets `421 Misdirected Request` until `transport_security=` allowlists it |
| Egress allowlist | bounds where the server may connect | SSRF discipline (04-06): allowlist schemes/hosts, deny private/link-local ranges, no blind redirect-following |
| NetworkPolicy (cluster) | default-deny ingress/egress at the pod level | 04-10; the network-layer backstop for SSRF and lateral movement |

Failure posture: **closed.** A request that fails L1 never reaches JSON-RPC. The classic production failure here is the opposite failure mode — a fresh deployment rejecting *every* request with `421` because the allowlist was never widened — which is better than the reverse, but still an outage.

### L2 — Authentication

Identity on the wire. The MCP server is an OAuth 2.1 resource server (see [`02-authorization-flow.md`](02-authorization-flow.md)): `Authorization: Bearer` on every request; validation of signature (JWKS or RFC 7662 introspection), issuer, **audience** (RFC 8707 binding — the server **MUST** reject tokens not issued for it), and expiry; `401` + `WWW-Authenticate` on failure. Tokens **MUST NOT** travel in query strings, must never appear in logs, and must never be passed through to upstream APIs.

Failure posture: **closed.** Invalid or expired tokens **MUST** receive `401` — the spec's words.

### L3 — Authorization

Scopes, and the discipline that they are checked **per action, not per connection**. The SDK checks `required_scopes` on every request; per-tool rules are yours, inside the handler, reading `get_access_token().scopes` — this is where "connection succeeded but this tool needs `metrics:write`" becomes a `403` + `insufficient_scope` challenge with the missing scopes named, enabling the client's step-up flow. Least privilege at grant time: `scopes_supported` is the minimal set; more is requested incrementally.

Failure posture: **closed with a recovery path.** A scope denial is not an outage — it is the step-up flow's entry point.

### L4 — Execution

What actually runs when a tool fires. Sandboxing (contained process/container, dropped privileges, read-only mounts, minimal service account); **path containment** — resolve and prefix-check *inside* the open operation, atomic check-and-use to close the TOCTOU window (01-05), revalidation after `await`; **argv-only** command construction — never a shell, never string interpolation, allowlisted binaries; typed, schema-validated arguments so the bad input dies at the contract, not in the engine.

Failure posture: **closed by construction.** The aim is that a fully successful injection (L5 failed) still cannot reach the filesystem or a shell beyond the sandbox.

### L5 — Data

Everything that crosses Boundary B back to the host is **untrusted data** — this layer shapes it so the host can survive it. Structured outputs (`outputSchema` + dual-channel `content`/`structuredContent`) so downstream code validates instead of parsing prose; **provenance marking** so tool results are labeled as tool results and never mistaken for system instructions; output caps so no single result floods the context window; and no secrets in results — the layer that makes a `debug_env` tool a firing offense.

Failure posture: **open by design** — data flows out; the defenses are *shaping* (schema, caps, marking), not blocking. This is why L4 and L7 exist: the data layer cannot stop a determined injection from being *read*; it can only make it small, labeled, and structured.

### L6 — Operations

The controls that make violations visible and survivable: an append-only audit trail with request correlation (who, what, when, with what arguments, and the denials too); per-principal rate limits and concurrency caps; timeouts on every tool; output size caps; honoring Streamable HTTP cancellation (stream close = cancel, per the transport spec: the server **SHOULD** stop work as soon as practical); handle lifecycles with TTL, principal binding, and one-shot consumption. Feeds directly into L7 monitoring (see [`05-observability-model.md`](05-observability-model.md)).

Failure posture: **degraded, not closed.** When limits trip, the service gets *slower and noisier*, and the audit trail records why.

### L7 — Governance

Policy, enforced in code: **read-only-first** — the academy charter's rule that initial operation is read-only and every write operation requires explicit permission and human approval. In the season project: the write path requires both an explicit scope *and* an approval step (a multi-round-trip interaction — the server returns an `InputRequiredResult`, the person confirms, the retry carries the sealed `requestState`). Governance also owns the rules the other layers consult: scope-minimization policy, egress policy, retention policy, and the threat catalog itself.

Failure posture: **closed on writes, open on reads.** The default answer to "may I change something?" is "not without a scope and a human."

---

## 4. Which control defeats which threat

Mapped to the catalog's IDs. **P** = primary defeat; **S** = secondary/backstop.

| Control (layer) | Primary defeats | Backstops |
|---|---|---|
| TLS (L1) | T06 in-transit tampering | T03 token theft |
| Origin validation + Host allowlist (L1) | T01 DNS rebinding / spoofed Origin | T10 |
| Egress allowlist / NetworkPolicy (L1) | T12 SSRF | T13 passthrough's blast radius |
| Token validation: signature, issuer, audience, expiry (L2) | T02 forged/invalid token | T19 (seal keys), T03 |
| PKCE S256 + `iss` validation (L2, client side) | T04 code interception / mix-up | T05 |
| Exact redirect-URI validation (L2, AS side) | T05 open redirect / phishing | — |
| Action-time scope checks + step-up (L3) | T18 scope bypass / over-grant | T11 confused deputy |
| Per-caller tokens + consent per client (L3) | T11 confused deputy | T13 |
| Sandboxing + privilege reduction (L4) | T17 sandbox escape / excess privilege | T16 |
| Path containment, atomic check-and-use (L4) | T15 traversal / TOCTOU | — |
| argv-only construction, binary allowlists (L4) | T16 command injection | — |
| Header/body validation, `-32020` (L1/L4) | T10 header/body mismatch | — |
| Structured outputs + provenance marking + caps (L5) | T07 indirect injection *impact*; T22 leakage via results | T09, T20 |
| Tool-description pinning / diffing in CI (L5/governance) | T09 tool poisoning / rug-pull | T08 |
| Audit trail with correlation (L6) | T21 repudiation | T03, T19 detection |
| Rate limits, timeouts, output/concurrency caps (L6) | T20 resource exhaustion | T07 flood variant |
| Sealed handles: TTL + principal + audience + one-shot (L6) | T19 handle forgery | T11 |
| Error hygiene + log redaction (L5/L6) | T22 error/log leakage | T14 |
| Env/secret discipline, no token passthrough (L2/L6) | T13 passthrough; T14 credential exposure | T12 |
| Read-only-first + approval gates on writes (L7) | T08 direct injection *consequence*; T18 | T07, T16 — the last line before damage |

Read the table the other way for the honest version: **no threat has exactly one defense.** T07 (indirect prompt injection) is the star example — L5 marking and caps shape it, L3 keeps the injected call's scopes small, L4 contains what it can reach, L6 records it and trips limits on its flood variants, and L7 makes its most dangerous asks (writes) require a human. No single row stops it; the stack survives it.

---

## 5. What the stack does not cover

Stated plainly, because a security architecture that claims completeness is lying:

- **The model itself.** A sufficiently convincing injection can still steer a host that ignores untrusted-data discipline. The stack bounds the damage; it does not make the model skeptical.
- **The supply chain above the manifests.** Base images, transitive dependencies, and the SDKs themselves. CI scanning (04-11) narrows this; it does not close it.
- **Zero-days and misconfiguration drift.** The catalog is a living document; the runbook loop (detect → diagnose → mitigate → feed back into the catalog) is the standing defense.
- **An operator who turns a layer off.** Every layer here is a switch someone can flip under pressure at 3 a.m. The audit trail and the config-in-CI discipline (04-11) exist to make that visible.

---

## 6. Implementation map for the season project

| Layer | In `secure-monitoring-mcp` |
|---|---|
| L1 | TLS via the proxy path (documented); Origin validation left on; Host allowlist via `transport_security=`; egress allowlist in the fetch tools |
| L2 | `TokenVerifier` (RS256-ready, HS256 fixture mode for offline runs) + `AuthSettings` with `resource_server_url` and `required_scopes` |
| L3 | read scopes required everywhere; `metrics:write` checked at action time in the write tool; step-up verified by tests |
| L4 | sandboxed execution for process-spawning tools; path containment in the log tools; argv-only everywhere |
| L5 | `outputSchema` structured outputs on all tools; provenance marking on results; output caps |
| L6 | append-only audit (SQLite, correlated by request ID); per-principal rate limits; tool timeouts; sealed scan handles |
| L7 | read-only default; write tool = scope + MRTR approval gate; policy documented in the runbook |

---

*Spec/SDK anchors preserved exactly: Origin validation (**MUST**) and localhost binding (**SHOULD**) from Streamable HTTP `2026-07-28`; audience validation (**MUST**) and token-passthrough prohibition (**MUST NOT**) from the Authorization Security Considerations; the Host-allowlist `421` behavior, `validate_origin` warning, and cancellation-on-stream-close (**SHOULD** stop work) from the Python SDK's deploy documentation. Threat IDs: [`01-threat-model-catalog.md`](01-threat-model-catalog.md). Register: [`../references/official-sources.md`](../references/official-sources.md).*
