# Season 02 — MCP Architecture and Official Specifications

> **Status:** complete — produced, validated, reviewed, approved (2026-12-21) · **Chapters:** 12 · **Estimated effort:** ≈ 60 h of chapters + 10–14 h project + 2–4 h exam · **Primary language:** Python
> **Prerequisites:** Season 01 complete — especially 01-03 (JSON-RPC 2.0 dispatcher), 01-04 (HTTP and transports), 01-14 (the hand-written tool-calling loop).
> **Target revision:** MCP `2026-07-28` (current stable). The `2025-11-25` initialize-based revision is taught as the **legacy interop path** that real servers and clients must still handle.

---

## Mission

Season 02 is where the academy stops *preparing* for the Model Context Protocol and starts **mastering it as a specification**. The mission, in one sentence:

> **Master MCP by implementing its complete lifecycle over raw JSON-RPC 2.0, directly from the official specification — no SDKs.**

Four commitments define the season:

1. **The specification is the curriculum.** Every wire-level claim in the lessons, labs, and this README is traceable to a specific page of the official specification (revision `2026-07-28`) or its canonical TypeScript schema. Normative keywords — **MUST**, **SHOULD**, **MAY** — are preserved exactly as the spec states them, because they *are* the engineering contract. The verified source register lives in [`references/official-sources.md`](references/official-sources.md).
2. **You implement the modern stateless model.** Revision `2026-07-28` removed the `initialize` handshake: every request carries its protocol version and client capabilities in `_meta`, servers **MUST** implement `server/discover`, and version mismatches surface as error `-32022`. You will build this from scratch, then build the *legacy* path (`initialize` handshake) beside it — because production interop demands both.
3. **You learn deprecated features on purpose.** Roots, Sampling, and Logging are deprecated (SEP-2577) but still on the wire for at least the deprecation window. The season teaches them **with** the deprecation flag, the migration path, and the modern replacement (MRTR, per-request log level, tool parameters) — the same triage an infrastructure engineer runs against a live fleet. See [`architecture/05-deprecation-map.md`](architecture/05-deprecation-map.md).
4. **Raw protocol only.** The official SDKs (Python `mcp` v2, the split TypeScript packages, Rust `rmcp`) are **Season 03** subjects. In Season 02 you hand-build the dispatcher, the negotiation, the transports, and the client — so that in Season 03 you can see exactly what the SDKs automate, and debug them when they lie to you.

**Why this order matters:** Season 01 gave you the substrate — JSON-RPC 2.0 framing (01-03), HTTP and streaming semantics (01-04), and a manually written tool-calling loop (01-14). MCP is a thin, disciplined layer over precisely those mechanics. An engineer who has built the substrate reads the MCP specification as a short step, not a leap.

**Local-first, no paid APIs.** All labs and the season project run on an 8–16 GB RAM machine. No MCP SDKs, no agent frameworks, no cloud services. The only external tool used is the open-source MCP Inspector (Node.js) for a smoke test in the season project.

---

## Learning outcomes

By the end of this season you can:

1. Read the MCP specification like an RFC: locate the normative rule for any wire behavior and distinguish **MUST** from **SHOULD** from **MAY** (02-01).
2. Draw the host–client–server architecture, explain the 1:1 client↔server relationship, and state the design principles that follow from it (02-02).
3. Write conforming JSON-RPC 2.0 messages by hand: request/notification/response shapes, `id` correlation rules, the `resultType` field, the `_meta` reserved-key namespace, and the MCP error-code partition (`-32000`–`-32019` legacy, `-32020`–`-32099` spec-reserved) (02-03).
4. Implement the `2026-07-28` lifecycle: per-request `_meta` negotiation, `server/discover`, `-32022` version recovery, extension negotiation via the `extensions` capability map — plus the legacy `initialize` handshake for interop, with era detection on both transports (02-04).
5. Build tools end-to-end: capability declaration, `tools/list` with deterministic ordering, `tools/call` with `isError` semantics, structured content and `outputSchema`, annotations, and `InputRequiredResult` on tool calls (02-05).
6. Serve resources and resource templates (RFC 6570 URI templates), read text and binary contents, and deliver change notifications via `subscriptions/listen` (02-06).
7. Expose prompts with arguments, render prompt messages, and wire argument autocompletion via `completion/complete` (02-07).
8. Apply the cross-cutting server utilities: cursor pagination, cache hints (`ttlMs` / `cacheScope`), and per-request log level via `io.modelcontextprotocol/logLevel` (02-08).
9. Implement the client side of the protocol: elicitation (form and URL modes), and the deprecated Sampling/Roots flows — all carried by Multi Round-Trip Requests (02-09).
10. Orchestrate long-running work: progress notifications with `progressToken`, transport-specific cancellation, paginated list walks, and the `io.modelcontextprotocol/tasks` extension (`tasks/get` polling, `tasks/update` input) (02-10).
11. Ship both standard transports: stdio (newline-delimited, process lifecycle) and Streamable HTTP (POST/SSE duality, `MCP-Protocol-Version` / `Mcp-Method` / `Mcp-Name` headers, Origin validation) — and know what `2026-07-28` removed: GET streams, `Mcp-Session-Id` sessions, and `Last-Event-ID` resumability (02-11).
12. Reason about the protocol's evolution: the revision timeline, the SEP process, the feature-lifecycle policy, and a defensible interop strategy for a mixed-version fleet (02-12).

---

## The 12 chapters

Lesson files are relative to `seasons/season-02/`; labs are relative to the repository root. All quizzes live in `assessments/season-02/quizzes/`. Chapters 02-01, 02-02, and 02-08 have no notebook — they are exercised in `exercises/` and absorbed into later labs. Estimated hours include reading, lab work, and the quiz.

| Code | Chapter | Lesson file | Lab | Est. hours | Quiz |
|---|---|---|---|---|---|
| 02-01 | Protocol Engineering and the MCP Design Philosophy | `lessons/02-01-protocol-engineering-and-mcp-design-philosophy.md` | no notebook — exercises only | 4 | `quiz-02-01.md` |
| 02-02 | Core Architecture: Hosts, Clients, Servers | `lessons/02-02-core-architecture-hosts-clients-servers.md` | no notebook — exercises only | 4 | `quiz-02-02.md` |
| 02-03 | MCP Messages | `lessons/02-03-mcp-messages.md` | `labs/season-02/lab-02-03-mcp-messages.ipynb` | 5 | `quiz-02-03.md` |
| 02-04 | Connection Lifecycle and Negotiation | `lessons/02-04-connection-lifecycle-and-negotiation.md` | `labs/season-02/lab-02-04-lifecycle-and-negotiation.ipynb` | 6 | `quiz-02-04.md` |
| 02-05 | Tools | `lessons/02-05-tools.md` | `labs/season-02/lab-02-05-tools.ipynb` | 6 | `quiz-02-05.md` |
| 02-06 | Resources and Resource Templates | `lessons/02-06-resources-and-resource-templates.md` | `labs/season-02/lab-02-06-resources-and-templates.ipynb` | 5 | `quiz-02-06.md` |
| 02-07 | Prompts | `lessons/02-07-prompts.md` | `labs/season-02/lab-02-07-prompts-and-completions.ipynb` | 4 | `quiz-02-07.md` |
| 02-08 | Server Utilities | `lessons/02-08-server-utilities.md` | no notebook — exercises only | 4 | `quiz-02-08.md` |
| 02-09 | Client Features: Sampling, Roots, Elicitation | `lessons/02-09-client-features-sampling-roots-elicitation.md` | `labs/season-02/lab-02-09-mrtr-and-client-features.ipynb` | 6 | `quiz-02-09.md` |
| 02-10 | Progress, Cancellation, Pagination, Tasks | `lessons/02-10-progress-cancellation-pagination-tasks.md` | `labs/season-02/lab-02-10-progress-cancellation-tasks.ipynb` | 5 | `quiz-02-10.md` |
| 02-11 | Transports: stdio and Streamable HTTP | `lessons/02-11-transports-stdio-and-streamable-http.md` | `labs/season-02/lab-02-11-transports-stdio-and-http.ipynb` | 6 | `quiz-02-11.md` |
| 02-12 | Versioning, Errors, Interoperability, and the SEP Process | `lessons/02-12-versioning-errors-interoperability-sep-process.md` | `labs/season-02/lab-02-12-interoperability-harness.ipynb` | 5 | `quiz-02-12.md` |

