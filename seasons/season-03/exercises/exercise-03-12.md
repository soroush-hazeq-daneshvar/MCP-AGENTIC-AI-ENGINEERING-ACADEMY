# Season 03 — Exercise 03-12: SDK Comparison and Multi-Server Patterns

**Lesson:** `seasons/season-03/lessons/03-12-sdk-comparison-multi-server-patterns.md`
**Est. total time:** 5–7 hours
**Stack:** Python 3.12 (`mcp` 2.4.0), Node 20+ (`@modelcontextprotocol/server` 2.6.0 + `zod`), Rust (`rmcp` 3.16.0) — run all three if you can; each exercise states which are required. MCP Inspector via npx. No paid APIs.

Record the pinned versions in each project's manifest and README, per the
Season 03 lab rules.

---

## Exercise 1: The same tool, three SDKs, one Inspector (60–90 min)

**Statement.** Implement the `get_status` tool from §9.1 of the lesson in
all three SDKs — same schema, same error taxonomy semantics — and drive
each with the MCP Inspector.

**Acceptance criteria:**

1. **Python**: `@mcp.tool()` on a plain function; schema from type hints;
   unknown service raises `ToolError`. Verified with
   `uv run mcp dev server.py` (note in your README that `mcp dev` pins the
   spawned environment to your installed SDK version).
2. **TypeScript**: `server.registerTool('get_status', { description,
   inputSchema: z.object({...}) }, handler)`; unknown service returns
   `{ content: [...], isError: true }`. Verified with
   `npx @modelcontextprotocol/inspector npx tsx src/index.ts` (remember:
   stdout is the protocol channel; log with `console.error`).
3. **Rust**: `#[tool_router(server_handler)]` + `Parameters<GetStatusArgs>`;
   unknown service returns `Ok(CallToolResult::error(...))`, malformed
   input (empty service) returns `Err(McpError::invalid_params(...))`.
   Verified with the Inspector CLI mode:
   `npx @modelcontextprotocol/inspector --cli ./target/debug/ops_server --method tools/list`.
4. A comparison note (markdown, in your repo) records, for each SDK: lines
   of code per tool, where the schema lives, the shape of the
   model-readable error, and your measured edit-to-test loop time.
