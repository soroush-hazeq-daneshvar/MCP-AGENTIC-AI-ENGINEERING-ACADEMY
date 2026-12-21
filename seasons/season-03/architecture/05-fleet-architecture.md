# Architecture 05 — The Fleet Architecture

> Season 03 architecture reference · SDK versions: Python `mcp` **2.4.0**, TypeScript `@modelcontextprotocol/server` **2.6.0**, Rust `rmcp` **3.16.0** (docs verified 2026-12-21)
> Companion lessons: all twelve; the project is the season's capstone. This document specifies the season project's architecture: `seasons/season-03/season-project/`.

---

## 1. What the fleet is

The season project — **the Fleet** — is four MCP servers in three languages plus one multi-server client. It is deliberately shaped like a small SRE estate, because the point of the season is professional server engineering, not toy servers: each component is assigned the language and transport that best fit its job, and each exercises a different slice of the protocol surface you mapped in [`01-sdk-mapping-table.md`](01-sdk-mapping-table.md).

| Component | Language / SDK | Transport | Role |
|---|---|---|---|
| `linux-ops-mcp` | Python `mcp` 2.4.0 | **stdio** | local Linux operations tools (disk, processes, services) — the host-owned server |
| `monitoring-mcp` | Python `mcp` 2.4.0 | **Streamable HTTP** | a monitoring service: resource templates, change streams, cache hints — the deployed service |
| `k8s-status-mcp` | TypeScript `@modelcontextprotocol/server` 2.6.0 | **Streamable HTTP** (stdio build available) | Kubernetes-style cluster status over fixture data — the typed-schema, web-standard server |
| `logsearch-mcp` | Rust `rmcp` 3.16.0 | **stdio** (HTTP build available) | log search over local files — the single-binary performance corner |
| `fleet-client` | Python `mcp` 2.4.0 | all of the above | the multi-server client: namespacing, selection, budgets |

No paid APIs, no cluster, no LLM: the "monitoring" and "Kubernetes" servers serve fixture data. Everything runs on one 8–16 GB laptop.

---

## 2. The estate

```text
                              ┌───────────────────────────┐
                              │        fleet-client       │
                              │  (Python, one Client per  │
                              │   server; namespacing,    │
                              │   selection, budgets)     │
                              └─────┬──────┬──────┬───────┘
                 stdio (subprocess) │      │      │ Streamable HTTP
              ┌─────────────────────┘      │      └─────────────────────┐
              │                            │                            │
              ▼                            ▼                            ▼
   ┌─────────────────────┐   ┌─────────────────────┐   ┌─────────────────────────┐
   │   linux-ops-mcp     │   │  monitoring-mcp     │   │    k8s-status-mcp       │
   │   Python · stdio    │   │  Python · HTTP      │   │    TypeScript · HTTP    │
   │                     │   │                     │   │                         │
   │ tools: disk, ps,    │   │ resource templates, │   │ tools: nodes, pods,     │
   │ services            │   │ subscriptions/      │   │ deployments (fixture)   │
   │ progress +          │   │ listen streams,     │   │ Zod inputSchema +      │
   │ cancellation        │   │ cache hints,        │   │ outputSchema structured │
   │                     │   │ Host allowlist      │   │ content                │
   └─────────────────────┘   └─────────────────────┘   └─────────────────────────┘
              ▲
              │ stdio (subprocess)
   ┌─────────────────────┐
   │   logsearch-mcp     │
   │   Rust · stdio      │
   │                     │
   │ tools: search,      │
   │ tail, follow logs   │
   │ schemars schemas;   │
   │ single binary       │
   └─────────────────────┘
```

```mermaid
flowchart LR
    FC["fleet-client (Python)"]
    LOS["linux-ops-mcp<br/>(Python · stdio)"]
    MON["monitoring-mcp<br/>(Python · Streamable HTTP)"]
    K8S["k8s-status-mcp<br/>(TypeScript · Streamable HTTP)"]
    LOG["logsearch-mcp<br/>(Rust · stdio)"]
    FC -- "stdio subprocess" --> LOS
    FC -- "Streamable HTTP" --> MON
    FC -- "Streamable HTTP" --> K8S
    FC -- "stdio subprocess" --> LOG
```

---

## 3. Component specifications

