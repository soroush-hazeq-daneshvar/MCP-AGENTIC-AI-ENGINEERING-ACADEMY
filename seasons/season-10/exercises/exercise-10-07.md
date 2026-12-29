# Season 10 — Exercise 10-07: The Integrity's Proof

**Lesson:** `seasons/season-10/lessons/10-07-the-integritys-proof.md`
**Lab:** `labs/season-10/lab-10-07-integritys-proof.ipynb`
**Est. total time:** 4–5 hours · **Stack:** Python 3.12, pydantic v2, pytest. Offline, deterministic. The honest note: the proof is the reproducible procedure (the published walk, the re-run's identity — the assertion never substitutes).

---

## Exercise 1: The walk's renderer (75 min)

**Statement:** The verification's document: the steps (the recomputed hashes, the expected prevs), the result's statement — and the *tamper's demonstration* (the deliberately broken fixture: the named break, the proof's own persuasion).

**Deliverables:**
1. `walk.py` — the `render_walk(chain)` (the steps, the values, the result — the published procedure's form); the negative case's demo (the broken chain: the break's index named).
2. `test_walk.py` — the clean chain's walk (the green result), the tampered chain's walk (the break at the successor's link — the named index, the expected vs. the found).

**Assertions:**
- The clean walk's result: "every link holds" (the full statement, never the bare boolean).
- The tamper's demonstration *shows* the walk's power (the negative case's own argument: the procedure that catches is the procedure whose clean result stands).

---

## Exercise 2: The notarization's forms (60 min)

**Statement:** The three rungs (the trusted timestamp, the witness's hash, the published pin) — the *used* form declared with its limits, and the upgrade's path named.

**Deliverables:**
1. `notarize.py` — the three rungs' models (the receipt's structure, the witness's record, the published pin); the `declare_rung(used)` (the declaration's field: the form, the limits, the upgrade's path).
2. `test_notarize.py` — the *implied* rung's anti-case (the published pin presented as the "notarized" — caught: the rung's honesty), the honest declaration's form (the self-anchored pin's limits stated: the consistency, not the independent attestation).

**Assertions:**
- The rung's declaration includes the *limits* (the self-anchored proves the internal consistency — the "when's" independent proof requires the higher rung).
- The implied rung's catch fires (the "notarized" claim for the published pin — the honesty's breach).

---

## Exercise 3: The expert's re-run (45 min)

**Statement:** The proof's own k-form: the fixture expert's re-run (the walk re-executed, the chronology re-derived) — the identical result, the proof's proof.

**Deliverables:**
1. `test_rerun.py` — the re-run's three: the walk's identity (the same result), the chronology's reproduction (the same rendering), the re-run's *receipt* (the expert's own record — the proof's proof).

**Assertions:**
- The re-run's receipt is *kept* (the expert's record — the second run's own evidence).
- The reproducibility is the *bounded* work (the cited records, the published code — the invitation's own form).

---

## Grading

| Exercise | Points | Pass |
|---|---|---|
| 1 (the walk) | 35 | the full statements; the negative case's argument |
| 2 (the notarization) | 35 | the limits stated; the implied rung's catch |
| 3 (the re-run) | 30 | the identity; the receipt kept |

**Total: 100 · Pass ≥ 80.**
