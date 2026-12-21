# Answer Key — Quiz 04-04

**Chapter:** 04-04 TLS, Edge Security, and Local Hardening · **Total:** 100 points · **Pass:** ≥ 80
**Lesson:** `seasons/season-04/lessons/04-04-tls-edge-security-local-hardening.md`

---

## Section A — Multiple Choice (5 points each)

### Q1 — Correct: C

**Why:** The authorization spec requires the `Authorization: Bearer` header on **every** HTTP request from client to server, and **MUST NOT** puts the token in the URI query string — so a plaintext hop exposes a working, replayable token continuously, plus every JSON-RPC request and response body. The OAuth 2.1 communication-security rules (all AS endpoints **MUST** be HTTPS; all redirect URIs **MUST** be localhost or HTTPS) exist to close exactly this. **Trap:** A confuses encoding with confidentiality (base64 is not encryption); B invents a safe window; D claims tokens are connection-bound — bearer tokens are replayable by possession. **Lesson:** §What Leaks Without TLS.

### Q2 — Correct: A

**Why:** `streamable_http_app()` wires `session_manager.run()` into the lifespan of the Starlette app it returns — but **a mounted sub-application's lifespan never runs**. Mount it in FastAPI and that built-in lifespan is dead code; the host app must enter `async with mcp.session_manager.run():` in its own lifespan. Without it the route resolves, the server starts, and the first `/mcp` request fails with exactly this `RuntimeError`. **Trap:** C blames route ordering — `Mount("/")` does match every path, but the stated error is the session manager, which route reordering cannot fix; B names a legacy-only knob; D invents an auth prerequisite. **Lesson:** §The ASGI Path and the Reverse Proxy.

### Q3 — Correct: B

**Why:** The Streamable HTTP page states it as three numbered rules: servers **MUST** validate the `Origin` header on all incoming connections to prevent DNS-rebinding attacks (an invalid present `Origin` gets **403 Forbidden**, with the body MAY being a JSON-RPC error with no `id`); when running locally, servers **SHOULD** bind only to `127.0.0.1` rather than `0.0.0.0`; and servers **SHOULD** implement proper authentication. B reproduces the first two with correct keywords. **Trap:** A downgrades MUST to SHOULD and mis-files the status code; C invents a per-client cache; D hands a server-side MUST to the browser's CORS machinery. **Lesson:** §Origin Validation and DNS Rebinding.

### Q4 — Correct: A

**Why:** With no `transport_security=`, the app arms DNS-rebinding protection with the safest allowlist: `Host` must be `127.0.0.1:<port>`, `localhost:<port>`, or `[::1]:<port>`. Behind `mcp.example.com`, every request — including plain `curl` — gets **421 Misdirected Request** ("Invalid Host header"), the check runs before anything MCP-shaped, and the hostname it disliked appears only as a single warning in the server's log. A freshly deployed server refusing every connection is a Host-allowlist issue until proven otherwise. **Trap:** B assumes hostname auto-detection the SDK explicitly disclaims; C names the *Origin* failure (403) — nothing non-browser sends Origin; D is the legacy-session failure. **Lesson:** §Origin Validation and DNS Rebinding; SDK `docs_run_deploy.md`.

### Q5 — Correct: D

**Why:** `validate_origin=False` switches off only the Origin check. The transport page **requires** servers to validate `Origin` (the DNS-rebinding MUST), so disabling it is legitimate only when something else in the path actually performs the check; the SDK docs warn that otherwise any website can call the tools of a server with permissive CORS and no authentication. **Trap:** A leans on browser CORS, which does not stop a malicious page from *sending* the request (it stops reading the response; with permissive CORS, not even that); B confuses the two flags — `enable_dns_rebinding_protection=False` is what switches off both; D invents a method-scoped protection. **Lesson:** §Origin Validation and DNS Rebinding; SDK `docs_run_deploy.md`.

### Q6 — Correct: B

**Why:** The CIMD security considerations say it outright: Client ID Metadata Documents **cannot prevent localhost URL impersonation by themselves**. Authorization servers **MUST** clearly display the redirect URI hostname during authorization, **SHOULD** display additional warnings for localhost-only redirect URIs, and **MAY** require additional attestation mechanisms. Localhost redirect URIs are permitted (the rules allow localhost or HTTPS), but any local process can listen on a localhost port, so the hostname display is the user's defense. **Trap:** A assumes a physical locality guarantee; C forbids what the rules allow (D reverses it); D reframes a security note as performance. **Lesson:** §Localhost Is Not a Lock.

