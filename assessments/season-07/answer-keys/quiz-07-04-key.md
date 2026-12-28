# Answer Key — Quiz 07-04

**Chapter:** 07-04 Partial Failure · **Total:** 100 points · **Pass:** ≥ 80
**Lesson:** `seasons/season-07/lessons/07-04-partial-failure.md`

---

## Section A — Multiple Choice (5 points each)

### Q1 — Correct: B

**Why:** The transport's ladder is the *mechanism* — stateless, faithful, each rung reported ("closed cleanly" / "terminated: SIGTERM" / "terminated: SIGKILL"); the supervisor's policy *decides* — when to close, whether to restart (T2: unexpected → SHOULD restart; graceful → honor its reason), how many times (the budget), when to escalate. Both audited; the split is the architecture. **Lesson:** §4.1.

### Q2 — Correct: B

**Why:** The miss-1 tolerance is the DoS-by-impotence guard: a GC pause, a slow tool call, a busy loop — all healthy processes that look briefly dead. The evidence-based decision (miss 2 + the probe's failure) precedes the restart; the bands' tuning is the false-restart/detection curve the lab measures. **Lesson:** §4.2.

### Q3 — Correct: B

**Why:** The restart is "a repair rung, not a resurrection": the fresh process + the durable state + the re-entry through the delivery ladder (07-03). The heap is *deliberately* lost — the system that treats restarts as continuity (heap snapshots, state transfer) couples itself to the crash's timing and makes its tests lie. **Lesson:** §4.3, §4.6.

### Q4 — Correct: B

**Why:** The hazard: [t1 the effect, t2 the record] — the crash in between leaves the retry unable to know; the naive re-delivery re-executes (the double write). The write-ahead: the intent record (pre-execution, the tombstone) + the arbiter (the fleet's independent records — "did the restart execute?") resolve it: the fleet confirms → reconstruct the record, replay; the fleet denies → re-execute is safe. **Lesson:** §4.4.

### Q5 — Correct: B

**Why:** The crash loop is the supervisor's own failure mode: restarting forever is thrashing in a reliability costume — the budget (`max_restarts` per window) exhausts, the specialist is FAILED, the incident *degrades* (06-02's rung: the incident continues without it), and the human's queue receives ONE alarm with the crash history (the count, the intervals, the rungs). **Lesson:** §4.6.

### Q6 — Correct: B

**Why:** The zombie: the beats arrive but the process is gone (a forger sends them). The monitor alone is fooled — nominal on the forged stream; the *probe* (an active question with a short deadline) times out: no process to answer. The detection: the beats' stream is not liveness; the probe's answer is — and the restart restores the real beats. **Lesson:** §4.2, §12.2.

---

## Section B — Short Answer (15 points each)

### Q7 — Reference answer

**Survives (durable by design):** the audit chain (the process's *output* — the durable writes); the board (07-05's distributed state — designed to survive any single process); the terminal table (07-03's effects record — in the project, the chain itself). **Lost (ephemeral, deliberately):** the heap — the in-flight reasoner turns (the consumed script entries: the fresh process re-seeds from the replay point); the fresh dedupe-window entries (the terminal table covers the effectful ones); the subscriptions (T2's "must be re-established" — the restart path's explicit step). **The re-entry:** the in-flight delegations re-enter through 07-03's ladder — the supervisor re-sends, the fresh receiver's terminal table answers (replay or re-execute, per the write-ahead's verdict). **Why the heap's loss is fine:** the heap was never the truth — the chain, the board, and the terminal table are; the system that treats the heap as the truth is the system whose restarts lose the truth.

**Grading guide:** 15 pts — three survivors + two losses (6); the re-entry (4); the heap's never-the-truth argument (5).
**Lesson:** §4.3.

### Q8 — Reference answer

**Why causal, not temporal:** the sleep-based crash test is a flake generator — the OS's jitter races the sleep, and the death lands at a *different causal position* per run (before the write, after it, between it and the record: three different outcomes for one test). The causal triggers — the child's `die()` directive at a scripted step (the death at a fixed causal position), the parent's kill on the Nth fleet call (the death at a fixed effect-count) — put the death at the *exact* window the test targets, every run. **The assertion style:** the causal assertions — what happened, in what link-order (the fleet's count, the chain's records, the recovery's verdict) — never the wall-clock's "when." The test that sleeps asserts a timing; the test that triggers causally asserts a *story*, and the story reproduces.

