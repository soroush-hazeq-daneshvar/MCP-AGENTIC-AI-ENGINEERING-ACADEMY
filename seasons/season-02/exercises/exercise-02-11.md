# Season 02 — Exercise 02-11: Transports — STDIO and Streamable HTTP

**Lesson:** `seasons/season-02/lessons/02-11-transports-stdio-and-streamable-http.md`
**Est. total time:** 4.5–6 hours
**Stack:** Python 3.12, httpx, pytest — no MCP SDK (raw protocol only)

---

## Exercise 1: stdio binding end to end (60 min)

Implement server + client over a subprocess (stdio spec, rev `2026-07-28`).

**Server requirements:**

- Read newline-delimited JSON-RPC from stdin; write responses/notifications to
  stdout; **never** write a JSON-RPC request to stdout; log to stderr.
- One `print()`-free code path for protocol output (use a single writer function;
  add a test that greps your own source for bare `print(` if you dare).
- EOF on stdin → drain pending writes → exit within 1 s (servers SHOULD exit
  promptly).
- `notifications/cancelled {requestId}` cancels in-flight work; no response is sent
  for the cancelled request.

**Client requirements:**

- Spawn the server (`sys.executable -m yourserver`), own the lifecycle.
- Implement the shutdown ladder: close stdin → wait 2 s → SIGTERM → wait 2 s →
  SIGKILL; assert the well-behaved server exits at step 1.
- Frame every request with a newline; parse responses by line.

**Acceptance criteria (pytest):**

1. `server/discover` round trip returns `supportedVersions` containing
   `"2026-07-28"`.
2. A tool call with a `progressToken` produces `notifications/progress` frames
   followed by the response, all on stdout lines.
3. Cancellation: response never arrives for the cancelled id (timeout 300 ms).
4. Shutdown: server exit code 0, no SIGTERM needed.
5. A deliberately crashing request (bad handler) does not kill the process — the
   next request still works (unexpected termination is the *client's* restart
   problem, not an invitation for the server to die on one bad request).

**Hint:** write the server as a module (`python -m`), not a script string, so the
test suite can spawn it cleanly. Use `asyncio` or plain blocking I/O — but one
writer, one reader, always.

---

## Exercise 2: Modern Streamable HTTP server (60 min)

Implement the `2026-07-28` server (Streamable HTTP spec): single endpoint,
POST-only, JSON-or-SSE, header validation, Origin check, disconnect-as-cancellation.
Raw asyncio or any stdlib HTTP layer you built in Season 01 — **no web frameworks
beyond what Season 01 allowed** (stdlib `http.server`/asyncio, or httpx only for the
client side).

**Starter sketch:**

```python
async def handle(self, method: str, path: str, headers: dict[str, str],
                 body: bytes) -> tuple[int, dict[str, str], bytes | AsyncIterator[bytes]]:
    ...
```

**Requirements (each maps to a spec sentence):**

- `Origin` present and not in the allowlist → `403` with a JSON-RPC error body
  without `id` (MUST validate Origin).
- Request body must be a single JSON-RPC request or notification (MUST).
- Notification body → `202 Accepted`, no body (server accepts).
- Request without required `_meta` fields → `400` with `-32602`.
- `MCP-Protocol-Version` header missing or ≠ body `_meta` version → `400` +
  `-32020 HeaderMismatch`.
- `Mcp-Method` missing/≠ body method → `400` + `-32020`.
- `Mcp-Name` required for `tools/call` / `resources/read` / `prompts/get`; mismatch
  → `400` + `-32020`.
- Unsupported version (e.g. `1999-01-01`) → `400` + `-32022` with
  `data.supported`.
- Unknown method → `404` + JSON-RPC error `-32601` in the body.
- A request with `progressToken` → SSE response (`text/event-stream`): progress
  frames as `data:` lines, then the final response, then close. Include
  `X-Accel-Buffering: no`.
