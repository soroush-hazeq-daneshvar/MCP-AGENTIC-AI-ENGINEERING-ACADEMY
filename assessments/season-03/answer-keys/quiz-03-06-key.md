# Answer Key — Quiz 03-06

**Chapter:** 03-06 TypeScript SDK v2 · **Total:** 100 points · **Pass:** ≥ 80
**Lesson:** `seasons/season-03/lessons/03-06-typescript-sdk-v2.md`

---

## Section A — Multiple Choice (5 points each)

### Q1 — Correct: C

**Why:** v2 is published as split packages: `@modelcontextprotocol/server` for building servers and `@modelcontextprotocol/client` for building clients (pinned 2.6.0 in the labs; `npm install @modelcontextprotocol/server`). The SDK runs on Node.js, Bun, and Deno. **Trap:** A is the v1 package name — legacy, bugfix-only; B is not a TypeScript SDK package; D does not exist. **Lesson:** `seasons/season-03/lessons/03-06-typescript-sdk-v2.md` §Split Packages and the v1 Window; SDK docs (`@modelcontextprotocol/server` 2.6.0) `README.md` §Packages, §Installation.

### Q2 — Correct: B

**Why:** The README states v1.x (`@modelcontextprotocol/sdk`) lives on the `v1.x` branch and continues to receive bug fixes and security updates **for at least six months after the v2 release (2026-07-27)** — that is, until at least **2027-01-27**. It is legacy, not removed. **Trap:** A overstates the status; C — the v2 packages are a genuine split and rewrite, not aliases; D — v1 is bugfix-only; new features land on v2. **Lesson:** §Split Packages and the v1 Window; SDK docs `README.md` (IMPORTANT block) and §v1 (legacy) documentation and fixes.

### Q3 — Correct: A

**Why:** Tool and prompt schemas use **Standard Schema** — bring Zod v4, Valibot, ArkType, or any compatible library. Zod and ArkType schemas work as-is because they expose JSON Schema conversion on the schema; Valibot does **not** expose JSON Schema conversion on the schema itself, so it must be wrapped with `toStandardJsonSchema` from `@valibot/to-json-schema`. **Trap:** B — the docs cover three libraries, and `fromJsonSchema` additionally accepts plain JSON Schema documents; C — Pydantic is Python-side; D — plain JSON Schema is supported via `fromJsonSchema` with no Zod conversion required. **Lesson:** §Standard Schema; SDK docs `docs_advanced_schema-libraries.md` §Register a tool with an ArkType schema, §Register a tool with a Valibot schema.

### Q4 — Correct: D

**Why:** From the one schema you pass as `inputSchema`, the SDK derives three things: the JSON Schema the model sees (`tools/list`), argument **validation before your handler runs**, and the handler's argument types. The getting-started docs say exactly this: "From that one schema the SDK derives the JSON Schema the model sees, validates arguments before your handler runs, and infers the handler's argument types." **Trap:** A and C each drop two of the three derivations; B keeps two but hands validation to you — the SDK's pre-handler validation is a headline feature. **Lesson:** §Standard Schema, §McpServer and registerTool; SDK docs `docs_get-started_first-server.md` §Register a tool.

### Q5 — Correct: C

**Why:** stdout is the protocol channel on a stdio server, and the docs are blunt: "Log with `console.error` — one `console.log` corrupts the JSON-RPC stream." The banner in the tutorial itself is printed with `console.error`. **Trap:** A is the one-call corruption; B writes straight onto the protocol channel; D is not a logging mechanism. **Lesson:** §stdio: `StdioServerTransport` and `serveStdio`; SDK docs `docs_get-started_first-server.md` §Serve it over stdio (warning box).

### Q6 — Correct: B

**Why:** The SDK publishes small middleware packages that help you wire MCP into a specific runtime or web framework: `@modelcontextprotocol/node` (Node.js Streamable HTTP transport wrapper for `IncomingMessage`/`ServerResponse`), `/express`, `/fastify`, and `/hono` (app defaults, Host header validation; `/hono` adds a JSON body parsing hook). They are **intentionally thin adapters** and should not introduce new MCP functionality or business logic. **Trap:** A — they are optional, not required; C — the thinness is the design constraint; D — auth helpers are part of the core server/client libraries, not the middleware packages. **Lesson:** §Middleware Packages; SDK docs `README.md` §Middleware packages (optional).

