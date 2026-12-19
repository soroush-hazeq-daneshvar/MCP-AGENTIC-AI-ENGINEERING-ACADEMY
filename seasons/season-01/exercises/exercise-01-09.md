# Exercise 01-09 — AI, ML, and Deep Learning: An Engineer's Map

**Linked lesson:** [01-09-ai-ml-deep-learning-foundations.md](../lessons/01-09-ai-ml-deep-learning-foundations.md)  
**Estimated total time:** 3–4 hours  
**Prerequisites:** Lesson 01-09 (study before attempting); Ollama running locally with `llama3.2` pulled; Python 3.12 with `httpx` and `numpy` installed.

---

## Exercise 01-09-1 — Parameter arithmetic warm-up

**Statement:** Write a pure-Python function (no numpy) that, given a parameter count and a quantization label from the set `{"F32", "F16", "Q8_0", "Q4_K_M"}`, returns the estimated model file size in bytes. Use these idealized densities: F32 = 4 bytes/param, F16 = 2 bytes/param, Q8_0 = 1 byte/param, Q4_K_M = 0.625 bytes/param (5 bits). Then write a second function `context_kv_bytes(layers: int, kv_heads: int, head_dim: int, num_ctx: int, dtype_bytes: int = 2) -> int` implementing the KV-cache formula `2 * layers * kv_heads * head_dim * num_ctx * dtype_bytes` (the formula is derived in Chapter 01-11; here you only implement it). Print a table for `llama3.2`-class values (assume `layers=28, kv_heads=8, head_dim=128` — these are stated assumptions for the exercise, not verified model specs) at `num_ctx` ∈ {2048, 8192, 32768}.

**Expected deliverable:** One Python file with both functions, full type annotations, and a `main()` that prints the table.

**Acceptance criteria:**
- `model_size_bytes(3_200_000_000, "Q4_K_M")` returns `2_000_000_000`.
- `context_kv_bytes(28, 8, 128, 8192)` returns `58,720,256` bytes (verify by hand).
- Unknown quantization labels raise `ValueError`.

**Hints:**
- 5 bits per parameter = 5/8 bytes.
- Compute the KV formula by hand once to confirm your implementation; the factor of 2 is for K and V.

**Estimated time:** 25 minutes.

---

## Exercise 01-09-2 — Model artifact report

**Statement:** Extend Example 2 of the lesson (`model_artifact_report.py`) into a reusable module with a `ModelReport` dataclass (use `dataclasses`, stdlib) containing: `name`, `digest`, `size_bytes`, `parameter_size`, `quantization_level`, `context_length`, and `vocab_size`. Write a function `build_report(client: httpx.Client, model_name: str) -> ModelReport` that calls `/api/tags` and `/api/show`. Handle the case where the model is not installed by raising a `LookupError` with a clear message. Write three `pytest` tests using a mocked `httpx.Client` (mock with plain classes or functions; do not add mocking libraries).

**Expected deliverable:** `model_report.py` (module + `main()`), `test_model_report.py`.

