# Season 05 — Exercise 05-09: Context Engineering Fundamentals

**Lesson:** `seasons/season-05/lessons/05-09-context-engineering-fundamentals.md`
**Lab:** `labs/season-05/lab-05-09-context-engineering.ipynb`
**Est. total time:** 3–5 hours · **Stack:** Python 3.12, pytest, the scripted reasoner. Offline.

---

## Exercise 1: The budget manager, measured (60 min)

Implement the manager and drive the same 10-iteration task with each strategy:

1. **Truncation** (K=3): assert the context stays under the budget; the early results are dropped; the task completes (the recent context sufficed).
2. **Summarization**: assert the summary line replaces the old history; the context is <50% of the unmanaged size.
3. **Compression**: assert the digests reduce the context by >70%; the task completes.
4. **No management**: assert the context exceeds the budget; the run degrades (the model "forgets" the goal — script the forgetting).

**Acceptance:** the four measurements; the degradation curve documented.

## Exercise 2: The compression pipeline (45 min)

The tool returns raw text; the observer compresses it to a structured digest:

1. A `host_metrics` tool that returns a 2 KB raw dump.
2. The observer's compression: the pydantic model (`{"host": ..., "cpu": ..., "disk": ...}`), ~200 bytes.
3. Assert: the raw dump appears in the transcript; the digest appears in the context; the reduction is >90%.

**Acceptance:** the pipeline test; the transcript-vs-context distinction visible.

## Exercise 3: The transcript-vs-context separation (45 min)

Implement the two-record pattern (§9.3): every observation lands in both; the budget manager revises the context; the transcript is never revised.

1. Assert: the transcript has ALL results (10/10); the context has the managed slice (3/10 after truncation).
2. Assert: the budget manager's firing is in the transcript (the context decision is auditable).
3. Write the forensic query: "what did the model see at iteration 7?" — the answer is the context slice, not the transcript.

**Acceptance:** the separation test; the query answered.

## Exercise 4: Debug — the summarizer that costs more than it saves (45 min)

```python
def summarize(history):
    """Compress the old history into a summary."""
    return call_ollama(f"Summarize: {json.dumps(history)}")  # ← the bug
```

**Task:** the model-based summarizer consumes ~500 tokens to save ~300 — the strategy costs more than it saves. (a) Measure it: the summarizer's prompt_eval_count vs the tokens saved. (b) Fix: the heuristic summarizer (the key facts, no model call). (c) One sentence: the strategy is a cost control; a strategy that costs tokens is a bug.

**Acceptance:** the measurement; the fix; the rule.

## Exercise 5: Design — the fleet agent's context policy (45 min)

Write `context-policy.md`: which strategy for which tool class:

| Tool class | Strategy | Why |
|---|---|---|
| Metrics queries (structured) | ? | ? |
| Log parsing (verbose text) | ? | ? |
| Service status (compact) | ? | ? |
| The plan (Plan-and-Execute) | ? | ? |

**Acceptance:** the table, filled; one sentence per row naming the dependency shape that drives the choice.

## Exercise 6 (stretch): The selective-retention strategy (30 min)

Implement the fourth strategy: the plan's dependency graph determines which results stay. Assert: after step 3 (which used step 1's result), step 1's result is dropped; step 2's (still needed by step 5) is kept.

**Acceptance:** the dependency-driven retention test.
