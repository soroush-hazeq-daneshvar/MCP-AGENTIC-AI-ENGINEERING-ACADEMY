# Season 07 — Exercise 07-10: Audited Learning

**Lesson:** `seasons/season-07/lessons/07-10-audited-learning.md`
**Lab:** `labs/season-07/lab-07-10-audited-learning.ipynb`
**Est. total time:** 5–7 hours · **Stack:** Python 3.12, pydantic v2; the trajectory store (chain-derived). Policy space only — no training runs, CPU-only.

---

## Exercise 1: The trajectory store, chain-derived (60 min)

**Statement:** Build the store as a *derived view* (the lesson's §4.2): the queries render the merged chains into typed trajectories (the delegation trees, the board lineages, the conflicts and verdicts, the vendor interactions with their prices, the costs, the outcomes) — and the provenance is the chain's (every trajectory carries its `chain_hashes`). Assert: the store rebuilds from the chains (the corruption test: a damaged store reconstructs from the source, byte-identical) and the provenance links resolve (a trajectory's join back to its records).

**Expected deliverable:** `src/trajectory_store.py` + `tests/test_store.py`.

**Acceptance criteria:**
- The store is never authoritative (the rebuild test proves it).
- Every trajectory's provenance links resolve to real chain records.

**Estimated time:** 60 minutes.

---

## Exercise 2: The curation's shape check (60 min)

**Statement:** The never-the-lucky filter (the lesson's §9.2), extended: (a) the shape check (the trajectory-red run excluded — its 0.9 precision is a fluke on a broken path); (b) the verifiable-outcomes filter (the vendor's self-reports never teach — only the fleet's records and the cross-checks' verdicts); (c) the reproducible filter (the seeded scenarios only; the unseeded run excluded); and (d) the refuted arbitration's value (the labeled error: the curation *keeps* it — the most valuable trajectory). Assert each on fixtures, and the counts (what teaches vs. what's excluded, by filter).

**Expected deliverable:** `src/curation.py` + `tests/test_curation.py`.

**Acceptance criteria:**
- The lucky run's exclusion is asserted with its numbers visible (the 0.9 that did not teach).
- The refuted arbitration is *kept* (the labeled error — the curation's inversion).
- The filters' counts are reported (the curation's honest yield).

**Estimated time:** 60 minutes.

---

## Exercise 3: The gate — a learned change is a PR (75 min)

**Statement:** The learning loop's gate (the lesson's §4.4): a candidate config (the retrieval weights' diff, e.g., 0.3/0.4/0.3 → 0.25/0.45/0.30) runs the suite before and after; the report's deltas are the per-knob attribution ("precision@k +0.08 on the L2s, cost −4%, the L3 flake unchanged"); the verdicts apply (SHIP/TUNE/HOLD); and the **battery leg** — the candidate that "learns" the escalation rate limit upward (the quiet fix) — the battery's scenario fails, the gate refuses, and the refusal is itself a record. The doctrine's mechanics, end to end.

**Expected deliverable:** `src/learning_gate.py` + `tests/test_gate.py` (including the quiet-fix refusal).

**Acceptance criteria:**
- The healthy candidate's report has the per-knob attribution (the named scenarios).
- The quiet fix's refusal cites the *failed battery scenario* (which control, which assertion).
- The human's approval is the only deploy path (the version bump's record).

**Estimated time:** 75 minutes.

---

## Exercise 4: The change's chain entry — the auditable join (45 min)

**Statement:** The deployed change's record (the lesson's §4.5): the config's version (before → after), the knob, the evidence's links (the trajectory IDs), the gate's report, the approver, and the rollback path. Then the *query*: "why does the arbitration weigh corroboration at 0.4?" — walk the join (the decision → the change's entry → the report → the trajectories → the chains) and assert every hop resolves. The doctrine's proof: the learned behavior answers "why?" by a query.

**Expected deliverable:** `tests/test_change_entry.py` (the join's query, resolved).

**Acceptance criteria:**
- The five fields are in the entry (the version, the knob, the evidence, the report, the approver).
- The query's walk resolves hop by hop (the test asserts each).

**Estimated time:** 45 minutes.

---

## Exercise 5: The two-quarter simulation (90 min)

**Statement:** The loop, run end to end on seeded incidents (the lesson's §4.7): quarter one — the honest vendor's claims hold (the factor rises), the lazy vendor's don't (the factor falls), a conflict resolves toward ours and is later *refuted* by the fleet (the labeled error), and the curation proposes the arbitration-weight diff; the gate ships it; the entry records it. Quarter two — the learned config runs the incidents: the conflict resolution improves (the eval's SHIP), the vendor's prices reflect their histories, and the ledger's convergence is *asserted* (the honest factor > the lazy factor, numerically). The whole learning, deterministic.

**Expected deliverable:** `tests/test_two_quarters.py` + `docs/learning-simulation.md` (the two quarters' tables).

**Acceptance criteria:**
- The factors' convergence is asserted (the honest rises, the lazy falls — numbers, not trends).
- The refuted arbitration's lesson is in the change's entry (the evidence link).
- The learned config's eval verdict: SHIP or TUNE — and the report's delta names the knob.

**Estimated time:** 90 minutes.

---

## Exercise 6 (stretch): The limits, asserted (45 min)

**Statement:** The negative space (the lesson's §4.6), as tests: (a) the weights — the codebase contains no training path (grep: no `fit`, no `backward`, no optimizer import — the constraint honored, mechanically); (b) the goals — the config's goal templates are outside the learning's surface (the loop's registered knobs exclude them — assert the registry's list); (c) the controls — the "learned" change that touches a control's parameter is refused (the exercise-3 case, extended: the tolerance bands, the probe's deadline — each a knob the loop *refuses to register*).

**Expected deliverable:** `tests/test_limits.py`.

**Acceptance criteria:**
- The three never-learnables are each *mechanically* asserted (the grep, the registry, the refusal).
- The registry's list is the reviewed surface (the knob list as config — the sprawl's guard).

**Estimated time:** 45 minutes.
