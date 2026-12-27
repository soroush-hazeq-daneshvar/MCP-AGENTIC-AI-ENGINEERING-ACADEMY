# Season 06 — Exercise 06-06: The Planning Layer

**Lesson:** `seasons/season-06/lessons/06-06-the-planning-layer-hierarchical-decomposition.md`
**Lab:** `labs/season-06/lab-06-06-hierarchical-decomposition.ipynb`
**Est. total time:** 5–7 hours · **Stack:** Python 3.12, asyncio, pydantic v2, pytest, per-role scripted reasoners. Offline.

---

## Exercise 1: The plan tree and the walker (90 min)

**Statement:** Implement `PlanNode` with the tree rules (verifiable-verb goals, `max_children`, the conservation validator: children's grants ≤ node grant) and the depth-bounded walker: leaves delegate (06-02 machinery), internal nodes dispatch children respecting the sibling DAG, then fold against the declared acceptance criterion. Run the scripted cross-service incident (depth 2: root → {diagnose-payments, diagnose-cache (parallel), remediate-pair (depends on both), report}) and assert: the tree's shape, the budget conservation at every node, the fold's composition, and the audit's tree (every decomposition, delegation, and receipt with parent links).

**Expected deliverable:** `src/plantree.py` + `tests/test_tree.py`.

**Acceptance criteria:**
- The over-granting plan (children 12k from an 8k node) is rejected at validation — and the repair loop's second plan passes.
- The parallel diagnoses genuinely interleave (the audit's timestamps show the overlap).
- The fold's confidence is `min` over the relied-on children (the declared policy).

**Hints:**
- The tree arrives typed (decomposition already ran); the walker executes, it does not plan.
- `depends_on` is the local DAG — resolve it before dispatching (a cycle is a validation error, not a hang).

**Estimated time:** 90 minutes.

---

## Exercise 2: The cascade, one failure at each level (90 min)

**Statement:** Script three failures: (a) **leaf** — the logs delegation fails on budget; the parent's ladder re-dispatches once with context; the sweep sibling's receipt is untouched; the root never re-decomposes (assert the decomposition count). (b) **sub-plan** — the diagnose node's fold misses its acceptance; the *root's* ladder replans its children: the failed sub-tree is replaced, the completed sibling's receipts are **not** re-spent. (c) **root** — the replan also fails; the run terminates `escalated` with the partial fold (the findings that did complete, named). Assert each level's audit links (`predecessor`, `supersedes`).

**Expected deliverable:** `tests/test_cascade.py`.

**Acceptance criteria:**
- The root replan count is **zero** for failure (a) — the cascade's rule, proven.
- Failure (b)'s ledger shows the completed sibling's receipt exactly once.
- Failure (c)'s result carries the partial fold.

**Hints:**
- The scripted reasoners make each failure deterministic — script the failure, then the outcome.
- The audit assertions are link-based: the trajectory is a tree of tasks, readable from the chain.

**Estimated time:** 90 minutes.

---

## Exercise 3: The variance tree (45 min)

**Statement:** Instrument the fold with the receipts and produce the variance tree: per node, `grant` vs `spend` vs `variance = spend/grant`. Run the scripted incident and assert the healthy band ([0.3, 1.0] per delegation, per the lesson's §8.2); then script the over-provisioned variant (a remediation grant three times its need) and assert the variance flags it (0.35) — the planner's calibration report, working.

**Expected deliverable:** `tests/test_variance.py` + the printed tree in the demo.

**Acceptance criteria:**
- The variance tree reconstructs from the chain alone.
- The over-provisioned node is the flagged one (the report names it).

**Hints:**
- The variance is the eval's planning-calibration metric — build it as a fold, not as instrumentation.

**Estimated time:** 45 minutes.

---

## Exercise 4: The fidelity report (60 min)

**Statement:** Implement the tree diff: replay the incident and compare the root's fold against a full-truth reconstruction (the leaves' results, unfolded). Script the depth-3 variant (the same incident with one extra decomposition level) and measure the loss: the nuance that survived one fold but not two (the noisy-window caveat). Produce the fidelity report: what the root believed, what the leaves knew, the diff — and the `max_depth` recommendation from the measurement.

**Expected deliverable:** `tests/test_fidelity.py` + `docs/fidelity-report.md`.

**Acceptance criteria:**
- The depth-2 diff is empty or trivial (the incident's natural depth); the depth-3 diff shows at least one lost nuance.
- The report's recommendation cites the measurement, not a rule of thumb.

**Hints:**
- The evidence marks survive every fold — the "known-miss path" is the audit walk; the diff measures what the *fold's prose* lost.

**Estimated time:** 60 minutes.

---

## Exercise 5: The double-restart, dead on lineage (60 min)

**Statement:** The security property as a test: script the attack — a write leaf completes (one fleet restart), then an engineered failure in a sibling leaf positioned to trigger a replan that would re-run the write. Assert: the fleet executed **exactly one** restart (the simulator's count), the cascade replaced only the broken branch, and a re-proposed write delegation re-enters the approval gate (the consent does not carry across delegations — the refusal is audited if the attack reaches that far).

**Expected deliverable:** `tests/test_double_restart.py`.

**Acceptance criteria:**
- `len([c for c in fleet.calls if c[0] == "restart_service"]) == 1` — the strongest record in the system.
- The audit shows the completed write's receipt surviving the replan (linked, not re-spent).

**Hints:**
- This is 06-10's authority attack, met early: the cascade's surgical property is the *safety* control, not just the cost control.

**Estimated time:** 60 minutes.

---

## Exercise 6 (stretch): The branch-and-select probe (45 min)

**Statement:** Implement the bounded ToT pattern: a decomposition may emit two alternative child sets (the plan declares `alternatives: 2`); the runtime probes both **deterministically** (the schemas' cost estimates — no model call), selects the cheaper, and discards the other. Assert: the selection is audited with both alternatives' estimates, and the discarded branch never dispatches.

**Expected deliverable:** `tests/test_branch_select.py`.

**Acceptance criteria:**
- The probe is one comparison, zero model calls, one audit record.
- The budget's arithmetic holds: the probe's cost is metered to the node's grant.

**Hints:**
- ToT's idea, bounded by 05-09's mathematics: unbounded search is the exact runaway inheritance exists to prevent.

**Estimated time:** 45 minutes.
