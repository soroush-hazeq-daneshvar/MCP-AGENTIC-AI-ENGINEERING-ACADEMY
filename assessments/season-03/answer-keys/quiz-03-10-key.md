# Answer Key — Quiz 03-10

**Chapter:** 03-10 Concurrency, State, and Database Integration · **Total:** 100 points · **Pass:** ≥ 80
**Lesson:** `seasons/season-03/lessons/03-10-concurrency-state-database-integration.md`
**SDK pin:** Python `mcp` 2.4.0 (PyPI, verified 2026-12-21) · **Docs:** `py/docs_run_deploy.md`, `docs_run_legacy-clients.md`, `docs_handlers_lifespan.md`, `docs_handlers_dependencies.md`, `docs_servers_tools.md`, `docs_servers_uri-templates.md`

---

## Section A — Multiple Choice (5 points each)

### Q1 — Correct: B

**Why:** "For a client speaking the `2026-07-28` protocol, no [stickiness]. A modern request is one self-contained POST: no `initialize` handshake before it, no `Mcp-Session-Id` on the response, nothing for a second request to come back *to*. Route it to any worker." **Traps:** A is the rule for legacy sessions only; C and D invent mechanisms the stateless model does not need.
**Lesson:** `seasons/season-03/lessons/03-10-concurrency-state-database-integration.md` §4.1 The statelessness rule, restated for SDK authors.

### Q2 — Correct: C

**Why:** Requests are routed on the `MCP-Protocol-Version` header first; "the transport ... hands a modern request to the modern handler, and **returns**. The line that reads `stateless_http` comes *after* that return." So the flag is a knob for the **legacy** leg only — it makes legacy sessions throwaway and per-request, buying free load balancing at the cost of both server-to-client channels on that leg (`NoBackChannelError` for server-initiated requests, dropped notifications). **Traps:** A — the modern path is sessionless by construction and never sees the flag; B and D are unrelated concerns.
**Lesson:** `seasons/season-03/lessons/03-10-concurrency-state-database-integration.md` §4.1 The statelessness rule, restated for SDK authors (`stateless_http` as the one legacy knob).

### Q3 — Correct: A

**Why:** This is SEP-2567's explicit-state-management pattern: with no session to hang state on, "the server returns a handle in one call's result, and the client (or model) passes it as an argument in a subsequent call." The state itself lives server-side (memory or, in a multi-worker deployment, shared storage); the handle is opaque and any worker can serve the consume call. **Traps:** B and D reintroduce sessions/stickiness that `2026-07-28` removed; C trusts client-supplied state — the opposite of the pattern (and of the `requestState` "untrusted, validate it" rule).
**Lesson:** `seasons/season-03/lessons/03-10-concurrency-state-database-integration.md` §4.4 Server-minted handles: cross-call state without sessions.

### Q4 — Correct: D

**Why:** The lifespan is an `@asynccontextmanager` that receives the server and `yield`s one object: "connect ... **before** the `yield` and disconnect ... **after**, in a `finally`." It runs once, around the whole life of the server, and whatever it yields is `ctx.request_context.lifespan_context` in every tool. **Traps:** A pays a connection per call (the exact anti-pattern the lifespan exists for); B connects at import time — the docs demonstrate that importing the module connects nothing; C conflates per-call resolvers with server-lifetime resources — "a resource that should outlive a request — a database pool, an HTTP client — belongs in **Lifespan**."
**Lesson:** `seasons/season-03/lessons/03-10-concurrency-state-database-integration.md` §4.2 The lifespan: process state, built once; §4.3 Dependencies: per-call state the model must not supply.

### Q5 — Correct: B

**Why:** Parameterized queries keep the value out of the SQL text: the placeholder (`?`, `$1`, `:host`) is sent as the statement and the value as data, so no string in the value can change the statement's meaning. Model-supplied input is untrusted input; the input schema only checks *types* (`host: str`), never content. **Traps:** A is the classic injection — validation happened, but a string like `x' OR '1'='1` is a perfectly valid `str`; C is bypassable escaping; D narrows the attack surface but does not remove it, and the model still controls what passes the regex.
**Lesson:** `seasons/season-03/lessons/03-10-concurrency-state-database-integration.md` §4.5 DB-backed tools: SQLite in the lab, PostgreSQL in production.

### Q6 — Correct: C

