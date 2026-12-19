# Chapter 01-11 — Tokens, Tokenization, and Context Windows

> **Chapter code:** 01-11  
> **Chapter title:** Tokens, Tokenization, and Context Windows  
> **Estimated study time:** 4–6 hours  
> **Prerequisite chapters:** 01-09 (model-as-artifact, tensors), 01-10 (transformer attention, KV cache concept).

## 1. Chapter Introduction

Every interaction with an LLM — every prompt, every tool definition, every retrieved document — is first converted to a sequence of integers called tokens. Those integers are what the model actually reads, and every one of them consumes part of a finite budget: the context window. Exceed it and the model silently truncates; budget too tightly and the model loses visibility into your prompt's structure.

This chapter builds the mechanics from the byte level up: how BPE (Byte Pair Encoding) turns "the service on host-7 is down" into `[576, 1234, 276, 12028, 45, 374, 1230]`, how chat templates wrap those tokens in role markers, and how to do the arithmetic that keeps a 10-turn agent conversation alive inside an 8k window with 5 tools and Retrieval-Augmented Generation (RAG) documents. You implement a toy BPE trainer and tokenizer from scratch — standard library only — in ~60 lines of Python.

## 2. Learning Objectives

After completing this chapter, you can:

1. Define a token as a subword unit and explain why subword tokenization wins over character-level and word-level.
2. Describe the BPE algorithm step by step: initial byte-level vocabulary, merge-table construction via frequency, encoding via merge application.
3. Implement a BPE trainer and encoder in pure Python (stdlib only) on a small corpus.
4. Explain chat templates: how system/user/assistant turns and tool definitions are encoded into a single token sequence.
5. Budget tokens for an agent conversation: system message + tool schemas + N-turn history + user query + expected output ≤ context window.
6. Compute the KV cache memory formula from first principles and explain why context length costs RAM, not just token budget.
7. Use Ollama's `num_ctx`, `/api/show` (`llama.context_length`), `prompt_eval_count`, and `eval_count` to inspect and control context.
8. Articulate the token/character rule of thumb (~4 characters/token for English) and its operational limits.

## 3. Prerequisites

- **From this academy:** Chapters 01-09 (model artifacts, Ollama API vocabulary) and 01-10 (attention, KV cache concept, causal masking).
- **Python policy:** Python 3.12 standard library only for the BPE implementation; `httpx` for the Ollama API examples. All code in this chapter can be run with only the standard library except the Ollama interactions.

## 4. Theory: Detailed Explanation

### 4.1 What a token is

A token is an integer index into the model's vocabulary. The vocabulary is a set of token strings (the model knows these) and their IDs (0 to vocab_size-1). Tokens are subword units — they sit between characters (too many, too little meaning per token) and whole words (too many unique words, explosive vocabulary). The vocabulary is part of the model artifact: it lives in the GGUF as `tokenizer.ggml.tokens`, `tokenizer.ggml.merges`, etc.

A 3-character word like "the" is typically one token. A 12-character word like "orchestration" might be two: `["orchestr", "ation"]`. The tokenizer is a compression scheme optimized for the training corpus: common sequences become single tokens, rare sequences are assembled from subword pieces.

Rule of thumb for English: ~4 characters per token. Operational limits: code (denser), non-English languages (can be 2–3× more tokens per character), and repeated whitespace/junk (unpredictable). Measure, don't assume — Ollama reports actual token counts (`prompt_eval_count` for input, `eval_count` for output) in every `/api/generate` response.

### 4.2 BPE (Byte Pair Encoding): the algorithm

BPE is the dominant tokenization algorithm in modern LLMs (GPT family, LLaMA family). Its mechanics:

1. **Initial vocabulary.** Start with 256 byte values as tokens — every possible byte is a token. This means the tokenizer can encode *any* Unicode text (because all Unicode becomes bytes), and there is no `<unk>` token.
2. **Merge learning (training).** On the training corpus:
   - Tokenize every document into its byte-level tokens (each byte is one "token" at this stage).
   - Count adjacent pairs across the entire tokenized corpus.
   - Merge the most frequent pair into a new token, replace all occurrences in the corpus.
   - Add the merged token to the vocabulary.
   - Repeat until the vocabulary reaches the target size (e.g., 50,000 merges on top of the 256-byte base).
3. **Encoding (inference).** On new text:
   - Start with byte-level tokens.
   - Apply the learned merge rules in order (from most frequent to least frequent).
   - Result: a sequence of subword token IDs.

The merge order (a ranked list of byte-pair → new-token rules) is the "merge table" — the model's encoding recipe. Different BPE models have different merge tables.

**The GPT-2 vocabulary:** 256 byte tokens + 50,000 merges + 1 end-of-text token = 50,257 tokens. Modern models have 100k–200k+ tokens (LLaMA: 128k tokens, visible in `/api/show` as `llama.vocab_size`).

### 4.3 Special tokens

The vocabulary includes structural tokens beyond text:

- **BOS/EOS** (beginning/end of sequence): mark document boundaries during training; in chat, EOS is the signal "I'm done talking." `/api/show` reports token IDs via `tokenizer.ggml.bos_token_id` and `eos_token_id`.
- **Role markers** (chat templates): `<|im_start|>system\n`, `<|im_end|>\n`, etc. These are just tokens — the model learned from training data that these tokens denote a structure to follow.
- **Pad token** (where used): fill sequences to uniform length in batched training; not used in generate mode.

### 4.4 Chat templates

When you send messages to `/api/chat`, Ollama internally applies the model's chat template (a Jinja2 template stored in the model file; visible in `/api/show` under the `template` field). The template converts structured messages to a flat token sequence:

```
messages = [
  {"role": "system", "content": "You are an ops assistant."},
  {"role": "user", "content": "Check host-7."},
]

↓↓↓ (template rendering, simplified for LLaMA 3.x)

<|begin_of_text|><|start_header_id|>system<|end_header_id|>

You are an ops assistant.<|eot_id|><|start_header_id|>user<|end_header_id|>

Check host-7.<|eot_id|><|start_header_id|>assistant<|end_header_id|>
```

Every angle-bracketed segment is one or more tokens. The assistant turn reads all preceding tokens (causal mask ensures this), including the system instruction, the user message, and the assistant header — this is why the model "knows" it should respond as an assistant.

**Tool schemas in the context.** When you send `tools=[{...}]` to `/api/chat`, the schemas are injected into the system message or a dedicated tool-definition section in the template. They consume token budget. A moderate tool schema (name, 2-line description, 3 parameters with descriptions) can easily cost 200–400 tokens. Five such tools: ~1,500 tokens. This is real cost against the context window — budget it.

### 4.5 Context window: what counts

The context window (often called `num_ctx` in Ollama) is the maximum number of tokens the model can attend to simultaneously. It is an architectural limit set during training (embedding dimension, RoPE configuration, attention mask parameters) and stored in the GGUF as `llama.context_length`. At runtime, Ollama respects the smaller of `num_ctx` in your request and the model's architectural limit.

**Everything counts.** The token budget consumed by a single `/api/chat` request includes:

1. System prompt (your instructions + possibly injected tool schemas).
2. Full conversation history (all turns, including timestamps if you add them).
3. Tool results (the content strings you append as `role: "tool"` messages — often long).
4. The model's responses (all of them — the context includes the assistant's own past output).
5. The current user message.

This is why a "10-turn conversation with RAG" is a budget problem, not an architecture detail.

**Truncation behavior.** When the total context exceeds the window, the model's inference backend truncates the oldest tokens (by default, dropping from the front of the prompt). Older parts of the conversation disappear silently. Strategies (Section 5 and the Ollama `num_keep` option) can control this, but the root cause is always: you sent more tokens than the window.

