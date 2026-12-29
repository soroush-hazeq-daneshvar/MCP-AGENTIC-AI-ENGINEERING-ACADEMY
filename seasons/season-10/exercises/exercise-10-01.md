# Season 10 — Exercise 10-01: The Bridge

**Lesson:** `seasons/season-10/lessons/10-01-the-bridge.md`
**Lab:** none (the audit chapter — the exercises are the contract's draft)
**Est. total time:** 3–4 hours · **Stack:** Python 3.12, pydantic v2. Offline. The honest note riding the exercise set: no real events are run — the bridge is built from the tested side.

---

## Exercise 1: The adapter's contract's draft (60 min)

**Statement:** For the four adapters (the connector, the ingestion, the export, the audit), write the contract per the lesson's §4.4: the target's surface (declared), the method's invariants (the S09 forms that must survive), and the fidelity's rung.

**Deliverables:**
1. `contracts.py` — the four `AdapterContract` instances (the adapter_id, the target_surface, the method_invariants tuple, the fidelity_rung).
2. `test_contracts.py` — the contracts' invariants: every surface declared, every invariants tuple non-empty (the method that survives is *named*), every rung in {seeded, recorded, replayed}.

**Assertions:**
- Each contract's invariants cite the S09 forms *specifically* (the "the steady state's capture (the field-by-field form)" — never the "the method").
- The connector's and the export's contracts name the *fetched* sources (the FIS's template; the Sedona vocabulary, the canonical tier).

---

## Exercise 2: The fidelity ladder's audit (60 min)

**Statement:** Take the S09 catalogue's three entries (the baseline drop, the flap, the slow disk) and audit each's rung: the current (the seeded — the S09 form), what the *recorded* version would need (the trace's fields), and what the *replayed* version would name (the target's interface, the execution pending).

**Deliverables:**
1. `ladder.md` — the three entries' table: the rung's current state, the recorded rung's requirements (the trace's data per form: the latency's sequence, the drop's clustering, the heal's timing), the replayed rung's interface (the mapping's target, the hand-off's deferral).
2. The honest labels' draft: each rung's label (the "fixture-recorded" form, the "the mapping, verified; the execution, pending" form).

**Assertions:**
- Each recorded requirement names the *specific* trace form (the 10-03 §4.1's three: the latency, the drop, the heal).
- The wall is *explicit* in the table (the rung-3 row states the deferral — never the crossing's implication).

---

## Exercise 3: The fork's demonstration (75 min)

**Statement:** The acceptance test's anti-case: the adapter that changes the findings — the fork, caught. Build the direct run, the honest adapter, and the *forked* adapter (the "improved" capture), and prove the test catches each.

**Deliverables:**
1. `acceptance.py` — the `SteadyState` (the S09 form), the `disprove` (the field diffs), the `acceptance_test(direct, adapter, contract)` (the lesson's §4.4: the invariants held, the surface named, the label riding).
2. `test_acceptance.py` — the three cases: the honest adapter (the identical findings — the pass), the forked adapter (the "summary" field added — the findings differ — the catch), the unlabeled adapter (the fidelity's rung absent — the catch).

**Assertions:**
- The honest pass: `acceptance_test(...) == True` with all three checks green.
- The fork's catch: the findings' inequality named (the "the adapter forked the method").
- The label's catch: the missing rung named (the "the label is part of the data").

---

## Exercise 4: The wall's defense, written (45 min)

**Statement:** The stakeholder's question (the lesson's §18 Q3): "why doesn't the academy just run the real drills?" — the three-part defense, written from *your* own reasoning.

**Deliverables:**
1. `defense.md` — the three parts: (a) the wall as the feature (the reproducibility is the confidence's source — the k-form's own argument), (b) the target's own warning (the FIS's pre-production recommendation, *quoted* from the fetched page), (c) the hand-off's form (the protocols delivered; the crossing the production's act).

**Assertions:**
- Part (b) quotes the fetched text (the "we strongly recommend" — the frame from the target, never the academy's invention).
- The defense's close names the *first receipts* (the crossing's proof is the production's own record — the bridge's confirmation, never the academy's claim).

---

## Grading

| Exercise | Points | Pass |
|---|---|---|
| 1 (the contracts) | 30 | the specific invariants; the fetched sources cited |
| 2 (the ladder) | 25 | the three trace forms; the wall explicit |
| 3 (the fork) | 30 | both catches (the fork, the label) |
| 4 (the defense) | 15 | the quote; the first receipts' close |

**Total: 100 · Pass ≥ 80.**
