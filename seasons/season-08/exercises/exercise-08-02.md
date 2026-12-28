# Season 08 — Exercise 08-02: Latency Budgets

**Lesson:** `seasons/season-08/lessons/08-02-latency-budgets.md`
**Lab:** `labs/season-08/lab-08-02-latency-budgets.ipynb`
**Est. total time:** 5–6 hours · **Stack:** Python 3.12, pydantic v2, pytest. Offline, deterministic — the logical clock, never the sleep.

---

## Exercise 1: The budget's build (90 min)

**Statement:** Build the chapter's core: the `LatencyMatrix` (the three regions, the seeded jitter profiles, the invariant checks), the `DeadlineSpec` (the derivation retained), and the `Budget` validator — the misbudget dying named at build.

**Deliverables:**
1. `budget.py` — the models:
   - `RegionPair(a, b, median_ms, p99_ms, jitter_profile)` — the invariants: `median_ms <= p99_ms`; the intra-region pair's p99 < every inter-region median (the tiering's sanity).
   - `DeadlineSpec(path, deadline_ms, work_ms, pair, retry_headroom_ms)` with `required(matrix)` — the four-term derivation.
   - `Budget(matrix, deadlines)` with the `model_validator` — every deadline ≥ its arithmetic, the refusal's message with the terms.
2. `test_budget.py` — the three refusal scenarios (the deadline below the arithmetic; the band tighter than the RTT; the probe at the median), each asserted to die with the named reason; the healthy budget's pass.

**Assertions:**
- The refusal's message contains: the path, the configured number, the derived number, and the four terms — the operator's teaching in one `ValueError`.
- The flat matrix (all pairs equal) is **refused** unless declared as the single-region fixture (the honest exception, named).
- The tests run in < 1s, no sleeps — the derivations are the arithmetic's, checked at import.

---

## Exercise 2: The logical clock (75 min)

**Statement:** Build the `BudgetedTransport` (the lesson's §4.5): the seeded latency draws (per profile: the median + the tail's draw), the logical clock's ledger (the elapsed budget per call), and the **no-sleep guarantee** — the wall-clock never enters.

**Deliverables:**
1. `clock.py` — the transport: `draw(src, dst) -> latency_ms` (the seeded profile's draw, deterministic per (seed, call-index)), `logical_clock_ms` (the ledger's total), `ledger` (the append-only entries).
2. `test_clock.py` — the determinism: two transports, the same seeds, the same draws (the ledgers identical); the different seeds' divergence (the profiles' difference, quantified).

**Assertions:**
- The k=3 reproduction: three transports, the same seed → the ledgers byte-identical (the reproducibility gate's form, applied to the clock).
- The fat-tail profile's draws: the p99's share of the draws is ~1% (the tail's rarity, the seeded form) — and the ledger's p999 is the profile's (the distribution's honesty).
- **`time.sleep` appears nowhere in the module or the tests** — the grep's assertion (the discipline, machine-checked).

---

## Exercise 3: The bands' re-tune (75 min)

**Statement:** Re-tune the Season 07 monitor (`Monitor(interval=1.0, slow_misses=2, probe_deadline=2.0)`) into the `TieredMonitor`: the local row's multiples (the intra-region), the cross row's (the inter-region), the detection bound *reported*.

**Deliverables:**
1. `tiered.py` — the `TieredMonitor(local_row, cross_row)`: the interval = 3× the local median; the probe's deadline = 2× the cross p99; `detection_bound_ms()` — the honest number (2 × interval + probe_deadline).
2. `test_tiered.py` — the p99 pager storm's re-run (the lesson's §10 scenario 2, the logical form): the tail's draws (the seeded fat-tail) under the S07 bands (the false restarts, counted) vs. the re-tuned bands (the false restarts: 0) — the A/B, your own numbers.

**Assertions:**
- The S07 bands under the fat-tail: **≥ 3 false restarts** in the 100-draw run (the storm, reproduced).
- The re-tuned bands: **0 false restarts**, the detection bound honestly slower (the ~1s cross bound, stated in the test's output).
- The tiering's trade is *stated* in the module's docstring: the local sharp, the global honest — the numbers, not the adjectives.

---

## Exercise 4: The re-measurement's drill (45 min)

**Statement:** The decay map's first entry: the matrix's quarterly re-measurement. Simulate the drift (the p99 rises from 240 to 320 — the carrier's change), and walk the loop: the re-measurement (the new matrix), the re-derivation (the three deadlines' flags), the config's version bump, and the chain's entry (the 07-10 PR form, applied to the budget).

**Deliverables:**
1. `remeasure.py` — the drift's detection (the old matrix vs. the new: the flagged deadlines whose allowance term is now under-derived), the re-derivation (the new `required()` values), the change's record (the version, the knob, the evidence: the two matrices' digests).
2. The one-paragraph postmortem: what the un-caught drift would have cost (the pager storm's arithmetic).

**Assertions:**
- The drift flags **exactly the paths** whose pair's p99 changed (the inter-region ones; the intra unflagged).
- The change's record carries: the old matrix's digest, the new's, the approver's field — the PR's form, budget edition.
- The rollback is one config line (the old matrix's digest, re-pinned) — stated in the record.

---

## Grading

| Exercise | Points | Pass |
|---|---|---|
| 1 (the budget) | 30 | the refusals named with the terms; the flat-matrix exception |
| 2 (the clock) | 25 | the k=3 ledgers; the no-sleep grep's pass |
| 3 (the bands) | 25 | the A/B's numbers; the bound honestly reported |
| 4 (the drill) | 20 | the flagged paths; the record's form |

**Total: 100 · Pass ≥ 80.**