---

## Section B — Short Answer (15 points each)

### Q7 — Reference answer

**What leaks without TLS:** the `Authorization: Bearer` header on *every* request (the spec puts it on each one — the exposure is continuous, not per-login); every JSON-RPC request and response body (tool arguments, results, resource contents); authorization codes traveling on redirect URIs during the flow; and — a distinct, server-side path — tokens cached or logged by client or server (the token-theft section of the security considerations). **OAuth 2.1 communication security (keywords):** all authorization server endpoints **MUST** be served over HTTPS; all redirect URIs **MUST** be either `localhost` or use HTTPS. **TLS-terminating proxy:** run uvicorn with `--proxy-headers --forwarded-allow-ips='<proxy address>'` (env spelling `FORWARDED_ALLOW_IPS`); without it the app believes it serves `http://`, its `/mcp` → `/mcp/` redirect points at `http://…`, and the Python client refuses to follow an HTTPS endpoint down to plain HTTP. `FORWARDED_ALLOW_IPS='*'` trusts every hop and is right only when nothing but the proxy can reach uvicorn — otherwise any client can spoof `X-Forwarded-*` and rewrite what the app believes about its own scheme.

**Grading guide:** 15 pts — four leak items incl. the every-request rule (5), the two MUSTs (4), the two flags + the failure symptom (4), the `*` topology caveat (2). **Common traps:** "tokens only cross at login"; forgetting the server-side cached/logged path; treating `*` as a convenient default. **Lesson:** §What Leaks Without TLS; §The ASGI Path and the Reverse Proxy.

### Q8 — Reference answer

`streamable_http_app()` returns a **Starlette application** (an ASGI app) with one route — `/mcp` — and a lifespan that starts `mcp.session_manager`. Mounting it (in Starlette via `Mount`/`Host`, in FastAPI via `app.mount`) makes it part of a bigger app, but **a mounted sub-app's lifespan never runs**, so the host's lifespan must enter `async with mcp.session_manager.run():` (with an `AsyncExitStack` for multiple servers) — the two-part fix: mount + wire the session manager into the host lifespan. **Transport security:** the default allowlist is localhost-only (`127.0.0.1:<port>`, `localhost:<port>`, `[::1]:<port>`; `Origin`, when present, must be the `http://` form of the same), armed because the app cannot know its real hostname. Deployed, a `Host` outside the allowlist → **421 Misdirected Request** ("Invalid Host header"); an `Origin` outside the allowlist → **403 Forbidden** — and in both cases the reason surfaces only in the server's log, not in the client's error. `transport_security=TransportSecuritySettings(allowed_hosts=[...])` entries match exactly apart from case (`"mcp.example.com"` for the bare Host, `"mcp.example.com:*"` for any port — list both); `allowed_origins` matters only for browsers. `validate_host=False` is legitimate **behind a reverse proxy that already controls the Host header** (Origin still checked). For SSE, servers **SHOULD** include `X-Accel-Buffering: no` so reverse proxies (e.g., nginx) do not buffer events and break the real-time delivery of streams.

**Grading guide:** 15 pts — Starlette/ASGI + one route (2), the mounted-lifespan rule + fix (4), default allowlist + 421/403 with log-only detail (4), allowed_hosts matching rules + when validate_host=False is right (3), `X-Accel-Buffering: no` with SHOULD (2). **Common traps:** "the mount runs the lifespan"; believing the client sees *why* a 421 happened; omitting the port-wildcard entry. **Lesson:** §The ASGI Path and the Reverse Proxy.

### Q9 — Reference answer

