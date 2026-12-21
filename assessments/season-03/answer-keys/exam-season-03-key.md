# Answer Key — Season 03 Final Examination

**Season:** 03 — Professional MCP Server Engineering (Chapters 03-01 … 03-12) · **Total:** 100 points · **Pass:** ≥ 80
**SDK pins:** Python `mcp` 2.4.0 · TypeScript `@modelcontextprotocol/server`/`client` 2.6.0 · Rust `rmcp` 3.16.0 (verified 2026-12-21)

---

## Section A — Conceptual Knowledge (20 × 1 pt)

| # | Correct | Why (one key fact) | Trap targeted |
|---|---|---|---|
| A1 | B | "There is no `from mcp import MCPServer`" — the documented path is `from mcp.server import MCPServer` (and `from mcp.server.mcpserver import MCPServer, Context` is also valid); `from mcp import Client` is the client-side import. | Guessing that the top-level package re-exports everything. |
| A2 | B | The v2 dispatcher engine: "a timed-out client request now actually cancels the server-side handler" (whats-new). | The Season 02 intuition (result discarded, handler runs on). |
| A3 | B | Constraints are enforced by the schema: "the SDK answers with a tool error **before your function runs**," and the model reads it and retries with a valid value. | Thinking validation happens inside the function; or a JSON-RPC error. |
| A4 | C | "Never `return` an error message from a tool. A returned string has `is_error=False` ... The flag is the signal." | Believing the model can infer failure from text. |
| A5 | C | `{+name}` is the multi-segment form: `manuals://printing/setup.md` gives `path = "printing/setup.md"`; plain `{name}` stops at the first `/`. | Confusing `{+name}` with `{name}`. |
| A6 | A | `ctx.notify_resource_updated(uri)` reaches `subscriptions/listen` streams (2026-07-28); `ctx.session.send_resource_updated(uri)` reaches legacy sessions and is quietly dropped on modern connections. | The legacy verb on a modern connection. |
| A7 | A | "The arguments dict is `str -> str`: prompt arguments are always strings." | Assuming JSON-typed arguments. |
| A8 | B | "Register the thing and the capability appears" — `completions` is absent until a completion handler is registered. | Constructor-flag thinking. |
| A9 | B | A bare scalar isn't a JSON object, so the SDK wraps it: `{"result": 17}` in `structured_content`, with the matching `output_schema`. | Forgetting the wrapper rule. |
| A10 | C | "Whatever your function returns is **validated against** [`output_schema`] before it leaves the server" — a mismatch is a tool error (`is_error=True`), not a corrupt result. | Trusting the annotation as documentation only. |
| A11 | A | `registerTool('name', { description, inputSchema: z.object({...}) }, handler)` — Standard Schema input, per the v2 docs. | v1-style or invented registrations. |
| A12 | B | v1 `@modelcontextprotocol/sdk` is legacy, bugfix-only until ≥ 2027-01-27; v2 is the split packages. | Assuming v1 was renamed in place. |
| A13 | B | "No rows matched" is the canonical tool-level error: `Ok(CallToolResult::error(vec![...]))`; the client renders your content. | `Err(McpError)` (opaque) or success-with-message. |
| A14 | B | The `server_handler` flag "expands `#[tool_handler]` in a second macro pass" — the tools-only shortcut. | Treating it as a registry or transport flag. |
| A15 | B | "Constructing a `Client` picks the transport. `async with` opens it" — and a `Client` cannot be reused after the block ends. | Construction-is-connection. |
| A16 | B | Default `mode`: one `server/discover` probe; fallback to `initialize` on error; `protocol_version` reports the outcome. | Always-handshake thinking. |
| A17 | B | "When time runs out, the call raises `RequestTimeoutError` ... The client is still usable." | Treating a timeout as fatal to the connection. |
| A18 | C | "Nothing can interrupt a thread from outside. The tool has to ask" — `anyio.from_thread.check_cancelled()` between units of work. | Assuming thread cancellation exists. |
| A19 | B | A modern request is one self-contained POST: no session, no stickiness — "route it to any worker." | Sticky sessions for modern clients. |
| A20 | A | SEP-2567 explicit state management: server-minted handle in one call's result, passed back as an ordinary argument. | Reintroducing sessions or trusting client state. |

