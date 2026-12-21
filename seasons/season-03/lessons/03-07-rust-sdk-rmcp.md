# Chapter 03-07: The Rust SDK — rmcp

```
Chapter:      03-07
Title:        The Rust SDK — rmcp
Est. time:    5–7 hours
Prerequisites: Season 01 (Rust foundations & tokio 01-08; JSON Schema 01-02), Season 02 (all chapters; the Raw MCP project at seasons/season-02/season-project/raw-mcp/), Season 03 chapters 03-01..03-06
Lesson file:  seasons/season-03/lessons/03-07-rust-sdk-rmcp.md
Exercises:    seasons/season-03/exercises/exercise-03-07.md
Quiz:         assessments/season-03/quizzes/quiz-03-07.md
SDK pin:      rmcp 3.16.0 (crates.io, verified 2026-12-21) — `cargo add rmcp --features server`
Spec revision: 2026-07-28 (primary; 2025-11-25 interop)
```

## 1. Chapter Introduction

Season 02 ended with you hand-writing a JSON-RPC dispatcher: a pending-request
table, `_meta` injection per request, era detection, `server/discover`, MRTR,
`subscriptions/listen`. This chapter maps all of that onto **rmcp**, the
official Rust SDK (pinned **3.16.0**) — and rmcp is the most instructive of
the three SDKs to dissect, because Rust's type system makes the design
decisions visible: the two failure modes of a tool are *two different types*
(`CallToolResult` vs `McpError`), the input schema is *derived from a struct*
via `schemars`, and the 2026-07-28 lifecycle is *an enum you choose explicitly*
(`ClientLifecycleMode::Discover` vs `Auto` vs legacy `serve()`).

The repository ships two crates ([rmcp README, "Usage"]): **`rmcp`** — the
core protocol implementation (client, server, transports) — and
**`rmcp-macros`** — the procedural macros (`#[tool]`, `#[tool_router]`,
`#[tool_handler]`, `#[prompt]`, `#[prompt_router]`, `#[prompt_handler]`), on
which you do not depend directly: the `macros` feature of `rmcp` re-exports it
and is on by default. rmcp "implements the stable MCP `2026-07-28`
specification while remaining fully compatible with the `2025-11-25` release
and earlier versions."

Where Rust earns its place in an MCP fleet: a **single static binary** for
locked-down hosts, a **small flat footprint** with no GC pauses for the
many-idle-stdio-subprocesses pattern, and **predictable latency** under load.
Where it does not: iteration speed — a Python `@mcp.tool()` is one edit from a
re-test; a Rust tool is one `cargo check` away. §14 makes that trade honest.

> **Doc sources for this chapter** (local corpus, downloaded 2026-12-21):
> `rust/README.md` (the full API walkthrough), `rust/crates_rmcp_README.md`
> (feature flags), `rust/crates_rmcp-macros_README.md` (macro reference). Every
> API below is quoted from those files; nothing is taught from memory.

## 2. Learning Objectives

After completing this chapter you can:

1. Set up an rmcp project (`cargo add rmcp --features server`) and know which
   features gate which transports (`transport-io`, `transport-child-process`,
   `transport-streamable-http-server`, `transport-streamable-http-client-reqwest`,
   `transport-worker`); `server` and `macros` are defaults.
2. Build a tools-only server with `#[tool_router(server_handler)]` +
   `#[tool(description = ...)]` + `Parameters<ArgsStruct>`, and explain how
   `inputSchema`/`outputSchema` derive from struct fields via `schemars`
   (JSON Schema 2020-12) — field names, types, doc comments; the type name and
   type-level docs are ignored.
3. State the exact distinction between a **tool result**
   (`Ok(CallToolResult::success/error(vec![...]))` — the client renders your
   content) and a **protocol error** (`Err(McpError::invalid_params(..))` —
   clients render these opaquely), and choose per failure whose problem it is.
4. Implement resources (`list_resources`/`read_resource`/
   `list_resource_templates`) and prompts (`#[prompt_router]`/`#[prompt]`,
   `#[prompt_handler]`) on `ServerHandler`, with capabilities in `get_info()`.
5. Serve over stdio (`stdio()`) and Streamable HTTP — including the stateless
   mode `2026-07-28` serves *automatically*, `with_legacy_session_mode(false)`
   for legacy clients, and mounting `StreamableHttpService` on axum.
6. Explain the client lifecycle modes: `serve()` = legacy `initialize`;
   `ClientServiceExt::serve_with_lifecycle(transport,
   ClientLifecycleMode::Discover{..} | Auto{..})`; Discover sends no
   `notifications/initialized` and stamps `_meta` on every request.
7. Summarize (with README pointers) rmcp's elicitation (form + URL,
   `elicit_safe!`), subscriptions (`listen` + `SubscriptionFilter`), tasks
   (`TaskManager`, `resultType: "task"`), MRTR (`InputRequiredResult`, sealed
   `requestState`), and client caching (`ClientCacheConfig`).
8. Judge when a Rust MCP server is right, and when compiled-development
   iteration cost outweighs the deployment wins.

## 3. Prerequisites

- **Season 01**: Rust foundations and tokio (`01-08`), JSON Schema (`01-02`),
  JSON-RPC (`01-03`).
- **Season 02**: per-request `_meta`, `server/discover`, MRTR, tasks,
  subscriptions (`02-04`, `02-09`, `02-10`, `02-11`); the Raw MCP project
  (`seasons/season-02/season-project/raw-mcp/`) is the reference for
  everything rmcp generates.
- **Season 03**: chapters 03-01..03-06, so "SDK abstraction → wire message" is
  already a habit.
- Rust stable toolchain; tokio/serde/schemars are rmcp's documented
  dependencies. No paid APIs; a laptop runs everything here.

