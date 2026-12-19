# Architecture 02 — The Modern Lifecycle: Per-Request Negotiation

> Season 02 architecture reference · Target revision: **`2026-07-28`** (SEP-2575) · Companion lesson: 02-04
> This is the single most important behavioral change in the modern protocol. The season project implements it on both sides of the wire.

---

## 1. What changed, and why

Until revision `2025-11-25`, MCP opened every connection with an `initialize` / `notifications/initialized` handshake that fixed a protocol version and a capability set for the session. Revision **`2026-07-28` removed the handshake entirely** (SEP-2575). From the changelog:

> "Make MCP stateless: remove the `initialize`/`notifications/initialized` handshake. Every request now carries its protocol version and client capabilities in `_meta` … Version mismatches return `UnsupportedProtocolVersionError`."

The motivation is operational, not aesthetic. A session-scoped negotiation forces the server to hold per-connection state — which breaks horizontal scaling, serverless deployment, and load-balancer routing. The modern model makes **every request self-contained**: any server instance can answer any request, because the request carries everything needed to interpret it.

```text
        LEGACY (≤ 2025-11-25)                      MODERN (2026-07-28)
┌────────────────────────────────┐        ┌────────────────────────────────┐
│ initialize ──────────────►     │        │  each request carries:        │
│   version + capabilities       │        │    _meta.protocolVersion      │
│   fixed for the SESSION        │        │    _meta.clientCapabilities  │
│ initialized ────────────►      │        │    _meta.clientInfo (SHOULD)  │
│                                │        │                               │
│ every request ─────────►       │        │  every request ──────────►    │
│   (bare; session context)      │        │    server answers or -32022   │
│                                │        │                               │
│ session ends → state lost      │        │  no session. ever.            │
└────────────────────────────────┘        └────────────────────────────────┘
```

Terminology used by the specification itself (Specification — *Versioning and Compatibility* § Terminology, revision `2026-07-28`):

- **Modern** — versions that convey version, identity, and capabilities as per-request metadata (`2026-07-28` and later).
- **Legacy** — versions that establish a session with an `initialize` handshake (`2025-11-25` and earlier).
- **Dual-era** — an implementation that supports both.

---

## 2. The per-request contract

Client requests carry these `io.modelcontextprotocol/*` fields in `_meta` (Specification — Basic Protocol, *Overview* § `_meta`, revision `2026-07-28`):

| Field | Type | Required | Notes |
|---|---|---|---|
| `io.modelcontextprotocol/protocolVersion` | `string` | **Yes** | e.g. `"2026-07-28"`; on HTTP also mirrored in the `MCP-Protocol-Version` header, which **MUST** match the body |
| `io.modelcontextprotocol/clientCapabilities` | `ClientCapabilities` | **Yes** | capabilities relevant to this request; empty object `{}` is valid |
| `io.modelcontextprotocol/clientInfo` | `Implementation` | No | clients **SHOULD** include it on every request unless configured not to |
| `io.modelcontextprotocol/logLevel` | `LoggingLevel` | No | minimum log level for this request (deprecated Logging feature) |

A request missing a required field is **malformed**: the server **MUST** reject it with JSON-RPC error `-32602` (Invalid params); on HTTP the response status **MUST** be `400 Bad Request`.

On the response side, servers **SHOULD** include `io.modelcontextprotocol/serverInfo` in every result's `_meta` — self-reported identity for display, logging, and debugging; **not** verified by the protocol, and implementations **SHOULD NOT** rely on it for behavior or security decisions.

**Capability enforcement is per request.** A server **MUST NOT** rely on capabilities the client has not declared. If processing requires an undeclared capability, the server **MUST** return `MissingRequiredClientCapabilityError` (`-32021`) whose `data.requiredCapabilities` lists what is missing; on HTTP, again `400 Bad Request`.

A minimal conforming request:

```json
{
  "jsonrpc": "2.0",
  "id": 7,
  "method": "tools/call",
  "params": {
    "name": "get_weather",
    "arguments": { "location": "New York" },
    "_meta": {
      "io.modelcontextprotocol/protocolVersion": "2026-07-28",
      "io.modelcontextprotocol/clientInfo": { "name": "RawMCP", "version": "0.1.0" },
      "io.modelcontextprotocol/clientCapabilities": {}
    }
  }
}
```

---

## 3. `server/discover`

