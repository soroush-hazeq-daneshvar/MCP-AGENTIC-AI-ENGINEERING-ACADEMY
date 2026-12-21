# Season 03 — Final Examination

| | |
|---|---|
| **Season** | 03 — Professional MCP Server Engineering (Chapters 03-01 … 03-12) |
| **Time** | 150 minutes, closed book (Sections A, B, C, E) |
| **Take-home** | Section D is completed with the SDK (see below) |
| **Total points** | 100 |
| **Pass mark** | ≥ 80 — progression to Season 04 is gated on this exam |
| **Materials** | Sections A, B, C, E: no notes, no code execution, no browser. Section D: lab environment allowed. |
| **SDK pins** | Python `mcp` 2.4.0 · TypeScript `@modelcontextprotocol/server`/`client` 2.6.0 · Rust `rmcp` 3.16.0 (verified 2026-12-21) |

---

## Student instructions

- **Sections A, B, C, E** are completed in one 150-minute sitting, closed book.
- **Section D (30 pts)** is a take-home practical brief: implement it with the pinned SDK and submit it together with your written answers. It is graded per the criteria in the brief.
- Point values are shown per section and per question. Budget your time roughly: A ≈ 20 min, B ≈ 35 min, C ≈ 30 min, E ≈ 15 min (D is take-home).
- All protocol and SDK behavior is per MCP `2026-07-28` as implemented by the pinned SDK versions, unless a question explicitly names another revision.
- This file contains **only questions**. The answer key lives in `assessments/season-03/answer-keys/exam-season-03-key.md` and is instructor material.

---

## Section A — Conceptual Knowledge (20 points)

*20 multiple-choice questions × 1 point. Exactly one option is correct. No penalty for wrong answers. Questions span all twelve chapters of the season; the chapter each question draws from is noted in its heading.*

### 03-01 — Python SDK v2 Architecture

**A1.** (1 pt) Which import does the Python SDK v2 documentation explicitly state is **not** valid?

- A) `from mcp.server import MCPServer`
- B) `from mcp import MCPServer`
- C) `from mcp.server.mcpserver import MCPServer, Context`
- D) `from mcp import Client`

**A2.** (1 pt) Per the v2 dispatcher-engine rebuild, what is a documented consequence when a client's `read_timeout_seconds` expires on a call?

- A) The server-side handler keeps running to completion; its result is discarded.
- B) The timed-out request actually cancels the server-side handler.
- C) The server closes the whole transport.
- D) The server retries the call automatically.

### 03-02 — Tool Engineering with Pydantic

**A3.** (1 pt) A tool declares `limit: Annotated[int, Field(ge=1, le=50)]`. A client sends `limit=999`. What happens?

- A) The function runs and must handle the value itself.
- B) The SDK rejects the call against the input schema **before** the function runs, returning a tool error the model can read and correct.
- C) The server raises a JSON-RPC `-32602` error and the model sees nothing.
- D) The value is silently clamped to 50.

**A4.** (1 pt) Why must a tool `raise ToolError` rather than `return` an error-message string?

- A) Returned strings are dropped by the protocol.
- B) Returned strings are truncated to 80 characters.
- C) A returned string has `is_error=False`, so to the model and every client UI it looks like the tool worked and that string was the answer; the flag is the signal.
- D) `ToolError` is required for the SDK to log the call.

### 03-03 — Resources, Templates, and Subscriptions

**A5.** (1 pt) A resource template declares `manuals://{+path}`. Reading `manuals://printing/setup.md` extracts:

- A) `path = "printing"` — the rest is discarded.
- B) No match: `{+path}` only matches single segments.
- C) `path = "printing/setup.md"` — `{+name}` is the multi-segment form that keeps slashes.
- D) `path = "setup.md"` — the last segment only.

**A6.** (1 pt) On a `2026-07-28` connection, which server-side call reaches clients that subscribed to a resource URI on a `subscriptions/listen` stream?

- A) `await ctx.notify_resource_updated(uri)`
- B) `await ctx.session.send_resource_updated(uri)`
- C) `await ctx.report_progress(1, 1)`
- D) `await ctx.elicit(message, schema)`

### 03-04 — Prompts and Completions

