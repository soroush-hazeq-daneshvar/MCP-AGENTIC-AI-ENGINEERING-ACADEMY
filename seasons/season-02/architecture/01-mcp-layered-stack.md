# Architecture 01 — The MCP Layered Stack

> Season 02 architecture reference · Target revision: **`2026-07-28`** · Sources cited per section
> Companion lessons: 02-01, 02-02, 02-03. This document gives the whole-season map; the lessons teach each layer in depth.

---

## 1. Why a layered view

MCP is small enough to read in a week and layered enough to misread in a day. The protocol is easiest to hold in your head as **five layers, each with its own rules and its own failure modes**:

```text
┌─────────────────────────────────────────────────────────────────────────┐
│  L4 — TRANSPORT BINDINGS                                                │
│      stdio (newline-delimited JSON-RPC over a subprocess's streams)     │
│      Streamable HTTP (one endpoint; POST → JSON or request-scoped SSE)  │
├─────────────────────────────────────────────────────────────────────────┤
│  L3 — INTERACTION PATTERNS                                              │
│      request/response · MRTR (InputRequiredResult) ·                    │
│      subscribe-and-notify (subscriptions/listen) ·                       │
│      progress (progressToken) · cancellation                             │
├─────────────────────────────────────────────────────────────────────────┤
│  L2 — FEATURES (capability-gated)                                       │
│      server: tools · resources · prompts   (+ utilities: completion,   │
│               pagination, caching, per-request logging)                 │
│      client: elicitation   (sampling, roots — deprecated, SEP-2577)     │
├─────────────────────────────────────────────────────────────────────────┤
│  L1 — MCP MESSAGE ENVELOPE                                              │
│      _meta (reserved keys: protocolVersion, clientCapabilities, …) ·   │
│      resultType ("complete" | "input_required") · statelessness rules   │
├─────────────────────────────────────────────────────────────────────────┤
│  L0 — WIRE BASE: JSON-RPC 2.0                                           │
│      requests (id) · notifications (no id) · result/error responses ·   │
│      error-code taxonomy (-32700, -32600..-32603, -32000..-32099)       │
└─────────────────────────────────────────────────────────────────────────┘
```

Read bottom-up for *what a message is*; read top-down for *how a conversation is carried*. The same diagram as a dependency graph:

```mermaid
graph TB
    subgraph L4["L4 — Transport bindings"]
        STDIO["stdio"]
        HTTP["Streamable HTTP"]
    end
    subgraph L3["L3 — Interaction patterns"]
        RR["Request / response"]
        MRTR["MRTR<br/>(InputRequiredResult)"]
        SUBS["Subscribe &amp; notify<br/>(subscriptions/listen)"]
        PROG["Progress / cancellation"]
    end
    subgraph L2["L2 — Features"]
        TOOLS["Tools"]
        RES["Resources"]
        PROMPTS["Prompts"]
        ELIC["Elicitation"]
        UTILS["Utilities:<br/>completion · pagination · caching · logging"]
    end
    subgraph L1["L1 — MCP envelope"]
        META["_meta reserved keys"]
        RT["resultType"]
        STATE["Statelessness rules"]
    end
    subgraph L0["L0 — Wire base"]
        JSONRPC["JSON-RPC 2.0"]
    end
    L0 --> L1 --> L2 --> L3 --> L4
```

Two framing facts from the specification itself:

- **Protocol semantics are identical on every transport.** "A transport is a **binding**: it defines how messages are framed and delivered, how request metadata is carried, and how cancellation and termination are signaled. It does not define what the messages mean." (Specification — Basic Protocol, *Transports: Overview*, revision `2026-07-28`)
- **MCP is a stateless protocol.** "All the information needed to process a request is contained in the request itself. A server processes each request independently; no state should be inferred from previous requests, even those on the same connection or stream." (Specification — Basic Protocol, *Overview* § Statelessness, revision `2026-07-28`)

Everything in layers 1–3 exists to make that statelessness survivable: the envelope carries what a session used to carry, MRTR replaces server-initiated requests, and `subscriptions/listen` replaces connection-scoped push.

---

## 2. Layer 0 — the JSON-RPC 2.0 base

MCP messages **MUST** follow JSON-RPC 2.0. The rules that matter on the wire (Specification — Basic Protocol, *Overview* § Messages, revision `2026-07-28`):

