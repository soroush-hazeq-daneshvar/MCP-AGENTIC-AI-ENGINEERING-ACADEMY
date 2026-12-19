# Architecture 02 — The JSON-RPC 2.0 Message Lifecycle

> **Part of:** Season 01 reference architecture · **Companion lessons:** 01-02, 01-03, 01-04
> **Reused by:** Seasons 02, 03, 08, 09, 10
> **The single most important fact:** MCP's wire format *is* JSON-RPC 2.0. Season 01 teaches it raw; Season 02 shows MCP reusing it, unchanged, with method names like `initialize`, `tools/list`, and `tools/call`.

---

## Why this document exists

JSON-RPC 2.0 is a small, complete, 2009-era specification: JSON in, JSON out, request/response with correlation, and a fixed error taxonomy. It is the transport-independent core of MCP, and it is small enough to implement by hand in an afternoon — which is exactly what lab 01-03 does. If you can trace every message in this document by eye, you can read raw MCP traffic in Season 02 without a single new protocol concept.

---

## The three message shapes

JSON-RPC 2.0 defines exactly three message types. Every field below is normative.

**1. Request** — a call that expects a response:

```json
{"jsonrpc": "2.0", "id": 42, "method": "tools/call", "params": {"name": "service_status"}}
```

- `jsonrpc` — MUST be exactly `"2.0"`.
- `method` — a `String` naming the procedure.
- `params` — optional; either a struct (by-name) or an array (by-position).
- `id` — `String`, `Number`, or `NULL`. **If `id` is absent, the message is a notification, not a request.** The client chooses `id`; the server MUST copy it back verbatim.

**2. Response** — exactly one of `result` or `error`, plus the echoed `id`:

```json
{"jsonrpc": "2.0", "id": 42, "result": {"status": "running"}}
{"jsonrpc": "2.0", "id": 42, "error": {"code": -32601, "message": "Method not found"}}
```

**3. Notification** — a request without `id`; the server MUST NOT reply:

```json
{"jsonrpc": "2.0", "method": "notifications/initialized"}
```

