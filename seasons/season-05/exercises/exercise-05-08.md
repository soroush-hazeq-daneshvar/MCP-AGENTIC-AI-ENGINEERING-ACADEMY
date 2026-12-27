# Season 05 — Exercise 05-08: Agent Safety and Reliability

**Lesson:** `seasons/season-05/lessons/05-08-agent-safety-and-reliability.md`
**Lab:** `labs/season-05/lab-05-08-agent-safety-and-reliability.ipynb`
**Est. total time:** 4–6 hours · **Stack:** Python 3.12, pytest, the scripted reasoner. Offline.

---

## Exercise 1: The loop detector, tuned (60 min)

Implement the detector (the hash, the window, the abort) and tune it:

1. **The window**: same action twice within K=3 → abort. Test: the model repeats at distance 2 (caught) and at distance 5 (not caught — is that right? argue the window size for your fleet's tasks).
2. **The hash**: same tool, different args → *not* a loop (the model is trying variations). Test: assert different args don't fire.
3. **The cap as the backstop**: script a *non*-repeating loop (different args each time); the detector doesn't fire; the cap does. Assert both terminations coexist.

**Acceptance:** the three cases; the window argument.

## Exercise 2: The budget manager, measured (60 min)

The same 10-iteration task at three budgets (generous / tight / very tight):

- Assert the degradation curve: at generous, no strategy fires; at tight, the strategy fires and the run completes; at very tight, the run terminates with `token_budget_exceeded`.
- Record the transcript: which strategy fired, when, what the model saw after each firing.

**Acceptance:** the three-budget test; the curve documented.

## Exercise 3: The battery, extended (60–90 min)

Add a seventh failure mode to the six (§4.5's table) — choose one:

- **Hallucinated dependency**: the model calls a tool with the result of a previous tool that never ran (a fabricated argument). Control: the provenance check (the argument references an unmarked result).
- **The runaway reflection** (05-06's cap): the model reflects indefinitely. Control: the reflection cap.

Implement the control; write the test (the scripted reasoner drives the failure; the assertion is on the control).

**Acceptance:** the failure-control-test triple; the transcript's record.

## Exercise 4: Debug — the missing detector (45 min)

```python
def run_agent(goal):
    for i in range(8):                     # the cap
        action = reason(goal)
        result = execute(action)
        if result.is_final:
            return result
    return Terminated("cap")
```

**Task:** the loop detector is absent — the run wastes all 8 iterations on a repeat the detector would have caught at iteration 3. (a) Script the repeating model; demonstrate the waste (8 iterations, 5 of them repeats). (b) Add the detector; assert the early termination (iteration 3). (c) One sentence: the cap terminates, the detector *diagnoses*.

**Acceptance:** the waste demonstrated; the fix; the rule.

## Exercise 5: Design — the fleet agent's safety spec (60 min)

Write `safety-spec.md`: the six-row failure catalog (§4.1's table) filled for YOUR deployment — each failure's mechanism *in your fleet's terms*, the control's exact placement (which component, which check), and the test that proves it.

**Acceptance:** the table, filled; the test column references real test names in your suite.

## Exercise 6 (stretch): The postmortem drill (30 min)

Given a transcript (a fixture: an agent that was injected, blocked, and terminated), write the incident report: what the attacker tried (the injection), what the controls did (the gate, the provenance mark), what the agent did NOT do (no writes), and the one improvement the transcript suggests.

**Acceptance:** the report, four sections, from the transcript alone.