- **Requests** carry `jsonrpc`, `id` (string or integer), `method`, optional `params`. Unlike base JSON-RPC, the ID **MUST NOT** be `null`, and **MUST NOT** match the ID of any other in-flight request from the same sender.
- **Result responses** carry the same `id` and a `result` object, which **MUST** include a `resultType` field (layer 1 adds that requirement).
- **Error responses** carry an `error` with an integer `code`, a `message`, and optional `data`. Error codes **MUST** be integers.
- **Notifications** carry no ID; the receiver **MUST NOT** respond.

**Error-code partition.** JSON-RPC reserves `-32000` to `-32099` for implementation-defined server errors. MCP partitions it (revision `2026-07-28`):

| Sub-range | Owner | Notes |
|---|---|---|
| `-32000` … `-32019` | Legacy | Codes allocated before the policy existed. New codes **MUST NOT** be allocated here; new implementations **SHOULD NOT** use these codes at all. Receivers **MUST NOT** assume any meaning (except `-32002`, see below). |
| `-32020` … `-32099` | MCP specification | Defined exclusively by the spec. Implementations **MUST NOT** emit undefined codes from this range. |

Spec-defined codes: `-32020` `HeaderMismatch`, `-32021` `MissingRequiredClientCapability`, `-32022` `UnsupportedProtocolVersion`. Reserved from earlier versions (implementations of `2026-07-28` **MUST NOT** emit them): `-32002` resource-not-found (≤ `2025-11-25`; replaced by `-32602`; clients **SHOULD** still accept it), `-32042` URL-elicitation-required (`2025-11-25` only). Application-defined errors **SHOULD** live outside the reserved range entirely (`-32768`…`-32000`).

**Season 01 mapping:** your 01-03 JSON-RPC dispatcher *is* this layer. Its `id` correlation table, notification handling, and error taxonomy carry over unchanged; Season 02 adds the MCP partition discipline on top.

---

## 3. Layer 1 — the MCP message envelope

Two envelope-level mechanisms distinguish MCP from bare JSON-RPC.

### 3.1 `_meta`

Every request, result, and notification **MAY** carry a `_meta` object. Key names have a strict grammar: an optional reverse-DNS prefix (`io.modelcontextprotocol/`-style) followed by a name; any prefix whose second label is `modelcontextprotocol` or `mcp` is **reserved** for MCP. Reserved keys (revision `2026-07-28`):

| Key | Carried by | Meaning |
|---|---|---|
| `io.modelcontextprotocol/protocolVersion` | client requests (**required**) | protocol version for this request |
| `io.modelcontextprotocol/clientCapabilities` | client requests (**required**) | capabilities relevant to this request |
| `io.modelcontextprotocol/clientInfo` | client requests (optional; **SHOULD**) | client name and version |
| `io.modelcontextprotocol/serverInfo` | server results (**SHOULD**) | server name and version |
| `io.modelcontextprotocol/logLevel` | client requests (optional) | minimum log level for this request |
| `io.modelcontextprotocol/subscriptionId` | server notifications | correlates a notification to its subscription |
| `progressToken` | client requests | opts the request into progress notifications |
| `traceparent`, `tracestate`, `baggage` | either side | W3C OpenTelemetry trace context |

A request missing a required `_meta` field is malformed: the server **MUST** reject it with `-32602` (Invalid params); on HTTP the response status **MUST** be `400 Bad Request`. A server **MUST NOT** rely on capabilities the client did not declare; if it needs one, it **MUST** return `MissingRequiredClientCapabilityError` (`-32021`) listing what is missing.

### 3.2 `resultType`

Every result **MUST** carry a `resultType`:

- `"complete"` — the request finished; the result is final.
- `"input_required"` — the request is incomplete; the result is an `InputRequiredResult` (layer 3, MRTR).
- Extensions **MAY** add values; an unrecognized value **MUST** be considered invalid by the client.
- For backward compatibility with older servers, clients **MUST** treat an *absent* `resultType` as `"complete"`.

### 3.3 Statelessness rules

Servers **MUST NOT** rely on prior requests to establish context; state that must span requests **MUST** be referenced by an explicit identifier the client passes on each request. An open connection is *not* a session: clients may interleave unrelated requests, and a server must not treat connection or process identity as a proxy for conversation continuity.