---

## Section B — Short Answer (15 points each)

### Q7 — Reference answer

| Concept | Python (`mcp` 2.4.0) | TypeScript (`@modelcontextprotocol/server` 2.6.0) |
|---|---|---|
| (1) Construct a server | `mcp = MCPServer("Name")` (optional `instructions=`) | `const server = new McpServer({ name, version })` |
| (2) Register a tool | `@mcp.tool()` on a plain function | `server.registerTool('name', {description, inputSchema}, handler)` |
| (3) Where the input schema comes from | **Derived from type hints** (Pydantic); you never write a schema | **You write it**: `inputSchema: z.object({...})` — "the only schema you write"; the SDK derives JSON Schema, validation, and types from it |
| (4) Serve over stdio | `mcp.run()` (stdio is the default) | `serveStdio(createServer)` — or `new StdioServerTransport()` from `@modelcontextprotocol/server/stdio` and `await server.connect(transport)` |
| (5) Model-readable failure | `raise ToolError("...")` → `is_error=True` with your message in `content` | `return { content: [...], isError: true }` — a failed result the model can read and react to |

The deeper difference in (3): in Python the *function signature is the contract* — the SDK reads name, docstring, and type hints; in TypeScript you write the schema object explicitly and the SDK derives the wire JSON Schema, validation, and the handler's types from it.