Servers **MUST** implement `server/discover`. It takes no body parameters beyond the standard `_meta` and returns the server's supported versions, capabilities, and identity (Specification — *Discovery*, revision `2026-07-28`):

```json
{
  "jsonrpc": "2.0",
  "id": "discover-1",
  "result": {
    "resultType": "complete",
    "supportedVersions": ["2026-07-28"],
    "capabilities": { "tools": {}, "resources": {} },
    "_meta": {
      "io.modelcontextprotocol/serverInfo": { "name": "ExampleServer", "version": "1.0.0" }
    },
    "instructions": "This server provides weather and resource utilities.",
    "ttlMs": 3600000,
    "cacheScope": "public"
  }
}
```

`DiscoverResult` fields: `supportedVersions` (the client should choose one for subsequent requests), `capabilities`, `_meta['io.modelcontextprotocol/serverInfo']` (**SHOULD** be included), optional `instructions` (natural-language guidance for LLMs), plus the cache hints `ttlMs` / `cacheScope` (the result is cacheable).

**When to call it — optional, with two sweet spots:**

1. **Presenting server information** — one `server/discover` response replaces probing with separate `tools/list`, `prompts/list`, and `resources/list` requests.
2. **The stdio backward-compatibility probe** — on stdio there is no HTTP status code to drive fallback, so a dual-era client **SHOULD** send `server/discover` first (see §6).

A client is free to skip discovery and invoke any RPC inline, handling `UnsupportedProtocolVersionError` if its preferred version is unsupported.

---

## 4. Version negotiation and `-32022`

There is no handshake; the server accepts or rejects each request independently. If the server does not implement the requested version — unknown, or a known version it chose not to support — it **MUST** respond with `UnsupportedProtocolVersionError` (`-32022`) listing what it does support (Specification — *Versioning and Compatibility*, revision `2026-07-28`):

```json
{
  "jsonrpc": "2.0",
  "id": 1,
  "error": {
    "code": -32022,
    "message": "Unsupported protocol version",
    "data": {
      "supported": ["2026-07-28", "2025-11-25"],
      "requested": "1900-01-01"
    }
  }
}
```

The client **SHOULD** select a mutually supported version from `data.supported` and retry, or surface an error to the user if no compatible version exists. On Streamable HTTP this error is delivered with HTTP status `400 Bad Request`; a recognized modern error in a `400` body is also how a client identifies a *modern* server during era detection (§6).

On HTTP, the `MCP-Protocol-Version` header **MUST** match the `_meta` field; a mismatch is a `HeaderMismatch` (`-32020`) rejection with `400 Bad Request`.

---

## 5. Extension negotiation

Beyond core features, clients and servers negotiate optional **extensions** through the `extensions` field of capabilities — a map of extension identifiers to per-extension settings objects. Extension identifiers **MUST** follow the `_meta` key naming rules, with a **mandatory prefix** (`io.modelcontextprotocol/…` for official extensions; a vendor prefix for third-party ones).

Client advertising the MCP Apps extension (`io.modelcontextprotocol/ui`):

```json
{
  "_meta": {
    "io.modelcontextprotocol/clientCapabilities": {
      "extensions": { "io.modelcontextprotocol/ui": { "mimeTypes": ["text/html;profile=mcp-app"] } }
    }
  }
}
```

Server advertising the Tasks extension in its `server/discover` result:

```json
{
  "capabilities": {
    "tools": {},
    "extensions": { "io.modelcontextprotocol/tasks": {} }
  }
}
```

Each extension specifies its settings schema; an empty object means "supported, no additional settings". If one party supports an extension and the other does not, the supporting party **MUST** either revert to core behavior or reject the request with an appropriate error; extensions **SHOULD** document their fallback. This is the mechanism the season project uses to expose `io.modelcontextprotocol/tasks`.

---

## 6. The legacy `initialize` handshake as interop

Real fleets run `2025-11-25` (and earlier) servers for years. The specification defines exactly how modern and legacy implementations coexist.

### 6.1 Era detection

A client that must interoperate with both kinds of servers detects the server's era with **transport-specific mechanics**:

- **stdio** — probe with `server/discover`, setting the preferred modern version in `_meta`. Three outcomes:
  1. `DiscoverResult` → the server is **modern**; select a mutually supported version from `supportedVersions` and continue.
  2. A recognized modern JSON-RPC error (e.g. `UnsupportedProtocolVersionError`) → modern server, wrong version; use a version from its `supported` list. **Do not fall back to `initialize`.**
  3. Any other error, or no response within a reasonable timeout → **legacy**; fall back to the `initialize` handshake.
  The fallback **MUST NOT** be keyed to one specific error code — legacy servers answer unknown pre-`initialize` requests with implementation-defined errors (commonly `-32601` or `-32602`) or silence. Probing is **RECOMMENDED** even for modern-only clients: some legacy servers would process an era-ambiguous method (such as `tools/call`) under legacy semantics, and the probe yields a deterministic failure instead.
- **Streamable HTTP** — attempt a modern request first. On `400 Bad Request`, inspect the response body **before** falling back: modern servers also use `400` for `UnsupportedProtocolVersionError`, `MissingRequiredClientCapabilityError`, and header-validation failures. A recognized modern error in the body → stay modern (retry with an advertised version or fix the request). An empty body or unrecognized error → fall back to `initialize`.

Era determination is **a property of the server, not of an individual request**: clients **SHOULD** cache it for the lifetime of the server process (stdio) or origin (HTTP), and **MAY** persist it across restarts of the same server configuration, re-probing if the cached assumption later fails.

### 6.2 The compatibility matrix

Abbreviated from the specification (§ Backward Compatibility); "works" means the interaction completes under one of the two models:

| Client | Server | Outcome |
|---|---|---|
| Modern | Modern | Works; `server/discover` optional; version mismatches → `-32022` → retry |
| Modern | Legacy | **Fails.** Implementation-defined error, silence, or era-ambiguous processing. On stdio, clients **SHOULD** probe first to fail deterministically |
| Modern | Dual-era | Works; served statelessly per the negotiated version |
| Dual-era | Modern | Works; the client stays modern |
| Dual-era | Legacy | Works; probe/`400` detection fails over to `initialize` (and possibly further to HTTP+SSE) |
| Dual-era | Dual-era | Works; mutually supported modern version preferred |
| Legacy | Modern | **Fails.** `initialize` is an unknown method and the request lacks required `_meta`; legacy clients have no fall-forward mechanism |
| Legacy | Dual-era | Works; the server answers `initialize` and serves the negotiated legacy revision |
| Legacy | Legacy | Works per the legacy revision (out of scope for the modern spec) |

A dual-era **server** selects its behavior from how the client opens: a request carrying modern per-request `_meta` is served statelessly per `2026-07-28`; an `initialize` request selects legacy semantics, scoped to the stdio process or the HTTP session as the negotiated legacy version specifies. A dual-era server **MAY** serve both eras concurrently on the same endpoint or process. A modern-only server **SHOULD** name its supported versions in any error it returns to an `initialize` request — legacy clients have no fall-forward, and that message may be the only diagnostic their users ever see.

### 6.3 Dual-mode server, one picture

```text
                      client opens with…
           modern request (_meta fields)      initialize request
                    │                            │
┌───────────────────▼────────────────────────────▼──────────────────┐
│                     DUAL-ERA SERVER                               │
│  ┌──────────────────────────────┐   ┌───────────────────────────┐ │
│  │ stateless modern path       │   │ legacy session path       │ │
│  │  · read _meta per request   │   │  · initialize handshake   │ │
│  │  · -32022 on bad version    │   │  · session-scoped version │ │
│  │  · server/discover MUST     │   │  · 2025-11-25 semantics  │ │
│  └──────────────────────────────┘   └───────────────────────────┘ │
└───────────────────────────────────────────────────────────────────┘
```

```mermaid
graph TB
    OPEN["Client opens the connection"]
    OPEN -->|"request with modern _meta"| MODERN["Stateless modern path<br/>read _meta per request<br/>-32022 on unsupported version"]
    OPEN -->|"initialize request"| LEGACY["Legacy session path<br/>initialize handshake<br/>2025-11-25 semantics"]
    MODERN --> BOTH["Same feature handlers<br/>tools · resources · prompts"]
    LEGACY --> BOTH
```

---

## 7. Two valid client strategies

Both are conforming. The season project implements both behind a flag, because they exercise different code paths.

### 7.1 Discover-first (probe, then act)

```text
Client                                   Server
  │  server/discover (_meta: 2026-07-28)   │
  │ ─────────────────────────────────────► │
  │                                        │  supportedVersions? capabilities?
  │  ◄──────── DiscoverResult ──────────── │
  │  pick version, cache era+capabilities  │
  │                                        │
  │  tools/call (_meta: chosen version)    │
  │ ─────────────────────────────────────► │
  │  ◄──────── result ────────────────────  │
```

