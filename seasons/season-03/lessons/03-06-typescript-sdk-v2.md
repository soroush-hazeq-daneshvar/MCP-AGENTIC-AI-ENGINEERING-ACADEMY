# Chapter 03-06 — The TypeScript SDK v2: Packages, Standard Schema, and the Python Comparison

```yaml
chapter_code: "03-06"
title: "The TypeScript SDK v2: Packages, Standard Schema, and the Python Comparison"
season: "Season 03 — Professional MCP Server Engineering"
estimated_time: "5–6 hours"
prerequisites:
  - "Chapters 03-01..03-05 (the Python SDK, end to end)"
  - "Season 02: 02-04 (lifecycle), 02-11 (transports), 02-12 (versioning/interop — the era rules this chapter maps)"
sdk_versions:
  typescript_server_client: "@modelcontextprotocol/server / @modelcontextprotocol/client 2.6.0 (npm)"
  zod: "v4 (import * as z from 'zod/v4')"
  runtimes: "Node.js 20+, Bun, Deno"
  v1_legacy: "@modelcontextprotocol/sdk (v1.x) — bug fixes and security updates until at least 2027-01-27"
spec_revision: "2026-07-28 implemented; serving/speaking it is an explicit opt-in per ts/docs_migration_support-2026-07-28.md"
exercise_file: "exercises/exercise-03-06.md"
quiz_file: "assessments/season-03/quizzes/quiz-03-06.md"
doc_verification_date: "2026-12-21 (official SDK doc trees, downloaded from modelcontextprotocol/typescript-sdk@main)"
```

## 1. Chapter Introduction

You now know one official SDK deeply. This chapter gives you the second, and the reason a senior engineer wants both: **MCP servers are deployed wherever the infrastructure is, and infrastructure is polyglot.** The same protocol you hand-built in Season 02 and generated with Python in 03-01..03-05 has a first-class TypeScript implementation — `@modelcontextprotocol/server` and `@modelcontextprotocol/client` 2.6.0 — that "runs on **Node.js**, **Bun**, and **Deno**" (`ts/README.md`), ships split packages instead of one, and swaps Pydantic's type-hint-derived schemas for **Standard Schema** — the vendor-neutral schema interface that lets you bring Zod v4, Valibot, or ArkType.

Two architectural differences demand your Season 02 eyes immediately. First, **the package split**: v2 is nine packages where v1 was one (`@modelcontextprotocol/sdk`, which "lives on … [the] `v1.x` branch and continues to receive bug fixes and security updates for at least six months after the v2 release (2026-07-27)" — README; i.e., until at least **2027-01-27**). The root entry of every package is runtime-neutral; anything that spawns processes hides behind a `./stdio` subpath. Second — and this is the trap for anyone coming from the Python chapters — **nothing in v2 puts a 2026-07-28 byte on the wire by default**: "a hand-constructed `Client` / `Server` / `McpServer` keeps speaking the 2025-era protocol it was written for. Serving or speaking 2026-07-28 is always an explicit opt-in via one of the entries below" (`ts/docs_migration_support-2026-07-28.md`). The Python SDK serves both eras automatically (lesson 03-01); the TS SDK makes modern-era serving a *choice* — `createMcpHandler` over HTTP, `serveStdio` for stdio, `versionNegotiation` on the client.

The chapter closes the season's arc with the deliverable you should be able to produce cold: **the same tool implemented in both languages**, and a side-by-side that decides which SDK wins for which deployment.

**Sources used in this chapter** (local corpus, verified 2026-12-21): `ts/README.md`, `ts/docs_get-started_first-server.md`, `ts/docs_get-started_first-client.md`, `ts/docs_get-started_packages.md`, `ts/docs_advanced_schema-libraries.md`, `ts/docs_migration_support-2026-07-28.md`, `ts/docs_clients_connect.md`, `ts/docs_clients_calling.md`, `ts/docs_index.md`.

## 2. Learning Objectives

By the end of this chapter you will be able to:

1. **Install and structure** a v2 project: `@modelcontextprotocol/server` + `zod` + `tsx`, `type=module` (the SDK ships ES modules only), Node 20+/Bun/Deno.
2. **Register tools** with `McpServer` + `registerTool(name, {description, inputSchema: z.object({...})}, handler)`, and explain the Standard Schema rule: "From that one schema the SDK derives the JSON Schema the model sees, validates arguments before your handler runs, and infers the handler's argument types" (first-server).
3. **Serve over stdio and HTTP**: `serveStdio(factory)` (connection-pinned, era-selected) and `StdioServerTransport` (2025-era only), plus `createMcpHandler` with the four middleware packages (`@modelcontextprotocol/node`, `/express`, `/fastify`, `/hono`).
4. **Build a client** with `@modelcontextprotocol/client`: `Client` + transport + `connect()`, the list/call verbs, `isError` discipline, `structuredContent` narrowing, and era negotiation via `versionNegotiation`.
5. **Map the 2026-07-28 opt-ins** to the wire facts from Season 02: `server/discover` probe and fallback semantics, per-request `_meta` envelope (auto-attached once modern is negotiated), `subscriptions/listen`, request-cancellation-by-stream-close, `Mcp-Param-*` headers (SEP-2243), and the hidden wire-only members (`resultType`, envelope keys, `requestState`).
6. **Choose between the Python and TypeScript SDKs** on typing systems, ergonomics, deployment, and ecosystem — and implement the same tool in both to keep the comparison honest.