**Lesson pointers for Section A:**

| Q# | Chapter | Lesson file |
|---|---|---|
| A1–A2 | 03-01 | `seasons/season-03/lessons/03-01-python-sdk-v2-architecture.md` |
| A3–A4 | 03-02 | `seasons/season-03/lessons/03-02-tool-engineering-pydantic.md` |
| A5–A6 | 03-03 | `seasons/season-03/lessons/03-03-resources-templates-subscriptions.md` |
| A7–A8 | 03-04 | `seasons/season-03/lessons/03-04-prompts-and-completions.md` |
| A9–A10 | 03-05 | `seasons/season-03/lessons/03-05-structured-tool-outputs.md` |
| A11–A12 | 03-06 | `seasons/season-03/lessons/03-06-typescript-sdk-v2.md` |
| A13–A14 | 03-07 | `seasons/season-03/lessons/03-07-rust-sdk-rmcp.md` §4.2, §4.3 |
| A15–A16 | 03-08 | `seasons/season-03/lessons/03-08-mcp-client-engineering.md` |
| A17–A18 | 03-09 | `seasons/season-03/lessons/03-09-errors-timeouts-retries-cancellation.md` |
| A19–A20 | 03-10 | `seasons/season-03/lessons/03-10-concurrency-state-database-integration.md` |

---

## Section B — Technical Knowledge (8 × 2.5 pts)

### B1 — What `@mcp.tool()` generates on the wire

**Model answer:** The decorator registers the function as a tool and derives the whole `tools/list` entry: the **name** from the function name, the **description** from the docstring, and the **input schema** from the type hints (Pydantic `Field` constraints and `Literal` enums land in the schema; a default makes an argument optional). On `tools/call`, the SDK validates the incoming arguments against that schema **before** the function runs — a bad argument is rejected as a tool error (`is_error=True`) naming the argument and the rule it broke, and the model can read it and retry; the function body never executes for invalid input. If the body runs and raises `ToolError`, the SDK wraps it as a result with `is_error=True` and the message in `content`; any other exception is a crash: `is_error=True` with only "Error executing tool <name>" for the model and the traceback in the server log.

**Grading:** 0.5 name/description/schema sources; 1.0 validation-before-the-body with the correctable-error behavior; 0.5 the `ToolError` wrapping; 0.5 the crash path.
**Lesson:** `seasons/season-03/lessons/03-01-python-sdk-v2-architecture.md` §4.2 Construction and registration (decorator → wire mapping); `03-02-tool-engineering-pydantic.md` §4.1 The three things the SDK reads from a function.

### B2 — Context injection mechanics

**Model answer:** A handler asks for the `Context` by adding a parameter **annotated** `Context` (optionally typed over the lifespan object: `Context[AppContext]`). The SDK builds a fresh `Context` per request and passes it in; the injection keys on the **annotation, not the name** — `ctx`, `context`, anything. It carries `request_id`, `read_resource`, `report_progress`, elicitation, `session` (notifications back to the client), `headers` (HTTP only), and `request_context.lifespan_context` (the lifespan object). The model sees **nothing**: `Context` never appears in the input schema, so no client can fill it in — the schema contains only the real arguments. The rule for helpers: injection happens only for the registered function; a helper the tool calls does not get its own `Context` — pass `ctx` down as an ordinary argument, and there is no ambient "current context" to fetch.

**Grading:** 0.5 annotation-based ask; 0.5 fresh-per-request + name irrelevance; 1.0 invisible-to-the-model; 0.5 the helper rule.
**Lesson:** `seasons/season-03/lessons/03-02-tool-engineering-pydantic.md` §4.7 The `Context`: request identity, progress, cancellation.

### B3 — `isError` vs `McpError` in rmcp

**Model answer:** Tool-level error: `Ok(CallToolResult::error(vec![ContentBlock::text(...)]))` — the tool ran but failed in a way the caller should see; the client renders your content, so the message reaches the user; on the wire it is a `CallToolResult` with `isError: true` inside a successful JSON-RPC response. Protocol error: `Err(McpError)` (alias of `rmcp::ErrorData`) with a JSON-RPC code, e.g. `McpError::invalid_params(..)` — for when the server can't route or process the request at all; clients render these opaquely, so the caller does **not** see your message, and the wire carries a JSON-RPC error object with no result. The deciding question: could a smarter caller have avoided this? Yes → tool-level; no → protocol. The `Result<CallToolResult, McpError>` return type makes the compiler enforce the choice.

