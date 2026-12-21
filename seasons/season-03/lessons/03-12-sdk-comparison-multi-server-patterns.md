# Chapter 03-12: SDK Comparison and Multi-Server Patterns

```
Chapter:      03-12
Title:        SDK Comparison and Multi-Server Patterns — Choosing Defensibly, Composing at Scale
Est. time:    5–7 hours
Prerequisites: Season 01 (tokens & context windows 01-11; function calling 01-14), Season 02 (full lifecycle; hosts/clients/servers 02-02), Season 03 chapters 03-01..03-11 (all three SDKs in evidence)
Lesson file:  seasons/season-03/lessons/03-12-sdk-comparison-multi-server-patterns.md
Exercises:    seasons/season-03/exercises/exercise-03-12.md
Quiz:         assessments/season-03/quizzes/quiz-03-12.md
SDK pins:     Python mcp 2.4.0 · TypeScript @modelcontextprotocol/server + client 2.6.0 · Rust rmcp 3.16.0 (all verified 2026-12-21)
Spec revision: 2026-07-28 (primary; 2025-11-25 interop)
```

## 1. Chapter Introduction

Season 03 has now put all three official SDKs in your hands: Python
(**mcp 2.4.0**), TypeScript (**@modelcontextprotocol/server + client
2.6.0**), and Rust (**rmcp 3.16.0**). Each chapter along the way made the
same move — map the SDK abstraction to the wire message you built by hand
in Season 02 — so by now you have something rare: *evidence*. You have
written the same tool in three macro/decorator systems, connected with
three clients, tested three ways. This chapter converts that evidence
into two deliverables you will use for the rest of your career:

