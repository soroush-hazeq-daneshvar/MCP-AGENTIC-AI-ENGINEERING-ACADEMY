# Glossary

**Living document** — grows every season. Terms are defined for engineering use, not academic completeness. Season of first introduction in brackets. Cross-references in *italics*.

---

## A

**Agent** [05] — a system that pursues a goal through an observe → reason → act loop, selecting actions (tools) autonomously within bounded autonomy. Contrast *LLM application*.

**Agent Card** [08] — A2A protocol's discovery document describing an agent's capabilities, endpoint, and authentication requirements.

**ANN (Approximate Nearest Neighbor)** [01] — search strategy that trades exact recall for speed at scale (e.g., HNSW indexes). Contrast brute-force scan.

**Attention** [01] — mechanism computing weighted relevance between token positions: `softmax(QKᵀ/√d)·V`. The core of the Transformer.

**A2A (Agent2Agent)** [08] — Linux Foundation / Agentic AI Foundation protocol for agent-to-agent interop (JSON-RPC 2.0 over HTTPS, Agent Cards, SSE streaming, push notifications). Complements MCP: agents-as-peers vs tools.

## B

**Backpressure** [01] — resistance propagated upstream when a consumer cannot keep up; implemented via bounded queues.

**BPE (Byte-Pair Encoding)** [01] — tokenization algorithm: start from bytes, iteratively merge the most frequent adjacent pair; the merge table ships with the model.

**Bounded autonomy** [05] — agent freedom constrained by explicit limits: iteration caps, tool allowlists, permission gates, human approval points.

## C

**Capability negotiation** [02] — connection-time exchange where MCP client and server declare supported features before use.

**Chat template** [01] — model-specific rendering of system/user/assistant/tool turns into the exact token sequence the model was trained on.

**Chunking** [01] — splitting documents into retrievable units (size, overlap, metadata) for embedding and search.

**Confused deputy** [04] — a privileged component tricked into misusing its authority on behalf of an attacker.

**Context window** [01] — the token budget a model can attend to in one inference call: system prompt + history + tool schemas + tool results + output.

**Cosine similarity** [01] — normalized dot product; the standard text-embedding similarity measure, bounded [-1, 1].

## D

**Decoder-only** [01] — Transformer architecture (all modern LLMs): next-token prediction with causal masking.

**Durable execution** [06/10] — persisting each step of a workflow so runs survive crashes and resume exactly where they stopped.

## E

**Elicitation** [02] — MCP client-side capability letting a server request structured input from the human mid-operation (form mode / URL mode).

**Embedding** [01] — dense fixed-dimension vector representing text semantics; the basis of *semantic search* and RAG retrieval.

**Event loop** [01] — single-threaded scheduler that multiplexes I/O readiness callbacks/tasks; the engine of asyncio, Node.js, and Tokio runtimes.

**ExceptionGroup** [01] — Python 3.11+ container for multiple concurrent exceptions raised by *TaskGroup*.

## F

**Function calling / tool calling** [01] — protocol where the model emits structured calls (name + JSON arguments) that the host executes and feeds back. The seed of the *agent loop*.

## G

**GIL (Global Interpreter Lock)** [01] — CPython lock serializing bytecode execution per process; released during I/O; the reason threads parallelize I/O but not pure-Python CPU work.

**Greedy decoding** [01] — always selecting the highest-probability token; deterministic, often repetitive; approximated by temperature 0.

## H

**Host** [02] — the MCP application (e.g., an IDE or agent runtime) that embeds one or more MCP *clients*.

**HNSW** [01] — Hierarchical Navigable Small World: the common *ANN* graph index.

**Human-in-the-loop (HITL)** [05] — explicit approval checkpoints inside an agent run (before risky actions, on low confidence).

## I

**Idempotency** [01] — operation property: repeating it produces the same effect as doing it once. Design rule for safe retries.

## J

**JSON Schema** [01] — vocabulary for describing and validating JSON documents. MCP and tool definitions use draft 2020-12.

**JSON-RPC 2.0** [01] — the stateless remote-procedure-call protocol (request/response/notification, typed error codes) that MCP builds on.

## K

**KV cache** [01] — stored per-layer Key/Value projections of past tokens; makes autoregressive decoding linear per token but memory-growing with context.

## L

**LLM application** [05] — software wrapping model calls with deterministic control flow. Contrast *agent*.

## M

**MCP (Model Context Protocol)** [02] — open protocol standardizing context and tool provision to LLM applications: hosts, clients, servers; JSON-RPC 2.0; STDIO and Streamable HTTP transports. Latest stable spec revision at academy baseline: 2026-07-28.

**MCP Inspector** [03] — official protocol debugger (`mcp dev` / `npx`).

**Model artifact** [01] — the full deployable: weights + configuration + tokenizer (+ chat template). A model is mutable configuration, not code.

**Modelfile** [01] — Ollama's model definition format (system prompt, parameters, template).

## N

**Notification (JSON-RPC)** [01] — message without `id`; sender MUST NOT expect a response. MCP lifecycle events are notifications.

**num_ctx** [01] — Ollama option controlling the context window size (token count) for a request.

## O

**OAuth 2.1** [04] — authorization framework MCP's remote security layer builds on (with Protected Resource Metadata).

**Ollama** [01] — local LLM runtime and HTTP API (chat, generate, embed, tags, show) used for all core labs.

