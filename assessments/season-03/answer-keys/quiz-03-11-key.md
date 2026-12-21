# Answer Key — Quiz 03-11

**Chapter:** 03-11 Testing, Debugging, Inspector, and Conformance · **Total:** 100 points · **Pass:** ≥ 80
**Lesson:** `seasons/season-03/lessons/03-11-testing-debugging-inspector-conformance.md`
**SDK pin:** Python `mcp` 2.4.0 (PyPI, verified 2026-12-21) · **Docs:** `py/docs_get-started_testing.md`, `docs_client_transports.md` (stdio), `docs_client_index.md`, `docs_servers_handling-errors.md`

---

## Section A — Multiple Choice (5 points each)

### Q1 — Correct: B

**Why:** `uv run mcp dev server.py` is the documented Inspector entry: it starts the server and hands it to the MCP Inspector, where the Tools tab "renders a form with a required `query` text field ... It built that form from your type hints. So will every other MCP client." (The Inspector is a Node.js app, reached through the `cli` extra; `mcp dev` needs `npx` on the `PATH`.) **Traps:** A is `mcp run server.py --transport streamable-http`; C is `mcp install`; D is pytest, not the CLI.
**Lesson:** `seasons/season-03/lessons/03-11-testing-debugging-inspector-conformance.md` §4.1 The Inspector: two entry points.

### Q2 — Correct: A

**Why:** "The SDK's `Client` class, the same one that connects to a URL or launches a subprocess, also connects **in memory**: pass it your server object and it talks to it directly. No subprocess. No port. Nothing on a wire." And: "the call still goes through the real protocol layer: `search_books` is listed, validated and invoked exactly as it would be over HTTP." **Traps:** B works but wastes a process/port and network — it is not the documented test pattern; C spawns the test file itself, which makes no sense; D is exactly what the docs refute.
**Lesson:** `seasons/season-03/lessons/03-11-testing-debugging-inspector-conformance.md` §4.2 In-process testing: `Client(mcp)`.

### Q3 — Correct: C

**Why:** The flag touches exactly one of two failure kinds. "An exception inside one of **your tools** ... becomes a normal result with `is_error=True` ... `raise_exceptions` doesn't change that." A failure **outside** a tool body, on the in-process connection, is otherwise sanitized to a generic `"Internal server error"` — the flag makes your test see the real message instead. **Traps:** A is the most common misconception and is explicitly wrong; B — era pinning is `mode=`, not this flag; D is unrelated.
**Lesson:** `seasons/season-03/lessons/03-11-testing-debugging-inspector-conformance.md` §4.2 In-process testing: `Client(mcp)` (the `raise_exceptions=True` discussion).

### Q4 — Correct: D

**Why:** "`Client(mcp)` connects in-process and is **era-neutral** by default: it probes the server and picks the appropriate protocol path. Pin `mode="legacy"` if your test exercises legacy-specific semantics (sampling or elicitation push, `message_handler`), and drop `raise_exceptions=True` there" — on a legacy connection the flag re-raises the failure inside the server task instead of in the test. **Traps:** A and B each fix one era; C invents alternation.
**Lesson:** `seasons/season-03/lessons/03-11-testing-debugging-inspector-conformance.md` §4.2 In-process testing: `Client(mcp)` (era-neutral by default).

### Q5 — Correct: B

**Why:** On stdio, "the child's stderr goes to yours." stdout is the protocol channel — JSON-RPC frames only — so logs and diagnostics belong on stderr; "to send it somewhere else, build the transport yourself with `stdio_client` (from `mcp`) and pass that instead: `Client(stdio_client(server, errlog=log_file))`." **Traps:** A corrupts the framing — a stray print on stdout splits the line-based protocol; C and D invent a file sink and a logging ban that do not exist.
**Lesson:** `seasons/season-03/lessons/03-11-testing-debugging-inspector-conformance.md` §4.5 stdio debugging discipline.

### Q6 — Correct: D

