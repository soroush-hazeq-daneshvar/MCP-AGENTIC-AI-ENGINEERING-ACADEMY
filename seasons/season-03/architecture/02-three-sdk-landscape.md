# Architecture 02 — The Three-SDK Landscape

> Season 03 architecture reference · SDK versions: Python `mcp` **2.4.0**, TypeScript `@modelcontextprotocol/server` **2.6.0**, Rust `rmcp` **3.16.0** (docs verified 2026-12-21)
> Companion lessons: 03-01, 03-06, 03-07, 03-12. This is the side-by-side comparison that those chapters build toward.

---

## 1. Why a landscape document matters

[`01-sdk-mapping-table.md`](01-sdk-mapping-table.md) told you what each SDK compiles to. This document tells you how the three SDKs are **organized**, how they **think about types**, and how they **run and ship**. The goal is a defensible answer to: *"We need to build an MCP server; which SDK should we use?"*.

The honest answer is never "whichever I like best" — it is a decision based on package layout, typing system, runtime model, deployment artifact, and the one irreversible default each SDK chose for era negotiation. The table in Section 6 is the short answer; the rest of the document justifies it.

---

## 2. Repositories, packages, and documentation

| SDK | Primary package(s) | Repository | Docs site | API reference | Version pin (verified 2026-12-21) |
|---|---|---|---|---|---|
| **Python** | `mcp` (PyPI) — includes the `mcp` CLI with the `[cli]` extra; underlying wire types live in `mcp-types` | https://github.com/modelcontextprotocol/python-sdk | https://py.sdk.modelcontextprotocol.io/ | https://py.sdk.modelcontextprotocol.io/api/mcp/ | **2.4.0** |
| **TypeScript** | `@modelcontextprotocol/server`, `@modelcontextprotocol/client`, plus optional middleware (`node`, `express`, `hono`, `fastify`) | https://github.com/modelcontextprotocol/typescript-sdk | https://ts.sdk.modelcontextprotocol.io/v2/ | https://ts.sdk.modelcontextprotocol.io/v2/api/ | **2.6.0** |
| **Rust** | `rmcp` (crates.io), with the `rmcp-macros` crate re-exported behind the `macros` feature | https://github.com/modelcontextprotocol/rust-sdk | https://docs.rs/rmcp | same | **3.16.0** |

The Python and TypeScript SDKs split documentation into a separate site (the package registries entries are on PyPI and npm). The Rust SDK ships its guide inside the repository `README.md` and its API reference on docs.rs. All three sites are verified against the GitHub repos in the local SDK corpus (see [`../references/official-sources.md`](../references/official-sources.md)).

---

## 3. Package layout

### 3.1 Python — one distribution, one CLI

```text
mcp (PyPI)
├── mcp.server        → MCPServer, the decorator surface, the low-level Server
├── mcp               → Client, MCPError, MCPDeprecationWarning
├── mcp-types         → wire Pydantic models (separate distribution, re-exported by mcp)
└── mcp[cli] extra    → mcp dev, mcp run, mcp install
```

- **Why it matters:** the CLI is first-class. `uv run mcp dev server.py` launches the Inspector; `uv run mcp run server.py --transport streamable-http` runs a server; `mcp install` registers it with hosts. The split into `mcp-types` means a gateway or proxy can depend only on the wire models.
- **Entry point:** `from mcp.server import MCPServer`; `from mcp import Client`.

### 3.2 TypeScript — nine npm packages

```text
@modelcontextprotocol/server        → McpServer, registerTool, serveStdio, createMcpHandler
@modelcontextprotocol/client        → Client, transports, subscription APIs
@modelcontextprotocol/node          → toNodeHandler adapter for Node's http module
@modelcontextprotocol/express       → Express middleware helpers
@modelcontextprotocol/fastify       → Fastify plugin helpers
@modelcontextprotocol/hono          → Hono middleware helpers
@modelcontextprotocol/core          → Zod wire schemas (raw JSON validation)
@modelcontextprotocol/server-legacy → frozen v1 SSE/OAuth surfaces
@modelcontextprotocol/codemod       → npx codemod for v1→v2
```

- **Why it matters:** the root entry of every package is **runtime-neutral** (browser/Workers/Node). Node-only imports such as `StdioServerTransport` live under the `./stdio` subpath, so bundlers do not pull `node:child_process` into browser builds.
- **Entry point:** `import { McpServer } from '@modelcontextprotocol/server';` `import { Client } from '@modelcontextprotocol/client';` `import { StdioClientTransport } from '@modelcontextprotocol/client/stdio';`.

