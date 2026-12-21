# Answer Key — Quiz 03-12

**Chapter:** 03-12 SDK Comparison and Multi-Server Patterns · **Total:** 100 points · **Pass:** ≥ 80
**Lesson:** `seasons/season-03/lessons/03-12-sdk-comparison-multi-server-patterns.md`
**SDK pins:** Python `mcp` 2.4.0 · TypeScript `@modelcontextprotocol/server`/`client` 2.6.0 · Rust `rmcp` 3.16.0 (all verified 2026-12-21) · **Docs:** `py/README.md`, `ts/docs_get-started_packages.md`, `ts/docs_clients_connect.md`, `rust/README.md`

---

## Section A — Multiple Choice (5 points each)

### Q1 — Correct: B

**Why:** `@mcp.tool()` on a plain function is the whole API: "The SDK reads three things from it" — the **name** from the function name, the **description** from the docstring, and the **arguments** from the type hints, from which it generates the JSON Schema sent during `tools/list`. **Traps:** A — there is no `schema=` decorator argument in the documented API; C and D invent sidecar files and runtime generalization that do not exist.
**Lesson:** `seasons/season-03/lessons/03-12-sdk-comparison-multi-server-patterns.md` §4.2 The comparison matrix.

### Q2 — Correct: D

**Why:** v2 is published as split packages — `npm install @modelcontextprotocol/server` for the server side, `@modelcontextprotocol/client` for the client side; "a process that plays both roles installs both." v1's single `@modelcontextprotocol/sdk` is legacy and bugfix-only until at least 2027-01-27. **Traps:** A — v1's name, not v2's; B — `core` exports only the Zod wire schemas, and `server`/`client` are the starting points; C — the adapters are optional thin layers over `createMcpHandler`, not the server itself.
**Lesson:** `seasons/season-03/lessons/03-12-sdk-comparison-multi-server-patterns.md` §4.2 The comparison matrix.

### Q3 — Correct: A

**Why:** `registerTool` takes its `inputSchema` via a Standard Schema library — Zod v4, Valibot, or ArkType — the v2 packages' documented schema mechanism ("schemas via Standard Schema libraries"). **Traps:** B — raw JSON Schema is not the documented input; C — TypeScript interfaces are erased at runtime and cannot validate; D invents a bridge that does not exist.
**Lesson:** `seasons/season-03/lessons/03-12-sdk-comparison-multi-server-patterns.md` §4.2 The comparison matrix.

### Q4 — Correct: C

**Why:** In rmcp, the parameter struct derives `schemars::JsonSchema`, which "generates JSON Schema draft 2020-12 — the dialect the MCP spec requires — for the tool's `inputSchema` and `outputSchema`." Field names, types, and doc comments flow in; no manual authoring. **Traps:** A and B invent runtime and by-hand mechanisms; D is nonsense.
**Lesson:** `seasons/season-03/lessons/03-12-sdk-comparison-multi-server-patterns.md` §4.2 The comparison matrix.

### Q5 — Correct: B

**Why:** Nothing in the protocol makes tool names globally unique — uniqueness is per server. When one agent composes several servers, the same simple name (`status`, `search`) can appear on more than one, and the fleet-client's documented pattern is server-qualified names so the model's tool list stays unambiguous. **Traps:** A invents an internet-wide registry; C and D attach unrelated mechanisms to naming.
**Lesson:** `seasons/season-03/lessons/03-12-sdk-comparison-multi-server-patterns.md` §4.5 Namespacing and tool selection under a context budget.

### Q6 — Correct: D

**Why:** Tool definitions are prompt content: each name, description, and schema is material the model reads when deciding what to call. Composing a large fleet multiplies that surface, inflating context and degrading selection — hence deliberate budgets (which servers to expose, how many tools each, how long the descriptions). **Traps:** A misapplies the 64 figure — that is the client's *pagination page-walk* cap (`DEFAULT_LIST_ALL_MAX_PAGES`), not a tool cap; B and C are invented limits and costs.
**Lesson:** `seasons/season-03/lessons/03-12-sdk-comparison-multi-server-patterns.md` §4.5 Namespacing and tool selection under a context budget.

---

## Section B — Short Answer (15 points each)

### Q7 — Reference answer