**Grading:** 0.75 per constructor + caller-visible behavior; 0.5 the wire shapes; 0.5 the deciding question.
**Lesson:** `seasons/season-03/lessons/03-07-rust-sdk-rmcp.md` §4.3 The two failure modes, as types.

### B4 — Discovery caching

**Model answer:** `ttlMs` and `cacheScope` are fields on the six cacheable results (`server/discover`, `tools/list`, `prompts/list`, `resources/list`, `resources/templates/list`, `resources/read`): a *declaration* by the server of how long the result is fresh and whether it may be shared (`"public"`) or is per-authorization-context (`"private"`). The server doesn't cache; the **client** honors the hints: the Python `Client`'s response cache is on by default and stores results that arrive with a positive `ttlMs`, serving identical calls within the TTL with no round trip; hint-less results get `default_ttl_ms` (0) and are not cached. It never stores the `server/discover` result itself (delivered once at connect), continuation pages, or multi-round-trip reads. Per call, `cache_mode="use"` (default) serves fresh entries, `"refresh"` refetches and replaces, `"bypass"` skips the cache entirely; `cache=None` at construction disables caching. Notifications beat TTL: matching `list_changed`/`resources/updated` evict entries however fresh.

**Grading:** 0.5 what the fields declare; 1.0 client-side honoring incl. hint-less = uncached; 0.5 the never-cached list; 0.5 the three modes.
**Lesson:** `seasons/season-03/lessons/03-08-mcp-client-engineering.md` §4.5 Discovery caching: the server declares, the client honors.

### B5 — Parameterized SQL in tools

**Model answer:** The construction is placeholders plus bound values: the SQL text carries `?`/`$1`/`:name` and the value travels as data, so no string inside a value can alter the statement. Input-schema validation is not SQL protection: it enforces *types* (`host: str`), and a hostile or hallucinated string is a perfectly valid `str` — interpolation (f-strings, concatenation) puts the model in control of the query. The different mechanism for values the model must not supply at all is **dependencies**: `Annotated[T, Resolve(fn)]` — the SDK runs your resolver and injects its return value; the parameter is invisible to the model (never in the schema) and a client-supplied value for it is ignored. Prices, identities, and permissions belong there, not in the schema.

**Grading:** 1.0 placeholders + values-as-data; 0.75 why schema validation ≠ SQL safety; 0.75 `Resolve(...)` as the model-blind alternative.
**Lesson:** `seasons/season-03/lessons/03-10-concurrency-state-database-integration.md` §4.5 DB-backed tools: SQLite in the lab, PostgreSQL in production; §4.3 Dependencies: per-call state the model must not supply.

### B6 — `Client(mcp)` in-process testing

**Model answer:** `Client(mcp)` connects the client to the server object in the same process — "no subprocess, no port, nothing on a wire" — the same `Client` class that talks to URLs. "The call still goes through the real protocol layer: the tool is listed, validated and invoked exactly as it would be over HTTP," so tests exercise the real schemas, validation, and result shapes. `raise_exceptions=True` changes only failures **outside** tool bodies: the in-process connection otherwise sanitizes them to "Internal server error"; with the flag the test sees the real message. It does **not** change tool failures — a raising tool returns the same `is_error=True` result with or without it. Era behavior: era-neutral by default (probes the server, picks the appropriate path); pin `mode="legacy"` for legacy-specific semantics and drop `raise_exceptions=True` there.

**Grading:** 0.5 what it is; 1.0 the real-protocol-layer point; 0.5 the flag's scope; 0.5 era-neutrality + the legacy caveat.
**Lesson:** `seasons/season-03/lessons/03-11-testing-debugging-inspector-conformance.md` §4.2 In-process testing: `Client(mcp)`.

### B7 — The v1/v2 TypeScript package split