Lab solutions are provided in `labs/season-02/solutions/` — consult them only after a serious attempt.

The chapters sum to ≈ 60 hours. With the season project (10–14 h) and the season exam (2–4 h), the season lands at ≈ 72–78 hours.

---

## Study order

Read the chapters **linearly on a first pass (02-01 → 02-12)**; the sequence is designed so each chapter uses the previous ones. The phases below exist for review, pacing, and dependency management.

### Phase I — Foundations (02-01 → 02-04)

Design philosophy, host–client–server architecture, the message grammar, and the lifecycle.

- **Prerequisites:** Season 01 Track A (01-01 → 01-04). Non-negotiable: 01-03 (JSON-RPC 2.0) and 01-04 (HTTP).
- **Output:** a raw JSON-RPC dispatcher that speaks conforming MCP messages and negotiates `2026-07-28` (plus legacy `initialize`) correctly.
- **Feeds:** every subsequent chapter; the whole season project.

### Phase II — Server features (02-05 → 02-08)

Tools, resources, prompts, and the cross-cutting server utilities.

- **Prerequisites:** Phase I. You cannot build features before the envelope and lifecycle are correct.
- **Output:** a server that declares capabilities, serves all three primitives with caching/pagination hints, and emits change notifications via `subscriptions/listen`.
- **Feeds:** the server half of the season project; Season 03 server engineering.

### Phase III — Client features and interaction patterns (02-09 → 02-10)

Elicitation (and the deprecated Sampling/Roots), MRTR, progress, cancellation, tasks.

- **Prerequisites:** Phase I and 02-05 (MRTR rides on `tools/call`).
- **Output:** a client that answers `InputRequiredResult` with `inputResponses` + `requestState`, drives progress/cancellation, and polls the tasks extension.
- **Feeds:** the client half of the season project; Season 05 agentic patterns.

### Phase IV — Transports and interoperability (02-11 → 02-12)

stdio, Streamable HTTP, versioning, error taxonomy, and the SEP/deprecation machinery.

- **Prerequisites:** everything above — transports carry the full stack.
- **Output:** a dual-transport, dual-era implementation validated against an interop harness.
- **Feeds:** the season project's validation phase; Season 03 (SDK transports); Season 04 (security hardening).

**Minimum viable order if time-constrained:** 02-01 → 02-03 → 02-04 → 02-05 → 02-09 → 02-11 → 02-12, then backfill 02-02, 02-06, 02-07, 02-08, 02-10. This is a compromise, not a recommendation: the linear order is the intended path, and the season project assumes you covered everything.

---

## The season project — "Raw MCP"

**Project:** `seasons/season-02/season-project/raw-mcp/` (README + code)

> **Raw MCP** is a from-scratch **server + client pair** that speaks the `2026-07-28` protocol over raw JSON-RPC 2.0 — no MCP SDK on either side — and interoperates with the `2025-11-25` legacy revision.

**Server scope:**

- **Full modern lifecycle** — per-request `_meta` negotiation (`io.modelcontextprotocol/protocolVersion`, `clientInfo`, `clientCapabilities`), `server/discover` with `supportedVersions` and capabilities, `-32022` recovery with a `supported` list, and dual-era support: the legacy `initialize` handshake served alongside the modern path.
- **Tools** — capability-gated `tools/list` in deterministic order, `tools/call` with annotations, structured content, and the two error channels kept strictly apart: protocol errors as JSON-RPC errors, tool execution errors as `isError: true` results.
- **Resources and templates** — static resources, RFC 6570 URI templates, text and binary contents, and change notifications delivered via `subscriptions/listen` with `io.modelcontextprotocol/subscriptionId` correlation.
- **Prompts** — argument-bearing prompts plus `completion/complete` autocompletion.
- **Per-request log level** — `io.modelcontextprotocol/logLevel` in `_meta`, with `notifications/message` suppressed for requests that did not opt in.
- **Progress and cancellation** — `progressToken`-driven notifications and both cancellation signals (`notifications/cancelled` on stdio; stream close on HTTP).
- **MRTR elicitation flow** — a tool that returns `InputRequiredResult` with an `elicitation/create` input request and an integrity-protected `requestState`, completed by the client's retry with `inputResponses`.
- **The tasks extension** — advertised under `extensions: { "io.modelcontextprotocol/tasks": {} }`, with polling via `tasks/get` and mid-flight client input via `tasks/update`.
- **Both transports** — STDIO, and Streamable HTTP per `2026-07-28` (single MCP endpoint, POST with JSON-or-SSE responses, standard headers, Origin validation) **plus** legacy-revision interop behavior for older clients (the former `Mcp-Session-Id` session flow, served for legacy sessions only).

