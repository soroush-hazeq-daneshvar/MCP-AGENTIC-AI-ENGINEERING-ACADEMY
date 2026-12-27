# Season 06 Architecture — 02: The Team Loop and Its Termination Ladder

> Season 06 architecture reference · Companion lessons: 06-02 (the supervisor's run), 06-04 (the scheduler), 06-06 (the tree walk), 06-11 (the runtime) · Season 05 anchor: 05-03's single-agent loop and its ladder

## 1. The recursion, stated once

Season 05's loop is: **observe → reason → act**, bounded by caps and budgets, audited per iteration, terminated by a ladder of reasons. Season 06's loop is the same shape one level up:

```
schedule → dispatch → collect → fold → check
```

- **schedule** — the supervisor's plan (06-02's typed decomposition) or the board's policy (06-04's scheduler): *who works next*.
- **dispatch** — the DAG-respecting walk (06-06): delegations fan out under the governor, dependencies serialize.
- **collect** — the task lifecycle: each delegation runs working → terminal, its receipt returning with the finding and the cost.
- **fold** — the aggregation: typed results compose per the declared policy (min/mean confidence; deterministic merges where schemas allow).
- **check** — the termination ladder, at the system boundary.

The recursion is honest: the *specialists* run Season 05's loop inside their boundaries; the *team* runs this loop around them. Work happens only in the leaves (the specialists); coordination happens only in the cycle.

## 2. The termination ladder

Five reasons, carrying the partial fold (what the team established, what it did not):

| Reason | The trigger | The payload |
|---|---|---|
| `goal_complete` | the fold met the root's acceptance criterion | the full `SystemAnswer` |
| `iteration_cap` | the scheduling rounds exhausted (06-04's quiescence guard, one level up) | the partial fold + the round count |
| `budget_exhausted` | the team's ledger breached — the sum of the members' | the variance tree (who spent, against what grant) |
| `escalated` | a conflict or sub-plan failure reached the human (06-08's exit rung; 06-06's rung 3) | the conflict-as-deliverable / the partial fold |
| `human_stop` | the operator's flag, honored at the next boundary | the state at the stop |

**Priority order is part of the contract** (05-03's discipline, inherited): `human_stop` wins over everything (a human override is never argued with by a budget check); then `escalated` (a human is in the loop — the run pauses, it does not "fail"); then `goal_complete` (success is success, even at the cap); then the failure terminals. The ladder's honesty: every termination is *distinguishable* — the audit answers "which fired, and why" from the chain, and the partial fold means a terminated run is never an empty result.

## 3. The two scheduling modes

The `schedule` step has two legitimate shapes, chosen by the topology:

- **Plan-driven (the supervisor)**: the decomposition emits the DAG; the dispatch walks it. Deterministic given the plan; the plan is audited; replans are surgical events. This is 06-02/06-06's mode — the season project's default.
- **Policy-driven (the board)**: the scheduler picks the next agent from the board's state (the trigger table); quiescence ends the run. Opportunistic; the schedule is audited per decision; the livelock guard (`per_agent_work_cap`) bounds it. This is 06-04's mode.

The modes compose: a supervisor-driven run may hand a sub-goal to a board-driven sub-team; the audit distinguishes whose decision each step was. The invariant either way: **who works next is a decision with a record** — never vibes, never "the agents figured it out."

## 4. The check's engineering properties

- **It is a fold over records, not a poll of state**: the check reads the ledgers and the chain (the receipts, the conflict counts, the round count) — the same records the eval reads. A termination is *reconstructible* from the chain alone.
- **The budget check is the team's, not the members'**: each specialist enforces its own grant (the 05-09 manager, capped at the delegation's grant); the team's check sums the receipts — the two-level accounting means a runaway leaf starves *its own line*, never the team, without the root's awareness.
- **The escalation is a first-class flow, not an error**: the escalated run pauses at the human boundary with the deliverable rendered (both positions, the weights, the question); the human's verdict lands as an auditable entry and the run resumes or terminates cleanly. The ladder treats `escalated` as "awaiting judgment," which is what it is.

## 5. The result object

The `TeamResult` is the loop's output and the eval's input: termination, report, the counts (delegations, replans, conflicts, escalations), the budget block (the variance tree + the receipts), and the flags. It is typed, serializable, and reconstructible from the chain — the eval harness grades runs *from the records*, and the result object is the records' index.

## 6. The anti-patterns, named

- **The unbounded schedule** — no quiescence, no round cap: the loop that runs until the budget dies. Both modes have structural stops; a team without one is a space heater with a plausible demo.
- **The silent terminal** — a failure that ends the run without a reason, a partial fold, or a chain record. Every termination in this architecture carries all three.
- **The check that re-plans** — the check step reaching back into scheduling (a budget breach triggering an un-audited replan). The ladder terminates; the *next* run replans, under a new constitution record. Termination and re-planning are separate events, separately audited.
- **The ladder that lies** — a `goal_complete` on a run whose fold was massaged (an acceptance criterion softened at fold time). The criterion is a planning-time field (06-06); the eval's trajectory family reads the gap.

## 7. The one-diagram summary

```
      ┌────────── the team loop ──────────┐
      │                                   │
   schedule ──► dispatch ──► collect ──► fold ──► check ──┐
      ▲            (DAG,            (lifecycle,  (typed,    │
      │             governor)        receipts)   policy)    │
      │                                                   ▼
   [next round]                              the ladder:
      or                      goal_complete · iteration_cap ·
   [quiescence]               budget_exhausted · escalated ·
                              human_stop — each with the partial
                              fold, each audited, each distinguishable
```

The loop is Season 05's, one level up: the same respect for the human stop, the same honesty about partial results, the same auditability — with the escalation flow and the two scheduling modes as the genuinely new system-level machinery.
