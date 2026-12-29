# Season 01 — Software, AI and LLM Foundations

> **Status:** complete — produced, validated, reviewed, approved (2026-12-19) · **Chapters:** 14 · **Estimated effort:** 70–90 hours · **Primary language:** Python · **Secondary:** TypeScript, Rust
> **Prerequisites:** professional programming experience (any language). No prior protocol engineering, asyncio internals, TypeScript, Rust, or ML/LLM background is assumed.

---

## Mission

Season 01 builds the engineering substrate that the entire academy stands on. MCP servers and agentic systems are not magic; they are three well-understood engineering disciplines stacked on top of each other:

1. **Protocols** — how two programs that share no memory agree to talk: system boundaries, data serialization, JSON-RPC 2.0, HTTP and transports.
2. **Asynchronous execution** — how one process waits on hundreds of I/O operations without wasting threads: concurrency models, Python `asyncio`, the Node.js event loop, Rust with Tokio.
3. **The LLM stack** — what actually happens between "prompt goes in" and "token comes out": tokenization, context windows, inference, sampling, embeddings, structured outputs, and tool calling.

You arrive here with real infrastructure and DevOps experience. This season converts that experience into first-principles fluency in the three disciplines above, so that when the MCP specification appears in Season 02, it reads like a short step rather than a leap.

**Foundations only, deliberately.** Season 01 uses no MCP SDKs and no agent frameworks. The official SDKs (Python `mcp` v2, TypeScript v2 split packages, Rust `rmcp`) are Seasons 02–03 subjects. In Season 01 you implement the underlying mechanics by hand — JSON-RPC framing, event loops, token accounting, a tool-calling loop — because an engineer who has built the substrate can debug the framework.

**Local-first, CPU-only.** Every lab and the season project run on an 8–16 GB RAM machine with no GPU and no paid APIs, using Ollama with `llama3.2` (3B) for generation and `all-minilm` for embeddings. The Ollama API is served locally at `http://localhost:11434`.

---

## Learning outcomes

By the end of this season you can:

1. Draw the boundary of a system and state precisely what crosses it, in what format, and under whose control (01-01).
2. Read and write JSON fluently, design schemas with JSON Schema (draft 2020-12), and validate data programmatically (01-02).
3. Speak JSON-RPC 2.0 natively: requests, responses, notifications, `id` correlation, and the full error taxonomy (01-03).
4. Explain the HTTP semantics that transports build on — methods, status codes, headers, content negotiation, streaming (01-04).
5. Choose between processes, threads, and event loops for a given workload and defend the choice, including CPython GIL implications (01-05).
6. Write production-grade `asyncio`: tasks, cancellation, timeouts, bounded fan-out, and the common failure modes (01-06).
7. Read and write asynchronous TypeScript on Node.js, and reason about its single-threaded event loop (01-07).
8. Read and write foundational Rust — ownership, `Result`, `async`/`await` with Tokio — well enough to follow real server code (01-08).
9. Place AI, ML, and deep learning on a coherent engineering map, without hand-waving (01-09).
10. Explain neural networks, attention, and the transformer architecture at working-engineer depth (01-10).
11. Reason about tokens, tokenization, chat templates, and context-window budgets quantitatively (01-11).
12. Use embeddings, vector similarity, and a RAG primer with local models (01-12).
13. Drive Ollama's HTTP API and reason about local inference behavior — latency, sampling, structured outputs (01-13).
14. Implement structured outputs and a complete, manually written tool-calling loop with typed validation (01-14).

---

## The 14 chapters

Lesson files are relative to `seasons/season-01/`; labs are relative to the repository root. All quizzes live in `assessments/season-01/quizzes/`. Estimated hours include reading, lab work, and the quiz.

