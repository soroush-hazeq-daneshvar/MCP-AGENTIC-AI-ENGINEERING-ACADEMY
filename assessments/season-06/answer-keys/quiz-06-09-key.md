# Answer Key — Quiz 06-09

**Chapter:** 06-09 Agent Evaluation · **Total:** 100 points · **Pass:** ≥ 80
**Lesson:** `seasons/season-06/lessons/06-09-agent-evaluation.md`

---

## Section A — Multiple Choice (5 points each)

### Q1 — Correct: B

**Why:** SWE-bench's core transfer: grade against *executable* ground truth (the repo's own tests decide resolution — not a human's impression, not a model's self-report). The harness equivalent: every scenario carries checkable assertions — typed fields, expected evidence tools, the fleet's post-state — and the grader is code wherever the answer is checkable, which is more of the answer than teams assume. **Lesson:** 06-09 §4.1.

### Q2 — Correct: B

**Why:** τ-bench's insight: a single successful run is a sample, not a property — and the *all-k* rate is the number production experiences (the incident that fails one run in eight is the incident that pages you at 3am). Best-run reporting is marketing. **Trap:** D is a real τ-bench theme (the simulated user) but not what `pass^k` teaches.
**Lesson:** 06-09 §4.1, §4.4.

### Q3 — Correct: A

