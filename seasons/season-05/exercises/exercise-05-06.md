# Season 05 — Exercise 05-06: Reflection and Self-Correction

**Lesson:** `seasons/season-05/lessons/05-06-reflection-and-self-correction.md`
**Lab:** `labs/season-05/lab-05-06-reflection-and-repair.ipynb`
**Est. total time:** 3–5 hours · **Stack:** Python 3.12, pytest, the scripted reasoner. Offline.

---

## Exercise 1: The three levels, demonstrated (60 min)

Implement the repair ladder with the scripted reasoner:

1. **Level 1 (args repair)**: script the model passing an invalid host (`bad_host!`); the pydantic validation catches it; the error feeds back; the next script entry passes `web-1`. Assert: 2 iterations, the repair recorded in the transcript.
2. **Level 2 (plan repair)**: script a plan whose step 2 fails (the tool errors); the replanner produces a revised plan (a new script entry). Assert: the revision differs, the failed step is not repeated.
3. **Level 3 (strategy repair)**: script the model choosing the wrong tool twice; the reflection produces a different tool choice. Assert: the strategy changed (a different tool name).

**Acceptance:** three tests, one per level; each asserts the transcript's repair record.

## Exercise 2: The convergence cap (45 min)

Script a model that never converges: the reflection always produces the same failing plan. The max-reflection cap (3) fires. Assert: the run terminates with `reflection_cap_exceeded`, not an infinite loop; the transcript shows 3 identical reflections.

**Acceptance:** the cap test; the transcript's repetition visible.

## Exercise 3: Debug — the reflection that resets (45 min)

```python
def reflect_and_retry(state):
    for attempt in range(3):
        result = run_plan(state.plan)
        if result.ok:
            return result
        state.plan = replan(state)      # ← the bug
    raise ReflectionExceeded()
```

**Task:** the bug: `replan(state)` doesn't receive the failure context — every revised plan is the same as the original (the replanner can't know what failed). Fix: pass the failure; assert the revised plan references the failed step. Write the one-sentence rule (reflection without failure context is just retry).

**Acceptance:** the failing test against the bug; the fix; the rule.

## Exercise 4: Design — the fleet agent's reflection policy (45 min)

Write `reflection-policy.md`: which level for which failure (tool args → level 1; a failed step → level 2; a wrong tool → level 3); the cap; the convergence signal; when reflection is *wrong* (the failure is external — the server is down; retrying is noise).

**Acceptance:** the policy table; the external-failure rule.

## Exercise 5 (stretch): The Reflexion memory (30 min)

Implement the Reflexion pattern (arxiv 2303.11366): the reflection is stored in the context (a "lessons learned" section) and carried into the next attempt. Assert: the second attempt's context contains the first attempt's lesson; the same failure does not repeat.

**Acceptance:** the memory test; the lesson visible in the context.
