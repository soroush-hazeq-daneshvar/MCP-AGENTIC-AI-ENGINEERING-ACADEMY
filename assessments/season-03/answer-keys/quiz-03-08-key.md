# Answer Key — Quiz 03-08

**Chapter:** 03-08 MCP Client Engineering · **Total:** 100 points · **Pass:** ≥ 80
**Lesson:** `seasons/season-03/lessons/03-08-mcp-client-engineering.md`
**SDK pin:** Python `mcp` 2.4.0 (PyPI, verified 2026-12-21) · **Docs:** `py/docs_client_index.md`, `docs_client_transports.md`, `docs_client_caching.md`, `docs_client_subscriptions.md`, `docs_protocol-versions.md`

---

## Section A — Multiple Choice (5 points each)

### Q1 — Correct: C

**Why:** "A `Client` you have constructed is **not** connected. Construction only picks the transport; `async with` is what opens it." A URL string resolves to Streamable HTTP — `Client` wraps it in `streamable_http_client(...)` for you — and nothing was resolved, fetched, or spawned when you wrote the line. **Traps:** A reverses construction and connection; B describes `StdioServerParameters`, not a URL; D is a server-side deployment concern the client never performs.
**Lesson:** `seasons/season-03/lessons/03-08-mcp-client-engineering.md` §4.1 Construction and the lifecycle.

### Q2 — Correct: A

**Why:** `async with` is the whole lifecycle: entering it connects and negotiates, leaving it disconnects. "There is no `connect()` / `close()` pair, and a `Client` cannot be reused after the block ends." **Traps:** B invents lazy connection — reaching for the connection before entering raises `RuntimeError`; C and D contradict the no-reuse guarantee.
**Lesson:** `seasons/season-03/lessons/03-08-mcp-client-engineering.md` §4.1 Construction and the lifecycle.

### Q3 — Correct: B

**Why:** By default (`mode="auto"`), entering `async with` sends a single `server/discover` probe at the newest version the SDK speaks. A modern server answers it and the client adopts the result in one round trip; an older server has never heard of `server/discover` and returns an error, so the client falls back to the classic `initialize` handshake. Either way `client.protocol_version` reports what it got. **Traps:** A is `mode="legacy"`; C invents a header-based detection; D — the default exists precisely so you never pass `mode=` for era detection.
**Lesson:** `seasons/season-03/lessons/03-08-mcp-client-engineering.md` §4.3 Era detection and the four modes.

### Q4 — Correct: D

**Why:** "Give each user their own `Client`. They can still share one connection pool, an `httpx2.AsyncHTTPTransport`" — Alice's requests carry her token and Bob's carry his. The docs warn: "Don't swap tokens on one shared `Client`. It has one cache, and the cache doesn't look at headers: a resource read for Alice can be served to Bob." **Traps:** A is the documented anti-pattern (cache poisoning across users); B puts secrets into URLs; C pays a full connect/negotiate per call for no benefit — keep each user's client open while they have calls to make.
**Lesson:** `seasons/season-03/lessons/03-08-mcp-client-engineering.md` §4.4 One Client per server.

### Q5 — Correct: B

**Why:** On a `2026-07-28` session the `Client` honors hints automatically: its built-in response cache is on by default, "a result that arrives carrying a `ttlMs` is stored, and an identical call within that TTL is served from the cache with no round trip." A result carrying no hint gets `default_ttl_ms`, which defaults to 0 — immediately stale — so a server that declares nothing sees exactly the traffic it always did. **Traps:** A — the server declares, the *client* honors; C inverts the TTL logic (24 h is a clamp on generous hints, not a default); D — `server/discover` is exactly the result that stays *out* of the response cache.
**Lesson:** `seasons/season-03/lessons/03-08-mcp-client-engineering.md` §4.5 Discovery caching: the server declares, the client honors.

### Q6 — Correct: A

**Why:** "Entering `client.listen(...)` sends the request, with your keyword arguments as the subscription filter, and waits for the server's acknowledgment, so the stream is live by the time the block starts." Leaving the block is the unsubscribe — "there is no `unsubscribe` call." **Traps:** B is the replay-log misconception — "nothing is replayed, so an event published before your stream existed is missed"; C invents an unsubscribe verb; D gets the direction backwards (the acknowledgment is awaited up front).
**Lesson:** `seasons/season-03/lessons/03-08-mcp-client-engineering.md` §4.6 Subscriptions from the client side.

---

## Section B — Short Answer (15 points each)

### Q7 — Reference answer

The four constructor arguments: (1) a **URL string** — Streamable HTTP, the transport you deploy behind (add `auth=` for tokens); (2) a **`StdioServerParameters`** — the command to launch as a local subprocess, spoken to over its stdin/stdout; (3) a **transport** — anything you can `async with ... as (read, write)`, such as `streamable_http_client(url, http_client=...)` around your own HTTP client; (4) an **`MCPServer` (or low-level `Server`) instance** — connected in-process, no subprocess and no port, built for tests and embedding. The four read-only properties, populated the moment you enter the block: `client.server_info` (the server's identity, or `None` for a 2026-era server that does not report one — and always `None` under a version pin), `client.server_capabilities` (what the server can do; absent capabilities are `None`), `client.protocol_version` (the agreed version), and `client.instructions` (the server's `instructions=` string or `None`). `protocol_version` is "always the answer to 'what did I get?'" because every mode — auto, legacy, pin — lands on a concrete negotiated-or-adopted version, and all downstream behavior (push channels, caching hints, `_meta` fields) keys off that single value.