**Season 01 mapping:** 01-02's JSON Schema work lives here too — the envelope's validation rules (and every feature schema at layer 2) use JSON Schema 2020-12 as the default dialect.

---

## 4. Layer 2 — features (capability-gated)

Features are the things users actually see. Each is gated by a capability: server capabilities are advertised in the `server/discover` result; client capabilities ride on **every request** in `_meta`.

| Feature | Side | Interaction model | Capability gate |
|---|---|---|---|
| Tools | server | **model-controlled** — the LLM discovers and invokes them | `tools` |
| Resources | server | **application-driven** — the host decides how to use context | `resources` (`listChanged`, `subscribe`) |
| Prompts | server | **user-controlled** — the user explicitly selects them | `prompts` (`listChanged`) |
| Elicitation | client | server asks the user for input mid-request | `elicitation` (`form`, `url`) |
| Sampling | client | server asks the client's LLM for a completion | `sampling` — **deprecated** `2026-07-28` (SEP-2577) |
| Roots | client | server asks for the client's workspace roots | `roots` — **deprecated** `2026-07-28` (SEP-2577) |

Cross-cutting utilities: `completion/complete` (argument autocompletion for prompts and resource templates), cursor **pagination** (`tools/list`, `resources/list`, `resources/templates/list`, `prompts/list`), **caching** hints (`ttlMs` + `cacheScope` on `server/discover`, the list operations, and `resources/read`), and per-request **logging** (`io.modelcontextprotocol/logLevel`; the Logging feature itself is deprecated — migrate to `stderr` / OpenTelemetry).

Three rules cut across every feature (revision `2026-07-28`):

1. Implemented features **MUST** be advertised in capabilities.
2. List results **MUST NOT** vary per-connection or as a side effect of other requests; they **MAY** vary by the authorization presented on the request.
3. Servers **SHOULD** return list results in a deterministic order (enables client caching and prompt-cache hits).

**Season 01 mapping:** 01-14's tool-calling loop is the *consumer* of layer 2 — the loop the LLM drives maps one-to-one onto `tools/list` → `tools/call`, and its structured-output validation maps onto `inputSchema`/`outputSchema`.

---

## 5. Layer 3 — interaction patterns

The specification names three message patterns, plus two cross-cutting mechanisms:

1. **Request and response** — the default; one request, one result or error.
2. **Multi Round-Trip Requests (MRTR)** — the server needs client input mid-request: it replies `InputRequiredResult` (`resultType: "input_required"`, `inputRequests`, optional `requestState`); the client retries the **original** request with `inputResponses` (and the echoed `requestState`) and a **new** JSON-RPC `id`. Allowed only on `tools/call`, `resources/read`, `prompts/get`. Full treatment: [`03-mrtr-flow.md`](03-mrtr-flow.md).
3. **Subscribe and notify** — `subscriptions/listen` opens a long-lived response stream; the server acknowledges (`notifications/subscriptions/acknowledged`) and then delivers only the notification types the client opted into (`toolsListChanged`, `promptsListChanged`, `resourcesListChanged`, `resourceSubscriptions`), each tagged with `io.modelcontextprotocol/subscriptionId`.

Cross-cutting: **progress** (client supplies a `progressToken`; server **MAY** emit `notifications/progress` with monotonically increasing values) and **cancellation** (stdio: `notifications/cancelled`; Streamable HTTP: closing the SSE response stream *is* the cancellation signal).

**Tasks** — long-running, resumable operations — are *not* core in `2026-07-28`. They moved to the official extension `io.modelcontextprotocol/tasks` (SEP-2663), negotiated through the `extensions` capability map: polling via `tasks/get`, mid-flight input via `tasks/update`; the old core `tasks/result` and `tasks/list` are gone.

**Season 01 mapping:** 01-06's asyncio cancellation and timeout discipline is the runtime substrate for this layer — `notifications/cancelled` and stream-close map directly onto task cancellation; progress notifications map onto bounded fan-out with backpressure.

---

## 6. Layer 4 — transport bindings

Two standard bindings; everything else is custom.

