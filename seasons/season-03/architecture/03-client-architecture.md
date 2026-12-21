# Architecture 03 — Client Architecture

> Season 03 architecture reference · SDK versions: Python `mcp` **2.4.0**, TypeScript `@modelcontextprotocol/client` **2.6.0**, Rust `rmcp` **3.16.0** (docs verified 2026-12-21)
> Companion lessons: 03-08, 03-09, 03-11. The client is the mirror image of the server; this is the view from that side of the wire.

---

## 1. The Season 02 baseline

In Season 02 you built a client from JSON-RPC 2.0 upward. Its four organs were:

1. **Transport + connection lifecycle:** open stdio or HTTP, speak the right era, stay alive.
2. **Request correlation:** a table mapping in-flight JSON-RPC `id`s to futures, so notifications and progress events could arrive out of order.
3. **`_meta` injection:** stamp every modern request with `protocolVersion`, `clientInfo`, and `clientCapabilities`.
4. **Caching + subscriptions:** cache responses by `ttlMs`/`cacheScope`, evict on `list_changed`/`updated`, and open `subscriptions/listen` streams with subscription id correlation.

The SDK `Client`s are those organs, polished and instrumented. This document maps each SDK's `Client` back to those four organs, then draws the three sequence diagrams you need to reason about: era negotiation, the MRTR loop, and the subscription stream.

---

## 2. Connection lifecycle: from constructor to a live session

### 2.1 Python `mcp.Client`

```python
async with Client("http://localhost:8000/mcp") as client:
    result = await client.call_tool("add", {"a": 1, "b": 2})
```

- `Client(...)` **constructs** but does **not** connect. The constructor only picks the transport from the argument type: URL → Streamable HTTP; `StdioServerParameters` → stdio subprocess; a server object → in-process.
- `async with` enters and **negotiates**. In `mode="auto"` (the default), it sends one `server/discover` probe at the newest version the SDK speaks. A modern server answers; an older one errors, and the client falls back to the classic `initialize` handshake. After this block, `client.protocol_version`, `client.server_capabilities`, and `client.server_info` are populated.
- `client.session` is the low-level escape hatch (`ClientSession`). You need it when you want `allow_input_required=True`.

### 2.2 TypeScript `@modelcontextprotocol/client`

```typescript
const client = new Client({ name: 'my-client', version: '1.0.0' });
const transport = new StreamableHTTPClientTransport(new URL('http://localhost:3000/mcp'));
await client.connect(transport);
```

- `new Client()` constructs without a transport. The transport is passed to `connect()`.
- `connect()` runs the **legacy `initialize` handshake by default** — this is the TypeScript SDK's deliberate era default. To speak `2026-07-28`, opt in with `versionNegotiation: { mode: 'auto' }` or a pin.
- After `connect()`, `getServerVersion()`, `getServerCapabilities()`, and `getInstructions()` return what the server declared. `getProtocolEra()` returns `'modern' | 'legacy'`. `getDiscoverResult()` returns the `DiscoverResult` on a modern connection, or `undefined` on a legacy one.

### 2.3 Rust `rmcp`

```rust
let client = ().serve(transport).await?;
```

- In Rust the client is a unit type implementing `ClientHandler` (or the default empty `()` for simple clients).
- `serve()` runs the **legacy `initialize` lifecycle** by default. For modern discovery, use `ClientServiceExt::serve_with_lifecycle(..., ClientLifecycleMode::Discover { preferred_versions: vec![ProtocolVersion::V_2026_07_28] })`.
- `ProtocolVersion::LATEST`, `V_2026_07_28`, `V_2025_11_25`, and `KNOWN_VERSIONS` are the constants you pass.

---

## 3. Era detection in depth

Era detection is the first decision the client makes. All three SDKs support the same three modes — modern pin, auto (probe + fallback), and legacy — but they differ in what happens by default.

### 3.1 The three modes