## 4. Theory: Detailed Explanation

### 4.1 Install and features

`cargo add rmcp --features server` is the documented install. Third-party
dependencies: **tokio**, **serde**, and **schemars** for "Json Schema
generation (version 2020-12)" — exactly the Season 01 stack. Feature flags
([crates/rmcp README]): `server` and `macros` are on by default; `client`,
`schemars`, `elicitation`, `auth` are opt-in. The transport features matter
operationally: `transport-io` is *server-side* stdio, `transport-child-process`
is *client-side* stdio (spawns the server), and the Streamable HTTP client
comes as a transport-agnostic core (`transport-streamable-http-client`) plus
the default reqwest backend (`transport-streamable-http-client-reqwest`).
TLS backends: `reqwest` (rustls, recommended default), `reqwest-native-tls`,
`reqwest-tls-no-provider`.

### 4.2 Tools: the macro stack, mapped to the wire

```rust
#[derive(Debug, serde::Deserialize, schemars::JsonSchema)]
struct AddParams { a: i32, b: i32 }

#[derive(Clone)]
struct Calculator;

#[tool_router(server_handler)]
impl Calculator {
    #[tool(description = "Add two numbers")]
    fn add(&self, Parameters(AddParams { a, b }): Parameters<AddParams>) -> String {
        (a + b).to_string()
    }
}
```

Map this to Raw MCP: `#[tool_router(server_handler)]` generates the
`ServerHandler` whose `list_tools` answers `tools/list` with a `Tool` per
`#[tool]` method and whose `call_tool` dispatches `tools/call` by name. The
schemas are "derived from the fields of `T`", and the README is precise:
"The type name and documentation on `T` are ignored; only field names, field
types, and field documentation are used" — Rust doc comments become schema
`description`s, the same channel Python gets from docstrings and TS from
`.describe()`. `Parameters<AddParams>` is where the generated `call_tool`
deserializes `params.arguments` before your method runs — the serde version
of the validation step you wrote by hand.

For "custom server metadata or multiple capabilities (tools + prompts)", use
two blocks: `#[tool_router]` on the methods impl, then
`#[tool_handler(name = "calculator", version = "1.0.0", instructions = "...")]
impl ServerHandler for Calculator {}`. The macros README: the optional
`server_handler` flag "elides a separate `#[tool_handler]` block for tools-only
servers" and "expands `#[tool_handler]` in a second macro pass."

### 4.3 The two failure modes, as types

The README's rule: "Two failure modes, chosen by **whose problem it is**."

- **Tool-level error** — `Ok(CallToolResult::error(vec![...]))`. "The tool
  ran but failed in a way the caller should see (no rows matched, upstream
  500). The client renders your `content`, so the message reaches the user.
  Use this for almost every 'the tool ran and didn't work' case."
- **Protocol error** — `Err(McpError)` with a JSON-RPC code (e.g.
  `McpError::invalid_params(..)`). "Use this when the server can't route or
  process the request at all; clients render these opaquely, so the caller
  does **not** see your message."

On the wire: a `CallToolResult` with `isError: true` and content blocks vs a
JSON-RPC error object with `code`/`message` — the two shapes from 02-05. The
Python SDK encodes the split as `ToolError` vs `MCPError` (03-09); rmcp encodes
it in the return type `Result<CallToolResult, McpError>`, so the compiler
enforces the choice. `McpError` is an alias: `use rmcp::ErrorData as McpError;`.

### 4.4 Resources and prompts

Resources are trait methods: implement `list_resources()`, `read_resource()`,
and optionally `list_resource_templates()` on `ServerHandler`, and "Enable the
resources capability in `get_info()`" (`ServerCapabilities::builder()
.enable_resources().build()`). The README example returns `Resource::new(uri,
name)`, matches URIs in `read_resource`, answers text with
`ResourceContents::text(body, &uri)` and binary with
`ResourceContents::blob(base64, uri).with_mime_type(...)`, declares
`ResourceTemplate::new("users://{user_id}/profile", "user-profile")`, and
misses with `McpError::resource_not_found("resource_not_found",
Some(json!({ "uri": ... })))`. That is `resources/list`, `resources/read`,
`resources/templates/list`, and the `-32602`-with-URI-in-`data` error from
02-06, one method each.

Prompts return to macros: `#[prompt_router]` on an impl block (the struct then
holds a `prompt_router: PromptRouter<Self>` field built by
`Self::prompt_router()`), `#[prompt(name = ..., description = ...)]` on
methods, `#[prompt_handler]` on the `ServerHandler` impl. Return types:
`Vec<PromptMessage>`, `GetPromptResult`, or `Result<T, McpError>`; arguments
are `Parameters<ArgsStruct>` exactly like tools, so `prompts/get` validation
is the same serde pass as `tools/call`.

### 4.5 Transports and the stateless default

| Transport | Feature(s) | Notes |
|---|---|---|
| stdio | `transport-io` (server) | stdin/stdout; the standard way to launch local servers |
| Child process | `transport-child-process` (client) | spawn a server binary, talk over its stdio |
| Streamable HTTP (server) | `transport-streamable-http-server` | a Tower service you mount on any router |
| Streamable HTTP (client) | `transport-streamable-http-client-reqwest` | reqwest-based |
| Worker / in-process | `transport-worker` | embedding or testing without real I/O |

