# Answer Key — Quiz 01-13

> Instructor material. Cross-referenced to `assessments/season-01/quizzes/quiz-01-13.md` by question number.
> Lesson pointers use `seasons/season-01/lessons/01-13-llm-inference-engineering.md`; section numbers refer to that chapter's sections (topic in parentheses).
> All Ollama API facts below are the verified-2026-12-19 behaviors used throughout Season 01.

---

## Section A — Multiple choice

### Q1 — Correct: C

Generation is autoregressive: each forward pass over the current context yields a distribution over the vocabulary; one token is selected (greedily or by sampling); that token is appended to the context; the next forward pass conditions on it. "One token per pass" is the loop's defining cost structure — it is why tokens/sec (not words/sec) is the metric that matters, and why long outputs are expensive.

**Traps:** Option A describes the forward pass for *one* position, not generation: within a single pass, producing the next-token distribution is parallel, but successive tokens are strictly sequential. Option D is retrieval, not generation.

**Lesson:** `seasons/season-01/lessons/01-13-llm-inference-engineering.md` §1 (The autoregressive decoding loop).

### Q2 — Correct: A

Temperature divides the logits before the softmax: as `temperature → 0`, the distribution concentrates on the argmax token and the model becomes effectively deterministic (greedy decoding). For classification/extraction/structured work, that stability — same input, same output — is what you want. Creativity settings (B, D) are for brainstorming and drafting, never for schema-conforming tasks. `num_predict = 0` (C) caps output length (in Ollama it means "unlimited/inherit default context-dependent behavior", and in any case it is not a determinism control) — determinism comes from the sampler, not from length caps.

**Traps:** Option D — `top_p=1.0, top_k=100` keeps *more* candidates, increasing randomness. Option C conflates output length with sampling.

**Lesson:** `seasons/season-01/lessons/01-13-llm-inference-engineering.md` §2 (Greedy vs sampling; temperature ≈ 0 for classification).

### Q3 — Correct: D

`min_p` is a *relative* floor: a candidate token survives only if its probability is at least `min_p` times the probability of the current top token. It adapts to the confidence of each step — when the model is sure (top token 0.9), the floor is high and junk is filtered; when the model is unsure (top 0.1), the floor is low and legitimate alternatives survive. It composes with (and often substitutes for) `top_k`/`top_p`.

**Traps:** Option B reads it as an absolute threshold — that is the common misreading; the doc behavior is relative to the top token's probability. Options A and C are pure confabulations (it is a sampler parameter, not a length or prompt filter).

**Lesson:** `seasons/season-01/lessons/01-13-llm-inference-engineering.md` §2 (Verified Ollama sampler options and their effects).

### Q4 — Correct: B

`stop` takes a list of strings; when the model's output reaches one of them, generation ends there and the stop text is excluded from the returned response. Typical uses: stop at `"User:"` in raw-completion chat emulation, or cut a structured answer at the closing `}`. It is per-request and per-generation — not a server control (A), not a permanent blocklist (C), and not a timeout (D).

**Traps:** Option C confuses `stop` with content filtering, which it is not. Option A/B confusion is common for engineers who know "stop" from process management.

**Lesson:** `seasons/season-01/lessons/01-13-llm-inference-engineering.md` §2 (Verified Ollama options: `stop`).

### Q5 — Correct: C

The verified formula is `tokens/sec = eval_count / eval_duration × 10⁹` (durations are nanoseconds). Here: `200 / 1_000_000_000 × 10⁹ = 200 / 1 = 200` tokens/second. Alternatively read it directly: 200 tokens in 1 second.

**Traps:** Option A inverts the formula (duration / count). Option B divides by an extra factor of 10 — a units slip when mixing milliseconds and nanoseconds. Memorize: **count ÷ nanoseconds × 1e9**.

**Lesson:** `seasons/season-01/lessons/01-13-llm-inference-engineering.md` §4 (Latency anatomy and the tokens/sec formula).

### Q6 — Correct: A

`prompt_eval_duration` measures **prefill** — the single forward pass that processes the entire prompt (hence `prompt_eval_count` = prompt tokens). `eval_duration` measures **decode** — the autoregressive loop that generates output tokens (`eval_count` = generated tokens). `load_duration` measures model load (weights from disk into RAM), which is neither prefill nor decode.

**Traps:** Option B treats load as prefill — they *feel* similar (both are "slow before anything appears") but are different phases. Option C offers counts, not durations — a field-name confusion the question explicitly targets.

**Lesson:** `seasons/season-01/lessons/01-13-llm-inference-engineering.md` §4 (Latency anatomy: load vs prefill vs decode).

---

## Section B — Short answer

### Q7 — Verified Ollama options (15 pts)

Model answer (1 pt per option line, ~2 pts for the seed/temperature line; wording may vary as long as the mechanism is right):

- **`temperature`** — divides logits before softmax; lower = more deterministic/greedy, higher = more random/creative.
- **`top_k`** — keeps only the *k* highest-probability candidate tokens (absolute count) before sampling.
- **`top_p`** — keeps the smallest set of top candidates whose cumulative probability ≥ p (nucleus sampling), a dynamic-count filter.
- **`min_p`** — relative floor: drops candidates below `min_p` × (probability of the current top token).
- **`seed`** — integer seed for the request's RNG: the same prompt + same seed + same sampler settings reproduce the same sampled sequence.
- **`num_predict`** — maximum number of tokens the model may generate for this response.
- **`repeat_penalty`** — penalizes tokens that already occurred in the context, reducing verbatim repetition/loops.
- **Interaction:** `seed` makes *sampling* reproducible; with `temperature = 0` sampling collapses to argmax anyway, so `seed` matters chiefly when temperature > 0 (a fixed seed does not make a different build or hardware produce identical results).

