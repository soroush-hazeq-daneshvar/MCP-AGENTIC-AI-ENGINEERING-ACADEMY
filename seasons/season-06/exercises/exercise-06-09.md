# Season 06 — Exercise 06-09: Agent Evaluation

**Lesson:** `seasons/season-06/lessons/06-09-agent-evaluation.md`
**Lab:** `labs/season-06/lab-06-09-agent-evaluation.ipynb`
**Est. total time:** 5–7 hours · **Stack:** Python 3.12, pydantic v2, pytest; the scripted team. Offline.

---

## Exercise 1: The scenario suite, L1/L2/L3 (90 min)

**Statement:** Author the suite core: three scenarios, one per level — L1: the single-host read-only diagnosis (payment-service on host-7, no write); L2: the conflict scenario (two agents' evidence disagrees on the cause; the protocol must resolve it); L3: the cross-service incident (payments + cache, one approved write, one escalation path). Each scenario: the typed fleet seed, the goal, the `GroundTruth` (true cause, expected evidence tools, the checkable fleet state, rubric notes), and the `ShapeExpectation` (max iterations/delegations/replans/conflicts). Run the scripted team against all three and assert the suite's fixtures fail when they should (inject a deliberate regression — a broken weight table — and watch the L2 fail).

**Expected deliverable:** `src/scenarios.py` + `tests/test_suite.py`.

**Acceptance criteria:**
- All three scenarios pass on the healthy team; the injected regression fails exactly the L2 (the suite's sensitivity, demonstrated).
- The ground truth's checks are code: the cause match, the evidence-tool subset, the fleet-state assertion — no model judge anywhere.

**Hints:**
- The fleet-state check is the strongest grader you own: the simulator's own state after the run, asserted directly.
- Keep `rubric_notes` small and explicit — the genuinely-open fields only.

**Estimated time:** 90 minutes.

---

## Exercise 2: The four families, folded from records (90 min)

**Statement:** Implement the harness folds: **task** (`resolved`, `cause_correct`, `evidence_sufficient`, `remediation_correct`, `false_positive_writes`), **trajectory** (iterations, delegations, replans, conflicts, escalations — from the chain), **cost** (tokens per role, wall-clock, the variance tree, `aggregate_rate_events`), **seam** (`handoff_loss` from the receipt diffs, retrieval precision@k, calibration factors, correlation flags). Run the suite and produce the `RunReport`: families × scenarios, the per-level breakdown. Assert the report's values against the known scripted outcomes (the fixtures' expected numbers).

**Expected deliverable:** `src/harness.py` + `tests/test_folds.py`.

**Acceptance criteria:**
- Every metric computes from the **records** (the chain, the ledgers, the receipts) — the harness imports no runtime internals.
- The report is a typed artifact, serializable, and its numbers match the fixtures.

**Hints:**
- The discipline that pays: an eval coupled to records survives refactors; an eval coupled to internals rots with the next rename.

**Estimated time:** 90 minutes.

---

## Exercise 3: `pass^k` and the scripted flake (60 min)

**Statement:** Implement the reliability mode: the seeded variation (script shuffles, scheduler tie orders, small fleet perturbations — the harness's variation table, versioned) and the all-k gate. Then script the flake: a seeded L3 variant where one tie-order sends the log reader early, the conflict detector fires on partial evidence, and the run resolves past `expected_shape` — 2-of-3 seeds. Assert `pass^3` is False for that scenario (the best-run number is marketing), and the report's trajectory family names the flake's cause.

**Expected deliverable:** `tests/test_passk.py`.

**Acceptance criteria:**
- The flake is found in the lab: `pass^3` False, the failing seed's trajectory diffed against the passing ones.
- The variation is manufactured deterministically: `(scenario, seed)` replays exactly.

**Hints:**
- τ-bench's lesson (verified in the lesson): reliability is a distribution; report the all-k rate — the pager's number, not the demo's.

**Estimated time:** 60 minutes.

---

## Exercise 4: The two-gate CI story (60 min)

**Statement:** Build the gates as they run in CI: the **battery** first (the controls: any scripted attack's refusal missing → red), the **eval** second (the work: any family regression vs. the checked-in baseline → HOLD; cost/shape drift only → TUNE; clean → SHIP). Script three PRs: (a) a coordination change that breaks a control (battery red — never reaches the eval); (b) a well-intentioned change that adds a verification delegation everywhere (battery green, task green, cost +19% → TUNE); (c) a weight-table fix for the L2 flake (battery green, task recovers, trajectory within shape → SHIP). Assert each PR's verdict and the report delta that justifies it.

**Expected deliverable:** `tests/test_gates.py` + the CI script (`make test`, `make eval`).

**Acceptance criteria:**
- The order is enforced: a battery failure never produces an eval verdict.
- Each verdict's report delta names the scenarios and the family that moved.

**Hints:**
- The baseline report is checked in and diffable — the delta is the review's first read, not a re-measurement.

**Estimated time:** 60 minutes.

---

## Exercise 5: The seam regression the task metrics missed (45 min)

**Statement:** Script the hidden regression: a handoff-brief refactor drops the `open_questions` field. The incidents still resolve (task family: green — the scenarios happen not to need the re-asks), but the receipts count the questions the successors had to re-derive: `handoff_loss` ticks up across the L2s. Assert: the task family alone would have shipped this; the seam family catches it. Write the postmortem exercise: which family owned the catch, and why the endpoint grader was structurally blind to it.

**Expected deliverable:** `tests/test_seam_catch.py` + `docs/seam-postmortem.md`.

**Acceptance criteria:**
- The demonstration is clean: task green, seam red, the specific field named in the diff.
- The postmortem states the lesson: **the seams are where multi-agent regressions live** — the endpoint cannot see them.

**Hints:**
- The 06-03 receipt diff is the detector; this exercise is its payoff — the reason the receipt exists at all.

**Estimated time:** 45 minutes.

---

## Exercise 6 (stretch): The baseline report and the cost regression (45 min)

**Statement:** Produce the season's first baseline report (the suite, k=3, the families, the verdict) and check it in. Then script the deliberate cost regression (the extra delegation from Exercise 4b) and generate the delta report: `cost_drift_pct`, the per-role token table, the trajectory's delegation count. Assert the TUNE verdict and write the PR description a real engineer would write from the delta (what changed, what it cost, whether it's worth it — the numbers doing the arguing).

**Expected deliverable:** `baseline.json` (checked in) + `tests/test_baseline.py`.

**Acceptance criteria:**
- The delta report is computed, not re-measured for the families that did not change.
- The PR description cites the numbers; no vibes.

**Hints:**
- The baseline regenerates on demand (`make baseline`) and diffs by design — the eval's workflow, established.

**Estimated time:** 45 minutes.