5. The note states at least one *documented gap* you hit (e.g. rmcp has no
   legacy HTTP+SSE transport; Python's tasks extension is "not implemented
   yet" in this SDK) with its source.

**Hints.** The lesson's §9.1 listing is the skeleton; do not embellish the
APIs. For the Rust `--method tools/list` smoke, build first
(`cargo build`); the Inspector launches the binary you point it at.

---

## Exercise 2: The budget-aware selector (60 min)

**Statement.** Build the `ToolSelector` from §9.2 on top of your 03-08
`ClientManager`: schema-token estimation, task profiles, budget gating,
and the escalation to progressive-disclosure meta-tools. Then measure.

**Acceptance criteria:**

1. `schema_tokens(tool)` estimates tokens from the serialized
   `input_schema` (state your chars-per-token assumption and its Season
   01 01-11 lineage in a comment).
2. `select(profile)` returns `mode="inline"` with the namespaced subset
   when the estimate fits the budget, and `mode="progressive"` with the
   meta-tool set when it doesn't.
3. A fixture fleet: three in-process `MCPServer` instances with 8, 12, and
   40 tools respectively (generate them programmatically with varied
   schema sizes). A profile selecting all three busts an 8,000-token
   budget; a profile selecting the first two fits.
4. The measurement: print (a) naive all-tools prompt tokens, (b) profiled
   inline tokens, (c) progressive-disclosure fixed cost (two meta-tool
   schemas). The delta is your design doc's headline number.
5. Duplicate-name refusal: register two servers that both expose `search`;
   the manager/selector raises or warns loudly — never silently shadows.
6. A test asserts the escalation path end-to-end: with
   `mode="progressive"`, the meta-tools are exposed and the full schemas
   are *not* in the prompt payload your builder produces.

**Hints.** The selector owns the prompt *payload*, not the model — build a
`build_prompt_payload(selection) -> list[dict]` helper so the tests can
assert on exactly what would reach the model. `json.dumps` of the schema
is the estimate's input; a real tokenizer is out of scope (no paid APIs).

---

## Exercise 3: The aggregation gateway (75–90 min)

**Statement.** Build the gateway skeleton from §9.3: one `MCPServer`
fronting N upstream servers with generated forwarders, per-upstream
circuit breakers, verbatim result forwarding, and upstream schema
re-advertisement.

**Acceptance criteria:**

1. Two upstream in-process servers (e.g. `github` with 3 tools, `ci` with
   3 tools); the gateway exposes all 6 as `<upstream>.<tool>` with the
   upstream's own `input_schema` (assert byte-equality of the schemas).
2. A call through the gateway returns the upstream's result verbatim —
   including `is_error=True` results (a proxy forwards failures; it does
   not transform them).
3. Per-upstream breaker: drive one upstream's tools to fail N times
   (03-09's failure-injection harness); assert gateway calls to that
   upstream fail fast with the circuit-open tool error while the *other*
   upstream still serves.
4. Half-open recovery: advance past the cooldown; the next call probes;
   success closes the breaker.
5. Namespacing integrity: the gateway's tool index contains no bare names
   and no collisions; a duplicate upstream tool name is refused at
   registration.
6. A latency measurement: gateway-forwarded call vs direct client call
   (in-process, so the hop is small — the number is the *shape* of the
   cost, and your write-up says so).

**Hints.** The forwarder's contract: `result = await
client.call_tool(tool.name, kwargs); return result` — resist the urge to
rewrite. For dynamic tool registration on `MCPServer`, use
`gateway.add_tool(fn)` with `fn.__name__`/`fn.__doc__` set (the Context
docs show `add_tool` registering "a plain function as a tool: name,
description and schema derived exactly as `@mcp.tool()` would have").

---

## Exercise 4: DEBUG — the mixed-SDK fleet (60 min)

**Debugging exercise.** A fleet exhibits four incidents. Each has a
specific, documented cause. Diagnose, cite the doc sentence, fix, and
(where feasible) reproduce locally.

**Incident A.** A TypeScript host connects to a Rust (rmcp) stdio server.
On every *first* connect, the host's logs show a short-lived extra process
spawn and reaped; an engineer files it as "the SDK is leaking processes."
(The TS migration docs explain what this actually is.)

**Incident B.** The gateway from Exercise 3 stalls: every call to one
upstream hangs for the full client timeout, over and over. A restart
"fixes" it for ten minutes. (03-09: what is missing between the timeout
and the retry?)

**Incident C.** A fleet running v1 `@modelcontextprotocol/sdk` is asked to
adopt a 2026-07-28 feature. The lead says "we'll stay on v1 indefinitely;
it's supported." (What does the migration docs' support statement actually
say, and what is the deadline?)

**Incident D.** During a backend blip, clients built on rmcp keep getting
*successful* (but old) `tools/list` results, while Python clients see
errors. (03-07 §4.7 / 03-12 §13: which cache default diverges?)

**Acceptance criteria:**

1. **A**: identify the era probe's sibling process — "the probe runs on a
   short-lived **sibling process** spawned from the same parameters (its
   stderr is discarded, and it is reaped once the era is known): some
   stdio servers exit on any pre-`initialize` request — servers built on
   the official Rust SDK, rmcp, behave this way" — and close the incident
   as documented behavior with the runbook note added.
2. **B**: identify the missing circuit breaker (retries without
   fail-fast against a struggling upstream = "a voluntary DDoS");
   implement the per-upstream breaker from Exercise 3 and show the stall
   becomes a fast failure plus recovery.
3. **C**: state the v1 support window ("bugfix-only until ≥ 2027-01-27")
   and write the two-step migration plan (codemod + import paths to
   `@modelcontextprotocol/client` + `/stdio` subpaths; re-run the 03-11
   pipeline).
4. **D**: identify rmcp's default `serve_stale_on_error` ("a failed
   re-fetch returns the last cached response (even if expired) as
   `Ok(..)`") versus Python's "no stale-if-error" ("An expired entry is
   never served because the refetch failed; the error propagates"), and
   state the normalization (`with_serve_stale_on_error(false)` where
   consistency matters).

**Hints.** Every incident's cause is a quoted sentence in Season 03 —
the exercise is training the *diagnosis path* (which doc, which side,
which layer), which is what you will actually use in production.

---

## Exercise 5: DESIGN — the SDK decision memo for a real fleet (45–60 min)

**Design exercise.** Write the decision memo for the following fleet.
Three services, three teams, one quarter. For each service: choose the
SDK, list the two deciding facts and one team factor, and name the
counter-position honestly.

| Service | Shape | Team |
|---|---|---|
| `loglens` | stdio tool for 500 locked-down workstations; reads local logs; 4 tools; no Python or Node guaranteed on hosts | platform team (Rust + Python) |
| `billing-mcp` | shared Streamable HTTP service behind a load balancer; mixed 2026-era and legacy clients; heavy MRTR (refund confirmations); PostgreSQL-backed | payments team (Python + TS) |
| `edge-meta` | a gateway in the existing axum edge tier fronting 8 upstream MCP servers; strict p99 budget; policy (auth, rate limits, audit) centralized here | edge team (Rust only) |

**Acceptance criteria:**

1. Each recommendation cites at least two doc-verified facts (e.g.
   single-static-binary for `loglens`; `streamable_http_app()` + the
   requestState fleet checklist for `billing-mcp`; Tower-service mounting
   and the 16-concurrent-POST limit for `edge-meta`).
2. `billing-mcp` must address: statelessness and the load balancer, the
   `requestState` shared-keys-plus-name rule (03-10), and the choice
   between the client manager and an aggregation gateway for its
   consumers.
3. `edge-meta` must state the honest performance position: rmcp publishes
   no benchmarks; the property case (no runtime, no GC) plus a
   measurement plan (what you would benchmark, against which baseline,
   with which caveat quoted from the Python table).
4. The memo includes a migration-risk register per service: what breaks
   first if the SDK upgrades (schema validation strictness, cache default
   divergence, the v1 deadline) and which test from 03-11 catches it.
5. A one-paragraph "what would change my mind" per service — the
   falsifier that would flip the decision. (A memo without a falsifier is
   a preference, not a decision.)

**Hints.** The lesson's §4.7 framework and §8 decision diagram are the
skeleton. The strongest memos cite the *caveats* as readily as the
headlines (the Python table's "the more time your tool itself takes, the
smaller the speedup" belongs in `edge-meta`'s benchmark plan).

---

## Exercise 6: Bonus — the comparison matrix, filled from your own machine (45 min)

**Statement.** Fill the §4.2 matrix from *your own measurements*, not the
lesson's cells. For each cell you can measure locally, record the number;
for each cell you cannot, record the doc citation. Mark every inference
with "(property)" or "(measured)".

**Suggested measurements:**

1. Lines of code per tool (the three `get_status` implementations from
   Exercise 1).
2. Edit-to-test loop time (time a trivial schema change through each
   SDK's test cycle — pytest in-process vs tsx vs cargo check).
3. Cold-start time: process spawn to first `tools/list` answer, per SDK
   (a stdio smoke harness, 5-run median).
4. Binary/artifact size: what you actually ship (`site-packages` tree
   size for Python, `node_modules` + bundle for TS, the release binary
   for Rust).
5. Idle RSS of one spawned stdio server per SDK (the
   many-idle-subprocesses pattern's real cost).

**Acceptance criteria:**

1. A `comparison.md` with the matrix, each cell marked (measured) /
   (property) / (doc citation), and your five measurements with their
   methodology.
2. The write-up states the honest caveat once, prominently: local
   numbers on one machine are for *relative* comparison, and the
   published Python table's context ("one local client calling a tool
   that adds two integers") is the standard every number must meet
   before it is quoted.
3. One row the lesson's matrix does not have, that your fleet cares
   about (e.g. cold-start, or time-to-first-tool-call), added with your
   data.

**Hints.** Keep the harnesses from 03-11 (the stdio smoke test) — they
are the measurement instruments. Do not publish your numbers as
universal; the lesson's rule applies to your own data too.
