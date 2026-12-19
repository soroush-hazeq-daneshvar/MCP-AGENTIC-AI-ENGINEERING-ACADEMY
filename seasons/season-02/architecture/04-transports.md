# Architecture 04 — Transports: stdio and Streamable HTTP

> Season 02 architecture reference · Target revision: **`2026-07-28`** · Companion lesson: 02-11
> `2026-07-28` changed Streamable HTTP materially (sessions and GET streams removed). This document states the modern rules first, then the legacy shapes you must still recognize for interop.

---

## 1. A transport is a binding

Protocol semantics are identical on every transport. A binding defines how messages are framed and delivered, how request metadata is carried, and how cancellation and termination are signaled — not what messages mean. The invariants every binding **MUST** provide (Specification — *Transports: Overview*, revision `2026-07-28`):

- Deliver client-sent **requests** and **notifications** to the server; deliver server-sent **responses** and **notifications** to the client.
- **No other message direction exists.** In `2026-07-28`, servers do not initiate JSON-RPC requests (server→client interactions travel inside `InputRequiredResult` per MRTR), and clients do not send JSON-RPC responses.
- JSON-RPC messages **MUST** be UTF-8 encoded.

Custom transports **MAY** be implemented; they **MUST** preserve the JSON-RPC format, the message patterns, and the per-request metadata model, and **SHOULD** document their framing. Custom transports over a reliable bidirectional byte stream (Unix domain sockets, TCP) **SHOULD** reuse the stdio framing rather than invent a new one.

---

## 2. stdio

The client launches the MCP server as a **subprocess**; the two ends communicate over its standard streams.

### 2.1 Framing and message rules

