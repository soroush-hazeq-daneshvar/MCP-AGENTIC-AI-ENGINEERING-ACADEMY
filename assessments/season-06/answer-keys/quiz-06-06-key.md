# Answer Key — Quiz 06-06

**Chapter:** 06-06 The Planning Layer · **Total:** 100 points · **Pass:** ≥ 80
**Lesson:** `seasons/season-06/lessons/06-06-the-planning-layer-hierarchical-decomposition.md`

---

## Section A — Multiple Choice (5 points each)

### Q1 — Correct: B

**Why:** Internal nodes are coordination: one typed model call (decompose, `format=PlanNode` schema) before their children run, one fold after. The leaves are the only executors — each is a 06-02 delegation to a specialist with the full task lifecycle. **Trap:** A spends the budget at every level; the design meters each node's *own* calls separately, but *work* (tool calls, writes) happens only at leaves.
**Lesson:** 06-06 §4.1 (properties 2).

### Q2 — Correct: B

**Why:** Conservation is validated at decomposition time (children ≤ node at every internal node ⇒ leaves sum ≤ root, by induction) — the over-granting plan dies before it executes. Receipts fold upward: a leaf's actual spend replaces its grant, and each internal node's own model calls (decompose, fold-judgment) are metered to its grant too. The variance tree (spend/grant per node) is the planner's calibration report. **Trap:** D breaks conservation — an ancestor's unspent grant reachable from a leaf is the budget hole inheritance exists to close.
**Lesson:** 06-06 §4.2.

### Q3 — Correct: B

**Why:** The wrong-level replan has three costs — budget (re-spent decompositions and re-run leaves), safety (non-idempotent completed leaves re-execute — a *second* fleet restart the incident never needed), and auditability (the new tree hides which level actually broke). The cascade keeps the failure's location legible and the completed work immutable. **Trap:** A is true but is the least of the three reasons.
**Lesson:** 06-06 §4.3, §12.1.

### Q4 — Correct: B-Alt (the fidelity point; A is real but not the fidelity knob's meaning)

