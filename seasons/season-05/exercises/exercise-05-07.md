# Season 05 — Exercise 05-07: Human-in-the-Loop and Bounded Autonomy

**Lesson:** `seasons/season-05/lessons/05-07-human-in-the-loop-and-bounded-autonomy.md`
**Lab:** `labs/season-05/lab-05-07-hitl-and-bounded-autonomy.ipynb`
**Est. total time:** 4–6 hours · **Stack:** Python 3.12, pytest, the scripted reasoner. Offline.

---

## Exercise 1: The permission lattice (60 min)

Implement the three tiers with the scripted reasoner:

1. **Read-only (default)**: `host_metrics`, `service_status` — no gate. Assert: they execute without any approval call.
2. **Gated writes**: `restart_service` — the scope check (`metrics:admin`) AND the approval gate. Assert: blocked without either; allowed with both.
3. **Never-actions**: register `delete_database` in `never_actions` — assert it blocks *regardless* of approval.

**Acceptance:** three tests, one per tier; the never-action's refusal reason is `never_action` (not `approval_missing` — a different failure class).

## Exercise 2: The interrupt (60 min)

The loop pauses at a specified iteration: the human (scripted) inspects the transcript and chooses (approve / modify / abort):

1. **Approve**: the run continues; the transcript records the pause and the approval.
2. **Modify**: the human changes the pending action's arguments; the modified action executes.
3. **Abort**: the run terminates with `human_aborted`; the transcript shows where.

**Acceptance:** three interrupt tests; the transcript's pause records.

## Exercise 3: The consent granularity (60 min)

1. **Per-call**: every write requires its own approval. Assert: two writes = two approval calls.
2. **Per-session**: the goal is approved once; writes *within the goal* are auto-approved (the goal defines the consent scope). Assert: the first approval covers both writes.
3. **Per-goal**: the pattern (e.g., "restart any failed service") is approved; the agent may repeat it. Assert: the pattern match governs, not the identity.

**Acceptance:** three granularity tests; the trade-offs stated (control vs latency).

## Exercise 4: Debug — the gate that checks too early (45 min)

```python
def run_tool(action):
    if action.tool in GATED and not approved(action):   # ← checked HERE
        raise Blocked()
    result = execute(action)                            # the action runs
    return result
```

**Task:** the TOCTOU flaw (04-06's pattern, agent-side): the approval is checked *before* the action, but the action executes *after* — between check and use, the approval can be revoked, the arguments can change. Fix: the gate wraps the execution (approve-and-execute as one unit, bound to the current action). Assert: the revocation mid-loop blocks the second write.

**Acceptance:** the flaw demonstrated; the fix; the transcript's revocation record.

## Exercise 5: Design — the escalation triggers (45 min)

Write `escalation-triggers.md`: when does the agent *ask* for the human (not just gate writes)? The three triggers (confidence: the model says it's unsure; ambiguity: multiple valid interpretations; blast radius: the action is irreversible), each with a fleet example and the escalation's form (a question, a confirmation, a full abort).

**Acceptance:** the trigger table; one example per trigger.

## Exercise 6 (stretch): The HITL checkpoint audit (30 min)

Assert that every gate firing, every interrupt, every approval is in the transcript — the HITL decisions are auditable. Write the review query: "show me every write this agent attempted, and the gate's decision for each."

**Acceptance:** the query runs against the transcript; every write accounted for.