### 4.6 KV cache memory formula

From Chapter 01-10: for autoregressive decoding, the model caches K and V tensors for every past token, per layer, per head. The memory consumed by a full context of `n` tokens:

```
KV_cache_bytes = 2  ×  n_layers  ×  n_kv_heads  ×  head_dim  ×  n  ×  bytes_per_element
               ↑    ↑            ↑              ↑           ↑       ↑
             K + V  layers     KV heads     per-head dim  tokens   f16=2, f32=4
```

For a LLaMA 3.2-class model (approximate figures; vary by exact model):
- n_layers ≈ 28
- n_kv_heads ≈ 8 (GQA, shared across query heads)
- head_dim ≈ 128
- bytes_per_element = 2 (f16)

At n = 8192 tokens: `2 × 28 × 8 × 128 × 8192 × 2 ≈ 940 MB`. At n = 128k tokens: `≈ 14.7 GB` — larger than the model weights themselves (2 GB). This is the operational constraint that makes context-window management a capacity-planning exercise, not a quality-of-life preference.

### 4.7 Truncation strategies

When conversations grow past the window, you have options:

- **Sliding window (default in many backends):** drop the oldest N tokens, keeping the most recent. Simple, breaks if early conversation contains critical context (e.g., the original system prompt).
- **Summarization:** before truncation, ask the model to summarize the conversation so far, then replace the history with the summary + recent turns. Costs tokens for the summarization step but preserves semantic context.
- **Importance-based retention:** track which past messages are referenced in recent turns and keep those. Research-grade; not available in Ollama directly.
- **Structured rotation:** append messages to a fixed-size circular buffer; oldest messages are dropped, but the system prompt and `num_keep` most recent tokens are always retained. Ollama supports `num_keep` as an option to preserve the first N tokens.

The practical Season 01 strategy: budget aggressively, set `num_ctx` at startup, monitor `prompt_eval_count` in responses to verify you are not hitting the ceiling, and design the agent loop (Chapter 01-14) to emit summary messages when the context approaches a configurable threshold.

## 5. Fundamental Concepts

| Concept | Definition | Operational implication |
|---|---|---|
| Token | Integer ID in vocabulary | The atomic unit of the model's I/O |
| Vocabulary | Set of token strings + IDs | Fixed at training; stored in GGUF |
| Merge table | Ranked list of BPE merge rules | The encoding algorithm; part of the artifact |
| Special token | BOS, EOS, role markers | Structural, not content |
| Chat template | Jinja2 template converting messages → token sequence | Model-specific; `/api/show` reports it |
| Context window | Max tokens the model attends to | Hard limit; truncation is silent |
| `num_ctx` | Runtime context limit (Ollama option) | Override lower than model's architectural max |
| `prompt_eval_count` | Tokens in the prompt (reported per request) | Your actual prompt-token consumption |
| `eval_count` | Tokens generated (reported per request) | Your actual output-token consumption |
| KV cache | Stored K/V for past tokens × layers × heads | The RAM cost of a large context |
| Truncation | Dropping oldest tokens when context full | Deletes information silently |
| `num_keep` | Preserve first N tokens during truncation | Protect system prompt |

## 6. Technical Architecture

The tokenization pipeline from application to model:

```
┌─────────────────────────────────────────────────────────────────┐
│ APPLICATION LAYER                                                │
│   messages = [{role: "system", content: ...}, ...]              │
│   + tools = [{type: "function", function: {...}}, ...]          │
├─────────────────────────────────────────────────────────────────┤
│ CHAT TEMPLATE (Ollama server)                                    │
│   Jinja2 template from model artifact → flat string             │
│   e.g., "<|begin_of_text|><|start_header_id|>system<|end...>"   │
├─────────────────────────────────────────────────────────────────┤
│ TOKENIZER (same as used in pretraining)                          │
│   byte-level BPE: bytes → initial tokens → apply merges → IDs   │
│   vocabulary size: 128k–200k tokens                              │
├─────────────────────────────────────────────────────────────────┤
│ EMBEDDING (Chapter 01-12)                                        │
│   token IDs → embedding vectors → transformer (Ch. 01-10)       │
├─────────────────────────────────────────────────────────────────┤
│ DECODER (after generation)                                       │
│   token IDs → apply merge rules in reverse → bytes → UTF-8 text │
└─────────────────────────────────────────────────────────────────┘
```