Two facts deserve emphasis. First, **`2026-07-28` is served statelessly by
default**: "Per SEP-2567, `rmcp` serves the `2026-07-28` draft statelessly
**automatically**: no `Mcp-Session-Id`, no standalone GET/DELETE stream, and
no `Last-Event-ID` resumption" — the sessionless-by-construction property you
proved in 02-11. `legacy_session_mode` "only controls behavior for *legacy*
protocol versions (`< 2026-07-28`)". Second, the `2024-11-05` HTTP+SSE
transport is "a deliberate non-goal": rmcp "ships **no legacy HTTP+SSE client
or server transport**"; front such servers with a proxy. Responses arrive as
either a single `application/json` body or a `text/event-stream` stream — "rmcp
handles both automatically... There is no separate 'SSE transport' to
configure." The client allows up to 16 ordinary POSTs at once
(`max_concurrent_requests`; `1` is serial, `0` is treated as `1`); cancellation
and replies use a separate queue with one extra POST slot and a
`control_request_timeout` defaulting to five seconds.

### 4.6 Lifecycle: `serve()` vs `serve_with_lifecycle`

- `serve()` uses "the legacy MCP lifecycle: the client sends `initialize`,
  receives the negotiated server information, and then sends
  `notifications/initialized`."
- `ClientServiceExt::serve_with_lifecycle(transport, mode)` selects
  explicitly: `ClientLifecycleMode::Discover { preferred_versions:
  vec![ProtocolVersion::V_2026_07_28] }`, or `Auto { preferred_versions,
  legacy_version: Some(ProtocolVersion::V_2025_11_25) }`, which "probe[s] the
  discover lifecycle and fall[s] back when a legacy server reports that
  server/discover is not implemented or does not respond within 10 seconds."
- "Discover startup does not send `notifications/initialized`; discovery
  completes startup, and each subsequent request carries its protocol
  version, client information, and capabilities in `_meta`" — the per-request
  envelope from 02-04, stated as SDK behavior. `ClientLifecycleMode::
  Initialize` equals plain `serve()`.

Server-side, `serve()` "waits for peer input that establishes the protocol
lifecycle, such as `initialize` from a legacy client", and the README warns:
"`serve()` puts no limit on the startup wait... If the server accepts
connections from peers you do not trust, wrap the call in
`tokio::time::timeout`, or start it with `serve_with_ct()` and cancel that
token; both drop the transport." Afterwards messages are handled in the
background; `server.waiting().await?` waits for shutdown, `server.cancel()`
cancels.

### 4.7 The 2026-07-28 feature set, briefly

Each has a README section; these summaries are the map, the README is the
territory.

- **Elicitation** — form mode (structured fields with a JSON Schema) or URL
  mode (send the user to a page and wait). Server: derive `JsonSchema`,
  whitelist with `elicit_safe!(UserInfo);`, call
  `ctx.peer.elicit::<UserInfo>("Please provide your name")` — `Ok(Some(info))`
  on accept; decline/cancel come back as `ElicitationError` variants. URL
  mode: `ctx.peer.elicit_url(message, url, elicitation_id)` →
  `ElicitationAction::Accept/Decline/Cancel`. Client: implement
  `ClientHandler::create_elicitation`, declare modes in `get_info()`;
  "requests for an undeclared mode are rejected with `-32602` before your
  handler runs."
- **Subscriptions** — `2026-07-28` "replaces `resources/subscribe`,
  `resources/unsubscribe`, and the standalone HTTP GET stream with the
  transport-neutral, long-lived `subscriptions/listen` request." Server:
  `accepted_subscription_filter()` + `async fn listen(&self, context:
  SubscriptionContext)`; the SDK "intersects the handler's filter with the
  requested categories and the capabilities advertised by `get_info()`", sends
  the acknowledgment before `listen`, and tags every sink notification with the
  listen request ID. Client: `client.listen(SubscriptionFilter::builder()
  .tools_list_changed().resource_subscription("file:///config.json").build())`,
  then `subscription.next().await` — 64 buffered notifications
  (`listen_with_capacity()`; `Subscription::end()` reports
  `SubscriptionEnd::Lagged`). "subscription state is not resumed across HTTP
  or stdio reconnects."
- **Tasks** — rmcp implements the MCP Tasks extension (SEP-2663,
  `io.modelcontextprotocol/tasks`): the client declares the extension; the
  server decides per request whether to materialize a `tools/call` as a task,
  returning a `CreateTaskResult` (`resultType: "task"`); the client polls
  `tasks/get`, answers `tasks/update`, cancels `tasks/cancel`. Server-side:
  `rmcp::task_manager::TaskManager`, gated on `context.client_capabilities()
  .is_some_and(|caps| caps.supports_tasks())` before returning
  `CallToolResponse::Task(...)`.
- **MRTR** — a server can answer `tools/call`/`prompts/get`/`resources/read`
  with an `InputRequiredResult` instead of a final result; "The exchange is
  stateless — the server carries its progress in an opaque `requestState` that
  the client echoes back verbatim." Seal with a `RequestStateCodec`
  (`seal_json`/`open_json`, HMAC-tagged, `request-state` feature). The README's
  security note is binding: "`requestState` is untrusted... A stateless server
  that stores meaningful data in it MUST verify integrity first." Multi-replica
  rotation: `RequestStateCodec::new_with_keyring` with `with_rs1_signing` /
  `with_rs1_fallback`. Client: the high-level helpers drive MRTR automatically
  "up to `DEFAULT_MRTR_MAX_ROUNDS` (10)"; `call_tool_with_mrtr_max_rounds`
  picks a cap; `call_tool_once` is manual mode.
- **Caching** — rmcp clients "transparently cache responses that carry the
  SEP-2549 caching hints (`ttlMs` / `cacheScope`)" for `server/discover`,
  `tools/list`, `prompts/list`, `resources/list`, `resources/templates/list`,
  and `resources/read`. "Caching is on by default but only stores a response
  when the server sends a positive `ttlMs`"; entries expire by TTL, are
  partitioned by scope, and are invalidated by matching `list_changed` /
  `resource updated` notifications. Tune with
  `peer.set_response_cache_config(ClientCacheConfig::default()
  .with_default_ttl(..).with_max_ttl(..).with_max_entries(1024)
  .with_private_partition(user_id).with_serve_stale_on_error(false))`;
  disable with `ClientCacheConfig::disabled()`. Note the default
  `serve_stale_on_error`: "a failed re-fetch returns the last cached response
  (even if expired) as `Ok(..)` instead of an error."

