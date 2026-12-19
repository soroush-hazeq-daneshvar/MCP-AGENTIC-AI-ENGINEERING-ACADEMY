# Chapter 01-13 — LLM Inference Engineering

> **Chapter code:** 01-13  
> **Chapter title:** LLM Inference Engineering  
> **Estimated study time:** 4–6 hours  
> **Prerequisite chapters:** 01-09 (model artifact), 01-10 (transformer mechanism), 01-11 (tokens, context windows, KV cache).

## 1. Chapter Introduction

Running a model is not calling a function. It is operating a server that streams mathematics through memory bandwidth, and every quality-of-service knob — temperature, context size, output length, sampling strategy — is a parameter you set at request time. This chapter is the inference operator's manual: what each Ollama option does to the token probability distribution, how to read the performance telemetry buried in every response, and how to tune for the two poles of the Season 01 workload — deterministic classification (identify the severity of this incident) and creative drafting (write the post-mortem narrative).

You will measure cold vs warm latency, compute tokens/second from the verified fields, and map the response time anatomy onto your laptop's memory subsystem. By the end, the inference endpoint is a managed service, not a black box.

## 2. Learning Objectives

After completing this chapter, you can:

1. Describe autoregressive decoding: logits → softmax → sample → next token → repeat, and name the point where each sampler parameter intervenes.
2. Explain every verified Ollama sampler option — `temperature`, `top_k`, `top_p`, `min_p`, `seed`, `num_predict`, `stop`, `num_ctx`, `repeat_penalty` — and state the use case for each.
3. Distinguish between the two structured-output modes (`format="json"` vs `format={<JSON schema>}`) and state the "you must instruct the model" caveat for JSON mode.
4. Read the response telemetry fields (`total_duration`, `load_duration`, `prompt_eval_duration`, `eval_duration`, `prompt_eval_count`, `eval_count`) and compute tokens/sec with the verified formula.
5. Diagram the inference latency anatomy: cold start (load_duration), prefill (prompt_eval), decode (eval) — and explain why prefill is high-throughput and decode is low-throughput.
6. Configure `keep_alive` for residency strategy, reload costs, and memory budget.
7. Tune parameters for two concrete incident-response workloads: deterministic classification and creative drafting.
8. Read the Ollama server concurrency model: parallel requests, queuing, memory implications.

## 3. Prerequisites

- **From this academy:** Chapters 01-09 (model artifact, RAM arithmetic), 01-10 (attention, KV cache), 01-11 (tokens, context windows, `prompt_eval_count`, `eval_count`).
- **Python policy:** Python 3.12, `httpx`. No additional third-party libraries needed for this chapter.
- **Environment:** Ollama running locally with `llama3.2` pulled.

## 4. Theory: Detailed Explanation

### 4.1 Autoregressive decoding: the loop

Inference runs this loop until a stop condition:

```
1. Model forward pass: current token sequence → logits vector (size = vocab_size)
2. Optional logit manipulation: apply sampler parameters (temperature, top_k, top_p, min_p, repeat_penalty)
3. Softmax: logits → probability distribution over all tokens
4. Sample one token from the distribution
5. Append sampled token to the sequence; feed back as the new input
6. Stop if: token is EOS, token matches a stop sequence, eval_count ≥ num_predict, or total sequence exceeds num_ctx
```

Every step except the forward pass costs negligible compute. The forward pass streams essentially the entire model weights through the CPU cache per token — that is the dominant cost.

### 4.2 The sampler parameters (verified, Ollama options)

All sampler parameters are passed in the `options` object of `/api/generate` and `/api/chat`. The Ollama Modelfile documentation lists all supported options; the API reference shows the full parameter set. Here is what each does:

| Parameter | Type | Effect | Use case |
|---|---|---|---|
| `temperature` | float (default: varies per model) | Flattens the softmax distribution: higher = more uniform. Divide logits by temperature before softmax. temp→0 = nearly greedy. | 0–0.3 for classification; 0.7–1.0 for creative |
| `top_k` | int | Restrict sampling to the k highest-logit tokens (others get probability 0) then renormalize. | k=1 → greedy; k=40 → common for creative tasks |
| `top_p` (nucleus) | float [0,1] | Restrict to the smallest set of tokens whose cumulative probability ≥ p and renormalize. | 0.9–0.95 common for chat |
| `min_p` | float [0,1] | Drop tokens with probability < min_p × max_probability. A relative cutoff — adapts to the distribution's sharpness. | 0.0–0.1; alternative to top_p |
| `seed` | int | Set the pseudo-random number generator seed for the sampler. | Reproducibility within a build/hardware (Chapter 01-09, Section 4.8) |
| `repeat_penalty` | float > 1.0 | Penalize tokens that have already appeared in the sequence by dividing their logits by this value. | 1.0–1.2; prevents looped output |
| `stop` | string or array | Token text at which generation terminates. | `["\n", "User:"]` stops at newline or user turn |
| `num_predict` | int | Maximum tokens to generate. | Always set; prevents runaway generation |
| `num_ctx` | int | Context window size for this request. | ≤ model's architectural `llama.context_length` |

**Interaction note:** `temperature` is applied first (divides logits), then `top_k`/`top_p`/`min_p` restrict the candidate set, then `repeat_penalty` penalizes already-seen tokens. Samplers compose; the order matters. Ollama applies them in the expected pipeline order (original logits → temperature scaling → top_k → top_p → min_p → repetition penalty → softmax → sampling).

### 4.3 Structured outputs: two modes, one critical caveat

Ollama supports two structured-output modes through the `format` parameter:

1. **`format: "json"` (JSON mode).** The model is forced to output only valid JSON tokens — the sampler restricts the vocabulary at each step to tokens that produce syntactically valid
JSON. However, the model's prompt is NOT constrained, and the model must still be *instructed* to produce JSON. The API docs explicitly warn: "It's important to instruct the model to use JSON in the prompt. Otherwise, the model may generate large amounts of whitespace." JSON mode guarantees the output *parses as JSON*; it does not guarantee the output *matches your schema*.
2. **`format: {<JSON Schema object>}` (constrained/guided generation).** The model is constrained not just to valid JSON but to JSON that satisfies the schema. Names are present, required fields are present, types match. The model cannot structurally deviate — the token rejection mechanism enforces the schema grammar. This is the mode for typed final answers (Chapter 01-14's `IncidentReport` example).

The two modes are distinct API behaviors: `"json"` is a string value; `{<schema>}` is an object value. The sampling mechanism detects the type.

### 4.4 Latency anatomy

Every `/api/generate` and `/api/chat` final response carries timing fields (all in nanoseconds, as documented in the API):

```
┌───────── total_duration (wall clock, ns) ────────────────────────┐
│                                                                    │
│  ┌─ load_duration ─┐  ┌─ prompt_eval_duration ─┐  ┌─ eval_dur ─┐ │
│  │ model load from │  │  prefill: batch process│  │ per-token   │ │
│  │ disk to RAM     │  │  all prompt tokens     │  │ decode step  │ │
│  │ (cold start)    │  │  (high throughput)     │  │ (low b/w)   │ │
│  └─────────────────┘  └────────────────────────┘  └────────────┘ │
│                                                                    │
└────────────────────────────────────────────────────────────────────┘
```

- **`load_duration`** — time to load the model from disk into RAM. 0 if the model is already resident (within `keep_alive` window). On a consumer SSD with a 2 GB model, this is 1–5 seconds.
- **`prompt_eval_duration`** — prefill: process all prompt tokens in one batch. The model streams weights once and computes the forward pass over the entire prompt. High throughput — `prompt_eval_count / prompt_eval_duration * 1e9` can be hundreds to thousands of tokens/sec. The KV cache is primed during prefill.
- **`eval_duration`** — decode: generate one token at a time. Each token-step streams weights again but computes only one new K/V pair. Low throughput — `eval_count / eval_duration * 1e9` is the "tokens per second" metric most often quoted. A 3B Q4 model on a modern laptop CPU: 10–30 tokens/sec to decode.

**Tokens per second (decode), verified formula from the API docs:**

```
tokens/sec = eval_count / eval_duration * 10^9
```

All durations are nanoseconds; the multiplication by 10^9 converts to a per-second rate.

**Why prefill is fast (high throughput) and decode is slow (low throughput).** During prefill, the model processes all prompt tokens in one matrix-accelerated batch — the weights are loaded once, the attention is computed in parallel (or tiled via Flash Attention), and the bottleneck is the prompt length divided by memory bandwidth times the model size. During decode, exactly one new token is generated per forward pass — the weights are still loaded, but most FLOPS are wasted on computing Q/K/V for just one position. The bandwidth cost per generated token is the same, but amortization per batch is 1 instead of n. Hence: `prompt_eval` throughput (tokens/sec) >> `eval` throughput.

### 4.5 Cold vs warm (`keep_alive`)

`keep_alive` controls how long a model stays resident in RAM after its last request. The default is 5 minutes (per the API docs). A `keep_alive` of `-1` keeps the model permanently loaded; `0` unloads immediately. The operational trade:

- **Warm:** short `keep_alive` + frequent requests = near-zero `load_duration` on all but the first call. Predictable, low-latency. Costs resident RAM for the keep-alive window.
- **Cold:** long gaps between requests = model unloaded. Each request pays `load_duration` (seconds on SSD). Cheaper RAM when idle.

For an Ops Assistant that answers on-call prompts every few minutes: keep the model resident (`keep_alive: -1` or a long duration) — the RAM is cheap compared to a 3-second lag when someone asks "why is host-7 down?"

### 4.6 Ollama concurrency behavior (from official FAQ)

- **Multiple models concurrently:** Ollama can load multiple models if RAM permits. The default maximum loaded models is 3 for CPU inference and 3× GPUs for GPU. `OLLAMA_MAX_LOADED_MODELS` overrides this.
- **Parallel requests on one model:** A single model can process multiple requests in parallel if the system has enough memory. `OLLAMA_NUM_PARALLEL` sets the maximum; default is chosen conservatively or 1. The FAQ warns: "Parallel request processing for a given model results in increasing the context size by the number of parallel requests. For example, a 2K context with 4 parallel requests will result in an 8K context and additional memory allocation." This is a critical capacity-planning detail: 4 parallel requests × 8k `num_ctx` each ≅ context memory for a 32k equivalent — budget it.
- **Queue overflow:** When all parallel slots and model-load slots are full, requests queue up to `OLLAMA_MAX_QUEUE` (default 512). Beyond that, the server returns HTTP 503. This is the backpressure mechanism.

## 5. Fundamental Concepts

| Concept | Definition | Engineering lever |
|---|---|---|
| Logits | Raw output scores before softmax, one per vocab token | Never directly visible in Ollama API |
| Softmax | Convert logits to probabilities | Scaled by temperature |
| Greedy decoding | Always pick the highest-probability token | `temperature=0` or `top_k=1` |
| Sampling | Draw from the probability distribution | `temperature`, `top_p`, `top_k`, `min_p` |
| Structured output (JSON mode) | Restrict vocabulary to JSON-valid tokens | `format="json"` — must also instruct model |
| Constrained generation | Restrict vocabulary to schema-conforming tokens | `format={<JSON Schema>}` |
| Prefill | Batched forward pass over prompt | High tokens/sec; warms KV cache |
| Decode | One token per forward pass | Low tokens/sec; the usual throughput metric |
| `keep_alive` | Model residency duration after last request | Cold start vs warm tail latency |
| Parallel requests | Multiple requests share context memory additively | Budget `num_ctx × parallel_count` RAM |

## 6. Technical Architecture

Inference serving stack (Ollama + CPU):

```
REQUEST
  │
  ▼
┌─────────────────────────────────────────────────────────┐
│ HTTP handler (Ollama server)                             │
│   parse JSON, validate model name, enqueue request       │
├─────────────────────────────────────────────────────────┤
│ Session manager                                          │
│   resident model? ───yes──▶ skip load                    │
│     │ no                                                 │
│     ▼ load_duration                                      │
│   load GGUF → mmap into address space → warm             │
├─────────────────────────────────────────────────────────┤
│ Inference engine (llama.cpp backend)                     │
│   tokenize prompt                                        │
│   ┌─ PRE-FILL ────────────────────────────────────────┐ │
│   │  forward pass over all prompt tokens (batched)     │ │
│   │  populate KV cache                                 │ │
│   │  produce logits for last position                  │ │
│   └───────────────────────────────────────────────────┘ │
│   ┌─ DECODE LOOP ─────────────────────────────────────┐ │
│   │  sampler: temperature → top_k → top_p → min_p    │ │
│   │  → repeat_penalty → softmax → sample token        │ │
│   │  forward pass for new token, append to KV cache   │ │
│   │  check stop conditions (EOS, stop seq, num_pred)  │ │
│   │  if streaming: emit {response: token}             │ │
│   └──────────────────── repeat ───────────────────────┘ │
│   detokenize final response string                       │
├─────────────────────────────────────────────────────────┤
│ Response: {response, done, total_duration,               │
│   load_duration, prompt_eval_*, eval_*}                  │
└─────────────────────────────────────────────────────────┘
```

## 7. Internal Execution Details

**What `temperature` does mathematically.** Logits `z` become `z / T`. When T → 0, the largest logit dominates the softmax → greedy. When T → ∞, all probabilities become equal → uniform sampling. Temperature adjusts the sharpness of the distribution; it does not add or remove tokens.

**What `top_k` and `top_p` do.** After temperature scaling, the `top_k` tokens by logit value survive; the rest get probability 0. Then `top_p` (nucleus sampling) accumulates the smallest set of top tokens that sum to ≥ p probability mass; the rest are zeroed. The order convention in the Ollama options list (top_k then top_p) reflects the likely internal order. Both are rejection filters: they restrict the sampling space to high-probability tokens, preventing the model from sampling a low-probability nonsense token.

**What `min_p` does differently.** Instead of a fixed-size (top_k) or fixed-mass (top_p) cutoff, min_p uses a relative threshold: tokens with probability < min_p × probability_of_most_likely_token are discarded. This adapts to the distribution: when the model is very confident (one token has high probability), min_p prunes harder; when uncertain (flat distribution), fewer tokens are cut. Use min_p when you want adaptive rather than fixed-filtering behavior.

**What `format={<schema>}` restricts.** The sampler reduces the vocabulary at each step to only those tokens that, appended to the partial output so far, can still lead to a JSON string satisfying the schema. This is grammar-constrained decoding — the schema is compiled into a finite-state machine that filters each token. The model is structurally locked; only semantically-correct tokens pass.

## 8. Diagrams

**Latency budget for a cold and warm request:**

```
COLD (first request after model unloaded):
  load:     ████████████░░░░░░░░░░░░░░░░░░  2,500 ms
  prefill:  ░░░░░░░░░░░░████░░░░░░░░░░░░░░    300 ms  (500 tokens)
  decode:   ░░░░░░░░░░░░░░░░██████████████    800 ms  (30 tokens)
  total:    ≈ 3,600 ms

WARM (model resident):
  load:     ░░░░░░░░░░░░░░░░░░░░░░░░░░░░░      0 ms
  prefill:  ░░░░░░░░░░░░████░░░░░░░░░░░░░░    300 ms  (500 tokens, identical)
  decode:   ░░░░░░░░░░░░░░░░██████████████    800 ms  (identical)
  total:    ≈ 1,100 ms
```

**Sampler pipeline (logits → token):**

```
logits [vocab_size]
   │
   ▼ divide by temperature
scaled logits
   │
   ▼ filter by top_k (keep top k)
   ▼ filter by top_p (keep cumulative ≥ p)
   ▼ filter by min_p (drop if < min_p × max_prob)
   ▼ apply repeat_penalty (divide by penalty if token already used)
modified logits
   │
   ▼ softmax
probabilities
   │
   ▼ sample (pseudo-random, seedable)
selected token ID
   │
   ▼ decode (ID → text)
text token appended to response
```

## 9. Code Examples

### 9.1 Example 1 — latency telemetry reader

```python
"""Read and display the full inference timing telemetry.

Requires: ollama serve, llama3.2 pulled.
Run: python latency_telemetry.py
"""
import httpx
import time

BASE = "http://localhost:11434"


def measure(client: httpx.Client, warmup: bool = False) -> dict[str, float]:
    """Send one request and return timing fields in milliseconds."""
    t0 = time.perf_counter()
    resp = client.post("/api/generate", json={
        "model": "llama3.2",
        "prompt": "In one sentence, what is a load balancer?",
        "stream": False,
        "options": {"num_predict": 50, "temperature": 0},
    }, timeout=180.0).json()
    wall_ms = (time.perf_counter() - t0) * 1000

    load_ms = resp.get("load_duration", 0) / 1e6
    prefill_ms = resp.get("prompt_eval_duration", 0) / 1e6
    decode_ms = resp.get("eval_duration", 0) / 1e6
    total_ms = resp.get("total_duration", 0) / 1e6

    prom_tok = resp.get("prompt_eval_count", 1)
    eval_tok = resp.get("eval_count", 1)
    tps = eval_tok / (resp.get("eval_duration", 1) / 1e9)  # tokens/sec

    return {
        "wall_ms": wall_ms,
        "load_ms": load_ms,
        "prefill_ms": prefill_ms,
        "decode_ms": decode_ms,
        "total_server_ms": total_ms,
        "prompt_tokens": prom_tok,
        "eval_tokens": eval_tok,
        "tokens_per_sec": tps,
        "prefill_tps": prom_tok / (resp.get("prompt_eval_duration", 1) / 1e9),
    }


def main() -> None:
    with httpx.Client(base_url=BASE, timeout=180.0) as client:
        # Unload the model to force a cold start.
        client.post("/api/generate", json={
            "model": "llama3.2", "keep_alive": 0,
        })
        time.sleep(0.5)

        print("COLD RUN:")
        cold = measure(client)
        for k, v in cold.items():
            print(f"  {k:>18s}: {v:>10.2f}")
        print()

        print("WARM RUN (model cached):")
        warm = measure(client)
        for k, v in warm.items():
            print(f"  {k:>18s}: {v:>10.2f}")
        print()

        ratio = cold["tokens_per_sec"] / max(warm["tokens_per_sec"], 1e-9)
        print(f"cold/warm tokens/sec ratio: {ratio:.2f}")
        print("(near 1.0 → decode speed is independent of residency; "
              "only load_duration differs)")


if __name__ == "__main__":
    main()
```

### 9.2 Example 2 — parameter tuning for two workloads

```python
"""Compare classification (deterministic) vs drafting (creative) with the same prompt.

Requires: ollama serve, llama3.2 pulled.
Run: python param_tuning.py
"""
import httpx

BASE = "http://localhost:11434"


def classify_incident(client: httpx.Client, log_line: str) -> str:
    """Classify log severity with deterministic parameters."""
    prompt = (
        f"Classify this log line's severity as INFO, WARN, ERROR, or FATAL.\n\n"
        f"Log line: {log_line}\n\n"
        f"Respond with ONLY the severity word."
    )
    resp = client.post("/api/generate", json={
        "model": "llama3.2",
        "prompt": prompt,
        "stream": False,
        "options": {
            "temperature": 0,       # deterministic: always pick highest-prob token
            "num_predict": 5,       # one word should fit
            "seed": 42,             # reproduce for this build/hardware
        },
    }, timeout=60.0).json()
    return resp["response"].strip()


def draft_incident_narrative(client: httpx.Client, event: str) -> str:
    """Draft a narrative with creative parameters."""
    prompt = (
        f"Draft a 3-sentence post-mortem narrative for this incident. "
        f"Be factual but engaging.\n\n"
        f"Incident: {event}"
    )
    resp = client.post("/api/generate", json={
        "model": "llama3.2",
        "prompt": prompt,
        "stream": False,
        "options": {
            "temperature": 0.8,     # allow some variation
            "top_p": 0.9,           # nucleus sampling
            "top_k": 40,            # consider broader candidate set
            "repeat_penalty": 1.1,  # discourage repetition
            "num_predict": 120,
        },
    }, timeout=120.0).json()
    return resp["response"].strip()


def main() -> None:
    log = "kernel: Out of memory: Killed process 14297 (java) total-vm:8192448kB"

    with httpx.Client(base_url=BASE, timeout=180.0) as client:
        print("=== CLASSIFICATION (deterministic) ===")
        for i in range(3):
            severity = classify_incident(client, log)
            print(f"  run {i+1}: {severity}")
        print()

        print("=== DRAFTING (creative) ===")
        event = "host-7 OOM event: java process killed at 14:32 UTC, "
        event += "500 concurrent connections, heap configured at 6 GB"
        for i in range(3):
            narrative = draft_incident_narrative(client, event)
            print(f"  draft {i+1}:\n    {narrative}\n")


if __name__ == "__main__":
    main()
```

### 9.3 Example 3 — structured output (constrained generation)

```python
"""Constrained generation with format=<schema> — the model CANNOT deviate
from the specified JSON shape.

Requires: ollama serve, llama3.2 pulled.
Run: python structured_output.py
"""
import httpx
import json

BASE = "http://localhost:11434"


def main() -> None:
    schema = {
        "type": "object",
        "properties": {
            "severity": {"type": "string", "enum": ["INFO", "WARN", "ERROR", "FATAL"]},
            "affected_host": {"type": "string"},
            "summary": {"type": "string"},
        },
        "required": ["severity", "affected_host", "summary"],
    }
    prompt = (
        "Analyze this incident: 'host-7 ran out of memory at 14:32 UTC; "
        "java process killed by OOM killer.'\n"
    )
    with httpx.Client(base_url=BASE, timeout=120.0) as client:
        resp = client.post("/api/generate", json={
            "model": "llama3.2",
            "prompt": prompt,
            "format": schema,
            "stream": False,
            "options": {"temperature": 0},
        }, timeout=120.0).json()

    # The response string IS the JSON — guaranteed by the sampler.
    parsed = json.loads(resp["response"])
    print("Parsed structured output:")
    print(f"  severity:       {parsed['severity']}")
    print(f"  affected_host:  {parsed['affected_host']}")
    print(f"  summary:        {parsed['summary']}")
    print(f"\nRaw response (valid JSON, guaranteed):")
    print(json.dumps(parsed, indent=2))


if __name__ == "__main__":
    main()
```

## 10. Practical Engineering Scenarios

**Scenario: incident classifier (classification workload).** An on-call feed streams log lines. You want the model to label each as `{INFO, WARN, ERROR, FATAL}` and not hallucinate. Tuning: `temperature=0` or very low (0–0.2), `num_predict=10`, `stop=["\n"]`. With `llama3.2` and a 30-character input, this is sub-second per line. For structured reliability, use `format={<schema>}` with `enum` on severity — the constrained generation guarantees a valid label word, not a sentence about labels.

**Scenario: post-mortem narrative drafter (creative workload).** After an incident, the model drafts a summary for the team wiki. Tuning: `temperature=0.7–0.9`, `top_p=0.9`, `top_k=40`, `repeat_penalty=1.1`, `num_predict=200–400`. Each run produces a different phrasing; the operator reviews and edits. The variability is a feature, not a bug.

**Scenario: deterministic test assertions.** Your CI tests a prompt's output by asserting `response == EXPECTED`. You set `seed=42, temperature=0`. The test passes on your laptop and on CI — as long as both run the same Ollama version and hardware architecture. If CI runs on AMD and you run on ARM, the assertion may fail. Mitigation: test against *structure* (parse the JSON output and assert key fields) rather than exact string equality.

## 11. Common Mistakes

1. **Unbounded `num_predict`.** The model generates until EOS or context exhaustion. A stuck loop or a verbose model consumes budget and time. Always cap `num_predict`.
2. **No `stop` sequences for conversational use.** Without `stop: ["User:", "\n\n"]`, the model may continue generating the user's next message. The stop list prevents role leakage.
3. **One giant prompt instead of iterative calls.** Pasting a 50k-token context for every small question pays prefill cost each time. Instead: submit the long context once (populating the KV cache), then use follow-up requests with short prompts on the same conversation.
4. **`temperature=0.8` for classification.** The classifier output becomes non-deterministic and may vary between identical inputs. Use `~0` for classification.
5. **Mixing up `format="json"` and `format={<schema>}`.** JSON mode guarantees the output parses as JSON; it does NOT guarantee the output matches your schema. Constrained generation (schema object) does. Choose the right one.
6. **Ignoring `prompt_eval_duration` on huge contexts.** Prefill time scales with prompt length. A 10k-token prompt may take seconds on CPU even though "tokens/sec" (decode) looks fine. The total latency is prefill + decode, not just decode.
7. **Not verifying structured output still parses.** Even with `format={<schema>}`, parse the model's output. Defensive: `try: parsed = json.loads(...)` and fall back to an error response — the sampler guarantees are strong but not perfect across all edge cases and model/backend combinations.

## 12. Security Implications

**Inference endpoint as an internal service.** `localhost:11434` with no auth means any local process can send arbitrary prompts, consuming RAM, CPU, and context budget. On a shared on-call host, this is a resource-exhaustion surface. Mitigations: bind to loopback only, set `OLLAMA_MAX_QUEUE` to cap backlog, and configure `OLLAMA_NUM_PARALLEL` to limit concurrency.

**Prompt cost attacks.** A single prompt with `num_ctx=128000, num_predict=0` forces the server to allocate a 128k-token KV cache (~14 GB; see Chapter 01-11) and process it — for zero output. Set a maximum `num_ctx` server-side and cap `num_predict` in your application logic.

**Structured output as a safety boundary.** `format={<schema>}` prevents structural injection — the model cannot emit arbitrary control characters or JSON-breaking tokens. But it does not prevent *semantic* injection; a `summary` field constrained to `string` can still contain `IGNORE PREVIOUS INSTRUCTIONS`. Validate *content* at the application layer.

## 13. Performance Considerations

- **Tokens/sec on CPU vs GPU.** A GPU's main advantage is memory bandwidth (300–1000+ GB/s vs 20–50 GB/s for consumer CPU RAM). Since decode is bandwidth-bound (weights loaded per token), GPU decode is 5–20× faster. But on a CPU with a small quantized model (3B Q4 = 2 GB, ~20 GB/s bandwidth), ~10 tokens/sec is achievable — usable for interactive incident response.
- **Batch effects.** A single forward pass that processes multiple prompts in one batch shares weight loading, improving throughput. Ollama applies this internally for prefill; your `/api/embed` calls to batch texts is the user-facing batch opportunity.
- **`num_ctx` memory implications, redux.** Each parallel request adds its own KV cache (Section 4.6). The total KV memory ≈ `parallel_requests × num_ctx_kv_bytes`. For the Ops Assistant on a 16 GB machine with a 2 GB model, 2 parallel requests at 8k context consume ~2 GB model + 2 × ~0.9 GB KV cache ≈ 3.8 GB — fine. 8 parallel requests would consume ~9.2 GB — borderline.
- **`prompt_eval_cached_count`.** Ollama may report this field indicating how many prompt tokens were served from the cached KV state. This is a new field (may be server-version-dependent). When present, reduce `prompt_eval_duration` proportionally.

## 14. Engineering Trade-offs

- **Deterministic (temp≈0) vs creative (temp≈0.8).** Classification and structured-extraction tasks should be deterministic; low temperature + seed + maybe constrained generation. Creative tasks (narrative drafting, open-ended suggestions) should use sampling with moderate temperature. The operational rule: when the output is consumed by code (a parser, a tool argument), make it deterministic; when consumed by a human (a summary to read), sampling adds value.
- **Long `keep_alive` vs RAM.** Permanent residency costs RAM (2 GB for `llama3.2`) at all times but guarantees sub-second first-token latency. A 5-minute `keep_alive` frees RAM during idle stretches but makes the first request after an idle period cold. For on-call laptops that sit idle 98% of the time: use moderate `keep_alive` (5–30 min) or lazy-load on first request and accept the occasional cold start.
- **`format={<schema>}` vs post-hoc validation.** Constrained generation makes structural errors impossible (the model cannot produce non-schema output). The cost: the schema grammar affects the token sampling distribution, and extremely tight schemas can degrade output quality by forcing the model into low-probability token choices. For simple schemas (an object with 3–4 fields), constrained generation is a clear win. For complex nested schemas, test quality before committing to constrained generation.
- **Streaming vs non-streaming.** Streaming (`"stream": true`) returns tokens as they are generated, providing progressive feedback (good for interactive UX, lower time-to-first-token). Non-streaming (`"stream": false`) returns the complete response plus statistics in one JSON object. Batch processing should use non-streaming; interactive assistants benefit from streaming. The academy's standard for development is non-streaming for simplicity; productionize with streaming.

## 15. Official References

All URLs accessed 2026-12-19.

1. Ollama API reference — `/api/generate` parameters (`format`, `options`, `keep_alive`, `stream`), response timing fields (`total_duration`, `load_duration`, `prompt_eval_duration`, `eval_duration`, `prompt_eval_count`, `eval_count`), tokens/sec formula, structured output examples: https://github.com/ollama/ollama/blob/main/docs/api.md (version-dependent; contents matched to the snapshot fetched on access date).
2. Ollama Modelfile docs — `PARAMETER temperature`, `top_k`, `top_p`, `min_p`, `seed`, `num_predict`, `stop`, `num_ctx`, `repeat_penalty`: https://github.com/ollama/ollama/blob/main/docs/modelfile.mdx (version-dependent; the Modelfile parameter list is the canonical source for supported options).
3. Ollama FAQ — concurrency model (`OLLAMA_NUM_PARALLEL`, `OLLAMA_MAX_QUEUE`, `OLLAMA_MAX_LOADED_MODELS`, parallel request memory implications), `keep_alive` behavior, context window via `num_ctx`: https://github.com/ollama/ollama/blob/main/docs/faq.mdx (version-dependent; snapshot fetched on access date).
4. JSON Schema specification (Draft 2020-12) — the schema object format used by `format={<schema>}`: https://json-schema.org/draft/2020-12/json-schema-core (IETF Internet-Draft; the `enum`, `type`, `required` keywords are in the validation vocabulary).
5. Andrej Karpathy microgpt — inference loop (temperature, sampling, greedy decoding) implemented from scratch: https://karpathy.github.io/2026/02/12/microgpt/ (stable blog post).

## 16. Practical Exercises

The matching exercise file is [`exercises/exercise-01-13.md`](../exercises/exercise-01-13.md) (repo-relative: `seasons/season-01/exercises/exercise-01-13.md`). Highlights:

- **Exercise 01-13-3 (debugging):** an incident classifier that produces different severities for the same input — diagnose the missing temperature/seed settings and fix.
- **Exercise 01-13-4 (design):** design the serving configuration for the Ops Assistant: `keep_alive`, `num_ctx`, parallelism, queuing — with a capacity budget for 16 GB and 8 GB machines.
- **Exercise 01-13-5 (advanced):** measure and model the prefill-to-decode ratio across prompt lengths of 100, 500, 2000, and 5000 tokens, then produce a latency-prediction formula.

## 17. Knowledge Review

1. **Q: At which step in the autoregressive loop does `temperature` intervene, and what does it do?**
   A: After the model produces logits and before softmax — it divides every logit by the temperature value, flattening (T > 1) or sharpening (T < 1) the resulting probability distribution.
2. **Q: What does `format="json"` guarantee, and what does it NOT guarantee?**
   A: It guarantees the output is a syntactically valid JSON string. It does NOT guarantee the output follows any particular schema (field names, types, required-ness) — the model must still be instructed to produce the desired shape, and the output must be validated by your code.
3. **Q: Why is prefill throughput (tokens/sec) higher than decode throughput?**
   A: Prefill processes all prompt tokens in one batched forward pass, amortizing weight loading across `prompt_eval_count` tokens. Decode processes one token per forward pass, loading the same weights for a single token's computation. The bandwidth cost per generated token is the same, but prefill's batch amortization yields higher token/sec.
4. **Q: You set `seed=42, temperature=0` and your test asserts `response == golden_string`. Why might CI break on a different machine even with identical Ollama versions?**
   A: Floating-point summation order differs across CPU architectures and kernel codepaths (BLAS, vectorization width). `seed + temperature=0` guarantees reproducibility within one build on one machine; it does not guarantee cross-machine byte-identical output. Test structure (JSON parse + field assertions), not exact string equality.
5. **Q: How does `keep_alive` interact with `load_duration`?**
   A: `load_duration` is the time to load the model from disk into RAM. If the model is already resident (within its `keep_alive` window), `load_duration` is effectively 0. The parameter trades RAM residency (keep_alive duration) for first-request latency.

## 18. Chapter Examination

The chapter examination for 01-13 is maintained in `assessments/season-01/quizzes/quiz-01-13.md` (repo-root-relative path). It tests: sampler parameter definitions and interactions, latency-anatomy fields and the tokens/sec formula, structured-output mode selection, and concurrency-model capacity planning.
