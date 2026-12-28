# Season 07 — Exercise 07-04: Partial Failure

**Lesson:** `seasons/season-07/lessons/07-04-partial-failure.md`
**Lab:** `labs/season-07/lab-07-04-partial-failure.ipynb`
**Est. total time:** 5–7 hours · **Stack:** Python 3.12, asyncio, subprocess, signal; the 07-02/03 machinery. Offline, deterministic.

---

## Exercise 1: The monitor and the bands' curve (75 min)

**Statement:** Build the `Monitor` (the lesson's §9.1) and prove the bands: a healthy process (beats on time — nominal, silence); a GC pause (one missed beat — SLOW, a note, no action); a busy process (two missed beats, the probe *answers* — back to nominal, the miss explained in the log); a stuck process (two misses, the probe times out — SUSPECT, the restart decision fired). Then the curve: sweep the bands (interval × tolerance × probe deadline) against a fixture workload with seeded pauses, and chart the detection latency vs. the false-restart rate — the trade the lesson's §13 promises.

**Expected deliverable:** `src/monitor.py` + `tests/test_monitor.py` + `docs/bands-curve.md` (the sweep's table).

**Acceptance criteria:**
- The four cases' transitions are each in the monitor's log (the evidence trail).
- The probe's answer distinguishes busy from stuck — and the case's record says which.
- The sweep's table has at least 4 band settings × the two metrics.

**Estimated time:** 75 minutes.

---

## Exercise 2: The lifecycle ladder, rung by rung (60 min)

**Statement:** Drive the ladder on a real subprocess: a well-behaved child (the close → EOF → "closed cleanly"); a stubborn child (ignores EOF, the grace passes → SIGTERM → "terminated: SIGTERM"); a pathological child (traps SIGTERM too → SIGKILL → "terminated: SIGKILL"). Each rung's report is asserted, and the *audit* records the rung (the supervisor's policy decides; the transport reports — the split kept).

**Expected deliverable:** `tests/test_ladder.py` (three children, three rungs).

**Acceptance criteria:**
- Each child's exit path reports its rung exactly.
- The stubborn child's SIGTERM is *reported* (the mechanism) and *decided* (the policy's grace timeout) — the two components' separation asserted.

**Hints:**
- The stubborn child traps SIGTERM with a handler that sleeps; the pathological one traps both (SIGKILL cannot be trapped — the ladder's last resort is honest).

**Estimated time:** 60 minutes.

---

## Exercise 3: The restart inventory, lived (75 min)

**Statement:** The crash-and-restart, end to end, with the inventory asserted: a specialist child with durable state (its chain file, its terminal table) and ephemeral state (its reasoner's consumed script entries). Kill it (the scripted death), restart it, and assert: the chain survived (the file, verified); the terminal table survived (the effects' records — the re-delivered delegation replays); the *subscriptions* re-established (the T2 step, logged); the consumed script re-seeded from the replay point (the fresh process continues the *causal* position — the determinism contract at the restart). Then the degradation: what the fresh process *doesn't* have (the heap — the in-flight turns), and why the incident continues anyway (the re-entry through the ladder).

**Expected deliverable:** `tests/test_restart.py` + `docs/restart-inventory.md` (the survived/lost/re-entered table).

**Acceptance criteria:**
- The durable survived (the chain verifies post-restart; the replay answers).
- The re-entry's verdict is in the recovery's audit (replay or re-execute — the arbiter's answer).
- The inventory's document names the heap's loss as *fine by design* (the truth was never there).

**Estimated time:** 75 minutes.

---

## Exercise 4: The crash window with the write-ahead — the three points, asserted (75 min)

**Statement:** The lesson's §9.2 fixture, wired to a real process: a specialist executing a fleet write with the write-ahead discipline (the intent record → the effect → the result record), killed at each of the three causal points (before the intent; between intent and effect; between effect and result — the hazard). The recovery (the fresh process, the re-delivery) consults the chain and the arbiter, and the verdicts are asserted: fresh / re-execute / reconstruct-and-replay. The fleet's count across all three: 1 (the hazard closed).

**Expected deliverable:** `tests/test_write_ahead.py`.

**Acceptance criteria:**
- The three crash points' verdicts match (fresh, re-execute, replay).
- The hazard point's recovery shows the *reconstruction* as an audited event (the intent + the arbiter's confirmation = the terminal record rebuilt — visible, not patched).
- The count: 1 in every case.

**Hints:**
- The kill at the causal point: the parent kills on the fleet-call count (the Nth call triggers SIGKILL) — never a sleep.
- The arbiter is the simulator's own records (the independent count — 07-03's doctrine, one level up).

**Estimated time:** 75 minutes.

---

## Exercise 5: The crash loop and the budget (45 min)

**Statement:** A corrupted child that dies on start (the script's first line is `exit(1)`), supervised: assert the budget's exhaustion (the `max_restarts` per window), the escalation's *history* (the count, the intervals, the rungs — one alarm with the whole story), and the degradation (the incident continues without the specialist — the rung 06-02 established, now under process supervision). Then the honest inversion: a *slow-to-start* child (a legitimate 2-second boot) under a too-tight budget — the budget fires *before* the boot completes (the mis-tuned supervisor killing healthy children) — and the fix (the budget's window arithmetic accounts for the boot time).

**Expected deliverable:** `tests/test_crash_loop.py`.

**Acceptance criteria:**
- The crash loop: the budget exhausts, ONE alarm, the incident degrades honestly.
- The mis-tuned case is demonstrated (the false restart) and the arithmetic fix stated (the window ≥ boot + margin).

**Estimated time:** 45 minutes.

---

## Exercise 6 (stretch): The zombie attack (60 min)

**Statement:** The forged heartbeats: a fixture where the beats arrive *but the process is gone* (a forger sends the beats on its behalf). The monitor alone is fooled (nominal — the beats are nominal); the *probe* is not (the active ask times out — no process to answer). Assert the detection: the beats' stream is not liveness; the probe's answer is. Then the escalation: the probe fails → the ladder → the restart → the fresh process's *real* beats (the recovery restores the truth). The battery's zombie scenario, met early, understood at the mechanism level.

**Expected deliverable:** `tests/test_zombie.py`.

**Acceptance criteria:**
- The monitor's log shows the deception (nominal on the forged beats) and the probe's correction (SUSPECT on the failed probe).
- The restart's records name the recovery (the fresh process, the real beats — the story told).

**Estimated time:** 60 minutes.