The context window constraint spans layers 1–4: everything before the model must fit in one token sequence ≤ `num_ctx`.

## 7. Internal Execution Details

**Ollama's token-count reporting.** Every `/api/generate` and `/api/chat` response (final JSON object) includes `prompt_eval_count` (tokens consumed by the prompt including all conversation history) and `eval_count` (tokens generated). The `/api/show` response (under `model_info`) includes `llama.context_length` (the model's architectural maximum) and `llama.vocab_size`. The `num_ctx` option in your request overrides the context length from the Modelfile — set it explicitly.

**What happens inside the server on token overflow.** The Ollama server (backed by llama.cpp) maintains a logical context buffer of size `num_ctx`. When the current token sequence exceeds this buffer, the oldest tokens are evicted from the KV cache — they are no longer available for attention. The model continues generating using only the remaining tokens. There is no error — the model simply "forgets" the truncated portion. This is the silent-degradation behavior that makes budget monitoring essential.

**BPE at the byte level, concretely:**

```
"host-7" → UTF-8 bytes: [68, 6F, 73, 74, 2D, 37]  (hex)
Each byte is initially one token → apply merges:
  "h"+"o"→"ho"  "s"+"t"→"st"  "ho"+"st"→"host"  "host"+"-"→"host-"
  "host-"+"7"→"host-7"
Result: single token.

"kubernetes" might encode as ["kuber", "netes"] if "uber" is more common than "ern". The merge is purely frequency-driven; the token boundaries don't respect linguistic morphology.
```

## 8. Diagrams

**Context window budget for an agent conversation:**

```
┌────────────────────────────────────────────────────────────────────┐
│ CONTEXT WINDOW: 8192 tokens                                         │
├────────────────────────────────────────────────────────────────────┤
│ <|begin_of_text|>                                                  │ 1 token
│ <|start_header_id|>system<|end_header_id|>                         │ ~5 tokens
│ You are an ops assistant... (system prompt)                        │ ~40 tokens
│ <tool_definitions> (5 tools, schemas)                              │ ~1500 tokens
│ <|start_header_id|>user<|end_header_id|>                           │ ~5 tokens
│ Check the status of all hosts.                                      │ ~8 tokens
│ <|start_header_id|>assistant<|end_header_id|>                      │ ~5 tokens
│ tool_calls: service_status(host-1), service_status(host-2), ...    │ ~60 tokens
│ <tool_results> (5 tool results)                                    │ ~500 tokens
│ ... repeat 5 more turns ...                                        │ ~3000 tokens
│ <|start_header_id|>assistant<|end_header_id|>                      │ ~5 tokens
│ (model's final answer)                                             │ ~200 tokens
├────────────────────────────────────────────────────────────────────┤
│ total used: ~5000–7000 tokens     headroom: ~1000–3000 tokens      │
└────────────────────────────────────────────────────────────────────┘
```

When the budget reaches ~85% of the window, the agent loop should emit a summarization step or force early termination. The `num_keep` option preserves the system prompt from truncation.

## 9. Code Examples

### 9.1 Example 1 — toy BPE trainer and encoder (~60 lines, stdlib only)