(The `notifications/…` and `tools/…` names above are MCP's; in the Season 01 labs you define your own method names on the same envelope. MCP method names are a Season 02 topic.)

---

## The complete lifecycle

```
CLIENT                                             SERVER
  │                                                 │
  │ 1. build request, assign unique id=42          │
  │    serialize to compact JSON text              │
  │                                                 │
  │ ───────────── one framed message ────────────▶ │ 2.  read frame (newline / HTTP body)
  │                                                 │ 3.  json.loads          → -32700 on failure
  │                                                 │ 4.  validate envelope   → -32600 on failure
  │                                                 │      (jsonrpc=="2.0", method is String,
  │                                                 │       id present?, params well-typed?)
  │                                                 │ 5.  dispatch: look up method
  │                                                 │      in registry        → -32601 if unknown
  │                                                 │ 6.  validate params     → -32602 on failure
  │                                                 │ 7.  execute handler
  │                                                 │       └─ any crash      → -32603
  │                                                 │ 8.  build result OR error object
  │                                                 │ 9.  serialize, echo id=42
  │                                                 │
  │ ◀───────────── one framed message ───────────── │
  │                                                 │
  │ 10. json.loads, check id ∈ pending table        │
  │ 11. resolve the pending call with result/error  │
  │     unknown id  → protocol violation, drop      │
  │     (a notification sent no response, ever)     │
```

```mermaid
sequenceDiagram
    participant C as Client
    participant S as Server
    C->>C: build request, assign id=42
    C->>S: framed request — id=42, method, params
    S->>S: parse JSON text
    S->>S: validate envelope and method
    S->>S: dispatch to handler, validate params
    alt handler succeeds
        S-->>C: response — id=42, result
    else handler fails
        S-->>C: response — id=42, error object
    end
    C->>C: match id in pending table, resolve caller
```

The **pending-call table** is the heart of the client side: a mapping `id → future`. When the response arrives, the client looks the `id` up and resolves exactly that future. This is how a client can have hundreds of requests in flight over one connection, receiving responses out of order, and still deliver each result to the right caller. Lab 01-03 builds this table by hand.

---

## Notifications in the lifecycle

A notification takes steps 1–7 of the lifecycle and stops: no `id`, no entry in any pending table, **no response of any kind — not even an error**. If the server cannot parse or dispatch a notification, it silently drops it (the spec's guidance for parse/invalid-request errors on notifications is to reply with an error carrying `id: null` or drop; implementations differ — treat notification error handling as best-effort).

Notifications exist because protocol conversations have one-way events that must not open a request slot: progress updates, cancellation notices, lifecycle signals. MCP uses them heavily (`notifications/initialized` and friends — Season 02).

---

## The error taxonomy

JSON-RPC 2.0 reserves the error-code space. The `error` member is an object with `code` (Integer), `message` (String), and optional `data` (any type — your structured detail belongs here).

| Code | Name | Meaning | Typical trigger |
|---|---|---|---|
| `-32700` | Parse error | Invalid JSON was received by the server | Malformed frame, truncation, encoding break |
| `-32600` | Invalid Request | The JSON is valid, but not a valid JSON-RPC envelope | Missing `jsonrpc`/`method`, wrong types, `params` malformed |
| `-32601` | Method not found | The method does not exist / is not exposed | Typo in method, version skew between client and server |
| `-32602` | Invalid params | Method exists; parameters failed validation | Missing required field, wrong type, schema violation |
| `-32603` | Internal error | The handler raised | Any uncaught server-side exception |
| `-32000` … `-32099` | Server error | **Reserved for implementation-defined server errors** | Your domain errors: tool not found, permission denied, resource limit |

The server range (`-32000` to `-32099`) is the only place you may invent codes. A well-run server maps its domain failures into this band with stable, documented meanings — a discipline MCP itself follows, and one the Ops Assistant project's internal contract adopts.

---

## Framing: how messages travel

JSON-RPC 2.0 is transport-agnostic: the spec says nothing about how a message becomes bytes. Two framings matter for this academy:

### Over stdio (newline-delimited JSON)

Each message is one line of compact UTF-8 JSON, terminated by `\n`:

```
stdout stream of an MCP STDIO server:

{"jsonrpc":"2.0","id":1,"result":{"protocolVersion":"2026-07-28"}}\n
{"jsonrpc":"2.0","id":2,"result":{"tools":[...]}}\n
{"jsonrpc":"2.0","method":"notifications/progress","params":{...}}\n
```

Rules that make this work:

- **Compact JSON only.** `json.dumps(..., separators=(",", ":"))` — pretty-printed JSON contains raw newlines and would split one message into many frames.
- **Read loop:** `for line in stdout: msg = json.loads(line)` — one `readline` per message.
- **One writer at a time.** Writes must be serialized (a write lock) or two threads can interleave half-messages into one corrupt line.

### Over HTTP (request/response, plus streaming)

- The client `POST`s one JSON-RPC message as the request body (`Content-Type: application/json`) to an endpoint; the server returns one JSON-RPC message in the response body.
- MCP's **Streamable HTTP** transport extends this: the response may instead be a `text/event-stream` (SSE) carrying multiple messages — the request's response plus server-initiated notifications — back over one connection. The framing details, session headers, and resumability are Season 02 material; the substrate is exactly the HTTP semantics of lesson 01-04.
- **Batching:** the JSON-RPC 2.0 spec permits an *array* of request/notification objects in one message. MCP's current stable revision does **not** use batching (it was removed in the 2025-06-18 revision; the version history is a Season 02 topic). Know it exists; expect not to use it.

---

## Where this is reused later

| Season | Reuse |
|---|---|
| **02 — MCP Architecture** | The MCP lifecycle *is* this lifecycle: `initialize` handshake, `tools/list`, `tools/call`, MCP's notifications — all on this exact envelope, under spec revision 2026-07-28. |
| **03 — Server Engineering** | Building the dispatcher: method registry, params validation, error mapping into `-32000..-32099`, framing discipline. |
| **08 — MCP + Agents** | An agent's tool call crosses this wire as a `tools/call` request; results return as `result` — the loop in `architecture/05-tool-call-loop.md` seen from the protocol side. |
| **09 — Multi-Agent Systems** | Inter-agent and agent-to-service messaging reuses request/response correlation patterns; out-of-order responses are the norm. |
| **10 — Production** | Observability: tracing protocol traffic is tracing `id`-correlated JSON-RPC messages; error budgets are counted in this taxonomy. |

---

*Companion lessons: `lessons/01-03-json-rpc-2-0.md` (implement this lifecycle by hand), `lessons/01-02-json-and-json-schema.md` (the `params` validation layer), `lessons/01-04-http-and-transport-fundamentals.md` (the HTTP framing). Primary source: the JSON-RPC 2.0 specification — see `references/official-sources.md`.*