**Why:** The Inspector's form "is everything a UI needs to render an argument form, and everything a model needs to produce valid arguments" — the same schema every client consumes, so opening the Tools tab immediately shows whether the derived schema is right (a stray parameter, a wrongly required field, a missing default). It is an *independent client implementation* exercising your server, which is why the season treats it as a conformance check. **Traps:** A — the Inspector is not the official conformance suite; B and C are deployment/performance concerns far outside its scope.
**Lesson:** `seasons/season-03/lessons/03-11-testing-debugging-inspector-conformance.md` §4.1 The Inspector: two entry points; §4.8 Conformance thinking: who validates what.

---

## Section B — Short Answer (15 points each)

### Q7 — Reference answer

Two fixtures: `anyio_backend` returning `"asyncio"` (or `"trio"`), and an async client fixture — `async with Client(mcp, raise_exceptions=True) as c: yield c` — so every test receives a fresh in-memory connection to the same server. In-process is the SDK's own discipline: the docs' examples "are exercised by the SDK's own test suite, almost all of them through exactly this client. You're using the same tool the SDK uses on itself" — offline, subprocess-free, port-free, yet through the real protocol layer (listing, validation, invocation as over HTTP). `raise_exceptions=True` changes only out-of-tool failures: the in-process connection otherwise sanitizes them to "Internal server error"; with the flag, the real message surfaces. It does **not** change tool failures — a raising tool is an `is_error=True` result with or without the flag — so assert on the result: `result.is_error is True`, `result.content[0].text`, `result.structured_content`. The traceback of a genuine crash never reaches the client; it is in the server's log at `ERROR`, and `pytest`'s `caplog` captures it.

**Grading guide:** 3 pts both fixtures; 3 pts why in-process (offline, real protocol layer, the SDK's own pattern); 4 pts what the flag does and does not change; 3 pts result-based assertions; 2 pts caplog for tracebacks.
**Common traps:** `pytest.raises` for tool errors; using the flag in production code (it has no meaning there); asserting on exception text.
**Lesson:** `seasons/season-03/lessons/03-11-testing-debugging-inspector-conformance.md` §4.2 In-process testing: `Client(mcp)`; §4.2 In-process testing: `Client(mcp)` (the `raise_exceptions=True` discussion).

### Q8 — Reference answer

`mcp dev` starts the server and opens the Inspector: the Tools tab renders each tool's input schema as a form and executes calls; Resources and Prompts tabs exercise the other primitives; the CLI form (`npx @modelcontextprotocol/inspector --cli <command> --method tools/list`) drives servers headlessly. Its value as a check: it is a *different client implementation* from your tests — if it renders your schema and consumes your results, a second consumer agrees your `tools/list` and `CallToolResult` shapes are usable. stdio discipline: stdout belongs to the protocol — newline-delimited JSON-RPC frames, nothing else; any stray `print()` interleaves garbage into the frame stream and corrupts the line-based reader. Logs and diagnostics go to stderr, which the parent forwards to its own stderr; redirect with `stdio_client(server, errlog=log_file)` when you need it captured separately. For an SDK-built server this is mostly automatic — the SDK frames stdout correctly — but your own `print` debugging must target stderr (or Python's `logging` module, whose handlers you configure), never stdout.

**Grading guide:** 3 pts what `mcp dev` starts and what the tabs exercise; 3 pts the second-implementation argument; 4 pts stdout/stderr split + `errlog` redirect; 3 pts why a stray print breaks framing (line-based reader).
**Common traps:** logging to stdout "just for debugging"; assuming the SDK filters stray prints; conflating the Inspector with the conformance suite.
**Lesson:** `seasons/season-03/lessons/03-11-testing-debugging-inspector-conformance.md` §4.1 The Inspector: two entry points; §4.5 stdio debugging discipline.

### Q9 — Reference answer