| | stdio | Streamable HTTP (`2026-07-28`) |
|---|---|---|
| Framing | newline-delimited JSON-RPC; one message per line; **MUST NOT** contain embedded newlines | one JSON-RPC message per HTTP POST to a single **MCP endpoint** |
| Direction rules | client → requests/notifications on `stdin`; server → responses/notifications on `stdout`; server **MUST NOT** write requests to `stdout` | client **MUST NOT** POST responses; server replies with a single JSON object or a request-scoped SSE stream |
| Metadata | inline in `_meta` only | `_meta` **plus** mirrored headers (`MCP-Protocol-Version`, `Mcp-Method`, `Mcp-Name`, optional `Mcp-Param-*`) — body remains the source of truth |
| Cancellation | `notifications/cancelled` notification | closing the SSE response stream |
| Lifecycle | client launches subprocess; shutdown = close stdin, wait, escalate (`SIGTERM`→`SIGKILL` / `TerminateProcess`) | server is an independent process; no protocol-level sessions in `2026-07-28` |
| Removed in `2026-07-28` | — | GET stream, `Mcp-Session-Id` sessions, `Last-Event-ID` resumability |

A binding **MUST** deliver client-sent requests/notifications to the server and server-sent responses/notifications to the client — "no other message direction exists" in `2026-07-28`: servers do not initiate JSON-RPC requests, and clients do not send responses. Custom transports **MAY** exist and, over reliable byte streams, **SHOULD** reuse the stdio framing. Full treatment: [`04-transports.md`](04-transports.md).

**Season 01 mapping:** 01-04 built your HTTP and streaming mental model — POST semantics, content negotiation, SSE framing — which is exactly the substrate Streamable HTTP sits on; the stdio lab in 02-11 reuses the subprocess plumbing from Season 01's asyncio work.

---

## 7. What sits outside the stack

Two normative-adjacent areas cut across all layers and are treated in their own lessons (and in Season 04):

- **Security principles** (Specification — *Overview* § Security and Trust & Safety): user consent and control, data privacy, tool safety. Tool annotations are **untrusted** input unless from a trusted server; hosts must obtain consent before invoking tools.
- **Authorization** (Specification — Basic Protocol, *Authorization*): an OAuth 2.1-based framework for HTTP transports; STDIO implementations **SHOULD NOT** follow it and instead retrieve credentials from the environment. Note: OAuth 2.0 Dynamic Client Registration is deprecated in `2026-07-28` in favor of Client ID Metadata Documents.

---

## 8. Reused in Season 03

Season 03 swaps hand-rolled code for the official SDKs. The layering is the map of what the SDKs automate — and what you will already have built here:

| Season 02 artifact (this stack) | Season 03 SDK counterpart |
|---|---|
| JSON-RPC dispatcher + `id` correlation table (L0) | the SDK's internal message router (you keep your dispatcher for debugging) |
| `_meta` injection and validation, `resultType` handling (L1) | SDK client/server base classes' request lifecycle |
| Feature handlers: tools/resources/prompts + capability declaration (L2) | `@tool` / `@resource` / `@prompt` style registration APIs |
| MRTR retry loop, subscriptions demultiplexing, progress/cancellation (L3) | SDK session abstractions and middleware |
| stdio framing loop, SSE parser, header mirroring (L4) | SDK transport classes (`stdio`, `streamable-http`) |

The point of Season 02 is not nostalgia for hand-parsing: it is that when an SDK misbehaves, you can drop to the wire, read the raw frames, and know exactly which layer is lying. Every Season 03 lab will assume you can do that.

---

## 9. Sources

All claims above are traceable to (revision `2026-07-28`, verified 2026-12-19):

- Specification — *Overview* (`/specification/2026-07-28/basic`) — message rules, `_meta`, `resultType`, statelessness, error codes
- Specification — *Architecture* (`/specification/2026-07-28/architecture`) — host/client/server, capability negotiation
- Specification — *Versioning and Compatibility* (`/specification/2026-07-28/basic/versioning`) — per-request negotiation, extensions
- Specification — *Transports: Overview / stdio / Streamable HTTP* (`/specification/2026-07-28/basic/transports/...`)
- Specification — *Tools / Resources / Prompts / Discovery* (`/specification/2026-07-28/server/...`)
- Specification — *Elicitation / Roots / Sampling* (`/specification/2026-07-28/client/...`)
- Specification — *Key Changes* (`/specification/2026-07-28/changelog`) — removals and deprecations in `2026-07-28`
- Canonical schema: `schema/2026-07-28/schema.ts` (TypeScript source of truth) and `schema.json`

Full register with URLs and verification status: [`../references/official-sources.md`](../references/official-sources.md).