**Acceptance criteria:**
- `build_report` merges data from both endpoints correctly (digest and size from `/api/tags`; context length and vocab from `/api/show`'s `model_info`).
- The `LookupError` path is tested.
- All functions fully annotated; no `Any` in public signatures.

**Hints:**
- `/api/show`'s `model_info` keys are strings like `"llama.context_length"` — use `.get()` and handle absence.
- For mocking without extra libraries, wrap the two calls in small functions and monkeypatch those functions in tests (`pytest`'s `monkeypatch` fixture is part of pytest).

**Estimated time:** 40 minutes.

---

## Exercise 01-09-3 — Debugging: the RAM budget that lied

**Statement:** The starter code below computes a RAM budget for the Season 01 Ops Assistant on an 8 GB machine. It contains at least three unit/arithmetic errors that produce a plausible-looking but wrong result. Find and fix them; then write a `pytest` test that would have caught each one.

**Starter code:**

```python
def ram_budget_gb(total_gb: float, num_ctx: int) -> dict[str, float]:
    """RAM budget for the Ops Assistant on a small machine."""
    os_gb = 2.5
    llm_gb = 2019393189 / 1024**3          # llama3.2 Q4_K_M file size
    kv_gb = 2 * 28 * 8 * 128 * num_ctx * 2 / 1024**3   # KV cache, f16
    embedder_gb = 46 * 1024**2 / 1024**3   # all-minilm size, MB -> GB
    service_gb = 0.5
    headroom = total_gb - os_gb - llm_gb - kv_gb - embedder_gb - service_gb
    return {
        "llm": llm_gb,
        "kv": kv_gb,
        "embedder": embedder_gb,
        "headroom": headroom,
    }
```

**Tasks:**
1. Identify each error (there are at least three: one GB/GiB mixing, one bits/bytes mixing, one formula error).
2. Fix them so the numbers are internally consistent (pick GB = 1e9 bytes and state it, or GiB = 1024³ consistently).
3. Write tests with hand-computed expected values.

**Acceptance criteria:** A written list of the errors found, corrected code, and passing tests with hand-computed fixtures. The docstring states the unit convention explicitly.

**Estimated time:** 35 minutes.

---

## Exercise 01-09-4 — Design: model-pinning policy for the Ops Assistant

**Statement:** Write a one-page design document for pinning and verifying model artifacts in the Season 01 Ops Assistant. The document must specify:

1. What is pinned (model name, tag, digest, Ollama version) and where it is stored (propose a config file format).
2. What the service does at startup: which endpoints it calls (`/api/tags`, `/api/version`), what it compares, and what happens on mismatch (fail-fast vs warn — justify your choice).
3. How a model upgrade is performed deliberately (the runbook steps).

**Expected deliverable:** `docs/model-pinning.md` in your project (markdown), plus a small `config/models.yaml`-style example file (YAML content embedded in the doc is fine).

**Acceptance criteria:**
- The digest field's source (`/api/tags` → `digest`) is named explicitly.
- The startup verification behavior is specified for three cases: match, model missing, digest mismatch.
- The upgrade runbook has at least four ordered steps and includes a rollback step.

**Estimated time:** 30 minutes.

---

## Exercise 01-09-5 — Measure cold vs warm latency

**Statement:** Using the verified `/api/generate` response fields (`load_duration`, `prompt_eval_count`, `prompt_eval_duration`, `eval_count`, `eval_duration`), write a script that:

1. Unloads `llama3.2` (`POST /api/generate` with an empty prompt and `"keep_alive": 0`).
2. Sends a fixed prompt with `"stream": false` and records `load_duration` (cold run).
3. Sends the same prompt again within the residency window and records `load_duration` (warm run).
4. Prints both, plus tokens/sec computed as `eval_count / eval_duration * 1e9`, and a one-paragraph interpretation: where did the time go on each run?

**Expected deliverable:** `cold_warm.py` with a `measure()` function and a `main()` that prints a small report.

**Acceptance criteria:**
- Cold run shows a `load_duration` at least an order of magnitude larger than the warm run (if not, explain why in your interpretation paragraph — e.g., OS page cache).
- Tokens/sec is computed with the exact formula above and labeled.
- The script does not crash if the model is not yet pulled (clear error message).

**Hints:**
- An empty prompt with `keep_alive: 0` unloads the model (verified API behavior).
- All durations are nanoseconds; convert to milliseconds for the report.

**Estimated time:** 30 minutes.

---

## Exercise 01-09-6 — Design: quantization trade-off memo

**Statement:** Your team must choose between `llama3.2` at Q4_K_M (≈2.0 GB) and a hypothetical Q8_0 build of the same model (≈3.5 GB) for the on-call assistant fleet (8 GB and 16 GB machines, CPU-only). Write a decision memo (≤1 page) that:

1. Computes the RAM budget for both options on both machine classes (use your fixed `ram_budget_gb` from Exercise 01-09-3).
2. States which quantization you recommend per machine class, with the bandwidth argument from Lesson 01-09 Section 13.
3. Names one workload where the higher-precision model is worth the RAM, and one where it is not.

**Expected deliverable:** `docs/quantization-memo.md` with a computed table (show the arithmetic, not just the results).

**Acceptance criteria:** The memo cites the memory-bandwidth-bound argument correctly, the table's numbers match your Exercise 01-09-3 code output, and the recommendation differs by machine class or is explicitly justified as uniform.

**Estimated time:** 25 minutes.