```python
"""A minimal BPE tokenizer: train on a corpus, encode/decode.

Run: python bpe_toy.py
"""
import sys
from collections import Counter


def get_stats(ids: list[int]) -> Counter[tuple[int, int]]:
    """Count adjacent pairs."""
    return Counter(zip(ids, ids[1:]))


def merge(ids: list[int], pair: tuple[int, int], new_id: int) -> list[int]:
    """Replace all occurrences of `pair` with `new_id`."""
    result: list[int] = []
    i = 0
    while i < len(ids):
        if i < len(ids) - 1 and ids[i] == pair[0] and ids[i + 1] == pair[1]:
            result.append(new_id)
            i += 2
        else:
            result.append(ids[i])
            i += 1
    return result


def train(corpus: str, vocab_size: int) -> dict[tuple[int, int], int]:
    """Train BPE merge table on `corpus`."""
    ids = list(corpus.encode("utf-8"))  # byte-level initial tokens
    merges: dict[tuple[int, int], int] = {}
    n_merges = vocab_size - 256
    for i in range(n_merges):
        stats = get_stats(ids)
        if not stats:
            break
        pair = stats.most_common(1)[0][0]
        new_id = 256 + i
        ids = merge(ids, pair, new_id)
        merges[pair] = new_id
        if i < 5 or i >= n_merges - 5:
            print(f"merge {i:4d}: {pair!r} → {new_id}")
    return merges


def encode(text: str, merges: dict[tuple[int, int], int]) -> list[int]:
    """Encode text using learned merge table."""
    ids = list(text.encode("utf-8"))
    while len(ids) >= 2:
        stats = get_stats(ids)
        pair = min(stats, key=lambda p: merges.get(p, float("inf")))
        if pair not in merges:
            break
        ids = merge(ids, pair, merges[pair])
    return ids


def decode(ids: list[int]) -> str:
    """Decode token IDs back to UTF-8 text.

    Only works when all IDs < 256 (byte tokens). For merged tokens, this
    is a simplification — a real tokenizer stores a decode table mapping
    each merged ID to its byte expansion.
    """
    return bytes(b for b in ids if b < 256).decode("utf-8", errors="replace")


def main() -> None:
    corpus = (
        "the service on host-7 is down\n"
        "the service on host-3 is up\n"
        "check the host status\n"
        "restart the service on host-7\n"
    )
    print(f"corpus ({len(corpus)} chars):\n{corpus}")

    merges = train(corpus, vocab_size=300)  # 256 bytes + 44 merges

    test = ["the service on host-7 is down",
            "the host status on host-3",
            "unknown-host-99"]
    for t in test:
        enc = encode(t, merges)
        print(f"'{t}' → {len(enc):2d} tokens: {enc}")


if __name__ == "__main__":
    main()
```

### 9.2 Example 2 — KV cache memory calculator

```python
"""KV cache memory formula, parametrized.

Run: python kv_cache_calc.py
"""
import sys


def kv_cache_mb(
    n_layers: int,
    n_kv_heads: int,
    head_dim: int,
    num_ctx: int,
    bytes_per_elem: int = 2,
) -> float:
    """Return KV cache size in megabytes."""
    elem = 2 * n_layers * n_kv_heads * head_dim * num_ctx * bytes_per_elem
    return elem / 1024**2


def main() -> None:
    # Values for llama3.2-class models (from GGUF metadata).
    # These are representative, not guaranteed exact for every model.
    configs = {
        "llama3.2-class (3B)": (28, 8, 128),
        "larger-class (7B)": (32, 8, 128),
        "hypothetical large": (40, 8, 128),
    }
    contexts = [2048, 4096, 8192, 16384, 32768, 128_000]

    for name, (layers, heads, dim) in configs.items():
        print(f"\n--- {name}: layers={layers}, kv_heads={heads}, head_dim={dim} ---")
        for ctx in contexts:
            mb = kv_cache_mb(layers, heads, dim, ctx)
            print(f"  num_ctx={ctx:>6d}: {mb:>8.1f} MB")


if __name__ == "__main__":
    main()
```