**A7.** (1 pt) In `get_prompt(name, arguments)`, the arguments mapping is typed:

- A) `str -> str`: prompt arguments are always strings.
- B) `str -> Any`: arguments are parsed as JSON values.
- C) `str -> list[str]` only.
- D) There are no arguments; prompts are static templates.

**A8.** (1 pt) How does a Python SDK server end up declaring the `completions` capability?

- A) By passing `capabilities={"completions": {}}` to the constructor.
- B) By registering a completion handler — the capability appears when the thing is registered.
- C) It is always declared; completions are a core capability.
- D) By emitting a `notifications/tools/list_changed` after startup.

### 03-05 — Structured Tool Outputs

**A9.** (1 pt) A tool annotated `-> int` returns `17`. What does the client's `structured_content` hold?

- A) `17`
- B) `{"result": 17}` — a bare scalar is wrapped in the `{"result": ...}` object.
- C) `"17"`
- D) `None`; scalars produce no structured output.

**A10.** (1 pt) A tool annotated `-> WeatherData` returns a dict missing the required `humidity` field. What happens?

- A) The client receives the half-empty object.
- B) The server fills the field with `null` and proceeds.
- C) The call fails: the return value is validated against the `output_schema` before it leaves the server, and the client gets `is_error=True` — the model learns the call failed instead of reading incomplete data.
- D) The server sends the object plus a warning notification.

### 03-06 — TypeScript SDK v2

**A11.** (1 pt) Which call registers a tool on a v2 `McpServer`?

- A) `server.registerTool('name', { description, inputSchema: z.object({...}) }, async (args) => ({ content: [...] }))`
- B) `server.tool('name', handler)` with a JSON Schema string.
- C) `@Tool()` on a class method.
- D) `server.addTool({ name, handler })` with TypeScript interfaces as the schema.

**A12.** (1 pt) What is the status of v1's `@modelcontextprotocol/sdk`?

- A) Renamed to v2 under the same package name.
- B) Legacy, bugfix-only until at least 2027-01-27; v2 is the split `@modelcontextprotocol/server` + `client` packages.
- C) Deleted from npm.
- D) The recommended package for new projects.

### 03-07 — Rust SDK: rmcp

**A13.** (1 pt) A rmcp tool ran and its query matched no rows. What is the correct return?

- A) `Err(McpError::invalid_params("no rows matched", None))`
- B) `Ok(CallToolResult::error(vec![ContentBlock::text("no rows matched")]))`
- C) `Ok(CallToolResult::success(vec![ContentBlock::text("no rows matched")]))`
- D) `Err(McpError::internal_error("no rows matched", None))`

**A14.** (1 pt) `#[tool_router(server_handler)]` exists to:

- A) Register the router with a central directory service.
- B) Generate the `ServerHandler` impl for tools-only servers, eliding a separate `#[tool_handler]` block.
- C) Enable the HTTP transports.
- D) Validate schemas at runtime.

### 03-08 — MCP Client Engineering

**A15.** (1 pt) Which statement matches the Python `Client` lifecycle?

- A) Construction connects; `async with` merely runs your calls.
- B) Constructing a `Client` picks the transport; `async with` opens it — and a `Client` cannot be reused after the block ends.
- C) `Client.connect()` must be called before entering `async with`.
- D) Construction performs the `server/discover` probe.

**A16.** (1 pt) With the default `mode`, how does the Python `Client` detect a server's era?

- A) It always runs the `initialize` handshake.
- B) It sends one `server/discover` probe at the newest version it speaks and falls back to the classic `initialize` handshake when an older server errors.
- C) It reads the era from the `MCP-Protocol-Version` response header.
- D) It requires a pinned version argument for every server.

### 03-09 — Errors, Timeouts, Retries, and Cancellation

**A17.** (1 pt) After a `RequestTimeoutError` on one `call_tool`, the client is:

- A) Closed and must be reconstructed.
- B) Still usable — the timeout failed that request, not the connection.
- C) In an undefined state; the SDK requires a reconnect.
- D) Paused until the server acknowledges the cancellation.

**A18.** (1 pt) How does a plain `def` tool notice that the client gave up?

