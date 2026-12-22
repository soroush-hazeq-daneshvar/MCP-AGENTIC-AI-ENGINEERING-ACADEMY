# Season 04 — Exercise 04-04: TLS, Edge Security, and Local Hardening

**Lesson:** `seasons/season-04/lessons/04-04-tls-edge-security-local-hardening.md`
**Est. total time:** 4–6 hours
**Stack:** Python 3.12, `mcp[cli]` 2.4.0, uvicorn, httpx, pytest. Offline
(loopback only); nginx optional for Exercise 3 (any reverse proxy you
operate works — the mechanics are identical). No paid APIs.

Work against a small SDK server you stand up for these exercises (the
monitoring-mcp shape is fine). Every exercise drives the **real HTTP
path** — the in-process `Client(mcp)` pattern is explicitly *wrong*
here (§4.5's blindness).

---

## Exercise 1: Reproduce the 421 (45–60 min)

Stand up `streamable_http_app()` **without** `transport_security=`, serve
it with uvicorn on `127.0.0.1:<ephemeral>`, and drive it with httpx
sending `Host: mcp.example.com`:

1. Capture the exact status and body. Confirm it is `421` with plain
   text ("Invalid Host header") — **not** a JSON-RPC error.
2. Confirm the reason appears in the **server's** log (uvicorn's output)
   as a single warning line, and nowhere on the client side.
3. Fix it with `TransportSecuritySettings(allowed_hosts=["mcp.example.com", "mcp.example.com:*"])`
   — and demonstrate why **both** entries are needed: with only the bare
   entry, a request with `Host: mcp.example.com:8000` still fails.

**Acceptance:** a pytest with three cases (before-fix 421, after-fix
bare-Host 200-path, after-fix ported-Host with only the bare entry still
421); the log-warning observation written into a short findings note.

---

## Exercise 2: Reproduce the downgrade refusal (45 min)

Two loopback servers, chained with httpx as the "proxy":

1. Serve the app with **plain uvicorn** (no `--proxy-headers`), and make
   the app issue its canonical redirect (`/mcp` → `/mcp/` — request
   without the trailing slash). Simulate the client's perspective: it
   believes the endpoint is `https://…` (assert the refusal logic: an
   `https` endpoint must not follow a redirect to `http://`).
2. Re-run uvicorn with `--proxy-headers --forwarded-allow-ips=127.0.0.1`
   and an `X-Forwarded-Proto: https` header from your "proxy" — the
   redirect now points at `https://…` and is followed.
3. Write the one-sentence rule for `FORWARDED_ALLOW_IPS='*'` and the
   topology that makes it correct.

**Acceptance:** the refusal reproduced (with the verbatim error text
from §4.2), the flags' fix demonstrated, and the `*`-rule stated with
its single correct topology.

---

## Exercise 3: Debug — the quiz's deployment (60 min)

Here is quiz 04-04 Q10's deployment (both defects intact, plus the
third from part (c)):

```python
# server.py
mcp = MCPServer("Notes", auth=AuthSettings(
    issuer_url="https://auth.example.com/",
    resource_server_url="https://notes.internal.example/mcp",
    required_scopes=["notes:read"],
), token_verifier=Verifier())

app = FastAPI()

@app.get("/health")
def health():
    return {"ok": True}

app.mount("/", mcp.streamable_http_app())     # no lifespan wiring, no transport_security
```

```text
uvicorn server:app --host 0.0.0.0 --port 8000
```

**Task:** fix it completely, in the order the failures would actually
appear, and prove each fix with a test:

1. **The 421** (it hits first — before the lifespan bug can): add the
   `TransportSecuritySettings` with both host entries.
2. **The RuntimeError on the first `/mcp` request** (the mounted
   lifespan): wire the host app's lifespan to enter
   `mcp.session_manager.run()`.
3. **`--host 0.0.0.0`**: change to `127.0.0.1` and state the spec's
   SHOULD it violated, plus the concrete plain-HTTP bypass it opened in
   this topology.
4. **The missing proxy flags** (part (b)): the
   `MCPError: Redirect to http://… not followed` message — add
   `--proxy-headers --forwarded-allow-ips='<proxy>'`.

**Acceptance:** all four fixes applied and each demonstrated by a test
that fails before the fix and passes after; a comment above each fix
naming the rule (§4.2 lifespan / §4.3 allowlist / §4.3 binding SHOULD /
§4.2 proxy flags).

---

## Exercise 4: The STDIO hygiene harness (60–90 min)

Build the host-side launcher from §9.3 as a tested component:

1. `launch_server(exe: str, args: list[str], env: dict[str, str])`
   — constructs a minimal child environment, never puts secrets in
   argv, and asserts the invariant at construction time (no value in
   `env` whose key is not in an allowlist; no `args` entry matching a
   secret-shape regex).
2. A scrubbing log filter: `SecretScrubber(patterns=[r"sk-[A-Za-z0-9]+", …])`
   as a `logging.Filter` that replaces matches with `***` — tested by
   logging a poisoned message and asserting the output is clean.
3. A child-env sanitizer for tools that shell out:
   `env_minus(source: dict, drop: list[str]) -> dict` — tested with a
   source containing `UPSTREAM_API_KEY` and a drop list containing it.
4. The blindness proof: connect `Client(mcp)` in-process to a server
   whose handler calls `get_access_token()`, and assert it returns
   `None` — the one-line demonstration of §4.5's testing caveat.

**Acceptance:** pytest suite covering all four; the invariants
documented in the module docstring as the hygiene rules from §4.5.

---

## Exercise 5: Design — the fleet's edge (45–60 min)

Write the edge specification for monitoring-mcp behind your real (or
hypothetical) ingress — one page, `edge-spec.md`:

| Field | Your decision |
|---|---|
| TLS termination point | (proxy / end-to-end; why) |
| uvicorn flags | (exact command line) |
| `FORWARDED_ALLOW_IPS` | (exact value; the topology argument) |
| `TransportSecuritySettings` | (exact settings; both host entries; which origins) |
| Host/Origin ownership | (which component validates each, by name) |
| Binding | (`--host` value; the SHOULD it satisfies) |
| SSE path | (the `X-Accel-Buffering` story through your proxy) |
| The one-sentence `*` rule | (when it would be correct here) |

**Acceptance:** every row filled with a *named component* and an exact
value (not "the proxy handles it"); the spec's three numbered rules
from §4.3 quoted with their keywords where they apply.

---

## Exercise 6 (stretch): 403 with no id (30 min)

The spec's MAY: a `403` for an invalid present `Origin` **may** carry a
JSON-RPC error body **with no `id`**. Craft a browser-shaped request
(`Origin: https://evil.example`) against your exercise-1 server and:

1. Confirm the `403`.
2. Inspect the body: is the SDK's implementation using the MAY (a
   JSON-RPC error with no `id`), plain text, or empty? Record what you
   find — and reconcile it with the spec's wording (the body MAY be a
   JSON-RPC error with no id; other bodies are not forbidden).
3. State why an *absent* Origin is not a 403 (the rule fires on
   "present and invalid" — nothing non-browser sends Origin).

**Acceptance:** the three observations, each with the exact request and
response you used.