The Inspector validates what any client must consume: schemas render as forms, calls execute, results come back — an independent implementation agreeing your surface is usable. It does not validate your error paths, cancellation behavior, subscription streams, era fallback, or your data's correctness — those need your own suite. Conformance checks assert directly on protocol shapes in tests over `Client(mcp)`: every result carries `resultType` (a `CallToolResult` with `isError: true` is still a *successful JSON-RPC response* with a result, never an error object); `is_error` is set exactly when the tool failed and `structured_content` is absent on failures; list results carry `next_cursor` (the client loop runs once when it is `None`); `_meta` keys like `io.modelcontextprotocol/protocolVersion` are present on modern requests. Scripted conversations sit between unit tests and the Inspector: multi-step sequences — call tool A, feed its `structured_content` into tool B's arguments, assert the final state — over the in-process client, catching the integration bugs single-call tests miss (a schema that only a model can satisfy, a handle that isn't actually returned, a resource read a tool depends on).

**Grading guide:** 3 pts what the Inspector validates vs not; 4 pts the protocol-shape assertions (resultType/is_error/next_cursor/_meta); 4 pts scripted conversations — what they are and what they catch that unit tests don't; 4 pts the pyramid ordering (in-process → scripted → Inspector → conformance).
**Common traps:** trusting the Inspector as full conformance; asserting error text instead of shape; skipping the scripted layer.
**Lesson:** `seasons/season-03/lessons/03-11-testing-debugging-inspector-conformance.md` §4.8 Conformance thinking: who validates what; §9.2 The scripted conversation: fake model + real client.

---

## Section C — Code Comprehension (25 points)

### Q10 — Reference answer

**(a)** The test fails: nothing raises. `lookup_book`'s `ToolError` is a **tool error**, so `call_tool` returns normally with `is_error=True`, `content` = `[TextContent(type='text', text="Error executing tool lookup_book: No book titled 'Solaris' in the catalog.")]`, and `structured_content` = `None`. Corrected body:

```python
@pytest.mark.anyio
async def test_unknown_title_reports_cleanly():
    async with Client(mcp, raise_exceptions=True) as client:
        result = await client.call_tool("lookup_book", {"title": "Solaris"})
    assert result.is_error is True
    assert "Solaris" in result.content[0].text
    assert result.structured_content is None
```

**(b)** Yes — but only for protocol errors, where "the server answers with a JSON-RPC error instead of a result." Two documented cases: a resource read for an unknown URI returns `-32602` (e.g., `ResourceNotFoundError` surfaces as a JSON-RPC error — resources have only the protocol path), and a server request refused because the client never declared the capability (calling a tool that elicits without an `elicitation_callback` raises `MCPError: Elicitation not supported`, `-32600`). By contrast, calling a tool the server does not have does **not** raise: `call_tool("does_not_exist", {})` returns the same shape back — `is_error=True` with `Unknown tool: does_not_exist` in `content`.

**(c)** Nothing — the flag is irrelevant to this behavior. With or without `raise_exceptions=True`, a failure inside a tool body returns the same `is_error=True` result; the flag's actual job is surfacing the real message of failures **outside** tool bodies (otherwise sanitized to "Internal server error" on the in-process connection) — leave it on in tests. The pairing note: it only has an effect on in-process connections, and on a `mode="legacy"` connection you should drop it, because there the flag re-raises the failure inside the server task instead of in your test (the real exception is then in the server's log, which `pytest` prints when the test fails).

**Grading guide:** (a) 10 pts — nothing-raises (2), the three fields (3), corrected assertions (5); (b) 8 pts — two genuine `MCPError` cases (3 each), the unknown-tool behavior (2); (c) 7 pts — no effect on tool errors (3), what the flag is for (2), the legacy-mode caveat (2).
**Common traps:** blaming `raise_exceptions=True` for the failure; `pytest.raises(MCPError)` for any tool failure; expecting unknown tools to raise.
**Lesson:** `seasons/season-03/lessons/03-11-testing-debugging-inspector-conformance.md` §4.2 In-process testing: `Client(mcp)`; §4.2 In-process testing: `Client(mcp)` (the `raise_exceptions=True` discussion); §4.2 In-process testing: `Client(mcp)` (era-neutral by default).