**Client scope:**

- A **pending-request table** (JSON-RPC `id` → in-flight future) that survives interleaved notifications and progress events.
- **`_meta` injection** on every request, era detection (`server/discover` probe on stdio; `400`-body inspection on HTTP), and era caching.
- **SSE parsing** for streaming responses and `subscriptions/listen` streams, including keep-alive comment lines.
- **Reconnection** without `Last-Event-ID` (removed in `2026-07-28`): in-flight requests are re-issued as new requests with **new** request IDs.

**Validation:** scripted conversation tests (pytest) that drive both transports end-to-end, plus a smoke test against the open-source **MCP Inspector**.

**Constraints (non-negotiable, and they are the point):** no MCP SDK, no agent framework, no paid APIs; all flows runnable on an 8–16 GB RAM laptop.

---

## Environment setup (summary)

The Season 01 environment carries over — Python 3.11+ with `httpx`, `pydantic` (v2), `jsonschema`, and Jupyter — plus Node.js LTS for the MCP Inspector smoke test in the season project. No LLM is required for the protocol labs; the season is pure wire engineering.

**Full, verified setup instructions: [`labs/season-02/README.md`](../../labs/season-02/README.md).** Set the environment up before starting 02-03.

---

## Season completion criteria

Season 02 is complete when **all** of the following hold:

1. **All 12 lessons read** — including the labs' prerequisite reading.
2. **All labs executed** — every notebook run top-to-bottom with real outputs; exercises for 02-01, 02-02, and 02-08 completed.
3. **Season project built and tested** — Raw MCP passes its scripted conversation tests on both transports and the MCP Inspector smoke test.
4. **Quizzes: ≥ 80% average** across `quiz-02-01.md` … `quiz-02-12.md`.
5. **Season exam: ≥ 80%.**

Progression to Season 03 is gated on these criteria.

---

## Assessment policy

Assessments live in [`assessments/season-02/`](../../assessments/season-02/): per-chapter quizzes (`quizzes/quiz-02-01.md` … `quiz-02-12.md`), the season exam, practicals, and rubrics.

- **Pass mark:** **80%** for the season (component weights in the master course document and the assessment pack).
- **Answer keys are separate** — instructor material; do not open them until you have passed.

---

## Season reference shelf

Reference material produced for this season:

- [`architecture/01-mcp-layered-stack.md`](architecture/01-mcp-layered-stack.md) — the five layers of the protocol and how Season 01 artifacts map onto them
- [`architecture/02-modern-lifecycle.md`](architecture/02-modern-lifecycle.md) — per-request negotiation, `server/discover`, `-32022`, extensions, and the legacy `initialize` interop path
- [`architecture/03-mrtr-flow.md`](architecture/03-mrtr-flow.md) — Multi Round-Trip Requests end-to-end, and why they replaced server-initiated requests
- [`architecture/04-transports.md`](architecture/04-transports.md) — stdio and Streamable HTTP, what `2026-07-28` removed, and how to choose
- [`architecture/05-deprecation-map.md`](architecture/05-deprecation-map.md) — the feature lifecycle, the deprecation registry, and the removal schedule
- [`references/official-sources.md`](references/official-sources.md) — verified register of primary sources
- [`references/further-reading.md`](references/further-reading.md) — curated optional reading

---

*Season 02 of the MCP & Agentic AI Engineering Academy. All MCP claims are traceable to the official specification (revision `2026-07-28`) and its canonical schema; see `references/official-sources.md`. All third-party specifications and documentation cited remain the property of their respective owners.*