- A) The SDK raises inside its thread at the moment of cancellation.
- B) The thread receives `SIGTERM`.
- C) It cannot be interrupted from outside; it must call `anyio.from_thread.check_cancelled()` between units of work.
- D) Plain `def` tools are never cancelled, and their results are always delivered.

### 03-10 — Concurrency, State, and Database Integration

**A19.** (1 pt) A `2026-07-28`-only client fleet hits your server behind four uvicorn workers. The load balancer must:

- A) Use sticky sessions.
- B) Do nothing — a modern request is one self-contained POST with no session, so any worker serves any request.
- C) Route by client IP for cache consistency.
- D) Hold requests until a dedicated worker is warm.

**A20.** (1 pt) The documented `2026-07-28` pattern for state that must survive between two tool calls is:

- A) A server-minted handle returned in one call's result and passed back as an ordinary argument on the next (SEP-2567 explicit state management).
- B) An HTTP session keyed by `Mcp-Session-Id`.
- C) A client-side cache the server reads back.
- D) A per-connection in-memory dict.

---

## Section B — Technical Knowledge (20 points)

*8 questions × 2.5 points. Write 3–6 sentences each. The chapter each question draws from is noted in its heading.*

**B1.** (2.5 pts · 03-01/03-02) Take a plain function decorated with `@mcp.tool()`. Describe exactly what the SDK generates for the wire: the `tools/list` entry (name, description, input schema — and where each comes from), and what happens on `tools/call` before your function body runs (argument validation, error wrapping on failure).

**B2.** (2.5 pts · 03-02) Explain `Context` injection mechanics: how a handler asks for it, what the SDK keys the injection on, what it carries, and what the model sees of it. Include the one rule about helpers called from inside a tool.

**B3.** (2.5 pts · 03-07) Explain the `isError` vs `McpError` distinction in rmcp: the two constructors, what the caller sees in each, the wire shape each produces, and the deciding question for choosing between them.

**B4.** (2.5 pts · 03-08) Explain discovery caching: what `ttlMs`/`cacheScope` declare, who honors them, what the Python `Client`'s built-in response cache stores and never stores, and the three `cache_mode` values.

**B5.** (2.5 pts · 03-10) Explain parameterized SQL in DB-backed tools: the construction, why input-schema validation is not SQL protection, and the one class of values for which the docs offer a different injection mechanism (so the model cannot supply them at all).

**B6.** (2.5 pts · 03-11) Explain `Client(mcp)` in-process testing: what it is, what "the call still goes through the real protocol layer" means, what `raise_exceptions=True` changes and does not change, and its era behavior by default.

**B7.** (2.5 pts · 03-06) Explain the v1/v2 TypeScript package split: what v1 shipped, what v2 ships (the two starting packages and the roles of `core`, the adapters, `server-legacy`, and `codemod`), the subpath rule for Node-only code, and the support status of v1.

**B8.** (2.5 pts · 03-10) Explain server-minted handles (SEP-2567): the pattern, why `2026-07-28` statelessness forces it, what makes a handle safe to accept back, and the multi-worker `requestState` lesson (same keys, same name) it parallels.

---

## Section C — Code Comprehension (20 points)

*2 questions × 10 points. Closed book: reason from the code and the SDK rules you have learned.*

**C1.** (10 pts · Python SDK) The following tool was added to a Python SDK server. Read it carefully.

```python
from mcp.server import MCPServer
from mcp.server.mcpserver import Context

mcp = MCPServer("linux-ops")

@mcp.tool()
async def disk_report(ctx: str, path: str) -> dict[str, float]:
    """Report disk usage for one path."""
    usage = await read_usage(path)
    return {
        "request": float(ctx.request_id),
        "path_used_pct": usage,
    }
```

Answer all three parts:

- **(a)** (4 pts) Identify the bug in the signature and its **two** consequences: one visible in `tools/list`, one at runtime when the tool is called.
- **(b)** (4 pts) Write the corrected signature line and explain why the parameter's *name* is irrelevant to the fix.
- **(c)** (2 pts) After the fix, what does the tool's input schema contain — and can any client supply a value for the fixed parameter?

**C2.** (10 pts · Rust rmcp) The following rmcp tool is part of an inventory service. Read it carefully.

