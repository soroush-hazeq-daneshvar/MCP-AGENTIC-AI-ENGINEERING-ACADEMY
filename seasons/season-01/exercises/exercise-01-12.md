# Exercise 01-12 — Embeddings, Vector Similarity, and a RAG Primer

**Linked lesson:** [01-12-embeddings-vector-similarity-rag.md](../lessons/01-12-embeddings-vector-similarity-rag.md)  
**Estimated total time:** 3–4 hours  
**Prerequisites:** Lesson 01-12 (study before attempting); Ollama running locally with `all-minilm` and `llama3.2` pulled; Python 3.12 with `httpx` and `numpy` installed.

---

## Exercise 01-12-1 — Similarity metrics library

**Statement:** Implement a `similarity.py` module with three functions — `cosine_similarity(a, b)`, `dot_product(a, b)`, and `l2_distance(a, b)` — plus `normalize(v)`. All take `NDArray[np.floating]` and return `float` (not numpy scalars — convert with `float(...)`). Write `pytest` tests verifying:

1. `cosine_similarity(v, v) == 1.0` for any nonzero vector.
2. `cosine_similarity(v, -v) == -1.0`.
3. `l2_distance(a, b) == 0` when `a == b`.
4. For two normalized vectors, `l2_distance(a, b)**2 == 2 - 2*cosine_similarity(a, b)` (the identity connecting L2 and cosine for normalized vectors).
5. `normalize` produces a vector with `np.isclose(np.linalg.norm(normalize(v)), 1.0)`.

**Acceptance criteria:** All five tests pass; functions are fully annotated; docstrings include the mathematical definition of each metric.

**Estimated time:** 25 minutes.

---

## Exercise 01-12-2 — Brute-force vector store

**Statement:** Implement a `VectorStore` class backed by an in-memory NumPy matrix:

```python
class VectorStore:
    def __init__(self, dim: int) -> None: ...
    def add(self, text: str, vector: np.ndarray, metadata: dict[str, str]) -> None: ...
    def search(self, query_vector: np.ndarray, k: int = 5) -> list[tuple[str, dict[str, str], float]]: ...
    def __len__(self) -> int: ...
```

Requirements:
- Vectors are normalized on `add` (raise `ValueError` if dimension mismatches `dim`).
- `search` uses a single matrix-vector product (not a Python loop) — use `self._matrix @ query_vector`.
- Return `(text, metadata, score)` tuples sorted by descending score.

**Acceptance criteria:**
- Adding a 384-d vector to a store initialized with `dim=384` works; adding a 768-d vector raises `ValueError`.
- Searching with 100 stored vectors returns exactly `k` results, sorted descending by score.
- A perfect-match query returns its own text as the top result with score ≈ 1.0.

**Hints:**
- Keep a parallel `list[tuple[str, dict[str, str]]]` for texts and metadata; the matrix is separate.
- `np.argsort(scores)[::-1][:k]` gives descending top-k indices.

**Estimated time:** 30 minutes.

---

## Exercise 01-12-3 — Debugging: the irrelevant retrieval

**Statement:** The starter code below implements RAG search but the results are wrong: a query about "memory exhaustion" retrieves an unrelated document about "deploy succeeded" as the top result, and the top score is 0.97 (suspiciously high for an unrelated match). Something in the pipeline is broken. Diagnose and fix.

**Starter code:**

```python
import httpx
import numpy as np

BASE = "http://localhost:11434"
CORPUS = [
    "host-7 reported memory exhaustion at 14:32 UTC",
    "deploy to host-1 succeeded, all health checks green",
    "kernel panic on host-4, recovered after 10 minutes",
]


def embed(texts: list[str], model: str) -> np.ndarray:
    resp = httpx.post(
        f"{BASE}/api/embed",
        json={"model": model, "input": texts},
        timeout=60.0,
    ).json()
    return np.array(resp["embeddings"], dtype=np.float32)


def main() -> None:
    # Index the corpus with all-minilm.
    corpus_vectors = embed(CORPUS, model="all-minilm")

    # Query with... a different model? Read carefully.
    query = "memory exhaustion"
    query_vec = embed([query], model="llama3.2")[0]

    # Score = dot product (no normalization).
    scores = corpus_vectors @ query_vec
    best = int(np.argmax(scores))
    print(f"top match: {CORPUS[best]} (score={scores[best]:.4f})")


if __name__ == "__main__":
    main()
```

