# Season 03 — Professional MCP Server Engineering

> **Status:** complete — produced, validated, reviewed, approved (2026-12-21) · **Chapters:** 12 · **Estimated effort:** ≈ 75 h of chapters + 12–16 h project + 2–4 h exam · **Primary languages:** Python, TypeScript, Rust
> **Prerequisites:** Season 02 complete — especially 02-04 (lifecycle and negotiation), 02-05 (tools), 02-09 (MRTR), 02-11 (transports). You must have built the Raw MCP server and client by hand before this season makes sense.
> **Pinned SDK versions (verified 2026-12-21):** Python `mcp` **2.4.0** · TypeScript `@modelcontextprotocol/server` / `client` **2.6.0** · Rust `rmcp` **3.16.0**. Labs record these at install time.
> **Target revision:** MCP `2026-07-28`, with the `2025-11-25` legacy path taught wherever the SDKs serve it (which they all do, differently — that difference is a chapter).

---

## Mission

Season 02 ended with you owning the MCP wire: a dispatcher, both eras of the lifecycle, both transports, and a client with a pending-request table — all hand-built from JSON-RPC 2.0 upward. Season 03 is where you stop writing the wire by hand and start operating the machinery everyone else uses. The mission, in one sentence:

> **Master the three official SDKs — Python `mcp` v2, the split TypeScript v2 packages, Rust `rmcp` — as compilers for the protocol you implemented by hand in Season 02.**

The framing matters, so it is the season's first-class artifact. An SDK is not a convenience wrapper; it is a **compiler**. Your input is idiomatic application code — a type-hinted function, a Zod schema, a `#[tool]`-annotated method — and its output is the exact wire behavior you built manually in Season 02: the `tools/list` entry, the JSON Schema, the validation pass, the `_meta` envelope, the era probe, the sealed `requestState`. The complete mapping lives in [`architecture/01-sdk-mapping-table.md`](architecture/01-sdk-mapping-table.md) and every chapter consults it.

Four commitments define the season:

1. **Every abstraction is mapped to the wire.** No SDK feature is taught as magic. `@mcp.tool()` is taught as *schema generation + `tools/list` + `tools/call` dispatch + validation + error wrapping*. `Client` is taught as *your Season 02 pending-request table, plus `_meta` injection, plus era detection, plus a response cache*. When an SDK lies to you — and every abstraction hides a failure mode — you will recognize which wire obligation it mis-served, because you wrote that obligation yourself.
2. **Three SDKs, one protocol.** Python for depth (five chapters), TypeScript and Rust for breadth (one each), then client engineering, failure handling, state, testing, and finally a comparison chapter that states plainly when each SDK wins. All three implement the same `2026-07-28` revision — and each makes a different default era decision, which you will be quizzed on.
3. **Production posture, not demo posture.** The season teaches the parts that break at 3 a.m.: the two error channels, timeouts and retries, cancellation that actually reaches your handler, per-worker `requestState` keys, subscription buses across replicas, the Host allowlist that rejects every request the moment you deploy behind a real hostname.
4. **Offline-first, no paid APIs, minimum hardware.** Every lab and the whole season project run on an 8–16 GB RAM laptop with no LLM, no cloud service, and no API keys. The SDKs' in-process test connections (`Client(mcp)`, `InMemoryTransport.createLinkedPair()`, rmcp's `transport-worker`) make most tests subprocess-free and port-free.

**Why this order matters:** Season 02 gave you the semantics; Season 03 gives you three industrial implementations of them. An engineer who has hand-built the protocol reads an SDK as a short step, not a leap — and can debug the SDK from the wire inward, which is the entire point of the mapping table.

---

## Learning outcomes

By the end of this season you can:

1. Explain the Python SDK v2 architecture — `MCPServer`, the decorator surface, the `Context`, the rebuilt low-level `Server`, the shared dispatcher engine — and map each abstraction to its wire output (03-01).
2. Engineer tools with Pydantic: type hints as the input schema, `Field` constraints as model-visible self-correction, `ToolError` vs `MCPError` as the two error channels, annotations and `instructions` as client hints (03-02).
3. Serve resources and RFC 6570 templates with import-time contract checks, publish change notifications through `subscriptions/listen`, and gate who may subscribe (03-03).
4. Expose prompts with arguments, multi-message rendering, embedded resources, and a `completion/complete` handler whose registration is the capability declaration (03-04).
5. Publish structured tool outputs: return annotations as `outputSchema`, the `{"result": ...}` wrapper rules, dual-channel `content`/`structuredContent`, and output validation as a data-integrity fence (03-05).
6. Build servers and clients with the split TypeScript v2 packages: `registerTool` with Standard Schema libraries, `serveStdio`, `createMcpHandler`, `versionNegotiation`, and the v1→v2 package split (03-06).
7. Build servers with Rust `rmcp`: the `#[tool_router]`/`#[tool]`/`#[tool_handler]` macro stack, schemars-derived JSON Schema 2020-12, Tower-service Streamable HTTP, and lifecycle modes (03-07).
8. Engineer the client side with the SDK `Client`s: connection lifecycle, era detection and discovery caching, request correlation, response caches, subscription streams, and the MRTR auto-loop (03-08).
9. Design failure behavior deliberately: tool errors vs protocol errors, `read_timeout_seconds` and request timeouts, retry safety, cancellation semantics per transport and per SDK (03-09).
10. Integrate state correctly: typed lifespans, per-call resolver graphs, database pools, thread-vs-event-loop rules, multi-worker `requestState` keys, and subscription buses across replicas (03-10).
11. Prove it works: the in-process test pattern in all three SDKs, scripted conversations inherited from Season 02, the MCP Inspector as an independent implementation, and conformance checks against the schema (03-11).
12. Choose defensibly: compare the three SDKs' typing systems, runtime models, era defaults, and deployment artifacts — and compose multiple servers behind one client with namespacing, selection, and budgets (03-12).

---

## The 12 chapters

Lesson files are relative to `seasons/season-03/`; labs are relative to the repository root. All quizzes live in `assessments/season-03/quizzes/`. Chapters 03-06 and 03-07 have **standalone projects instead of notebooks** — TypeScript and Rust code belongs in real project trees (`package.json`, `Cargo.toml`), not in notebook cells. Estimated hours include reading, lab work, and the quiz.

| Code | Chapter | Lesson file | Lab | Est. hours | Quiz |
|---|---|---|---|---|---|
| 03-01 | Python SDK v2 Architecture | `lessons/03-01-python-sdk-v2-architecture.md` | `labs/season-03/lab-03-01-python-sdk-first-server.ipynb` | 6 | `quiz-03-01.md` |
| 03-02 | Tool Engineering with Pydantic | `lessons/03-02-tool-engineering-pydantic.md` | `labs/season-03/lab-03-02-typed-tools-and-context.ipynb` | 7 | `quiz-03-02.md` |
| 03-03 | Resources, Templates, and Subscriptions | `lessons/03-03-resources-templates-subscriptions.md` | `labs/season-03/lab-03-03-resources-templates-subscriptions.ipynb` | 6 | `quiz-03-03.md` |
| 03-04 | Prompts and Completions | `lessons/03-04-prompts-and-completions.md` | `labs/season-03/lab-03-04-prompts-and-completions.ipynb` | 5 | `quiz-03-04.md` |
| 03-05 | Structured Tool Outputs | `lessons/03-05-structured-tool-outputs.md` | `labs/season-03/lab-03-05-structured-outputs.ipynb` | 6 | `quiz-03-05.md` |
| 03-06 | TypeScript SDK v2 | `lessons/03-06-typescript-sdk-v2.md` | `season-project/k8s-status-mcp/` (TS lab = fleet server) | 7 | `quiz-03-06.md` |
| 03-07 | Rust SDK: rmcp | `lessons/03-07-rust-sdk-rmcp.md` | `season-project/logsearch-mcp/` (Rust lab = fleet server) | 8 | `quiz-03-07.md` |
| 03-08 | MCP Client Engineering | `lessons/03-08-mcp-client-engineering.md` | `labs/season-03/lab-03-08-client-engineering.ipynb` | 7 | `quiz-03-08.md` |
| 03-09 | Errors, Timeouts, Retries, and Cancellation | `lessons/03-09-errors-timeouts-retries-cancellation.md` | `labs/season-03/lab-03-09-errors-timeouts-retries.ipynb` | 6 | `quiz-03-09.md` |
| 03-10 | Concurrency, State, and Database Integration | `lessons/03-10-concurrency-state-database-integration.md` | `labs/season-03/lab-03-10-database-backed-tools.ipynb` | 7 | `quiz-03-10.md` |
| 03-11 | Testing, Debugging, Inspector, and Conformance | `lessons/03-11-testing-debugging-inspector-conformance.md` | `labs/season-03/lab-03-11-testing-and-inspector.ipynb` | 6 | `quiz-03-11.md` |
| 03-12 | SDK Comparison and Multi-Server Patterns | `lessons/03-12-sdk-comparison-multi-server-patterns.md` | `labs/season-03/lab-03-12-multi-server-composition.ipynb` | 5 | `quiz-03-12.md` |

