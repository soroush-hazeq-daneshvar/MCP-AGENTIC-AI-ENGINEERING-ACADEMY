# Exercise 05-03 — The Agent Loop: Observe, Reason, Act

**Linked lesson:** [05-03-the-agent-loop.md](../lessons/05-03-the-agent-loop.md)  
**Estimated total time:** 4–5 hours  
**Prerequisites:** Lessons 05-01..05-02 (the anatomy; the skeleton from exercise-05-02 is the starting point); Python 3.12 with `pydantic` (v2) and `pytest`. All exercises run **offline** against the scripted reasoner.

---

## Exercise 05-03-1 — The state: termination reasons, budget with the streak, digests

**Statement:** Implement the state module from Example 1 of the lesson: `TerminationReason` (four values), `Budget` (with `cap_hit` and `streak_hit` properties and a configurable `failure_threshold`), `TranscriptRecord` (with `canonical()`, `hash`, and the `GENESIS` chain start), and `canonical_digest(value)` (SHA-256 over canonical JSON, first 16 hex chars). Unit-test each: the two properties at their boundaries, the digest's stability (same value, same digest; key order irrelevant) and its sensitivity (any change ⇒ different digest).

**Starter code:**

```python
from enum import Enum


class TerminationReason(str, Enum):
    GOAL_ACHIEVED = "goal_achieved"
    ITERATION_CAP = "iteration_cap"
    FAILURE_THRESHOLD = "failure_threshold"
    HUMAN_STOP = "human_stop"


class Budget(BaseModel):
    max_iterations: int = Field(default=8, ge=1)
    failure_threshold: int = Field(default=3, ge=1)
    iterations_used: int = 0
    tool_calls_made: int = 0
    consecutive_failures: int = 0
    prompt_tokens: int = 0
    output_tokens: int = 0

    @property
    def cap_hit(self) -> bool:
        ...

    @property
    def streak_hit(self) -> bool:
        ...
```

**Acceptance criteria:**
- `cap_hit` is True at exactly `iterations_used == max_iterations` and false one before; same for the streak at `failure_threshold`.
- `canonical_digest({"a": 1, "b": 2}) == canonical_digest({"b": 2, "a": 1})` — key order must not matter.
- `TranscriptRecord.hash` chains: record B's `prev_hash == record A.hash`, and mutating any field of A changes both A's hash and (recomputed) B's expected `prev_hash` — assert the break is *detectable*.

**Hints:**
- Canonical JSON is `json.dumps(value, sort_keys=True, separators=(",", ":"), default=str)` — the `default=str` matters the day a payload carries a non-JSON type.
- 16 hex chars is 64 bits: fine for correlation, not for adversarial collision resistance — say so in a comment, and name the control that covers the adversarial case (the full 04-08 chain, server-side).

**Estimated time:** 30 minutes.

---

## Exercise 05-03-2 — Debugging: the termination check that ate the record

**Statement:** The loop below has two planted defects in its EVALUATE region. Symptom: when a run terminates, the *last* iteration's actions are missing from the transcript, and a human stop flag raised during a long tool execution is only noticed on the *next run*. Find both, fix them, and prove the fixes.

**Starter code:**

```python
    # ---- EVALUATE (buggy) --------------------------------------------
    if stop_requested is not None and stop_requested():
        return state, TerminationReason.HUMAN_STOP, transcript
    if state.budget.streak_hit:
        return state, TerminationReason.FAILURE_THRESHOLD, transcript
    if not calls:
        final = self._finish(state)
        if final is not None:
            return final, TerminationReason.GOAL_ACHIEVED, transcript
        state.budget.consecutive_failures += 1
        if state.budget.streak_hit:
            return state, TerminationReason.FAILURE_THRESHOLD, transcript
    if state.budget.cap_hit:
        return state, TerminationReason.ITERATION_CAP, transcript
    # ... and, earlier in the loop body:
    #   record.actions.append(...)   # only inside the tool loop
    #   transcript.append(record)    # <-- happens AFTER these checks? check.
```

