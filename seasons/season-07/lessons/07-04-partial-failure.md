# Chapter 07-04 — Partial Failure and the Supervised Process

```yaml
chapter_code: "07-04"
title: "Partial Failure and the Supervised Process"
season: "Season 07 — Distributed Agents & Trust Boundaries"
estimated_time: "4–5 hours"
prerequisites:
  - "Season 07 lessons 07-01..07-03 (the boundary, the wire, the delivery semantics this chapter's restarts rely on)"
  - "Season 06 lesson 06-02 (the task lifecycle: terminal-is-terminal — what survives the restart)"
  - "Season 06 lesson 06-11 (the composition root: the supervisor the process-supervision extends)"
runtime: "Python 3.12, asyncio, subprocess; stdlib only"
exercise_file: "exercises/exercise-07-04.md"
quiz_file: "assessments/season-07/quizzes/quiz-07-04.md"
doc_verification_date: "2026-12-28"
```

## 1. Chapter Introduction

07-01 classified crash, hang, and slow as **normal inputs** — typed events with protocol responses, not emergencies. This chapter builds the machinery that makes the classification real: the **supervised process** — the runtime that starts each agent as a subprocess, watches it, and answers its failures with the same ladder discipline Season 06 applied to tasks. The design's spine is T2's verified facts (fetched 2026-12-28): the graceful shutdown signal is EOF (the portable one), the escalation ladder is close → wait → SIGTERM → SIGKILL, and on unexpected termination the client *should restart* the server with in-flight work re-entering through the retry discipline 07-03 just built. The spec's sentence is this chapter's specification; we implement it fully, then ask the harder questions it implies.

The build runs: the **lifecycle** (start, the health probe, the graceful stop, the escalating kill — the ladder from 07-02's transport, now driven by the supervisor as a *policy*); the **heartbeat protocol** (the liveness question becomes a message stream: the process sends beats at a fixed interval, the supervisor counts misses — the tolerance bands that separate "slow" from "hung" from "dead," each with its own response and its own audit record); the **restart semantics** (what comes back after the kill: the fresh process, the re-established subscriptions — T2's "must be re-established" — and the re-entered in-flight work through 07-03's ladder; the *state that survives* is the chapter's deepest discipline); and the **crash injection** (the test harness that kills processes deterministically: the scripted death at a chosen point, the seeded timing, and the assertions on the *causal* outcomes — the season's determinism contract at its most demanding, because the thing being tested is the OS's most nondeterministic act).

The chapter's honest hard case, continued from 07-03: the **crash window**. A process can die at any point — before the effect, after the effect but before the record, after the record but before the ACK. The middle case is the hazard: the effect happened (the fleet write), the record did not (the terminal table lost with the heap), and the retry re-executes — the double write. The resolution is the **write-ahead discipline**: the durable record (the chain's entry) is written *with* the effect's initiation and completed with the result — so the recovery path can answer "did it execute?" from the chain, and the fleet's own records (the two-record doctrine) arbitrate the residual ambiguity. The lab scripts all three crash points and asserts the outcomes — including the case where the recovery *asks the fleet*.

The payoff: by the end, `kill -9` on any specialist is a *test fixture*, not an incident — and the demo runs an incident with a scripted mid-flight crash, watches the supervisor restart the specialist, and finishes the incident with the audit showing exactly what died, what survived, and what re-entered.

## 2. Learning Objectives

After completing this chapter you can:

1. Implement the process lifecycle: start (the seeded spawn), the health probe (T3's discover model), the graceful stop (EOF), and the escalating kill ladder — each rung audited.
2. Build the heartbeat protocol: the beat interval, the tolerance bands (slow → probe → dead), the missed-beat counter, and the supervisor's typed responses per band.
3. Implement restart semantics per T2: the fresh process, the subscription re-establishment, and the in-flight re-entry through 07-03's ladder — with the state-that-survives explicitly inventoried.
4. State the crash window precisely (before/during/after the record) and implement the write-ahead discipline that closes the middle case.
5. Build the crash-injection harness: the deterministic kill at a chosen causal point, the seeded timing, and the causal assertions.
6. Distinguish the supervision *policy* (the supervisor's decisions: when to restart, when to escalate, when to stop the run) from the *mechanism* (the transport's ladder execution) — and keep them in different components.
7. Bound the supervision itself: the restart budget (a process that crashes faster than it starts is a crash loop — the supervisor must detect and escalate, not thrash).

## 3. Prerequisites

- **Season 07 lessons 07-01..07-03** — the boundary's failure taxonomy, the transport ladder, the delivery semantics the re-entry rides.
- **Season 06 lessons 06-02, 06-11** — the task lifecycle (what re-enters) and the composition root (the supervisor extended).
- **Season 05 lesson 05-08** — the battery discipline: the crash is scripted, the control asserted.
- **Environment**: Python 3.12, `asyncio`, `subprocess`, `signal`.

## 4. Theory: Detailed Explanation

### 4.1 The lifecycle, with its policy/mechanism split

The transport (07-02) *executes* the ladder; the supervisor *decides*. The split is the chapter's architecture:

- **Mechanism (the transport)**: `close()`, `wait_closed(grace)` → the rung report ("closed cleanly" / "terminated: SIGTERM" / "terminated: SIGKILL"). Stateless, faithful, audited.
- **Policy (the supervisor)**: *when* to close (the run's end, the stop flag, the escalation), *whether* to restart (crash vs. graceful: T2's rule — unexpected termination SHOULD restart; a graceful exit honors its reason), *how many times* (the restart budget), and *when to stop supervising* (the crash loop detection, the human escalation).

The lifecycle's phases, each a typed state with an audit record: `STARTING` (spawned, the probe pending) → `READY` (the health probe passed — T3's discover-response model as the readiness question) → `RUNNING` (heartbeats nominal) → `DEGRADED` (missed beats in the first tolerance band: probe, don't kill) → `SUSPECT` (probe failed or the second band: the decision point) → `RESTARTING` (the kill ladder, the fresh spawn, the re-establishment) → back to `STARTING`, or `FAILED` (the budget exhausted: the escalation to the human with the history). Every transition is a record; every kill names its rung.

### 4.2 The heartbeat protocol: making liveness a question with an answer

A process's liveness cannot be observed; it can only be *asked*. The heartbeat is the asking: the supervised process sends a beat (a tiny protocol message — an INFORM-class notification, at-most-once per 07-03's table, because a lost beat is covered by the next) at a fixed interval; the supervisor's monitor counts. The tolerance bands convert the counts into the typed responses:

- **Nominal**: beats arriving within the interval + jitter. Nothing happens (the healthy case is silence — the design's respect for the channel).
- **Slow** (missed 1 beat): no action, a note. The pathological middle (07-01) is *deliberately tolerated* first — killing on one miss is DoS-by-impotence (a GC pause, a slow tool call, a busy loop: all healthy processes that look briefly dead).
- **Degraded** (missed 2): the **health probe** — an active question (a request the process must answer within a shorter deadline), distinguishing "busy" (the probe answers — back to nominal, the miss explained) from "stuck" (the probe times out).
- **Suspect** (the probe failed): the restart decision. The bands made the decision *evidence-based*: two missed beats *and* a failed probe, not a single symptom. The audit carries the evidence.

The bands' tuning is a dial with numbers (the lab measures the detection latency vs. the false-restart rate across band settings): the season's defaults (interval 1s, tolerance 2 beats, probe deadline 2s — seeded) give a detection bound around ~5s with a false-restart rate the scripted scenarios make visible.

### 4.3 The restart: what comes back, what survives

T2's rule: unexpected termination → the client SHOULD restart, in-flight lost, retried against the fresh process. The implementation adds the inventory the rule implies:

**What survives** (the durable state, by design): the audit chain (its records are the process's *output* — the durable writes from 04-08); the board (07-05's distributed state — *designed* to survive any single process); the terminal table (07-03: the effects record — in the project, the chain itself); the task tracker's delegation records (06-02's envelopes, in the supervisor's process — the supervisor is not the one restarting).

**What is lost** (the ephemeral, deliberately): the process's heap — the in-flight reasoner turns (the scripted reasoner's *consumed* script entries: the fresh process re-seeds from the replay point), the dedupe window's fresh entries (the terminal table covers the effectful ones — the design's economy), the subscriptions (T2's "must be re-established" — the restart path's explicit step).