## 3. Prerequisites

- **Chapters 03-01..03-05** — this chapter constantly contrasts TS with the Python surface you now own.
- **Season 02 lessons 02-04, 02-11, 02-12** — the era rules, transports, and interop contract that the TS opt-ins implement.
- **Software**: Node.js 20+ (or Bun, or Deno), `npm`, the v2 SDK packages pinned to **2.6.0**, Zod v4, `tsx` for running TypeScript directly. Hardware: 8–16 GB. No paid APIs.

## 4. Theory: Detailed Explanation

### 4.1 Nine packages, two that matter

"The SDK is published as nine npm packages. Most projects install exactly one of them" (packages doc):

- **`@modelcontextprotocol/server`** — build servers (tools/resources/prompts, Streamable HTTP, stdio, auth helpers).
- **`@modelcontextprotocol/client`** — build clients.
- **Middleware adapters** — `@modelcontextprotocol/node` (Node `http` `IncomingMessage`/`ServerResponse`), `/express`, `/fastify`, `/hono`: "intentionally thin adapters … should not introduce new MCP functionality or business logic."
- **`@modelcontextprotocol/core`** — "the raw Zod wire schemas," for gateways/proxies validating raw JSON-RPC; `server` and `client` resolve their shared schema graph from it at runtime.
- **`@modelcontextprotocol/server-legacy`** and **`/codemod`** — v1 migration surfaces; "Neither belongs in a new project."
- (`core-internal` is private, bundled at build time.)