### 3.1 `linux-ops-mcp` — Python, stdio

**Why stdio:** a host (or the fleet-client) owns this server's lifetime; it runs on the machine it inspects. stdio is the transport for host-launched servers, and the Python SDK defaults to it (`mcp.run()` with no argument).

**Protocol surface exercised:**

- Typed tools with `Field` constraints (03-02): `disk_usage(path)`, `list_processes(sort_by)`, `service_status(name)`.
- `Context` injection: `ctx.request_id` in messages; progress on long scans via `await ctx.report_progress(...)`.
- Cancellation done right: cleanup in `finally`; plain `def` tools (the thread-hosted kind, natural for blocking `psutil`-style calls) poll `anyio.from_thread.check_cancelled()`.
- The two error channels: a missing service is a `ToolError` (the model can retry with a better name); a malformed request is an `MCPError`.

**Notes:** on stdio, `ctx.headers` is `None`; logging goes to stderr (stdout belongs to the protocol); the subprocess gets an allow-listed environment, so anything it needs is passed explicitly.

### 3.2 `monitoring-mcp` — Python, Streamable HTTP

**Why HTTP:** a monitoring service is shared, network-addressable, and long-lived — the deployed shape. `mcp.run(transport="streamable-http")` serves at `/mcp` by default.

**Protocol surface exercised:**

- Resource templates (`hosts://{host_id}/metrics`) with import-time placeholder/parameter checks and path-safety.
- `subscriptions/listen`: publish with `await ctx.notify_resource_updated(uri)` / `notify_tools_changed()`; a middleware gates who may subscribe; `MCPServer(subscriptions=...)` accepts a shared bus for the multi-replica story.
- Cache hints: `cache_hints={...}` per method; the fleet-client's response cache then skips round trips.
- The deployment posture that Season 03 exists for: `transport_security=TransportSecuritySettings(allowed_hosts=[...], allowed_origins=[...])` (the default localhost allowlist rejects everything behind a real hostname with `421`), `RequestStateSecurity(keys=[...])` if any tool uses `Resolve`, and the sticky-routing-vs-`stateless_http` decision for legacy clients.

### 3.3 `k8s-status-mcp` — TypeScript, Streamable HTTP

**Why TypeScript:** the cluster-status server is the web-ecosystem citizen — the 03-06 lab itself, promoted to a full fleet member (`k8s-status-mcp`). It is built on `@modelcontextprotocol/server` with Zod v4 schemas.

**Protocol surface exercised:**

- `registerTool` with `inputSchema: z.object({...})` and `outputSchema` — structured content as the primary channel (`structuredContent` for the application, `content` for the model).
- `createMcpHandler(factory)` as the web-standard entry, wired to Node via `toNodeHandler` from `@modelcontextprotocol/node` (or an Express/Hono adapter).
- Era behavior: the handler serves `2026-07-28` per request and 2025-era traffic statelessly by default (`legacy: 'stateless'`).
- Client-side counterpart: the fleet-client must pass `versionNegotiation: {mode: 'auto'}`-equivalent behavior (Python `mode="auto"` probes — see §6) to land on the modern era.

### 3.4 `logsearch-mcp` — Rust, stdio

**Why Rust:** log search is the performance corner — scanning large files — and Rust delivers a single static binary a host can launch without a runtime. It is the 03-07 lab itself, promoted to a full fleet member (`logsearch-mcp`).

**Protocol surface exercised:**

- The macro stack: `#[tool_router]` + `#[tool(description = ...)]` with `Parameters<Args>` wrappers; `#[tool_handler]` on the `ServerHandler` impl.
- schemars-derived JSON Schema 2020-12 from arg structs (field names, types, doc comments).
- The error split: `Ok(CallToolResult::error(vec![...]))` for "no rows matched" (the caller sees the message) vs `Err(McpError::invalid_params(...))` for malformed requests.
- Progress via `context.peer.notify_progress(...)` on long scans; cancellation via `on_cancelled`.
- An optional Streamable HTTP build: `StreamableHttpService` mounted on an axum router — stateless by default for modern clients, exactly as the SDK ships it.

### 3.5 `fleet-client` — Python, all transports