Two deprecations carry over from Season 02: **sampling** and **roots** are
deprecated (SEP-2577) in rmcp too — both README sections carry the marker
"Deprecated (SEP-2577)... It remains fully functional for now" — as does
protocol logging. New servers should not build on them.

### 4.8 Pagination and negotiation

`list_all_tools()` and friends walk every page, "but never more than 64 pages
(`rmcp::model::DEFAULT_LIST_ALL_MAX_PAGES`, matching the TypeScript SDK's
`listMaxPages`)": a server that keeps returning a cursor is answered with
`ServiceError::ListPaginationExceeded`. Use `*_with_max_pages` for bigger
catalogs, or page manually with `PaginatedRequestParams { meta: None, cursor }`.
Capabilities: declare with the `ServerCapabilities` builder in `get_info()`
(`enable_tools()`, `enable_prompts()`, `enable_resources()`,
`enable_tool_list_changed()`, ...); "Macros like `#[tool_handler]` /
`#[prompt_handler]` set the relevant flags automatically"; read the peer's via
`peer.peer_info()`. Protocol versions: `ProtocolVersion::LATEST`,
`V_2026_07_28`, `V_2025_11_25`, `KNOWN_VERSIONS`; "Version-specific behavior
(SEP-2243 headers, SEP-2567 stateless serving, the SEP-2575 subscription
model) is gated on the negotiated version."

## 5. Fundamental Concepts

- **`ServiceExt::serve` / `ClientServiceExt`** — bind a handler to a transport
  and run the protocol loop; one call replaces your Raw MCP read/write pumps.
- **`ServerHandler` / `ClientHandler` traits** — the two roles. Everything
  server-side (tools, resources, prompts, completions, `listen`, `set_level`)
  is a trait method; macros generate the tool/prompt methods.
- **`Parameters<T>`** — turns `params.arguments` into a typed struct via
  serde, and (with `schemars::JsonSchema` on `T`) into the advertised JSON
  Schema 2020-12.
- **`CallToolResult` vs `McpError`** — tool result vs protocol error; the type
  system makes "whose problem is it" a compile-time decision.
- **`RequestContext<RoleServer>` / `SubscriptionContext` /
  `NotificationContext`** — per-call contexts carrying `peer` (the channel
  back to the client), request IDs, and cancellation.
- **`ClientLifecycleMode`** — legacy `initialize` vs modern `server/discover`
  as an explicit enum, with `Auto` fallback.
- **Tower-service Streamable HTTP** — `StreamableHttpService` mounts on any
  axum/hyper router; the transport is a library component, not a process.
- **Feature-gated transports** — what you can even compile is a Cargo feature
  decision; `IntoTransport` adapts `(Sink, Stream)`, `(AsyncRead,
  AsyncWrite)`, or a `Worker` into a transport.

## 6. Technical Architecture

```
              your code                        rmcp (crate)                wire
┌────────────────────────────────┐  ┌───────────────────────────────────┐
│ #[tool_router] impl block      │  │ generated ServerHandler:          │
│  #[tool] fn ...                │──│  list_tools  → tools/list        │──▶ JSON-RPC
│  Parameters<Args>              │  │  call_tool    → tools/call        │  over stdio
│ ServerHandler impl (resources, │  │  schema build (schemars, 2020-12) │  or HTTP
│  prompts, listen, get_info)    │  │ dispatcher: pending-request table,│
└────────────────────────────────┘  │  _meta envelope, era gating       │
                                    │ transport: stdio | StreamableHTTP │
                                    └───────────────────────────────────┘
```

Layer by layer: (1) **your handler layer** — structs, trait impls,
macro-generated routers; pure application logic, no framing, no IDs.
(2) **the macro layer** — `#[tool_router]`/`#[tool_handler]` generate the
`list_*`/`call_*` methods, capability flags, and schema serialization — the
code you wrote by hand in `raw_mcp`'s registry. (3) **the service layer** —
`serve()` owns the connection: performs (or awaits) protocol startup, then
dispatches in the background; `Peer` is the typed channel for the other
direction. (4) **the transport layer** — pluggable `Transport` impls behind
Cargo features; Streamable HTTP server-side is a Tower service, so the
"server" can be one route in a larger axum app. Client-side the mirror image
holds: `ClientConfig` + transport + `serve_with_lifecycle` yields a running
client whose `list_all_*`/`call_tool`/`listen` methods are your Season 02
client loop with types attached.

## 7. Internal Execution Details

- **Startup semantics.** For a server, `serve()` blocks until lifecycle input
  arrives; "A stdio MCP server is normally launched by an MCP client as a
  child process. Running the executable alone in a terminal can leave this
  await pending because no client has sent protocol messages yet."
- **Startup cancellation.** `serve_with_ct(ct)` starts with a
  `CancellationToken`; cancelling drops the transport. "Tokio's stdin uses a
  blocking read that cannot be cancelled, so runtime shutdown may still wait
  for input or EOF."
- **Streamable HTTP session creation.** "Streamable HTTP creates a session
  only for an `initialize` request, so this wait does not arise there" — the
  modern path never waits for a handshake.
- **Stateless HTTP and per-request handlers.** "Because there is no
  per-session state, the `service_factory` runs per request. Keep shared
  state (DB pools, caches) in a `Clone` handle captured by the closure; don't
  rely on in-memory state surviving between requests."
