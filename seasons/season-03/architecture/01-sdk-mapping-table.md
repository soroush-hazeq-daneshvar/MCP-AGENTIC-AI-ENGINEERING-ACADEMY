# Architecture 01 — The SDK Mapping Table

> Season 03 architecture reference · **The season's core artifact** · SDK versions: Python `mcp` **2.4.0**, TypeScript `@modelcontextprotocol/server` **2.6.0**, Rust `rmcp` **3.16.0** (docs verified 2026-12-21)
> Companion lessons: all twelve. Every chapter in this season opens by consulting a row of this table.
> Wire facts are Season 02's (revision `2026-07-28`, plus the `2025-11-25` legacy path); SDK facts are cited per section.

---

## 1. How to read this document

Season 02 built the MCP wire by hand: a JSON-RPC dispatcher, both eras of the lifecycle, both transports, and a client with a pending-request table. Season 03 replaces that machinery with three official SDKs. The thesis of the season — and of this document — is:

> **An SDK is a compiler. Your application code is the source language; the MCP wire behavior you wrote by hand in Season 02 is the target language.**

That framing is not decoration. It has three practical consequences:

1. **Every abstraction has a wire output.** `@mcp.tool()` is not "a decorator that makes a tool"; it is schema generation, a `tools/list` entry, a `tools/call` dispatch, argument validation, error wrapping, and structured-content serialization — six Season 02 obligations, compiled from one function.
2. **Every abstraction hides a failure mode you already know.** When a tool result fails output validation, or a retry lands on a worker that cannot unseal `requestState`, or a change notification reaches nobody — the bug is a wire bug. You debug from the wire inward, not from the API outward.
3. **The compiler is not the language.** The SDKs differ in what they *default* (era selection, caching, error surfaces) while compiling to the same protocol. Those differences are engineering decisions you must be able to state, and Section 6 tabulates the most consequential one.

The table below is the whole season in one view. Columns: the **wire mechanism** (what Season 02 made you build), the **Season 02 obligation** in one line, and the three SDKs' abstractions for it.

---

## 2. The master mapping table

### 2.1 Server features

