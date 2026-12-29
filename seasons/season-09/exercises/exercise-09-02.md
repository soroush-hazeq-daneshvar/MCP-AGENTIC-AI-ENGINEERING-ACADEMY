# Season 09 — Exercise 09-02: The Drill Harness

**Lesson:** `seasons/season-09/lessons/09-02-the-drill-harness.md`
**Lab:** `labs/season-09/lab-09-02-drill-harness.ipynb`
**Est. total time:** 5–6 hours · **Stack:** Python 3.12, pydantic v2, pytest. Offline, deterministic — the logical clock, never the sleep. The honest note: the harness is the *test-only* module (never in the runtime).

---

## Exercise 1: The harness's build (90 min)

**Statement:** Build the four wrappers + the steady state's capture + the disproof's comparison — the harness's core, per the lesson's §4.1/4.2.

**Deliverables:**
1. `harness.py` — the `LossyLink` (the seeded drops, the counter), the `AsymmetricPartition` (the direction's control, the refused log), the `LatencyInflation` (the clock's multiplier within the window), the `ClockSkew` (the windows' bound); the `capture_steady_state(run)`, the `disprove(control, experimental)` (the field diff, the findings named).
2. `test_harness.py` — the lossy link's drill (the control + the experimental on *fresh* fleets): the findings empty (the pass), the receipt's counters (the drops, the retries), the k=3 reproduction (the seeded identical).

**Assertions:**
- The fresh-instance discipline: the control and the experimental on *separate* fleet instances (the shared state's contamination is the anti-pattern).
- The disproof's findings are the *field diffs* ("false_timeout_rate: 0.0 -> 0.03") — never the narrative.
- The k=3: the same seed → the identical findings *and* the identical receipts.

---

## Exercise 2: The tripwires' calibration (75 min)

**Statement:** The two bounds — the degradation's (the inject's cost within the declared budget + 20%) and the cascade's (the failures outside the inject's class) — and the honest firing's record.

**Deliverables:**
1. `tripwires.py` — the `Tripwire` (the lesson's §9 code extended): the `check(control_cost, experimental_cost, failures)` with both bounds, the `fired` log.
2. `test_tripwires.py` — the two scenarios:
   - **The degradation's bound:** the flap's drill with the *under-declared* bound (the calibration's bug injected): the tripwire fires, the abort's record (the finding named: the calibration, not the fleet).
   - **The cascade's check:** the lossy link whose inject somehow causes the *merge's* failure (the cross-class cascade, injected): the abort, the record.

**Assertions:**
- The firing is *recorded* (the tripwire's log + the report's field) — never the silent overrun.
- The cascade's check distinguishes the classes (the latency's failures are within the slow-disk's class; the merge's are not).

---

## Exercise 3: The receipt's live audit (60 min)

**Statement:** The receipt vs. the budget's line: the lossy link at 1% — the harness's receipt compared against the 08-02 headroom's derivation (the exercise 09-01 #3's hand receipt, now automated).

**Deliverables:**
1. `receipt_audit.py` — the receipt's aggregation (the drops, the retries, the dedupe's hits, the overhead) + the budget's line (the headroom's term × the expected rate) + the comparison's verdict.
2. `test_receipt.py` — the drill's run: the receipt within the ±20% of the hand's derivation (the budget's live audit — the agreement asserted).

**Assertions:**
- The receipt's overhead is the *ledger's* sum (the logical clock's accounting) — never the wall-clock's.
- The agreement's assertion (the receipt vs. the budget) is the drill's own pass condition — the weather's cost, priced and confirmed.

---

## Exercise 4: The harness's own discipline (45 min)

**Statement:** The harness's three honesties, machine-checked: the test-only boundary (the runtime's import check), the two-run capture (the control measured, never assumed), the k-form (the seeded reproduction).

**Deliverables:**
1. `test_discipline.py` — the three:
   - **The boundary:** the fleet's runtime modules do not import the harness (the import-graph check — the test-only constraint).
   - **The two-run capture:** the control's capture is the *measured* run (the forged steady state's variant: the control skipped, the findings asserted — the anti-pattern, caught by the test's form).
   - **The k-form:** the wall-clock's leak injected (an unseeded draw), the digests' disagreement, the fix (the namespaced seed), the re-proof.

**Assertions:**
- The import-graph check passes (the runtime never imports the weather's control).
- The k-form's injected bug is *caught* (the disagreement) and *fixed* (the re-run's identity) — the determinism's discipline, at the harness's own level.

---

## Grading

| Exercise | Points | Pass |
|---|---|---|
| 1 (the harness) | 30 | the fresh instances; the field diffs; the k=3 |
| 2 (the tripwires) | 25 | both bounds; the firing recorded |
| 3 (the receipt) | 25 | the ledger's sum; the budget's agreement |
| 4 (the discipline) | 20 | the import graph; the injected leak caught |

**Total: 100 · Pass ≥ 80.**
