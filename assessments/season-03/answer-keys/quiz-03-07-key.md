# Answer Key — Quiz 03-07

**Chapter:** 03-07 Rust SDK: rmcp · **Total:** 100 points · **Pass:** ≥ 80
**Lesson:** `seasons/season-03/lessons/03-07-rust-sdk-rmcp.md`
**SDK pin:** `rmcp` 3.16.0 (crates.io, verified 2026-12-21) · **Docs:** `rust/README.md` (rmcp 3.16.0)

---

## Section A — Multiple Choice (5 points each)

### Q1 — Correct: B

**Why:** For a tools-only server, `#[tool_router(server_handler)]` generates the `ServerHandler` implementation itself: its `list_tools` answers `tools/list` with a `Tool` per `#[tool]` method, and its `call_tool` dispatches `tools/call` by name. The `server_handler` flag "expands `#[tool_handler]` in a second macro pass," eliding the separate impl block. **Traps:** A invents a registry that does not exist; C and D describe behaviors the macro does not have — transport choice is a `serve(...)` argument, not an impl-block attribute.
**Lesson:** `seasons/season-03/lessons/03-07-rust-sdk-rmcp.md` §4.2 Tools: the macro stack, mapped to the wire.

### Q2 — Correct: A

**Why:** The generated `inputSchema` and `outputSchema` are "derived from the fields of `T`," and the README is explicit: "The type name and documentation on `T` are ignored; only field names, field types, and field documentation are used." Field documentation means Rust doc comments (`/// Full-text query.`), which flow into the schema's `description` keywords. **Traps:** B inverts the rule — the struct's own name and docs are exactly what is ignored; C confuses the method's signature with the parameter struct's fields; D invents an `include_str!` mechanism.
**Lesson:** `seasons/season-03/lessons/03-07-rust-sdk-rmcp.md` §4.2 (schema derivation rule); §4.1 Two crates, one dependency (schemars, JSON Schema 2020-12).

### Q3 — Correct: B

**Why:** "No rows matched" is the canonical tool-level error: the tool ran but failed in a way the caller should see, so the documented pattern is `Ok(CallToolResult::error(vec![...]))` — the client renders your `content`, so the message reaches the user. **Traps:** A and D use the protocol-error channel, which clients render opaquely, so the caller never sees the message; C returns a *success* carrying the error text, which sets `isError: false` and makes the failure look like the tool's answer.
**Lesson:** `seasons/season-03/lessons/03-07-rust-sdk-rmcp.md` §4.3 The two failure modes, as types.

### Q4 — Correct: D

**Why:** `Err(McpError)` with a JSON-RPC code (e.g., `McpError::invalid_params(..)`) is a protocol error: "clients render these opaquely, so the caller does **not** see your message." On the wire it is a JSON-RPC error object with `code`/`message`, not a `CallToolResult`. **Traps:** A describes the tool-level error's rendering; B invents an automatic retry; C claims a successful result arrives, which is the opposite of what happens — there is no result at all.
**Lesson:** `seasons/season-03/lessons/03-07-rust-sdk-rmcp.md` §4.3; §11 Common Mistakes ("Returning `Err(McpError)` for ordinary tool failures").

### Q5 — Correct: C

**Why:** For a server, `serve()` "waits for peer input that establishes the protocol lifecycle, such as `initialize` from a legacy client." A stdio MCP server is normally launched by an MCP client as a child process, so running the executable alone in a terminal can leave the await pending because no client has sent protocol messages yet. After `serve()` returns, messages are handled in the background and `waiting()` awaits shutdown. **Traps:** A confuses stdio with the HTTP transport; B invents schema compilation at serve time; D is false — Discover-mode clients send no `notifications/initialized` at all, and the server serves requests regardless of era.
**Lesson:** `seasons/season-03/lessons/03-07-rust-sdk-rmcp.md` §4.6 Lifecycle: `serve()` vs `serve_with_lifecycle`.

### Q6 — Correct: A