**Traps:** Swapping `top_k` (absolute count) and `top_p` (cumulative probability mass) definitions — the single most common mix-up. Describing `min_p` as an absolute threshold.

**Lesson:** `seasons/season-01/lessons/01-13-llm-inference-engineering.md` §2 (Sampler and runtime options, verified against the API docs).

### Q8 — Latency anatomy (15 pts)

Model answer (5 pts per part):

- (a) `load_duration` is the time to bring the model into memory — reading the (possibly multi-GB) weights from disk and preparing the runtime. The first request after idle is slow because Ollama unloads models after their `keep_alive` window expires; a "cold" request pays the full load cost, while subsequent requests within the residency window skip it (weights are already resident).
- (b) `prompt_eval_duration` = **prefill**: the prompt's tokens are processed in one (or few) parallel passes to fill the KV cache — its cost grows with prompt length. `eval_duration` = **decode**: the token-by-token autoregressive loop, roughly one forward pass per output token — its cost grows with output length. Time-to-first-token is dominated by load (if cold) + prefill; throughput is dominated by decode.
- (c) `keep_alive` controls how long the model stays resident in memory *after* a request finishes (settable per request). Trade-off: longer residency = fast subsequent requests, but RAM is held hostage by an idle model; shorter/zero = RAM is freed quickly, but every request pays load latency. On an 8–16 GB machine shared with other work, that trade-off is real.

**Traps:** "Prefill processes the prompt token-by-token" — no, prefill is the parallel pass; decode is the sequential one. "load_duration is the model's training time" — it is disk-to-RAM, nothing to do with training.

**Lesson:** `seasons/season-01/lessons/01-13-llm-inference-engineering.md` §4 (Latency anatomy; `keep_alive` and model residency).

### Q9 — Structured output (15 pts)

Model answer (roughly 8 pts (a), 7 pts (b)):

- (a) `format: "json"` puts the model into a JSON-output mode: the response is constrained to valid JSON syntax. The **important caveat from the official docs** (emphasized in the lesson): setting the format alone is not enough — you must *also instruct the model in the prompt* to produce JSON (say what object you want and what fields it has). The format guarantees parseability; the prompt supplies intent and shape. Omitting the instruction commonly yields syntactically valid but semantically useless JSON.
- (b) Passing a JSON Schema (`format: {"type": "object", "properties": ..., "required": ...}`) enables **constrained/grammar-based generation**: the sampler is only allowed to emit tokens that keep the output valid against that specific schema — so the output is not just parseable JSON but structurally conforms to your required fields and types. That is strictly stronger than `"json"` + prompt instructions, because prompt instructions are *requests* the model may ignore, while a schema is enforced at sampling time. (In production code you typically still validate with `jsonschema` or pydantic — defense in depth — but the failure rate drops to near zero.)

**Traps:** "format='json' guarantees my exact fields" — no, it only guarantees JSON syntax; shape comes from the prompt (or a schema). "Schema mode removes the need for validation" — defense in depth is still standard practice; parsing failures can still occur at the transport level (truncated output, `stop` sequences).

**Lesson:** `seasons/season-01/lessons/01-13-llm-inference-engineering.md` §5 (Structured output: `format="json"` with prompt instruction; `format=<schema>` constrained generation).

---

## Section C — Code comprehension

### Q10 — (25 pts)

Reference answers and point split:

- **(a) 8 pts** — Exact output:
  ```
  text=Hello!
  final_stats=8/3
  tokens_per_second=1.0
  ```
  Trace: the three `done:false` objects contribute `"He"`, `"llo"`, `"!"` → `"Hello!"`; the last object is the `done:true` final record, so `final["prompt_eval_count"]=8`, `final["eval_count"]=3` → `8/3`; `tps = 3 / 3_000_000_000 × 10⁹ = 3/3 = 1.0` (formatted with one decimal → `1.0`).
- **(b) 6 pts** — Because the body is not one JSON document: it is a **sequence of JSON objects, one per line** — **newline-delimited JSON (NDJSON)**. `json.loads(body)` would fail immediately (a second `{` after the first object ends any valid single document). Parsing line by line is also what makes *streaming* work in the real client: each chunk arrives as it is generated, is parsed independently, and the token text is rendered immediately — no waiting for the full response.
- **(c) 6 pts** — Missing here (any two of): `load_duration`, `prompt_eval_duration`, `total_duration` (also `sample_count`/`sample_duration` in real responses). In a complete record, **`eval_duration` measures decode (token generation) time** — the one already present in this snippet.
- **(d) 5 pts** — `eval_count` counts the **tokens the model generated** (the decode loop's output): each generated token requires one forward pass of the autoregressive loop, so 3 generated tokens = 3 decode passes = the three stream pieces. (`prompt_eval_count = 8` is the prompt's tokens processed during prefill — a separate phase.)

**Common traps:** In (a), joining the parts without realizing the empty `response:""` on the final record is skipped by the `else` branch (it contributes nothing anyway — a good double-check). Computing `tps` as 3/3,000,000,000 (forgetting the ×1e9) and printing 0.0. In (b), calling the format "JSON array" — it is not an array; there are no commas or brackets.

**Lesson:** `seasons/season-01/lessons/01-13-llm-inference-engineering.md` §3 (Streaming: newline-delimited JSON objects) and §4 (Stats fields and the tokens/sec formula).