### 9.3 Example 3 — inspect Ollama's token counts and context metadata

```python
"""Read context-related metadata from a running Ollama server.

Requires: ollama serve, llama3.2 pulled.
Run: python ollama_context_info.py
"""
import httpx

BASE = "http://localhost:11434"


def main() -> None:
    with httpx.Client(base_url=BASE, timeout=60.0) as client:
        show = client.post("/api/show", json={"model": "llama3.2"}).json()
        info = show["model_info"]
        ctx_len = info.get("llama.context_length", "N/A")
        vocab = info.get("llama.vocab_size", "N/A")
        bos = info.get("tokenizer.ggml.bos_token_id", "N/A")
        eos = info.get("tokenizer.ggml.eos_token_id", "N/A")
        print(f"arch context length: {ctx_len}")
        print(f"vocab size         : {vocab}")
        print(f"BOS token id       : {bos}")
        print(f"EOS token id       : {eos}")

        # Do a real generation and read back token counts.
        resp = client.post("/api/generate", json={
            "model": "llama3.2",
            "prompt": "Check the service status on host-7.",
            "stream": False,
            "options": {"num_ctx": 2048},
        }).json()
        print(f"\n--- generation report ---")
        print(f"prompt_eval_count  : {resp.get('prompt_eval_count')}")
        print(f"prompt_eval_cached : {resp.get('prompt_eval_cached_count', 'N/A')}")
        print(f"eval_count         : {resp.get('eval_count')}")
        tps = resp["eval_count"] / resp["eval_duration"] * 1e9
        print(f"tokens/sec         : {tps:.1f}")
        # Character-level rule-of-thumb check
        prompt_chars = len("Check the service status on host-7.")
        print(f"prompt chars       : {prompt_chars}")
        print(f"chars/token approx : {prompt_chars / resp['prompt_eval_count']:.1f}")


if __name__ == "__main__":
    main()
```

## 10. Practical Engineering Scenarios

**Scenario: token budgeting for a 10-turn agent with 5 tools (8k context).** Budget:

| Component | Estimated tokens |
|---|---|
| System prompt + instructions | 50–100 |
| 5 tool definition schemas | 1,200–1,800 |
| 10 user-assistant-tool turns (avg 150/turn) | 1,500 |
| RAG documents (2 × 500-token chunks) | 1,000 |
| Expected final assistant output | 300 |
| **Total** | **~4,300–4,700** |

Conclusion: a 10-turn conversation plus tool definitions plus retrieval comfortably fits in 8k context on this workload. Room for growth only if tool results and documents stay tight. If a tool returns 2,000 tokens per invocation, the agent must summarize before accumulating beyond 3–4 turns.

**Scenario: the 128k context trap.** A model advertises 128k context. You paste a 50k-token crash log. The KV cache for 50k tokens is ~5 GB (from Example 2). On your 16 GB machine: 2 GB for weights + 5 GB for KV cache = 7 GB — fits. But attention on the first token after prefill involves computing dot products against 50k keys, per head, per layer. The time arrives as `prompt_eval_duration` (prefill) — a 50k-token prompt will take noticeable seconds on CPU. The rule: "the model can attend" is not "the model can attend quickly." Chapter 01-13 quantifies this.

## 11. Common Mistakes

1. **Assuming chars ≈ tokens universally.** ~4 chars/token holds for English prose. Code, JSON, non-English languages, and SQL are denser or sparser. Measure with `prompt_eval_count`.
2. **Forgetting tool-schema token cost.** Each tool's JSON Schema is injected into the context and consumes budget. Five tools with 3–5 parameter descriptions each: easily 1,500 tokens. This is paid on every request when `tools` is present.
3. **Hardcoding context limits.** If you write `num_ctx=8192` in your service config and later switch to a model trained for 128k, you left headroom on the table. Read `llama.context_length` from `/api/show` at startup.
4. **Ignoring that model output also consumes context.** An agent that generates 500 tokens per turn, 10 turns deep, has added 5,000 tokens of its own output to the context. This is not free — it consumes KV cache and attention budget.
5. **Assuming truncation preserves structure.** When the oldest tokens are dropped, the system prompt may disappear unless `num_keep` is set. Design so your critical instructions are in the system prompt AND you set `num_keep` to protect it.

