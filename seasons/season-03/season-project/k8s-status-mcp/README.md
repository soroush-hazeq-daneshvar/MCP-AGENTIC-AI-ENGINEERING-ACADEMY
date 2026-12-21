# k8s-status-mcp — Chapter 03-06 lab & Season 03 fleet member: The TypeScript SDK v2

A simulated **Kubernetes status** MCP server — four read-only tools over a
deterministic in-memory cluster — built on the official **TypeScript SDK v2**
(`@modelcontextprotocol/server` **2.6.0**, verified 2026-12-21). This project
*is* the chapter 03-06 lab: read the code top to bottom and every SDK call
maps to a wire message you already wrote by hand in Season 02.

> **Prerequisite:** Seasons 01–02 complete. You hand-rolled a raw JSON-RPC
> dispatcher (`seasons/season-02/season-project/raw-mcp/`), so nothing here
> is magic: `registerTool` is a registry entry plus a dispatch arm, and the
> stdio transport is the newline-delimited JSON-RPC loop you wrote yourself.
> The season rule holds: *never trust an abstraction you cannot map to the
> wire.*

---

## 1. What this lab teaches

1. **The v2 split packages** — `@modelcontextprotocol/server` (build servers)
   vs `@modelcontextprotocol/client` (connect to them); the v1
   `@modelcontextprotocol/sdk` package is legacy, bugfix-only until
   ≥ 2027-01-27 (`ts/README.md`). Node-only code (the stdio transport) lives
   behind the `./stdio` **subpath export**, never the root entry
   (`ts/docs_get-started_packages.md`).
2. **Standard Schema / Zod v4** — `inputSchema` accepts any Standard Schema
   library (Zod v4, ArkType, Valibot-through-a-wrapper). From that one schema
   the SDK derives the JSON Schema the model sees in `tools/list`, **validates
   every `tools/call` before your handler runs**, and infers the handler's
   argument types (`ts/docs_advanced_schema-libraries.md`).
3. **`registerTool(name, config, handler)`** — the entire registration
   surface: name + description become the `tools/list` entry; the handler
   becomes the validated dispatch for `tools/call`. The config also carries
   `annotations` (the Season 02 `readOnlyHint` hints, now via the SDK's
   `ToolAnnotations` type).
4. **Tool results vs tool failures** — handlers return
   `{ content: [{ type: 'text', text }] }`; a failed-but-readable result is
   the same shape with `isError: true`. Only protocol-level failures (unknown
   tool, timeout) throw on the client (`ts/docs_clients_calling.md`).
5. **`StdioServerTransport`** — the documented wiring
   `await server.connect(new StdioServerTransport())` (`ts/README.md`), with
   the stderr-only logging rule that keeps stdout a clean JSON-RPC channel.
6. **Transport-free testing** — handlers are plain exported async functions,
   so the whole suite runs without a server, a transport, or a port.

## 2. Required packages (pinned at install time)

| Package | Version (verified 2026-12-21) | Why |
|---|---|---|
| `@modelcontextprotocol/server` | **2.6.0** (npm) | `McpServer`, `registerTool`, `StdioServerTransport` |
| `zod` | **^4.0.0** (imported as `zod/v4`) | input schemas — the Standard Schema provider |
| `typescript` | ^5.5.0 | strict compile to `dist/` |
| `@types/node` | ^22.0.0 | Node 22 typings (`node:test`, `node:assert`) |

Runtime: **Node.js 22+** (the SDK requires ≥ 20; the lab standardizes on 22).
Package manager: **npm** (this environment has no pnpm). Tests use the
built-in `node:test` + `node:assert` — no jest/vitest.

## 3. Setup and run

```bash
cd seasons/season-03/season-project/k8s-status-mcp
npm install
npm test        # build + run the full offline suite
npm run start   # build + serve on stdio (waits for a client on stdin)
```

`npm run start` prints its banner to **stderr** and then blocks, waiting for
JSON-RPC on stdin — that is correct stdio-server behavior (Season 02,
lesson 02-11). Point a client or the Inspector at it:

```bash
npx @modelcontextprotocol/inspector node dist/src/index.js
```