## P

**Parameters (model)** [01] — learned weights; "3B model" ≈ 3×10⁹ parameters ≈ 1.5 GB at 4-bit quantization.

**Prefill** [01] — the prompt-evaluation phase of inference (processing input tokens, high throughput); reported by Ollama as `prompt_eval_count`/`prompt_eval_duration`.

**Prompt injection** [04] — attacker-controlled text that hijacks model behavior (direct, or indirect via retrieved documents/tool results).

**Protected Resource Metadata** [04] — discovery document an MCP server publishes so clients can locate its authorization server.

**Pydantic** [01] — Python v2 data-validation library; models generate JSON Schemas and validate untrusted input (model-generated tool arguments).

## Q

**Quantization** [01] — reducing weight precision (e.g., Q4_K_M) to shrink memory and speed CPU inference, at some quality cost.

## R

**RAG (Retrieval-Augmented Generation)** [01] — pipeline: ingest → chunk → embed → store → retrieve → augment prompt → generate.

**Resource (MCP)** [02] — server-exposed data identified by URI, read by the client (files, DB rows, API responses).

**Resource template** [02] — parameterized resource URI pattern (RFC 6570-style) the client can expand.

**Roots** [02] — client-declared workspace boundaries a server should scope work to. **Deprecated (SEP-2577)** as of the 2026-07-28 revision; still functional.

## S

**Sampling (MCP)** [02] — client capability letting a *server* request an LLM completion from the host. **Deprecated (SEP-2577)** at baseline; taught with deprecation flag.

**SSE (Server-Sent Events)** [01] — unidirectional HTTP streaming (text/event-stream, newline-framed events); the streaming mode of MCP's Streamable HTTP transport.

**Structured output** [01] — constraining model output to a JSON Schema (Ollama `format` parameter: `"json"` mode or schema-guided generation).

**Supervisor** [09] — agent that decomposes goals and delegates to specialized agents, then aggregates results.

## T

**Task (MCP)** [02] — long-running asynchronous operation introduced by the 2025-11-25/2026-07-28 revisions (query status, paginate, cancel).

**Temperature** [01] — sampling parameter flattening (→1+) or sharpening (→0) the token probability distribution.

**Token** [01] — subword text unit produced by the tokenizer; the unit of context budget, cost, and generation.

**Tool poisoning** [04] — malicious instructions hidden in tool descriptions/results that subvert calling agents.

**Transport** [02] — the concrete channel carrying JSON-RPC messages: STDIO (local subprocess, newline-delimited) or Streamable HTTP (POST + optional SSE).

## V

**Vector database** [01] — store optimizing nearest-neighbor search over embeddings (exact or ANN).

## W–Z

**Zod** [03] — TypeScript schema library (Standard Schema compatible) used by the TS MCP SDK v2 for tool definitions.

---


## The S06–S10 arc's vocabulary (added 2026-12-29, per the audit)

**The arc** [06–10] — the five-season narrative: S06 builds the multi-agent system in-process; S07 proves it across process and trust boundaries; S08 pays the inherited limits (distance, Byzantine, tenancy, weights); S09 makes the fleet operational (drills, contracts, serving); S10 bridges to the real events. Each season's closing **manifesto** names the honest limits the next season pays.

**The envelope** [06] — the typed inter-agent message: speech-act (the intent), payload (the content), correlation ids — the unit of agent-to-agent communication in the arc.

**The board** [06] — shared state as an append-only log with typed entries; the distributed state of S07 is the same board across the process boundary.

**The fold** [06] — the bounded context hand-off between agents: what one agent's working context carries forward into another's, and what is deliberately left behind.

**The priced hop** [07] — each message crossing a boundary costs latency, serialization, and failure probability; the budget for a hop is designed, not discovered.

**The seam** [08] — the tenant boundary in the multi-tenant fleet: isolation (state, quota, fault), fairness (the scheduler), and the discipline that nothing crosses without the seam's contract (never "everything we have").

**Fixture-recorded** [08–10] — the honest label for synthesized telemetry shaped like real traces (seeded generators): the label rides the data structure itself; the alternative (unlabeled synthetic data presented as real) is the label doctrine's violation.

**The drill harness** [09] — the deterministic chaos-engineering harness: seeded weather events, a steady state, the disproof, the tripwires — rehearsing failures until they are boring.

**The tripwire** [09] — the pre-armed alarm in a drill: the budget/overhead bound that, if exceeded, stops the experiment (the stop condition translated, never deleted).

**The evidence export** [10] — the counsel-facing artifacts from the dispute's records: the every-entry-cited chronology, the custodian's declaration (technical facts only), the exhibits with the produced AND the withheld categories named.

**The two proofs** [10] — the audit's complement: the chain (records attest the *handling*) and the signature (the artifact attests its *identity*) — the single proof is the hole (the wrong artifact, attested).

**The hand-off** [10] — the bridge's product: four runbook protocols with *fillable* fields (the production's names, never the academy's guesses), tested pointers, honest labels — "the crossing is the production's act; the first receipts are theirs to keep."

**The wall** [10] — the honest boundary between the tested side (fixtures, seeds, labels) and the real side: a *feature*, not a limitation — the academy builds and validates the protocols; the first real events' receipts are the production's own.

---

*Forward terms: none outstanding — all ten seasons' load-bearing vocabulary is defined above or in its introducing season's lessons.*

