# logsearch-mcp — Chapter 03-07: The Rust SDK (rmcp)

A read-only **log-search** MCP server — regex search, level counts, and file
listing over a sandboxed data directory — built on the official **Rust SDK**
(`rmcp` **3.16.0**, crates.io, verified 2026-12-21) and served over stdio.
This project *is* the chapter 03-07 lab: read `src/lib.rs` top to bottom and
every macro maps to a wire message you already wrote by hand in Season 02.

> **Prerequisite:** Seasons 01–02 complete. You hand-rolled a raw JSON-RPC
> dispatcher (`seasons/season-02/season-project/raw-mcp/`), so nothing here is
> magic: `#[tool]` is a compile-time macro over a `tools/list` entry plus a
> `tools/call` dispatch arm, and `serve(stdio())` is the framed stdin/stdout
> loop you wrote yourself. The season rule holds: *never trust an abstraction
> you cannot map to the wire.*

---

## 1. What this lab teaches

1. **The macro trio** — `#[tool_router(server_handler)]` on the tools impl
   (the tools-only shortcut that also generates the `ServerHandler` impl),
   `#[tool(description = "...")]` on each method, and the two-block
   alternative (`#[tool_router]` + `#[tool_handler(name = ..., version = ...,
   instructions = ...)]`) for when you need custom server metadata
   (rust/README.md §Tools; crates/rmcp-macros README).
2. **`Parameters<T>` + schemars** — tool arguments are structs deriving
   `Deserialize` + `schemars::JsonSchema`; the SDK derives the `inputSchema`
   (JSON Schema draft **2020-12**, the dialect MCP requires) from the struct's
   fields and deserializes `tools/call` arguments into
   `Parameters(Args { .. }): Parameters<Args>` (rust/README.md §JSON Schema
   2020-12). Field descriptions come from `#[schemars(description = "...")]`
   or doc comments; the *type's* name and docs are ignored — only fields flow.
3. **Tool errors vs protocol errors** — the lab's central lesson, straight
   from the README: `Ok(CallToolResult::error(vec![...]))` is a failure the
   caller *sees* (the client renders your content); `Err(McpError::invalid_params(..))`
   is the server refusing to process the request at all (clients render these
   opaquely). The lab exercises both, deliberately.