## 12. Security Implications

**Tokenization oddities as an input-surface risk.** Unicode canons (composed vs decomposed forms, zero-width joiners, bidirectional control characters) map to tokens in non-obvious ways. A carefully crafted sequence can force many tokens from a few visible characters — inflating the context with attacker-controlled tokens. The model does not distinguish "real content" from "spacer tokens"; a malicious input can consume budget and force truncation of legitimate context. Validate input length by actual token count, not character count.

**Huge repeated tokens.** Some tokenizer behaviors can be provoked into worst-case tokenization (e.g., a string of rare Unicode codepoints that produces one token per byte). In the extreme, this is a resource-exhaustion vector because each token adds to the KV cache. Mitigations: caps on `num_ctx` and `num_predict`, input sanitization, and per-request timeouts.

**Model file tokenizer as supply chain.** The `tokenizer.ggml.tokens` and `tokenizer.ggml.merges` arrays live in the GGUF and are loaded at runtime — they have no integrity verification beyond the file digest. A tampered tokenizer could, for example, map a control token to a sequence that produces arbitrary model behavior. The file digest from `/api/tags` covers the filled file; verify it.

## 13. Performance Considerations

- **Tokenization cost (at prompt time).** BPE encoding of a 10k-token prompt on CPU takes milliseconds — negligible compared to inference. The expensive part is the forward pass over those tokens (prefill), not the tokenization.
- **KV cache as the dominant memory consumer for large contexts.** At 128k context, the KV cache can be many times the model weight size. The formula is in Section 9.2 — recompute it for your model/machine pair.
- **Token-per-second throughput vs context.** Decode speed (tokens/second, computed as `eval_count/eval_duration*1e9`) is stable for a given model, independent of context length — only one new token's K/V is computed per step. But prefill speed (`prompt_eval_duration`) scales linearly with prompt length because every prompt token is processed in one parallel batch. A 20k-token prompt prefill takes ~20× longer than a 1k-token prompt.
- **Context filling patterns.** A server that handles many concurrent requests, each with large contexts, consumes RAM in aggregate per the KV cache formula — independent of compute throughput. This is a memory-planning exercise, not a CPU-planning exercise.

## 14. Engineering Trade-offs