The authorization spec tells STDIO implementations **SHOULD NOT** to follow the authorization specification and instead to retrieve credentials from the environment, because a pipe has no `Authorization` header — there is no HTTP request for the auth middleware to intercept, `token_verifier` is never consulted, and `get_access_token()` is always `None`. The real boundary for a stdio server is **the process that launched it**: whoever controls the host controls the environment, the arguments, and the lifecycle. Hygiene rules: the host passes only the environment the server needs (one upstream credential in one variable, not a dump of the parent environment); secrets never go in `argv` (visible in process listings to every local user); secrets are never logged (no `env` dumps, no echo of the credential variable in error paths — the SDK docs' rule is read `client_secret` from the environment or a secret manager, never from source control, and never print it); subprocesses the server spawns do not inherit more than they need (scrub the environment before `exec`). The in-memory `Client(mcp)` connects straight to the server object and skips the HTTP layer entirely — authorization included — so tests see no auth behavior; and the same blindness applies to stdio: no header, no check. For local *HTTP* servers, the spec's SHOULD: bind only `127.0.0.1`, not `0.0.0.0`.

**Grading guide:** 15 pts — SHOULD NOT + why (pipe has no header; verifier never consulted; `get_access_token()` is `None`) (5), the launching process as boundary (2), three hygiene rules (4 — argv/logging/inheritance or minimal-env), in-memory client + stdio blindness (2), bind-127.0.0.1 SHOULD (2). **Common traps:** "stdio uses a special token format"; putting the credential in argv for convenience; assuming the in-memory test client exercises auth. **Lesson:** §STDIO: Environment Credentials and Hygiene.

---

## Section C — Code Comprehension (25 points)

### Q10 — Reference answer

**(a) Two guaranteed-failure defects:**

1. **No `transport_security=`** → the default localhost Host allowlist is armed, and the deployed hostname `notes.internal.example` is not in it. Every request — including the valid, correctly authenticated one — gets `421 Misdirected Request` ("Invalid Host header"); the check runs before anything MCP-shaped, and the reason appears only as a warning in the server's log. Fix: `TransportSecuritySettings(allowed_hosts=["notes.internal.example", "notes.internal.example:*"], allowed_origins=[...])` (or `validate_host=False` if nginx controls Host — Origin still checked).
2. **No host-lifespan wiring** → the app is mounted, and a mounted sub-application's lifespan never runs, so `mcp.session_manager.run()` is never entered. The server starts and `/mcp` routes, but the first request fails with `RuntimeError: Task group is not initialized. Make sure to use run().` Fix: give the FastAPI app a lifespan that enters `async with mcp.session_manager.run():` and yield.

**(b)** Missing: uvicorn's proxy-header trust — `--proxy-headers --forwarded-allow-ips='127.0.0.1'` (the proxy's address; env spelling `FORWARDED_ALLOW_IPS`). Without it the app believes it serves plain `http://`, so its `/mcp` → `/mcp/` redirect points at `http://notes.internal.example/mcp/`, and the Python client refuses to follow it because it would downgrade an HTTPS endpoint to plain HTTP. The component at fault is the **uvicorn invocation in `deploy.sh`** (the nginx side forwards normally; the app must be told to trust it). The stopgap is configuring the exact URL including the trailing slash so no redirect happens; the fix is the flag.

**(c)** The violated rule: "When running locally, servers **SHOULD** bind only to localhost (127.0.0.1) rather than all network interfaces (0.0.0.0)." In this topology the only intended client of uvicorn is the nginx proxy on the same box, so `--host 0.0.0.0` binds every interface — and since uvicorn serves **plain HTTP**, any host that can reach port 8000 bypasses TLS, the proxy, and its controls entirely, presenting the bearer-token-exposure surface from Q1 directly to the network. Fix: `--host 127.0.0.1` (the proxy connects locally).

**Grading guide:** (a) 10 pts — 5 per defect: exact symptom (421 with the log-only detail / the exact RuntimeError) + the fix. (b) 8 pts — the two flags or `FORWARDED_ALLOW_IPS` (4), the http-redirect/downgrade-refusal mechanics (3), component identified as the uvicorn line (1). (c) 7 pts — the SHOULD quoted or closely restated (3), the concrete plain-HTTP bypass of proxy and TLS (4). **Common traps:** blaming auth for the 421 (the Host check runs before auth is consulted); "fix" for (a) that only passes `allowed_hosts` without the port-wildcard entry (bare-header requests would still fail); answering (b) with an nginx change alone. **Lesson:** §The ASGI Path and the Reverse Proxy; §Origin Validation and DNS Rebinding; §What Leaks Without TLS.

---
*End of answer key.*