| Code | Chapter | Lesson file | Lab | Est. hours | Quiz |
|---|---|---|---|---|---|
| 01-01 | Protocols, APIs, and System Boundaries | `lessons/01-01-protocols-apis-and-system-boundaries.md` | no notebook — `exercises/exercise-01-01.md` | 4 | `quiz-01-01.md` |
| 01-02 | Data Serialization: JSON and JSON Schema | `lessons/01-02-json-and-json-schema.md` | `labs/season-01/lab-01-02-json-and-json-schema.ipynb` | 4 | `quiz-01-02.md` |
| 01-03 | JSON-RPC 2.0 | `lessons/01-03-json-rpc-2-0.md` | `labs/season-01/lab-01-03-json-rpc-2-0.ipynb` | 5 | `quiz-01-03.md` |
| 01-04 | HTTP and Transport Fundamentals | `lessons/01-04-http-and-transport-fundamentals.md` | `labs/season-01/lab-01-04-http-and-transport-fundamentals.ipynb` | 5 | `quiz-01-04.md` |
| 01-05 | Concurrency, Parallelism, and Asynchronous Execution Models | `lessons/01-05-concurrency-and-async-models.md` | `labs/season-01/lab-01-05-concurrency-and-async-models.ipynb` | 5 | `quiz-01-05.md` |
| 01-06 | Python asyncio Engineering | `lessons/01-06-python-asyncio-engineering.md` | `labs/season-01/lab-01-06-python-asyncio-engineering.ipynb` | 7 | `quiz-01-06.md` |
| 01-07 | TypeScript/Node.js Asynchronous Engineering | `lessons/01-07-typescript-nodejs-async.md` | `labs/season-01/typescript/async-ts-lab/` | 5 | `quiz-01-07.md` |
| 01-08 | Rust Foundations and Async with Tokio | `lessons/01-08-rust-foundations-and-async-tokio.md` | `labs/season-01/rust/async-rust-lab/` | 7 | `quiz-01-08.md` |
| 01-09 | AI, ML, and Deep Learning: An Engineer's Map | `lessons/01-09-ai-ml-deep-learning-foundations.md` | `labs/season-01/lab-01-09-ml-deep-learning-foundations.ipynb` | 4 | `quiz-01-09.md` |
| 01-10 | Neural Networks and the Transformer | `lessons/01-10-neural-networks-and-transformers.md` | `labs/season-01/lab-01-10-neural-networks-transformers-attention.ipynb` | 6 | `quiz-01-10.md` |
| 01-11 | Tokens, Tokenization, and Context Windows | `lessons/01-11-tokens-tokenization-context-windows.md` | `labs/season-01/lab-01-11-tokens-tokenization-context-windows.ipynb` | 4 | `quiz-01-11.md` |
| 01-12 | Embeddings, Vector Similarity, and a RAG Primer | `lessons/01-12-embeddings-vector-similarity-rag.md` | `labs/season-01/lab-01-12-embeddings-vector-search-rag.ipynb` | 5 | `quiz-01-12.md` |
| 01-13 | LLM Inference Engineering | `lessons/01-13-llm-inference-engineering.md` | `labs/season-01/lab-01-13-llm-inference-engineering-ollama.ipynb` | 6 | `quiz-01-13.md` |
| 01-14 | Function Calling, Structured Outputs, and Tool Use | `lessons/01-14-function-calling-structured-outputs-tool-use.md` | `labs/season-01/lab-01-14-function-calling-structured-outputs-tools.ipynb` | 7 | `quiz-01-14.md` |

The chapters sum to ≈ 74 hours. With the season project (6–10 h) and the season exam (2–4 h), the season lands at ≈ 82–88 hours — inside the 70–90 planning band used in the roadmap.

---

## Study tracks

The 14 chapters fall into three tracks. On a **first pass, read them linearly (01-01 → 01-14)**: the sequence was built so each chapter uses the previous ones. The tracks exist for review, for pacing decisions, and for honest dependency management.

### Track A — Protocol Foundations (01-01 → 01-04)

Boundaries, JSON and JSON Schema, JSON-RPC 2.0, HTTP and transports.

- **Prerequisites:** none. This is the entry point of the season.
- **Output:** you can read raw MCP-style wire traffic by hand and reason about what a transport must guarantee.
- **Feeds:** Season 02 (MCP architecture and specification) directly; everything else indirectly.

### Track B — Asynchronous Execution (01-05 → 01-08)

Concurrency models, Python `asyncio`, TypeScript/Node.js, Rust with Tokio.

- **Prerequisites:** Track A. You need JSON (01-02) for payload work and HTTP (01-04) for client I/O in the labs.
- **Output:** you can read and write concurrent, I/O-bound server code in the three ecosystems the academy uses, and you can explain what each runtime does while your code waits.
- **Feeds:** Season 03 (server engineering), Season 08 (integration), and every lab in Track C that talks to Ollama asynchronously.

### Track C — The LLM Stack (01-09 → 01-14)

ML foundations, transformers, tokens and context windows, embeddings and RAG, inference, tool calling.

- **Hard prerequisites:** 01-02 (JSON Schema is mandatory for structured outputs and tool schemas) and 01-03 (JSON-RPC concepts, because this is where MCP will take tool calling in Season 02).
- **Soft prerequisites:** 01-05 and especially 01-06 — the labs for 01-13 and 01-14 are async Python against the Ollama HTTP API. Do not attempt 01-14 before 01-06.
- **Output:** a complete mental model from prompt assembly to validated structured output, plus a working tool-calling loop.
- **Feeds:** Season 05 (agentic AI fundamentals) and Season 08 (MCP + agents).

**Minimum viable order if you are time-constrained:** 01-01 → 01-02 → 01-03 → 01-05 → 01-06 → 01-09 → 01-10 → 01-11 → 01-13 → 01-14, then backfill 01-04, 01-07, 01-08, 01-12. This is a compromise, not a recommendation: the linear order is the intended path.