### 3.3 Rust — two crates, feature-flagged

```text
rmcp         → core protocol, client/server runtime, transport traits
rmcp-macros  → #[tool], #[tool_router], #[prompt], etc. (re-exported by rmcp when the macros feature is on)
```

Feature flags are the package layout:

| Feature | What it enables |
|---|---|
| `server` (default) | server functionality and the tool system |
| `client` | client functionality |
| `macros` (default) | the `#[tool]` / `#[prompt]` macro stack |
| `schemars` | JSON Schema 2020-12 generation |
| `transport-io` / `transport-streamable-http-server` / `transport-streamable-http-client-reqwest` / `transport-child-process` / `transport-worker` | the transport layer, Cargo-selected |
| `auth` / `auth-enterprise-managed` | OAuth 2.0 and enterprise-managed auth |

- **Why it matters:** you pay only for the transport and auth surface you actually use. The Tower-service shape of the Streamable HTTP server means you mount it on any router you already use (axum, hyper, etc.).
- **Entry point:** `cargo add rmcp --features server` (server) or `cargo add rmcp --features client` (client).

---

## 4. Typing systems: how schemas come from your code

The three SDKs chose three different ways to turn source-language types into the JSON Schema 2020-12 the protocol demands.

### 4.1 Python — Pydantic from type hints

```python
@mcp.tool()
def search(query: str, limit: Annotated[int, Field(ge=1, le=50)] = 10) -> list[str]:
    """Search books."""
    ...
```

- Type hints are the schema. `str` → `"type": "string"`; `Annotated[int, Field(ge=1, le=50)]` → `"minimum": 1, "maximum": 50`.
- Defaults make arguments optional. `Literal` makes enums.
- Pydantic generates `title` keys automatically, but the SDK strips them because they repeat the class/field names.
- Return annotation → `outputSchema`; the SDK wraps scalars and lists in `{"result": ...}`, lets models/`dict[str, ...]`/`RootModel` through unchanged, and validates the returned value.

**The mental model:** FastAPI already did this for HTTP. MCP does it for the MCP wire.

### 4.2 TypeScript — Standard Schema

```typescript
import * as z from 'zod/v4';

server.registerTool('search', {
    description: 'Search books.',
    inputSchema: z.object({ query: z.string(), limit: z.number().min(1).max(50) })
}, async ({ query, limit }) => ({ content: [...] }));
```

- The schema object itself is written, not inferred from TypeScript types at runtime. TypeScript's type system only exists at compile time, so the SDK needs a runtime schema.
- **Standard Schema** is the common interface. Zod v4 and ArkType work as-is; Valibot works through `@valibot/to-json-schema`.
- `fromJsonSchema` lets you wrap an existing JSON Schema document when you do not want a schema library.
- The default validator is runtime-selected: AJV on Node.js, `@cfworker/json-schema` on workerd/browsers. You can force either through the `validators/ajv` or `validators/cf-worker` subpaths.

**The mental model:** write the schema, the SDK derives the TypeScript argument type from it.

### 4.3 Rust — schemars from structs

```rust
#[derive(Debug, serde::Deserialize, schemars::JsonSchema)]
struct SearchArgs {
    /// Full-text query.
    query: String,
    /// Maximum number of results.
    #[serde(default)]
    limit: Option<u32>,
}

#[tool_router]
impl MyServer {
    #[tool(description = "Search books.")]
    async fn search(&self, Parameters(SearchArgs { query, limit }): Parameters<SearchArgs>) -> Vec<String> { ... }
}
```

- The schema is derived from the **fields** of a struct. The struct's own name and top-level documentation are ignored; only field names, types, and field documentation become schema.
- serde handles deserialization; schemars handles JSON Schema 2020-12.
- `outputSchema` is derived from the return type (SEP-2106: it may be any JSON Schema type, not just an object).

**The mental model:** define a struct for the args, derive `JsonSchema`, and the macro binds it to a method. Type safety is native — there is no runtime-inferred-vs-written tension.

### 4.4 Typing comparison table