The client is where the composition patterns (§5) live. It holds one `Client` per server — a URL for the HTTP pair, `StdioServerParameters` for the stdio pair — and presents a unified, namespaced catalog. It is also the cross-SDK conformance harness: the era matrix (Python defaults to auto-probe; the TS and Rust servers have their own era defaults) is observable here, on the wire.

---

## 4. Transport choices, justified

| Server | Transport | Rationale | Era posture |
|---|---|---|---|
| `linux-ops-mcp` | stdio | host-owned lifetime; local machine inspection; zero ports | Python serves both eras always; stdio probes land on `2026-07-28` |
| `monitoring-mcp` | Streamable HTTP | shared, long-lived, network-addressable; needs the deployment story | both eras routed by `MCP-Protocol-Version`; modern requests are sessionless → any worker |
| `k8s-status-mcp` | Streamable HTTP | web-ecosystem integration; framework adapters; web-standard handler | modern per request; legacy served statelessly by default |
| `logsearch-mcp` | stdio (HTTP optional) | single binary, host-launched; performance corner | rmcp serves modern statelessly by default; `serve()` waits for legacy `initialize` |

The two stdio servers and two HTTP servers are deliberate: the fleet exercises both transport families across both client-launch styles (subprocess spawn vs URL connect), which is exactly the Season 02 02-11 split, now compiled by SDKs.

---

## 5. Multi-server composition patterns

The fleet-client implements the three patterns that Chapter 03-12 teaches:

### 5.1 Namespacing

Four servers will collide on tool names (`status`, `search`). The client's catalog is keyed `server.tool`:

- `linux_ops.disk_usage`, `monitoring.host_metrics`, `k8s.node_status`, `logsearch.search` — server-qualified names, minted by the client from its own server registry.
- Display names come from the servers' own metadata (`title` when present, `name` otherwise — the Python SDK ships `get_display_name` for exactly this).
- Instructions are kept per server and never merged: `client.instructions` is server-scoped guidance, and conflating four servers' instructions is how you get a confused model.

### 5.2 Selection

Which server should answer a given request? The client routes on declared facts, not vibes:

- **Capability gating:** `client.server_capabilities` (Python) / `getServerCapabilities()` (TS) — never call a verb a server did not advertise.
- **Schema matching:** route on `inputSchema`/`outputSchema` fit — the same discipline a host applies when handing tools to a model.
- **Era awareness:** the client knows each connection's `protocol_version` and does not send modern-only constructs (e.g. `subscriptions/listen`) down a legacy connection — `ListenNotSupportedError` is a routing input, not a crash.

### 5.3 Budgets

A multi-server client multiplies failure modes; budgets contain them:

- **Timeout budgets:** `read_timeout_seconds` per `Client` and per call; a slow server must not stall the fleet. Progress callbacks do not reset the Python timeout — budget for the whole call.
- **Pagination budgets:** list walks are bounded — the SDKs cap page-following at 64 pages by default (TypeScript `listMaxPages`; Rust `DEFAULT_LIST_ALL_MAX_PAGES`), answering runaway pagination with a typed error.
- **MRTR round budgets:** the auto-loop is capped at 10 rounds in all three SDKs (Python `input_required_max_rounds`, TypeScript `inputRequired.maxRounds`, Rust `DEFAULT_MRTR_MAX_ROUNDS`) — a server that keeps asking is terminated, not indulged.
- **Cache budgets:** TTLs are honored per server; the Python and TypeScript clients clamp server-declared TTLs at 24 hours, and rmcp's `max_ttl` is yours to configure — the client never caches across principals.
- **Concurrency budgets:** per-server concurrency is bounded by the transports themselves (rmcp's HTTP client allows 16 concurrent POSTs by default); the client adds its own per-server call limits.

---

## 6. Deployment notes

### 6.1 The Python HTTP server (`monitoring-mcp`)

- **Go-live gate:** `transport_security=` with the real hostname. Until then: `421 Misdirected Request` for every request, with the reason only in the server log.
- **Behind TLS-terminating proxies:** `uvicorn server:app --proxy-headers --forwarded-allow-ips=...` or its redirects point at `http://` and clients refuse them.
- **Multiple workers:** modern (`2026-07-28`) traffic needs no stickiness — it is sessionless. Legacy clients need sticky routing, or `stateless_http=True` (which costs the legacy leg its back-channel).
- **If any tool uses `Resolve`/MRTR:** every worker shares `RequestStateSecurity(keys=[...])` **and** the same server name (the token's audience claim). Same keys, same name.
- **Change notifications across replicas:** one shared `SubscriptionBus` (the two-method Protocol over your pub/sub), or `subscriptions=False` if you cannot deliver.

### 6.2 The TypeScript server (`k8s-status-mcp`)

- `createMcpHandler(factory)` is web-standard (`{fetch, close, ...}`); wrap once with `toNodeHandler` for Node, or use the Express/Hono/Fastify adapters (which include Host header validation).
- The factory builds a fresh `McpServer` per request — keep shared state outside the factory, exactly like rmcp's per-request service factory.

### 6.3 The Rust server (`logsearch-mcp`)

- stdio build: a single binary the host launches; keep shared state in a `Clone` handle.
- HTTP build (optional): `StreamableHttpService::new(|| Ok(LogSearch::new()), ...)` mounted with `axum::Router::new().route_service("/mcp", service)` — one endpoint path, exactly.

### 6.4 The stdio servers, operationally

- The client launches them (`StdioServerParameters` / `StdioClientTransport`); never start them yourself.
- The child gets an **allow-listed environment**, not yours — pass required variables explicitly.
- stdout is the protocol; logs go to stderr.

---

## 7. Validation

Every component ships offline tests at pyramid Levels 1–2 (see [`04-testing-strategy.md`](04-testing-strategy.md)):

| Component | Level 1 (in-process) | Level 2 (real transport) |
|---|---|---|
| `linux-ops-mcp` | `Client(mcp)` suite: tools, errors, progress, cancellation | stdio subprocess scripted conversation |
| `monitoring-mcp` | `Client(mcp)` suite: templates, subscriptions, cache hints | HTTP scripted conversation: era routing, headers, listen stream |
| `k8s-status-mcp` | `InMemoryTransport.createLinkedPair()` suite | HTTP scripted conversation from the Python client (cross-SDK) |
| `logsearch-mcp` | rmcp in-process transport suite | stdio subprocess scripted conversation from the Python client (cross-SDK) |
| `fleet-client` | composition unit tests against in-process stubs | the full fleet: all four servers live, cross-SDK matrix |

The **cross-SDK pairs** are the point of the project: a Python client driving TypeScript and Rust servers, where the era-default differences from [`01-sdk-mapping-table.md`](01-sdk-mapping-table.md) §6 are observable on the wire.

---

## 8. Inspector smoke checklist

Run once per server, and once for the fleet as a whole. The Inspector is the independent implementation; it must discover and drive everything without custom handling.

**Per server:**

1. **Connect** — the Inspector launches the stdio servers by command, and the HTTP servers by URL.
2. **Discovery** — server name, instructions, and capabilities render.
3. **Tools tab** — every tool appears; the argument form is built from the real `inputSchema` (a wrong form means a wrong schema — a compiler bug in *your* code).
4. **Call each tool** — happy path, then one invalid-argument call (the model-readable rejection), then one tool-level error.
5. **Resources / Prompts tabs** (where applicable) — `monitoring-mcp`'s templates list and read; prompts render with arguments.
6. **Subscriptions** (`monitoring-mcp`) — open a listen stream, trigger a change, see the event.
7. **Structured output** (`k8s-status-mcp`) — the result shows both `content` and `structuredContent`.

**Fleet-wide (via the fleet-client's debug mode):**

8. All four servers connected simultaneously; the namespaced catalog is complete and collision-free.
9. One cross-era check: the fleet-client reports each connection's `protocol_version`, and the values match the era-default table.

---

## 9. What the fleet proves

1. **The mapping table is real.** Four servers, three compilers, one protocol — and every feature in [`01-sdk-mapping-table.md`](01-sdk-mapping-table.md) appears in at least one component, compiled from ordinary application code.
2. **The SDKs interoperate.** A Python client drives TypeScript and Rust servers over both transports and both eras, and the wire is the arbiter.
3. **Production posture is learnable offline.** Host allowlists, request-state keys, subscription buses, timeout and round budgets — all exercised on one laptop, with fixture data, for free.

---

*Season 03 architecture reference of the MCP & Agentic AI Engineering Academy. SDK facts: official SDK documentation, versions pinned above, verified 2026-12-21.*