**Tasks:**
1. Locate defect 1: the transcript append sits *after* the termination returns, so a terminating iteration loses its record. State the violated principle by name (04-08's write-before-commit, agent-side).
2. Locate defect 2: the stop flag is only consulted where shown — find where the *other* consultation belongs (hint: what does a human raising a stop during a 30-second tool execution expect?) and add it.
3. Fix both: append the record before any termination return; check the flag at EVALUATE *every* iteration.
4. Write the two tests: a cap-terminating run whose final iteration's actions appear in the transcript; a stop flag that flips mid-run (script of 5 iterations, flag True from iteration 2) terminating at exactly iteration 2.

**Acceptance criteria:**
- The cap test: `transcript[-1].iteration == state.budget.iterations_used` and the record's `actions` list matches the last iteration's proposals.
- The stop test: termination at the first EVALUATE after the flag flips — not one iteration later, not next run.
- A comment at each fix names the violated principle (write-before-commit; cooperative cancellation at every iteration boundary).

**Hints:**
- The correct order in the loop body is: ACT (all proposals executed and recorded) → append record → EVALUATE. Any termination return that can precede the append is the bug.
- Re-read the lesson's §7 "Why EVALUATE runs after ACT, not before REASON" — it states the ordering contract you are restoring.

**Estimated time:** 40 minutes.

---

## Exercise 05-03-3 — The instrumented loop, all four terminations

**Statement:** Complete the `AgentLoop` from Example 2 of the lesson: OBSERVE (snapshot payload, request digest), REASON (stats into budget, history-safe assistant entry), ACT (executor + observer, streak updates, per-action transcript entries), EVALUATE (four conditions in priority order), plus `_finish` (two-stage, `format=<FinalReport>`, no tools, validated; a failed validation is feedback, not termination). Then the pytest matrix: one script per termination reason, each asserting the reason, the transcript, and the budget.

**Acceptance criteria:**
- **GOAL_ACHIEVED**: tool call → stop proposal → valid finish; assert the finish request has `format` and no `tools`, the answer is a `FinalReport`, and `transcript` has exactly one action record.
- **ITERATION_CAP**: endless tool-call script; assert the reason, `iterations_used == cap`, and every iteration's record present.
- **FAILURE_THRESHOLD**: three identical failing calls; assert the reason at iteration 3 (cap unused), one shared request digest, and the streak reset behavior after an injected success (script: fail, fail, succeed, fail, fail, fail → terminates at 6, not 5).
- **HUMAN_STOP**: flag flips after iteration 2; assert termination at 2 with records for both iterations.
- The failed-finish path: an invalid JSON finish followed by a valid one — assert the retry happened (two finish requests recorded) and the streak incremented between them.

**Hints:**
- The streak-reset test is the one that catches the "reset on model answer" mistake — reset only on executor `ok=True`.
- Put distinct `prompt_eval_count` values in each script entry so the budget assertions can prove the counters tracked *that* run, not a constant.

**Estimated time:** 60 minutes.

---

## Exercise 05-03-4 — Design: transcript retention and flush policy

**Statement:** Design the transcript's lifecycle for a long-running agent (runs up to 40 iterations, hours apart, on a shared host). Answer 04-08's pipeline questions agent-side: (1) flush policy — per-iteration append to disk vs in-memory with flush at termination; what does each lose on a crash, and what does the write-before-commit rule demand as a minimum? (2) retention — what leaves the host, in what form (digests only? redacted raw?), and who may read it; (3) chain verification — when (per run? periodic job?) and what an anchor needs; (4) `debug_raw_args` — under exactly which conditions raw arguments may touch disk, and how they are separated from the persisted record.

**Expected deliverable:** `docs/transcript-retention-design.md` with the four decisions, each stated as policy (a rule someone can check), plus an ASCII diagram of the flow: run → local sink → (optional) forwarder → central store.

**Acceptance criteria:**
- The flush decision names the crash window explicitly: what is lost, in iterations, under each policy — and the minimum that satisfies write-before-commit.
- Raw arguments never reach the central store under the default policy; the `debug` path is opt-in, local-only, and time-boxed (a stated TTL).
- The verification design states who holds the anchor and why the agent process must not (04-08's compromised-writer threat model, applied).
- The design is *testable*: for each policy, one sentence on how a CI test or an operational check would verify it.

**Hints:**
- Reread 04-08 §4.3 and §4.7 — the forwarder, the anchor, and the retention clocks translate directly; your job is the agent-side mapping, not a new theory.
- The 40-iteration run makes the in-memory-vs-flushed trade real: 40 iterations of unflushed records is a meaningful loss window; quantify it in records and in bytes.

**Estimated time:** 45 minutes.

---

## Exercise 05-03-5 — Advanced: the digest-diff regression test

**Statement:** Build the flaky-agent diagnostic from the lesson's §10 scenario as a reusable test utility: run the same goal twice through the loop with two *different system prompts* (the deployment-template drift), capture both transcripts, and write a `diff_runs(transcript_a, transcript_b)` helper that reports: the first iteration where `request_digest` diverges, and — when `debug_raw_args` was on — the canonical payload diff at that iteration. Then use it: assert the helper pins the divergence to iteration 1 (the system prompt is in every request) and produces a human-readable diff showing the injected paragraph.

**Acceptance criteria:**
- The helper works from digests alone (no raw payloads required) for the *localization* step — that is the whole point of the digest discipline; raws are only consulted for the *explanation* step, and only if they were recorded.
- The report is a list of structured findings (`{"iteration": 1, "field": "messages[0].content", "change": "+143 chars"}`), not prose.
- A test proves the negative: two runs with identical inputs produce zero findings — the helper must not cry wolf.

**Hints:**
- The diff is over the *canonical payload projections*, field by field — reuse `canonical_digest` per message for a coarse map, then drill into the first diverging message.
- This utility is the payoff of the transcript design: two weeks of "works in staging, fails in prod" folklore becomes a one-command answer. Keep it in the repo's test utilities, not in the agent itself.

**Estimated time:** 55 minutes.