| Concern | Python `mcp` | TypeScript v2 | Rust `rmcp` |
|---|---|---|---|
| **Schema source** | type hints + `Field` / `Annotated` | explicit schema object (Standard Schema) | struct fields + `schemars::JsonSchema` |
| **Input types** | inferred from Python annotations | inferred from the schema object (handler args typed by the schema) | explicit struct + method parameters |
| **Return type → outputSchema** | yes, via return annotation | yes, optional `outputSchema` in config | yes, derived from return type |
| **Default values** | Python defaults | schema-level defaults (e.g. `z.number().default(10)`) | `#[serde(default)]` on fields |
| **Enum handling** | `Literal[...]` | `z.enum(...)` / `type(...)` | enum with `#[schemars(inline)]` + `extend("type" = "string")` |
| **Runtime validation library** | Pydantic v2 | runtime-selected (AJV / cf-worker), swappable | serde + schemars |
| **Type erasure risk** | low if you type-hint everything | medium: a misspelled `inputSchema` gives you `unknown` or a runtime rejection | low: the struct is the schema |

---

## 5. Runtime models

### 5.1 Python — anyio, uvicorn, worker threads

- **async/await native.** Every handler may be `async def`; plain `def` handlers run on a worker thread so they do not block the event loop.
- **One shared dispatcher engine** under both `MCPServer` and `Client` (introduced in v2). This is why a timed-out `Client` request actually cancels the server-side handler in-process.
- **Transports:** stdio (default), Streamable HTTP via `mcp.run(...)` / `streamable_http_app()` / ASGI mount. `uvicorn` is the production server.
- **Deployment artifact:** a Python module that you run with `mcp run`, `uvicorn server:app`, or mount as ASGI.

### 5.2 TypeScript — Node.js/Bun/Deno, ES modules, web-standard Request/Response

- **Runtime-neutral root entry.** The package works in browsers, Cloudflare Workers, and Node. Node-only imports are hidden behind the `./stdio` subpath.
- **No single built-in server.** `createMcpHandler(factory)` returns a web-standard `Request`/`Response` handler; adapters wire it to Express, Fastify, Hono, or Node's built-in `http`.
- **ES modules only.** `npm pkg set type=module` is required.
- **Deployment artifact:** a Node/Bun/Deno program, often a tiny module that exports a fetch handler.

### 5.3 Rust — tokio, Tower, per-request service factories

- **tokio async runtime.** The server is a Tower service, so it composes with any Tower-compatible router (axum, hyper, etc.).
- **Per-request factory.** For Streamable HTTP, `StreamableHttpService::new(|| Ok(MyServer::new()), ...)` builds a fresh server per request — the `2026-07-28` stateless model. Shared state (DB pools) is captured by a `Clone` handle.
- **Deployment artifact:** a statically linked binary.

### 5.4 Runtime comparison table

| Concern | Python `mcp` | TypeScript v2 | Rust `rmcp` |
|---|---|---|---|
| **Runtime** | CPython 3.11+, anyio | Node 20+, Bun, Deno | tokio + Tower |
| **Sync handler** | runs on a worker thread | n/a — handlers are async | n/a — handlers are async |
| **Default transport** | stdio | stdio (`serveStdio`) | stdio (`rmcp::transport::stdio`) |
| **HTTP deployment model** | uvicorn ASGI app | web-standard `fetch` handler + framework adapters | Tower service mounted on a router |
| **Memory / startup** | higher baseline (CPython + Pydantic) | moderate (V8) | low (static binary) |
| **Cold-start friendly** | ok, but not the primary goal | good | excellent |

---

## 6. Era defaults — the most important difference

All three SDKs implement both the `2025-11-25` (initialize) and `2026-07-28` (per-request) eras. They do **not** agree on what happens if you touch nothing. This table is worth committing to memory:

| SDK | Default client connect | Default server behavior | How to opt in to 2026-07-28 |
|---|---|---|---|
| **Python `mcp` 2.4.0** | `mode="auto"`: probes `server/discover` first, falls back to `initialize` | **Both eras always served**, routed by `MCP-Protocol-Version`; no flag to disable either | Already modern by default; use `mode="legacy"` to force the old handshake |
| **TypeScript 2.6.0** | `connect()` runs the **legacy `initialize` handshake** by default | `createMcpHandler` serves `2026-07-28` per request and 2025-era statelessly by default (`legacy: 'stateless'`) | Pass `versionNegotiation: {mode: 'auto'}` on the client; `createMcpHandler` already serves modern |
| **Rust `rmcp` 3.16.0** | `serve()` runs the legacy `initialize` lifecycle | Modern requests are served **statelessly by default** (no session, no GET stream); `legacy_session_mode` affects only legacy versions | Use `ClientLifecycleMode::Discover` or `Auto` on the client; the server already serves modern statelessly |