**Why:** Each fold compresses: a leaf's nuance survives one fold ("disk 96.4%, but the window was noisy" → "saturation confirmed") and dies by the second. Depth buys specialization and parallelism; it costs fidelity at the top — measured by the eval's tree diff (root's fold vs. full-truth reconstruction). `max_depth` therefore encodes a *fidelity* decision, with the resource cost as the second line. (Accept B or B-Alt; A alone earns partial credit.)
**Lesson:** 06-06 §4.4, §11.

### Q5 — Correct: B

**Why:** The classical formalism encodes *methods* (task → subtasks) with correctness from the encoding; the LLM version's methods are *learned* — the model decomposes, so the schema constraints (verifiable verbs, `max_children`, declared acceptance criteria) and the audit carry the weight: we get a *governed approximation*, not a solver. **Trap:** A claims guarantees we do not have — the honest statement is the difference, and the lesson says so.
**Lesson:** 06-06 §4.6.

### Q6 — Correct: B

**Why:** ToT's *branching* idea, bounded by the season's budget mathematics: the probe compares the alternatives' deterministic cost estimates (from the schemas/delegation envelopes) — one comparison, zero model calls, one audited selection. Unbounded search over decompositions is the runaway that inheritance prevents. **Lesson:** 06-06 §4.5.

---

## Section B — Short Answer (15 points each)

### Q7 — Reference answer

**Caught at:** the `PlanNode` model's validator — the moment the decomposition call's output is parsed (`model_validate` on the emitted children). The check fires before any dispatch: nothing runs, nothing is spent. **What happens next:** the validation error feeds back through the 05-06 repair loop at the *planning* layer — the decomposition model re-plans with the arithmetic in the error message ("children grant 12000 but the node holds 8000"), and the corrected plan validates. **Why at that layer:** (1) the failure is cheapest there — a rejected plan costs one model call; a caught-at-execution overrun costs a partially-spent tree, a mid-run ladder event, and a confusing audit; (2) the invariant is *inductive* — conservation at every internal node is what proves the whole tree's leaves sum under the root; enforcement at execution (clamping) cannot recover the induction, it can only truncate work; (3) the planner *learns* from the rejection — the repair loop's second attempt tends to be arithmetic-correct, whereas a runtime clamp teaches the planner nothing and silently changes the plan's meaning (which child got shorted, and did it still meet its acceptance criterion?).

**Grading guide:** 15 pts — caught at the validator/parse moment (4); the repair-loop re-plan (4); the three reasons (cheapest, inductive, instructive) with the clamp's failures (7).
**Lesson:** 06-06 §4.2, §10.3, §11.

### Q8 — Reference answer

**The marks' survival:** evidence (tool output digests, provenance) rides upward through every fold even when the prose compresses — the root's "saturation confirmed, conf 0.9" carries the marks that walk down the audit tree to the original `host_metrics` output. What it buys: (1) *traceability* — any folded claim can be audited to ground truth (the postmortem's citation is real, not decorative); (2) *weighting* — the root can know its conclusion rests on a direct measurement versus a twice-retold claim (06-08's provenance pricing depends on the marks surviving the fold); (3) *no laundering* — a fold cannot manufacture authority: what the root believes is bounded by what the leaves actually measured. **The known-miss path:** the fold is a *cache* — when the root (or any reader) needs the detail the summary dropped (the noisy-window caveat, the exact number), the path exists: follow the node's links down the audit tree to the leaf's receipt and the tool output beyond it. A "lossy black hole" would be a summary whose sources are unrecoverable — compression with no way back. The design's claim: loss is inevitable (that is what compression is); *unreachable* loss is the failure, and the links prevent it.

**Grading guide:** 15 pts — what the marks carry upward (5); the three buys (traceability, weighting, no-laundering — any two in depth) (5); the cache/miss-path contrast with the black hole (5).
**Lesson:** 06-06 §4.4 (rules 1), §11.

### Q9 — Reference answer

**Property 1 — the surgical cascade:** a failure in one leaf triggers re-dispatch of *that* leaf (or a replan of *its parent's* children) — completed siblings are never re-issued: the write leaf's receipt survives the replan untouched, linked, and the new branch replaces only the broken work. **Property 2 — per-delegation approval:** even if the attack engineers a *new* write delegation (a re-proposal), the consent does not carry: approvals are per `delegation_id` — the new delegation re-enters the approval gate, and the human sees (and refuses) the second ask. **Why the fleet's count is the strongest assertion:** it is the *independent* record — the simulator's own `calls` list, written outside the team's perimeter, immune to team-side chain corruption. `len(restarts) == 1` proves the invariant no matter what the team's audit claims; `identities_for("restart_service")` proves *who* did the one write. The team's chain narrates; the fleet's chain decides — the two-record doctrine at its sharpest (the attack is 06-10's; the property is built here).

**Grading guide:** 15 pts — both cascade properties (surgical survival + per-delegation consent) with their mechanisms (8); the independent-record argument for the fleet count (7).
**Lesson:** 06-06 §12.1, §8.2; 06-05 §4.3.

---

## Section C — Code Comprehension (25 points)

### Q10 — Reference answer

**(a) — 10 pts:** This validator checks *inheritance* — the partitioning constraint between a node and its children — which exists only for internal nodes. A leaf's grant has no children to sum; its constraint is *spend ≤ grant*, which is a runtime property (the leaf's actual execution cost), enforced by the leaf's own machinery: the 06-02 delegation envelope carries the grant, and the specialist's own budget manager (05-09) caps the run at it — the receipt reports the actual spend, and the fold nets it upward. Design in one line: the schema enforces *structural* invariants at parse time; the runtime enforces *behavioral* invariants during execution; neither is delegated to the other.

**(b) — 10 pts:** The validator assumes the planner can be *wrong* and treats that as normal: wrong plans are rejected, the error teaches, and the repaired plan re-validates — the system never executes a plan that violates conservation. A runtime clamp assumes the planner's output must be honored and adjusts the world to fit it: overspending children are silently trimmed (or the run is halted), the plan's *meaning* changes without anyone's consent (which sub-task loses its budget — and does it still meet its acceptance criterion?), and the audit shows a clamp event rather than a rejected plan. The validator permits: a slow start (a repair loop round-trip) — a bounded, cheap, visible failure. The clamp permits: *semantic drift* — an executed plan that is not the plan anyone approved, with the shortfall discovered at the fold when a criterion fails for budget reasons nobody planned. The lesson's phrase ("structural, not aspirational") is precisely this: conservation enforced by types cannot be forgotten under load; conservation enforced by runtime goodwill is a promise the planner has no reason to keep.

**(c) — 5 pts:** Both layers emit *goals*, and both layers' models can be vague — the leaf's sub-goal is the delegation's `sub_goal` (06-02's validator), the internal node's goal is the decomposition's output (this validator). The rule exists twice because the recursion has two kinds of model output, and the un-verifiable goal is the specification failure at *either* kind (Cemri category 1): an internal node whose goal is "improve things" poisons every child it decomposes. Same law, two layers — the season's pattern (typed seams everywhere) applied to the tree's own nodes.

**Grading guide:** (a) 10 — the structural/behavioral split with the specialist's manager as the enforcement site. (b) 10 — the two assumptions (planner-wrong vs. plan-sacred) and the two permitted failures (repair-loop vs. semantic drift). (c) 5 — two kinds of model output, one law.
**Lesson:** 06-06 §4.1, §4.2, §11.