```mermaid
sequenceDiagram
    participant C as Client
    participant S as Server
    C->>S: server/discover (id: 1, _meta: protocolVersion 2026-07-28)
    alt server supports the version
        S-->>C: DiscoverResult (supportedVersions, capabilities, serverInfo)
        Note over C: select version, cache era
    else version unsupported
        S-->>C: UnsupportedProtocolVersionError (-32022, data.supported)
        Note over C: pick from supported, retry
    end
    C->>S: tools/call (id: 2, _meta: chosen version + capabilities)
    S-->>C: result (resultType: complete)
```

**Use when:** you want up-front version selection, a capability snapshot for UI, or deterministic era detection on stdio.

### 7.2 Inline-first (act, recover on `-32022`)

```text
Client                                   Server
  │  tools/call (_meta: preferred ver.)   │
  │ ─────────────────────────────────────► │
  │                                        │ version supported?
  │                                        │   yes ┌──────────────┐
  │  ◄──── result (resultType: complete) ──┼───────┤              │
  │                                        │   no  │              │
  │  ◄──── -32022 (data.supported) ───────┼───────┘              │
  │                                        │
  │  tools/call (_meta: version from list, │
  │             NEW request id)            │
  │ ─────────────────────────────────────► │
  │  ◄──── result ────────────────────────  │
```

```mermaid
sequenceDiagram
    participant C as Client
    participant S as Server
    C->>S: tools/call (id: 1, _meta: preferred version)
    alt version supported
        S-->>C: result (resultType: complete)
    else version unsupported
        S-->>C: UnsupportedProtocolVersionError (-32022, data.supported)
        Note over C: select from data.supported
        C->>S: tools/call (id: 2, _meta: mutually supported version)
        S-->>C: result (resultType: complete)
    end
```

**Use when:** latency to first result matters, or the client talks to a known-modern fleet. On HTTP, the same first attempt doubles as the era probe: a `400` with a recognized modern error body means "modern, wrong version", not "legacy".

---

## 8. Implementation checklist (season project)

Server:

1. Validate `_meta` on **every** request; reject malformed with `-32602` (HTTP `400`).
2. Implement `server/discover` with `supportedVersions`, capabilities, `serverInfo`, `instructions`, `ttlMs`, `cacheScope`.
3. Return `-32022` with `data.supported` for unsupported versions — never silently guess.
4. Enforce declared client capabilities; return `-32021` with `data.requiredCapabilities` when a needed capability is absent.
5. Serve the legacy `initialize` handshake in dual-era mode, scoped per the negotiated legacy revision.

Client:

1. Inject the full `_meta` block on every request (version, capabilities, identity).
2. Implement the discover-first and inline-first strategies; on stdio, probe before anything else.
3. Inspect `400` bodies on HTTP before deciding "legacy"; cache the era per server process/origin.
4. Recover from `-32022` by selecting from `data.supported` and retrying with a **new** request ID.
5. Advertise extensions (e.g. `io.modelcontextprotocol/tasks`) in `clientCapabilities.extensions` only when actually supported.

---

## 9. Sources

All claims above are traceable to (revision `2026-07-28`, verified 2026-12-19):

- Specification — *Versioning and Compatibility* (`/specification/2026-07-28/basic/versioning`) — negotiation model, `-32022`, extensions, era terminology, compatibility matrix
- Specification — Basic Protocol, *Overview* (`/specification/2026-07-28/basic`) — `_meta` per-request fields, malformed-request handling, `-32021`
- Specification — *Discovery* (`/specification/2026-07-28/server/discover`) — `DiscoverResult`, when to call, stdio probe
- Specification — *Transports: stdio* (`/specification/2026-07-28/basic/transports/stdio`) and *Streamable HTTP* (`/specification/2026-07-28/basic/transports/streamable-http`) — transport-specific era detection
- Specification — *Key Changes* (`/specification/2026-07-28/changelog`) — SEP-2575 removal of the handshake
- Canonical schema: `schema/2026-07-28/schema.ts` (`DiscoverResult`, `ClientCapabilities`, `UnsupportedProtocolVersionError`, `MissingRequiredClientCapabilityError`)

Full register: [`../references/official-sources.md`](../references/official-sources.md).