```rust
#[derive(Debug, serde::Deserialize, schemars::JsonSchema)]
struct LookupParams {
    /// Hostname to look up.
    host: String,
}

#[tool_router]
impl Fleet {
    #[tool(description = "Look up a host in the inventory")]
    async fn lookup(
        &self,
        Parameters(args): Parameters<LookupParams>,
    ) -> Result<CallToolResult, McpError> {
        let host = self.inventory.get(&args.host).await;
        match host {
            None => Err(McpError::invalid_params(
                format!("no host named '{}' in the inventory", args.host),
                None,
            )),
            Some(h) => Ok(CallToolResult::success(vec![ContentBlock::text(
                format!("{h}"),
            )])),
        }
    }
}
```

Answer all three parts:

- **(a)** (4 pts) What does the caller experience when the host is missing, and why is that the wrong channel for this failure?
- **(b)** (4 pts) Write the corrected `None` arm.
- **(c)** (2 pts) Name one failure for which the current channel (`Err(McpError::invalid_params(..))`) *would* be the documented choice.

---

## Section D — Practical (30 points, take-home)

*Completed with the pinned Python SDK (`mcp` 2.4.0). Submit code + test output with your written answers. Grading criteria are listed below; the reference solution outline is in the answer key.*

Build a small, self-contained server **`notes-mcp`** with the Python SDK, and prove it with tests. Requirements:

1. **Two tools with structured outputs** (10 pts):
   - `add_task(title: str, priority: int = 1) -> Task` — returns a `Task` model (a Pydantic `BaseModel` with at least `id`, `title`, `priority`); the return annotation is the output schema.
   - `count_tasks() -> int` — returns the number of tasks.
2. **A resource with a template** (6 pts): `note://{id}` served from the task store; `resources/templates/list` advertises it; reading an unknown id fails with the documented protocol error for a missing resource.
3. **Error paths** (4 pts): `add_task` rejects an out-of-range `priority` (e.g., `Field(ge=1, le=5)`) as a tool error the model can read — before the function body runs; a nonexistent task read produces the documented error shape.
4. **In-process test suite** (8 pts): pytest over `Client(mcp)` covering: the happy path of both tools (assert on `structured_content`), the schema rejection path (`is_error=True`), the resource template listing and read, and the unknown-id error. All tests offline.
5. **Documentation** (2 pts): a README section stating what each addition puts on the wire (the `tools/list` entry, the wrapper rule for the `int` return, the template, the error shapes).

**Grading checklist (30 pts):**

| Criterion | Points |
|---|---|
| Tool definitions: typed args, docstrings, output annotations, registration | 4 |
| Structured outputs: `output_schema` published; `structured_content` correct; `{"result": ...}` wrapper applied to the `int` return | 6 |
| Resource template: advertised, readable, unknown id → documented error | 6 |
| Error paths: schema rejection as tool error; missing-resource error shape | 4 |
| Test suite: fixtures, offline, all four coverage areas above | 8 |
| README: wire-level description of each addition | 2 |
| **Total** | **30** |

---

## Section E — Architecture and Design (10 points)

**E1.** (10 pts) You are the platform owner for a three-server fleet, and you must choose one SDK per server — with justification an architecture review will accept:

1. **`devtool-mcp`** — a personal local dev tool (git helpers, shell history) run by one engineer inside their editor's MCP host.
2. **`teamwiki-mcp`** — a shared team service deployed behind `https://wiki.internal.example.com/mcp`, next to an existing Hono application, with per-user bearer tokens.
3. **`logsearch-mcp`** — a performance-critical log-search service shipped as one artifact to bare, minimal hosts; it must sustain high query rates with flat memory.

For each server: choose Python `mcp`, TypeScript `@modelcontextprotocol/server`, or Rust `rmcp`; give at least two evidence-based reasons grounded in the season's documented facts (ergonomics, schema generation, deployment artifact, era defaults, ecosystem); and name one thing your choice gives up. Close with the season's default position on prototyping versus porting, and say whether any of your three servers should start life as a prototype in a different SDK.

---
*End of examination. Sections A, B, C, E: write your answers before opening the answer key. Section D: build, test, and submit.*