| Mode | Wire traffic | Use it when... |
|---|---|---|
| **Pin modern** (e.g. Python `mode="2026-07-28"`; TS `{mode: {pin: '2026-07-28'}}`) | None. The client adopts the version locally. | You already know the server speaks it. Cost: `server_info` is `None` until you supply a saved `DiscoverResult`. |
| **Auto** | One `server/discover` probe; `initialize` fallback if it fails | You want to talk to any era of server. |
| **Legacy** | The `initialize` handshake | You need push-style features (sampling, push elicitation, `message_handler`) or are talking to a 2025-only server. |

### 3.2 The stdio sibling-process probe (TypeScript detail)

A subtle, cross-SDK-relevant fact from the TypeScript SDK's `support-2026-07-28.md`:

> On the SDK's own stdio transport, the probe runs on a short-lived **sibling process** spawned from the same parameters. Some stdio servers (servers built on the official Rust SDK, for example) exit on any pre-`initialize` request, so the probe must not spend the caller's one child process.

Consequences:

- A TypeScript `versionNegotiation: 'auto'` stdio client spawns **twice** (a throwaway probe child, then the real one) against servers like rmcp.
- A Python `mode="auto"` client against an in-process Python server negotiates `2026-07-28` in one round trip.
- A Rust `ClientLifecycleMode::Auto` client chooses the era based on the same discovery logic.

### 3.3 Discovery caching (reconnect without re-probing)

Probing is cheap but it is still a round trip. All three SDKs let you cache the verdict.

- **Python:** after an `auto` connection, `client.session.discover_result` is the persistable `DiscoverResult`. Save it, then reconnect with `mode="2026-07-28", prior_discover=saved`.
- **TypeScript:** pass `client.connect(transport, { prior: { kind: 'modern', discover } })` or `{ kind: 'legacy' }`.
- **Rust:** the `Discover` lifecycle mode accepts `preferred_versions`; cache the negotiated result in your own state.

The host owns freshness. A stale legacy verdict against an upgraded server will silently succeed; stop supplying the verdict to re-negotiate.

### 3.4 Era detection sequence

```mermaid
sequenceDiagram
    participant C as Client
    participant S as Server
    C->>S: server/discover probe (with _meta envelope)
    alt server is modern (2026-07-28)
        S-->>C: DiscoverResult (capabilities, supportedVersions, serverInfo in _meta)
        Note over C: client.protocol_version = 2026-07-28
    else server is legacy (pre-2026)
        S-->>C: error / no such method
        C->>S: initialize handshake
        S-->>C: initialize result
        Note over C: client.protocol_version = 2025-11-25
    end
    C->>S: first real request (tools/list, etc.)
```

---

## 4. Request correlation and the pending-request table

Season 02's client held `id → future`. The SDKs hide that table, but its behavior is observable:

- **Time-outs cancel the server-side handler (Python only).** The Python SDK's v2 shared dispatcher means a `read_timeout_seconds` expiry actually cancels the handler on the other side of an in-process connection. This is why you can test cancellation without a network.
- **Network errors can be isolated (Python).** `keep_open_on_network_error=True` confines a dropped HTTP connection to one call (`ConnectionClosedError`) and leaves the client usable for others.
- **`close()` rejects in-flight requests (TypeScript).** Calling `client.close()` tears down the transport and rejects every pending request with a `CONNECTION_CLOSED` error.
- **Streamable HTTP has limits (Rust).** The rmcp HTTP client allows up to **16** ordinary POSTs at once, configurable via `max_concurrent_requests`; `0` is treated as `1`. Cancellation and replies use a separate queue.

### 4.1 Timeout surfaces

| SDK | Per-call timeout | Progress timeout handling |
|---|---|---|
| **Python** | `read_timeout_seconds` on `Client` or one `call_tool`; raises `RequestTimeoutError` | `progress_callback=` does **not** reset the timeout; set it long enough for the whole call |
| **TypeScript** | `timeout` on `ping`; `maxTotalTimeout` with `resetTimeoutOnProgress` on tool calls | `resetTimeoutOnProgress: true` restarts the timeout on every progress update |
| **Rust** | `control_request_timeout` (default 5 s) for control/cancel requests | progress is a notification; the tool's own timeout bounds the work |

---

## 5. Response caching