- **Subscription buffering.** `listen()` buffers up to 64 notifications per
  subscription; a consumer that falls behind gets `SubscriptionEnd::Lagged`
  from `Subscription::end()`.
- **MRTR round budget.** The client's auto loop stops at
  `DEFAULT_MRTR_MAX_ROUNDS` (10); the server must treat `requestState` as
  untrusted input — verify integrity (HMAC via `RequestStateCodec`) or keep
  state server-side and use `requestState` only as an opaque handle.
- **Cache staleness policy.** With the default `serve_stale_on_error`, a
  failed re-fetch silently serves the last cached response; a cached response
  reports the `ttlMs` *left* on its entry, and a stale entry served after a
  failed re-fetch reports `0`.
- **Pagination guard.** 64 pages max in `list_all_*`; treat
  `ServiceError::ListPaginationExceeded` as "raise the cap or page manually",
  not "no results".

## 8. Diagrams

**Era selection at connect (client side):**

```
          serve_with_lifecycle(transport, mode)
                        │
      ┌─────────────────┴───────────────────┐
      │ Discover                          │ Auto
      │  send server/discover             │  send server/discover
      │  ├─ DiscoverResult → connected    │  ├─ DiscoverResult → connected
      │  │  (no notifications/initialized; │  ├─ "not implemented" or
      │  │   every request carries _meta)  │  │  timeout (10 s)
      │  └─ error → connect fails         │  │  └─▶ initialize handshake
      └────────────────────────────────────┘  │       (legacy_version)
      serve() ≡ ClientLifecycleMode::Initialize:
        initialize → result → notifications/initialized → connected
```

**Tool call, both failure modes:**

```
 tools/call {name:"lookup", arguments:{...}}
        │
        ▼
  generated call_tool: serde-deserialize Parameters<LookupArgs>
        │
   ┌────┴───────────────────────────┐
   │ un-routable / malformed       │ tool ran
   ▼                               ▼
 Err(McpError::invalid_params)  Ok(CallToolResult::…)
   │                               ├─ success(vec![ContentBlock…]) → isError:false
   ▼                               └─ error(vec![ContentBlock…])   → isError:true
 JSON-RPC error object              (content rendered by client)
 (code -32602; opaque to caller)
```

**Stateless Streamable HTTP deployment:**

```
        axum Router
   POST /mcp ─▶ StreamableHttpService::new(|| Ok(Handler::new()),
                    LocalSessionManager::default().into(),
                    StreamableHttpServerConfig::default()
                      .with_legacy_session_mode(false)
                      .with_json_response(true))
                    │
                    ▼
       2026-07-28: one self-contained POST per request
       (no Mcp-Session-Id, no GET stream, no Last-Event-ID)
```

## 9. Code Examples

All three examples are assembled from the README's documented APIs. Versions:
rmcp 3.16.0, tokio, serde, schemars, axum for the HTTP mount.

### 9.1 A tools-only infra server: schema derivation + the error split

```rust
use rmcp::{
    handler::server::wrapper::Parameters, schemars, tool, tool_router,
    ServiceExt, transport::stdio,
};
use rmcp::model::{CallToolResult, ContentBlock};
use rmcp::ErrorData as McpError;

#[derive(Debug, serde::Deserialize, schemars::JsonSchema)]
struct ListDeploysParams {
    /// Environment to inspect, e.g. "staging" or "prod".
    environment: String,
    /// Maximum number of entries to return.
    #[serde(default)]
    limit: Option<u32>,
}

#[derive(Debug, serde::Deserialize, schemars::JsonSchema)]
struct PromoteParams {
    /// Build identifier produced by CI.
    build_id: String,
    /// Target environment for the promotion.
    environment: String,
}

#[derive(Clone, Default)]
struct DeployBoard {
    // Shared state lives in Clone-able handles (§7): pools, caches, config.
    recent: std::sync::Arc<tokio::sync::Mutex<Vec<(String, String)>>>,
}

#[tool_router(server_handler)]
impl DeployBoard {
    #[tool(description = "List recent deployments for an environment")]
    async fn list_deploys(
        &self,
        Parameters(args): Parameters<ListDeploysParams>,
    ) -> Result<CallToolResult, McpError> {
        if args.environment.is_empty() {
            // The server cannot even interpret the request → protocol error.
            return Err(McpError::invalid_params("environment must be non-empty", None));
        }
        let rows = self.recent.lock().await;
        let matched: Vec<_> = rows.iter()
            .filter(|(env, _)| *env == args.environment)
            .take(args.limit.unwrap_or(10) as usize)
            .collect();
        if matched.is_empty() {
            // The tool ran; nothing matched → tool-level error the caller sees.
            return Ok(CallToolResult::error(vec![ContentBlock::text(
                format!("no deployments found for '{}'", args.environment),
            )]));
        }
        let body = matched.iter()
            .map(|(env, build)| format!("{env}: {build}"))
            .collect::<Vec<_>>().join("\n");
        Ok(CallToolResult::success(vec![ContentBlock::text(body)]))
    }

    #[tool(description = "Promote a build to an environment")]
    async fn promote(
        &self,
        Parameters(args): Parameters<PromoteParams>,
    ) -> Result<CallToolResult, McpError> {
        if !args.build_id.starts_with("b-") {
            // A smarter model could have passed a valid id → tool-level error.
            return Ok(CallToolResult::error(vec![ContentBlock::text(format!(
                "build id '{}' is not valid; ids look like 'b-1234'", args.build_id,
            ))]));
        }
        self.recent.lock().await
            .push((args.environment.clone(), args.build_id.clone()));
        Ok(CallToolResult::success(vec![ContentBlock::text(format!(
            "promoted {} to {}", args.build_id, args.environment
        ))]))
    }
}

#[tokio::main]
async fn main() -> anyhow::Result<()> {
    let service = DeployBoard::default().serve(stdio()).await?;
    service.waiting().await?;
    Ok(())
}
```