Lab solutions are provided in `labs/season-03/solutions/` — consult them only after a serious attempt.

The chapters sum to ≈ 75 hours. With the season project (12–16 h) and the season exam (2–4 h), the season lands at ≈ 89–95 hours.

---

## Study order

Read the chapters **linearly on a first pass (03-01 → 03-12)**. The phases below exist for review, pacing, and dependency management.

### Phase I — Python in depth (03-01 → 03-05)

The Python SDK is the season's reference compiler: the decorator surface, the `Context`, the three primitives, structured output.

- **Prerequisites:** Season 02 Phase I and II. Non-negotiable: 02-04 (lifecycle) and 02-05 (tools).
- **Output:** a typed, tested Python server with tools, resources, prompts, completions, and structured outputs — every feature justified by the wire message it produces.
- **Feeds:** the two Python fleet servers; the client half of Phase III.

### Phase II — The other two compilers (03-06 → 03-07)

TypeScript and Rust. Shorter chapters, because the protocol is the same; denser, because the packaging, typing systems, and era defaults differ.

- **Prerequisites:** Phase I. You need the wire mapping cold before you can see what `registerTool` and `#[tool]` compile to.
- **Output:** one TypeScript server (`k8s-status-mcp`) and one Rust server (`logsearch-mcp`), each with offline tests — both are full fleet members in the season project.
- **Feeds:** the TypeScript and Rust fleet servers; the comparison in 03-12.

### Phase III — The client half and failure engineering (03-08 → 03-09)

Client internals against your Season 02 hand-built client, then the failure surface.

- **Prerequisites:** Phase I; 02-09 (MRTR) for the client loop.
- **Output:** a client that detects eras, caches discovery, honors cache hints, drives MRTR, and fails with intent: timeouts, retries, cancellation.
- **Feeds:** the fleet-client; Phase IV's tests.

### Phase IV — State and proof (03-10 → 03-11)

Lifespans, databases, concurrency, multi-worker deployments; then the testing pyramid.

- **Prerequisites:** everything above.
- **Output:** database-backed tools with correct pool ownership, and a test suite that spans in-process tests, scripted conversations, the Inspector, and conformance checks.
- **Feeds:** the fleet's deployment notes; the season project's validation.

### Phase V — Comparison and composition (03-12)

The three SDKs side by side, and multi-server composition.

- **Prerequisites:** the whole season.
- **Output:** a defensible SDK-selection rationale and a working multi-server client.
- **Feeds:** the season project's final form; Season 04 (security hardening).

**Minimum viable order if time-constrained:** 03-01 → 03-02 → 03-05 → 03-06 → 03-07 → 03-08 → 03-09 → 03-11, then backfill 03-03, 03-04, 03-10, 03-12. This is a compromise, not a recommendation: the season project assumes you covered everything.

---

## The season project — "The Fleet"

**Project:** `seasons/season-03/season-project/` (README + code)

> **The Fleet** is four MCP servers in three languages plus one multi-server client — a small but honest infrastructure estate, the kind an SRE team actually runs, with each server assigned the language and transport that best fit its job.

**The servers:**

- **`linux-ops-mcp`** (Python, stdio) — local Linux operations tools (disk, processes, services). stdio because a host owns its lifetime; the chapter-03-02 tool-engineering patterns, progress, and cancellation in their natural habitat.
- **`monitoring-mcp`** (Python, Streamable HTTP) — a monitoring service with resource templates, `subscriptions/listen` change streams, cache hints, and a deployed-service posture: Host allowlist, per-worker `requestState` keys, subscription bus notes.
- **`k8s-status-mcp`** (TypeScript) — Kubernetes-style cluster status, built on `@modelcontextprotocol/server` with Zod schemas and `outputSchema` structured content; the grown-up version of the 03-06 lab.
- **`logsearch-mcp`** (Rust) — log search over local files: a single static binary, schemars-derived schemas, the fleet's performance corner.