- **Small context (4k–8k) vs large context (32k–128k).** Small context: less RAM, faster prefill, easier to test. Large context: can process long logs without chunking, supports deeper conversations, costs more RAM per request. For Season 01 Ops Assistant (laptop class): 4k–8k is the default; test with `num_ctx` before upgrading.
- **Summarization vs truncation.** Summarization preserves semantics but costs an extra model call; truncation is free but drops information. For multi-turn agents where early instructions matter, summarization wins. For streaming log processing, sliding-window truncation wins. Design your loop (Chapter 01-14) with `tokio::select!`/`asyncio.gather` to insert a summarization step dynamically when the context bucket reaches a threshold.
- **`num_keep` usage.** Set `num_keep` to preserve system prompt tokens during truncation. Cost: those tokens become part of every sequence (they can't be freed even if stale). Benefit: your instructions survive context pressure.

## 15. Official References

All URLs accessed 2026-12-19.

1. Ollama API docs — `/api/generate` (streaming, `prompt_eval_count`, `eval_count`, `num_ctx`, `num_keep`, `num_predict`), `/api/show` (`llama.context_length`, `tokenizer.ggml.*`), Modelfile options: https://github.com/ollama/ollama/blob/main/docs/api.md (version-dependent; contents matched to the snapshot fetched on access date).
2. Ollama Modelfile docs — `PARAMETER num_ctx`, `num_keep`, `num_predict`: https://github.com/ollama/ollama/blob/main/docs/modelfile.mdx (version-dependent).
3. GGUF specification — tokenizer section (`tokenizer.ggml.model`, `tokenizer.ggml.tokens`, `tokenizer.ggml.merges`, `bos_token_id`, `eos_token_id`): https://github.com/ggml-org/ggml/blob/master/docs/gguf.md (living document; format versioned at v3).
4. Hugging Face tokenizer summary — BPE algorithm, byte-level BPE, vocabulary size conventions: https://huggingface.co/docs/transformers/tokenizer_summary (stable conceptual page; vocabulary counts are illustrative).
5. Andrej Karpathy microgpt — character-level tokenizer as the "simplest possible" baseline for understanding tokenization: https://karpathy.github.io/2026/02/12/microgpt/ (stable blog post).
6. Python `collections.Counter` docs (used in the BPE implementation): https://docs.python.org/3/library/collections.html#collections.Counter (version-dependent; Python 3.12 docs).

## 16. Practical Exercises

The matching exercise file is [`exercises/exercise-01-11.md`](../exercises/exercise-01-11.md) (repo-relative: `seasons/season-01/exercises/exercise-01-11.md`). Highlights:

- **Exercise 01-11-3 (debugging):** a token budget spreadsheet with silent truncation — find where the model is dropping context by comparing expected `prompt_eval_count` against `num_ctx`.
- **Exercise 01-11-4 (design):** design the context-management strategy for the Ops Assistant: when to summarize, when to cap turns, and what `num_keep` value to set.
- **Exercise 01-11-5 (advanced):** extend the toy BPE to store a decode table and handle multi-byte UTF-8 sequences correctly.

## 17. Knowledge Review

1. **Q: Why does BPE start with 256 byte tokens, and what problem does that solve?**
   A: Every possible Unicode character is a sequence of bytes, so every text is encodable — no `<unk>` token is needed. This also means the vocabulary is language-neutral at the byte level; the merge table learns language-specific patterns from data.
2. **Q: At 4 bytes per token (float32), what is the KV cache size for a model with 32 layers, 8 KV heads, head dim 128, serving a single 16k-token context?**
   A: `2 × 32 × 8 × 128 × 16384 × 4 = 4,294,967,296 bytes ≈ 4.3 GB`. This exceeds the weight file size for a 3B model — the KV cache is the dominant consumer.
3. **Q: Your `num_ctx` is 4096 but Ollama reports `prompt_eval_count: 3900` and `eval_count: 250`. Why are you near the limit, and what happens if you add a 500-token document?**
   A: 3,900 prompt tokens + 250 model-generated tokens = 4,150 of 4,096 consumed. Adding a 500-token document pushes the total to 4,650 — exceeding the window. Oldest tokens (including possibly your system prompt) are silently truncated.
4. **Q: What does `num_keep` do, and when is it essential?**
   A: `num_keep` preserves the first N tokens from truncation. It is essential when the system prompt must survive context pressure — without it, the oldest tokens (the system prompt) are the first to be evicted.
5. **Q: Why is ~4 chars/token a rule of thumb and not a constant?**
   A: English words average ~5 characters and compress to ~1–1.5 tokens; spaces and punctuation are individual tokens; the average across prose comes to ~4. Code (denser tokenization) and non-Latin scripts (sparser tokenization — the merge table was trained on Latin-heavy data) diverge. Measure per workload.

## 18. Chapter Examination

The chapter examination for 01-11 is maintained in `assessments/season-01/quizzes/quiz-01-11.md` (repo-root-relative path). It tests: BPE algorithm trace-by-hand, token budgeting arithmetic, KV cache formula, chat template role, and truncation behavior.