Caching is split between the client (honors hints) and the server (emits hints). The SDKs agree on the cacheable verbs (`tools/list`, `prompts/list`, `resources/list`, `resources/templates/list`, `resources/read`) and on eviction by `list_changed`/`updated`, but they disagree on stale behavior:

| SDK | Cache backing | Stale-on-error behavior | Partition key |
|---|---|---|---|
| **Python** | `CacheConfig` with in-memory default, swappable `ResponseCacheStore`; `cache_mode="use"/"refresh"/"bypass"`; partition required for shared stores | **No stale-if-error**; a failed refetch propagates | `partition` must be a verified principal (subject), never a URL or request-supplied value |
| **TypeScript** | `responseCacheStore` (default in-memory 512-entry max for `resources/read`); `cacheMode` per call; `cachePartition` for shared stores | No stale-if-error mentioned; default TTL applied when no hint is `0` (never cached) | `cachePartition` — mandatory when a shared store serves several principals |
| **Rust** | `ClientCacheConfig` with `default_ttl`, `max_ttl`, `max_entries`, `private_partition`; `serve_stale_on_error` | **`serve_stale_on_error` is on by default** — a failed refetch returns the last cached entry (even expired) as `Ok(...)` unless you set it to `false` | `private_partition` separates per-principal entries |

The honest takeaway: **do not assume a failing refetch means the same thing in every SDK**. Test it.

---

## 6. Subscriptions: the long-lived `subscriptions/listen` stream

`2026-07-28` replaces standalone `resources/subscribe` with one long-lived request whose response *is* the stream. All three SDKs expose it, with different ergonomics:

### 6.1 Python

```python
async with client.listen(prompts_list_changed=True) as sub:
    async for event in sub:
        ...  # ToolsListChanged, PromptsListChanged, ResourcesListChanged, ResourceUpdated(uri=...)
```

- `sub.honored` is the filter the server acknowledged.
- `sub.subscription_id` is the listen request's JSON-RPC id, stamped on every frame.
- Duplicate events collapse into one; the client holds at most **1024** unconsumed events before raising `SubscriptionLost`.
- A graceful server close ends the `async for`; a drop raises `SubscriptionLost`. Either way, re-listen and refetch.

### 6.2 TypeScript

```typescript
client.setNotificationHandler('notifications/tools/list_changed', async () => { ... });
const subscription = await client.listen({ toolsListChanged: true });
// ...
await subscription.close();
```

- `subscription.honoredFilter` is the acknowledged subset.
- Every notification dispatches through `setNotificationHandler`.
- `subscription.closed` resolves exactly once with `'local'`, `'graceful'`, or `'remote'` — it never rejects.
- The `listChanged` client option manages the stream for you and re-fetches lists automatically.

### 6.3 Rust

```rust
let mut sub = client.listen(
    SubscriptionFilter::builder()
        .tools_list_changed()
        .resource_subscription("file:///config.json")
        .build(),
).await?;
while let Some(notification) = sub.next().await? { ... }
```

- `subscription.acknowledged()` is the granted filter.
- Buffer capacity defaults to **64**; `listen_with_capacity()` changes it. If a consumer falls behind, `Subscription::end()` reports `SubscriptionEnd::Lagged`.
- No automatic re-listen: after a drop, call `listen()` again.

### 6.4 Subscription sequence

```mermaid
sequenceDiagram
    participant C as Client
    participant S as Server
    C->>S: subscriptions/listen {resourceSubscriptions: ["board://sprint"]}
    S-->>C: notifications/subscriptions/acknowledged (subscription id in _meta)
    S->>C: notifications/resources/updated {uri: "board://sprint"}
    Note over C: event is a cue to refetch — no payload
    C->>S: resources/read {uri: "board://sprint"}
    S-->>C: ReadResourceResult
    C->>C: async for loop continues...
```

---

## 7. MRTR: the client's auto-loop

`2026-07-28` removes server-initiated requests. When a tool needs more input, it returns `InputRequiredResult`; the client answers the embedded `inputRequests` and retries the **same** tool call with `inputResponses` and the echoed `requestState`.

All three SDKs can run this loop automatically:

- **Python:** register `elicitation_callback`, `sampling_callback`, and/or `list_roots_callback`; `call_tool()` returns a plain `CallToolResult` and runs up to `input_required_max_rounds` (default **10**) with a 50 ms→250 ms backoff when the round carries only `requestState`.
- **TypeScript:** `inputRequired.maxRounds` (default **10**) and a 250 ms pacing for `requestState`-only rounds.
- **Rust:** high-level `call_tool` drives MRTR automatically; `call_tool_once` gives you a single leg for manual control.

For manual control, drop to the session:

- **Python:** `client.session.call_tool(..., allow_input_required=True)` returns `CallToolResult | InputRequiredResult`.
- **TypeScript:** use the raw request and `inputRequired` helpers directly.
- **Rust:** `call_tool_once` returns the `CallToolResponse` enum.

### 7.1 MRTR sequence

```mermaid
sequenceDiagram
    participant C as Client
    participant S as Server
    C->>S: tools/call {tool: "refund", arguments: {...}}
    S-->>C: InputRequiredResult {inputRequests: {confirm: ElicitRequest}, requestState: "sealed"}
    Note over C: callback renders form, user says "yes"
    C->>S: tools/call {tool: "refund", arguments: {...}, inputResponses: {confirm: ...}, requestState: "sealed"}
    S-->>C: CallToolResult {content: [...]}
```

---

## 8. Client callbacks and capability declaration

A server can ask the client for three things: elicitation, sampling, roots. In the SDKs, registering a callback **is** declaring the capability. This is the mirror image of the server's "registering a handler is declaring the capability" rule.

| Callback (Python) | Capability declared | What it answers |
|---|---|---|
| `elicitation_callback=` | `"elicitation": {"form": {}, "url": {}}` | `elicitation/create` (legacy) or embedded `ElicitRequest` (modern) |
| `sampling_callback=` | `"sampling": {}` | `sampling/createMessage` (legacy) or embedded `CreateMessageRequest` (modern) |
| `list_roots_callback=` | `"roots": {"listChanged": true}` | `roots/list` (legacy) or embedded `ListRootsRequest` (modern) |

**TypeScript/Rust note:** the same payload types are reused, just embedded inside `InputRequiredResult` on modern connections. The callbacks' signatures differ (see [`01-sdk-mapping-table.md`](01-sdk-mapping-table.md) §2.2), but the contract is the same: declare by registering, refuse by not.

---

## 9. The client as a layered machine

```text
┌─────────────────────────────────────────────────────────────────┐
│  Application layer                                              │
│  call_tool / read_resource / get_prompt / listen / complete     │
├─────────────────────────────────────────────────────────────────┤
│  SDK Client                                                     │
│  ├── connection lifecycle (probe / initialize / pin)            │
│  ├── _meta injection (modern era)                               │
│  ├── request correlation (id → future; timeout → cancel)        │
│  ├── response cache (ttlMs / cacheScope / notification eviction)│
│  ├── subscription streams (subscriptions/listen)                │
│  └── MRTR auto-loop (inputResponses / requestState)             │
├─────────────────────────────────────────────────────────────────┤
│  Transport                                                        │
│  stdio (subprocess) · Streamable HTTP (URL) · in-process         │
└─────────────────────────────────────────────────────────────────┘
```

---

## 10. What to remember

1. **Era defaults differ by SDK.** Python defaults to modern auto; TypeScript and Rust default to the legacy handshake. This is not a bug — it is the first thing you verify on the wire.
2. **The probe has a cost.** Cache the discovery verdict to skip it on reconnect.
3. **Time-outs are real cancellation in Python, but not everywhere.** Understand whether your SDK cancels the far-side handler or just the local future.
4. **Caches differ on stale-on-error.** Rust defaults to serving stale; Python does not. Do not port that assumption.
5. **Subscriptions are cues, not payloads.** Every SDK makes you refetch. The value is the subscription id correlation and the filter enforcement.
6. **MRTR is a loop, not a back-channel.** The callbacks you registered for legacy push are reused as the answer functions for modern `inputRequests`.

---

*Season 03 architecture reference of the MCP & Agentic AI Engineering Academy. SDK facts: official SDK documentation, versions pinned above, verified 2026-12-21.*