4. **Serving over stdio** — `#[tokio::main]`, `serve(stdio())`, `waiting()`,
   and why a stdio server "hangs" when run bare in a terminal (it is waiting
   for a client's lifecycle messages — correct behavior).
5. **The 2026-07-28 lifecycle modes** — rmcp implements the `2026-07-28`
   spec while staying compatible with `2025-11-25`; `serve()` is the legacy
   `initialize` lifecycle, and clients opt into the modern one with
   `ClientServiceExt::serve_with_lifecycle(transport, ClientLifecycleMode::Discover{..} | Auto{..})`
   (rust/README.md §Client lifecycle modes).
6. **Path containment** — the Season 01 discipline, enforced before any file
   is touched: no absolute paths, no `..`, plus a canonicalize re-check when
   the file exists.

## 2. Required packages (pinned at install time)

| Crate | Version (verified 2026-12-21) | Why |
|---|---|---|
| `rmcp` | **3.16.0** (crates.io) — `features = ["server", "schemars", "transport-io"]` | the SDK: `server` (tool system), `transport-io` (stdio), `schemars` (schema generation); `macros` is on by default |
| `tokio` | 1 (features: `macros`, `rt-multi-thread`) | async runtime (`#[tokio::main]`, `#[tokio::test]`) |
| `serde` | 1 (derive) | `Deserialize` on the args structs |
| `serde_json` | 1 | wire-shape assertions in the tests |
| `schemars` | 1 | the README's third-dependency set; the code derives through the `rmcp::schemars` re-export so versions can never drift |
| `regex` | 1 | the search tool itself |

Toolchain: **Rust ≥ 1.85** (edition 2024 requires it; declared via
`rust-version = "1.85"`). The documented install line is
`cargo add rmcp --features server` — this lab adds the two features the
README's transport/feature tables require for what it uses
(`transport-io` for stdio, `schemars` for input schemas).

## 3. Setup and run

```bash
cd seasons/season-03/season-project/logsearch-mcp
cargo build          # compiles the server + tests
cargo test           # offline, deterministic: fixture-driven integration tests
cargo run            # serves on stdio against tests/data/ (waits for a client)
```

`cargo run` prints its banner to **stderr** and then blocks in `serve()`,
waiting for a client's lifecycle input — that is correct stdio-server
behavior, not a hang. Point a client or the Inspector at it:

```bash
npx @modelcontextprotocol/inspector cargo run
# or directly:
npx @modelcontextprotocol/inspector ./target/debug/logsearch-mcp
```

The data directory defaults to `tests/data` (the committed fixture); override
with `LOGSEARCH_DATA_DIR=/path/to/logs cargo run`. No network, no paid APIs,
no ports — everything is local file I/O under one sandboxed directory.

## 4. Project layout

| File | Role |
|---|---|
| `src/lib.rs` | The `LogSearch` server: args structs, path containment, the `#[tool_router(server_handler)]` impl with the three tools |
| `src/main.rs` | `#[tokio::main]` + `serve(stdio())` + `waiting()`; stderr-only logging |
| `tests/integration.rs` | `#[tokio::test]` + `#[test]`: direct tool-method calls over the fixture — success, tool-error, and protocol-error paths |
| `tests/data/sample.log` | The deterministic fixture (12 lines) |
| `Cargo.toml` | Pinned deps + feature flags |
| `.gitignore` | `/target` |

## 5. The three tools

| Tool | Args | Behavior |
|---|---|---|
| `search_logs` | `{ pattern, path, max_hits? }` | regex search over one file; returns matched lines with line numbers, capped at `max_hits` (default 20) |
| `count_levels` | `{ path }` | counts lines by level token (ERROR/WARN/INFO/DEBUG/other) |
| `list_files` | — | lists the searchable files under the data directory |

## 6. Python ↔ Rust mapping (Season 03 framing)

You built the Python lab on `mcp` 2.4.0 (chapter 03-01). The same concepts,
different runtime:

| Concept | Python SDK 2.4.0 | Rust rmcp 3.16 |
|---|---|---|
| Install | `uv add "mcp[cli]"` | `cargo add rmcp --features server` |
| Server object | `MCPServer("Name")` + decorators | a `Clone` struct + `#[tool_router(server_handler)]` impl |
| Register a tool | `@mcp.tool()` on a function | `#[tool(description = "...")]` on a method |
| Argument schema | type hints → pydantic → JSON Schema 2020-12 | struct deriving `Deserialize` + `schemars::JsonSchema` → JSON Schema 2020-12 |
| Receiving arguments | function parameters | `Parameters(Args { .. }): Parameters<Args>` |
| Field description | `Field(description=...)` | `#[schemars(description = "...")]` (or a doc comment) |
| Tool-level failure (caller sees it) | error-marked tool result | `Ok(CallToolResult::error(vec![ContentBlock::text(..)]))` |
| Protocol error (opaque) | raised `MCPError` → JSON-RPC error | `Err(McpError::invalid_params(msg, None))` |
| Serve on stdio | `mcp.run()` (stdio default) | `service.serve(stdio()).await?` then `service.waiting().await?` |
| Async runtime | asyncio | tokio |
| Eras | both eras always on | `serve()` = legacy `initialize`; modern clients use `ClientLifecycleMode::Discover`/`Auto` (`ProtocolVersion::V_2026_07_28`) |
| In-process testing | `Client(mcp)` | call the `#[tool]` methods directly with `Parameters(args)` — what the generated dispatch calls |

## 7. Tool errors vs protocol errors — the exact distinction

From rust/README.md §Tools (Error handling), and exercised by the tests:

```rust
// Malformed request — the server can't run anything → protocol error.
if args.pattern.is_empty() {
    return Err(McpError::invalid_params("pattern must be a non-empty regular expression", None));
}

// Tool ran, no result → tool-level error the user should see.
if total == 0 {
    return Ok(CallToolResult::error(vec![ContentBlock::text(format!(
        "no lines in {} match /{}/", args.path, args.pattern
    ))]));
}

Ok(CallToolResult::success(vec![ContentBlock::text(text)]))
```

This lab maps each failure to its layer:

| Failure | Layer | Why |
|---|---|---|
| empty pattern | protocol (`Err`) | the server refuses to process the request at all |
| path escaping the data dir (absolute, `..`, symlink) | protocol (`Err`) | the sandbox is a precondition, not a query result |
| regex does not compile | tool (`CallToolResult::error`) | the tool ran and failed in a way the caller should see |
| file not found / unreadable | tool (`CallToolResult::error`) | the tool attempted the work; the model should read why |
| zero matching lines | tool (`CallToolResult::error`) | mirrors the README's "no rows matched" example |

## 8. Expected outputs

`cargo test` (abridged):

```text
running 13 tests
test classify_level_reads_the_second_token ... ok
test count_levels_matches_the_fixture_counts ... ok
test search_logs_finds_matches_in_the_fixture ... ok
test search_logs_with_a_bad_regex_is_a_tool_error_the_caller_sees ... ok
test search_logs_empty_pattern_is_a_protocol_error ... ok
test search_logs_refuses_paths_that_escape_the_data_dir ... ok
...
test result: ok. 13 passed; 0 failed
```

`cargo run`:

```text
logsearch-mcp: serving on stdio; data dir: tests/data   ← stderr only
```

A `search_logs` call with `{ "pattern": "connection refused", "path": "sample.log" }`
returns a text block like:

```text
sample.log: 3 line(s) match /connection refused/:
   5: 2026-12-21T09:00:05Z ERROR failed to connect to db: connection refused
   7: 2026-12-21T09:00:07Z ERROR failed to connect to db: connection refused
   9: 2026-12-21T09:00:09Z ERROR failed to connect to db: connection refused
```

And `count_levels` with `{ "path": "sample.log" }` returns exactly:

```text
sample.log (12 lines): error: 3, warn: 1, info: 6, debug: 1, other: 1
```

You can watch the two failure layers on the raw wire — the Season 02 skill of
speaking the protocol by hand:

```bash
printf '%s\n' \
  '{"jsonrpc":"2.0","id":1,"method":"initialize","params":{"protocolVersion":"2025-11-25","capabilities":{},"clientInfo":{"name":"smoke","version":"0.0.0"}}}' \
  '{"jsonrpc":"2.0","method":"notifications/initialized"}' \
  '{"jsonrpc":"2.0","id":2,"method":"tools/call","params":{"name":"search_logs","arguments":{"pattern":"[","path":"sample.log"}}}' \
  '{"jsonrpc":"2.0","id":3,"method":"tools/call","params":{"name":"search_logs","arguments":{"pattern":"x","path":"../Cargo.toml"}}}' \
  | ./target/debug/logsearch-mcp
```

The bad regex answers a *result* the model reads; the traversal attempt answers
a JSON-RPC *error*:

```json
{"jsonrpc":"2.0","id":2,"result":{"content":[{"type":"text","text":"invalid regular expression /[/: regex parse error:\n    [\n    ^\nerror: unclosed character class"}],"isError":true}}
{"jsonrpc":"2.0","id":3,"error":{"code":-32602,"message":"path must stay inside the data directory (no \"..\"): ../Cargo.toml"}}
```

## 9. Troubleshooting

| Symptom | Cause | Fix |
|---|---|---|
| `error: failed to parse ... edition 2024` / feature requires newer rustc | toolchain older than 1.85 | `rustup update stable` (edition 2024 needs ≥ 1.85) |
| `cannot find function stdio` / `serve` unresolved | missing `transport-io` / `server` features | keep `features = ["server", "schemars", "transport-io"]` (crates/rmcp README, Feature Flags + Transport features) |
| `JsonSchema` derive not found | `schemars` feature off, or deriving from a different schemars version than rmcp re-exports | enable the `schemars` feature and derive through `rmcp::schemars` (the documented import) |
| `cargo run` "hangs" after the banner | correct behavior: `serve()` waits for a client's `initialize`/discovery on stdin | connect a client (Inspector: `npx @modelcontextprotocol/inspector ./target/debug/logsearch-mcp`) |
| host reports `Unexpected token ... is not valid JSON` | something wrote to **stdout** — one `println!` corrupts the JSON-RPC stream | log with `eprintln!` only |
| tests fail with "cannot read missing.log" style errors you did not expect | working directory moved (cargo runs tests from the package root) | run `cargo test` from the crate root; the fixture path is `tests/data` |
| a caller reports an opaque error instead of your message | you returned `Err(McpError)` for a tool-level failure | return `Ok(CallToolResult::error(...))` — protocol errors are not rendered to the caller |
| `search_logs` refuses `../`-style paths | by design: path containment is a protocol-level refusal | pass paths relative to the data directory |

## 10. Sources

Every SDK call in this lab traces to the local verified doc corpus
(downloaded from `modelcontextprotocol/rust-sdk@main`, 2026-12-21):
`rust/README.md` (§Usage, §Tools incl. Error handling, §Transports, §Client
lifecycle modes, §JSON Schema 2020-12, §Capability & Protocol Version
Negotiation), `rust/crates_rmcp_README.md` (feature flags), and
`rust/crates_rmcp-macros_README.md` (the macro trio).