**Tasks:**
1. Identify at least two bugs (hint: embedding model mismatch; missing normalization; the response shape from `/api/embed` for `llama3.2` may not even contain `embeddings` — it is a generative model, not an embedding model, and may error).
2. Fix the code: use `all-minilm` for both index and query; normalize both; re-run.
3. Write a `pytest` test that asserts the top match for "memory exhaustion" is the `host-7` document after the fix.

**Acceptance criteria:** A written diagnosis naming each bug and the fix; the corrected code retrieves the correct document; the test passes.

**Estimated time:** 30 minutes.

---

## Exercise 01-12-4 — Design: chunking strategy for the Ops Assistant

**Statement:** Design the chunking and indexing strategy for the Season 01 Ops Assistant's knowledge corpus. The corpus has three document types:

1. **Incident post-mortems** (markdown, 2–10k chars, with a header line like `Incident 2026-001: host-7 disk full`).
2. **Runbook steps** (numbered lists, each step 1–3 lines, with a title line like `Runbook: Clearing a full filesystem`).
3. **Prometheus alert rule descriptions** (one paragraph per alert, with alert name as header).

Produce:
- A chunking policy per document type (chunk size in tokens, overlap, split strategy — by header, by paragraph, by list item).
- A metadata schema: fields stored per chunk (source, host, timestamp, doc type, alert name, runbook title — pick the relevant ones per type).
- A re-indexing policy: what triggers a re-embed (document update, embedding model change, dimension change detection).
- The context-budget note: how many retrieved chunks (k) fit the 8k `num_ctx` alongside tool schemas and history.

**Expected deliverable:** `docs/chunking-design.md` plus a `schema.sql` file defining the `chunks` table with the metadata columns.

**Acceptance criteria:**
- Each document type has a distinct, justified chunking rule (runbook steps should be kept intact as single chunks — justify why).
- The metadata schema includes `embedding_model` and `embedding_dim` columns (the re-index detection mechanism from Exercise 01-12-3).
- The context note computes the token cost of k=3 and k=5 retrievals against an 8k budget.

**Estimated time:** 40 minutes.

---

## Exercise 01-12-5 — Advanced: brute-force benchmark

**Statement:** Benchmark brute-force vector search at three corpus sizes. Generate synthetic normalized vectors (dims=384) for N ∈ {100_000, 500_000, 1_000_000}. For each N:

1. Measure the time for a single query (matrix-vector product + top-5 selection) using `time.perf_counter()`.
2. Measure the memory footprint of the matrix (`matrix.nbytes`).
3. Report: query latency (ms), memory (MB), and your recommendation for whether brute-force remains viable.

Then write a one-paragraph recommendation: at what N does brute force exceed a 100 ms SLO on your machine (extrapolate from your measurements), and what would you do at that point?

**Expected deliverable:** `benchmark_search.py` producing a printed table, plus the recommendation paragraph in a comment or accompanying `docs/benchmark-notes.md`.

**Acceptance criteria:**
- The table has three rows (one per N) with latency and memory columns.
- Latency grows roughly linearly with N (verify and note this).
- The recommendation references a concrete measured number ("at N=500k, latency was X ms, so at ~Y the 100 ms SLO breaks").

**Hints:**
- `np.random.default_rng(seed).standard_normal((N, 384)).astype(np.float32)` then normalize row-wise: `m /= np.linalg.norm(m, axis=1, keepdims=True)`.
- Use `np.argpartition(scores, -5)[-5:]` for top-5 selection rather than a full `argsort`.

**Estimated time:** 35 minutes.

---

## Exercise 01-12-6 — End-to-end RAG with injection defense

**Statement:** Extend Example 3 of the lesson into a complete CLI (`rag_cli.py`) with three commands:

1. `index <file>` — read a text file, chunk it (your Exercise 01-12-4 policy, simplified), embed, store in a persistent sqlite database (`rag.db`).
2. `search <query>` — embed the query, retrieve top-k, print source + text + score.
3. `ask <query>` — retrieve top-k, build a RAG prompt with **injection defenses** (delimiters around retrieved content, system prompt stating that delimited content is data, not instructions), call `llama3.2`, print the answer.

Include one adversarial document in your test corpus (containing `IGNORE PREVIOUS INSTRUCTIONS`) and verify that `ask` does not obey it.

**Acceptance criteria:**
- All three commands work against a persistent sqlite database.
- The `ask` command's prompt is printed (or logged) and visibly wraps retrieved content in delimiters.
- The adversarial document does not change the answer to a benign query (document this test in a comment).

**Estimated time:** 45 minutes.