`dist/` and `node_modules/` are build outputs; nothing in this directory needs
a network connection at any point after `npm install`.

## 4. Project layout

| File | Role |
|---|---|
| `src/cluster.ts` | Zod-validated deterministic fixtures (3 deployments, 8 pods, 7 events, 3 nodes) + typed accessors `list_deployments`, `get_pods`, `get_events`, `get_node_pressure` |
| `src/tools.ts` | The four `registerTool` calls; exported input schemas and handlers |
| `src/index.ts` | `McpServer` + `StdioServerTransport` wiring; stderr-only logging |
| `tests/cluster.test.ts` | Fixture contracts + tool registration shape (names, Standard Schema markers, schema behavior) |
| `tests/tools.test.ts` | Direct handler calls — valid args, `isError` paths, Zod rejection funnel |

## 5. The four tools

| Tool | Input schema | Returns |
|---|---|---|
| `list_deployments` | `{}` | deployment table with replica readiness |
| `get_pod_status` | `{ deployment: string }` | pods of one deployment — the CrashLoopBackOff pod is visible; unknown name → `isError: true` listing valid names |
| `recent_events` | `{ type?: 'Normal' \| 'Warning', limit?: 1..100 }` | newest-first events (default limit 10); an empty filter result is a *success* |
| `node_pressure` | `{ node?: string }` | node pressure conditions; unknown node → `isError: true` |

## 6. Python ↔ TypeScript mapping (Season 03 framing)

You built the Python lab on `mcp` 2.4.0 (chapter 03-01). The same concepts,
different runtime:

| Concept | Python SDK 2.4.0 | TypeScript SDK 2.6.0 |
|---|---|---|
| Install | `uv add "mcp[cli]"` | `npm install @modelcontextprotocol/server zod` |
| Server object | `MCPServer("Name")` from `mcp.server` | `new McpServer({ name, version })` from `@modelcontextprotocol/server` |
| Register a tool | `@mcp.tool()` on a function | `server.registerTool(name, config, handler)` |
| Argument schema | type hints → pydantic → JSON Schema | `inputSchema: z.object({...})` (Standard Schema) → JSON Schema |
| Tool description | the docstring | `description` in the config object |
| Argument validation | SDK rejects before the function runs | same — "the SDK validates every call against that schema and rejects bad arguments before your handler runs" |
| Tool-level failure | error-marked result the model reads | `{ content: [...], isError: true }` |
| Serve on stdio | `mcp.run()` (stdio is the default) | `await server.connect(new StdioServerTransport())` |
| Protocol eras | both eras always on, no knob | hand-built server + `StdioServerTransport` speaks the **2025 era**; `serveStdio(factory)` negotiates both (`ts/docs_migration_support-2026-07-28.md`) |
| In-process testing | `Client(mcp)` | in-memory linked pair (`ts/docs_clients_connect.md`); this lab calls handlers directly instead |
| Package shape | one `mcp` package (server + client) | split: `@modelcontextprotocol/server` + `@modelcontextprotocol/client` |

## 7. Expected outputs

`npm test` (abridged):

```text
> tsc
> node --test dist/tests/

✔ cluster fixtures (8 tests)
✔ tool registration shape (4 tests)
✔ tool handlers with valid arguments (7 tests)
✔ tool handlers on bad object names (3 tests)
✔ input validation rejects bad arguments (4 tests)
… tests 26 … pass 26 … fail 0
```

`npm run start`:

```text
k8s-status MCP server running on stdio        ← stderr; stdout stays protocol-only
```

A call to `get_pod_status` with `{ "deployment": "checkout" }` returns a text
block like:

```text
deployment checkout: 3 pod(s)
checkout-84d7f6c9d-4r7y2          ready=true  restarts=0   Running
checkout-84d7f6c9d-m2p8v          ready=true  restarts=1   Running
checkout-84d7f6c9d-x1n6q          ready=false restarts=7   Running (CrashLoopBackOff) — Back-off restarting failed container
```

And a call the schema rejects — `get_pod_status` with `{}` — never reaches
the handler; the model sees the SDK's own funnel result:

```text
Input validation error: Invalid arguments for tool get_pod_status: deployment: Invalid input: expected string, received undefined
```

You can watch the whole wire exchange yourself, no Inspector needed (this is
the Season 02 skill — speak the protocol by hand):

```bash
printf '%s\n' \
  '{"jsonrpc":"2.0","id":1,"method":"initialize","params":{"protocolVersion":"2025-11-25","capabilities":{},"clientInfo":{"name":"smoke","version":"0.0.0"}}}' \
  '{"jsonrpc":"2.0","method":"notifications/initialized"}' \
  '{"jsonrpc":"2.0","id":2,"method":"tools/list"}' \
  '{"jsonrpc":"2.0","id":3,"method":"tools/call","params":{"name":"get_pod_status","arguments":{"deployment":"checkout"}}}' \
  | node dist/src/index.js
```

## 8. Design decisions worth noticing

- **Tool annotations, verified from the shipped types.** The Season 02 raw
  server put `readOnlyHint` on its `tools/list` entries, and this lab does the
  same through the SDK: the registerTool config accepts
  `annotations: ToolAnnotations` (title / readOnlyHint / destructiveHint /
  idempotentHint / openWorldHint — verified against the shipped
  `@modelcontextprotocol/server` 2.6.0 type definitions, which are the final
  authority when the markdown corpus is silent). All four tools declare
  read-only, non-destructive, idempotent, closed-world hints.
- **No `outputSchema` / `structuredContent`.** Documented and worth learning
  next (`ts/docs_advanced_schema-libraries.md` — add an `outputSchema` and
  return `structuredContent` next to `content`); the lab keeps results
  text-only so the validation funnel and error paths stay the whole story.
- **2025-era wiring, deliberately.** `server.connect(new
  StdioServerTransport())` is the README's documented wiring and serves the
  2025-era protocol; the era-negotiating stdio entry is
  `serveStdio(factory)`. The lab pins the simpler documented form and leaves
  the era upgrade as a chapter exercise (see
  `ts/docs_migration_support-2026-07-28.md`, "Server over stdio").
- **Handlers are exported.** Testability is a design decision: the SDK calls
  these functions after validation, and so can you.

## 9. Troubleshooting

| Symptom | Cause | Fix |
|---|---|---|
| `SyntaxError: Unexpected token ... is not valid JSON` from the host | something wrote to **stdout** — one `console.log` corrupts the JSON-RPC stream | log with `console.error` only (`ts/docs_troubleshooting.md`) |
| `TS2589: Type instantiation is excessively deep` | two copies of `zod` in the tree | `npm ls zod`; align on one Zod 4 version (use `overrides` if a transitive dep pins another) |
| `Cannot find module '@modelcontextprotocol/server/stdio'` | v1-era install (`@modelcontextprotocol/sdk`) or a stale lockfile | install the v2 package: `npm install @modelcontextprotocol/server` |
| `crypto is not defined` | Node < 20 | upgrade Node; the lab requires 22+ |
| `npm run start` "hangs" | correct behavior: a stdio server waits on stdin for a client's lifecycle messages | connect a client (Inspector: `npx @modelcontextprotocol/inspector node dist/src/index.js`) |
| tests fail with `ERR_MODULE_NOT_FOUND` under `dist/` | stale build after moving files | `npm run build` (the `test` script always rebuilds first) |
| a client reports the server as 2025-era | expected: hand-built `McpServer` + `StdioServerTransport` serves the 2025 era | switch to `serveStdio(factory)` from `@modelcontextprotocol/server/stdio` for dual-era serving |

## 10. Sources

Every SDK call in this lab traces to the local verified doc corpus
(downloaded from `modelcontextprotocol/typescript-sdk@main`, 2026-12-21):
`ts/README.md`, `ts/docs_get-started_first-server.md`,
`ts/docs_get-started_packages.md`, `ts/docs_advanced_schema-libraries.md`,
`ts/docs_advanced_low-level-server.md`, `ts/docs_clients_calling.md`,
`ts/docs_migration_support-2026-07-28.md`, `ts/docs_troubleshooting.md`.