| Wire mechanism (S02) | Season 02 obligation | Python `mcp` 2.4.0 | TypeScript `@modelcontextprotocol/server` 2.6.0 | Rust `rmcp` 3.16.0 |
|---|---|---|---|---|
| `tools/list` entry + `tools/call` dispatch | build the tool entry (name, description, `inputSchema`) and route calls to it | `@mcp.tool()` on a plain function — name from the function, description from the docstring | `server.registerTool('name', {description, inputSchema}, handler)` | `#[tool(description = "...")]` in a `#[tool_router]` impl; `#[tool_handler]` (or `#[tool_router(server_handler)]`) wires `call_tool`/`list_tools` |
| `inputSchema` generation | hand-write JSON Schema 2020-12 per tool | type hints → Pydantic → JSON Schema (titles stripped; `$defs` for nested models) | one Standard Schema object (Zod v4, ArkType as-is; Valibot via `@valibot/to-json-schema`; or `fromJsonSchema(document)`) | `#[derive(schemars::JsonSchema)]` on the args struct — field names, types, and doc comments become schema (the type's own name/docs are ignored) |
| Argument validation before the handler | validate `tools/call` arguments against the schema; reject with a model-readable error | automatic; a bad argument is an `is_error=True` result the model can read and retry | automatic; rejection returns `isError: true` with the schema library's own message | automatic via serde/schemars on the `Parameters<Args>` wrapper |
| `outputSchema` + `structuredContent` | publish the output contract in `tools/list`; fill both channels | **the return annotation is the output schema**; scalars/lists wrapped in `{"result": ...}`, models/`dict[str, …]`/`RootModel` are not; result validated before it leaves | `outputSchema` in the tool config; handler returns `{content, structuredContent}`; SDK validates before the result leaves | `outputSchema` derived from the return type; `CallToolResult::success(...)` carries `structuredContent` (any JSON value at `2026-07-28`, SEP-2106) |
| `resources/list` + `resources/read` | address data by URI; run the function on read, not on list | `@mcp.resource("scheme://path")` — `str` → text, `bytes` → base64 blob, anything else → JSON text | `registerResource(name, uri, {title, mimeType}, handler)` returning `contents`; templates are listed via `listResourceTemplates()` and the client expands + `readResource`s the concrete URI | `list_resources` / `read_resource` on the `ServerHandler` trait, gated by `enable_resources()` |
| `resources/templates/list` + RFC 6570 | publish `uriTemplate` patterns; expand `{param}` on read | `{user_id}` in the URI + a matching function parameter; **mismatch fails at import time**; path-safety checks on extracted values | `listResourceTemplates()` returns the templates; the client expands one and passes the concrete URI to `readResource` | `list_resource_templates` + `ResourceTemplate::new("users://{user_id}/profile", …)`; the server reads the concrete URI |
| `prompts/list` + `prompts/get` | flat named-string arguments; render messages on demand | `@mcp.prompt()` — return a `str` (one user message) or `list[UserMessage/AssistantMessage]`; missing required argument fails the request (`-32602`) | prompts registered with an `argsSchema` (Standard Schema, like `inputSchema`); `getPrompt` renders | `#[prompt_router]` + `#[prompt]`; args as a `JsonSchema` struct; returns `Vec<PromptMessage>` or `GetPromptResult` |
| `completion/complete` + capability | suggest values for prompt/template arguments | one `@mcp.completion()` handler per server: `async (ref, argument, context) -> Completion \| None`; **registering the handler declares the capability** | `complete` verb on the client; server-side handler + capability | `complete` on `ServerHandler` + `enable_completions()`; `request.context` carries resolved arguments |

### 2.2 Handler context and interaction patterns

| Wire mechanism (S02) | Season 02 obligation | Python `mcp` 2.4.0 | TypeScript 2.6.0 | Rust `rmcp` 3.16.0 |
|---|---|---|---|---|
| Per-request state (request id, headers, `_meta`) | thread request identity through your dispatcher | a parameter annotated `Context` — SDK-injected, **invisible to the model** (never in the schema): `ctx.request_id`, `ctx.headers`, `ctx.request_context` | request context on the handler's `ctx` (e.g. `ctx.mcpReq` for MRTR fields) | `RequestContext<RoleServer>` passed to every handler method |
| `progressToken` + `notifications/progress` | mint a token, stream progress beside the response | `await ctx.report_progress(progress, total=None, message=None)`; **no-op when the caller didn't opt in** | `onprogress` in per-call request options; `resetTimeoutOnProgress`, `maxTotalTimeout` | `context.peer.notify_progress(ProgressNotificationParam::new(token, progress).with_total(...).with_message(...))` |
| Cancellation (`notifications/cancelled` / stream close) | stop work when the caller gives up | the SDK **cancels your handler**: `finally` for cleanup, `anyio.move_on_after(..., shield=True)` for awaited cleanup; plain `def` tools poll `anyio.from_thread.check_cancelled()` | `close()` rejects in-flight requests (`CONNECTION_CLOSED`); stdio teardown: close stdin → `SIGTERM` → `SIGKILL` | `context.peer.notify_cancelled(CancelledNotificationParam::new(...))`; handle `on_cancelled` on the handler trait |
| Per-request log level (`io.modelcontextprotocol/logLevel` in `_meta`) | honor the opt-in; suppress otherwise | **capability deprecated (SEP-2577), not replaced** — log with the standard library to stderr; client opts in with `log_level=` on `Client` | protocol logging deprecated (SEP-2577); `console.error` on stdio (stdout is the protocol) | logging capability deprecated (SEP-2577) but implemented: `enable_logging()`, `notify_logging_message(...)` |
| `subscriptions/listen` + `subscriptionId` correlation | acknowledge first, filter per stream, stamp every frame | served automatically; publish with `await ctx.notify_resource_updated(uri)` / `notify_tools_changed()` / siblings; `MCPServer(subscriptions=False)` turns it off | client: `client.listen({toolsListChanged, resourceSubscriptions, ...})`; server: change notifications via the handler | `listen(&self, context: SubscriptionContext)` + `accepted_subscription_filter`; the SDK intersects filter × capabilities, acknowledges, and tags frames |
| Legacy change notifications (`notifications/*_list_changed`, `resources/subscribe`) | serve the 2025-era push path | `ctx.session.send_tool_list_changed()` and siblings reach **legacy sessions**; call both families to tell everyone | `setNotificationHandler` fires for both eras; `subscribeResource`/`unsubscribeResource` are the 2025-era verbs | `context.peer.notify_tool_list_changed()` etc.; deprecated `subscribe()`/`unsubscribe()` retain legacy wire behavior |
| MRTR (`InputRequiredResult`, `input_requests`, `input_responses`, `requestState`) | return the question; resume on the retry | `Resolve(fn)` dependencies (preferred, era-portable); or return `InputRequiredResult` from a tool/prompt/template-resource and read `ctx.input_responses` | `inputRequired({inputRequests, requestState})`; `ctx.mcpReq.inputResponses` / `ctx.mcpReq.requestState<T>()`; `inputRequired.maxRounds` (default 10) | return `InputRequiredResult::new(Some(input_requests), Some(sealed))` as `CallToolResponse::InputRequired`; high-level client helpers retry up to `DEFAULT_MRTR_MAX_ROUNDS` (10) |
| `requestState` integrity (spec: servers MUST protect it) | seal state; reject tampered echoes | `MCPServer` **seals by default** under a process-local key; `RequestStateSecurity(keys=[...])` for multi-instance; binds TTL (600 s default), request, principal, and the exact question | `ServerOptions.requestState.verify` hook; `createRequestStateCodec({key, ttlSeconds?, bind?})` — HMAC-SHA256, **signed, not encrypted** | `request-state` feature + `RequestStateCodec` (HMAC-tagged); `seal_json`/`open_json`; `new_with_keyring` for zero-downtime rotation (`rs1`/`rs2`) |
| Elicitation (form/URL) | ask the user mid-flow | `ctx.elicit(...)` (legacy connections only) or `Resolve` returning `Elicit(message, Model)` — era-portable | `inputRequired.elicit({...})` embedded in MRTR rounds | `elicit_safe!(UserInfo)` + `ctx.peer.elicit::<T>(msg)`; URL mode `elicit_url(...)` → `ElicitationAction::Accept/Decline/Cancel` |

### 2.3 Lifecycle, envelope, and client machinery

| Wire mechanism (S02) | Season 02 obligation | Python `mcp` 2.4.0 | TypeScript 2.6.0 | Rust `rmcp` 3.16.0 |
|---|---|---|---|---|
| `server/discover` probe + `initialize` fallback (era detection) | probe on connect; cache the verdict | `Client(target)` default `mode="auto"`: one `server/discover` probe, fall back to the handshake; `MCPServer` answers discover on **every** transport | `connect()` runs the **legacy handshake by default**; `versionNegotiation: {mode: 'auto'}` probes (on stdio, via a disposable **sibling process** — some servers, including rmcp's, exit on pre-`initialize` requests); `{pin: '2026-07-28'}` is modern-only | `serve()` is the legacy lifecycle; `ClientServiceExt::serve_with_lifecycle(transport, ClientLifecycleMode::Discover{..} \| Auto{..})` selects explicitly |
| `_meta` envelope (`protocolVersion`, `clientInfo`, `clientCapabilities`) | stamp every request | automatic once a modern era is negotiated | automatic attach after negotiation; the probe itself already carries the envelope | automatic: each request carries version, client info, and capabilities in `_meta` under Discover mode |
| `-32022` version recovery | answer mismatches with a `supported` list | handled by the negotiation machinery | handled by `versionNegotiation` | client offers `preferred_versions`, falls back to one the server supports |
| Capabilities exchange | declare only what you serve | **the handler is the declaration** (e.g. registering `@mcp.completion()` declares `completions`); the three primitives are always declared; client callbacks declare client capabilities | `capabilities` in server/client options; `getServerCapabilities()` gates every verb | `ServerCapabilities::builder().enable_tools()...` in `get_info()`; macros set the relevant flags automatically |
| Pending-request table (JSON-RPC `id` → future) | correlate responses to requests amid interleaved notifications | inside `Client`/`ClientSession` (shared dispatcher engine); a timed-out request **actually cancels the server-side handler** | inside `Client`; `close()` rejects everything in flight | inside the service; `send_request` resolves on the matching response |
| Discovery caching | skip the probe on reconnect | `prior_discover=saved` with a pinned `mode=`; `client.session.discover_result` is the persistable `DiscoverResult` | `client.connect(transport, {prior: {kind: 'modern', discover}})` or `{kind: 'legacy'}`; `getDiscoverResult()` present = modern, absent = legacy | `preferred_versions` on lifecycle modes; the verdict rides the service state |
| Response cache (`ttlMs`/`cacheScope`) | honor hints; evict on notifications | built-in, **on by default**; `cache_mode="use"/"refresh"/"bypass"`; `CacheConfig(store, partition, default_ttl_ms, share_public)`; no stale-if-error | built-in; `cacheMode` per call; `responseCacheStore` + `cachePartition`; `defaultCacheTtlMs` (0); 24 h TTL cap | built-in, on by default; `ClientCacheConfig` (default/max TTL, `max_entries`, `private_partition`); **`serve_stale_on_error` is on by default** — an honest cross-SDK difference |
| Cursor pagination | walk `nextCursor` to exhaustion, bounded | every `list_*` takes `cursor=`; results carry `next_cursor` | `listTools()` aggregates pages; `listMaxPages` default **64** → `LIST_PAGINATION_EXCEEDED` | `list_all_*` helpers, **64-page default** (`DEFAULT_LIST_ALL_MAX_PAGES`, matching the TS SDK); `*_with_max_pages` variants |
| Tool errors vs protocol errors | `isError: true` result for the model; JSON-RPC error for the host | `raise ToolError` → `is_error=True` the model reads; `raise MCPError` → JSON-RPC error; other exceptions → sanitized `Error executing tool <name>` + traceback in your log | return `{content, isError: true}`; throw for protocol-level failures; unknown tool throws | `Ok(CallToolResult::error(vec![...]))` (tool-level, caller sees content) vs `Err(McpError::invalid_params(..))` (protocol, rendered opaquely) |
| stdio transport | newline-delimited JSON-RPC; own the process lifecycle | `mcp.run(transport="stdio")` (default); client: `Client(StdioServerParameters(...))` | `serveStdio(factory)` / `StdioServerTransport`; client: `StdioClientTransport` (behind the `./stdio` subpath) | `rmcp::transport::stdio()`; client: `TokioChildProcess` (`transport-child-process` feature) |
| Streamable HTTP transport | one endpoint; POST → JSON or SSE; standard headers; Origin validation | `mcp.run(transport="streamable-http")` (default path `/mcp`); ASGI app for uvicorn/gunicorn; **Host allowlist gates deployment** | `createMcpHandler(factory)` (web-standard `Request`/`Response`); adapters: `@modelcontextprotocol/node`, `/express`, `/fastify`, `/hono` | `StreamableHttpService` — a **Tower service**; mount on any axum/hyper router; **stateless by default** for `2026-07-28` |
| `Mcp-Method` / `Mcp-Name` / `Mcp-Param-*` headers (SEP-2243) | emit and validate routing headers | emitted/validated automatically on modern connections; `x-mcp-header` marks promotable arguments | emitted automatically once `2026-07-28` is negotiated | emitted and validated automatically; `#[schemars(extend("x-mcp-header" = "Region"))]` + `#[schemars(inline)]` promotes an argument |
| Sessions (`Mcp-Session-Id`) — legacy only | serve 2025-era sessions beside the modern path | both eras **always on**; routing by `MCP-Protocol-Version` header; `stateless_http=True` is the one legacy-leg knob; sticky routing needed for legacy sessions | `createMcpHandler(..., {legacy: 'stateless'})` default; `{legacy: 'reject'}` + `isLegacyRequest(request)` for a sessionful legacy front | sessions only exist for `initialize` on Streamable HTTP; `legacy_session_mode` controls legacy behavior; modern path never issues a session |
| `ping` | **removed** at `2026-07-28` (SEP-2575) | `client.send_ping()` warns; "Method not found" on modern connections | `ping()` is a 2025-era method; both sides answer automatically | symmetric ping; auto-answered by default handler; override for custom liveness logic |

Sources: Python SDK docs — *Tools*, *Structured Output*, *Resources*, *Prompts*, *Completions*, *Handling errors*, *The Context*, *Progress*, *Cancellation*, *Logging*, *Subscriptions*, *Multi-round-trip requests*, *Dependencies*, *Protocol versions*, *Serving legacy clients*, *Deploy & scale*, *Caching hints*, *Deprecated features*, *What's new in v2* (v2.4.0). TypeScript SDK docs — *Build your first server/client*, *Connect to a server*, *Call tools…*, *Subscribe to changes*, *Cache responses*, *Schema libraries*, *Packages and subpath exports*, *Supporting protocol revision 2026-07-28* (v2.6.0). Rust SDK — repository `README.md` (the full API walkthrough), `crates/rmcp/README.md`, `crates/rmcp-macros/README.md` (rmcp 3.16.0). All verified 2026-12-21.

---

## 3. What the SDK wrote for you — one decorator, expanded

Take the smallest possible Python tool:

```python
@mcp.tool()
def add(a: int, b: int) -> int:
    """Add two numbers."""
    return a + b
```

Six Season 02 obligations compile from those four lines:

```text
  @mcp.tool() on def add(a: int, b: int) -> int
  ────────────────────────────────────────────────
  1. tools/list entry        name="add"  (from the function name)
                             description="Add two numbers."  (from the docstring)
  2. inputSchema             {"type":"object",
                              "properties":{"a":{"type":"integer"},
                                            "b":{"type":"integer"}},
                              "required":["a","b"]}          (from the type hints,
                                                               via Pydantic, titles stripped)
  3. tools/call dispatch     route name "add" → this function
  4. validation pass         reject {"a":"ten"} BEFORE the body runs,
                             as an is_error=True result the model can read
  5. outputSchema            {"type":"object","properties":
                              {"result":{"type":"integer"}},
                              "required":["result"]}          (from -> int; scalars wrapped)
  6. dual-channel result     content=[TextContent("3")]  for the model
                             structured_content={"result":3}  for the application
                             — and the value is validated against (5) on the way out
```

The same expansion holds in the other two compilers: `registerTool('add', {inputSchema: z.object({a: z.number(), b: z.number()})}, ...)` writes items 1–4 (TypeScript), and `#[tool(description = "Add two numbers")] fn add(&self, Parameters(AddParams { a, b }): Parameters<AddParams>) -> i32` writes items 1–4 with the schema coming from the `AddParams` struct's fields (Rust). **The lesson of the table is not "the SDK is magic"; it is "you already know the target language."**

The same view as a dependency graph — source code above, wire below, the SDK as the compiler between:

```mermaid
flowchart TD
    subgraph SRC["Your application code"]
        PY["Python: @mcp.tool() + type hints"]
        TS["TypeScript: registerTool + Zod/Standard Schema"]
        RS["Rust: #[tool] + schemars derive"]
    end
    subgraph SDK["The SDK as compiler"]
        SCHEMA["schema generation"]
        VALID["argument validation"]
        DISP["method dispatch"]
        ERR["error-channel split"]
        OUT["output validation + dual-channel result"]
    end
    subgraph WIRE["The wire you built in Season 02"]
        TL["tools/list entry (inputSchema, outputSchema)"]
        TC["tools/call"]
        IS["isError result OR JSON-RPC error"]
        SCT["content + structuredContent"]
    end
    PY --> SCHEMA
    TS --> SCHEMA
    RS --> SCHEMA
    SCHEMA --> TL
    SCHEMA --> VALID
    VALID --> DISP
    DISP --> TC
    DISP --> ERR
    ERR --> IS
    DISP --> OUT
    OUT --> SCT
```

---

## 4. The client side, mapped

Season 02's client was four hand-built organs. The SDK `Client`s are those organs, industrialized:

```text
┌────────────────────────────────────────────────────────────────────────────┐
│  SDK Client (Python Client / TS Client / rmcp running service)             │
│                                                                            │
│  1. CONNECTION      era detection: server/discover probe → initialize      │
│     LIFECYCLE       fallback (or the reverse order, per SDK default —      │
│                     see §6); discovery caching on reconnect                │
│                                                                            │
│  2. CORRELATION     the pending-request table: JSON-RPC id → future;       │
│                     interleaved notifications demultiplexed;               │
│                     timeouts that cancel the far-side handler (Python)     │
│                                                                            │
│  3. ENVELOPE        _meta injection: protocolVersion, clientInfo,          │
│                     clientCapabilities on every modern request            │
│                                                                            │
│  4. CACHES          response cache (ttlMs/cacheScope, notification        │
│                     eviction) + subscription streams (subscriptions/listen, │
│                     typed events, honored filters, re-listen on drop)      │
└────────────────────────────────────────────────────────────────────────────┘
```

The full client story — sequence diagrams for the auto-mode connect, the MRTR loop, and the subscription stream — is [`03-client-architecture.md`](03-client-architecture.md).

---

## 5. What no SDK abstracts away

The honest half of the table. These are wire-level obligations the SDKs surface but do not own; each one is a production incident if you skip it:

| Obligation | Why the SDK can't save you | Season 02 lesson |
|---|---|---|
| **Host allowlist / Origin validation** | the SDK cannot know your hostname; the Python app rejects every request behind a real hostname (`421 Misdirected Request`) until `transport_security=` names it | 02-11 |
| **`requestState` keys across workers** | the default seal key is minted per process; a retry on a sibling worker fails with `-32602` `"Invalid or expired requestState"` until every instance shares `keys=[...]` **and** the same server name (the audience claim) | 02-09 |
| **Subscription fan-out across replicas** | a `subscriptions/listen` stream is pinned to one replica; publishes on other replicas need a shared `SubscriptionBus` you implement over your own pub/sub | 02-06 |
| **Era forks in change notifications** | `ctx.notify_*` reaches `subscriptions/listen` streams; `ctx.session.send_*` reaches legacy sessions; neither reaches the other era's clients — call both | 02-04, 02-06 |
| **stdio stdout discipline** | stdout is the protocol channel; one stray `print()`/`console.log` can corrupt the stream (the Python SDK diverts *flushed* stray stdout, but an unflushed buffer can still drain onto the wire at exit) | 02-11 |
| **Retry safety** | a timed-out tool may have run anyway; only retry calls that are safe to repeat | 02-10 |

---

## 6. The era-default table (memorize this)

All three SDKs speak both eras. They do not agree on what happens if you touch nothing:

| SDK | Default client behavior | Default server era posture |
|---|---|---|
| **Python `mcp` 2.4.0** | `mode="auto"`: probe `server/discover` first, fall back to `initialize` | **Both eras always on**, routed per request by the `MCP-Protocol-Version` header; no flag exists to disable either |
| **TypeScript 2.6.0** | `connect()` runs the **legacy `initialize` handshake** byte-for-byte; `versionNegotiation: {mode: 'auto'}` opts in to the probe | `createMcpHandler` serves `2026-07-28` per request and 2025-era traffic statelessly by default (`legacy: 'stateless'`) |
| **Rust `rmcp` 3.16.0** | `serve()` = legacy `initialize`; `ClientLifecycleMode::Discover`/`Auto` opts in | serves `2026-07-28` **statelessly by default** (no session, no GET stream, no `Last-Event-ID`); `legacy_session_mode` shapes only legacy versions |

Consequence: the same "hello world" client against the same modern server negotiates `2026-07-28` in Python, `2025-11-25` in TypeScript, and `2025-11-25` in Rust — until you opt in. Chapter 03-12 makes you demonstrate this on the wire.

---

## 7. Maintenance

This table is pinned to the three SDK versions in its header. When an SDK releases:

1. Re-read its changelog/migration guide first (Python: *What's new* + *Migration guide*; TypeScript: `support-2026-07-28.md` + `upgrade-to-v2.md`; Rust: the 3.x migration discussion).
2. Re-verify every changed row against the SDK's documentation before teaching it.
3. Update the version pins here, in [`../README.md`](../README.md), and in [`../references/official-sources.md`](../references/official-sources.md) together; they must never drift apart.

---

*Season 03 architecture reference of the MCP & Agentic AI Engineering Academy. Wire facts: MCP specification revision `2026-07-28` (Season 02 register). SDK facts: official SDK documentation, versions pinned above, verified 2026-12-21.*
