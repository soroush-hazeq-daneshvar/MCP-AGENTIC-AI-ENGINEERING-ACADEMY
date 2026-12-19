# Architecture 04 — The Token Pipeline

> **Part of:** Season 01 reference architecture · **Companion lessons:** 01-11 (depth), 01-10, 01-12
> **Reused by:** Seasons 02, 05, 08, 09, 10
> **Scope:** layers 2–3 of `architecture/03-llm-request-stack.md` — tokenization, chat-template rendering, context accounting, truncation.

---

## Why this document exists

Every hard limit in LLM engineering is a token limit, and every "the model forgot" incident is a context-accounting incident. The pipeline below is deterministic, inspectable, and small enough to build by hand in lesson 01-11 — after which context windows stop being a vague cloud and become a budget you can audit.

---

## From text to token IDs and back

```
RAW TEXT
"Ops Assistant parsed 3 log files."
   │
   │  pre-tokenization: split on a learned pattern
   │  (roughly words, numbers, spaces stay attached to the next word)
   ▼
CHUNKS        ["Ops", " Assistant", " parsed", " 3", " log", " files", "."]
   │
   │  byte-level encoding: every chunk becomes raw UTF-8 bytes
   ▼
BYTES         "Ops" → 79 80 115   " parsed" → 32 112 97 114 115 101 100   ...
   │
   │  BPE merges: repeatedly merge the highest-ranked adjacent pair
   │  (ranks were learned during tokenizer training, frozen since)
   ▼
TOKENS        ["Ops", " Assistant", " parsed", " 3", " log", " files", "."]
   │
   │  vocabulary lookup: token string → integer ID
   ▼
TOKEN IDs     [12879, 40875, 923, 220, 1473, 3414, 13]     ← illustrative only;
   │                                                        real IDs come from the
   │                                                        model's tokenizer
   ▼
MODEL INPUT   one long integer sequence — the only thing the model ever sees
```

Decode is the exact reverse: IDs → token strings → concatenated text. Special tokens (below) are stripped from user-visible output.

```mermaid
flowchart LR
    A["Raw text"] --> B["Pre-tokenization<br/>split into chunks"]
    B --> C["Byte encoding<br/>UTF-8 bytes"]
    C --> D["BPE merge loop<br/>apply learned pair ranks"]
    D --> E["Tokens"]
    E --> F["Vocabulary lookup<br/>token IDs"]
    F --> G["Model input sequence"]
    G --> H["Context budget check<br/>does it fit the window?"]
    H -->|"fits"| I["Inference"]
    H -->|"overflows"| J["Truncation strategy<br/>then re-count"]
    J --> F
```

**Why BPE behaves the way it does** (the parts that matter operationally):

- **Training:** count adjacent pairs across a huge corpus, merge the most frequent pair into a new token, repeat until the vocabulary reaches its size budget. Frequent strings become single tokens; rare ones fragment.
- **Inference:** the merge rules are frozen; tokenizing is a greedy, deterministic rewrite — same text, same IDs, always.
- **Consequences you will observe in lab 01-11:** common words are one token; rare words fragment into 2–5 pieces; numbers tokenize unpredictably (why you count tokens, never characters); a leading space changes the token (`"log"` ≠ `" log"`); non-English text costs more tokens per word.
- **Model-specific:** `llama3.2` uses the Llama 3 family tokenizer with a ≈128,000-token vocabulary. Vocabularies and merge tables differ per model family; never mix tokenizers when counting.

---

## Chat-template rendering

A raw language model does not accept "a list of messages". It accepts one token sequence. The **chat template** — a small text template shipped with the model — flattens your structured messages into that sequence, inserting role markers and special tokens the model was trained to recognize.

```
messages = [
  {"role": "system",    "content": "You are an ops assistant."},
  {"role": "user",      "content": "Classify this incident."},
  {"role": "assistant", "content": "..."},
  {"role": "tool",      "content": "result JSON ..."}     ← appended by the tool loop
]
   │
   │  chat template (Jinja-style; ships with the model)
   ▼
<|begin_of_text|><|start_header_id|>system<|end_header_id|>

You are an ops assistant.<|eot_id|><|start_header_id|>user<|end_header_id|>

Classify this incident.<|eot_id|><|start_header_id|>assistant<|end_header_id|>
```

The special tokens above are the Llama 3 family's (`llama3.2` included) — **model-specific**, and the exact template is shipped in the model's metadata (Ollama exposes it via `GET /api/show`). Two engineering consequences:

1. **Special tokens are part of the budget.** Every turn costs its markers, not just its text — a few tokens per message that add up across a long history.
2. **Template injection is a real attack surface.** User text containing `<|eot_id|>`-style markers can, in a naive implementation, forge turn boundaries. Production stacks escape or strip special tokens from untrusted text (Season 04 develops this).

---

## Context accounting: what consumes the window

The context window is a single fixed budget shared by **everything** in the sequence — prompt side and generation side alike:

| Consumer | Notes |
|---|---|
| System prompt | Always present; fixed cost on every single request |
| Tool schemas | The `tools` array's JSON Schema text — often the *largest* fixed cost once you have several tools |
| Conversation history | Every prior turn, both sides, plus template markers |
| Tool results | Appended verbatim by the loop — a 40 KB log excerpt is thousands of tokens |
| The model's own output | Generated tokens consume the same window as prompt tokens |

**Numbers for the local baseline:** `llama3.2` (3B) supports a 128K-token context window per its model card. Ollama, however, applies a modest default window (4096 tokens in current releases — **version-dependent**) unless you raise it explicitly (the `num_ctx` option). The gap between "the model supports 128K" and "the server gives you 4K" is the single most common local-inference surprise; check it with `/api/show` and set it deliberately.

**Worked example (Ops Assistant, one round):**

```
system prompt                      ~  300 tokens
tool schemas (3 tools)             ~  700 tokens
incident text (user message)       ~  400 tokens
template markers                   ~   30 tokens
                                   ─────────────
prompt subtotal                    ~ 1,430 tokens
model output (classification)      ~  150 tokens   (also consumes the window)
tool result (log excerpt)          ~ 1,200 tokens   (appended for round 2)
                                   ─────────────
round-2 prompt                     ~ 2,780 tokens   ← still fits 4,096, but round 3
                                                      with two more tool results
                                                      will not. Budget before you send.
```

---

## Truncation strategies

When the budget check fails, you must shed tokens *before* the request. The strategies, in increasing aggressiveness:

1. **Cap tool results at the source.** Truncate log excerpts to N lines / M characters when the tool returns them — cheapest place to cut, and the model rarely needs the tail.
2. **Drop oldest turns first** (sliding window). Keep the system prompt and tool schemas *always*; evict the oldest user/assistant pairs. Tool results older than the current round are usually dead weight.
3. **Summarize evicted history.** Replace dropped turns with a short assistant-authored summary — trades a small fixed cost for the information that survived.
4. **Drop whole tools.** If the budget is tight, remove a tool's schema entirely (the model cannot call what it cannot see). Season 05 formalizes this as tool selection.
5. **Hard fail.** In a read-only ops tool, a request that still does not fit after truncation should fail loudly, not silently degrade.

Rule of thumb: **system prompt and tool schemas are structural, history is fungible, the current round's tool results are sacred.**

```
CONTEXT WINDOW (fixed, e.g. num_ctx = 4096)
┌─────────────────────────────────────────────────────────────┐
│ system │ tool schemas │ history ... │ round-N tool results │ ← generation
│  keep  │    keep     │  evict from │       keep            │    must fit
│ always │   always   │  the left   │                       │
└─────────────────────────────────────────────────────────────┘
```

---

## Where this is reused later

| Season | Reuse |
|---|---|
| **02 — MCP Architecture** | Token limits surface in MCP tool results and sampling parameters; why large tool outputs are a protocol-level concern, not just a prompt concern. |
| **05 — Agentic AI Fundamentals** | The agent's memory *is* this budget: what to keep, summarize, or drop each round — the truncation ladder becomes memory policy. |
| **08 — MCP + Agents** | MCP tool results feeding an agent's window; budgeting across multiple servers' outputs. |
| **09 — Multi-Agent Systems** | Per-agent context budgets; delegating work to keep each agent's window small; message-size discipline between agents. |
| **10 — Production** | Context-window observability, prompt caching economics, cost-per-request accounting, graceful degradation under long histories. |

---

*Companion lessons: `lessons/01-11-tokens-tokenization-context-windows.md` (build and measure this pipeline), `lessons/01-12-embeddings-vector-similarity-rag.md` (what the same tokenization means for embeddings). Sibling documents: `architecture/03-llm-request-stack.md`, `architecture/05-tool-call-loop.md`. Sources: `references/official-sources.md`.*