**Why:** `serve()` uses the legacy MCP lifecycle: the client sends `initialize`, receives the negotiated server information, then sends `notifications/initialized`. `ClientLifecycleMode::Discover` instead completes startup via discovery, sends no `notifications/initialized`, and "each subsequent request carries its protocol version, client information, and capabilities in `_meta`" — the per-request envelope from Season 02, stated as SDK behavior. **Traps:** B describes `Auto`, not `serve()`; C inverts `Auto`'s documented fallback (it falls back when `server/discover` is not implemented or does not respond within 10 seconds); D is false — `Initialize` is explicitly equivalent to `serve()`, the legacy path.
**Lesson:** `seasons/season-03/lessons/03-07-rust-sdk-rmcp.md` §4.6 (lifecycle modes, `preferred_versions`, `legacy_version`).

---

## Section B — Short Answer (15 points each)

### Q7 — Reference answer

The two modes are chosen by whose problem the failure is. **Tool-level error** — `Ok(CallToolResult::error(vec![ContentBlock::text(...)]))`: the tool ran but failed in a way the caller should see (no rows matched, upstream 500). The client renders your `content`, so the message reaches the user; on the wire it is a `CallToolResult` with `isError: true` and content blocks — a successful JSON-RPC response. Use it for almost every "the tool ran and didn't work" case. **Protocol error** — `Err(McpError)` (an alias for `rmcp::ErrorData`) with a JSON-RPC code such as `McpError::invalid_params(..)`: use it when the server can't route or process the request at all; clients render these opaquely, so the caller does not see your message, and the wire carries a JSON-RPC error object instead of a result. The deciding question is the same one the Python SDK teaches: could a smarter caller have avoided this? Yes → tool-level; no (malformed request, unroutable call) → protocol. Because the tool signature is `Result<CallToolResult, McpError>`, the compiler forces the choice into the type system: you cannot return a tool failure as a protocol error by accident without writing `Err(...)` explicitly, and `cargo check` verifies every path returns one of the two shapes.

**Grading guide:** 4 pts constructors and channel names; 4 pts caller-visible behavior and wire shapes; 4 pts the deciding question with an example each; 3 pts the compile-time enforcement point.
**Common traps:** claiming `Err(McpError)` shows the message to the model; claiming `CallToolResult::error` fails the JSON-RPC request.
**Lesson:** `seasons/season-03/lessons/03-07-rust-sdk-rmcp.md` §4.3 The two failure modes, as types; §9.1 (worked example).

### Q8 — Reference answer

`#[tool_router]` goes on an impl block and builds the router: one `Tool` entry per `#[tool]` method, plus the dispatch from `tools/call` names to methods. `#[tool(description = "...")]` marks a method as a tool and attaches its description (name defaults to the method name). `#[tool_handler]` goes on the `impl ServerHandler for ...` block and generates the handler wiring, optionally carrying server metadata — `#[tool_handler(name = "calculator", version = "1.0.0", instructions = "...")]` — and setting the relevant capability flags automatically. The tools-only shortcut `#[tool_router(server_handler)]` expands `#[tool_handler]` in a second macro pass, eliding the separate block; you need the explicit two-block form when you want custom server metadata or multiple capabilities (tools + prompts, or hand-implemented `ServerHandler` methods like `read_resource`). `Parameters<T>` is the argument wrapper: the generated `call_tool` deserializes `params.arguments` into `T` with serde before your method runs — the SDK's version of the validation pass you hand-wrote in Season 02. The schema comes from `T`'s fields via `schemars` (JSON Schema 2020-12): field names, field types, and field doc comments flow in; the struct's type name and its own documentation are ignored.

**Grading guide:** 3 pts router/tool macros; 3 pts `#[tool_handler]` (metadata, capabilities, when explicit form is needed); 3 pts `Parameters<T>` as pre-handler deserialization; 3 pts schema derivation rule; 3 pts JSON Schema 2020-12.
**Common traps:** putting `#[tool_handler]` on the router block; claiming the struct's doc comment becomes the tool description.
**Lesson:** `seasons/season-03/lessons/03-07-rust-sdk-rmcp.md` §4.2; §4.1 Two crates, one dependency (schemars, JSON Schema 2020-12).

### Q9 — Reference answer