**The client:**

- **`fleet-client`** (Python) — connects to all four, and is where the multi-server composition patterns live: **namespacing** (server-qualified tool names), **selection** (capability- and schema-driven routing), and **budgets** (timeout budgets, pagination caps, MRTR round caps, cache TTLs).

**Validation:** every server ships **offline tests** — in-process `Client(mcp)` for the Python pair, `InMemoryTransport.createLinkedPair()` for TypeScript, rmcp's in-process transport for Rust — plus scripted conversation tests, plus an **Inspector smoke checklist** run per server and per the fleet as a whole. No paid APIs, no cluster required: the "Kubernetes" and "monitoring" servers serve fixture data.

The fleet's architecture, transport rationale, composition patterns, and deployment notes are specified in [`architecture/05-fleet-architecture.md`](architecture/05-fleet-architecture.md).

---

## Environment setup (summary)

Season 02's Python 3.11+ environment carries over, plus: **Node.js 20+** (TypeScript SDK and the MCP Inspector), **a Rust toolchain** (`cargo`, stable), and the three pinned SDKs — `mcp[cli]` 2.4.0, `@modelcontextprotocol/server` 2.6.0, `rmcp` 3.16.0. No LLM or API key is required anywhere in the season.

**Full, verified setup instructions: [`labs/season-03/README.md`](../../labs/season-03/README.md).** Set the environment up before starting 03-01.

---

## Season completion criteria

Season 03 is complete when **all** of the following hold:

1. **All 12 lessons read** — including the labs' prerequisite reading.
2. **All labs executed** — every notebook run top-to-bottom with real outputs; both standalone projects (`k8s-status-mcp`, `logsearch-mcp`) built and passing their own tests.
3. **Season project built and tested** — the Fleet's tests pass **in all three languages**, and the Inspector smoke checklist passes for every server and for the fleet-client.
4. **Quizzes: ≥ 80% average** across `quiz-03-01.md` … `quiz-03-12.md`.
5. **Season exam: ≥ 80%.**

Progression to Season 04 is gated on these criteria.

---

## Assessment policy

Assessments live in [`assessments/season-03/`](../../assessments/season-03/): per-chapter quizzes (`quizzes/quiz-03-01.md` … `quiz-03-12.md`), the season exam, practicals, and rubrics.

- **Pass mark:** **80%** for the season (component weights in the master course document and the assessment pack).
- **Answer keys are separate** — instructor material; do not open them until you have passed.

---

## Season reference shelf

Reference material produced for this season:

- [`architecture/01-sdk-mapping-table.md`](architecture/01-sdk-mapping-table.md) — **the season's core artifact**: every SDK abstraction (Python/TS/Rust) mapped to the Season 02 wire mechanism it automates
- [`architecture/02-three-sdk-landscape.md`](architecture/02-three-sdk-landscape.md) — the three SDKs side by side: packages, typing systems, runtimes, deployment artifacts, and when each wins
- [`architecture/03-client-architecture.md`](architecture/03-client-architecture.md) — the SDK client's internals against Season 02's hand-built client: lifecycle, era detection, correlation, caching, subscriptions
- [`architecture/04-testing-strategy.md`](architecture/04-testing-strategy.md) — the testing pyramid: in-process → scripted conversations → Inspector → conformance
- [`architecture/05-fleet-architecture.md`](architecture/05-fleet-architecture.md) — the season project's architecture: four servers, one client, transport choices, composition patterns, deployment notes
- [`references/official-sources.md`](references/official-sources.md) — verified register of SDK repositories, documentation sites, and version pins
- [`references/further-reading.md`](references/further-reading.md) — curated optional reading: SDK pages worth deep reading, and which Season 02 lessons to re-skim

---

*Season 03 of the MCP & Agentic AI Engineering Academy. All SDK claims are traceable to the official SDK documentation (Python `mcp` 2.4.0, TypeScript `@modelcontextprotocol/server` 2.6.0, Rust `rmcp` 3.16.0; docs verified 2026-12-21); see `references/official-sources.md`. All third-party documentation cited remains the property of its respective owners.*
