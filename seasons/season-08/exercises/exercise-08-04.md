# Season 08 — Exercise 08-04: The Inconsistent Liar

**Lesson:** `seasons/season-08/lessons/08-04-the-inconsistent-liar.md`
**Lab:** `labs/season-08/lab-08-04-the-inconsistent-liar.ipynb`
**Est. total time:** 4–6 hours · **Stack:** Python 3.12, pydantic v2, pytest. Offline, deterministic — the liar is scripted, honestly noted.

---

## Exercise 1: The model's formalization (60 min)

**Statement:** Build the three fault models as executable response functions and the four shapes as a scripted adversary:

**Deliverables:**
1. `models.py`:
   - The three response functions: `crash_respond(request, state)` (correct-or-⊥), `malicious_respond(request, state)` (the lie as a function of (r, s) — the *consistent* lie), `byzantine_respond(request, state, observer)` (the audience is an input — the per-observer lie).
   - `ScriptedByzantine` — the four shapes (the lesson's §7 class): `two_faced` (the per-observer dict), `forged_ack` (the ACK without the record), `selective_withhold` (the probe answered, the vote withheld), `delayed_poison` (the budget-line arrival) — each a seeded script's method, the honest note in the class's docstring.
2. `test_models.py` — each model's property: the crash model never lies (100 requests, 0 wrong answers); the malicious model's lie is observer-independent (the same wrong answer to all); the Byzantine model's lie is observer-dependent (the two observers, the two answers — the audience axis, demonstrated).

**Assertions:**
- The Byzantine fixture's two observers receive **different** answers to the *same* request — the per-observer script, asserted.
- The delayed poison's arrival: the logical clock's budget (the vote at `deadline − 1`), never the wall-clock's sleep.

---

## Exercise 2: The bound's derivation (75 min)

**Statement:** The lesson's §4.3 sketch, executable: the `honest_majority_exists(n, f)` (the N − f > 2f arithmetic), the tie's demonstration at N=3f, and the minimal board (N=4, f=1) — the one-round vote's failure and the comparison's fix.

**Deliverables:**
1. `bound.py` — the function + the `byzantine_quorum(n, f)` constants (the commit 2f+1, the gather N, the phases 2 — the derivation in the docstring).
2. `test_bound.py` — the three parts:
   - The bound's edges: f=1→N=4, f=2→N=7, f=3→N=10 — each `n_needed − 1` fails, `n_needed` holds.
   - The tie at N=3, f=1: the honest 2's disagreement (the visible conflict) + the liar's split (the one face each way) — the stall demonstrated, the availability's attack.
   - The one-round vote's failure (N=4, f=1, the two-faced shape): the observers' majorities differ — the stall; the comparison (the transcripts) — the exposure, the two faces provable.

**Assertions:**
- The tie's demonstration: the decision's uniqueness **fails** at N=3f (two honest peers decide differently) — the bound's necessity, not the folklore.
- The one-round failure: each observer's local count is self-consistent (no local alarm) — the per-observer lie's defense, demonstrated.
- The bound's numbers are **derived** in the test's comments (the pigeonhole: 2f faces vs. N−f honest), never cited as magic.

---

## Exercise 3: The detection audit (75 min)

**Statement:** The lesson's §4.2 table, executable: Season 07's four mechanisms (the two-record check, the cross-check, the probe, the calibration ledger) against the four shapes — the pass/fail matrix, each cell *explained*.

**Deliverables:**
1. `audit.py` — the four mechanisms (compact implementations, from the S07 anchors) and the four shapes' fixtures.
2. `test_audit.py` — the 4×4 matrix: each (mechanism, shape) cell runs and records the verdict (caught / passed-with-alarm / passed-silently) + the one-line reason.
3. `matrix.md` — the rendered table with the explanations; the summary paragraph: the detection's real coverage (which cells catch, which pass) and the tolerance's necessity (the column that no detection fills).

**Assertions:**
- The two-record check catches the **forged ACK** (the fleet's count denies) but passes the **two-faced** shape (our records are consistent with the face we saw) — the cell pair, demonstrated.
- The probe passes the **selective withholding** (the liveness is not the usefulness — the two signals' disagreement is the *detection*, but the vote stalls without the tolerance) — the cell, explained.
- The calibration ledger's cell: the **eventual** exclusion (the N-incident decay) vs. the present vote's vulnerability — the detection's latency, quantified (the factor's arithmetic over the 4 caught lies).

---

## Exercise 4: The metadata's upgrade, drafted (30 min)

**Statement:** Write the battery's metadata upgrade *before* chapter 05's build (the discipline: the claim's draft, then the earning): the before (S07's `proven: (crash, malicious)`, `inherited: (byzantine,)`) and the after's *conditions* — the four scenarios' pass criteria that must be green before the entry moves.

**Deliverables:**
1. `metadata_draft.md` — the before/after + the four conditions (the two-faced exposure, the forged digest's refusal, the withholding's deadline completion, the delayed vote's record-not-count) + the honest statement of what remains inherited (the unscripted adversary, the shapes beyond the four).

**Assertions:**
- The draft's conditions are *testable* (each names the assertion, not the intention).
- The inherited list remains non-empty (the production's adversary) — the honesty's floor.

---

## Grading

| Exercise | Points | Pass |
|---|---|---|
| 1 (the models) | 30 | the audience axis demonstrated; the honest note riding |
| 2 (the bound) | 30 | the tie's demonstration; the one-round failure |
| 3 (the audit) | 25 | the 16 cells, each explained; the coverage's summary |
| 4 (the draft) | 15 | the testable conditions; the inherited floor |

**Total: 100 · Pass ≥ 80.**