**Grading guide:** 15 pts — the sleep's jitter-vs-causal-position failure (7); the two trigger forms (4); the causal assertion style (4).
**Lesson:** §4.5, §11 (the third bullet).

### Q9 — Reference answer

**The tombstone:** the intent record is the chain entry appended *before* the effect ("d-42: executing restart_service") — the durable statement that the receiver was *about to act*. Its presence at recovery: the chain holds the proof that the delegation reached the executor and began — the question narrows from "did anything happen?" to "did the effect complete?" **What it enables:** the two-source verdict — the intent (our chain) plus the *arbiter* (the fleet's own records: the effect's independent count) resolve the ambiguity: the fleet confirms → the terminal record is reconstructed (the repair, audited); the fleet denies → the re-execution is safe. **Without it:** the recovery cannot distinguish "the crash preceded everything" (re-execute is safe) from "the crash followed the start of the effect" (re-execute may double) — the ambiguity forces the conservative choice (never re-execute: the lost effect) or the dangerous one (always re-execute: the double write). **Why the fleet:** the arbiter must be *independent* of the actor — the receiver's own state died with its heap; the fleet's records (the two-record doctrine, 04-08/06-05) are the effect's ground truth, written outside the crashed process's reach.

**Grading guide:** 15 pts — the tombstone's content and timing (5); the two-source verdict (5); the independence argument for the fleet (5).
**Lesson:** §4.4, §8.2.

---

## Section C — Code Comprehension (25 points)

### Q10 — Reference answer

**(a) — 10 pts:** The check is on the fleet's records because the receiver's own state *died with the crash* — the heap is gone, and the receiver's post-restart memory cannot answer "did I execute before I died?" The doctrine: the **two-record doctrine** (04-08/06-05) — the effect's independent record (the fleet's own log: the simulator's `wire_records`/`restart_count`) is the ground truth written outside the crashed process's reach. The failure it guards: the *self-reported* answer — the receiver that "remembers" executing (a stale cache, a partially-flushed state) would either suppress a legitimate effect (the phantom terminal) or double-execute (the hazard); the fleet's records have no such ambiguity.

**(b) — 8 pts:** The reconstruction's audit shows the *repair as an event*: the chain gains a visible entry ("d-42: completed (reconstructed)") with the intent's tombstone and the arbiter's confirmation as its context — the merged story tells the reader that the record was rebuilt at recovery, from two sources, at a specific time. A silent patch (the recovery writes the record as if it had always been there) hides exactly the most interesting fact — that a crash occurred and the machinery recovered — and the postmortem's questions ("why does this record's timestamp postdate its delegation's deadline?") become mysteries instead of answers. The distinction matters because the *reconstruction is a claim* (the machinery asserts the effect happened, from evidence) and claims in this academy are audited, not whispered.

**(c) — 7 pts:** The weakness: `len(FLEET_WRITES) > 0` is a global count — with two crashed delegations (d-42 and d-43, both with intent records, both in the crash window), the recovery of d-43 would see d-42's write and conclude "executed" — the *wrong delegation's* evidence answering the question: d-43's re-execution would be suppressed on d-42's proof. The honest fix: the arbiter's query must be *per-delegation* — the fleet's records keyed by the effect's identity (the args' digest, the delegation's correlation: "did the fleet see a restart for *d-43's* arguments?") — the two-record join, not the two-record glance.

**Grading guide:** (a) 10 — the heap's death + the doctrine + the self-report failure. (b) 8 — the repair-as-event vs. the silent patch + the postmortem's questions. (c) 7 — the cross-delegation contamination + the digest-keyed join.
**Lesson:** §4.4, §9.2.