**Ergonomics:** Python — decorators on plain functions; "a complete server in 15 lines"; the fastest iteration loop (hot reload into a running Inspector session). TypeScript — `registerTool` with Zod/Valibot/ArkType schemas; familiar to JS/TS teams; runtime-neutral package roots with Node-only code behind `./stdio` subpaths. Rust — proc macros (`#[tool_router]`/`#[tool]`/`#[tool_handler]`); powerful but the macro layer is harder for newcomers and every schema tweak is a recompile. **Typing/schema generation:** Python derives the input schema from type hints (Pydantic `Field` constraints land in the schema; validation before the function runs); TypeScript uses Standard Schema libraries (Zod v4 et al.); Rust derives JSON Schema 2020-12 from struct fields via `schemars`, with `Parameters<T>` deserializing arguments before the handler. **Deployment:** Python — `uv add "mcp[cli]"`, run via `mcp run`/ASGI (`streamable_http_app()` behind uvicorn/gunicorn, Host allowlist to configure); TypeScript — `npm install @modelcontextprotocol/server`, adapters for Node/Express/Hono/Fastify over `createMcpHandler`; Rust — `cargo add rmcp --features server`, one static binary, Streamable HTTP as a Tower service on any router. **Maturity/era defaults:** Python `mcp` 2.4.0 — a v2 rebuild (FastMCP → `MCPServer`), `Client` auto-probes `server/discover` with `initialize` fallback; TypeScript 2.6.0 — split v2 packages with a codemod, `connect()` runs the `initialize` handshake by default with `versionNegotiation` in `ClientOptions` controlling the revision (`getDiscoverResult()` present = modern era); Rust `rmcp` 3.16.0 — `serve()` is the legacy lifecycle, with `ClientLifecycleMode::Discover`/`Auto` making the era choice explicit, and no legacy HTTP+SSE transport by design.

**Grading guide:** 1.5 pts per axis per SDK is too granular — grade 4 pts per axis (ergonomics, typing, deployment, maturity/era defaults), awarding within each for naming the documented mechanism in at least two SDKs; 3 pts for the pinned versions/install lines appearing anywhere in the answer.
**Common traps:** claiming TS still ships one package; claiming rmcp schemas are hand-written; mixing up era defaults (all three differ, and that difference is the point).
**Lesson:** `seasons/season-03/lessons/03-12-sdk-comparison-multi-server-patterns.md` §4.2 The comparison matrix.

### Q8 — Reference answer

**Namespacing:** the fleet-client qualifies every tool it exposes or routes with its server of origin (`linux_top`, `k8s_top`), because (1) names can collide across servers — uniqueness is per server, not global — and (2) even unique names are ambiguous to a model reading a flat list; provenance in the name disambiguates. **Selection:** routing each request to the right server, driven by what each advertises — `client.server_capabilities` gates the verbs (only ask for what the server advertised), schemas drive argument construction, and the client's composition layer maps a logical operation to the server-qualified tool. **Budgets:** per-server `read_timeout_seconds` (one `Client` per server makes the timeout a per-server budget, overridable per call); pagination caps on list walks; MRTR round caps; cache TTLs honored per server; and the context budget — the number and size of tool definitions the model actually reads. One `Client` per server is the natural unit for all three: a client holds one connection to one server, so timeouts, caches, subscriptions, and capability checks all scope correctly; a multi-server agent is a fleet of clients behind a composition layer, not one mega-client.

**Grading guide:** 4 pts namespacing (collision + model clarity + example); 5 pts selection (capabilities gate verbs, schema-driven routing); 6 pts budgets (at least three of: per-server timeouts, pagination caps, MRTR caps, cache TTLs, context budget) with the one-client-per-server rationale woven through.
**Common traps:** one client for all servers; treating the 64-page walk cap as a tool cap; budgets as only "timeouts."
**Lesson:** `seasons/season-03/lessons/03-12-sdk-comparison-multi-server-patterns.md` §4.5 Namespacing and tool selection under a context budget.

### Q9 — Reference answer