- The server reads JSON-RPC messages from `stdin` and writes JSON-RPC messages to `stdout`.
- Each message is a single JSON-RPC request, notification, or response; messages are delimited by newlines and **MUST NOT** contain embedded newlines.
- The server **MUST NOT** write anything to `stdout` that is not a valid MCP message; the client **MUST NOT** write anything to the server's `stdin` that is not a valid MCP message.
- The server **MAY** write UTF-8 strings to `stderr` for logging (the deprecated Logging feature's migration target); the client **MAY** capture, forward, or ignore them and **SHOULD NOT** assume `stderr` output indicates errors.
- The client **MUST NOT** write JSON-RPC *responses* to the server's `stdin`; the server **MUST NOT** write JSON-RPC *requests* to `stdout`.

All request metadata travels inline in the message body (`_meta.io.modelcontextprotocol/*`); there is no header layer. The wire format works unchanged over any reliable bidirectional byte stream — only the process-lifecycle parts (launch, `stderr`, shutdown) are stream-specific.

### 2.2 Lifecycle

**Shutdown** (client-initiated, the normal path): close the input stream, wait for the server to exit, and if it does not exit within a reasonable time, forcibly terminate using the OS-appropriate mechanism — on POSIX, escalation from `SIGTERM` to `SIGKILL`; on Windows, `TerminateProcess` or Job Objects. Servers **SHOULD** exit promptly when standard input closes or reads return EOF — that is the primary graceful-shutdown signal and the only portable one. The server **MAY** initiate shutdown by closing its output stream and exiting.

**Unexpected termination:** if the server process dies, the client **SHOULD** restart it. Because the protocol is stateless, in-flight requests are simply lost and can be retried against the fresh process; active `subscriptions/listen` streams must be re-established after restart.

### 2.3 Cancellation

There is no per-request stream to close on stdio. To cancel an in-flight request the client **MUST** send a `notifications/cancelled` notification referencing the request's ID. Servers **SHOULD** stop work as soon as practical and **MUST NOT** send further messages for the cancelled request.

### 2.4 The era probe

On stdio there is no HTTP status code to drive fallback, so a dual-era client **SHOULD** probe with `server/discover` before any other request. Three outcomes (see [`02-modern-lifecycle.md`](02-modern-lifecycle.md) §6): `DiscoverResult` → modern; a recognized modern error → modern, wrong version; anything else or silence → legacy, fall back to `initialize`. The fallback **MUST NOT** be keyed to a specific error code.

---

## 3. Streamable HTTP (revision `2026-07-28`)

The server is an independent process handling multiple clients. Everything flows through **one endpoint** (the *MCP endpoint*, e.g. `https://example.com/mcp`) that accepts POST.

### 3.1 Sending messages

Every JSON-RPC message from the client **MUST** be its own HTTP POST to the MCP endpoint:

1. The client **MUST** use POST (no GET — the GET stream endpoint was removed in `2026-07-28`).
2. The client **MUST** send `Accept: application/json, text/event-stream`.
3. The client **MUST** include the request metadata headers (§3.3) on each POST.
4. The body **MUST** be a single JSON-RPC *request* or *notification*; the client **MUST NOT** POST responses.
5. A *notification* body: if accepted, the server **MUST** return `202 Accepted` with no body; if not, an HTTP error (body **MAY** be a JSON-RPC error response with no `id`). Note: the core protocol of this revision defines **no** client-to-server notifications over Streamable HTTP — `notifications/cancelled` is stdio-only; here, closing the response stream is the cancellation signal.
6. A *request* body: the server **MUST** return either `Content-Type: application/json` (a single JSON object) or `Content-Type: text/event-stream` (an SSE response stream scoped to that request). The client **MUST** support both.

### 3.2 Receiving messages

On an SSE response stream:

- The server **MAY** send JSON-RPC notifications before the final response (e.g. `notifications/progress`, `notifications/message`) — these **MUST** relate to the originating request.
- The server **MUST NOT** send independent JSON-RPC *requests* on the stream — a change from `2025-03-26`…`2025-11-25`, where servers could; server→client interactions now travel inside `InputRequiredResult` per MRTR.
- The final JSON-RPC *response* **SHOULD** terminate the stream.

Long-lived change notifications come from a `subscriptions/listen` POST whose response stream stays open, delivering only the opted-in notification types. Request-scoped notifications (`progress`, `message`) flow only on the response stream of the request they relate to — never on the listen stream.

Operational notes from the spec: servers **SHOULD** set `X-Accel-Buffering: no` so reverse proxies don't buffer SSE; servers are encouraged to emit periodic SSE comment lines (`: keep-alive`) on quiet streams, and clients must ignore comment lines. **Resumable SSE via `Last-Event-ID` is not supported** — that is the removal with the largest client-side consequence, covered in §5.

```text
Client                                        Server (single endpoint /mcp)
  │  POST  tools/call  (JSON-RPC request)      │
  │  Accept: application/json, text/event-     │
  │          stream                             │
  │  MCP-Protocol-Version: 2026-07-28          │
  │  Mcp-Method: tools/call  Mcp-Name: get_w…  │
  │ ─────────────────────────────────────────► │
  │                                            │
  │   simple answer:                           │
  │  ◄── 200 OK · application/json ──────────  │
  │                                            │
  │   …or streaming answer:                    │
  │  ◄── 200 OK · text/event-stream ─────────  │
  │  event: message  (notifications/progress)  │
  │  event: message  (notifications/progress)  │
  │  event: message  (JSON-RPC response)       │
  │      → stream closes                       │
```

```mermaid
sequenceDiagram
    participant C as Client
    participant S as Server
    note over C,S: simple response
    C->>S: POST tools/call (JSON-RPC request)
    S-->>C: 200 OK, application/json (JSON-RPC response)
    note over C,S: streaming response
    C->>S: POST tools/call (JSON-RPC request)
    S-->>C: SSE: notifications/progress
    S-->>C: SSE: notifications/progress
    S-->>C: SSE: JSON-RPC response (stream closes)
    note over C,S: notification
    C->>S: POST (JSON-RPC notification)
    S-->>C: 202 Accepted
```

### 3.3 Request metadata headers

Selected body fields are mirrored into HTTP headers so intermediaries can route and inspect without parsing the body. **The body remains the source of truth**; mismatches are rejected.

| Header | Source | Required for |
|---|---|---|
| `MCP-Protocol-Version` | `_meta["io.modelcontextprotocol/protocolVersion"]` | every POST — the values **MUST** match, else `400` + `HeaderMismatch` (`-32020`) |
| `Mcp-Method` | `method` | all requests |
| `Mcp-Name` | `params.name` or `params.uri` | `tools/call`, `resources/read`, `prompts/get` |

Additionally, tool parameters annotated with `x-mcp-header` in the tool's `inputSchema` are mirrored into `Mcp-Param-{name}` headers (server-side opt-in; clients on Streamable HTTP **MUST** support it and **MUST** reject tool definitions whose annotations violate the constraints — the invalid tool is excluded from `tools/list` results, with a logged warning). Header values that cannot be represented as plain ASCII use the Base64 sentinel form `=?base64?{value}?=`; values that merely *look like* the sentinel must also be encoded. Header names are case-insensitive; values are case-sensitive.

If the server does not implement the requested protocol version, it **MUST** return `400 Bad Request` with an `UnsupportedProtocolVersionError` (`-32022`) listing supported versions. If it does not implement the requested method, it **MUST** return `404 Not Found` with a JSON-RPC `-32601` error — the JSON-RPC body is what distinguishes this from a legacy HTTP+SSE server that simply lacks the endpoint. A server supporting pre-`2025-06-18` clients **MAY** treat a missing `MCP-Protocol-Version` header as version `2025-03-26`; otherwise it **MUST** reject the request.

### 3.4 Server validation

Servers that process the body **MUST** reject requests where mirrored headers do not match the body, returning `400 Bad Request` + JSON-RPC error `-32020` (`HeaderMismatch`). Failure conditions: a required standard header missing; a header value not matching its body value (after Base64 decoding where applicable); a header value containing invalid characters. This exists because different network components may trust different sources of truth (a load balancer routing on `Mcp-Name` while the server executes on `params.name`).

### 3.5 Security (non-optional)

1. Servers **MUST** validate the `Origin` header on all incoming connections, to prevent **DNS-rebinding attacks**; an invalid `Origin` **MUST** get `403 Forbidden` (body **MAY** be a JSON-RPC error response with no `id`).
2. When running locally, servers **SHOULD** bind only to localhost (`127.0.0.1`), not `0.0.0.0`.
3. Servers **SHOULD** implement proper authentication.

Without these, remote websites can interact with local MCP servers via DNS rebinding. Authorization (OAuth 2.1-based framework) is specified for HTTP transports and **SHOULD** be conformed to; STDIO implementations **SHOULD NOT** follow it and instead read credentials from the environment.

### 3.6 Cancellation

Closing the SSE response stream **MUST** be treated by the server as cancellation of that request. Each request has its own response stream, so the disconnect is unambiguous. The server **SHOULD** stop work and **MUST NOT** send further messages for it. No `notifications/cancelled` message is expected on HTTP.

### 3.7 Stateless mode

Because the protocol is stateless and `2026-07-28` removed protocol-level sessions, a Streamable HTTP server can run with zero per-connection state: each POST is processed from its body alone. List endpoints no longer vary per-connection; servers needing cross-call state use explicit, server-minted handles passed as ordinary tool arguments (SEP-2567).

---

## 4. What `2026-07-28` removed — and why you still care

The changelog records three transport-level removals (SEP-2575 / SEP-2567):

1. **Protocol-level sessions and the `Mcp-Session-Id` header.** In `2025-03-26`…`2025-11-25`, a server could mint a session ID (returned in `Mcp-Session-Id`, terminated with HTTP `DELETE`), and requests were scoped to it.
2. **The HTTP GET stream endpoint.** Legacy clients opened a standalone SSE stream with GET to receive server-initiated messages — which the modern protocol no longer has.
3. **SSE resumability and message redelivery** (`Last-Event-ID` header and SSE event IDs). A broken response stream now **loses the in-flight request**; clients **MUST** re-issue it as a new request with a **new request ID**.

A modern-only server receiving legacy traffic **SHOULD** answer: `405 Method Not Allowed` for GET or DELETE to the MCP endpoint; ignore (do not mint or echo) `Mcp-Session-Id`; ignore `Last-Event-ID`. Servers and clients needing to interoperate with `2025-03-26`…`2025-11-25` counterparts implement the corresponding revision's behavior (e.g. the `2025-11-25` Streamable HTTP page) *in addition to* the version-negotiation fallback. For even older counterparts, the **HTTP+SSE transport** (from `2024-11-05`, deprecated since `2025-03-26`) is detected by GETting the server URL and waiting for its first SSE `endpoint` event.

**Client reconnection in the modern world** — the pattern the season project implements:

```mermaid
sequenceDiagram
    participant C as Client
    participant S as Server
    C->>S: POST tools/call (id: 5)
    S-->>C: SSE stream (in progress…)
    Note over C,S: stream breaks (proxy, network)
    Note over C: no Last-Event-ID. No redelivery.<br/>The in-flight request is lost.
    C->>S: POST tools/call (id: 6, same params, NEW id)
    S-->>C: 200 OK / SSE … result (resultType: complete)
```

---

## 5. Choosing a transport

| Decision factor | stdio | Streamable HTTP |
|---|---|---|
| Where the server runs | local subprocess, launched by the client | anywhere (localhost service, container, cloud) |
| Distribution model | one process per client | one process, many clients |
| Security boundary | process/OS permissions; credentials from the environment | Origin validation, DNS-rebinding protection, OAuth authorization framework |
| Observability at intermediaries | none (opaque pipes) | route/inspect on `Mcp-Method`, `Mcp-Name`, `Mcp-Param-*` without parsing bodies |
| Long-lived notification streams | yes — `subscriptions/listen` over the shared channel, demultiplexed by `subscriptionId` | yes — `subscriptions/listen` response streams, one per subscription |
| Cancellation | `notifications/cancelled` | close the response stream |
| Deployment surface | trivial (a binary) | endpoint management, TLS, proxies (`X-Accel-Buffering: no`) |
| Scaling model | per-client process cost; restart on crash | stateless horizontal scaling; retry any request on any instance |

Rules of thumb: **stdio for local tools** the host launches itself (editors, CLI assistants); **Streamable HTTP for shared/remote services** where multiple clients, gateways, or authorization matter. Both **MUST** be implemented in the season project, because the wire rules differ enough (framing, cancellation, era detection) that each exposes different bugs.

---

## 6. Sources

All claims above are traceable to (revision `2026-07-28`, verified 2026-12-19):

- Specification — *Transports: Overview* (`/specification/2026-07-28/basic/transports`) — binding invariants, custom transports
- Specification — *stdio* (`/specification/2026-07-28/basic/transports/stdio`) — framing, shutdown, restart, era probe
- Specification — *Streamable HTTP* (`/specification/2026-07-28/basic/transports/streamable-http`) — POST/SSE rules, headers, validation, security, removals, legacy interop
- Specification — *Cancellation* / *Subscriptions* (`/specification/2026-07-28/basic/patterns/...`) — transport-specific cancellation, listen streams
- Specification — *Key Changes* (`/specification/2026-07-28/changelog`) — SEP-2575 and SEP-2567 removals
- Canonical schema: `schema/2026-07-28/schema.ts` (`HeaderMismatchError`, request/response shapes)

Full register: [`../references/official-sources.md`](../references/official-sources.md).
