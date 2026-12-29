# Season 09 — Exercise 09-05: The Adversary's Economics

**Lesson:** `seasons/season-09/lessons/09-05-the-adversarys-economics.md`
**Lab:** `labs/season-09/lab-09-05-adversary-economics.ipynb`
**Est. total time:** 4–6 hours · **Stack:** Python 3.12, pydantic v2, pytest. Offline, deterministic. The honest note: the adversary is our own process, scripted with a budget — the search finds the shapes, never the wall-clock's improvisation.

---

## Exercise 1: The adversary's build (90 min)

**Statement:** The `BudgetedAdversary`: the cost-directed search (the affordable paths, the seeded benefit/cost ranking), the execution (the edges' walk, the defenses fired in sequence), and the k-form's reproduction.

**Deliverables:**
1. `adversary.py` — the search (`choose_path`: the affordable set, the ranking with the seeded tiebreak, the `None` for the over-budget), the execution (`_fire` per the edge's class — the lie's, the injection's, the vote's scripted fixtures through the fleet's normal interfaces), the attempts' log.
2. `test_adversary.py` — the three scenarios' walks (the lie's path — blocked at the cross-check; the channel's injection — blocked at the digest; the vote's two faces — exposed by the comparison): the observed costs per edge, the blocked outcomes, the k=3 identical attempts.

**Assertions:**
- The ranking is the *seeded arithmetic* (the benefit/cost, the tiebreak's `Random(seed)`) — never the author's favorite path.
- The walk's defenses are the *real machinery* (the fleet's pricing, the digests, the comparison — exercised through the interfaces).
- The k-form: the same seed → the identical attempts (the reproducible attack is the auditable attack).

---

## Exercise 2: The refusal's proof (45 min)

**Statement:** The over-budget refusal — the security statement in CI: the goal whose every path exceeds the budget (the audit-forgery: the cheapest 9.2 vs. the budget 5.0), the refusal's record, the assertion.

**Deliverables:**
1. `test_refusal.py` — the four-part variant: the attempt (the search itself — no affordable path), the control (the ledger's arithmetic: the cheapest > the budget), the records (the refusal's entry with the numbers), the survival (the fleet untouched — the refusal's form).

**Assertions:**
- The refusal's reason carries *both* numbers (the cheapest path's cost and the budget's).
- The refusal is the CI's own assertion (the economics' security statement, machine-checked).

---

## Exercise 3: The discovery's protocol (60 min)

**Statement:** The search's finds → the maintenance's feed: the under-priced edge (the retry's marginal cost — the observed 3.0 vs. the estimated 4.2) and the unknown path (the elevation's injection — the gap) — the ledger's re-valuation and the extension's walk.

**Deliverables:**
1. `test_discovery.py` — the two finds:
   - **The under-priced edge:** the observed cost recorded, the ledger's re-valuation (the edge's new price with the rationale — the marginal-cost lesson), the re-run's confirmation (the new estimate holds).
   - **The unknown path:** the elevation's injection (the typed `input_required` carrying the forged payload's shape — the affordable path to the gate's edge), the four-part assertions (the gate's consent check blocks; the payload's digest recorded; the elevation never granted), the proven list's gated growth.

**Assertions:**
- The re-valuation's rationale names the *marginal* form (the retry's cheapness — the first-attempt's price was the estimate; the retry's is the adversary's real arithmetic).
- The unknown path's discovery is followed by the *fix's question* (should the defense raise the retry's cost? — the rate limit's edge, the ledger's update) — the find feeds the defense, not just the model.

---

## Exercise 4: The two-runbook's split (30 min)

**Statement:** The shared machinery, the separated intents: the drills' branch vs. the red team's branch — the same harness, the different assertions (the steady state vs. the path's walk), honestly stated.

**Deliverables:**
1. `split.md` — the two branches' comparison: the intent (the confidence vs. the audit of the confidence), the assertion's form (the steady state's fields vs. the path's observed costs), the metadata's scope (the drills' catalogue vs. the red team's shapes) — the honest split, written.
2. The boundary's test: the red team's module is the *test-only* path (the import graph — the runtime never imports the adversary), asserted.

**Assertions:**
- The comparison names the *assertion's* difference precisely (not the mood's).
- The import-graph check passes (the adversary's module is the test's, never the fleet's).

---

## Grading

| Exercise | Points | Pass |
|---|---|---|
| 1 (the adversary) | 35 | the seeded ranking; the real defenses; the k=3 |
| 2 (the refusal) | 25 | both numbers; the CI's assertion |
| 3 (the discovery) | 25 | the marginal rationale; the fix's question |
| 4 (the split) | 15 | the assertion's difference; the import graph |

**Total: 100 · Pass ≥ 80.**