(1) **Local dev tool** — Python. Fastest path from idea to working server: `uv add "mcp[cli]"`, `@mcp.tool()` on a function, `mcp dev` straight into the Inspector; schemas from type hints mean no schema authoring, and iteration is seconds. A single engineer's tool optimizes for iteration speed, not throughput. (2) **Shared team service behind a real hostname, next to an existing Express/Hono app** — TypeScript. The v2 packages are runtime-neutral with first-class framework adapters (`@modelcontextprotocol/express`, `/hono`, `/fastify`, thin layers over `createMcpHandler`), so the MCP surface mounts into the app the team already runs; Zod schemas fit a TS codebase; `getDiscoverResult()` and `versionNegotiation` give explicit era control. (Python with ASGI is the defensible alternative if the team is Python-first — the argument must be made on team skills and existing stack.) (3) **Performance-critical log search shipped as one artifact to bare hosts** — Rust. One static binary with no interpreter or runtime to install (`FROM scratch` containers), no GC pauses with tokio's async runtime (flat, predictable memory under load), compile-time correctness from `Result<CallToolResult, McpError>` and `Parameters<T>`, and `2026-07-28` served statelessly by default. The chapter's defensible default: **prototype in Python or TS; port to rmcp when the deployment target, latency profile, or footprint demands it — and not before.**

**Grading guide:** 5 pts per engagement — the SDK chosen (1), at least two evidence-based reasons (3), and honesty about the alternative where it is genuinely defensible (1). The closing position is worth 2 of the (2) engagement's points if argued there; do not double-penalize.
**Common traps:** Rust for the dev tool (iteration cost); Python for everything (ignores the adapters/static-binary evidence); no mention of what each choice gives up.
**Lesson:** `seasons/season-03/lessons/03-12-sdk-comparison-multi-server-patterns.md` §4.7 The decision framework.

---

## Section C — Code Comprehension (25 points)

### Q10 — Reference answer

**(a)** Snippet 1 — **Python SDK v2**: the input schema is derived from the function's type hints (`query: str`, `limit: int = 10`), with the tool name from the function name and the description from the docstring. Snippet 2 — **TypeScript SDK v2**: the `inputSchema` is the Zod object passed to `registerTool` (a Standard Schema library; the `z` import is Zod, v4 in the pinned line). Snippet 3 — **Rust `rmcp`**: the schema is derived by `schemars` from the `SearchParams` struct's fields (JSON Schema 2020-12), deserialized into the handler via `Parameters<SearchParams>`.

**(b)** The reviewer is wrong — no JSON is hand-written anywhere. The SDK derives: the tool **name** `search_books` from the function name; the **description** `"Search the catalog by title or author."` from the docstring; and the **input schema** from the type hints — `{"type": "object", "properties": {"query": {"type": "string"}, "limit": {"default": 10, "type": "integer"}}, "required": ["query"]}` — `limit` leaves `required` and gains `"default": 10` because it has a Python default. Validation runs **before the function body**: a client sending `limit: "ten"` is rejected against the schema and the model receives a correctable tool error; the function never runs.

**(c)** Rust/rmcp earns the log-search slot on: (1) **deployment** — one static binary, no interpreter or runtime on the target host, trivially containerized, which is exactly what "ship one artifact to bare hosts" asks for; (2) **runtime predictability** — no GC pauses, flat memory over time under sustained load, with tokio as the async runtime (the documented client knobs — 16 concurrent POSTs, `control_request_timeout` — are the throughput levers). (Accept also: compile-time correctness from the `Result<CallToolResult, McpError>` split; `2026-07-28` served statelessly by default.) What you lose: **iteration speed** — every schema tweak is a recompile versus seconds of hot reload for Python/TS in an Inspector session — plus scarcer team expertise and a younger ecosystem (no legacy HTTP+SSE by design, fewer framework adapters).

**Grading guide:** (a) 9 pts — 3 per snippet: SDK (1) + schema source (2); (b) 8 pts — the three derivations (name, description, schema with `limit` optional + default) (6) and validation-before-the-body (2); (c) 8 pts — two evidence-based reasons (3 each) and the cost named (2).
**Common traps:** calling the Zod object "raw JSON Schema"; claiming the doc comment on the *struct* in Snippet 3 becomes the tool description (only *field* docs flow in); recommending Rust without naming the trade.
**Lesson:** `seasons/season-03/lessons/03-12-sdk-comparison-multi-server-patterns.md` §4.2 The comparison matrix; §4.7 The decision framework.