**Grading guide:** 2 pts per row (10), 5 pts the deeper difference on schemas (type-hint derivation vs explicit schema). Exact API names required for full credit; accept `StdioServerTransport` + `connect` **or** `serveStdio` for (4). **Common traps:** `new McpServer('name', {version})` (name and version are one options object); `registerTool` without the config argument; claiming TS derives the schema from JSDoc/type annotations (it doesn't — you write the Zod schema). **Lesson:** §McpServer and registerTool, §Python↔TS Comparison; SDK docs `README.md` §Getting Started, `docs_get-started_first-server.md` §Register a tool.

### Q8 — Reference answer

Standard Schema is a cross-library schema interface (`standardschema.dev`) — a standard way for schema libraries (Zod v4, Valibot, ArkType, any compatible library) to expose validation and, here, JSON Schema conversion. The v2 SDK adopts it so you bring your own schema library instead of being locked to one. The three covered libraries: **Zod v4** (as-is), **ArkType** (as-is — `type({...})`), and **Valibot** (wrapped with `toStandardJsonSchema` from `@valibot/to-json-schema`, because Valibot does not expose JSON Schema conversion on the schema itself). From any conforming schema the SDK derives: the JSON Schema the model sees, argument validation before your handler runs, and the handler's argument types. `fromJsonSchema(document)` wraps a plain JSON Schema document so you can register it without a schema library — the generic parameter types the handler's arguments (omit it and they are `unknown`), the document is advertised unchanged, and the SDK validates calls with a real JSON Schema validator. The deprecated v1 form is the raw-shape overload — `inputSchema: { name: z.string() }` (an object of schemas) — replaced by passing a schema object like `z.object({...})`.

**Grading guide:** 3 pts what Standard Schema is + why the SDK adopts it, 4 pts the three libraries with the Valibot caveat, 3 pts the three derivations, 3 pts `fromJsonSchema` including the generic parameter, 2 pts the deprecated raw shape and its replacement. **Common traps:** "any Zod version" (the docs import `zod/v4`); "Valibot is unsupported" (it is, through the wrapper); forgetting that `fromJsonSchema` validation uses a real JSON Schema validator. **Lesson:** §Standard Schema; SDK docs `docs_advanced_schema-libraries.md` (whole page), `README.md` §Packages.

### Q9 — Reference answer

**stdio:** `serveStdio` owns the stdio transport — it reads requests on stdin, writes responses on stdout, and **calls the factory to build the `McpServer` instance that serves the connection**. You hand it a factory (a function returning a server) rather than a server instance so it can construct a fresh instance per connection; the README's alternative is `new StdioServerTransport()` + `await server.connect(transport)` for one instance. stdio is right when a host launches your server as a local process and owns its lifetime. **HTTP:** to host one endpoint that many clients connect to, serve the same `createServer` factory over HTTP instead (the serving-over-HTTP page; the middleware packages are how you wire it into your framework). **Middleware packages:** `@modelcontextprotocol/node` (Node.js Streamable HTTP transport wrapper for `IncomingMessage`/`ServerResponse`), `@modelcontextprotocol/express`, `/fastify`, and `/hono` (app defaults + Host header validation; hono adds a JSON body parsing hook). The design rule: they are intentionally thin adapters — no new MCP functionality, no business logic. **Toolchain:** Node.js **20 or later**; ES modules only (`npm pkg set type=module` — the SDK ships ESM only); the tutorial runs TypeScript directly with `tsx`, so there is no build step.

**Grading guide:** 4 pts `serveStdio` (owns the transport + factory reason + the `StdioServerTransport` alternative), 3 pts when stdio vs HTTP, 4 pts the four middleware packages + the thin-adapter rule, 4 pts toolchain (Node 20+, ESM-only, `tsx`). **Common traps:** "the factory is a style choice" (it is how `serveStdio` builds the instance per connection); listing middleware as required; forgetting `type=module` (the SDK ships ES modules only); "compile with tsc first" (the tutorial uses `tsx`, no build step). **Lesson:** §stdio: `StdioServerTransport` and `serveStdio`, §Middleware Packages; SDK docs `docs_get-started_first-server.md` §Set up the project, §Serve it over stdio, §Pick a transport; `README.md` §Middleware packages (optional).

---

## Section C — Code Comprehension (25 points)

### Q10 — Reference answer

**(a)** The handler **never runs**: `minutes: 90` violates `max(60)`, and the SDK validates arguments against the Zod schema before your handler runs. The client receives a result (not a protocol error) with `isError: true` and a text block like `Input validation error: Invalid arguments for tool queue-depth: minutes: Too big: expected number to be <=60` — Zod's own message, naming the tool and the argument. The model reads that text and can retry with a valid value. (Because the handler never runs, the `console.log` never executes on this call.)

**(b)** With `{ "region": "eu-1", "minutes": 5 }` the call is valid, the handler runs, and the result carries one text block: `"eu-1: 60 jobs/min"`. The bug: `console.log` writes to **stdout, which is the protocol channel** on a stdio server — one `console.log` corrupts the JSON-RPC stream (the docs' warning is exactly this). The one-word fix: use `console.error` instead.

**(c)** `serveStdio` reads requests on stdin, writes responses on stdout, and **calls the function you pass it to build the `McpServer` instance that serves the connection** — that is why the argument is a factory (here `() => server`) rather than the `server` variable: the transport owns instance construction per connection. From the single `z.object` schema the SDK derived three things: the JSON Schema the model sees in `tools/list`, argument validation before the handler runs, and the handler's argument types (`region: string`, `minutes: number`). With `fromJsonSchema` and **no** generic parameter, the handler's arguments are `unknown` — you lose the inferred types; you keep the JSON Schema advertisement and validation (the SDK checks every call with a real JSON Schema validator).

**Grading guide:** (a) 9 pts — handler never runs (2), `isError: true` result with the input-validation text naming tool and argument (4), model can read and retry (2), no `console.log` on this path (1). (b) 8 pts — `"eu-1: 60 jobs/min"` (2), the stdout-corrupts-the-stream bug (3), `console.error` fix (3). (c) 8 pts — what `serveStdio` does (2), why a factory (2), the three derivations (3), `unknown` args without the generic (1). **Common traps:** calling the validation failure a JSON-RPC protocol error (it is an `isError: true` result the model reads — the TS mirror of Python's tool error); "the SDK clamps to 60"; "the factory is just convenience"; claiming `fromJsonSchema` loses validation (it loses only the inferred types). **Lesson:** `seasons/season-03/lessons/03-06-typescript-sdk-v2.md` §McpServer and registerTool, §stdio: `StdioServerTransport` and `serveStdio`, §Standard Schema; SDK docs `docs_get-started_first-server.md` §Register a tool (tip box), §Serve it over stdio (warning box); `docs_advanced_schema-libraries.md` §Start from JSON Schema you already have.

---
*End of answer key.*