**Consequence:** a "hello world" client against a modern server negotiates `2026-07-28` in Python, `2025-11-25` in TypeScript, and `2025-11-25` in Rust — until you opt in. Chapter 03-12 requires you to demonstrate this on the wire.

---

## 7. Deployment artifacts

| Artifact | Python | TypeScript | Rust |
|---|---|---|---|
| **stdio binary/script** | `mcp run server.py --transport stdio` or shebang script | `npx tsx src/index.ts` with `serveStdio` | `cargo build --release` binary |
| **Streamable HTTP service** | `mcp.run(transport="streamable-http")` / `uvicorn server:app` | `createMcpHandler` + adapter (Node/Express/Hono/Fastify) | `StreamableHttpService` Tower service mounted on axum/hyper |
| **Host installation** | `mcp install` (Claude/Cursor/VS Code) | host config points at `npx tsx src/index.ts` | host config points at the binary |
| **Container image** | Python + deps + module | Node/Bun/Deno runtime + compiled ESM | `FROM scratch` or distroless static binary |

---

## 8. When each SDK wins

This is the answer to the decision question. It is not a ranking; it is a fit matrix.

| Use case | Best fit | Why |
|---|---|---|
| **Rapid server prototyping, rich high-level surface, Python ecosystem** | Python `mcp` | Decorators, Pydantic, built-in CLI, fastest path from idea to working server. The deepest feature surface of the three. |
| **Host/IDE integration, browser/Worker deployment, framework integration** | TypeScript | The host ecosystem (VS Code, Claude Code, Cursor) is TypeScript-heavy. The framework adapters and runtime-neutral design make it easiest to drop into an existing web app. |
| **Single static binary, performance, memory constraints, embedded/CLI tooling** | Rust `rmcp` | Compile to one binary; Tower service model; low baseline. The fleet's logsearch server uses this for that reason. |
| **Teaching the protocol from the wire upward** | Python, then the others | Python has the most explicit mapping from source code to wire. Learn there, port the mental model to the other two. |
| **Gateway/proxy that only touches raw JSON** | TypeScript `@modelcontextprotocol/core` or Python `mcp-types` | Both ship the wire schemas without the rest of the framework. Rust's wire models are inside `rmcp`. |

---

## 9. Diagram: the three compilers, one protocol

```text
  Your source language
  ┌─────────────────────┐  ┌──────────────────────────┐  ┌─────────────────────────┐
  │ Python type hints   │  │ Standard Schema object │  │ schemars-annotated struct│
  │ + @mcp decorators   │  │ + registerTool           │  │ + #[tool] macros          │
  └──────────┬──────────┘  └───────────┬────────────┘  └────────────┬────────────┘
             │                           │                            │
             │         The SDKs          │                            │
             │      ┌────────────┐       │                            │
             └──────┤ JSON-RPC   ├───────┴────────────────────────────┘
                    │ dispatcher │
                    └─────┬─────┘
                          │
                          ▼
                  The same MCP wire
            (tools/list, tools/call,
             subscriptions/listen,
             server/discover, _meta, ...)
```

As a Mermaid diagram, showing the three typing layers feeding the same runtime layer:

```mermaid
flowchart LR
    subgraph SRC["Source-language inputs"]
        PY["Python: type hints + Pydantic"]
        TS["TypeScript: Standard Schema"]
        RS["Rust: schemars structs"]
    end
    subgraph COMP["SDK runtime layer"]
        DISP["JSON-RPC dispatcher"]
    end
    subgraph WIRE["One protocol"]
        MCP["MCP 2026-07-28 (+ legacy interop)"]
    end
    PY -->|@mcp decorators| DISP
    TS -->|registerTool| DISP
    RS -->|#[tool] macros| DISP
    DISP --> MCP
```

---

## 10. Version pins, re-stated

Wherever versions matter in this season, the pins are:

| SDK | Version (verified 2026-12-21) | Install command |
|---|---|---|
| Python `mcp` | **2.4.0** | `uv add "mcp[cli]"` |
| TypeScript `@modelcontextprotocol/server` / `client` | **2.6.0** | `npm install @modelcontextprotocol/server` / `npm install @modelcontextprotocol/client` |
| Rust `rmcp` | **3.16.0** | `cargo add rmcp --features server` (add `client` when building a client) |

These versions are recorded in every lab's Required Packages cell. Do not assume newer SDKs behave identically; the era defaults, error surfaces, and transport details change.

---

*Season 03 architecture reference of the MCP & Agentic AI Engineering Academy. SDK facts: official SDK documentation, versions pinned above, verified 2026-12-21.*