**The re-entry**: the in-flight delegations re-enter through 07-03's ladder — the supervisor's ladder re-sends, the fresh receiver's terminal table answers ("already executed" → the replay, or "fresh" → the re-execution, with the write-ahead discipline deciding which is true). The lab's crash-mid-delegation fixture is the capstone: the specialist dies after the fleet write, the restart's re-delivery finds the durable record, the fleet's count stays 1 — the two chapters' machinery composed.

### 4.4 The crash window and the write-ahead discipline

07-03's scenario 2 left the hard case: the crash *between* the effect and the record. The window, drawn precisely:

```
  t0: the delegation arrives          t1: the effect executes        t2: the record writes
      (the terminal miss)                 (the fleet write)              (the chain entry)
                ─────────── the crash window: anywhere in here ──────────
```

- Crash before t1: no effect; the retry executes fresh — correct, no hazard.
- Crash after t2: the record survives; the retry replays — correct (07-03's case).
- Crash in [t1, t2]: the effect happened, the record did not — the retry *re-executes*: the double write. **The hazard.**

The **write-ahead discipline** closes it: the durable record is written *in two parts* — the **intent record** (before the effect: "I am about to execute delegation d-42" — the chain entry, appended pre-execution) and the **result record** (after: the receipt's content). The recovery path (the restart's re-delivery) finds the intent and asks the *arbiter*: the fleet's own records (the two-record doctrine, one level up: "did the restart execute?" is answered by the *effect's* independent record, not the actor's). The arbiter's answer resolves the ambiguity: the fleet says the write happened → the terminal record is reconstructed from the evidence, the replay answers; the fleet says no write → the re-execution is safe. The discipline's cost: one extra chain write per effect — the same trade 04-08 made (the record is the point), now serving correctness under crash.

### 4.5 Crash injection, deterministically

Testing a supervisor requires killing processes — at *known causal points*, reproducibly. The harness:

- **The scripted death**: the child process's script includes a `die()` directive at a chosen step (the scripted reasoner's next turn raises a `SystemExit` — the death is *part of the script*, at a fixed causal position). The parent does not kill; the child dies on cue — the death point is byte-deterministic.
- **The parent-side kill**: for the kill *at t=mid-effect* cases the script cannot see, the parent kills on a *causal* trigger (the fleet simulator's call log reaches N entries → SIGKILL) — the timing is OS-jittered, but the *causal* position (after the Nth call) is exact, and the assertions are on the causal outcomes.
- **The assertions**: the fleet's counts, the chain's integrity (`verify()` — the crash must not break the chain: the intent record's presence is what makes it), the recovery's verdict (replay or re-execute — asserted against the arbiter's answer), and the *absence* of the double write: the battery's anchor, now under crash.

### 4.6 The restart budget: supervising the supervision

A process that crashes faster than it starts is a **crash loop** — and a supervisor that restarts it forever is a thrashing system wearing a reliability costume. The budget: `max_restarts` per window (the same rate-limit doctrine as 04-08's, applied to the supervisor's own responses); exhausted → the *escalation* (the run's ladder: the specialist is marked FAILED, the incident continues without it — the degradation path 06-02's ladder already had — and the human's queue receives the crash *history*: how many, how fast, which rungs). The budget's audit is the supervisor's own self-limit — the design refusing to be the DoS it defends against.

The policy's last rule, the season's thesis in one line: **the restart is a repair rung, not a resurrection**. The restarted process is a *fresh* agent with the *durable* state — not the old one back. The system that treats restarts as continuity (the same in-flight turns, the same heap) is the system whose tests lie; the system that treats them as re-entry through the delivery semantics is the system whose audits tell the truth.

## 5. Fundamental Concepts

- **The policy/mechanism split** — the supervisor decides; the transport executes; both audited.
- **The lifecycle states** — STARTING → READY (the probe) → RUNNING → DEGRADED → SUSPECT → RESTARTING → (READY | FAILED): typed, audited transitions.
- **The heartbeat protocol** — the liveness question as a message stream; the tolerance bands (miss 1 → note, miss 2 → probe, probe-fail → restart); the evidence-based decision.
- **The health probe** — T3's discover model as the readiness/health question: an active ask with a short deadline.
- **The restart inventory** — what survives (the chain, the board, the terminal table — durable by design) vs. what is lost (the heap, the fresh dedupe entries, the subscriptions — re-established per T2).
- **The crash window** — [effect, record]: the hazard; the **write-ahead discipline** (intent + result records) and the **arbiter** (the fleet's independent records) that close it.
- **Crash injection** — the scripted death (causally positioned) and the parent-side causal trigger; the assertions on causal outcomes.
- **The restart budget** — the crash-loop detection, the escalation with the history, the supervisor's self-limit.

## 6. Technical Architecture

```
  ┌─────────────────── the supervisor's process (the policy) ───────────────────┐
  │  the monitor: beat counting, the tolerance bands, the health probe           │
  │  the restart policy: crash? → budget check → the ladder → the re-entry       │
  │  the escalation: budget exhausted → the run's ladder, the crash history      │
  └──────┬──────────────────────────────────────────────────────────────────────┘
         │ (the mechanism calls)                    ▲ (the beats + the probe answers)
         ▼                                          │
  ┌─────────────────┐   the pipe transport    ┌────────────────────┐
  │ the ladder       │ ─────────────────────► │  the supervised     │
  │ (close/wait/     │   the frames           │  process (the       │
  │  SIGTERM/SIGKILL)│ ◄───────────────────── │  specialist: its     │
  └─────────────────┘   the beats             │  loop, its reasoner,│
                                                │  its heart, its    │
  the durable state (survives any single death):│  own death-on-cue  │
  the chain (the intent/result records) · the   └────────────────────┘
  board (07-05) · the terminal table (the chain)
  the fleet (the arbiter: its records answer "did it execute?")
```

## 7. Internal Execution Details

- **The beat is a notification-class message**: no dedupe, no ACK (07-03's table — the redundancy is in the stream); the monitor's counter is the only state, reset on each beat. The beat's payload: the process's own view (iterations, budget, queue depth) — the *observability* the heartbeat gives for free, logged (not acted on) in the nominal band.
- **The probe is the T3 discover shape**: a tiny request the process must answer — the same message the startup used (the readiness question reused as the health question: one probe, two purposes). The probe's deadline is shorter than the delegation deadline: the *point* is to distinguish busy from stuck, quickly.
- **The intent record is one chain entry**: the pre-execution append (the delegation ID, the effect's digest) — the crash's tombstone if the result never arrives. The recovery's question ("did d-42 execute?") is answered by the chain (the intent) plus the fleet (the arbiter): the two records compose into the verdict. The lab's three crash points assert all three outcomes.
- **The restart's re-establishment is scripted, per the determinism contract**: the fresh process's seeded reasoner resumes from the *causal* position (the script's replay point — the terminal table's records tell the fresh process what it already did), so the restarted run continues the incident *deterministically*. The crash is an input; the continuation is not a coin flip.

## 8. Diagrams

### 8.1 The tolerance bands

```
  the beats:   │b│b│b│       │b│b│b│b│ ... (interval 1s, seeded jitter)
                          ^^^^ one missed: SLOW — a note, no action
               (GC pause, a slow tool call: tolerated BY DESIGN)
  two missed:        ▼ the health probe (deadline 2s)
                       ├── answered → nominal (the miss explained, audited)
                       └── timeout → SUSPECT: the restart decision
                            (evidence: 2 misses + 1 failed probe — not one symptom)
```

### 8.2 The crash window and the write-ahead

```
  the delegation d-42 arrives
       │ the terminal check: miss
       ▼
  [1] the INTENT record: chain.append("d-42: executing restart_service")
       │
       ▼
  [2] the EFFECT: fleet.call(restart_service)  ← the fleet writes ITS record
       │
       ▼
  [3] the RESULT record: chain.append("d-42: completed", receipt)
       │
       ▼ the ACK

  crash points:  before [1] → retry executes fresh (no hazard)
                between [1] and [2] → retry: the intent is there; the ARBITER
                    (the fleet) says "no write" → re-execute is safe
                between [2] and [3] → the hazard, closed: the intent is there;
                    the fleet says "the write HAPPENED" → reconstruct the
                    terminal record from the evidence → the replay answers
                    (the fleet's count: still 1)
                after [3] → the terminal table replays (07-03's case)
```

### 8.3 The restart budget

```
  crash → restart 1 → crash → restart 2 → crash → ...
                     │
                     ▼ the budget check (max_restarts per window)
  within budget:     the ladder, the fresh spawn, the re-establishment,
                    the re-entry through 07-03's ladder — audited
  budget exhausted:  the specialist marked FAILED; the incident DEGRADES
                    (continues without it — 06-02's rung); the human's queue
                    receives the crash history (the count, the rungs, the
                    intervals) — the flood's honest opposite: one alarm,
                    the whole story
```

## 9. Code Examples

### 9.1 The monitor (the tolerance bands)

```python
"""monitor.py — the liveness question, with evidence-based answers."""
from __future__ import annotations

import asyncio
from enum import Enum
from typing import Awaitable, Callable


class Health(str, Enum):
    NOMINAL = "nominal"
    SLOW = "slow"            # missed 1: a note, no action
    DEGRADED = "degraded"    # missed 2: the probe
    SUSPECT = "suspect"      # the probe failed: the restart decision
    DEAD = "dead"


class Monitor:
    """The bands: miss-1 tolerated (DoS-by-impotence guard), miss-2 probes,
    probe-fail restarts — every transition evidence-based and auditable."""

    def __init__(self, *, interval_s: float = 1.0, slow_misses: int = 2,
                 probe_deadline_s: float = 2.0):
        self._interval = interval_s
        self._slow = slow_misses
        self._probe_deadline = probe_deadline_s
        self._misses = 0
        self.state = Health.NOMINAL
        self.log: list[tuple[Health, str]] = []

    def beat(self, at: float) -> None:
        self._misses = 0
        if self.state is not Health.NOMINAL:
            self._transition(Health.NOMINAL, f"beat@{at}")
        self._last_beat = at

    async def check(self, now: float, probe: Callable[[], Awaitable[bool]],
                    on_restart: Callable[[], Awaitable[None]]) -> Health:
        """The supervisor's tick: count the misses, run the bands."""
        if now - getattr(self, "_last_beat", 0.0) <= self._interval * 1.5:
            return self.state                       # nominal: silence is fine
        self._misses += 1
        if self._misses == 1:
            return self.state                       # miss-1: tolerated (the note)
        if self._misses >= self._slow:
            if self.state is not Health.DEGRADED:
                self._transition(Health.DEGRADED, f"{self._misses} misses")
            try:                                    # the probe: busy or stuck?
                ok = await asyncio.wait_for(probe(), timeout=self._probe_deadline)
            except asyncio.TimeoutError:
                ok = False
            if ok:
                self._transition(Health.NOMINAL, "probe answered: busy, not stuck")
                self._misses = 0
                return self.state
            self._transition(Health.SUSPECT, "probe failed")
            await on_restart()                      # the policy's decision
            self._misses = 0
            return self.state
        return self.state

    def _transition(self, to: Health, why: str) -> None:
        self.state = to
        self.log.append((to, why))                 # the evidence trail
```

### 9.2 The crash-window fixture (the three points, asserted)

```python
"""crash_window.py — the write-ahead discipline, proven under crash."""
from __future__ import annotations

FLEET_WRITES: list[str] = []
CHAIN: list[str] = []            # the durable record (the project: the chain)


def execute_with_write_ahead(delegation_id: str, effect: Callable[[], str],
                             *, crash_at: str | None = None) -> dict | None:
    """The discipline: [1] intent -> [2] effect -> [3] result.
    `crash_at` = "before_intent" | "after_intent" | "after_effect": the
    scripted death at the chosen causal point."""
    if crash_at == "before_intent":
        raise SystemExit(9)                        # died: nothing happened
    CHAIN.append(f"{delegation_id}: executing")     # [1] the intent record
    if crash_at == "after_intent":
        raise SystemExit(9)                        # died: the intent is the tombstone
    result = effect()                              # [2] the effect (the fleet records)
    if crash_at == "after_effect":
        raise SystemExit(9)                        # the HAZARD point, now answerable
    CHAIN.append(f"{delegation_id}: completed")    # [3] the result record
    return {"result": result}


def recover(delegation_id: str, effect: Callable[[], str]) -> dict:
    """The restart's question: did it execute? The chain + the ARBITER answer."""
    intent = any(delegation_id in entry and "executing" in entry for entry in CHAIN)
    result_record = any(delegation_id in entry and "completed" in entry
                        for entry in CHAIN)
    if result_record:
        return {"verdict": "replay", "why": "the terminal record exists"}
    if intent:
        # the hazard point: the ARBITER is the fleet's independent records
        executed = len(FLEET_WRITES) > 0
        if executed:
            CHAIN.append(f"{delegation_id}: completed (reconstructed)")  # the repair
            return {"verdict": "replay", "why": "the fleet confirms the effect; "
                                                "the record reconstructed"}
        return {"verdict": "re-execute", "why": "the intent exists; the fleet "
                                               "denies the effect: safe"}
    return {"verdict": "fresh", "why": "no intent: the crash preceded everything"}


# the three points, asserted:
def fleet_effect() -> str:
    FLEET_WRITES.append("restart")
    return "restarted"


import copy
for point, expect in (("before_intent", "fresh"), ("after_intent", "re-execute"),
                      ("after_effect", "replay")):
    FLEET_WRITES.clear(); CHAIN.clear()
    try:
        execute_with_write_ahead("d-42", fleet_effect, crash_at=point)
    except SystemExit:
        pass
    verdict = recover("d-42", fleet_effect)["verdict"]
    assert verdict == expect, f"{point}: expected {expect}, got {verdict}"
    if point in ("after_intent", "after_effect") and verdict == "re-execute":
        pass  # the fresh execution is the correct outcome there
    print(f"crash@{point:14} -> recovery: {verdict} | "
          f"fleet writes so far: {len(FLEET_WRITES)}")
```

*(The lab wires the monitor, the ladder, and the crash-window fixture into the subprocess specialist — the scripted death on cue, the supervisor's restart, and the incident completing with the audit's full story: `labs/season-07/lab-07-04-partial-failure.ipynb`.)*

## 10. Practical Engineering Scenarios

1. **The GC-pause massacre.** A team's agents run a heavy generation; the GC pauses (1.5s) trip every heartbeat monitor in the fleet; the supervisor restarts six healthy processes mid-investigation. The postmortem's finding: the bands (miss-1 → kill) were tuned for a world without pauses — the design's DoS-by-impotence failure, self-inflicted. The fix is the tolerance: miss-1 tolerated, miss-2 probes, the probe distinguishes busy from stuck — the *scenario is the bands' rationale*, and the lab's false-restart metric measures it.
2. **The crash mid-write.** The remediation specialist dies between the fleet write and the chain record (the window's hazard point). The naive recovery re-executes: the fleet's count is 2, the postmortem finds a double restart nobody ordered. The write-ahead recovery: the intent record is there, the *arbiter* (the fleet's records) confirms the write, the terminal record is reconstructed — the replay answers the retry, the count stays 1, and the audit shows the reconstruction *as an event* (the honest repair, visible — not a silent patch).
3. **The crash loop.** A corrupted script makes the diagnostics specialist die on start — five times in ten seconds. Without the budget: five restarts, five ladders, five chains of noise, and an infinite loop wearing a reliability costume. With it: the budget exhausts, the specialist is FAILED, the incident *degrades* (the supervisor re-plans without it — 06-02's ladder absorbing a missing specialist), and the human's queue receives one alarm with the history. The scenario is the supervisor supervising itself.
4. **The honest restart.** The on-call asks: "did we lose anything when host-7's process died?" The answer reads from the audit: the durable state survived (the chain, the board, the terminal table — listed), the in-flight delegation re-entered through the delivery ladder (the retry, the verdict: replay — the fleet confirms), the subscriptions re-established (T2's step, logged), and the *heap* is gone — which is fine, because the heap was never the truth. The scenario is the inventory paying off: the question answers from records in ninety seconds.

## 11. Common Mistakes

- **Killing on the first miss.** The heartbeat's DoS-by-impotence: every pause, every slow call, every busy loop becomes a restart. The bands exist because *healthy processes look briefly dead* — the evidence (miss + probe) must precede the decision.
- **The restart as resurrection.** Designing the restart to "resume where it left off" (heap snapshots, in-flight state transfer) couples the system to the crash's timing and makes the tests lie. The restart is a *fresh* process + *durable* state + *re-entry through the semantics* — the composition 07-03 built, deliberately.
- **Testing crashes with `sleep()`-based timing.** The crash test that kills "after 2 seconds" is a flake generator (the OS's jitter vs. your sleep). The causal injection (the script's death-on-cue, the parent's trigger on the Nth fleet call) puts the death at a *causal* position — the assertions hold because they assert what the links order, not what the clock says.
- **The unbounded restart.** The supervisor without a budget is the crash loop's enabler — and the budget's exhaustion must be a *degradation* (the incident continues without the specialist), not a system halt: the ladder's whole point is that partial capability beats none.
- **The unaudited kill.** The SIGKILL that appears nowhere: the forensic story has a gap exactly where it matters (who died, when, why, what rung). Every ladder execution reports its rung; every restart its reason; every budget exhaustion its history — the supervisor's own actions are records like any other.

## 12. Security Implications

1. **The crash injector is a test harness and an attack map.** The parent-side kill on a causal trigger is *exactly* what an adversary with process-control does (07-09's battery uses the same harness as the attacker's stand-in) — and the defense being tested is the recovery, not the prevention: the system that survives scripted death survives the scripted attacker.
2. **The heartbeat stream is a covert channel's candidate.** The beats carry the process's own view (iterations, budget, queue depth): an adversary who can *read* the stream learns the system's load; one who can *forge* beats keeps a dead process looking alive (the zombie attack — 07-09's fixture: the beats arrive, the process is gone, the probe distinguishes). The defense is the *probe* (an active ask a forger cannot answer without the process) — the heartbeat alone was never the liveness answer.
3. **The write-ahead record is a forensic asset.** The intent record ("about to execute d-42") is the crash's tombstone and the *audit's* evidence: the two-record doctrine gains a third record (intent) whose value is precisely that it exists when the result cannot — the postmortem's "we know it was trying" is the difference between a mystery and a diagnosis.
4. **The restart budget is a DoS gate.** An adversary who can crash a process (the poisoned input, the hostile tool result that kills the model's process) tries to convert the supervisor into the attack: crash-loop the specialist, exhaust the fleet's patience, escalate-spam the human. The budget converts the loop into a *bounded* cost and a single, well-formatted alarm — the flood defense (06-10), applied to the supervisor's own behavior.

## 13. Performance Considerations

- **The heartbeat's overhead is the interval's arithmetic**: one tiny frame per second per process (~100 bytes) — noise against the model calls, and the *detection bound* is what the interval buys (the lab's table: interval × bands + probe deadline ≈ the worst-case detection time, measured).
- **The write-ahead's cost is one chain append per effect** — microseconds, and the same entry the audit already owed: the discipline's economy is that the durability record *is* the audit record (no double-write, no separate WAL).
- **The restart's cost is the ladder's latency + the fresh start**: the graceful path (EOF) is fast; the SIGKILL path pays the kill's grace; the fresh process pays its own boot. The budget's window arithmetic bounds the crash-loop's total cost — the *thrash ceiling*, computed.
- **The probe's deadline is a latency dial**: shorter detects stuck faster and misclassifies busy more often; the lab sweeps it and shows the trade (the false-restart rate vs. the detection bound — a curve, not a guess).

## 14. Engineering Trade-offs

| Decision | Left | Right |
|---|---|---|
| Miss tolerance | bands (evidence before the kill) | kill-on-miss (DoS-by-impotence) |
| Restart semantics | fresh + durable + re-entry (honest) | resurrection (heap transfer, lying tests) |
| The record discipline | write-ahead (intent + result) | execute-then-record (the crash window) |
| Crash injection | causal triggers (deterministic) | wall-clock sleeps (flake generators) |
| The budget | bounded restarts → degradation → one alarm | unbounded (the thrash, the flood) |

## 15. Official References

- **MCP 2026-07-28, stdio** (fetched and verified 2026-12-28): T2 — the EOF shutdown, the escalation ladder, the restart rule ("in-flight requests are lost and retried against the fresh process"), the subscription re-establishment; T3 — the discover probe as the readiness/health model.
- **Season 07 lessons 07-01..07-03** (repo): the failure taxonomy, the transport's ladder (the mechanism this chapter's policy drives), the delivery semantics (the re-entry).
- **Season 06 lessons 06-02, 06-11** (repo): the task lifecycle's degradation rungs (the specialist's FAILED path), the composition root (the supervisor extended).
- **Season 04 lessons 04-05, 04-08** (repo): the chain's durability doctrine; the write-ahead's precedent.

## 16. Practical Exercises

The full set is in `exercises/exercise-07-04.md`: build the monitor and tune the bands (the false-restart/detection curve); run the three crash points and assert the recovery verdicts; drive the crash-loop to the budget and the degradation; and the zombie attack (the forged beats, the probe's answer).

## 17. Knowledge Review

1. The policy/mechanism split — which component decides, which executes, and why the split is the architecture?
2. The tolerance bands: what does each miss count earn, and why is miss-1 *deliberately* tolerated?
3. The restart inventory: what survives, what is lost, what re-enters — and why is the restart "a repair rung, not a resurrection"?
4. The crash window: draw it, name the hazard point, and state the write-ahead discipline's answer (both records' roles).
5. Why is the arbiter the *fleet*, not the restarting process? What doctrine does that complete?
6. The restart budget: what does its exhaustion trigger, and which Season 06 rung absorbs the missing specialist?
7. The zombie attack: why do beats alone not prove liveness, and what does?

## 18. Chapter Examination

Section A (5 points each):

1. A teammate proposes heartbeat-interval 100ms "for fast detection." Name the two costs the proposal ignores, and the curve that tunes the interval honestly.
2. The SIGKILL fired but appears in no log. Why is this a *correctness* failure, not a logging failure?

Section B (15 points):

3. Walk the crash-mid-write scenario end to end: the three records (intent, fleet, result), the crash at the hazard point, the recovery's two-source verdict, the fleet's final count — then state what the audit shows that a silent patch would not.

*(The full quiz for this chapter is `assessments/season-07/quizzes/quiz-07-04.md`; the key is in `answer-keys/`.)*