---

## The season project — "Ops Assistant"

Every chapter contributes to one integrating project, assembled completely in 01-14.

**Project:** `seasons/season-01/season-project/ops-assistant/`

> **Ops Assistant** is a local, **read-only** CLI that connects to Ollama (`llama3.2`), classifies infrastructure incidents into typed Pydantic structures (structured outputs), and executes three read-only tools — `parse_log_file`, `service_status`, `host_metrics` — through a **manually implemented tool-calling loop**.

**Constraints (non-negotiable, and they are the point):**

- **No agent framework.** No LangGraph, no CrewAI, no AutoGen. The loop is yours.
- **No MCP SDK.** Season 01 predates the SDKs; you build the mechanics the SDKs encapsulate.
- **Read-only tools only.** The assistant may parse and inspect; it may never mutate. This is both a safety stance and a design discipline you will reuse in Season 04 security work.
- **Local-only.** Ollama at `http://localhost:11434`; no paid APIs anywhere in the project.

**Progressive build:**

| Chapters | Contribution to the project |
|---|---|
| 01-02, 01-03 | JSON Schema definitions for incident types; JSON-RPC message shapes as the CLI's internal contract |
| 01-05, 01-06 | Async CLI skeleton; bounded, concurrent tool execution with timeouts |
| 01-11 | Token accounting for prompts and tool results |
| 01-12 | Optional extension: incident similarity via `all-minilm` embeddings |
| 01-13 | The Ollama client (`httpx`, `/api/chat`) with sampling controls |
| 01-14 | The tool-calling loop, structured-output validation, final assembly, and tests |

The reference architecture for the loop is [`architecture/05-tool-call-loop.md`](architecture/05-tool-call-loop.md).

---

## Environment setup (summary)

Target hardware: **8–16 GB RAM, CPU-only**. Everything runs locally.

- **Python 3.11+** (3.11 is required for `asyncio.TaskGroup`), with `jupyter`, `httpx`, `pydantic` (v2), and `jsonschema`.
- **Node.js LTS + TypeScript** for lab 01-07.
- **Rust (stable) + Tokio** for lab 01-08.
- **Ollama** running locally, with `ollama pull llama3.2` and `ollama pull all-minilm`. The API is served at `http://localhost:11434` (endpoints used in this season: `/api/generate`, `/api/chat`, `/api/embed`, `/api/tags`, `/api/show`, `/api/version`, `/api/ps`).

**Full, verified setup instructions: [`labs/season-01/README.md`](../../labs/season-01/README.md).** Set the environment up before starting 01-02; verify with `curl http://localhost:11434/api/version`.

---

## Season completion criteria

Season 01 is complete when **all** of the following hold:

1. **All 14 lessons read** — including the labs' prerequisite reading.
2. **All labs executed** — every notebook run top-to-bottom with real outputs, and the TypeScript and Rust lab projects built and run.
3. **Season project built and tested** — Ops Assistant runs end-to-end against local Ollama and its tests pass.
4. **Quizzes: ≥ 80% average** across `quiz-01-01.md` … `quiz-01-14.md`.
5. **Season exam: ≥ 80%.**

Progression to Season 02 is gated on these criteria.

---

## Assessment policy

Assessments live in [`assessments/season-01/`](../../assessments/season-01/): per-chapter quizzes (`quizzes/quiz-01-01.md` … `quiz-01-14.md`), the season exam, practicals, and rubrics.

- **Grading:** five components weighted **20 / 20 / 20 / 30 / 10** (component definitions in the master course document and the assessment pack).
- **Pass mark:** **80%** for the season.
- **Answer keys are separate.** `assessments/season-01/answer-keys/` is instructor material — do not open it until you have passed.

---

## Season reference shelf

Reference material produced for this season:

- [`architecture/01-async-execution-models.md`](architecture/01-async-execution-models.md) — processes, threads, event loops; GIL; fan-out patterns
- [`architecture/02-jsonrpc-message-lifecycle.md`](architecture/02-jsonrpc-message-lifecycle.md) — the complete JSON-RPC 2.0 message flow and error taxonomy
- [`architecture/03-llm-request-stack.md`](architecture/03-llm-request-stack.md) — the layered anatomy of one LLM request
- [`architecture/04-token-pipeline.md`](architecture/04-token-pipeline.md) — BPE, chat templates, context accounting, truncation
- [`architecture/05-tool-call-loop.md`](architecture/05-tool-call-loop.md) — the complete tool-calling control flow (seed of the Season 05 agent loop)
- [`references/official-sources.md`](references/official-sources.md) — verified register of primary sources
- [`references/further-reading.md`](references/further-reading.md) — curated optional reading

---

*Season 01 of the MCP & Agentic AI Engineering Academy. All third-party specifications and documentation cited remain the property of their respective owners; see `references/official-sources.md` for the verified source register.*