**Why:** "If a tool does I/O ... declare it `async def` and `await` inside it," and for a synchronous driver the documented alternative is the plain `def` tool: "the SDK runs it in a thread so it never blocks the server." An `async def` tool that blocks synchronously stalls the event loop and every concurrent request. **Traps:** A is false — the SDK awaits `async def` tools on the loop; only plain `def` tools get a thread; B ignores that a worker serves many concurrent requests; D does not yield control to the loop during a blocking call.
**Lesson:** `seasons/season-03/lessons/03-10-concurrency-state-database-integration.md` §4.7 Async DB access without blocking the loop.

---

## Section B — Short Answer (15 points each)

### Q7 — Reference answer

A modern exchange is one self-contained POST: every request carries its own protocol version, client capabilities, and identity in `_meta`; the response is a result with no `Mcp-Session-Id`; nothing exists for a second request to "come back to." Any worker behind the load balancer can serve any request, which is why the modern path needs no configuration — you are stateless by construction, not by a flag. A legacy (`2025-11-25` and earlier) client instead triggers the `initialize` handshake and gets an `Mcp-Session-Id` backed by a plain in-process dict — no distributed store, no way to plug one in. With more than one worker, legacy sessions need sticky routing or a follow-up landing on the wrong worker gets `404 Session not found`. Sessions are bounded per process: `session_idle_timeout` (default 1800 s; in-flight requests and open GET streams keep a session alive) and `max_sessions` (default 10,000, refusing new opens with `503`/`-32603`); a `DELETE` from the client frees a session immediately. `stateless_http=True` is the one legacy-leg knob: throwaway per-request sessions, free load balancing — at the cost of both server-to-client channels on that leg: `ctx.elicit()` and friends raise `NoBackChannelError` (a top-level protocol error at the client, not an `is_error` result), and notifications are silently dropped. Accept the trade when your tools never call back into the client; keep sessions and stickiness when they do.

**Grading guide:** 3 pts the one-POST shape and why any worker serves it; 3 pts the legacy session record + sticky routing + 404; 2 pts the two limits with defaults; 3 pts what stateless_http costs; 2 pts the accept/keep decision rule; 2 pts era routing by header.
**Common traps:** thinking stateless_http applies to modern connections; thinking `event_store=` is a session store; skipping the NoBackChannelError cost.
**Lesson:** `seasons/season-03/lessons/03-10-concurrency-state-database-integration.md` §4.1 The statelessness rule, restated for SDK authors (incl. `stateless_http`).

### Q8 — Reference answer

The **lifespan** runs once per server life: an `@asynccontextmanager` that receives the server, does startup before the `yield` and shutdown after (in a `finally`), and yields exactly one object. Every handler reaches it as `ctx.request_context.lifespan_context`; annotating the parameter `ctx: Context[AppContext]` makes that access fully typed (`.db` autocompletes; a bare `Context` types it as `dict[str, Any]`). If you pass no lifespan, the SDK's default yields an empty `dict` — never `None`. It is for resources that outlive a request: pools, HTTP clients, loaded models. **Dependencies** run per call: a parameter annotated `Annotated[T, Resolve(fn)]` is filled by your own resolver function before the tool body runs, at most once per call however many parameters consume it; the value is invisible to the model — never in the schema, and a client-supplied value for it is ignored — which is the point: "a parameter the model cannot supply is a parameter the model cannot get wrong." Use it for values the model must not invent: prices, stock levels, permissions. Resolvers can depend on each other (the graph is the annotations) and can ask the user (`Elicit`) or the client (`Sample`, `ListRoots`); the SDK analyzes the graph at registration, so an unclassifiable parameter or a resolver cycle raises `InvalidSignature` at startup — before a client ever connects. In both cases the model sees nothing: neither `Context` nor a resolved parameter ever appears in the input schema.

**Grading guide:** 4 pts lifespan mechanics (once, around the yield, finally, one object); 2 pts typed access and the default empty dict; 4 pts resolver mechanics (per call, once per call, invisible, ignored if client-supplied); 2 pts what belongs in each; 3 pts graph analysis + `InvalidSignature` at registration.
**Common traps:** per-call pools; putting a per-call stock lookup in the lifespan; claiming the model sees `Context` or resolved parameters; runtime instead of registration-time graph failures.
**Lesson:** `seasons/season-03/lessons/03-10-concurrency-state-database-integration.md` §4.2 The lifespan: process state, built once; §4.3 Dependencies: per-call state the model must not supply.

### Q9 — Reference answer