**Grading guide:** 6 pts the four constructor types (1.5 each); 5 pts the four properties; 2 pts when `server_info` is `None`; 2 pts the `protocol_version` rationale.
**Common traps:** claiming construction connects; forgetting the in-process server-object option; claiming `server_info` is never `None`.
**Lesson:** `seasons/season-03/lessons/03-08-mcp-client-engineering.md` §4.1 Construction and the lifecycle; §4.2 The verbs, and the three-part tool result.

### Q8 — Reference answer

The four modes: **default/auto** — one `server/discover` probe; the `initialize` handshake only if the probe fails; you get the newest version both sides speak. **`mode="legacy"`** — always the `initialize` handshake; the only mode with the push-style server-to-client channel, so it is what you need for `sampling_callback`, push `elicitation_callback`, and `message_handler`. **A version pin** (`mode="2026-07-28"`) — sends *no* negotiation traffic; the client adopts the version locally; the cost is `client.server_info` (and capabilities) being `None` because it never asked. **Pin + `prior_discover=`** — still zero negotiation round trips, but you hand back the `DiscoverResult` saved from a previous connection (`client.session.discover_result`, persistable with `model_dump_json()`), restoring identity and capabilities. The response cache stores results that arrive carrying a positive `ttlMs` (keyed by method, arguments, server identity, and partition; `private` scope honored per partition, `public` only shared if `share_public=True`). It never stores: the `server/discover` result (delivered once at connect — persisting it is your bookkeeping), continuation pages, multi-round-trip reads, or hint-less results (default TTL 0). `cache_mode="use"` (default) serves fresh entries and stores fetches; `"refresh"` never serves but refetches and replaces; `"bypass"` skips the cache entirely; `cache=None` at construction turns caching off.

**Grading guide:** 6 pts the four modes with their traffic (1.5 each); 2 pts the pin's cost and the `prior_discover` payback; 4 pts what is cached vs never cached; 3 pts the three `cache_mode` values.
**Common traps:** claiming auto probes before every call; claiming `prior_discover` works under auto (it only does something on a pin); claiming continuation pages are cached.
**Lesson:** `seasons/season-03/lessons/03-08-mcp-client-engineering.md` §4.3 Era detection and the four modes; §4.5 Discovery caching: the server declares, the client honors.

### Q9 — Reference answer

Namespacing: tool names from different servers can collide (two servers both expose `status` or `search`), and even without a collision, a flat list of dozens of unqualified names degrades the model's selection. The fleet-client composes server-qualified names — `linux_top`, `k8s_top` — so every tool's provenance is visible and unambiguous. Per-server timeouts: with one `Client` per server, `read_timeout_seconds` set on each `Client` is a per-server budget (a local stdio ops server may get 10 s; a slow search service 120 s), and a single call can override it with `call_tool(..., read_timeout_seconds=...)` — so a slow corner of one server never starves the others. Cache warming: `async with client.listen(...)` opened per server yields typed events (`ToolsListChanged`, `ResourceUpdated(uri=...)`) that are *cues to refetch* — the watcher re-lists or re-reads, keeping the client's response cache and any local mirror current; notifications beat TTL for the entries they name. The three-server fleet: one `Client(StdioServerParameters(...))` for the local stdio server with a short timeout, two `Client("https://...")` clients for the HTTP services with per-service timeouts and auth, each held open for the app's lifetime, each with its own optional `listen(...)` watcher task, and a composition layer that namespaces tool names and routes calls by capability.

**Grading guide:** 4 pts namespacing (collision + model clarity); 4 pts per-server/per-call timeouts; 3 pts listen-as-cache-warmer with events-are-cues; 4 pts the three-server sketch (one client per server, correct constructor types).
**Common traps:** one mega-Client for all servers (impossible — a client holds one connection to one server); assuming listen replays events; putting one global timeout on all servers.
**Lesson:** `seasons/season-03/lessons/03-08-mcp-client-engineering.md` §9.1 The Season 08 client layer: one Client per server, namespacing, per-server policy; §4.6 Subscriptions from the client side.

---

## Section C — Code Comprehension (25 points)

### Q10 — Reference answer

**(a)** Line 2 raises `RuntimeError: Client must be used within an async context manager`. Line 1 did nothing but pick the transport — "nothing was resolved, fetched or spawned when you wrote `Client("http://...")`. That line is free." The connection (and the era probe) happens only when the `async with` at line 3 is entered, and `list_tools` ran before that.

**(b)** Line 4 tries to re-enter a `Client` whose `async with` block already ended. The SDK guarantees a `Client` cannot be reused after the block ends — there is no `connect()`/`close()` pair and no resume; entering it again is not a "reconnect," and the script's assumption ("reconnected for the next batch") is false.

**(c)** A working version:

```python
async def main():
    async with Client("http://localhost:8000/mcp") as client:
        tools = await client.list_tools()
        print(f"{len(tools.tools)} tools available")
        result = await client.call_tool("search_logs", {"query": "panic"})
        print(result.structured_content)

    async with Client("http://localhost:8000/mcp") as client2:   # a new Client
        print("connected for the next batch")
```

Inside the first block, `server_info`, `server_capabilities`, `protocol_version`, and `instructions` are already populated as plain properties — the connection facts are there the moment the block starts, so `list_tools` needs no extra setup.

**Grading guide:** (a) 9 pts — the exact `RuntimeError` (3), construction-is-free explanation (3), when the connection actually opens (3); (b) 8 pts — the no-reuse guarantee (4), why line 4 is not a reconnect (4); (c) 8 pts — list inside the block (3), new `Client` for the second connection (3), populated connection facts inside the block (2).
**Common traps:** claiming line 2 hangs or times out; "fixing" line 4 by re-entering the same object; moving only `call_tool` but leaving `list_tools` outside.
**Lesson:** `seasons/season-03/lessons/03-08-mcp-client-engineering.md` §4.1 Construction and the lifecycle.
