# Chapter 04-04 — TLS, Edge Security, and Local Hardening

```yaml
chapter_code: "04-04"
title: "TLS, Edge Security, and Local Hardening"
season: "Season 04 — Advanced MCP, Security and Production"
estimated_time: "5–6 hours"
prerequisites:
  - "Season 04 chapter 04-02 (the resource-server role; this chapter defends its transport edge)"
  - "Season 04 chapter 04-03 (tokens on the wire — what TLS protects)"
  - "Seasons 02–03: 02-11-transports-stdio-and-streamable-http.md, 03-01-python-sdk-v2-architecture.md (transports, mcp.run)"
sdk_versions:
  python_mcp: "2.4.0 (PyPI; Python 3.12)"
  uvicorn: "the serving layer (proxy-headers flags verified against docs_run_deploy.md)"
spec_revision: "2026-07-28 (all MCP spec citations); OAuth 2.1 cited as draft-ietf-oauth-v2-1-13; RFCs by number"
exercise_file: "exercises/exercise-04-04.md"
quiz_file: "assessments/season-04/quizzes/quiz-04-04.md"
doc_verification_date: "2026-12-22 (local corpus: the 2026-07-28 streamable-http + authorization pages, python-sdk docs/run/{deploy,asgi}.md; TransportSecuritySettings verified against the installed mcp 2.4.0)"
```

## 1. Chapter Introduction

Chapters 04-02 and 04-03 put identity on the wire: discovery, tokens, validation, scopes. This chapter is about everything *around* that identity — the edge your traffic crosses and the host your server runs on. It is the least glamorous chapter in the season and the one whose failures are the most total: a misconfigured Host allowlist refuses every connection you meant to serve; a TLS-less hop leaks every bearer token; a credential passed in `argv` is world-readable in the process list; a mounted SDK app whose lifespan never runs fails on the first request with an error that blames the wrong layer.

The material splits into two worlds. On the network side: what leaks without TLS (and the OAuth 2.1 rules that exist because of it), the reverse-proxy deployment pattern with its two uvicorn flags and one classic failure, the SDK's transport-security model (Host allowlists, Origin validation, DNS-rebinding protection — with `421` vs `403` and where the reason actually surfaces), and why the spec tells local servers to bind `127.0.0.1`. On the host side: the STDIO credential rule from the authorization spec (retrieve from the environment, not OAuth — and *why* a pipe makes that the only coherent answer), environment hygiene for a server holding upstream credentials, and the in-memory test path's blindness to all of it.

## 2. Learning Objectives

After completing this chapter you can:

1. Enumerate exactly what crosses the wire without TLS — and the every-request rule that makes bearer-token exposure continuous, not login-time.
2. State the OAuth 2.1 communication-security requirements and their keywords (all AS endpoints HTTPS; all redirect URIs localhost or HTTPS).
3. Deploy an MCP server behind a TLS-terminating proxy correctly: `--proxy-headers --forwarded-allow-ips=…`, the redirect-downgrade failure mode, and when `FORWARDED_ALLOW_IPS='*'` is actually right.
4. Wire `streamable_http_app()` into a host application correctly — including the mounted-lifespan rule that "the line everyone forgets."
5. Configure `TransportSecuritySettings` deliberately: the default localhost allowlist (exact entries), `421` vs `403`, `allowed_hosts` matching rules (bare and port-wildcard entries), and what each of `validate_host`/`validate_origin`/`enable_dns_rebinding_protection` actually switches off.
6. Apply the spec's local-server rules: Origin validation is a MUST (DNS rebinding), `127.0.0.1` binding is a SHOULD, authentication is a SHOULD — and the `X-Accel-Buffering: no` SSE rule with its keyword.
7. Operate the STDIO credential model: environment over OAuth, the launching process as the real boundary, and the hygiene rules for argv, logs, and subprocess inheritance.
8. Say precisely why the in-memory `Client(mcp)` test path sees none of this chapter's concerns.

## 3. Prerequisites