Pool: created once in the lifespan, closed in its `finally`, reached via the typed lifespan context — never per call, never at import. SQL: every query parameterized — placeholders plus values passed as data; a host, pattern, or limit from the model is data, never SQL text; the input schema does not sanitize content, and URI-template path checks are a heuristic pre-filter, not a SQL firewall. Transactions: the tool call is the transaction boundary — begin, do all writes, commit on success, roll back in a `finally`/`except` so a crash or a cancellation cannot leave half-applied writes (cancellation unwinds the handler, so the rollback must live where unwinding reaches it). The scan → consume pair: `scan` runs the query, stores the result server-side (shared storage across workers — the database itself or a cache), mints an opaque, unguessable handle (e.g., `secrets.token_urlsafe`), and returns it (with a count) in the scan's structured output; `consume` takes the handle as an ordinary argument, validates it — exists, unexpired, optionally bound to the calling principal — and pages through the stored rows. Any worker can serve the consume call because the state is server-side, not in a session. Blocking: never call a synchronous driver from `async def` — use an async driver with `await`, or make the tool plain `def` so the SDK runs it in a thread; a blocked event loop stalls every concurrent request on that worker, exactly what a multi-worker deployment is supposed to prevent.

**Grading guide:** 2 pts pool placement; 3 pts parameterization + what schema validation does not do; 3 pts transaction boundary and rollback-on-unwind; 5 pts the handle design (mint, store, return, validate, cross-worker); 2 pts the blocking rule (either escape).
**Common traps:** handles in URLs only; trusting a client-echoed result set; rolling back only on explicit `except`; sync drivers in `async def`.
**Lesson:** `seasons/season-03/lessons/03-10-concurrency-state-database-integration.md` §4.5 DB-backed tools: SQLite in the lab, PostgreSQL in production; §4.6 Transactions inside tools; §4.4 Server-minted handles: cross-call state without sessions; §4.7 Async DB access without blocking the loop.

---

## Section C — Code Comprehension (25 points)

### Q10 — Reference answer

**(a)** The query is built with an f-string, interpolating `host` (model-supplied) and `limit` directly into the SQL text. Input-schema validation only enforces types — `host: str` happily accepts `x' OR '1'='1; --`, and the tool's own `WHERE` clause is then attacker-controlled. The corrected call passes values as data:

```python
rows = await db.fetch(
    "SELECT pid, name, cpu_pct FROM processes "
    "WHERE host = $1 ORDER BY cpu_pct DESC LIMIT $2",
    host, limit,
)
```

(placeholders written `$1`/`$2`, `?`, or `:host` depending on the driver — the principle is placeholder + bound value, never interpolation).

**(b)** The body references `ctx`, but the signature never declares it — `ctx` is an unbound name, so the first call fails at runtime with a `NameError` (which the SDK reports as a crash: `is_error=True` with only "Error executing tool top_processes" for the model, and the traceback in the server log). Injection keys on the **annotation**, not the name: the SDK builds a fresh `Context` per request and passes it to the parameter annotated `Context`, whatever it is called. The fixed signature:

```python
async def top_processes(ctx: Context, host: str, limit: int = 10) -> list[dict]:
```

(`from mcp.server.mcpserver import Context` or the equivalent documented import; the parameter is invisible to the model — the schema still contains only `host` and `limit`.)

**(c)** `scan` runs the query (parameterized), stores the rows server-side in storage shared by all workers (the database itself, or a cache), mints an opaque unguessable handle, and returns it — e.g., `{"handle": "scan_9f2b...", "total": 137}` in `structured_content`. `consume` takes `handle: str` (plus a page size) as an ordinary tool argument, and any of the four workers can serve it because the state is server-side, not in a session. Before acting on the handle the server must verify: (1) it exists in the scan store (an unknown handle is rejected — a tool-level error), and (2) it is unexpired (optionally also caller-bound or integrity-protected, HMAC-style, if the rows are sensitive). Both properties — *exists/valid* and *unexpired* — are what make a server-minted handle safe to accept back from a client.

**Grading guide:** (a) 10 pts — interpolation identified (3), why schema validation doesn't help (3), corrected parameterized call (4); (b) 8 pts — NameError/crash behavior (3), annotation-not-name mechanism (3), fixed signature (2); (c) 7 pts — mint + server-side storage (3), ordinary-argument consume across workers (2), the two validation properties (2).
**Common traps:** "escaping quotes" as the fix; renaming `ctx` without annotating it; keeping the scan in a worker-local dict; trusting the handle without validation.
**Lesson:** `seasons/season-03/lessons/03-10-concurrency-state-database-integration.md` §4.5 DB-backed tools: SQLite in the lab, PostgreSQL in production; §4.2 The lifespan: process state, built once; §4.3 Dependencies: per-call state the model must not supply; §4.4 Server-minted handles: cross-call state without sessions.