The two `return`s in `list_deploys` are the whole §4.3 distinction: an empty
`environment` is a protocol error (nothing ran; the caller sees an opaque
`-32602`); an empty result set is a tool error whose text the client renders.

### 9.2 Resources and templates on `ServerHandler`

```rust
use rmcp::{
    ErrorData as McpError, RoleServer, ServerHandler, ServiceExt,
    model::*, service::RequestContext, transport::stdio,
};
use serde_json::json;

#[derive(Clone)]
struct OpsRegistry;

impl ServerHandler for OpsRegistry {
    fn get_info(&self) -> ServerConfig {
        ServerConfig::new(ServerCapabilities::builder().enable_resources().build())
    }

    async fn list_resources(
        &self,
        _request: Option<PaginatedRequestParams>,
        _context: RequestContext<RoleServer>,
    ) -> Result<ListResourcesResult, McpError> {
        Ok(ListResourcesResult {
            resources: vec![
                Resource::new("file:///etc/mcp/limits.json", "limits"),
                Resource::new("memo://runbook", "runbook"),
            ],
            next_cursor: None,
            meta: None,
        })
    }

    async fn read_resource(
        &self,
        request: ReadResourceRequestParams,
        _context: RequestContext<RoleServer>,
    ) -> Result<ReadResourceResult, McpError> {
        match request.uri.as_str() {
            "file:///etc/mcp/limits.json" => Ok(ReadResourceResult::new(vec![
                ResourceContents::text(r#"{"max_concurrent": 16}"#, &request.uri),
            ])),
            // Template-expanded URI: the client filled {hostname} from the
            // template below and passed the concrete URI back.
            uri if uri.starts_with("host://") && uri.ends_with("/status") => {
                let host = uri.trim_start_matches("host://").trim_end_matches("/status");
                Ok(ReadResourceResult::new(vec![ResourceContents::text(
                    format!(r#"{{"host": "{host}", "up": true}}"#),
                    uri,
                )]))
            }
            _ => Err(McpError::resource_not_found(
                "resource_not_found",
                Some(json!({ "uri": request.uri })),
            )),
        }
    }

    async fn list_resource_templates(
        &self,
        _request: Option<PaginatedRequestParams>,
        _context: RequestContext<RoleServer>,
    ) -> Result<ListResourceTemplatesResult, McpError> {
        Ok(ListResourceTemplatesResult {
            resource_templates: vec![
                ResourceTemplate::new("host://{hostname}/status", "host-status"),
            ],
            next_cursor: None,
            meta: None,
        })
    }
}

#[tokio::main]
async fn main() -> anyhow::Result<()> {
    let service = OpsRegistry.serve(stdio()).await?;
    service.waiting().await?;
    Ok(())
}
```

A client consumes it with the documented calls: `client.list_all_resources()`,
`client.read_resource(ReadResourceRequestParams::new("host://web-1/status"))`,
`client.list_all_resource_templates()`.

### 9.3 Streamable HTTP (stateless) + a lifecycle-aware client

```rust
// --- server: feature transport-streamable-http-server ---
use rmcp::transport::streamable_http_server::{
    StreamableHttpService, StreamableHttpServerConfig,
    session::local::LocalSessionManager,
};

fn router() -> axum::Router {
    let config = StreamableHttpServerConfig::default()
        .with_legacy_session_mode(false) // stateless for legacy versions too
        .with_json_response(true);       // plain JSON replies for simple tools

    let service = StreamableHttpService::new(
        || Ok(DeployBoard::default()),   // fresh handler per request (§7)
        LocalSessionManager::default().into(),
        config,
    );
    // Streamable HTTP uses one endpoint URL: route only that exact path.
    axum::Router::new().route_service("/mcp", service)
}

// --- client: features client, transport-streamable-http-client-reqwest ---
use rmcp::{
    ClientLifecycleMode, ClientServiceExt,
    model::{CallToolRequestParams, ClientConfig, ProtocolVersion},
    transport::StreamableHttpClientTransport,
};

#[tokio::main]
async fn main() -> anyhow::Result<()> {
    let transport = StreamableHttpClientTransport::from_uri("http://localhost:8000/mcp");

    // Probe server/discover; fall back to initialize for a legacy server.
    let client = ClientConfig::default()
        .serve_with_lifecycle(
            transport,
            ClientLifecycleMode::Auto {
                preferred_versions: vec![ProtocolVersion::V_2026_07_28],
                legacy_version: Some(ProtocolVersion::V_2025_11_25),
            },
        )
        .await?;

    let tools = client.list_all_tools().await?;
    println!("{} tools", tools.tools.len());

    let result = client
        .call_tool(CallToolRequestParams::new("list_deploys")
            .with_arguments(rmcp::object!({ "environment": "staging" })))
        .await?;
    println!("{:?}", result);
    Ok(())
}
```

Notes, from the README: the client transport "allows stateless operation by
default (`allow_stateless: true`)... it simply omits the session header when
the server doesn't issue one"; `StreamableHttpService` "is a Tower service —
mount it on any router"; and because the factory runs per request,
`DeployBoard` must keep real state (a DB pool, a cache client) in `Clone`
handles rather than expecting the handler struct to survive.

## 10. Practical Engineering Scenarios

1. **A fleet-wide stdio agent tool.** A server that must run on hundreds of
   locked-down hosts with no Python or Node runtime: `cargo build --release`
   produces one binary; the host config points at it. rmcp's home turf.
