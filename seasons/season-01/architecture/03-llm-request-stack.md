# Architecture 03 — The LLM Request Stack

> **Part of:** Season 01 reference architecture · **Companion lessons:** 01-13, 01-14 (with 01-09 … 01-12 as substrate)
> **Reused by:** Seasons 02, 05, 08, 09, 10

---

## Why this document exists

"Call the LLM" hides eight layers of engineering decisions. When an agent produces a wrong answer, a timeout, or an invalid JSON payload, the fix lives in exactly one of these layers — and an engineer who cannot name the layers cannot localize the fault. This document gives the one-request anatomy used by the Season 01 labs, the Ops Assistant project, and every later season.

---

## The layers

```
Application (your code — the Ops Assistant CLI, an MCP client, an agent loop)
        │
        ▼
1. PROMPT ASSEMBLY        system prompt + conversation history + tool schemas
                          (what the model is told, in what order, with what role)
        │
        ▼
2. TOKENIZATION           text → token IDs, using the model's own tokenizer
                          (the model never sees characters; it sees IDs)
        │
        ▼
3. CONTEXT BUDGET         count tokens; everything competes for one window;
                          truncate or die (see architecture/04-token-pipeline.md)
        │
        ▼
4. INFERENCE              prefill: process the whole prompt once
                          decode: emit tokens one at a time, each conditioned
                          on all previous tokens (this is the latency floor)
        │
        ▼
5. SAMPLING               per-position probability distribution → chosen token
                          (temperature, top_p, top_k, seeds; predictability vs
                          creativity is decided here, not in the prompt)
        │
        ▼
6. STRUCTURED OUTPUT      constrain decoding to a grammar/schema, or request
      CONSTRAINT          JSON mode; tool-call emission also lives here
        │
        ▼
7. VALIDATION             parse the model's output against the expected type
                          (pydantic); on failure: retry with the error message
        │
        ▼
8. DELIVERY               assistant message (content and/or tool_calls) handed
                          back to the caller
```

```mermaid
flowchart TD
    A["Application — caller with a goal"] --> B["1. Prompt assembly<br/>system + history + tools"]
    B --> C["2. Tokenization<br/>text to token IDs"]
    C --> D["3. Context budget<br/>count and fit the window"]
    D --> E["4. Inference<br/>prefill then decode"]
    E --> F["5. Sampling<br/>temperature, top_p, top_k"]
    F --> G["6. Structured output constraint<br/>schema or JSON mode"]
    G --> H["7. Validation<br/>pydantic parse, retry on failure"]
    H --> I["8. Delivery<br/>assistant message or tool_calls"]
    H -->|"validation fails"| B
```

Note the feedback edge: **validation failure is fed back into prompt assembly** for a bounded retry. This is the smallest self-correcting loop in LLM engineering, and it is a strict subset of the tool-calling loop (`architecture/05-tool-call-loop.md`).

---

## Where Ollama sits

Ollama is a **local model server**. It owns layers 2, 4, and 5 outright (plus the model weights, quantization, and GPU/CPU scheduling) and participates in 6. Your application owns layers 1, 3, 7, 8 — and the network call in between.

```
YOUR APPLICATION                          OLLAMA  (http://localhost:11434)
─────────────────                          ──────────────────────────────────
1. prompt assembly        ─┐
2. context budget          │  HTTP POST
3. pydantic validation  ◀──┼─────────────▶  tokenizer (layer 2 execution)
4. delivery             ─┘   /api/chat      inference engine  (layer 4)
                                            sampler            (layer 5)
                                            structured-output  (layer 6,
                                              constraint          version-dependent)
```

The Season 01 endpoints (verified 2026-12-19; see `references/official-sources.md`):

| Endpoint | Layer(s) it serves | Used in |
|---|---|---|
| `POST /api/chat` | 1→8 as a whole: takes `messages`, optional `tools`, optional `format` (schema); returns an assistant `message` with optional `tool_calls` | 01-13, 01-14, the Ops Assistant |
| `POST /api/generate` | raw completion against a prompt (no chat templating by you; the model's template is applied) | 01-13 |
| `POST /api/embed` | vector embeddings via `all-minilm` (384-dim) — outside this stack, feeds lesson 01-12 | 01-12 |
| `GET /api/tags`, `GET /api/show` | installed-model inventory and model metadata (context length, quantization, template) | environment checks |
| `GET /api/version`, `GET /api/ps` | server version; currently-loaded models | environment checks |

`/api/chat` responses also carry token-usage counters (prompt and generation counts) — the raw material for layer 3's accounting.

---

## Layer notes for the working engineer

**1 — Prompt assembly.** The only layer fully under your control. Ordering matters (system first; tool schemas after; history in order). This layer is where prompt-injection attacks arrive in Seasons 04+ — the stack's security boundary.

**2 — Tokenization.** Not your code, but your responsibility for budgeting: the tokenizer, not your string length, determines cost and fit. "Words" are not the unit; tokens are (lesson 01-11).

**3 — Context budget.** One fixed window holds prompt + tools + history + tool results + the model's *own* generated tokens. Overflow is either an error or silent truncation depending on the server — never acceptable in production code you own. Budget explicitly (architecture/04).

**4 — Inference.** Prefill is parallel over the prompt; decode is inherently sequential, one token at a time. On CPU with `llama3.2` (3B), expect decode to dominate latency: tokens/second, not request latency, is the mental model. Streaming exists because of this layer (Season 10).

**5 — Sampling.** `temperature=0` does not guarantee determinism across versions or hardware — it makes the distribution argmax-shaped. For structured, repeatable ops output, low temperature plus schema validation (layer 7) is the reliable pairing, not temperature alone.

**6 — Structured output constraint.** Two distinct mechanisms, often confused: **JSON mode** (`format: "json"` — the model is steered toward JSON, validity not guaranteed) and **schema-constrained decoding** (pass a JSON schema in `format` — decoding is constrained so output parses by construction; support is version-dependent in Ollama, verified current in the 2026-12-19 baseline). Layers 6 and 7 are complementary, not redundant: constraint reduces validation failures; validation catches what constraint (and non-constrained models) miss.

**7 — Validation.** Parse with pydantic into a typed model; on failure, append the validation error to the conversation and retry, bounded (e.g., ≤ 2 retries). Unbounded retry loops are a production incident waiting to happen.

**8 — Delivery.** The response is either a final assistant message or a `tool_calls` structure — which is the fork that starts `architecture/05-tool-call-loop.md`.

---

## Where this is reused later

| Season | Reuse |
|---|---|
| **02 — MCP Architecture** | MCP's sampling feature maps directly onto layers 4–6 (flagged deprecated per SEP-2577 but still specified — taught with explicit deprecation flags). |
| **05 — Agentic AI Fundamentals** | The agent loop = this stack wrapped in the tool loop; layer-3 budgeting becomes the agent's memory problem. |
| **08 — MCP + Agents** | MCP servers requesting LLM completions on a client's behalf; the stack split across a protocol boundary. |
| **09 — Multi-Agent Systems** | N agents means N concurrent traversals of this stack; budget and fan-out discipline from `architecture/01`. |
| **10 — Production** | Streaming (layer 4), sampling policy, retry budgets (layer 7), token-cost observability (layer 3), degraded-mode operation. |

---

*Companion lessons: `lessons/01-13-llm-inference-engineering.md`, `lessons/01-14-function-calling-structured-outputs-tool-use.md`. Sibling documents: `architecture/04-token-pipeline.md` (layers 2–3 in depth), `architecture/05-tool-call-loop.md` (the loop this stack sits inside). Sources: `references/official-sources.md`.*