- Chapters 04-02 and 04-03 (tokens, scopes, `AuthSettings`).
- Season 02 transports (Streamable HTTP's POST/SSE shape; STDIO framing) and Season 03's `mcp.run`/SDK serving model.
- Operational familiarity with reverse proxies (nginx/caddy) and process environments — this chapter leans on your platform experience.

## 4. Theory: Detailed Explanation

### 4.1 What Leaks Without TLS

The authorization specification puts the token on the wire with two rules that define the exposure: the `Authorization: Bearer` header rides on **every HTTP request** from client to server, and clients **MUST NOT** put the token in the URI query string. The second rule exists precisely so tokens do not land in access logs, referrer headers, and proxies; the first rule means there is no "login moment" after which traffic goes quiet — every request carries a working, replayable credential, so a plaintext hop exposes it *continuously*.

What a plaintext segment between client and server (or client and authorization server) exposes, concretely:

1. **The bearer token itself** — on every request. Possession is authorization; an on-path observer replays it until it expires.
2. **Every JSON-RPC request and response body** — your prompts, tool arguments, tool results, resource contents: whatever the session actually moves.
3. **Authorization codes on redirects** — the OAuth authorization response redirects carry the code to the client; an interceptor who grabs it races the client to the token endpoint (PKCE, which the security considerations page makes a client-side MUST with `S256` when technically capable, is the defense that makes a stolen code useless).
4. **Tokens cached or logged server-side** — the endpoint's own memory and logs; a TLS-terminated-at-the-load-balancer topology has the same property on its last internal hop, which is why that hop's trust model matters (§4.2).

The governing requirements, with their keywords from the authorization spec's security-considerations page: implementations **MUST** follow OAuth 2.1 §1.5 (Communication Security), which means — all authorization server endpoints **MUST** be served over HTTPS, and all redirect URIs **MUST** be either `localhost` or use HTTPS. Base64 is not encryption; JSON's readability is irrelevant to confidentiality; bearer tokens are replayable by possession, not bound to a connection. TLS off-loopback is not optional plumbing — it is the confidentiality layer for everything chapters 04-02/04-03 built.

### 4.2 The ASGI Path and the Reverse Proxy

The Python SDK's serving surface for HTTP is `mcp.streamable_http_app()` — a Starlette application with one route (`/mcp`, the Streamable HTTP endpoint) and a **lifespan** that starts `mcp.session_manager`, the object owning every live session's background work. Run it directly (`uvicorn server:app`) and the lifespan runs with it. The moment you mount that app inside a bigger application — FastAPI host, another Starlette — the rule that bites: **a mounted sub-application's lifespan never runs.** `streamable_http_app()` wires `session_manager.run()` into the lifespan of the Starlette it returns; mount the app and that built-in lifespan is dead code. Whichever app sits at the top of your ASGI stack must enter `mcp.session_manager.run()` in **its own** lifespan:

```python
# The fix the SDK docs call "the line everyone forgets":
@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    async with mcp.session_manager.run():
        yield ...
```

Two practical details from the ASGI docs: `session_manager` only exists *after* `streamable_http_app()` has been called (build routes at module level, touch the manager only inside the lifespan); and a `Mount("/", …)` matches **every** path, so your own routes go *before* it (anything after is unreachable). A `Host("mcp.example.com", …)` route changes the routing dimension, not the rules: the transport's own Host allowlist still runs first, and without the hostname in it, every request gets a `421`.

**Behind a TLS-terminating proxy.** TLS ends at nginx/caddy/the ingress; uvicorn serves plain HTTP behind it. Tell uvicorn to trust the proxy's `X-Forwarded-*` headers:

```console
uvicorn server:app --proxy-headers --forwarded-allow-ips='<proxy address>'
```

Without those flags, the app believes it is being served over `http://`, and any redirect it issues (the usual one: `/mcp` → `/mcp/`) points at `http://…`. The Python client refuses to follow an HTTPS endpoint down to plain HTTP and says so verbatim: `MCPError: Redirect to http://mcp.example.com/mcp/ not followed: it would downgrade this HTTPS endpoint to plain HTTP.` The client-side stopgap is configuring the exact final URL (slash included) so no redirect happens; the fix is the flags. `FORWARDED_ALLOW_IPS` is the environment-variable spelling — and `*` (trust every hop) is correct in exactly one topology: **when nothing but the proxy can reach uvicorn**. On a host where anything else can connect to the port, `*` lets a direct-to-port attacker forge `X-Forwarded-For` and be believed.

One more edge rule the transport page states for SSE: when initiating an SSE stream, servers **SHOULD** include `X-Accel-Buffering: no` in the response — the instruction to reverse proxies to disable response buffering so events arrive immediately instead of accumulating in a buffer. Streaming is a contract the whole path honors; a buffering proxy silently converts your stream into a very slow batch response.

### 4.3 Origin Validation and DNS Rebinding

The Streamable HTTP transport page states the local-security rules as numbered requirements: servers **MUST** validate the `Origin` header on all incoming connections to prevent DNS rebinding attacks (if the `Origin` header is present and invalid, servers **MUST** respond with `403 Forbidden` — and the body **MAY** comprise a JSON-RPC error response that has no `id`); when running locally, servers **SHOULD** bind only to localhost (`127.0.0.1`) rather than all interfaces (`0.0.0.0`); and servers **SHOULD** implement proper authentication for all connections. The attack these close: without them, a remote website can use DNS rebinding to interact with your *local* MCP server — it rebinds a DNS name to `127.0.0.1`, the browser's same-origin machinery is satisfied, and the page's JavaScript drives your tools.

The Python SDK implements this as **DNS-rebinding protection**, on by default, configured through `TransportSecuritySettings` (verified against the installed `mcp` 2.4.0: fields `enable_dns_rebinding_protection`, `allowed_hosts`, `allowed_origins`, `validate_host`, `validate_origin` — the first and last two default `True`). The behavior, per the deploy docs:

- **The default is the safest localhost answer.** `streamable_http_app()` cannot know which hostname it will be served behind, so with no `transport_security=` argument it arms the protection and accepts a request only if its `Host` header is `127.0.0.1:<port>`, `localhost:<port>`, or `[::1]:<port>` — with the `Origin` header (when present) required to be the `http://` form of the same.
- **Deployed behind a real hostname, that default rejects every request.** The check runs *before anything MCP-shaped* — your routes, your auth, your verifier are never consulted. The statuses: **`421 Misdirected Request`** ("Invalid Host header") for a Host not in the allowlist; **`403 Forbidden`** ("Invalid Origin header") for an invalid present Origin. The failure text is plain HTTP, not JSON-RPC, so the MCP client raises a generic transport error — the hostname it disliked appears only in the **server's log, as a single warning**. A freshly deployed server refusing every connection is a Host-allowlist problem until proven otherwise.
- **The fix is the allowlist.** `allowed_hosts` entries match exactly, apart from case: `"mcp.example.com"` matches the bare `Host` header and `"mcp.example.com:*"` matches any port — **list both**, or bare-header requests still fail. `allowed_origins` only matters for browsers (nothing else sends `Origin`); list each website's origin; whole-scheme entries work for extension schemes (`"moz-extension://*"`) but not for `http`/`https`.
- **What each flag switches off:** `validate_host=False` — legitimate *behind a reverse proxy that already controls the Host header* (replace `allowed_hosts=` with it; Origin is still checked). `validate_origin=False` — switches off **only** the Origin check; the spec *requires* Origin validation, so this is safe only when something else in the path really does it — otherwise any website can call the tools of a server with permissive CORS and no authentication. `enable_dns_rebinding_protection=False` — switches off **both** checks; only when something else checks both headers.
- **The trap that looks like a shortcut:** passing a non-localhost `host=` (e.g. `host="mcp.example.com"`) does **not** allowlist that hostname — it only stops the localhost default from arming the protection, leaving every Host and Origin accepted. Say what you mean with `transport_security=`.

### 4.4 Localhost Is Not a Lock

The authorization rules permit localhost redirect URIs (all redirect URIs **MUST** be localhost or HTTPS — `http://127.0.0.1:3000/callback` is legal). The Client ID Metadata Document security considerations state the residual risk plainly: CIMDs **cannot prevent localhost URL impersonation by themselves**. Any local process can listen on a localhost port; a malicious local client can register `http://localhost:3000/callback` just as your legitimate one did. The compensating controls, with keywords: authorization servers **MUST** clearly display the redirect URI hostname during authorization; they **SHOULD** display additional warnings for localhost-only redirect URIs; and they **MAY** require additional attestation mechanisms for enhanced security.

The engineering lesson generalizes past OAuth: a loopback listener is reachable by every process on the machine. "Only I can reach it" is a network statement, not a security control — your Season 01 boundary chapter made the same point, and the season project enforces it by keeping authentication on local HTTP servers too (the spec's third numbered rule: servers **SHOULD** implement proper authentication for all connections — no exception for localhost).

### 4.5 STDIO: Environment Credentials and Hygiene

The authorization specification draws the transport line explicitly: implementations using an HTTP-based transport **SHOULD** conform to the authorization specification; implementations using an **STDIO** transport **SHOULD NOT** follow this specification, and instead **retrieve credentials from the environment**. The reason is physics, not preference: the OAuth flow is a dance of headers, redirects, and browser prompts — and a pipe has none of them. There is no `Authorization` header on stdin; there is no URL to redirect to; the `TokenVerifier` machinery from chapter 04-03 is never consulted, and `get_access_token()` in a stdio-served handler is `None`. Running an OAuth dance over a channel that cannot carry it would be theater.

What the security boundary actually is for a stdio server: **the launching process.** The host (IDE, CLI, agent runtime) spawned the server, chose its executable, and composed its environment. Trust flows from that act — which makes the environment the credential channel and the composition rules the security controls:

- **Minimal environment.** The host passes exactly what the server needs (its upstream API key via an env var, `PATH`, `HOME` if required) — not its own full environment, and not secrets the server has no business seeing. A subprocess inherits the parent's environment by default; an explicit, minimal `-e`/`env=` is the discipline.
- **Never credentials in `argv`.** The full command line of every process is world-readable in the process list (`ps aux`); an `--api-key=sk-…` argument is a leak to every local user and every collector that snapshots process tables.
- **Never credentials in logs.** Your stdio server's stderr is relayed to the host's log pipeline; a token printed once is in every log store downstream. Structured logging with a scrubbing filter for known secret shapes is the season project's standard (chapter 04-08's audit trail builds on it).
- **Subprocess inheritance.** If *your* tool shells out (the Season 03 sandboxing discipline), the child inherits the environment you passed — including the upstream credential. For tools that must not see it, construct the child's environment explicitly minus the secret, per-call.

And the testing caveat that closes the loop: the in-memory `Client(mcp)` path from Season 03 — the pattern behind nearly every lab test in this academy — runs no transport at all. No HTTP, no headers, no TLS, no Host/Origin checks, no `Authorization` header, and `get_access_token()` returns `None`. It is blind to *everything in this chapter by construction*: correct for logic tests, useless for edge-security tests. The exercises make you drive the real HTTP path with a real (ephemeral, loopback-bound) server for exactly this reason — and the local HTTP server you stand up for those tests follows the spec's binding SHOULD: `127.0.0.1`, never `0.0.0.0`.

## 5. Fundamental Concepts

| Term | Definition |
|---|---|
| Every-request rule | The bearer token rides on *every* client→server request — exposure is continuous, not login-time |
| OAuth 2.1 §1.5 | All AS endpoints MUST be HTTPS; all redirect URIs MUST be localhost or HTTPS |
| TLS-terminating proxy | TLS ends at nginx/ingress; uvicorn serves plain HTTP behind it and must be told to trust `X-Forwarded-*` |
| `--proxy-headers` + `--forwarded-allow-ips` | The uvicorn pair; without them, redirects point at `http://` and the client refuses the downgrade |
| `FORWARDED_ALLOW_IPS='*'` | Trusts every hop — correct only when nothing but the proxy can reach uvicorn |
| Mounted-lifespan rule | A mounted sub-app's lifespan never runs; the host app must enter `mcp.session_manager.run()` itself |
| `TransportSecuritySettings` | The SDK's edge configuration: `allowed_hosts`, `allowed_origins`, `validate_host`, `validate_origin`, `enable_dns_rebinding_protection` |
| Default allowlist | `127.0.0.1:<port>`, `localhost:<port>`, `[::1]:<port>` — the safest localhost answer, rejects everything behind a real hostname |
| `421` vs `403` | Host not in allowlist → `421 Misdirected Request`; invalid present Origin → `403 Forbidden`; reason surfaces only in the server log |
| DNS rebinding | The attack Origin validation (a spec MUST) exists to stop: a rebound DNS name lets a remote page drive your local server |
| `X-Accel-Buffering: no` | The SHOULD that tells proxies not to buffer SSE streams |
| STDIO credential rule | Stdio servers SHOULD NOT follow the OAuth spec; retrieve credentials from the environment |
| Launching process | The real security boundary of a stdio server — it chose the executable and composed the environment |
| In-memory blindness | `Client(mcp)` runs no transport: no headers, no TLS, no edge checks, `get_access_token()` is `None` |

## 6. Technical Architecture

```
                  TLS TERMINATION TOPOLOGY (the standard deployment)
 ┌──────────┐  HTTPS   ┌─────────────┐  plain HTTP   ┌──────────────────────┐
 │  Client  │────────► │ nginx/caddy │──────────────►│ uvicorn (mcp app)    │
 └──────────┘          │  TLS, Host  │  X-Forwarded- │  --proxy-headers     │
                       │  rewriting  │  Proto/For    │  --forwarded-allow-  │
                       └─────────────┘               │  ips=<proxy>         │
                                                     │                      │
                                                     │ Host allowlist:      │
                                                     │  mcp.example.com     │
                                                     │  mcp.example.com:*   │
                                                     │ Origin allowlist:    │
                                                     │  https://app.…       │
                                                     │ lifespan: the host   │
                                                     │  app runs            │
                                                     │  session_manager.run │
                                                     └──────────────────────┘

 STDIO TOPOLOGY (the local model)
 ┌────────────┐  spawn argv[] (no secrets)  ┌──────────────────┐
 │ Host (IDE) │── env: MINIMAL + KEY ──────►│ stdio MCP server │
 │            │◄─ stdout: protocol frames ──│ stderr: logs     │
 └────────────┘  stdin: protocol frames     └──────────────────┘
   THE BOUNDARY: the launching process (it chose the executable,
   composed the environment) — not a header, not a token
```

## 7. Internal Execution Details

**Where the Host/Origin check runs.** In the ASGI middleware stack, *before* the `/mcp` route and long before any JSON-RPC dispatch, capability negotiation, or token verification. This ordering is why a `421` "looks like auth" but never is: auth code has not run. The check is also why the reason is log-only — the middleware answers with a plain-text HTTP status; there is no JSON-RPC id to attach a protocol error to (the spec's MAY for the `403` body allows a JSON-RPC error *with no id* precisely because an unauthenticated request may not have one).

**How `streamable_http_app()` composes.** It builds the route, wraps it in the transport-security middleware (armed by the `transport_security=` you pass, or the localhost default), and wires `session_manager.run()` into the returned Starlette's lifespan. The mount kills the lifespan wiring; the security middleware travels with the app (which is why the 421 appears even when you forgot the `transport_security=` argument — the default armed itself).

**Why the redirect happens at all.** The endpoint canonicalizes `/mcp` → `/mcp/` (trailing-slash) via redirect; the app constructs that redirect from what it believes its scheme is — `http://` unless the forwarded headers say otherwise. Hence the two-flag fix, and hence the stopgap of configuring the exact final URL on the client.

**The `FORWARDED_ALLOW_IPS` trust decision.** uvicorn trusts `X-Forwarded-*` only from the addresses in that setting. The proxy's address = correct. `*` = trust any hop = correct only when the port is unreachable except via the proxy (loopback binding, firewall, or a private network namespace). Every other configuration lets direct connections forge their forwarding headers — and the app will build redirects and logs on the forgery.

## 8. Diagrams

```
THE FAILURE YOU WILL MEET (and its two causes)
 client ── HTTPS ──► proxy ── http ──► uvicorn(mcp app, no transport_security=)
                                            │ Host: mcp.example.com ∉ {127.0.0.1:p,
                                            │       localhost:p, [::1]:p}
                                            ▼
                                   421 Misdirected Request
                                   "Invalid Host header"
                                   (reason: server log ONLY — one warning line)

 client ── HTTPS ──► proxy ── http ──► uvicorn (no --proxy-headers)
                                            │ redirect /mcp → http://…/mcp/
                                            ▼
                       MCPError: Redirect to http://… not followed:
                       it would downgrade this HTTPS endpoint to plain HTTP.

MOUNTED-LIFESPAN BUG
 FastAPI(  lifespan: ❌ never enters session_manager.run() )
   └── Mount("/", streamable_http_app())   ← its internal lifespan: DEAD CODE
 first /mcp request → RuntimeError (session manager not running)
 fix: host app's lifespan enters `async with mcp.session_manager.run():`
```

## 9. Code Examples

### 9.1 The complete edge: FastAPI host, TLS proxy, correct allowlist

```python
"""server.py — the deployment from quiz 04-04 Q10, fixed.

Every defect repaired: the lifespan wiring, the transport-security
allowlist (bare + port-wildcard entries), and the X-Accel-Buffering
concern handled by the SDK's SSE responses (SHOULD per the spec).
"""
from __future__ import annotations

from contextlib import asynccontextmanager
from typing import AsyncIterator

from fastapi import FastAPI

from mcp.server import MCPServer
from mcp.server.auth.settings import AuthSettings
from mcp.server.transport_security import TransportSecuritySettings

mcp = MCPServer(
    "Notes",
    auth=AuthSettings(
        issuer_url="https://auth.example.com/",
        resource_server_url="https://notes.internal.example/mcp",
        required_scopes=["notes:read"],
    ),
    token_verifier=Verifier(),          # chapter 04-03's JwksTokenVerifier
)

security = TransportSecuritySettings(
    # BOTH entries: bare header match AND any-port match — the quiz's
    # (a) trap is fixing only one of them.
    allowed_hosts=["notes.internal.example", "notes.internal.example:*"],
    # Browsers only; nothing else sends Origin. List each real origin.
    allowed_origins=["https://app.internal.example"],
)

app = FastAPI(lifespan=lifespan := None)  # placeholder; defined below


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    # THE mounted-lifespan fix — "the line everyone forgets":
    async with mcp.session_manager.run():
        yield


app = FastAPI(lifespan=lifespan)


@app.get("/health")
def health() -> dict[str, bool]:
    return {"ok": True}


# Mount LAST: Mount("/") matches every path; your routes go before it.
app.mount("/", mcp.streamable_http_app(transport_security=security))
```

```text
# deploy.sh — the uvicorn half of the fix:
uvicorn server:app --host 127.0.0.1 --port 8000 \
    --proxy-headers --forwarded-allow-ips='127.0.0.1'
# (proxy and app share the host; the proxy is the only thing that
#  can reach 127.0.0.1:8000 — which is also what makes it safe.
#  --host 127.0.0.1 satisfies the spec's SHOULD; 0.0.0.0 would open
#  a plain-HTTP bypass around the proxy and its TLS.)
```

### 9.2 The edge decision table, as code

```python
"""Choosing the TransportSecuritySettings for four real topologies."""
from mcp.server.transport_security import TransportSecuritySettings

# 1. Local development (the default — write it explicitly if you like):
local = TransportSecuritySettings()  # 127.0.0.1:p, localhost:p, [::1]:p

# 2. Public hostname, browsers among the clients:
public = TransportSecuritySettings(
    allowed_hosts=["mcp.example.com", "mcp.example.com:*"],
    allowed_origins=["https://app.example.com"],
)

# 3. Behind a proxy that OWNS the Host header (it rewrites it):
proxied = TransportSecuritySettings(
    validate_host=False,                       # the proxy's job now
    allowed_origins=["https://app.example.com"]  # Origin: still ours
)

# 4. Something else validates BOTH headers (edge appliance):
delegated = TransportSecuritySettings(enable_dns_rebinding_protection=False)

# Never: passing host="mcp.example.com" to run()/streamable_http_app()
# expecting an allowlist — it disarms the default and accepts anything.
```

### 9.3 STDIO hygiene: the environment is the credential channel

```python
"""The host side of the STDIO boundary — minimal, explicit, no argv secrets."""
import os
import subprocess

def launch_logsearch(data_dir: str, upstream_key: str) -> subprocess.Popen:
    """Spawn a stdio MCP server with exactly the environment it needs."""
    child_env = {                     # MINIMAL: constructed, not inherited
        "PATH": os.environ["PATH"],
        "LOGSEARCH_DATA_DIR": data_dir,
        "UPSTREAM_API_KEY": upstream_key,   # env var, never argv
    }
    return subprocess.Popen(          # argv: no secrets — the process list is
        [                             # world-readable (ps aux)
            "logsearch-mcp",
            "--data-dir", data_dir,   # non-secret config is fine in argv
        ],
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        env=child_env,                # NOT the default inheritance
    )

# Inside the server: read it from the environment (the spec's rule) —
#   key = os.environ["UPSTREAM_API_KEY"]
# Never: log it, echo it in an error, or pass it to a child process
# that does not need it. A tool that shells out gets a constructed env:
#   subprocess.run(["cmd"], env={k: v for k, v in os.environ.items()
#                                if k != "UPSTREAM_API_KEY"})
```

## 10. Practical Engineering Scenarios

**Scenario — the fleet's TLS edge.** monitoring-mcp goes behind the shared ingress: TLS at the edge, `--proxy-headers --forwarded-allow-ips=<ingress-pod-ip>` on uvicorn, `TransportSecuritySettings(allowed_hosts=["metrics.internal", "metrics.internal:*"])`, the app's lifespan running `session_manager.run()`. The security test suite (chapter 04-11's CI stage) drives a real loopback HTTP server through the same middleware stack: a request with a foreign `Host` gets `421`; a browser-shaped request with a foreign `Origin` gets `403`; the plain-HTTP port is reachable only from the ingress address. The in-process tests keep testing logic; the edge tests test the edge.

**Scenario — the local tool with an upstream key.** A stdio logsearch server needs a SaaS API key. The host's config stores the key, launches the server with `env={"PATH": …, "API_KEY": key}` and a secret-free argv. The server logs through stdlib logging to stderr with a scrubbing filter on `sk-`-shaped values; the one tool that shells out to a formatter constructs the child's environment minus the key. The quiz's Q9 in production form.

## 11. Common Mistakes

1. **"Base64/JSON is opaque enough."** It is not encryption; the bearer token crosses in cleartext on every request.
2. **Forgetting `--proxy-headers`** behind a TLS proxy — the downgrade-refusal redirect error that looks like a client bug.
3. **`FORWARDED_ALLOW_IPS='*'` as a convenient default** — correct in exactly one topology (proxy-only reachability); everywhere else it trusts forgeries.
4. **Mounting `streamable_http_app()` without the host lifespan** — first request dies in `RuntimeError` (session manager), and the natural misdiagnosis is routing or auth.
5. **Deploying behind a hostname with no `transport_security=`** — every request `421`, and the reason only in the server's log.
6. **Allowlisting only the bare hostname** — `"mcp.example.com"` without `"mcp.example.com:*"` fails requests whose `Host` carries a port.
7. **`validate_origin=False` "because the proxy checks headers."** The spec requires Origin validation; only legitimate if the proxy genuinely does it — otherwise any website drives your tools.
8. **Expecting `host="mcp.example.com"` to allowlist** — it disarms the default instead; the opposite of what you wanted.
9. **`--host 0.0.0.0` behind a proxy** — violates the binding SHOULD and opens a plain-HTTP bypass around TLS.
10. **Credentials in `argv`** — the process list is world-readable.
11. **Assuming the in-memory `Client(mcp)` tests exercise auth/TLS/edge checks** — they run no transport at all; `get_access_token()` is `None` there.

## 12. Security Implications

This chapter is itself a security chapter: the TLS rules close the confidentiality hole under chapters 04-02/04-03's tokens; the Host/Origin machinery closes DNS rebinding (a remote website driving your *local* server — the spec's own motivating attack); the localhost rules acknowledge that loopback is process-shared; and the STDIO environment model makes the launch boundary explicit. The unifying discipline: **every "the proxy handles it" belief must name the exact check, in which component, or it does not exist** — the quiz's central lesson, and the threat model's 04-01 answer to "who validates what."

## 13. Performance Considerations

- TLS termination at the proxy is the standard performance pattern (session resumption, HTTP/2 at the edge, cheap plain-HTTP last hop) — the flags are not a workaround for a wrong design; they *are* the design.
- `X-Accel-Buffering: no` is a latency control as much as a correctness one: buffered SSE turns streaming responses into batch deliveries; token-level latency collapses.
- Host/Origin checks are constant-time header comparisons — never a bottleneck; keep them first in the stack (they already are).
- The mounted-lifespan bug has a performance twin: a host app that enters `session_manager.run()` *twice* (its own lifespan plus a stray copy) doubles background work — enter it exactly once, at the top of the stack.

## 14. Engineering Trade-offs

| Decision | Wins | Costs |
|---|---|---|
| TLS at the proxy vs end-to-end | Standard tooling, cert automation, HTTP/2 at edge | One plain-HTTP hop to trust (hence `--forwarded-allow-ips` discipline) |
| `validate_host=False` behind proxy | No duplicate Host config | Requires the proxy to actually own/rewrite Host — a named dependency |
| Broad `allowed_origins` | Any web client works | Every listed origin can drive the server (with permissive CORS) |
| STDIO env credentials | No OAuth theater; matches pipe physics | Secret lives in the host's process environment — compose it minimally |
| In-memory `Client(mcp)` tests | Fast, deterministic logic tests | Blind to the entire edge — needs an HTTP-path test companion |

## 15. Official References

All MCP citations are the `2026-07-28` revision; SDK behavior is pinned `mcp` 2.4.0. Spec pages verified 2026-12-22 via the official GitHub repository (`modelcontextprotocol/modelcontextprotocol`), per the academy's site-vs-repo convention.

- MCP Streamable HTTP transport — security requirements (Origin/DNS rebinding MUST, 403 + no-id body MAY, 127.0.0.1 binding SHOULD, authentication SHOULD, `X-Accel-Buffering: no` SHOULD): https://modelcontextprotocol.io/specification/2026-07-28/basic/transports/streamable-http
- MCP authorization — security considerations (OAuth 2.1 §1.5 MUSTs: HTTPS endpoints, localhost-or-HTTPS redirect URIs; PKCE MUST; CIMD localhost display rules): https://modelcontextprotocol.io/specification/2026-07-28/basic/authorization/security-considerations
- MCP authorization — STDIO rule ("STDIO… SHOULD NOT follow this specification, and instead retrieve credentials from the environment"): https://modelcontextprotocol.io/specification/2026-07-28/basic/authorization
- OAuth 2.1 (draft-ietf-oauth-v2-1-13) §1.5 Communication Security: https://datatracker.ietf.org/doc/html/draft-ietf-oauth-v2-1-13#section-1.5
- Python SDK — Deploy & scale (Host allowlist, 421/403 semantics, `TransportSecuritySettings`, TLS-proxy flags, `FORWARDED_ALLOW_IPS`): https://py.sdk.modelcontextprotocol.io/run/deploy/
- Python SDK — ASGI integration (the mounted-lifespan rule, `Mount("/")` route ordering, `Host()` routing): https://py.sdk.modelcontextprotocol.io/run/asgi/
- Season 02 lesson 02-11 (the transport mechanics this chapter hardens): `seasons/season-02/lessons/02-11-transports-stdio-and-streamable-http.md`

## 16. Practical Exercises

Full set in `exercises/exercise-04-04.md`. Highlights:

1. **The 421, reproduced** — stand up the SDK app behind a non-localhost Host and watch every request fail; read the one warning line; fix it with both allowlist entries.
2. **The downgrade refusal, reproduced** — the missing `--proxy-headers` failure, verbatim, then fixed.
3. **Debug: the mounted app** — the quiz Q10 deployment, both defects, exact symptoms.
4. **Design: the fleet's edge** — the full edge specification for monitoring-mcp behind your ingress.

## 17. Knowledge Review

1. **Q:** Why is bearer-token exposure "continuous" rather than login-time? **A:** The spec puts `Authorization: Bearer` on *every* client→server request (and MUST NOTs it into query strings) — every plaintext hop exposes a working, replayable token, on every request.
2. **Q:** A freshly deployed server refuses every connection. What do you check first, and why? **A:** The Host allowlist — the default is localhost-only, the check runs before anything MCP-shaped (including auth), and the reason surfaces only as a server-log warning. `transport_security=` with both host entries is the fix.
3. **Q:** What exactly does mounting `streamable_http_app()` break, and what is the fix? **A:** A mounted sub-app's lifespan never runs, so `session_manager.run()` never starts; the host app must enter it in its own lifespan — "the line everyone forgets."
4. **Q:** Why SHOULD a stdio server not run the OAuth flow? **A:** A pipe carries no headers, no redirects, no browser prompts — the flow's machinery has nothing to ride on; the verifier is never consulted and `get_access_token()` is `None`. The real boundary is the launching process; the environment is the credential channel.
5. **Q:** When is `FORWARDED_ALLOW_IPS='*'` correct? **A:** Only when nothing but the proxy can reach uvicorn — otherwise direct connections forge `X-Forwarded-*` and the app builds redirects and logs on the forgery.

## 18. Chapter Examination

Take the closed-book quiz: `assessments/season-04/quizzes/quiz-04-04.md` (100 points, pass ≥ 80). This chapter has no notebook — its material is exercised through the exercise set and the season project's edge configuration.