2. **An edge gateway with strict latency budgets.** The Streamable HTTP server
   as one route in an existing axum service: no extra process, no GC pauses;
   the 16-concurrent-POST client limit is a real backpressure knob when the
   gateway fans out to many upstreams.
3. **Era-split rollout.** Fleet has 2026-era hosts (per-request `_meta`,
   stateless) and older clients that still `initialize`. The server needs
   nothing: stateless is the modern default, and
   `with_legacy_session_mode(false)` extends statelessness to legacy clients
   when you do not need the legacy back-channel.
4. **A long-running jobs server.** Gate on `context.client_capabilities()
   .is_some_and(|caps| caps.supports_tasks())`, spawn through `TaskManager`,
   return `CallToolResponse::Task(CreateTaskResult::new(task))` for capable
   clients, fall back to synchronous execution for the rest — the README's
   documented per-request decision.
5. **Debugging with the Inspector.** Build the example binary and let the
   Inspector drive it, as the README shows:

```sh
cargo build -p mcp-server-examples --example servers_counter_stdio
npx @modelcontextprotocol/inspector --cli ./target/debug/examples/servers_counter_stdio --method tools/list
```

## 11. Common Mistakes

- **Returning `Err(McpError)` for ordinary tool failures.** "No rows matched"
  is a tool result (`CallToolResult::error`), not a protocol error; clients
  render protocol errors opaquely, so the model never learns what to fix.
- **Expecting `serve()` to return on launch.** It awaits lifecycle input; a
  bare terminal run hangs by design. Drive it with a client or the Inspector.
- **Trusting `requestState`.** The client echoes it verbatim; seal with
  `RequestStateCodec` (HMAC) or keep state server-side, or your MRTR flow is a
  tampering surface.
- **Keeping per-request state in the handler struct under stateless HTTP.**
  The factory runs per request; share pools through `Clone` handles.
- **Relying on subscription resumption.** "subscription state is not resumed
  across HTTP or stdio reconnects" — re-`listen` and refetch after any drop.
- **Assuming a legacy HTTP+SSE mode exists.** It is a deliberate non-goal; a
  `2024-11-05`-only peer needs a proxy or a different SDK.
- **Ignoring the unbounded startup wait.** For servers reachable by untrusted
  peers, wrap `serve()` in `tokio::time::timeout` or use `serve_with_ct`.
- **Ignoring the default stale-on-error cache policy.** If callers must see
  fetch failures, set `with_serve_stale_on_error(false)`.

## 12. Security Implications

- **`requestState` is untrusted input.** SEP-2322 requires servers to validate
  it; the README repeats the MUST. Use the `request-state` feature's
  HMAC-tagged codec; rotate multi-replica keys with `new_with_keyring`
  (`with_rs1_signing` → `with_rs1_fallback` → drop the old key).
- **Unbounded startup waits are a DoS vector.** A peer "can keep it pending by
  sending only requests that establish no lifecycle, such as `ping`." Wrap
  untrusted-facing servers in `tokio::time::timeout` or `serve_with_ct`.
- **Elicitation is a prompt-injection surface.** The form schema is
  server-authored and rendered by the client; keep `elicit_safe!` types small
  and never ask for credentials in a form — URL mode exists for flows like
  OAuth consent.
- **Cache scope is a label, not a lock.** `cacheScope: "public"` means "may be
  shared across users"; mark results public only when identical for every
  caller. `with_private_partition(principal)` keeps private entries separated
  per principal.
- **Headers mirror body fields.** Under SEP-2243 rmcp emits `Mcp-Method`,
  `Mcp-Name`, and `Mcp-Param-*` automatically once `2026-07-28` is negotiated;
  never put secrets in `x-mcp-header`-annotated arguments — they become
  headers, which proxies log.
- **Feature flags shrink the attack surface.** A stdio-only server needs no
  HTTP or TLS features at all; compile in only what you serve.

## 13. Performance Considerations

- **No runtime, no GC.** Tool latency is dominated by your I/O; the documented
  client knobs (16 concurrent POSTs, `control_request_timeout`,
  `session_recovery_timeout`) are the levers that matter for HTTP throughput.