**Model answer:** v1 shipped one package, `@modelcontextprotocol/sdk`, exposing deep file paths (`@modelcontextprotocol/sdk/server/mcp.js`). v2 is published as split packages with an `exports` map: `@modelcontextprotocol/server` and `@modelcontextprotocol/client` are the two starting points (one per side of the protocol); `@modelcontextprotocol/core` exports the raw Zod wire schemas for code validating raw JSON; `node`/`express`/`hono`/`fastify` are optional thin adapters over `createMcpHandler`; `server-legacy` is a frozen copy of v1's SSE transport and OAuth helpers; `codemod` is the CLI that rewrites v1 imports. Node-only code (child-process spawning) lives behind the `./stdio` subpath so package roots stay runtime-neutral (browsers, Workers). v1 is legacy and bugfix-only until at least 2027-01-27 — not for new projects.

**Grading:** 0.5 v1 shape; 1.0 the v2 set (starting pair + roles of core/adapters/server-legacy/codemod); 0.5 the `./stdio` subpath rule; 0.5 v1's support status.
**Lesson:** `seasons/season-03/lessons/03-06-typescript-sdk-v2.md` §4.1 Nine packages, two that matter; §4.5 The client package.

### B8 — Server-minted handles

**Model answer:** With `2026-07-28` statelessness there is no session to hang state on — every request stands alone — so cross-call state becomes explicit: the server mints an opaque handle, returns it in one call's result (typically in `structured_content`), stores the real state server-side, and the client passes the handle back as an **ordinary tool argument** on the next call; any worker can serve it (SEP-2567 explicit state management). A handle is safe to accept back when it is unguessable (random token), validated on use (exists, unexpired, optionally caller-bound), and — if it carries state itself — integrity-protected. The multi-worker `requestState` lesson parallels it exactly: the sealed token's key is minted per process by default, so a retry reaching a sibling worker fails with `-32602` "Invalid or expired requestState"; the fix is the same for any server-minted token — **same keys, and the same server name** (the audience claim) on every instance.

**Grading:** 1.0 the pattern (mint, return, ordinary argument, server-side state); 0.75 the safety properties; 0.75 the requestState parallel (same keys + same name).
**Lesson:** `seasons/season-03/lessons/03-10-concurrency-state-database-integration.md` §4.4 Server-minted handles: cross-call state without sessions; §9.3 Multi-replica: shared `requestState` keys and a `SubscriptionBus`.

---

## Section C — Code Comprehension (2 × 10 pts)

### C1 — Python SDK: the mistyped `Context`

**(a)** The bug: the `ctx` parameter is annotated `str` instead of `Context`. The SDK classifies parameters by annotation, so `ctx` is treated as a **model-supplied argument**. Consequence 1, visible in `tools/list`: the input schema gains a required string property `ctx` — the model must invent a value for it, and the Inspector's form shows a `ctx` field. Consequence 2, at runtime: injection never happens, so when the tool runs, `ctx` is a plain string and `ctx.request_id` raises `AttributeError` — a crash: the client gets `is_error=True` with only "Error executing tool disk_report" for the model, and the traceback lands in the server log.

**(b)** Corrected signature:

```python
async def disk_report(ctx: Context, path: str) -> dict[str, float]:
```

The name is irrelevant because the SDK finds the parameter **by its annotation** — `ctx`, `context`, `c` all work; what makes the fix is annotating it with the `Context` type (already imported).

**(c)** After the fix the input schema contains exactly one property — `path` (type `string`, required) — and no client can supply a value for the `ctx` parameter: it is invisible on the wire, and a client that sends one anyway has it ignored.

**Grading:** (a) 4 pts — the mistyped annotation (1), schema pollution (1.5), the runtime crash path (1.5); (b) 4 pts — the corrected line (2), annotation-not-name (2); (c) 2 pts — single `path` property (1), unfillable/invisible (1).
**Lesson:** `seasons/season-03/lessons/03-02-tool-engineering-pydantic.md` §4.7 The `Context`: request identity, progress, cancellation (invisible to the model).

### C2 — rmcp: the wrong channel for a tool-level failure

**(a)** The caller experiences an **opaque protocol error**: `Err(McpError::invalid_params(..))` produces a JSON-RPC error object (code `-32602`), clients render protocol errors opaquely, and the caller never sees "no host named '...' in the inventory." That is the wrong channel because the tool **ran**: the inventory lookup executed and found nothing — a tool-level failure the caller should see (and one a smarter caller could fix with a better hostname).

**(b)** Corrected arm:

```rust
None => Ok(CallToolResult::error(vec![ContentBlock::text(
    format!("no host named '{}' in the inventory", args.host),
)])),
```

**(c)** A failure for which the current channel is the documented choice: a malformed request the server cannot route or process at all — e.g., an empty or structurally invalid `host` argument that means no tool execution can meaningfully begin (`McpError::invalid_params("host must be non-empty", None)`).

**Grading:** (a) 4 pts — opaque rendering (2), tool-ran classification (2); (b) 4 pts — the exact corrected arm; (c) 2 pts — any genuine can't-run-anything failure.
**Lesson:** `seasons/season-03/lessons/03-07-rust-sdk-rmcp.md` §4.3 The two failure modes, as types; §11 Common Mistakes.

---

## Section D — Practical (30 pts): reference solution outline and grading checklist

### Reference solution outline — `notes-mcp`

**Server skeleton:**

```python
from mcp.server import MCPServer
from mcp.server.mcpserver import Context
from pydantic import BaseModel, Field

mcp = MCPServer("notes-mcp", instructions="A tiny task store.")

class Task(BaseModel):
    id: int
    title: str
    priority: int = Field(ge=1, le=5)

_tasks: dict[int, Task] = {}
_next_id = 1

@mcp.tool()
def add_task(title: str, priority: int = 1) -> Task:
    """Add a task to the store and return it."""
    task = Task(id=_next_id, title=title, priority=priority)  # id via a module counter
    _tasks[task.id] = task
    return task

@mcp.tool()
def count_tasks() -> int:
    """Return the number of tasks in the store."""
    return len(_tasks)

@mcp.resource("note://{id}")
def read_note(id: int) -> str:
    """Return one task's note body."""
    task = _tasks.get(id)
    if task is None:
        raise ResourceNotFoundError(f"no task with id {id}")
    return f"{task.title} (priority {task.priority})"
```

