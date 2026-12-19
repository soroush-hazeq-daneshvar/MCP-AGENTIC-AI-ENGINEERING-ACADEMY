# Exercise 01-13 — LLM Inference Engineering

**Linked lesson:** [01-13-llm-inference-engineering.md](../lessons/01-13-llm-inference-engineering.md)  
**Estimated total time:** 3–4 hours  
**Prerequisites:** Lesson 01-13 (study before attempting); Ollama running locally with `llama3.2` pulled; Python 3.12 with `httpx` installed.

---

## Exercise 01-13-1 — Latency anatomy report

**Statement:** Write `latency_report.py` that runs three requests and prints a comparison table:

1. A cold request (after unloading with `keep_alive: 0`).
2. A warm request (immediately after the first).
3. A warm request with a 5× longer prompt (e.g., a 2,500-character context paragraph prepended to the same question).

For each, report: `load_duration`, `prompt_eval_duration`, `eval_duration`, `prompt_eval_count`, `eval_count`, and decode tokens/sec (`eval_count / eval_duration * 1e9`). Then answer in a comment: which fields scale with prompt length, and which stay constant?

**Acceptance criteria:**
- The table prints all six fields for all three runs.
- The comment correctly identifies `prompt_eval_duration` and `prompt_eval_count` as the prompt-length-scaling fields, and `load_duration` as the residency-dependent field.
- Decode tokens/sec stays roughly constant across the three runs (verify and note this).

**Estimated time:** 25 minutes.

---

## Exercise 01-13-2 — Sampler parameter sweep

**Statement:** Write `sampler_sweep.py` that runs the same prompt at five temperature values: `0.0, 0.3, 0.6, 0.9, 1.2`. The prompt: `"Give a one-word severity label (INFO/WARN/ERROR/FATAL) for: host-7 OOM kill event"`. For each temperature, run 3 iterations (with `seed` unset so each is independent) and print all 15 responses in a table. Then write a short analysis: at which temperature does the output become unstable (different labels across iterations)?

**Acceptance criteria:**
- The table shows 5 temperatures × 3 iterations of responses.
- The analysis identifies the temperature at which instability begins.
- The script uses `num_predict: 5` and `stop: ["\n"]` to keep outputs tight.

**Estimated time:** 25 minutes.

---

## Exercise 01-13-3 — Debugging: the inconsistent classifier

**Statement:** The starter code below is a log-line classifier. It works most of the time, but the same log line sometimes returns `"ERROR"`, sometimes `"FATAL"`, and occasionally a full sentence like `"This is a severe error."`. Diagnose and fix.

**Starter code:**

```python
import httpx

BASE = "http://localhost:11434"


def classify(log_line: str) -> str:
    prompt = f"What is the severity of this log line?\n\n{log_line}\n"
    resp = httpx.post(
        f"{BASE}/api/generate",
        json={
            "model": "llama3.2",
            "prompt": prompt,
            "stream": False,
            "options": {
                "temperature": 0.7,
                "num_predict": 200,
            },
        },
        timeout=120.0,
    ).json()
    return resp["response"].strip()


def main() -> None:
    log = "kernel: Out of memory: Killed process 14297 (java)"
    for i in range(5):
        print(f"run {i+1}: {classify(log)!r}")


if __name__ == "__main__":
    main()
```

**Tasks:**
1. Identify at least three problems with the sampler configuration (hint: temperature, num_predict, no stop sequences, no seed).
2. Fix the configuration so the classifier is deterministic and returns only a severity label.
3. Upgrade the fix to use `format` with a JSON Schema (`enum: ["INFO", "WARN", "ERROR", "FATAL"]`) so the output is structurally guaranteed to be one of the four labels.

**Acceptance criteria:**
- After the fix, 5 consecutive runs produce identical output.
- The schema-constrained version returns a valid JSON object with the severity field parseable by `json.loads`.
- A written note explains which fix (sampler params vs schema constraint) addresses which failure mode (nondeterminism vs structural deviation).

**Estimated time:** 30 minutes.

---

## Exercise 01-13-4 — Design: serving configuration for the Ops Assistant

**Statement:** Write a design document specifying the inference serving configuration for the Season 01 Ops Assistant on two machine classes: 8 GB RAM (on-call laptop) and 16 GB RAM (dev workstation). The document must specify:

1. `keep_alive` policy (with the reasoning: how often requests arrive, what RAM residency costs).
2. `num_ctx` per machine class (with the KV cache arithmetic from Chapter 01-11).
3. `OLLAMA_NUM_PARALLEL` and `OLLAMA_MAX_QUEUE` recommendations (with the memory implication: parallel requests multiply context memory).
4. The `num_predict` and `stop` defaults for the assistant's two workloads: classification and narrative drafting.
5. A capacity table: model weights + KV cache + parallel slots + OS overhead vs total RAM, for both machine classes.

**Expected deliverable:** `docs/serving-config.md` with the capacity table computed from the formulas in Lessons 01-11 and 01-13.

**Acceptance criteria:**
- The capacity table shows the arithmetic, not just final numbers.
- The `keep_alive` recommendation differs between machine classes and is justified by RAM budget.
- The parallelism recommendation accounts for the FAQ's warning that parallel requests multiply context memory.

**Estimated time:** 40 minutes.

---

## Exercise 01-13-5 — Advanced: prefill-to-decode ratio model

**Statement:** Measure and model the relationship between prompt length and total latency. Write `prefill_model.py` that:

1. Generates prompts of 100, 500, 1000, 2000, and 4000 tokens (approximately — use ~4 chars/token to construct prompts of the target length; label the approximation).
2. For each length, sends a request with `num_predict: 20` and records `prompt_eval_count`, `prompt_eval_duration`, `eval_duration`, and `total_duration`.
3. Fits a simple linear model: `prefill_time ≈ a × prompt_tokens + b` (use `numpy.polyfit` with degree 1).
4. Prints the model coefficients and a prediction: "A 10,000-token prompt would take ~X ms to prefill on this machine."

**Acceptance criteria:**
- The five measurements are printed with their actual `prompt_eval_count` values.
- The linear fit is printed with coefficients.
- The prediction for 10k tokens is stated and derived from the fit.
- A comment notes the assumption (linear prefill scaling) and its limits (memory bandwidth saturation, cache effects).

**Estimated time:** 35 minutes.

---

## Exercise 01-13-6 — Streaming consumer

**Statement:** Implement a streaming client that reads the newline-delimited JSON objects from `/api/generate` with `"stream": true`:

1. Use `httpx.Client.stream("POST", ...)` to consume the response incrementally.
2. Parse each line as JSON (`json.loads(line)`) and print `resp["response"]` without a newline (so the output appears progressively).
3. On the final object (`resp["done"] == True`), print the full statistics: `total_duration`, `load_duration`, `prompt_eval_duration`, `eval_duration`, `eval_count`.
4. Add a `--max-tokens` CLI flag that aborts the stream (closes the connection) after N tokens have been received, and prints a warning.

**Expected deliverable:** `stream_client.py`.

**Acceptance criteria:**
- The output appears progressively (not in one burst at the end).
- The final statistics are printed after the stream completes.
- The `--max-tokens` abort works: the client stops consuming after N tokens and exits cleanly.

**Hints:**
- `with client.stream("POST", url, json=payload) as response: for line in response.iter_lines(): ...`
- Each streamed line is a complete JSON object; the last one has `"done": true`.

**Estimated time:** 30 minutes.