Two import-path rules from the packages doc: root entries are **runtime-neutral** ("its module graph never reaches `node:child_process`" — browsers and Workers can bundle it), and process-spawning code lives behind the **`./stdio` subpath** (`StdioServerTransport`/`serveStdio` on the server side, `StdioClientTransport` on the client's). Coming from v1's deep file paths (`@modelcontextprotocol/sdk/server/mcp.js`): "The v2 packages declare an `exports` map, so only the subpaths each package names resolve — the codemod rewrites the imports for you."

### 4.2 Standard Schema and Zod v4

"Tool and prompt schemas use [Standard Schema](https://standardschema.dev/) — bring Zod v4, Valibot, ArkType, or any compatible library" (README). Concretely (schema-libraries doc):

- **Zod v4** and **ArkType** work as-is: `inputSchema: z.object({ state: z.string().length(2) })` or `inputSchema: type({ name: 'string' })`.
- **Valibot** "does not expose JSON Schema conversion on the schema itself — wrap it with `toStandardJsonSchema` from `@valibot/to-json-schema`."
- **Plain JSON Schema you already have**: `fromJsonSchema` (exported from the server package) wraps a document, with a generic parameter to type the handler's arguments.
- The **raw-shape overload is deprecated**: `inputSchema: { name: z.string() }` (a bare object of schemas) is out; pass a schema object.

`outputSchema` and a prompt's `argsSchema` follow the same rule, and "The SDK validates `structuredContent` against the [output schema] before the result leaves your server" — the outbound guard from lesson 03-05, present here too. The server's JSON Schema validator (for `fromJsonSchema` and elicitation forms) is runtime-selected: "AJV on Node.js, `@cfworker/json-schema` on workerd and in browsers," with `validators/ajv` and `validators/cf-worker` subpaths to pin either.

### 4.3 The server: `registerTool` and `McpServer`

The canonical shape (README, first-server):

```typescript
import { McpServer } from '@modelcontextprotocol/server';
import { StdioServerTransport } from '@modelcontextprotocol/server/stdio';
import * as z from 'zod/v4';

const server = new McpServer({ name: 'greeting-server', version: '1.0.0' });

server.registerTool(
    'greet',
    {
        description: 'Greet someone by name',
        inputSchema: z.object({ name: z.string() })
    },
    async ({ name }) => ({
        content: [{ type: 'text', text: `Hello, ${name}!` }]
    })
);
```

"`registerTool` takes a name, a config, and an async handler. `inputSchema` is a Zod schema — the only schema you write. From that one schema the SDK derives the JSON Schema the model sees, validates arguments before your handler runs, and infers the handler's argument types" (first-server). The handler returns **content**, a list of typed blocks; "`isError: true` marks a failed result the model can read and react to" — the isError channel from Season 02, and the same division as the Python `ToolError`. A schema violation "is an ordinary `isError: true` result, so a model reads the message and retries with arguments that fit" (first-client) — self-correcting agents, Zod edition. Resources register similarly: `server.registerResource('about', 'weather://about', { title, mimeType }, async uri => ({ contents: [...] }))` (first-client).

### 4.4 Serving: stdio, HTTP, and the era opt-ins

**stdio, the era-aware way**: `serveStdio(() => buildServer())` from `@modelcontextprotocol/server/stdio` — "the opening exchange selects the connection's era, and one factory instance is pinned per connection" (migration doc). It replaces v1's `await server.connect(new StdioServerTransport())`, which still exists but "serves only the 2025-era protocol — upgrading the SDK changes nothing about what it puts on the wire." Pass `{ legacy: 'reject' }` to refuse 2025-era openings. The stdout rule is identical to Python's: "stdout is the protocol channel. Log with `console.error` — one `console.log` corrupts the JSON-RPC stream" (first-server).

**HTTP**: `createMcpHandler(factory)` from `@modelcontextprotocol/server` "is the v2 HTTP entry that serves 2026-07-28 per request — and, by default (`legacy: 'stateless'`), also serves 2025-era traffic per request through the established stateless idiom. One factory, one endpoint, both eras" (migration doc). It is web-standards-only (`{ fetch, close, notify, bus }`); on Node frameworks wrap once with `toNodeHandler(handler)` from `@modelcontextprotocol/node`; the express/fastify/hono adapters are thin layers over the same handler. `legacy: 'reject'` plus `isLegacyRequest(request)` routes an existing sessionful v1 deployment in front of the modern entry.

**The per-request era machinery**, exactly as you learned in Season 02, is internal here: "The wire layer is split into per-revision codecs … Methods deleted by a protocol revision are **physically absent** from that era's registry" — an inbound `ping` on a 2026-era connection gets `-32601` even if a handler is registered. The reserved `_meta` envelope keys are lifted before handlers run (`ctx.mcpReq.envelope`), `resultType` "is gone from every public result type … The wire schemas keep parsing it, and the protocol layer consumes it before results reach your code," and `inputResponses`/`requestState` are lifted to `ctx.mcpReq` accessors — the wire-only members are deliberately invisible to application code.

### 4.5 The client package

From `ts/docs_clients_connect.md` and `ts/docs_clients_calling.md`:

- `new Client({ name, version })` + a transport + `await client.connect(transport)`. `StreamableHTTPClientTransport(new URL('http://localhost:3000/mcp'))` for remote; `StdioClientTransport` (from `@modelcontextprotocol/client/stdio`) spawns a local server — "Never start [it] yourself — `connect()` does"; `close()` shuts it down in order: close stdin, `SIGTERM`, `SIGKILL`. `SSEClientTransport` is the fallback for SSE-only servers; `InMemoryTransport.createLinkedPair()` links a `Client` and an `McpServer` in one process for tests.
- "`connect()` runs the `initialize` handshake and resolves once it completes" — by default. **Era opt-in is `ClientOptions.versionNegotiation`**: absent or `'legacy'` = today's behavior, no probe; `{ mode: 'auto' }` = probe `server/discover`, fall back to the 2025 handshake (with careful failure semantics: a `401`/`403` "is never era evidence," a `5xx` rejects, a stdio probe timeout falls back, an HTTP one rejects); `{ mode: { pin: '2026-07-28' } }` = modern only. `client.getProtocolEra()` returns `'modern' | 'legacy'`; `getDiscoverResult()` is "present, it is the modern-era `DiscoverResult` — persistable with `JSON.stringify` and usable on a later connect as `prior: { kind: 'modern', discover }` to skip the probe" (connect doc). Once modern is negotiated, "the client auto-attaches the [envelope] to every outgoing request and notification" (migration doc) — your Season 02 `_meta` injection, automated.
- The verbs: `listTools()` (the SDK "walk[s] every page … returns one aggregated list"; `listMaxPages` default 64 caps the walk), `callTool({ name, arguments })` — "A failed tool call is still a result: check `isError` … Only protocol-level failures — unknown tool, timeout — throw." `structuredContent` is typed `unknown` — "check that it is present and narrow it before use"; when an earlier `listTools()` gave the client the `outputSchema`, `callTool` validates against it. `readResource({ uri })`, `getPrompt({ name, arguments })`, `complete({ ref, argument })`, `ping` ("a 2025-era method"), and per-request options: `onprogress`, `resetTimeoutOnProgress`, `maxTotalTimeout`.
- Cancellation on a 2026 Streamable HTTP connection: "aborting an in-flight client request (`signal` / timeout) closes that request's SSE response stream — the spec cancellation signal — instead of POSTing `notifications/cancelled`. Nothing to change in calling code" (migration doc).

### 4.6 2026-07-28 features you already know from Season 02

The migration doc maps each to the SDK surface — all of it opt-in, all of it the wire you implemented:

- **Multi-round-trip requests**: servers "obtain client input … **in-band** by returning `inputRequired(...)` from a `tools/call` … handler; the client retries the original call with the responses." The client auto-fulfils via the same handlers registered for `elicitation/create` etc. (default 10 rounds), and a **legacy shim** serves the same `inputRequired` code to 2025-era connections by issuing real server→client requests — "Handlers are **written** once."
- **`subscriptions/listen`**: "the serving entries handle `subscriptions/listen` themselves. `createMcpHandler` returns `.notify.{toolsChanged, promptsChanged, resourcesChanged, resourceUpdated(uri)}` … On stdio, `serveStdio` routes the pinned instance's existing `send*ListChanged()` calls onto the active subscriptions automatically." Client side, `ClientOptions.listChanged` auto-opens a stream whose filter is the intersection of configured options and advertised capabilities.
- **`Mcp-Param-*` and standard headers (SEP-2243)**: `Client.callTool()` mirrors `x-mcp-header`-annotated arguments into `Mcp-Param-{Name}` headers; the handler "rejects a `tools/call` whose `Mcp-Param-*` headers are missing for a present body value, malformed, or disagree with the body — `400 Bad Request` with JSON-RPC `-32020`" — requests "routable without parsing bodies," the gateway story from Season 02.
- **`requestState`**: the session-replacement — "an opaque string the server returns with `inputRequired(...)` and the client echoes byte-for-byte on the retry," read via `ctx.mcpReq.requestState<T>()`, "untrusted input — integrity-protect it (HMAC / AEAD …)" with `createRequestStateCodec({ key, ttlSeconds?, bind? })`.
- **Cache hints**: "The 2026-07-28 revision requires `ttlMs` and `cacheScope` on the cacheable results … defaulting to `ttlMs: 0` and `cacheScope: 'private'`" — set via `ServerOptions.cacheHints`.
- **Per-request log level**: `ctx.mcpReq.log()` reads the `io.modelcontextprotocol/logLevel` `_meta` key; "When the key is **absent** the server emits no `notifications/message` for that request — absence is opt-out."

### 4.7 Python vs TypeScript: the side-by-side

| Axis | Python SDK 2.4.0 | TypeScript SDK 2.6.0 |
|---|---|---|
| Install | `uv add "mcp[cli]"` (one dist, `cli` extra) | `npm install @modelcontextprotocol/server` (+ `/client`; nine packages total) |
| Schema system | Pydantic v2 from type hints — the signature *is* the schema | Standard Schema: Zod v4 / ArkType as-is, Valibot via wrapper, `fromJsonSchema` for raw docs |
| Tool registration | `@mcp.tool()` on a function (name/docstring/hints derived) | `registerTool(name, {description, inputSchema}, handler)` — explicit config object |
| Output schema | Return annotation → `output_schema`, both channels filled | `outputSchema` in config; handler returns `{content, structuredContent}` explicitly |
| Default era behavior | **Both eras automatically** — routing on `MCP-Protocol-Version` per request | **2025-era by default**; 2026-07-28 is an opt-in entry (`createMcpHandler`, `serveStdio`, `versionNegotiation`) |
| stdio entry | `mcp.run()` (default transport) | `serveStdio(factory)` (era-aware) or `server.connect(new StdioServerTransport())` (2025-only) |
| HTTP entry | `run(transport="streamable-http")` → Starlette/uvicorn | `createMcpHandler(factory)` (web-standard) + `toNodeHandler` / express / fastify / hono adapters |
| In-process testing | `Client(mcp)` — era-neutral, no framing | `InMemoryTransport.createLinkedPair()` (2025-era only); 2026 tests drive `createMcpHandler`'s `fetch` directly |
| Client surface | `async with Client(url)`; `call_tool(name, args)`; `mode=` | `new Client({name, version})` + transport + `connect()`; `callTool({name, arguments})`; `versionNegotiation` |
| Errors in tools | `ToolError` (readable) / `MCPError` (protocol) / crash (sanitized) | `isError: true` result (readable) / thrown errors (protocol-level, throw out of `callTool`) |
| Logging | stdlib `logging` to stderr; `log_level=` constructor arg | `console.error` (stdout is the wire); `ctx.mcpReq.log()` honors per-request `logLevel` `_meta` |
| Runtimes | CPython ≥ 3.11 | Node 20+, Bun, Deno; root entries runtime-neutral (browsers/Workers) |
| Dev tooling | `mcp` CLI (`dev`/`run`/`install`), Inspector via `mcp dev` | `tsx` (ES modules only), Inspector via `npx @modelcontextprotocol/inspector` |
| Ecosystem neighbors | FastAPI/Pydantic shops; data/ML toolchains | Web-platform shops; edge runtimes; existing Express/Hono/Fastify services |

**When Python wins**: data and ML toolchains (Pydantic models already exist as domain types), operator tooling where the `mcp` CLI and `mcp install` matter, teams whose whole stack is Python. **When TypeScript wins**: servers embedded in existing web apps (the express/hono/fastify adapters are the killer feature), edge/worker deployments (runtime-neutral root entries, the cf-worker validator), browser-adjacent clients, and any shop where "the SDK is a dependency of the frontend platform" is already true. **Both are first-class** — the protocol is the contract, and your Season 02 wire knowledge transfers to either unchanged.

## 5. Fundamental Concepts

- **Standard Schema** as the schema boundary: the SDK accepts any library that exposes the interface, then derives JSON Schema, validates, and infers types from it.
- **Split packages with runtime-neutral roots**: process-spawning code hides behind `./stdio`; HTTP adapters are opt-in thin layers over one web-standard handler.
- **Era serving is an entry-point choice** (`createMcpHandler`/`serveStdio`/`versionNegotiation`), not a server-wide fact — the inverse of the Python default.
- **Wire-only members stay wire-only**: `resultType`, the envelope keys, `requestState` are lifted/consumed before application code — the abstraction boundary is deliberate and documented.
- **The client verbs mirror the protocol verbs** one-to-one (`listTools`/`callTool`/`readResource`/`getPrompt`/`complete`), with `isError` as the tool-failure channel and throws reserved for protocol-level failures.
- **The v1 → v2 boundary is dated**: v1 support until at least 2027-01-27; new projects start on the split packages.

## 6. Technical Architecture

```text
TypeScript SDK v2 package graph (ts/docs_get-started_packages.md):

  @modelcontextprotocol/server ──┬── root entry: McpServer, createMcpHandler, fromJsonSchema
                                 ├── ./stdio: serveStdio, StdioServerTransport  (Node-only)
                                 └── ./validators/ajv | ./validators/cf-worker
  @modelcontextprotocol/client ──┬── root entry: Client, StreamableHTTPClientTransport, SSEClientTransport
                                 └── ./stdio: StdioClientTransport             (Node-only)
  @modelcontextprotocol/{node,express,fastify,hono}  ── thin adapters over createMcpHandler
  @modelcontextprotocol/core ── raw Zod wire schemas (gateways, proxies)
  @modelcontextprotocol/{server-legacy,codemod} ── v1 migration only

Serving topologies:

  stdio:   host ──spawns──► serveStdio(factory) ── era selected at the opening exchange
  HTTP:    browser/worker ──► handler.fetch(Request)          (web-standard)
           Node app        ──► toNodeHandler(handler)        (@modelcontextprotocol/node)
           express/hono/fastify app ──► adapter               (one line each)
```

Mapping to the wire (the rows you can now write for both languages): `registerTool` → `tools/list` + `tools/call` with a Zod-derived `inputSchema`; `registerResource` → `resources/list` + `resources/read`; `serveStdio`/`createMcpHandler` → the stdio/Streamable-HTTP framings from lesson 02-11; `versionNegotiation: {mode: 'auto'}` → the `server/discover` probe + `initialize` fallback from lesson 02-04; `.notify.*` → the `subscriptions/listen` frames from lesson 02-10.

## 7. Internal Execution Details

1. **Registration.** `registerTool` compiles the Standard Schema into the JSON Schema the model sees and keeps the schema object for argument validation; handler argument types are inferred from the same schema — one source of truth, in both directions.
2. **Call path.** `callTool` → the SDK validates arguments against the schema **before** the handler runs (a violation becomes an `isError: true` result with the schema library's own message — ArkType's or Zod's, verbatim); the handler's `{content, structuredContent?}` return is checked against `outputSchema` before the result leaves; `resultType` is stamped/consumed at the protocol layer, never exposed.
3. **Era codecs.** The negotiated version selects a per-revision codec; era-mismatched spec methods are refused before the transport (`SdkError(MethodNotSupportedByProtocolVersion)`), and methods deleted by a revision are physically absent from that era's registry (an inbound `ping` on 2026 gets `-32601`).
4. **Envelope handling.** On inbound requests the reserved `io.modelcontextprotocol/*` `_meta` keys are lifted to `ctx.mcpReq.envelope`; once a client negotiates modern, it auto-attaches the envelope to every outgoing request and notification — including the probe itself, so "saw an envelope" is not proof of a negotiated modern era.
5. **stdio era selection.** `serveStdio(factory)` runs the opening exchange, pins one factory instance per connection, and routes the instance's `send*ListChanged()` calls onto active subscriptions; `getClientCapabilities()`/`getClientVersion()` return `undefined` on 2026-pinned connections (no `initialize` ever ran — identity lives per-request in `ctx.mcpReq.envelope`).
6. **Client cancellation.** 2026 Streamable HTTP: abort closes the request's SSE stream (the spec signal); 2025-era and stdio still POST `notifications/cancelled`.

## 8. Diagrams

```text
the same tool, both SDKs (§9.3 implements it):

        Python (mcp 2.4.0)                    TypeScript (@modelcontextprotocol/server 2.6.0)
  ┌─────────────────────────────┐      ┌───────────────────────────────────────────┐
  │ @mcp.tool()                 │      │ server.registerTool(                      │
  │ def deploy_check(           │      │   'deploy-check',                         │
  │   env: str, dry: bool=True, │      │   { description: '...',                   │
  │ ) -> CheckReport: ...       │      │     inputSchema: z.object({               │
  │                             │      │       env: z.string(),                    │
  │ schema ← type hints         │      │       dry: z.boolean().default(true) }),   │
  │ output ← return annotation  │      │     outputSchema: z.object({...}) },       │
  │                             │      │   async ({ env, dry }) => ({...})          │
  └─────────────────────────────┘      └───────────────────────────────────────────┘
        both emit on the wire:  tools/list (Tool + inputSchema [+ outputSchema])
                                tools/call  (validated args → result + resultType)
```

## 9. Code Examples

### 9.1 A complete stdio server (Node 20+, ES modules)

```sh
mkdir fleet && cd fleet
npm init -y
npm pkg set type=module
npm install @modelcontextprotocol/server zod tsx
mkdir src
```

```typescript
// src/index.ts — @modelcontextprotocol/server 2.6.0, Zod v4, Node 20+
import { McpServer } from '@modelcontextprotocol/server';
import { serveStdio } from '@modelcontextprotocol/server/stdio';
import * as z from 'zod/v4';

function createServer(): McpServer {
    const server = new McpServer({ name: 'fleet', version: '1.0.0' });

    server.registerTool(
        'deploy-check',
        {
            description: 'Preflight a deployment to an environment',
            inputSchema: z.object({
                env: z.enum(['staging', 'prod', 'dr']).describe('Target environment'),
                dryRun: z.boolean().default(true).describe('Validate only; change nothing'),
            }),
            outputSchema: z.object({
                env: z.string(),
                ok: z.boolean(),
                failedChecks: z.array(z.string()),
            }),
        },
        async ({ env, dryRun }) => {
            const failed = await runChecks(env); // pseudo: your infra checks
            const output = { env, ok: failed.length === 0, failedChecks: failed };
            return {
                content: [{ type: 'text', text: JSON.stringify(output) }],
                structuredContent: output,
            };
        }
    );

    server.registerResource(
        'environments',
        'fleet://environments',
        { title: 'Known environments', mimeType: 'application/json' },
        async () => ({
            contents: [
                { uri: 'fleet://environments', text: JSON.stringify(['staging', 'prod', 'dr']) },
            ],
        })
    );

    return server;
}

// serveStdio owns the transport: reads stdin, writes stdout, pins one
// server instance per connection; the opening exchange selects the era.
void serveStdio(createServer);
console.error('fleet MCP server running on stdio'); // stderr: stdout is the wire
```

Run it and inspect it: `npx tsx src/index.ts` (it waits on stdin), or `npx @modelcontextprotocol/inspector npx tsx src/index.ts` (first-server doc). Call `deploy-check` with `{ env: 'production' }` and watch the Zod enum reject it *before* the handler — "an ordinary `isError: true` result, so a model reads the message and retries."

### 9.2 The client: connect, negotiate the era, call

```typescript
// src/client.ts — @modelcontextprotocol/client 2.6.0
import { Client, StreamableHTTPClientTransport } from '@modelcontextprotocol/client';

const client = new Client(
    { name: 'ops-console', version: '1.0.0' },
    // Opt into the modern era: probe server/discover, fall back to the
    // 2025 initialize handshake if the server is older (connect doc).
    { versionNegotiation: { mode: 'auto' } }
);

const transport = new StreamableHTTPClientTransport(new URL('http://localhost:3000/mcp'));

await client.connect(transport);

console.log(client.getProtocolEra());        // 'modern' | 'legacy'
console.log(client.getServerCapabilities()); // gates every verb below
console.log(client.getInstructions());       // server guidance → system prompt

const { tools } = await client.listTools();
console.log(tools.map((t) => t.name));

const result = await client.callTool({
    name: 'deploy-check',
    arguments: { env: 'staging', dryRun: true },
});

if (!result.isError) {
    const out: unknown = result.structuredContent;
    if (typeof out === 'object' && out !== null && 'ok' in out) {
        console.log('preflight ok:', (out as { ok: boolean }).ok);
    }
} else {
    for (const block of result.content) {
        if (block.type === 'text') console.error('tool failed:', block.text);
    }
}

await transport.terminateSession();
await client.close();
```

The `structuredContent` discipline is the docs' own: "It is typed `unknown` — check that it is present and narrow it before use" (calling doc).

### 9.3 The same tool in both languages

The Python twin of 9.1's `deploy-check`, for the side-by-side file:

```python
# fleet_py/server.py — mcp 2.4.0, Python 3.12
from typing import Annotated, Literal

from pydantic import BaseModel, Field

from mcp.server import MCPServer

mcp = MCPServer("fleet", instructions="Run deploy-check before every deploy.")


class CheckReport(BaseModel):
    """Preflight result."""
    env: str
    ok: bool
    failed_checks: list[str] = Field(description="Names of failed checks.")


@mcp.tool()
async def deploy_check(
    env: Literal["staging", "prod", "dr"],
    dry_run: Annotated[bool, Field(description="Validate only; change nothing.")] = True,
) -> CheckReport:
    """Preflight a deployment to an environment."""
    failed = await run_checks(env)
    return CheckReport(env=env, ok=not failed, failed_checks=failed)


async def run_checks(env: str) -> list[str]:
    return []
```

Wire-identical output: same `tools/list` shape (enum, optional boolean with default), same two-channel result, same validation-before-handler. The differences are all authoring-side: Python derives everything from the signature; TypeScript declares a config object and returns `structuredContent` explicitly; Python's era behavior is automatic, TypeScript's is the `serveStdio`/`versionNegotiation` opt-in.

### 9.4 HTTP serving with the Node adapter

```typescript
// src/http.ts — one handler, both eras, behind plain Node http
import * as http from 'node:http';

import { createMcpHandler } from '@modelcontextprotocol/server';
import { toNodeHandler } from '@modelcontextprotocol/node';

import { createServer } from './index.js';

// createMcpHandler serves 2026-07-28 per request and (default legacy: 'stateless')
// 2025-era traffic too — one factory, one endpoint, both eras (migration doc).
const handler = createMcpHandler(createServer);

const server = http.createServer((req, res) => toNodeHandler(handler)(req, res));
server.listen(3000);
```

For Express, Fastify, or Hono the adapter packages are one-line integrations of the same handler (`npm install @modelcontextprotocol/express express`, and so on) — "thin layers over `createMcpHandler`" (packages doc).

## 10. Practical Engineering Scenarios

- **A server inside an existing Express app.** The team already runs Express; `@modelcontextprotocol/express` mounts the MCP handler next to existing routes with no new process — the deployment story Python's ASGI mounting mirrors (lesson 03-01's `run/asgi` reference).
- **Edge-deployed MCP gateway.** The runtime-neutral root entries plus the cf-worker validator let the *client* run in a Worker; `@modelcontextprotocol/core`'s raw Zod schemas validate relayed JSON-RPC in a proxy — the gateway role from Season 02, now with official schemas.
- **A CLI tool that is also an MCP server.** `serveStdio` behind a subcommand: the same binary a human runs by hand, a host drives over stdio. The first-server tutorial's weather server is exactly this shape.
- **Mixed-language fleets.** The incident toolchain is Python (data team), the deploy toolchain is TypeScript (platform team) — one protocol, two SDKs, one shared wire contract your Season 02 transcripts can verify interop against.
- **Migrating a v1 deployment before 2027-01-27.** The codemod rewrites imports; `server-legacy` keeps the old SSE transport alive while pieces move; the era matrix in the migration doc's appendix is the runbook.

## 11. Common Mistakes

1. **Expecting 2026-07-28 by default.** A hand-constructed `McpServer` + `server.connect(new StdioServerTransport())` speaks 2025-era only; you must serve through `serveStdio` / `createMcpHandler` and negotiate with `versionNegotiation` (migration doc).
2. **`console.log` in a stdio server.** "One `console.log` corrupts the JSON-RPC stream" (first-server). `console.error`, always.
3. **Forgetting `type=module`.** The SDK "ships ES modules only"; CommonJS projects fail at import (first-server).
4. **The deprecated raw-shape schema.** `inputSchema: { name: z.string() }` is out; pass `z.object({...})` (schema-libraries). Valibot needs `toStandardJsonSchema`; forgetting it fails the Standard-Schema contract.
5. **Importing stdio code from the root entry.** `StdioClientTransport`/`serveStdio` live behind `./stdio`; the root entries are runtime-neutral by design (packages doc).
6. **Trusting `structuredContent` without narrowing.** It is `unknown` at the type level; "check that it is present and narrow it before use" (calling doc).
7. **Treating a thrown `callTool` as a tool failure.** Only protocol-level failures throw; a failed tool is a *result* with `isError: true` — inverting the two channels breaks your error handling (calling doc).
8. **Building new code on v1.** `@modelcontextprotocol/sdk` is the legacy line (support until at least 2027-01-27); new projects install the split packages, and libraries keep upper bounds until they migrate.

## 12. Security Implications

- **`requestState` is untrusted input.** It "round-trips through the client and is therefore **untrusted** — integrity-protect it (HMAC / AEAD over the payload, bound to principal, originating method/parameters, and an expiry) and reject failed verification on re-entry" (migration doc). `createRequestStateCodec` is "signed, not encrypted — the client can base64url-decode the payload."
- **`serverInfo`/`clientInfo` are self-reported** — "intended for display, logging, and debugging — do not use them for behavior or security decisions" (migration doc). Same rule as the Python chapters.
- **Header validation is a boundary, not a feature.** `createMcpHandler` rejects `Mcp-Param-*`/standard-header mismatches with `400` + `-32020`; don't bypass it by parsing bodies ahead of the handler — the whole point is body-free routing for gateways and rate limiters.
- **Auth is SDK-level opt-in, not era-gated**: RFC 9207 `iss` validation, credential isolation, scope step-up "apply on every era once enabled" (migration doc). Enable them; era negotiation is not an authorization decision — "auth status never selects an era."
- **stdout discipline** is wire integrity here exactly as in Python: a stray `console.log` is protocol corruption.

## 13. Performance Considerations

- **Probe policy costs one round trip under `mode: 'auto'`** (plus careful failure semantics); gateways making many short connections should use `prior: { kind: 'modern', discover }` with a cached `DiscoverResult` — "skip the probe entirely" (migration doc).
- **List pagination is aggregated by default** with `listMaxPages` (64) as a runaway guard; explicit-`cursor` calls are never capped (calling doc).
- **The era codec is selected once per connection** (connection state), not per message — no per-request dispatch overhead; era-mismatched methods fail at the type/method-map level before the wire.
- **Runtime selection matters**: Bun and Deno are supported first-class runtimes; the cf-worker validator is the lighter JSON Schema validator, "AJV on Node.js" the fuller one — pin via the validators subpaths when bundle size or startup matters.
- **`resetTimeoutOnProgress` + `maxTotalTimeout`** keep long calls alive without unbounded waits — the progress/timeout contract from Season 02 lesson 02-10, as request options.

## 14. Engineering Trade-offs

- **Explicit config vs derived metadata.** TypeScript's `registerTool` config object is more verbose than Python's decorator derivation but makes the wire surface reviewable in one place — no surprises from a signature's defaults or aliases. Choose by team culture: review-driven shops often prefer the explicit form.
- **Era opt-in vs era-automatic.** The TS default (2025-era unless you opt in) is safer for compatibility and byte-stable transcripts ("the probe round trip changes recorded transcripts/raw logs" — why CLI/debugging tools should keep the default); the Python default (both eras always) is safer for reach. Know which default you are standing on before you blame the SDK.
- **Zod v4 vs Valibot vs ArkType vs `fromJsonSchema`.** Zod v4 is the documented default and the most examples; ArkType is "as-is" too; Valibot needs the wrapper; `fromJsonSchema` reuses schemas you already publish. The Standard Schema interface makes them interchangeable — pick by existing dependency, not by fashion.
- **Adapter vs bare handler.** The four middleware packages are one-line mounts for existing apps; the bare `createMcpHandler` fetch interface is the portable target for Workers and custom hosts. Fewer moving parts with the bare handler; less glue with the adapter.
- **In-process testing shapes.** Python's `Client(mcp)` is era-neutral and framing-free; TS's `InMemoryTransport.createLinkedPair()` is 2025-era only, so 2026-era tests drive `createMcpHandler`'s `fetch` — more setup, but it exercises the real HTTP path in-process (migration doc).

## 15. Official References

Verified 2026-12-21. Convention: the documentation site (`ts.sdk.modelcontextprotocol.io`, with v2 docs under `/v2/`) is built from the `modelcontextprotocol/typescript-sdk` repository's `docs/` tree; each page below was checked against the local copy of that tree (file names in parentheses), downloaded from the repo's `main` branch on the verification date. Where the site and repo could disagree, the repo is the source of truth.

- TypeScript SDK README (v2, packages, installation): https://github.com/modelcontextprotocol/typescript-sdk (`ts/README.md`)
- v2 documentation site: https://ts.sdk.modelcontextprotocol.io/v2/ (`ts/docs_index.md`)
- Build your first server: https://ts.sdk.modelcontextprotocol.io/v2/get-started/first-server (`ts/docs_get-started_first-server.md`)
- Build your first client: https://ts.sdk.modelcontextprotocol.io/v2/get-started/first-client (`ts/docs_get-started_first-client.md`)
- Packages and subpath exports: https://ts.sdk.modelcontextprotocol.io/v2/get-started/packages (`ts/docs_get-started_packages.md`)
- Schema libraries: https://ts.sdk.modelcontextprotocol.io/v2/advanced/schema-libraries (`ts/docs_advanced_schema-libraries.md`)
- Supporting protocol revision 2026-07-28: https://ts.sdk.modelcontextprotocol.io/v2/migration/support-2026-07-28 (`ts/docs_migration_support-2026-07-28.md`)
- Connect to a server: https://ts.sdk.modelcontextprotocol.io/v2/clients/connect (`ts/docs_clients_connect.md`)
- Call tools, read resources, get prompts: https://ts.sdk.modelcontextprotocol.io/v2/clients/calling (`ts/docs_clients_calling.md`)
- v1 (legacy) docs and the `v1.x` branch: https://ts.sdk.modelcontextprotocol.io/ and https://github.com/modelcontextprotocol/typescript-sdk/tree/v1.x
- npm: https://www.npmjs.com/package/@modelcontextprotocol/server (2.6.0)
- Standard Schema: https://standardschema.dev/

## 16. Practical Exercises

Work `exercises/exercise-03-06.md` — the port of your Python fleet server to TypeScript, an era-negotiation drill with cached discovery, a debugging exercise on a corrupted stdio stream, and the season-closing design exercise: one service, two SDKs, one integration contract.

## 17. Knowledge Review

1. **Q: Which packages does a new v2 project install, and where does process-spawning code live?**
   **A:** `@modelcontextprotocol/server` (and/or `@modelcontextprotocol/client`) — the two starting points of the nine published packages. Root entries are runtime-neutral; `StdioServerTransport`/`serveStdio` and `StdioClientTransport` live behind the `./stdio` subpath, the explicit opt-in to a process runtime.
2. **Q: What does `inputSchema` accept, and what does the SDK do with it?**
   **A:** Any Standard Schema that can produce JSON Schema — Zod v4 and ArkType as-is, Valibot through `toStandardJsonSchema`, or a plain JSON Schema document via `fromJsonSchema`. From it the SDK derives the JSON Schema the model sees, validates arguments before the handler runs, and infers the handler's argument types.
3. **Q: How do you serve 2026-07-28 over stdio and over HTTP, and what does a plain `server.connect(new StdioServerTransport())` give you?**
   **A:** stdio: `serveStdio(factory)` — the opening exchange selects the connection's era. HTTP: `createMcpHandler(factory)`, which serves 2026-07-28 per request and 2025-era traffic statelessly by default. A plain `server.connect(new StdioServerTransport())` serves only the 2025-era protocol.
4. **Q: On the client, what does `versionNegotiation: { mode: 'auto' }` do that the default does not — and what never influences the era?**
   **A:** The default runs only the 2025 `initialize` handshake. `'auto'` probes `server/discover` and falls back to the handshake against a 2025-only server. Auth statuses (401/403) and 5xx failures are never era evidence — auth status never selects an era; the connection fails with typed errors instead.
5. **Q: Name three wire-only 2026-07-28 members the SDK hides from application code, and where each went.**
   **A:** `resultType` (consumed/stripped by the protocol layer — absent from every public result type), the reserved `_meta` envelope keys (`io.modelcontextprotocol/*`, lifted to `ctx.mcpReq.envelope` on requests), and the retry fields `inputResponses`/`requestState` (lifted to `ctx.mcpReq.inputResponses` / the `ctx.mcpReq.requestState()` accessor).

## 18. Chapter Examination

The graded assessment is `assessments/season-03/quizzes/quiz-03-06.md`: package topology, Standard Schema handling, era opt-ins and their wire consequences, the client verb set, and the Python-vs-TypeScript decision matrix.

That closes Season 03. You can now build production MCP servers in both official SDKs — and, because of Seasons 01–02, you can name the wire message behind every abstraction you used. Season 04 takes the stack to production: deployment, authorization, observability, and scale.