(Key mechanics: the `Task` return annotation **is** the `output_schema` — no `{"result": ...}` wrapper for a model; `count_tasks`'s bare `int` **is** wrapped, so `structured_content` is `{"result": <n>}`; `ResourceNotFoundError` (from `mcp.server.mcpserver.exceptions`) becomes the documented `-32602` with the URI in `data`; a `priority` outside 1–5 is rejected against the schema **before** the function runs, as a tool error the model can read.)

**Test suite:**

```python
import pytest
from mcp import Client

from server import mcp

@pytest.fixture
def anyio_backend():
    return "asyncio"

@pytest.fixture
async def client():
    async with Client(mcp, raise_exceptions=True) as c:
        yield c

@pytest.mark.anyio
async def test_add_and_count(client):
    result = await client.call_tool("add_task", {"title": "ship notes-mcp", "priority": 2})
    assert result.is_error is False
    assert result.structured_content["title"] == "ship notes-mcp"
    count = await client.call_tool("count_tasks", {})
    assert count.structured_content == {"result": 1}   # the {"result": ...} wrapper

@pytest.mark.anyio
async def test_priority_bounds_rejected_before_body(client):
    result = await client.call_tool("add_task", {"title": "x", "priority": 9})
    assert result.is_error is True
    assert result.structured_content is None

@pytest.mark.anyio
async def test_template_listed_and_readable(client):
    templates = await client.list_resource_templates()
    assert any(str(t.uri_template).startswith("note://") for t in templates.resource_templates)
    contents = await client.read_resource("note://1")
    assert contents.contents[0].text

@pytest.mark.anyio
async def test_unknown_note_is_protocol_error(client):
    with pytest.raises(MCPError):
        await client.read_resource("note://999")
```

(Also acceptable: asserting the unknown-id error via the in-process result path the SDK exposes for resource errors — the graded point is that it is the documented **protocol** error for a missing resource, not an `is_error` result: resources have only the protocol path.)

### Point-split grading checklist

| Criterion | Points | Award when |
|---|---|---|
| Tool definitions | 4 | Both tools registered with typed args + docstrings (2); `Task` model as the return annotation (1); `count_tasks` annotated `-> int` (1). |
| Structured outputs | 6 | `output_schema` present for `add_task` and correct `structured_content` (3); `count_tasks` shows the `{"result": ...}` wrapper — asserted in a test (2); no manual schema anywhere (1). |
| Resource template | 6 | `note://{id}` advertised via `resources/templates/list` (2); readable for a known id (2); unknown id → the documented missing-resource error, not a tool error (2). |
| Error paths | 4 | Out-of-range `priority` rejected before the body with `is_error=True` and `structured_content` `None` (2); the missing-resource error shape asserted (2). |
| Test suite | 8 | `anyio_backend` + client fixtures (2); all four coverage areas present (4); fully offline via `Client(mcp)` (2). |
| README | 2 | Describes each addition at the wire level (schema derivation, the wrapper rule, the template, the error shapes). |
| **Total** | **30** | |

**Common deductions:** hand-written JSON Schemas (−2, definition); asserting on `content` text where `structured_content` is the contract (−1 per occurrence); testing the unknown-id read as `is_error` (−2, resources have only the protocol path); a uvicorn/port-based test setup (−2, not the documented in-process pattern).

**Lesson:** `seasons/season-03/lessons/03-05-structured-tool-outputs.md` §4.1 The return annotation is the output schema; §4.4 Lists, dictionaries, and `RootModel`; `03-03-resources-templates-subscriptions.md` §4.5 Errors in resources; `03-11-testing-debugging-inspector-conformance.md` §4.2 In-process testing: `Client(mcp)`.

---

## Section E — Architecture and Design (10 pts): model answer

**E1 — Model answer:**

**1. `devtool-mcp` → Python.** Reasons: (i) the fastest iteration loop of the three — `@mcp.tool()` on a plain function, schemas from type hints, `mcp dev` straight into the Inspector, hot reload in seconds (every schema tweak in Rust is a recompile); (ii) the simplest packaging for a host-launched stdio server — `uv add "mcp[cli]"` and a single file, with the `cli` extra providing `dev`/`run`/`install`. The editor's host owns the lifetime; nothing here needs throughput. Gives up: runtime predictability and a self-contained artifact — the host needs a Python ≥ 3.11 interpreter.

**2. `teamwiki-mcp` → TypeScript.** Reasons: (i) it mounts into the existing Hono app — `@modelcontextprotocol/hono` is a documented thin adapter over `createMcpHandler`, so the MCP surface lives where the team already runs and monitors code; (ii) the v2 packages are runtime-neutral with explicit era control (`versionNegotiation`, `getDiscoverResult()` present = modern), which suits a shared service that must serve mixed-era clients; (iii) per-user bearer tokens fit the `Client`/transport model naturally. Gives up: Python's fastest-iteration loop if the team is not already TS-first — the argument must be made on the existing stack, and Python + ASGI is the defensible alternative.

**3. `logsearch-mcp` → Rust (`rmcp`).** Reasons: (i) deployment — one static binary, no interpreter or runtime on bare minimal hosts, trivially containerized (`FROM scratch`); (ii) runtime — no GC pauses, flat memory under sustained high query rates, tokio's async runtime, plus compile-time correctness from `Result<CallToolResult, McpError>` and `Parameters<T>`; (iii) `2026-07-28` is served statelessly by default, which is exactly the scale-out posture a search service wants. Gives up: iteration speed (recompiles), scarcer team expertise, and the younger ecosystem (no legacy HTTP+SSE by design, fewer adapters).

**Default position:** prototype in Python or TS; port to rmcp when the deployment target, latency profile, or footprint demands it — and not before. Applied here: `devtool-mcp` and `teamwiki-mcp` are correctly *born* in their final SDKs (their demands are iteration and stack-fit, which the final SDK provides), while `logsearch-mcp` is the one candidate that may legitimately start life as a Python prototype — its tool surface and schemas proven quickly, then ported to rmcp once the interface stabilizes.

**Grading:** 3 pts per server (SDK 1 + two evidence-based reasons 2), with the "gives up" worth 0.5 of each server's reasons; 1 pt for the closing position correctly applied (including the logsearch prototype nuance). Deduct for unsupported assertions (e.g., "Rust is more secure") or for choosing Rust for the dev tool on performance grounds.
**Lesson:** `seasons/season-03/lessons/03-12-sdk-comparison-multi-server-patterns.md` §4.2 The comparison matrix; §4.7 The decision framework; `03-07-rust-sdk-rmcp.md` §14 Engineering Trade-offs.