- **`with_json_response(true)`** makes simple request/response tools reply
  with a single `application/json` body instead of an SSE stream ("the server
  still falls back to `text/event-stream` if a handler emits a notification or
  server request first") — cheaper for proxies and load balancers.
- **Pagination caps bound worst-case list walks.** 64 pages by default;
  `*_with_max_pages` when a catalog provably needs more. A runaway cursor is
  an error, not a silent hang.
- **Subscription buffer sizing** (64 per subscription) trades memory for
  lag-tolerance; a lagging consumer gets `SubscriptionEnd::Lagged` rather
  than unbounded growth.
- **Client caching is free when unused.** "servers that omit the hint behave
  exactly as before" — no cost until a server sends positive `ttlMs`, then
  bounded by `with_max_entries`.
- **Binary size vs features.** Default features include `chrono` and
  `skill-digest`; the crates README documents building without them
  (`default-features = false` + explicit list) when every byte counts.

## 14. Engineering Trade-offs

**Where Rust earns its place.** *Deployment*: one static binary; no interpreter
or runtime on the target host; trivially containerized (`FROM scratch` plus
the binary). *Footprint and predictability*: no GC pauses; flat memory over
time; the many-idle-stdio-subprocesses pattern stays cheap. *Correctness at
compile time*: the `Result<CallToolResult, McpError>` split, `Parameters<T>`
deserialization, and capability builders move whole classes of Season 02 bugs
(wrong error shape, unvalidated arguments) in front of `cargo check`.

**Where it does not.** *Iteration speed*: every schema tweak is a recompile;
Python's `@mcp.tool()` and TS's `registerTool` hot-reload into a running
Inspector session in seconds — prototyping a tool surface in Rust first is
usually a mistake. *Team factors*: Rust expertise is scarcer, and the
proc-macro layer is harder for newcomers to read than a decorator. *Ecosystem*:
rmcp deliberately ships no legacy HTTP+SSE transport and no framework adapters
comparable to `@modelcontextprotocol/express`/`hono`; the README's ecosystem
list is real but younger than Python's.

The defensible position: **prototype in Python or TS; port to rmcp when the
deployment target, latency profile, or footprint demands it — and not
before.** Chapter 03-12 turns this into a full decision framework.

## 15. Official References

All URLs accessed 2026-12-21. Local copies verified against the SDK doc corpus
downloaded the same day.

- Rust SDK repository and README (the full API walkthrough used throughout):
  https://github.com/modelcontextprotocol/rust-sdk — local:
  `.../mcp-sdks/rust/README.md` (rmcp 3.16.0 docs).
- rmcp crate (feature flags, transports, `IntoTransport`):
  https://github.com/modelcontextprotocol/rust-sdk/tree/main/crates/rmcp —
  local: `.../mcp-sdks/rust/crates_rmcp_README.md`.
- rmcp-macros crate (macro reference):
  https://docs.rs/rmcp-macros — local:
  `.../mcp-sdks/rust/crates_rmcp-macros_README.md`.
- docs.rs API reference: https://docs.rs/rmcp
- MCP specification, rev `2026-07-28`:
  https://modelcontextprotocol.io/specification/2026-07-28
- MCP Tasks extension (SEP-2663):
  https://modelcontextprotocol.io/extensions/tasks/overview
- SEP-2322 (MRTR, `requestState` integrity requirements):
  https://modelcontextprotocol.io/seps/2322-MRTR
- SEP-2577 (roots/sampling/logging deprecation):
  https://github.com/modelcontextprotocol/modelcontextprotocol/pull/2577
- MCP Inspector (used in §10):
  https://github.com/modelcontextprotocol/inspector
- schemars (JSON Schema 2020-12 generation): https://docs.rs/schemars

## 16. Practical Exercises

Work the exercises in `seasons/season-03/exercises/exercise-03-07.md`:

1. Build the tools-only deploy-board server and verify the error split on the
   wire (tool error vs protocol error).
2. Add resources + a resource template, and consume them from a Rust client.
3. Serve stateless Streamable HTTP behind axum and drive both lifecycle modes.
4. **Debug**: fix a server that hangs at startup, trusts `requestState`, and
   misfiles its errors.
5. **Design**: argue the Rust-vs-Python decision for three deployment
   profiles.

## 17. Knowledge Review

**Q1. What does `#[tool_router(server_handler)]` generate, and when must you
use the two-block form instead?**
A1. It generates the tool router *and* the `ServerHandler` implementation
(`call_tool`/`list_tools` plus the tools capability) from one impl block — the
tools-only shortcut; the macros README says the `server_handler` flag "expands
`#[tool_handler]` in a second macro pass." Use the two-block form
(`#[tool_router]` impl + `#[tool_handler]` on a separate `impl ServerHandler`)
when you need custom `#[tool_handler(...)]` arguments (name, version,
instructions) or additional capabilities such as prompts stacked on the same
`ServerHandler` impl.

**Q2. How is a tool's `inputSchema` produced, and what exactly is ignored?**
A2. The parameter struct derives `schemars::JsonSchema`; the generated
`inputSchema`/`outputSchema` are derived from the fields of `T` — field names,
field types, and field documentation (doc comments). The type name and
type-level documentation on `T` are ignored. The dialect is JSON Schema
2020-12, the dialect the MCP spec requires.

**Q3. State the rule for choosing `CallToolResult::error` vs
`Err(McpError::invalid_params)`.**
A3. Choose by whose problem it is. A tool-level error (`Ok(CallToolResult::
error(vec![...]))`) means the tool ran but failed in a way the caller should
see — the client renders your content, so the message reaches the user/model;
use it for almost every "the tool ran and didn't work" case. A protocol error
(`Err(McpError)` with a JSON-RPC code) means the server cannot route or
process the request at all; clients render these opaquely, so the caller does
not see your message.

**Q4. What are the three client lifecycle modes, and what does Discover
startup NOT send?**
A4. `ClientLifecycleMode::Initialize` (equivalent to plain `serve()`): the
legacy `initialize` handshake plus `notifications/initialized`.
`Discover { preferred_versions }`: start directly with `server/discover`.
`Auto { preferred_versions, legacy_version }`: probe discover, fall back when
a legacy server reports `server/discover` is not implemented or does not
respond within 10 seconds. Discover startup does not send
`notifications/initialized`; discovery completes startup, and each subsequent
request carries its protocol version, client information, and capabilities in
`_meta`.

**Q5. What does "stateless by default" mean for an rmcp Streamable HTTP
server, and what does the per-request factory imply for your code?**
A5. Per SEP-2567, rmcp serves `2026-07-28` statelessly automatically: no
`Mcp-Session-Id`, no standalone GET/DELETE stream, no `Last-Event-ID`
resumption; `legacy_session_mode` only affects pre-2026-07-28 versions. The
`service_factory` runs per request, so shared state (DB pools, caches) must
live in `Clone` handles captured by the closure — in-memory state does not
survive between requests.

## 18. Chapter Examination

Take the chapter quiz: `assessments/season-03/quizzes/quiz-03-07.md` (10
questions: crate layout and features, schema derivation rules, the error
split, lifecycle modes, stateless HTTP, subscriptions/tasks/MRTR/caching
summaries, deployment decision factors). Then continue to chapter 03-08: MCP
client engineering with the Python SDK — the other end of everything this
server just served.