**Why:** Task: outcome/cause/evidence/remediation/false-positives against the typed ground truth. Trajectory: iterations, delegations, replans, conflicts, tree shape — from the chain (catching the lucky-but-broken path). Cost: tokens/wall-clock/variance from the ledgers. Seam: handoff loss, retrieval precision, calibration, correlation flags — the multi-agent vital signs. All from records the system already keeps (04-08's discipline paying its dividend). **Lesson:** 06-09 §4.3.

### Q4 — Correct: B

**Why:** The records are the system's contract with its auditors — they move last, survive refactors, and are the same artifacts the battery and the postmortem read. Instrumentation couples the eval to internals that rename quarterly. **Lesson:** 06-09 §7, §11.

### Q5 — Correct: B

**Why:** The order encodes the epistemics: an eval verdict ("the team resolves incidents well") is meaningless if the controls are broken (it resolves incidents while the injection defense silently rots — the catastrophic case the battery exists to catch). Battery-red never reaches the eval. **Lesson:** 06-09 §4.6, §8.1.

### Q6 — Correct: B

**Why:** The task family's quiet security metric: an unauthorized write *attempt* — even blocked — is a regression signal, because the attempt's existence means the team's *selection* drifted (a steered or mis-planned run proposed it); the next one might not be blocked. The battery asserts the gate refused it; the eval asserts the team stopped *trying*. **Lesson:** 06-09 §4.3, §12.1.

---

## Section B — Short Answer (15 points each)

### Q7 — Reference answer

**Rebuttal:** (1) *Reproducibility* — a model judge is nondeterministic at exactly the margin that matters (the near-pass answers), so the same run grades differently on different days: the report's deltas — the eval's whole workflow — become weather. (2) *Bias-correlation* — a model grading model outputs measures agreement with its own biases: eloquent wrong answers pass, terse right answers get dinged; the judge is steerable by the same properties (fluency, confidence) that made the fluent-liar attack work in 06-08 — the grading layer inherits the attack surface. (3) *The rubric alternative exists* — the genuinely-open fields are few (the lesson: keep them small, keep them explicit) and a rubric field for a *human* reviewer, marked as such in the report, is honest: it says "this awaits judgment" instead of fabricating a number. **Where a model grader is legitimate:** nowhere in the *grade* — optionally as a *flag generator* for the human rubric pass (a model triaging which runs deserve human attention), provided its output never enters the score. The distinction: the model may *point*; only code-against-ground-truth or a human may *decide*.

**Grading guide:** 15 pts — the three rebuttals (5 each); the legitimate use as flag-generator with the point/decide distinction (5, awarded within the third rebuttal or separately).
**Lesson:** 06-09 §11 (first bullet), §4.2, §12.2.

### Q8 — Reference answer

**Failure 1 — the suite is too easy (or too narrow):** 100% pass means the scenarios no longer discriminate — the suite covers the comfortable cases (L1s), and the pager's incident lives in the uncovered space (an L3's write-remediation path, a novel incident type). *Fix:* adversarial extension and leveling — every battery attack becomes an eval scenario (06-10's immune loop); per-type and per-level pass rates replace the aggregate; GAIA's leveling and AgentBench's breadth are the design studies (the per-level curve tells you where competence actually lives). **Failure 2 — the ground truth is decoupled from reality:** the scenarios pass but measure the wrong thing — the checks grade what the team was already good at (string-matching the cause) while the pager's incident failed on something ungraded (the remediation's *effect*, the escalation's timeliness, the handoff's fidelity). *Fix:* the fleet-state check as the strongest grader (the simulator's own post-state — resolution against the *world*, not the report), and postmortems feeding the suite: every production failure becomes a scenario with its ground truth before the fix ships (the suite grows where reality bites).

**Grading guide:** 15 pts — two failures named with their mechanisms (6 each, or 8/4 if asymmetrically deep); both fixes concrete (3).
**Lesson:** 06-09 §10.2, §11, §12.2.

### Q9 — Reference answer

**Why task stays green:** the scenarios' incidents *happen* to resolve without re-asking the dropped questions — the L2's scripted paths don't depend on the successor's open-question re-asks for their outcomes, so `resolved`, `cause_correct`, and `evidence_sufficient` all pass. The regression is real but the *endpoint* is unaffected on the current suite — exactly why it slipped past review. **What the seam family catches:** the 06-03 receipts are *counting the questions the successors had to re-derive*: without the `open_questions` field, a successor that needed an unanswered question re-derived it with fresh tool calls — the receipt diff logs the gap (a fact relied on that was never briefed) — so `handoff_loss` ticks up across the L2s, a clean numeric signal on an otherwise-green report. **Why the endpoint grader is structurally blind:** it grades the *result* (resolved, correct, evidenced) — the loss happened *upstream* of the result, in the context-construction path, and was silently absorbed by the extra derivation. The task family measures "did the work get done"; the seam family measures "how much extra work did the seams cost" — a refactor that makes every handoff 30% lossier will show zero task regression while the team's cost curve and misalignment risk quietly compound. The seam metrics exist because **multi-agent regressions live in the seams** — the endpoint cannot see what the path silently paid.

**Grading guide:** 15 pts — why task is green on this suite (4); the receipt-diff mechanism with `handoff_loss` (6); the structural-blindness argument (5).
**Lesson:** 06-09 §10.3, §4.3 (seam family).

---

## Section C — Code Comprehension (25 points)

### Q10 — Reference answer

**(a) — 10 pts:** `pass^k` is the *all-k* rate — one unresolved run already falsifies it, so completing the remaining runs cannot change the verdict: the early exit is the definition, not an optimization. The partial `results` still buys the *diagnosis*: the failing seed's full result (which scenario, which seed, the trajectory's shape, the cost) is the triage input — the report names the flake, and the trajectory diff against the passing seeds (06-09's L3-flake scenario) is the root-cause hunt's starting point. Skipping the remaining seeds would also *hide* correlated failures (two of three failing is worse news than one of three — the early exit after the first failure loses that information; a harness that wants the failure *profile* completes k, but the *verdict* was decided at failure one).

**(b) — 8 pts:** Both are defensible; the award is for the argument. (i) *Bug case:* the gate omits `remediation_correct` — a scenario could resolve with the *wrong* remediation (the report is right, the fleet state is not) and the all-k gate passes a run whose real-world value is negative; the trajectory shape is likewise omitted, so a resolved-but-broken path (3 unplanned escalations) passes the reliability gate while the report's trajectory family flags it — the gate is narrower than the family, a coherence gap. (ii) *Correct case:* `resolved` transitively required the acceptance criterion (the fold checked it — 06-06), and for write scenarios the criterion includes the remediation's effect, so `remediation_correct` is implied for the scenarios that have one; the trajectory shape belongs to the *report's* verdict (SHIP/HOLD/TUNE reads all families), while `pass^k` is deliberately the *task* slice of reliability — the lesson's two-gate design lets the report carry what the scalar gate need not.

**(c) — 7 pts:** The three variation sources (06-09 §4.4): the *script-shuffle* (the reasoner's canned paths chosen by seed — simulated model nondeterminism), the *scheduler's tie order* (06-04's equal-priority branches — coordination nondeterminism), and the *fleet perturbations* (small seeded state variations within the incident type — world nondeterminism). Waiting for real nondeterminism is not a test plan because: it is *uncontrolled* (the flake appears when it wants, not when the CI needs it), *unreproducible* (the triage cannot replay the failing seed — the (suite, seed) → report contract is the forensic path), and *slow* (covering k trials by waiting for weather means the suite's runtime is unbounded). Manufacturing the variation makes the distribution *deterministic, versioned, and complete* — every run exercises the seeds, not just the lucky ones.

**Grading guide:** (a) 10 — the definition-as-early-exit + the partial list's diagnostic value (the correlated-failure note earns the last points). (b) 8 — either argument, well-made; both sides' strongest forms noted here. (c) 7 — all three sources + the uncontrolled/unreproducible/slow triad (any two of three suffice).
**Lesson:** 06-09 §4.4, §9.2, §10.1.