`serve()` uses the legacy lifecycle: `initialize` → negotiated server info → `notifications/initialized`. `ClientLifecycleMode::Initialize` is explicitly equivalent to `serve()`. `Discover { preferred_versions: vec![ProtocolVersion::V_2026_07_28] }` starts directly with server discovery: no `notifications/initialized` is sent, discovery completes startup, and every subsequent request carries protocol version, client info, and capabilities in `_meta`. `Auto { preferred_versions, legacy_version: Some(ProtocolVersion::V_2025_11_25) }` probes the discover lifecycle and falls back when a legacy server reports `server/discover` is not implemented or does not respond within 10 seconds — the right pick for a mixed fleet where some servers are pre-2026. On the server side, `serve()` waits for lifecycle-establishing input and "puts no limit on the startup wait": a peer can keep it pending by sending only requests that establish no lifecycle, such as `ping` — a DoS vector for untrusted-facing servers. The documented mitigations are wrapping the call in `tokio::time::timeout` or starting with `serve_with_ct()` and cancelling the `CancellationToken`; both drop the transport. Rust earns its place on deployment (one static binary, no interpreter on the target host, trivially containerized), footprint/predictability (no GC pauses; cheap many-idle-stdio-subprocesses pattern), and compile-time correctness (`Result<CallToolResult, McpError>` and `Parameters<T>` move error-shape and validation bugs in front of `cargo check`). It does not earn its place on iteration speed (every schema tweak is a recompile, versus seconds of hot reload for Python/TS in an Inspector session), team factors (scarcer expertise, proc-macro diagnostics), or ecosystem (no legacy HTTP+SSE by design, fewer framework adapters) — the defensible position is prototype in Python or TS, port to rmcp when deployment, latency, or footprint demands it.

**Grading guide:** 3 pts the four modes' wire behavior (incl. `Initialize` ≡ `serve()`); 2 pts `preferred_versions`/`legacy_version`; 3 pts the unbounded startup wait + both mitigations; 4 pts when Rust wins (≥2 concrete reasons) and 3 pts when it does not.
**Common traps:** claiming `serve()` probes discover first; claiming Discover still sends `notifications/initialized`; recommending Rust for prototyping.
**Lesson:** `seasons/season-03/lessons/03-07-rust-sdk-rmcp.md` §4.6; §14 Engineering Trade-offs; §12 Security Implications (startup-wait DoS).

---

## Section C — Code Comprehension (25 points)

### Q10 — Reference answer

**(a)** An empty `path` is a malformed request: the server cannot run anything, so the protocol-error channel is right. `Err(McpError::invalid_params("path must be non-empty", None))` produces a JSON-RPC error with code `-32602`; the client renders it opaquely, which is acceptable because no smarter caller behavior recovers from an empty required argument — the request should be rejected, not conversed with.

**(b)** The `matches.is_empty()` return is the misuse. The tool *ran*: it scanned the file and found nothing, which is a tool-level failure the caller should see ("no error lines found in 'app.log'" is information — possibly the answer the user wanted). Because `Err(McpError)` renders opaquely, the caller never sees the message; the model cannot learn that the scan succeeded-but-empty and cannot react. The corrected return:

```rust
return Ok(CallToolResult::error(vec![ContentBlock::text(
    format!("no error lines found in '{path}'"),
)]));
```

**(c)** The generated `inputSchema` is a JSON Schema 2020-12 object with two properties: `path` (type `string`, required, `description: "Log file to scan."` from the field's doc comment) and `limit` (type `integer`, optional — `#[serde(default)] limit: Option<u32>` means it is not in `required` — with `description: "Maximum number of matches to return."`). The struct's type name `ScanParams` and any documentation on the struct itself are ignored; only field names, field types, and field documentation are used.

**Grading guide:** (a) 8 pts — malformed-request classification, `-32602`, opaque rendering acceptable here; (b) 10 pts — tool-ran classification, caller never sees the message, exact corrected statement (4 pts for the fix alone); (c) 7 pts — both properties with types (3), required vs optional with the `#[serde(default)]` reason (2), doc-comment descriptions and the ignored struct name (1), 2020-12 dialect (1).
**Common traps:** "fixing" (a) into a tool error; returning `CallToolResult::success` for (b); putting `ScanParams` into the schema as a title/description.
**Lesson:** `seasons/season-03/lessons/03-07-rust-sdk-rmcp.md` §4.2; §4.3; §9.1 A tools-only infra server: schema derivation + the error split; §11 Common Mistakes.