- **GET to the endpoint → `405 Method Not Allowed`** (modern-only behavior per the
  spec's backward-compatibility guidance).
- Client disconnect mid-SSE → the work task is cancelled and nothing further is
  written (MUST treat disconnect as cancellation).

**Acceptance criteria:** one pytest per rule above (≥10 tests). At least one test
uses a real socket; SSE frames parsed by your client from Exercise 3.

---

## Exercise 3: Era-probing client (45 min)

Build the client side over httpx (Versioning + transports Backward Compatibility,
rev `2026-07-28`).

**Requirements:**

- `probe_era()` for **HTTP**: send a modern request; on `400 Bad Request` inspect
  the body — a recognized modern JSON-RPC error (`-32022`, `-32021`, `-32020`) →
  modern server (retry with `data.supported` versions); empty/unrecognized body →
  legacy → fall back to `initialize`.
- `probe_era()` for **stdio** (against a fake in-memory server): three outcomes —
  `DiscoverResult` → modern; recognized modern error → modern (different version,
  no fallback); other error or timeout → legacy → `initialize`.
- The HTTP probe also handles the ancient case: POST fails with `400`/`404`/`405`
  and no recognized modern error body → issue a GET; if an SSE stream arrives with
  an `endpoint` event → deprecated HTTP+SSE server (2024-11-05); mark and stop.
- Cache the era for the server (process/origin) — era determination is a property
  of the server, not of individual requests.

**Acceptance criteria:** table-driven tests against three fake servers (modern,
legacy-initialize, http+sse) — the probe classifies all three correctly; a modern
server responding `-32022` with `supported: ["2026-07-28"]` triggers a version retry
(not a fallback).

---

## Exercise 4: Legacy session lane (50 min)

Wrap your Exercise-3 client with the `2025-11-25` Streamable HTTP behaviors for
legacy servers (Streamable HTTP spec, rev `2026-07-28`, "Earlier Streamable HTTP
Revisions" — flagged as **legacy interop**):

**Client:**

- After `initialize`, capture `Mcp-Session-Id` from the response headers; echo it
  on every subsequent request.
- On `404 Not Found` for a session-holding request → re-run `initialize`, capture
  the new session id, and retry the original request once.
- `DELETE` with the session id terminates the session on shutdown.
- Support both modes: stateless servers (no session header) and session servers.

**Fake legacy server (for tests):**

- Mints `Mcp-Session-Id` on `initialize`; `404`s any request with an unknown/expired
  session (forcing re-initialize); accepts DELETE; answers `GET` with an SSE stream
  (or `405` in a second fake configured without GET support).

**Acceptance criteria:**

1. Session round trip: initialize → request (echoed id) → response.
2. Expired session: server forgets the session; client gets `404`, re-initializes,
   retries, succeeds — all inside one `call()` wrapper.
3. Stateless server: no session header; everything works without the retry path.
4. DELETE terminates; a subsequent request `404`s.
5. `405`-GET server: the client does not treat `405` as fatal — it notes GET is
   unsupported and proceeds (notifications, if any, arrive on POST response
   streams).

**Flag in a comment:** these mechanisms are `2025-03-26`..`2025-11-25` behavior,
removed in `2026-07-28` (SEP-2567/SEP-2575) — this code exists for interop only.

---

## Exercise 5 (Debugging): The transport bug hunt (50 min)

This server has **six** bugs. One failing test each, then fix.

```python
async def handle(self, headers, body):
    msg = json.loads(body)
    if msg["method"] == "tools/call":
        result = await self.dispatcher.dispatch(msg)
        return ("200", {"Content-Type": "application/json"},
                json.dumps({"jsonrpc": "2.0", "id": msg.get("id"), "result": result}))
    return ("404", {}, b"")                                   # bug 1 zone

async def stream_progress(self, msg, writer):
    while working():
        writer.write(f"data: {json.dumps(progress())}\n\n")   # bug 2 zone
        await asyncio.sleep(0.05)
    result = await self.dispatcher.dispatch(msg)              # bug 3 zone
    writer.write(f"data: {json.dumps(result)}\n\n")

async def sse_headers(self):
    return {"Content-Type": "text/event-stream"}              # bug 4

async def on_disconnect(self, rid):
    task = self._tasks.pop(rid, None)
    if task is None:
        raise KeyError(f"unknown request {rid}")              # bug 5

async def serve_stdio(self):
    for line in sys.stdin:
        print(json.dumps(await self.dispatch(json.loads(line))))   # bug 6
```

**Bugs:**

1. **Notification handling and 404 shape:** a notification POST (no `id`) is
   dispatched as a request — it must return `202 Accepted` with no body; and the
   plain `404 {}` lacks the JSON-RPC `-32601` error body that distinguishes
   "unknown method" from "not an MCP endpoint."
2. **No header validation at all:** required `MCP-Protocol-Version`/`Mcp-Method`/
   `Mcp-Name` checks (→ `400 + -32020`) are missing entirely; version mismatch
   (→ `400 + -32022`) never fires.
3. **Progress after final response / stream not terminated:** progress frames can
   interleave with or follow the final response; the final response **SHOULD**
   terminate the stream, and progress **MUST** stop after completion (the loop and
   the dispatch ordering are both wrong).
4. **Missing `X-Accel-Buffering: no`** on SSE responses (SHOULD — proxies will
   buffer your progress into uselessness).
5. **Loud disconnect handler:** an unknown id on disconnect raises —
   disconnect-as-cancellation must be a quiet lookup (MAY-ignore semantics; the
   race means the request may already be done).
6. **stdio logs on stdout:** `print(...)` writes the response to stdout *without a
   trailing newline framing discipline if anything else ever prints*, and any
   incidental debug `print` corrupts framing; also the server answers
   notifications (no-id messages) with a "response" — notifications MUST NOT be
   answered, and the loop never exits on EOF.

**Acceptance criteria:** six red → six green; each fix annotated with the spec
sentence (Streamable HTTP / stdio / Cancellation, rev `2026-07-28`) it implements.

---

## Exercise 6 (Design): transport and reconnection policy (35 min)

For each deployment, choose the transport(s), the response-mode policy (JSON vs
SSE), and the reconnection behavior; justify in ≤4 sentences citing the spec
(statelessness, no resumability — re-issue with a NEW id, restart SHOULD, task
extension from 02-10):

1. **Personal ops CLI** — one developer, local machine, launches from a desktop
   MCP client; no network.
2. **Team server** — 30 engineers in one office, one shared deployment server,
   read-heavy tools plus two long-running batch tools.
3. **Managed SaaS MCP server** — thousands of clients over the internet behind an
   L7 balancer with 60-second idle timeouts; some clients still speak
   `2025-11-25` (sessions, GET streams).

**Acceptance criteria:**

- #1: stdio with the process-lifecycle argument (client owns lifecycle; EOF
  shutdown; stderr logs).
- #2: Streamable HTTP with JSON-for-cheap/SSE-for-progress policy and a
  `subscriptions/listen` stream for tool-list changes; explain why tasks (02-10)
  absorb the two long-running tools.
- #3: modern stateless Streamable HTTP only, with dual-era `initialize` support
  justified as a *legacy lane*; the 60 s idle timeout handled via keep-alive
  comments AND the no-resumability policy: on stream break, clients re-issue with
  a new id — explain why task-backed tools make that safe and cheap.
- Explicitly state what you do about the `2025-11-25` clients' `GET` streams and
  `Mcp-Session-Id` (answer per the spec's modern-server guidance: `405` for
  GET/DELETE, ignore session headers, ignore `Last-Event-ID` — or run a legacy
  lane; pick one and defend it).