1. **A comparison matrix** across the three SDKs — ergonomics, typing
   systems, performance characteristics, deployment artifacts, ecosystem
   maturity, hiring and team factors — where every cell is a doc-verified
   fact or a property you demonstrated, and nothing is folklore. Where the
   docs publish numbers (Python v2's throughput table) we quote them;
   where they publish none (rmcp) we say so and argue from properties.
2. **Multi-server composition patterns** — the client-side engineering
   that appears the moment one agent talks to two or more servers:
   namespacing tool names, tool selection under a context budget, and the
   aggregation/proxy pattern. This is the bridge to Season 08's agents:
   an agent with five servers and 200 tools cannot put 200 schemas in a
   context window and hope; the patterns here are how real hosts survive
   that arithmetic.

And tying both together: **a decision framework** — local CLI tool vs
shared service vs performance-critical path — that you can defend in a
design review with citations, not vibes.

> **Doc sources for this chapter** (local corpus, downloaded 2026-12-21):
> Python: `py/docs_whats-new.md` (the v2 throughput table, dispatcher),
> `py/docs_get-started_*.md`, `py/docs_client_*.md`, `py/docs_run_*.md`.
> TypeScript: `ts/docs_get-started_first-server.md`, `first-client.md`,
> `packages.md`, `ts/docs_clients_connect.md`, `calling.md`, `caching.md`,
> `middleware.md`, `tasks.md`, `events.md`,
> `ts/docs_migration_support-2026-07-28.md`, `ts/docs_migration_index.md`.
> Rust: `rust/README.md`, `rust/crates_rmcp_README.md`,
> `rust/crates_rmcp-macros_README.md`. Every claim below is quoted or
> paraphrased from those files; where a claim is inference, it is marked.

## 2. Learning Objectives

After completing this chapter you can:

1. Fill every cell of the three-SDK comparison matrix with evidence:
   server-side ergonomics (`@mcp.tool()` vs `registerTool` + Zod vs
   `#[tool]` + `Parameters<T>`), schema derivation (type hints vs Standard
   Schema vs schemars), client shape (one-object `Client` vs
   `connect()`-based `Client` vs `serve_with_lifecycle`), and testing
   (in-process `Client(mcp)` vs `InMemoryTransport.createLinkedPair()` vs
   the `transport-worker` feature).
2. State the performance evidence honestly: Python v2's published numbers
   (960 calls/s default, 1,230 with `stateless_http=True,
   json_response=True`, with the caveat that "the more time your tool
   itself takes, the smaller the speedup"), TypeScript's published knobs
   (`listMaxPages`, `resetTimeoutOnProgress`, `maxTotalTimeout`), and
   Rust's properties-only case (single static binary, no runtime, no GC —
   with no published benchmarks).
3. Compare deployment artifacts: a Python process + `uv` environment
   (with `mcp dev`/`run`/`install` pinning), a Node 20+ ES-modules
   package (with the v1 SDK on bugfix-only until ≥ 2027-01-27), and a
   single static Rust binary (with feature-gated transports and a
   deliberate non-goal: no legacy HTTP+SSE).
4. Compose multiple servers correctly: one client per server (the 1:1
   rule), namespaced tool indices (`server.tool`), per-server policy
   (timeouts, cache modes, era pins), and discovery caching with
   `prior_discover` / `prior: { kind: 'modern', discover }`.
5. Manage the context budget: estimate the token cost of tool schemas
   (Season 01's 01-11 arithmetic), select the subset of tools a task
   needs, and apply progressive disclosure instead of dumping every
   schema into the prompt.
6. Build the aggregation pattern: one MCP server that fronts several
   upstream servers, forwarding calls with namespacing — and name the
   ecosystem precedent (the rmcp README's "Built with rmcp" list includes
   gateways and "Unify meta tools" projects doing exactly this).
7. Apply the decision framework — local CLI tool vs shared service vs
   performance-critical path — and defend each choice with at least two
   cited facts plus one team factor.

## 3. Prerequisites

- **Season 01**: tokens and context windows (`01-11`) — the budget
  arithmetic; function calling and tool schemas (`01-14`).
- **Season 02**: hosts, clients, servers (`02-02`) — who composes whom;
  the full lifecycle (`02-04`..`02-12`).
- **Season 03**: chapters 03-01..03-11 — you have used all three SDKs;
  03-08's `ClientManager` is this chapter's starting point.
- One machine with Python 3.12, Node 20+, and a Rust toolchain if you
  want to run all three examples; each example also stands alone. No paid
  APIs.

## 4. Theory: Detailed Explanation

### 4.1 The three SDKs at a glance

The pinned facts first. Python: `mcp` 2.4.0, requires Python ≥ 3.11,
installed `uv add "mcp[cli]"` — the `cli` extra brings `mcp dev` / `mcp
run` / `mcp install`. TypeScript: v2 is **split packages** —
`@modelcontextprotocol/server` and `@modelcontextprotocol/client` at 2.6.0
— while "v1 `@modelcontextprotocol/sdk` is legacy, bugfix-only until ≥
2027-01-27" ([SEASON03-VERIFIED-FACTS]; ts migration docs). Node 20 or
later, "the SDK ships ES modules only." Rust: `rmcp` 3.16.0, `cargo add
rmcp --features server`, two crates (`rmcp` + `rmcp-macros` behind the
default `macros` feature).

All three implement the same `2026-07-28` protocol with `2025-11-25`
interop — so the comparison is never about *capability reach*; it is
about how each SDK spends your time, your tokens, and your machine.

### 4.2 The comparison matrix

Every cell cites its source; "property" means a language/runtime fact, not
a doc claim.

| Axis | Python `mcp` 2.4.0 | TypeScript `@modelcontextprotocol/*` 2.6.0 | Rust `rmcp` 3.16.0 |
|---|---|---|---|
| **Server ergonomics** | `@mcp.tool()` on plain functions; "name from function name, description from docstring, input schema from type hints" | `server.registerTool(name, {description, inputSchema}, handler)`; "the only schema you write" is a Zod (v4)/Valibot/ArkType schema | `#[tool_router(server_handler)]` + `#[tool(description=...)]` + `Parameters<ArgsStruct>`; two-block form when stacking capabilities |
| **Schema derivation** | Pydantic v2 type hints → JSON Schema 2020-12 | Standard Schema libraries → JSON Schema; the SDK "derives the JSON Schema the model sees, validates arguments before your handler runs, and infers the handler's argument types" | `schemars` derive → JSON Schema 2020-12; "field names, field types, and field documentation" only — type name/docs ignored |
| **Typing system** | Runtime-validated (pydantic); type checkers see hints, not generated schemas | Compile-time inference from the schema into handler args | Compile-time: `Parameters<T>` deserialization; the error split (`CallToolResult` vs `McpError`) is a *type* |
| **Error taxonomy** | `ToolError` (model reads) vs `MCPError` (protocol) vs crash (sanitized) | `isError: true` results vs thrown protocol errors; "Only protocol-level failures — unknown tool, timeout — throw" | `Ok(CallToolResult::error)` vs `Err(McpError)`; "clients render these opaquely" |
| **Client shape** | One object: `async with Client(x)`; transport resolved by argument type; era via `mode=` | `new Client({name, version})` + `connect(transport)`; era via `versionNegotiation`; `getProtocolEra()` | `serve()` (legacy) or `serve_with_lifecycle(Discover/Auto)`; `ClientLifecycleMode` enum |
| **In-process testing** | `Client(mcp)` — "no subprocess, no port, nothing on a wire"; the SDK's own docs are tested this way | `InMemoryTransport.createLinkedPair()` — "links a `Client` and an `McpServer` inside one process"; for 2026-era behavior, drive `createMcpHandler`'s fetch directly | `transport-worker` feature — "for embedding or testing without real I/O" |
| **Performance evidence** | Published: 960 calls/s default, 1,230 with `stateless_http=True, json_response=True` (v1: 670/550); caveat: "The more time your tool itself takes, the smaller the speedup" | No published numbers; documented knobs: `listMaxPages` (64), `resetTimeoutOnProgress`, `maxTotalTimeout`, response cache (512 `resources/read` entries default) | No published numbers; properties: no runtime, no GC, feature-gated transports, 16-concurrent-POST client limit |
| **Deployment artifact** | A process + Python ≥ 3.11 env; `mcp dev`/`run`/`install` pin the spawned env to your SDK version; ASGI app (`streamable_http_app()`) mounts into uvicorn/FastAPI | Node 20+ ES-modules package; middleware adapters: `@modelcontextprotocol/node`, `/express`, `/fastify`, `/hono`; `serveStdio` / `createMcpHandler` entries | One static binary; `StreamableHttpService` is a Tower service on any axum/hyper router; no legacy HTTP+SSE transport (deliberate) |
| **Ecosystem maturity** | Largest docs corpus (46 files); `Resolve` dependencies; OTel spans on by default; tasks extension "not implemented yet" in this SDK | Split-package v2 with v1 bugfix-only until ≥ 2027-01-27; experimental extensions shipped (Tasks client ext, Events ext SEP-3415 beta); `withLogging`/`withOAuth` middleware | Youngest; feature-flag surface; the README's "Built with rmcp" list (gateways, storage, desktop automation) is real but smaller |
| **Hiring/team factors** | Fastest iteration; most common skill set; proc-macro-free debugging | Frontend/full-stack teams already in Node; schema-in-code (Zod) matches app-side validation habits | Scarcest skill; compile-time guarantees; iteration cost highest |

Reading the matrix honestly: **capability is not the differentiator** — all
three speak both eras, cache, subscribe, and do MRTR. The differentiators
are *where the schema lives* (hints vs schema-library vs struct), *what
the compiler enforces*, and *what you ship*.

### 4.3 Performance, stated carefully

The only published throughput numbers in the corpus are Python's
([py/docs/whats-new.md]):

| Server settings | v1.30.0 | v2.4.0 | Speedup |
| --- | --- | --- | --- |
| Defaults | 670 calls/s | 960 calls/s | 1.4x |
| `stateless_http=True, json_response=True` | 550 calls/s | 1,230 calls/s | 2.2x |

"These numbers are from one local client calling a tool that adds two
integers, with protocol version 2025-11-25. The more time your tool itself
takes, the smaller the speedup." That caveat is the whole honest story:
SDK overhead is a floor, and any real tool (a DB query, an HTTP call)
dwarfs it. TypeScript's docs publish no numbers but expose the knobs that
shape tail behavior (`resetTimeoutOnProgress` restarting the request
timeout per progress update, `maxTotalTimeout` as the absolute cap,
`listMaxPages` capping pagination walks). Rust's docs publish no numbers
either; the case is properties — no interpreter, no GC pauses, a static
binary — which matter most in the *many-idle-subprocesses* stdio pattern
and the *edge-gateway* HTTP pattern, and matter least when the tool's own
I/O dominates. **Any comparison that quotes a number without its
measurement context is folklore; do not repeat it.**

### 4.4 Multi-server composition: the 1:1 rule, then the fan-out

Season 02's rule — a connection is a session is a server — becomes, in SDK
terms, **one client per server**. The Python transports page makes the
multi-user version explicit ("give each user their own `Client`... They
can still share one **connection pool**"), and 03-08's `ClientManager`
generalized it to multi-*server*: a registry of servers, each with its own
`Client`, era, timeout budget, and cache policy. The TypeScript mirror is
structural: "A **client** holds one connection to one server" — so a
TS host composes the same way, N `Client` instances over N transports.

What the manager owns (recap, now as the *composition layer*):

- **Discovery caching**: Python `prior_discover=` (zero negotiation round
  trips on reconnect); TS `prior: { kind: 'modern', discover }` on
  `connect()` — "persistable with `JSON.stringify` and usable on a later
  connect" — and `getDiscoverResult()` to tell the eras apart ("Present, it
  is the modern-era `DiscoverResult`... Absent on a connected client, the
  era is legacy").
- **Per-server timeout policy**: Python `read_timeout_seconds` per client
  and per call; TS `timeout` per request plus `maxTotalTimeout`; both
  because a hung server must not stall the agent turn.
- **Namespacing**: the manager's index maps `server.tool` → (client,
  tool) — the subject of §4.5.

### 4.5 Namespacing and tool selection under a context budget

Two servers both expose `search`. The protocol gives you no namespace
mechanism — `tool.name` is a bare string per server — so *the host owns
naming*. The minimal discipline: prefix at registration time
(`github.search`, `docs.search`), keep the mapping in one index, and
refuse duplicate names loudly rather than silently shadowing one.

But namespacing is the easy half. The hard half is **the context
budget**. Season 01's `01-11` arithmetic: every tool you expose to the
model costs tokens — its name, description, and full `inputSchema` live
in the prompt. Five servers × forty tools × a few hundred tokens per
schema is *tens of thousands of tokens* before the user has said
anything. The composition patterns, in order of escalation:

1. **Static filtering.** Expose only the tools a task profile needs. The
   manager holds the full index; the *profile* (per agent, per workflow)
   names the subset that reaches the prompt. This is configuration, not
   code.
2. **Progressive disclosure.** Don't put schemas in the system prompt at
   all; give the model a small set of *meta-tools* (`list_tools_for`,
   `search_tools`) whose results inject the relevant subset on demand.
   The rmcp README's ecosystem list shows this pattern shipping in
   products — MCPMate's "Unify meta tools to keep tool exposure, token
   use, and runtime state under control" — evidence that the pattern is
   load-bearing in the real world, not a lab curiosity.
3. **Description budgets.** A tool description is prompt engineering for
   a *machine* that must *choose correctly*: one sentence of what it
   does, one of when to use it, one of when not to. The TS docs make the
   instructions case explicitly: "`getInstructions()` is the server's
   usage guide for the model — put it in the system prompt" — the same
   discipline, one level up.
4. **Selection metrics.** Log which tools the model actually calls per
   task; tools that are exposed-but-never-called are budget waste —
   remove them from the profile. This is the Season 08 telemetry loop,
   seeded now.

The bridge to Season 08 is explicit: an agent is a *client manager plus a
selection policy plus a budget*. Everything else this season built —
era handling, caching, resilience, handles — is what makes that loop
*safe*; the budget is what makes it *possible*.

### 4.6 The aggregation pattern: one server, many upstreams

The inverse of the client manager: instead of N clients inside one host,
expose **one MCP server** whose tools front N upstream servers. The
gateway's tools are thin forwarders: validate, call the upstream client,
map the result. Why it exists:

- **One config for every host**: desktop apps and IDEs that accept one
  server get the whole fleet through it (the McpMux project in the rmcp
  ecosystem list — "configure MCP servers once... connect every AI client
  through a single encrypted local gateway" — is this pattern as a
  product).
- **Policy in one place**: auth, rate limits, audit, and the breaker from
  03-09 live in the gateway, not in every host.
- **Context control**: the gateway can curate which upstream tools it
  re-exposes — the selection policy of §4.5, applied server-side.

The costs, both real: it is a *proxy*, so every hop adds latency and a
failure mode (the gateway is now the single point your breaker protects);
and tool identity is *double-namespaced* (`gateway.upstream.tool`), which
the docs' naming discipline must survive. Build it only when the
one-config win or the policy win is real; otherwise the client manager
does the same job with less machinery.

### 4.7 The decision framework

Three deployment profiles, each with the SDK the evidence supports and the
facts that decide it:

**Profile 1 — the local CLI tool** (a stdio server a host spawns per
session, on machines you do not control). Deciding facts: the artifact
must run *somewhere you have never been*; stdio is the transport;
iteration is daily. Python wins the default: `mcp dev`'s Inspector loop,
schema-from-hints, `mcp install` for host registration, and the host
only needs a Python runtime — which the major desktop hosts already
assume. Rust wins the edge cases: "a single static binary" for hosts with
no runtime guarantee, the flat footprint for many-idle-subprocesses.
TypeScript wins where the tool is *of* the Node ecosystem (a `npm`
wrapper, a repo-local script).

**Profile 2 — the shared service** (one endpoint, many clients, behind a
load balancer, mixed eras). Deciding facts: statelessness (any worker —
all three SDKs serve `2026-07-28` statelessly), mounting into an existing
stack, and team ownership. Python: `streamable_http_app()` mounts into
FastAPI/Starlette with the documented lifespan rule; OTel spans on by
default. TypeScript: `createMcpHandler` is "web-standards-only (`{ fetch,
close, notify, bus }`)" with adapters for Node frameworks — the natural
choice when the service lives inside an existing Node/edge deployment.
Rust: the Tower service in an existing axum gateway. The tiebreaker is
*which team runs the process*, not the SDK.

**Profile 3 — the performance-critical path** (edge gateways, high fan-out,
strict latency budgets). Deciding facts: the published numbers say
Python's overhead is a floor that real tools dwarf — so "performance-
critical" must mean *the SDK's own overhead matters*, which narrows to:
per-request overhead at high RPS, memory across many idle processes, GC
pauses. That is Rust's property case (no runtime, no GC, static binary)
— with the honest caveat that rmcp publishes no benchmarks and your
workload must be measured, not assumed. If the tool's time is I/O (nearly
always), Profile 3 collapses into Profile 2 and the team factor wins
again.

**The framework in one sentence each:**

1. *Local CLI*: optimize for iteration and the host's runtime → Python
   default, Rust when the host has no runtime.
2. *Shared service*: optimize for the team that runs it → whichever SDK
   that team already operates; all three are stateless-correct.
3. *Performance-critical*: optimize only where SDK overhead is provably
   the bottleneck → measure first; Rust is the candidate, not the
   default.

And the meta-rule from 03-07, restated as policy: **prototype in the
SDK with the fastest loop; port only when a profile above demands it.**

## 5. Fundamental Concepts

- **Capability parity, experience divergence** — all three SDKs speak
  both eras; they differ in where the schema lives, what the compiler
  checks, and what you deploy.
- **Schema derivation per ecosystem** — type hints (pydantic) vs Standard
  Schema (Zod/Valibot/ArkType) vs struct derive (schemars); all emit
  JSON Schema 2020-12.
- **The error taxonomy is universal** — tool errors the model reads vs
  protocol errors the host handles; each SDK encodes it differently
  (exceptions vs `isError` vs `Result` types).
- **One client per server** — the composition rule; managers compose
  clients, gateways compose servers.
- **Namespacing is host-owned** — `server.tool` prefixes at registration;
  no protocol mechanism, so make it a discipline.
- **The context budget** — tool schemas are prompt tokens; selection,
  progressive disclosure, and description budgets are host duties.
- **Progressive disclosure** — meta-tools that inject tool subsets on
  demand instead of pre-loading every schema.
- **The aggregation pattern** — one server fronting N upstreams for
  one-config deployment and centralized policy; a proxy with proxy costs.
- **Evidence-based choice** — cite the doc, the number and its context,
  or the demonstrated property; never folklore.

## 6. Technical Architecture

The composition space, from host to gateway:

```
 Option A: the client manager (in-host composition)   [03-08 + §4.4]
 ┌──────────────────────────────────────────────────────────────┐
 │ Agent core: task → tool selection (budget-aware) → call       │
 │      │                                                        │
 │ ClientManager                                                 │
 │   "github" ── Client ── era: 2026-07-28, timeout 10s          │
 │   "ci"     ── Client ── era: pinned + prior_discover           │
 │   "fsops"  ── Client ── stdio subprocess, env allow-list       │
 │   index: github.create_issue → (client, tool)                 │
 │   policy: per-server timeouts, cache modes, breakers [03-09]   │
 └──────────────────────────────────────────────────────────────┘

 Option B: the aggregation gateway (server-side composition)      [§4.6]
 ┌──────────────────┐        ┌──────────────────────────────────┐
 │  any MCP host   │        │  Gateway server (one config)    │
 │  (desktop, IDE) │──────▶ │  tools: github.*, ci.*, fsops.* │
 └──────────────────┘        │   └─ thin forwarders ──▶ N upstream │
      one config             │   policy: auth, limits, audit,   │
                             │           breaker, selection      │
                             └──────────────────────────────────┘
```

The budget arithmetic that drives selection (§4.5):

```
 exposed tools = Σ servers (tools_i × schema_tokens_i)
 e.g. 5 servers × 40 tools × ~300 tokens/schema ≈ 60k tokens of context
      before the user speaks.

 policy ladder:
  1. static profile: expose the 12 tools this task needs   (−70%)
  2. progressive disclosure: 3 meta-tools + on-demand     (−95%)
  3. description budgets + never-called pruning            (ongoing)
```

## 7. Internal Execution Details

- **Python's `mcp dev`/`install` pin the spawned environment** — the
  Inspector tests your pin, not the newest release; the same pinning is
  *not* documented for TS/Rust tooling, whose equivalents are plain
  `npx`/`cargo run`.
- **TS's stdio era probe spawns a sibling process** — "the probe runs on a
  short-lived **sibling process** spawned from the same parameters (its
  stderr is discarded, and it is reaped once the era is known): some
  stdio servers exit on any pre-`initialize` request — servers built on
  the official Rust SDK, rmcp, behave this way" ([ts migration docs]).
  A cross-SDK fact with operational teeth: *a TS client probing an rmcp
  stdio server must not spend the caller's one child process* — and the
  SDK handles it for you.
- **Python's dispatcher cancels handlers on timeout** — the v2 engine is
  "what makes... a timed-out client request now actually cancels the
  server-side handler"; the TS docs describe aborting an in-flight
  request closing the SSE stream on modern connections; rmcp's client
  "stops a queued or active POST immediately" on cancellation. Same
  protocol rule, three implementations.
- **Pagination caps align by design** — rmcp's `DEFAULT_LIST_ALL_MAX_PAGES`
  is 64, "matching the TypeScript SDK's `listMaxPages`"; Python's
  `list_all_tools` loops to `next_cursor is None` (its `MCPServer` returns
  one page). Interop detail: a pathological server hits the cap
  differently per SDK (`ServiceError::ListPaginationExceeded` vs
  `SdkError LIST_PAGINATION_EXCEEDED` vs an unbounded loop).
- **Cache defaults differ in the details** — Python: on by default,
  `default_ttl_ms=0` (hint-less servers see identical traffic), 24 h
  TTL cap, no coalescing, no stale-if-error. TS: "every `Client` holds a
  response cache", in-memory store "holding at most 512 `resources/read`
  entries", same 24 h cap. rmcp: on by default, positive-`ttlMs`-only,
  *stale-on-error serving by default* — the one behavioral divergence
  worth memorizing (03-07 §4.7).
- **The v1 TS SDK is on a clock** — "bugfix-only until ≥ 2027-01-27":
  a fleet still on `@modelcontextprotocol/sdk` has a migration deadline,
  which is itself a comparison factor (Python's v1 "moves to maintenance,
  keeps getting critical fixes"; rmcp's 3.x migration guide exists for
  its own breaking changes).

## 8. Diagrams

**One tool, three SDKs** (the ergonomics row of the matrix, as code
shapes — full listing in §9.1):

```
 PYTHON                          TYPESCRIPT                    RUST
 @mcp.tool()                     server.registerTool(          #[tool(description="…")]
 def get_status(                   "get_status",              fn get_status(
     service: str,                  { inputSchema:               &self,
 ) -> Status:                        z.object({...}) },        Parameters(a):
     """Get a service's status."""    async ({service}) =>        Parameters<GetStatusArgs>)
 schema: from type hints             ({ content: […] })       ) -> CallToolResult
                                    schema: from the Zod        schema: from the struct
                                    schema you write            (schemars derive)

 iteration: edit → run             iteration: edit → tsx run   iteration: edit → cargo check
```

**The selection pipeline (Season 08's front door):**

```
 full index (N servers × M tools, namespaced)
        │
        ▼
 task profile (which servers does THIS task need?)
        │
        ▼
 budget check: Σ exposed schema tokens ≤ budget?
        │no ──▶ escalate: progressive disclosure (meta-tools)
        │yes
        ▼
 prompt: selected tools + server instructions
        │
        ▼
 telemetry: which tools were called? prune the never-called
```

**The decision framework:**

```
 what are you shipping?
        │
 ├── a local stdio tool a host spawns ──▶ who controls the host?
 │        │                                │ you/known runtime → Python (iteration)
 │        │                                │ no runtime guarantee → Rust (static binary)
 │        └── of the Node ecosystem ────────▶ TypeScript
 │
 ├── a shared HTTP service ──▶ which team runs the process?
 │        ├── Python team → mcp (ASGI mount, OTel default)
 │        ├── Node team   → TS (createMcpHandler + framework adapters)
 │        └── Rust team   → rmcp (Tower service in axum)
 │
 └── performance-critical ──▶ is SDK overhead PROVEN to matter?
         ├── no (tool is I/O-bound) → treat as shared service
         └── yes (measured)         → Rust, then re-measure
```

## 9. Code Examples

### 9.1 The same tool in all three SDKs

The matrix's ergonomics row, executable. Python (03-01..03-06 style):

```python
from mcp import Context
from mcp.server import MCPServer
from mcp.server.mcpserver.exceptions import ToolError

mcp = MCPServer("OpsPython")

@mcp.tool()
def get_status(service: str) -> dict[str, str]:
    """Get a service's current status."""
    if service not in SERVICES:
        raise ToolError(f"unknown service {service!r}; "
                        f"known: {', '.join(sorted(SERVICES))}")
    return SERVICES[service]
```

TypeScript (v2 packages, Zod v4 — the documented shape):

```typescript
import { McpServer } from '@modelcontextprotocol/server';
import * as z from 'zod/v4';

const server = new McpServer({ name: 'ops-ts', version: '1.0.0' });

server.registerTool(
    'get_status',
    {
        description: "Get a service's current status",
        inputSchema: z.object({
            service: z.string().describe('Service name, e.g. "api"')
        })
    },
    async ({ service }) => {
        if (!(service in SERVICES)) {
            return {
                content: [{ type: 'text',
                             text: `unknown service ${service}` }],
                isError: true
            };
        }
        return { content: [{ type: 'text',
                             text: JSON.stringify(SERVICES[service]) }] };
    }
);
```

Rust (rmcp 3.16.0 — the §03-07 split, one screen):

```rust
use rmcp::{handler::server::wrapper::Parameters, schemars, tool, tool_router};
use rmcp::model::{CallToolResult, ContentBlock};
use rmcp::ErrorData as McpError;

#[derive(Debug, serde::Deserialize, schemars::JsonSchema)]
struct GetStatusArgs {
    /// Service name, e.g. "api".
    service: String,
}

#[tool_router(server_handler)]
impl OpsRust {
    #[tool(description = "Get a service's current status")]
    async fn get_status(
        &self,
        Parameters(args): Parameters<GetStatusArgs>,
    ) -> Result<CallToolResult, McpError> {
        match status_of(&args.service) {
            Some(s) => Ok(CallToolResult::success(vec![ContentBlock::text(s)])),
            // The tool ran and missed → tool-level error the caller reads.
            None => Ok(CallToolResult::error(vec![ContentBlock::text(
                format!("unknown service {}", args.service),
            )])),
        }
    }
}
```

What to *notice*, because it is the whole comparison in one screen: the
schema lives in three places (hints / Zod / struct-derive); the
model-readable error is three shapes (`ToolError` / `isError: true` /
`CallToolResult::error`); and the amount of ceremony per tool is roughly
Python < TypeScript < Rust — which is the iteration-speed row, measured
in your own editor.

### 9.2 The budget-aware tool selector (the Season 08 front door)

Python, building on 03-08's `ClientManager`: a selection layer that
estimates schema tokens, filters by task profile, and escalates to
progressive disclosure when the budget busts.

```python
"""selector.py — namespaced index + context-budget selection."""
from __future__ import annotations

import json
from dataclasses import dataclass
from typing import Any

from mcp.types import Tool

# Season 01 (01-11) arithmetic, coarse and honest: ~1 token per 4 chars of
# serialized schema. Good enough to gate; never good enough to bill.
CHARS_PER_TOKEN = 4


def schema_tokens(tool: Tool) -> int:
    return len(json.dumps(tool.input_schema)) // CHARS_PER_TOKEN


@dataclass
class TaskProfile:
    """Which servers (and optionally which tools) THIS task needs."""
    servers: list[str]
    only_tools: set[str] | None = None   # None = all tools on those servers


@dataclass
class Selection:
    tools: dict[str, Tool]            # namespaced name -> tool
    estimated_tokens: int
    mode: str                         # "inline" | "progressive"


class ToolSelector:
    """Selects the tool subset that fits the context budget."""

    def __init__(self, manager, budget_tokens: int = 8_000) -> None:
        self._manager = manager
        self._budget = budget_tokens

    def select(self, profile: TaskProfile) -> Selection:
        candidates: dict[str, Tool] = {}
        for server in profile.servers:
            for tool in self._manager.tools_of(server):
                name = f"{server}.{tool.name}"
                if profile.only_tools is None or name in profile.only_tools:
                    candidates[name] = tool

        cost = sum(schema_tokens(t) for t in candidates.values())
        if cost <= self._budget:
            return Selection(candidates, cost, mode="inline")

        # Escalation: don't inline the schemas at all. Expose meta-tools
        # whose results inject subsets on demand (progressive disclosure).
        return Selection({}, cost, mode="progressive")

    def meta_tools(self, profile: TaskProfile) -> list[dict[str, Any]]:
        """The progressive-disclosure tool set: small, fixed cost."""
        return [
            {"name": "list_tools_for",
             "description": "List available tool names + one-line summaries "
                            "for this task; call before search_tools."},
            {"name": "search_tools",
             "description": "Given a need, return the 3-5 most relevant "
                            "tool schemas (full inputSchema included)."},
        ]
```

The two `mode`s are the policy ladder of §4.5 as code: `inline` puts the
selected schemas in the prompt; `progressive` puts two meta-tools there
and fetches schemas on demand. The `schema_tokens` estimate is
deliberately coarse — it gates a budget, it does not bill one.

### 9.3 The aggregation gateway: one server, N upstreams

The §4.6 pattern as a runnable skeleton: a gateway `MCPServer` whose tools
are generated forwarders over a `ClientManager`, with namespacing and
policy in one place.

```python
"""gateway.py — one MCP server fronting N upstream servers."""
from __future__ import annotations

from mcp import Client
from mcp.server import MCPServer
from mcp.types import CallToolResult, TextContent

from client_manager import ClientManager          # 03-08
from resilience import CircuitBreaker             # 03-09

gateway = MCPServer("OpsGateway")
manager = ClientManager()
BREAKERS: dict[str, CircuitBreaker] = {}


def register_upstream(name: str, target, *, idempotent_tools: set[str]) -> None:
    """Re-expose an upstream server's tools as gateway.<name>.<tool>."""
    manager.register(name, target)
    BREAKERS[name] = CircuitBreaker()

    async def _forwarder(tool_name: str, arguments: dict) -> CallToolResult:
        breaker = BREAKERS[name]
        if not breaker.allow():
            return CallToolResult(
                content=[TextContent(type="text",
                                     text=f"upstream {name!r} is circuit-open; "
                                          "retry shortly")],
                is_error=True)
        client = await manager.connect(name)
        result = await client.call_tool(tool_name, arguments)
        breaker.record(ok=not result.is_error)
        # Forward the result verbatim: the gateway is a proxy, not a
        # transformer — the model sees what the upstream meant.
        return result

    # Registration is dynamic: connect once, list once, generate one
    # forwarder per upstream tool, namespaced by the manager's index.
    import asyncio

    async def _register() -> None:
        await manager.connect(name)
        for tool in manager.tools_of(name):
            _expose(name, tool, _forwarder, idempotent_tools)

    asyncio.get_event_loop().create_task(_register())


def _expose(server_name: str, tool, forwarder, idempotent_tools: set[str]) -> None:
    """Wire one upstream tool as a gateway tool with the same schema."""
    # The gateway re-advertises the upstream's input_schema verbatim:
    # one source of truth, no drift. (A production gateway also strips
    # or rewrites upstream annotations it does not endorse.)
    from mcp.server.mcpserver.exceptions import ToolError

    async def handler(**kwargs):
        result = await forwarder(tool.name, kwargs)
        return result

    handler.__name__ = f"{server_name}_{tool.name}"
    handler.__doc__ = (tool.description or "") + f" [upstream: {server_name}]"
    gateway.add_tool(handler)


# The fleet, one config for every host:
# register_upstream("github", "https://mcp.internal.example.com/mcp",
#                   idempotent_tools={"list_repos"})
# register_upstream("ci", StdioServerParameters(command="ci-mcp"),
#                   idempotent_tools={"list_runs"})
```

Design notes, each traceable: the forwarder returns upstream results
verbatim (a proxy, not a transformer); the breaker is per *upstream*
(03-09's rule — one dead upstream must not stall the fleet); schemas are
re-advertised from the upstream's `tools/list` (one source of truth);
and the namespacing is the manager's `server.tool` convention, doubled at
the gateway boundary. The ecosystem precedent: the rmcp README's "Built
with rmcp" list — gateways ("systemprompt-template ... authentication,
authorisation, rate-limiting, audit trails"), desktop muxes ("McpMux ...
single encrypted local gateway"), and meta-tool products ("MCPMate ...
Unify meta tools to keep tool exposure, token use, and runtime state
under control") — is this pattern shipping.

## 10. Practical Engineering Scenarios

1. **The five-server agent.** Season 08's reference agent needs GitHub,
   CI, docs, DB, and ticketing. Build the `ClientManager` + `ToolSelector`
   stack (03-08 + §9.2); measure the naive all-tools prompt (~60k tokens)
   against the profiled selection; ship the delta as the design doc.
2. **The one-config mandate.** A support team wants every desktop host to
   reach the fleet without per-user server config. The aggregation
   gateway (§9.3) is the answer; the decision doc must own the proxy
   costs (latency, the gateway as a failure domain, double namespacing).
3. **The migration deadline.** A fleet on v1 `@modelcontextprotocol/sdk`
   (bugfix-only until ≥ 2027-01-27) must move to the split v2 packages.
   The plan: run the codemod, move imports to
   `@modelcontextprotocol/client` + `/stdio` subpaths, and re-run the
   03-11 pipeline against the packaged commands.
4. **The mixed-SDK fleet.** A TS host probes an rmcp stdio server: the
   probe "runs on a short-lived sibling process... some stdio servers exit
   on any pre-`initialize` request — servers built on the official Rust
   SDK, rmcp, behave this way." The SDK handles it; your *runbook* should
   know it — a "server exits on probe" incident is an era-detection
   artifact, not a crash.
5. **The benchmark review.** A vendor claims their Rust MCP gateway is
   "10x faster." Your review checklist: measurement context (the Python
   table's caveat — "the more time your tool itself takes, the smaller
   the speedup"), tool realism (add-two-integers is not your workload),
   and whether the comparison is SDK overhead or tool I/O. Evidence, not
   folklore — now on both sides of the table.

## 11. Common Mistakes

- **Choosing an SDK before the profile.** The framework runs
  artifact-first: who runs this, where, how often does it change.
  "Rust is fast" is not a profile.
- **Quoting benchmarks without context.** The Python numbers are "one
  local client calling a tool that adds two integers"; any number
  detached from its measurement is folklore.
- **Assuming capability gaps.** All three SDKs speak both eras, cache,
  subscribe, and do MRTR; the rmcp gaps that exist are documented
  (no legacy HTTP+SSE transport) and deliberate.
- **Silent name collisions in the index.** Two servers' `search` tools
  shadow each other; the manager must refuse duplicates loudly.
- **Dumping every schema into the prompt.** The budget arithmetic
  (§4.5) makes multi-server agents unusable before the first user turn;
  selection is not an optimization, it is a requirement.
- **Building the gateway reflexively.** The aggregation pattern adds a
  proxy; the client manager composes without one. Build the gateway for
  one-config or policy, not because "gateway" sounds serious.
- **Transforming results in the gateway.** A proxy that rewrites tool
  results breaks the upstream's contract with the model; forward
  verbatim or take ownership explicitly.
- **Forgetting the v1 clock.** TS v1 is bugfix-only until ≥ 2027-01-27;
  a fleet plan without that date is a fleet plan without an end.
- **Comparing teams out of the matrix.** "Which team runs the process"
  is the tiebreaker for Profile 2 — pretending otherwise produces the
  unmaintainable service the matrix warned about.

## 12. Security Implications

- **The gateway is a policy point — use it or lose it.** Auth, rate
  limits, audit, and the breaker belong in the aggregation layer; a
  gateway that only forwards adds an attack surface and no control.
- **Double namespacing is an authorization surface.** `gateway.upstream.tool`
  means the gateway's tool-level authz must track the upstream mapping;
  a renamed upstream tool silently bypasses a gateway rule keyed on the
  old name.
- **Progressive disclosure is also least-exposure.** Fewer schemas in the
  prompt is fewer capabilities the model can be *prompt-injected into
  calling*; selection is a security control, not just a budget one.
- **Cache partitions follow the composition.** One manager, many
  principals: per-user clients with per-principal `partition` (03-08) —
  the multi-server version of "a resource read for Alice can be served
  to Bob."
- **The sibling-probe detail is a trust boundary note.** The TS client's
  era probe deliberately does not spend "the caller's one child process"
  on a server that might exit; cross-SDK behavior at the trust boundary
  (what a probe may cause) is documented, and your runbook should
  match it.
- **Ecosystem lists are references, not endorsements.** The rmcp "Built
  with rmcp" projects evidence patterns; vet any you adopt (the README
  itself is a list, not a security review).

## 13. Performance Considerations

- **SDK overhead is a floor, not a ceiling.** The published Python table
  plus its caveat define the model: overhead matters at high RPS with
  trivial tools, and vanishes under real I/O. Measure your mix before
  choosing on performance.
- **The budget is the performance story for agents.** A 60k-token tool
  prompt costs more wall-clock and money than any SDK choice in the
  matrix; the selector (§9.2) is the highest-leverage optimization in
  this chapter.
- **Discovery caching compounds per server.** `prior_discover` (Python)
  and the cached discover verdict (TS) remove one probe per cold start
  per server — multiplied by fleet size and restart frequency.
- **Pagination caps bound pathological peers.** 64 pages (TS `listMaxPages`,
  rmcp `DEFAULT_LIST_ALL_MAX_PAGES`) turn a runaway cursor into an error;
  Python's loop is unbounded against a pathological server — a real
  difference worth a test in a gateway.
- **Gateway hop cost.** One extra process per call: measure it, and put
  the breaker where the hop is (03-09), so the proxy's failure mode is
  fail-fast, not stall.
- **Cache default divergence.** rmcp serves stale-on-error by default;
  Python and TS do not. In a mixed-SDK fleet, a backend blip surfaces
  differently per client — normalize with
  `with_serve_stale_on_error(false)` where consistency matters.

## 14. Engineering Trade-offs

- **Client manager vs aggregation gateway.** Manager: in-host, no extra
  process, per-host config, host-side policy. Gateway: one config for
  every host, centralized policy, but a proxy (latency, failure domain,
  double namespacing). Compose clients by default; build the gateway when
  one-config or centralized policy is the requirement.
- **Inline schemas vs progressive disclosure.** Inline: deterministic,
  one round trip, expensive in tokens. Progressive: cheap prompts,
  extra tool calls and a selection step the model can get wrong. Start
  inline with a strict profile; escalate when the arithmetic forces it.
- **Schema-in-code (Zod) vs schema-from-hints (pydantic) vs
  schema-from-struct (schemars).** Zod is explicit and shared with app-side
  validation; hints are least ceremony and drift-free with the function;
  struct-derive is compile-checked and the only one where the *error
  taxonomy* is also a type. None is wrong; they optimize different
  reviewers (runtime, author, compiler).
- **Performance-critical as a profile.** Rust's property case is real
  but narrow; the honest trade is iteration cost (compile loops, scarcer
  hiring) against a floor most workloads never touch. The framework's
  "measure first" is not caution — it is the whole decision.
- **v1 stability vs v2 features.** TS v1 is bugfix-only with a date;
  Python v1 "moves to maintenance"; both v2s implement the 2026-07-28
  revision. Staying on v1 buys nothing but time — and the date is
  published.

## 15. Official References

All URLs accessed 2026-12-21. Local copies verified against the SDK doc
corpus downloaded the same day.

- Python SDK (v2 tour, throughput table, dispatcher):
  https://github.com/modelcontextprotocol/python-sdk — local:
  `.../mcp-sdks/py/docs_whats-new.md` and the client/server pages cited
  across Season 03.
- TypeScript SDK (v2 packages, first server/client, migration):
  https://github.com/modelcontextprotocol/typescript-sdk — local:
  `.../mcp-sdks/ts/docs_get-started_first-server.md`,
  `first-client.md`, `packages.md`,
  `docs_migration_support-2026-07-28.md`, `docs_migration_index.md`,
  `docs_clients_*.md`.
- Rust SDK (rmcp): https://github.com/modelcontextprotocol/rust-sdk —
  local: `.../mcp-sdks/rust/README.md`,
  `crates_rmcp_README.md`, `crates_rmcp-macros_README.md`.
- MCP specification, rev `2026-07-28`:
  https://modelcontextprotocol.io/specification/2026-07-28
- MCP Tasks extension (SEP-2663):
  https://modelcontextprotocol.io/extensions/tasks/overview
- MCP Events extension (SEP-3415, Beta — the TS docs' experimental
  extension): https://github.com/modelcontextprotocol/ext-events
- Zod (the TS docs' schema-library example): https://zod.dev
- schemars (rmcp's schema generation): https://docs.rs/schemars
- MCP Inspector: https://github.com/modelcontextprotocol/inspector

## 16. Practical Exercises

Work the exercises in `seasons/season-03/exercises/exercise-03-12.md`:

1. Build the three-SDK comparison on your own machine: the same tool in
   Python, TS, and Rust, each driven by the Inspector.
2. Build the budget-aware selector and measure the token delta on a
   five-server fleet.
3. Build the aggregation gateway with per-upstream breakers and verbatim
   forwarding.
4. **Debug**: diagnose a mixed-SDK fleet where the gateway stalls, the
   probe kills a child, and the cache serves stale.
5. **Design**: the SDK decision memo for a real three-service fleet,
   defended with citations.

## 17. Knowledge Review

**Q1. All three SDKs implement the same protocol. What actually differs,
and what is the evidence hierarchy for comparing them?**
A1. Capability reach is not the differentiator — all three speak
`2026-07-28` with `2025-11-25` interop, cache, subscribe, and do MRTR.
The differences are where the schema lives (type hints vs Standard Schema
libraries like Zod vs struct-derive via schemars), what the compiler
enforces (rmcp's error taxonomy is a `Result` type; TS infers handler
args from the schema; Python validates at runtime), and what you deploy
(a Python process, a Node 20+ ES-modules package, a static binary). The
evidence hierarchy: published numbers with their measurement context
(Python's 960/1,230 calls/s table and its "the more time your tool itself
takes, the smaller the speedup" caveat) > documented properties (Rust: no
runtime, no GC; feature-gated transports) > demonstrated behavior from
your own Season 03 work > nothing. A number without context is folklore.

**Q2. State the three deployment profiles and their deciding facts.**
A2. Local CLI tool (stdio, host-spawned): optimize for iteration and the
host's runtime — Python by default (`mcp dev`'s Inspector loop,
schema-from-hints, `mcp install`), Rust when the host guarantees no
runtime (single static binary), TS when the tool is of the Node
ecosystem. Shared service (one endpoint, many clients, mixed eras):
statelessness is table stakes (all three serve `2026-07-28` statelessly);
the tiebreaker is which team runs the process — Python's ASGI mount,
TS's `createMcpHandler` with framework adapters, rmcp's Tower service.
Performance-critical: only where SDK overhead is *proven* to matter —
measure first; Rust is the candidate, not the default, and rmcp
publishes no benchmarks.

**Q3. Why is namespacing the host's job, and what is the minimal
discipline?**
A3. Because the protocol's `tool.name` is a bare string per server —
there is no namespace mechanism — two servers can both expose `search`,
and nothing at the wire level disambiguates. The minimal discipline:
prefix at registration time (`github.search`, `docs.search`), keep the
mapping in one index (`namespaced → (client, tool)`), and refuse
duplicate names loudly rather than silently shadowing. The 03-08
`ClientManager` index is the reference implementation.

**Q4. What is the context-budget problem, and what is the policy ladder?**
A4. Every exposed tool costs prompt tokens: name, description, and full
`inputSchema` live in the context. Five servers × forty tools × a few
hundred tokens per schema is tens of thousands of tokens before the user
speaks. The ladder: (1) static filtering — expose only the tools a task
profile needs; (2) progressive disclosure — don't inline schemas at all;
give the model a few meta-tools (`list_tools_for`, `search_tools`) that
inject relevant subsets on demand (the rmcp ecosystem's "Unify meta tools"
products are this pattern shipping); (3) description budgets — one
sentence each of what/when/when-not; (4) telemetry — prune tools that are
exposed but never called. Selection is a requirement, not an
optimization.

**Q5. When should you build an aggregation gateway instead of composing
clients, and what does it cost?**
A5. Build it when one of two wins is real: one-config deployment (every
desktop/IDE host reaches the whole fleet through a single server entry —
the McpMux-style product pattern) or centralized policy (auth, rate
limits, audit, breakers in one place instead of every host). The costs:
it is a proxy — one extra hop of latency per call; the gateway becomes a
failure domain your breakers must protect; tool identity is
double-namespaced (`gateway.upstream.tool`), so gateway authz keyed on
names must track upstream renames; and a gateway that only forwards
without enforcing policy adds attack surface and no control. Otherwise,
the client manager composes the same fleet with less machinery.

## 18. Chapter Examination

Take the chapter quiz: `assessments/season-03/quizzes/quiz-03-12.md` (10
questions: matrix cells and their sources, the performance-evidence
hierarchy, the three profiles and tiebreakers, namespacing discipline,
the budget arithmetic and policy ladder, gateway trade-offs, the v1
deadline, the sibling-probe detail). Then: Season 03 is complete — the
SDK layer is yours, in three languages, with the wire underneath it
always in view. Season 04 (and the agent builds of Season 08) start from
the composition layer you built in this chapter.
