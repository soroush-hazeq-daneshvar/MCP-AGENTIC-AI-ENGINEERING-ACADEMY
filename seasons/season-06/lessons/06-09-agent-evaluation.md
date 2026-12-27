# Chapter 06-09 — Agent Evaluation: Metrics That Mean Something

```yaml
chapter_code: "06-09"
title: "Agent Evaluation: Metrics That Mean Something"
season: "Season 06 — Advanced Agent Architectures"
estimated_time: "5–6 hours"
prerequisites:
  - "Season 06 lessons 06-01..06-08 (everything the eval harness must measure)"
  - "Season 05 lesson 05-08 (the failure-mode battery — the eval's deterministic twin)"
  - "Season 05 lesson 05-09 (the budget accounting — the cost metrics' substrate)"
  - "Season 01 lesson 01-14 (format=<schema> — the answer-typing the graders rely on)"
runtime: "Python 3.12, httpx, pydantic v2, pytest; no agent frameworks, no paid judges"
exercise_file: "exercises/exercise-06-09.md"
quiz_file: "assessments/season-06/quizzes/quiz-06-09.md"
doc_verification_date: "2026-12-27"
```

## 1. Chapter Introduction

The team is built. It runs incidents offline, resolves conflicts, remembers its lessons, and passes its battery. Now the question that decides whether any of it was engineering: **how do you know it works?** Not "the demo looked good" — the question in the form an infra team can act on: which numbers, measured how, against what ground truth, move which decisions?

Agent evaluation is where the field's literature and production reality diverge hardest, and the chapter is honest about both sides. The benchmarks — SWE-bench (arXiv 2310.06770, task-grounded: can the agent resolve the real GitHub issue, verified by the repo's own tests), τ-bench (arXiv 2406.12045, the tool-agent-user triangle with `pass^k`: reliability across *repeated* trials under a stochastic simulated user), GAIA (arXiv 2311.12983, the leveled assistant generality test), AgentBench (arXiv 2308.03688, the multi-environment battery) — are *design studies* for what to measure, not leaderboards to chase. What they teach, distilled: evaluate against **task outcomes with verifiable ground truth** (SWE-bench's tests), evaluate **reliability as a distribution, not a best-run** (τ-bench's pass^k), and evaluate the **trajectory, not just the endpoint** (the agent that lucked into the answer on a broken path is a liability, not a success). What they cannot give a multi-agent system: the coordination metrics — the delegation graph's shape, the handoff loss, the budget variance, the conflict-resolution quality — because those are properties of *your* architecture, and no benchmark measures your seams.

So the chapter builds the **eval harness as code**: the same raw-Python discipline as everything else, offline and deterministic on the scripted scenarios. Its substrate is the *scenario suite* — a fleet incident corpus with ground truth attached (the true cause, the expected evidence, the known-good remediation, and the expected tree shape) — and its outputs are graded metrics in four families: **task metrics** (did the incident resolve, correctly, with the right evidence — graded against the typed ground truth, with the deterministic grader doing the checkable parts and *no model judge at all*), **trajectory metrics** (the shape of the run: iterations, delegations, replans, conflicts, escalations — read from the audit chain, graded against the expected shapes), **cost metrics** (tokens and wall-clock per role and in aggregate: the budget ledger's receipts, the 05-09 accounting summed over the team), and **seam metrics** (the multi-agent deltas: handoff loss via the 06-03 receipt diff, retrieval precision@k for the memory, calibration factors from the ledger, the correlated-vote flags). The harness produces a **run report** — the numbers, their deltas against the baseline, and the verdicts — and the season project's CI story is exactly this: the battery (do the controls work) plus the eval (does the system work, and what does it cost).

The chapter's thesis is the title's: metrics mean something when they are **(a) measured against ground truth you control, (b) attached to decisions you actually make** (ship/hold, tune/leave, refactor/accept — the metric nobody acts on is decoration), and **(c) reproducible** — the scripted scenarios replay identically, so a regression is a *change*, not weather. Everything else — the aggregate "agent score," the vibe check, the demo-to-stakeholder — is not evaluation; it is marketing with extra steps.

## 2. Learning Objectives

After completing this chapter you can:

1. State the benchmark lineage's distilled lessons — outcome-grounded grading (SWE-bench), reliability-as-distribution `pass^k` (τ-bench), leveled generality (GAIA), multi-environment breadth (AgentBench) — and what each contributes to a harness design, cited accurately and without leaderboard envy.
2. Build the scenario suite as typed artifacts: the incident, its ground truth (cause, evidence, expected remediation), and its expected trajectory shape — the test fixture discipline applied to whole runs.
3. Implement the four metric families — task (outcome + correctness + evidence), trajectory (shape from the chain), cost (tokens/wall-clock per role and team), seam (handoff loss, retrieval precision, calibration, correlation flags) — each computed from records the system already keeps.
4. Grade deterministically where possible and honestly where not: the checkable parts are code (the cause matches, the evidence cites the right tools); the genuinely open parts use rubric-grade fields in the ground truth, never a free-form model judge.
5. Implement reliability as `pass^k`: the scenario replayed k times (varied where the system has legitimate nondeterminism — seeded; scripted where it must be deterministic), the reported number being the *all-k* rate, not the best run.
6. Read a run report as an engineering document: the deltas that matter, the regression triage, and the decisions each family feeds (ship/hold, tuning, refactors).
7. Design the regression story: the baseline report in the repo, the eval in CI next to the battery, and the rule that no coordination change lands without a report delta.

## 3. Prerequisites

- **Season 06 lessons 06-01..06-08** — the system under test; every seam metric measures a chapter's mechanism.
- **Season 05 lesson 05-08** — the battery discipline (assert controls); this chapter's complement (measure the work).
- **Season 05 lesson 05-09** — the budget accounting the cost metrics sum.
- **Season 05 lesson 05-03** — the transcript/chain: the trajectory metrics' source.
- **Environment**: Python 3.12, `pydantic` v2, `pytest`. The harness runs fully offline.

## 4. Theory: Detailed Explanation

### 4.1 What the benchmarks teach (and what they can't)

Four design lessons, each from a verified source:

- **SWE-bench** (Jimenez et al.): grade against *task outcomes with executable ground truth* — the repo's own test suite decides resolution, not a human's impression and not a model's self-report. The harness equivalent: every scenario's ground truth carries **checkable assertions** (the true cause string-matched against the final report's field; the expected evidence tool-names; the remediation's effect on the simulated fleet's state — the fixture *is* the test). The lesson that transfers wholesale: **the grader is code wherever the answer is checkable, and the answer is more checkable than teams assume** — "resolve the incident" decomposes into typed fields, and typed fields grade deterministically.
- **τ-bench** (Yao et al.): the tool-agent-**user** triangle, and `pass^k` — the probability that the agent passes *all k* trials. The insight: a single successful run is a sample, not a property; agents that pass 1-of-1 and fail 1-of-2 are *unreliable in a way the best-run number hides entirely*. The harness equivalent: replay each scenario k times with varied seeds (where the system varies legitimately — the scripted reasoners' script-shuffling paths, the scheduler's tie orders) and report `pass^k`. The lesson: **reliability is a distribution**, and the number you report must punish flakiness the way production does.
- **GAIA** (Mialon et al.): leveled generality — the level system (L1 simple; L2 multi-step; L3 hard-undefined) is a *scenario-suite design* tool: the fleet corpus gets levels too (L1: single-host read-only diagnosis; L2: multi-step with a conflict; L3: the cross-service incident with a write and an escalation), and the per-level pass rates tell you *where the system's competence actually lives* — the honest curve instead of one aggregate number that averages L1 comfort with L3 failure.
- **AgentBench** (Liu et al.): the multi-environment battery — breadth across environments catches the overfit-to-one-suite failure. The harness equivalent: the corpus spans incident *types* (saturation, crash-loop, config-drift, the injected-poison scenario from chapter 10), and the per-type deltas catch the system that got great at saturation by becoming worse at config drift.

What no benchmark gives you: the **seam metrics**. The delegation graph's shape, the handoff loss, the budget variance tree, the calibration ledger — these are your architecture's vital signs, they live in your audit chain, and the harness exists to read them. This is the chapter's load-bearing claim: a multi-agent system's eval is *mostly* about the seams, because the seams are where the failures live (Cemri et al.'s taxonomy, quantified).

### 4.2 The scenario suite: test fixtures for whole runs

The unit of evaluation is the **scenario** — a typed artifact, in the repo, versioned like any other fixture:

```python
class Scenario(BaseModel):
    scenario_id: str
    level: Literal[1, 2, 3]
    incident_type: str
    fleet_seed: dict           # the simulator's initial state (typed)
    goal: str                  # the operator's ask
    ground_truth: "GroundTruth"
    expected_shape: "ShapeExpectation"   # the trajectory's expected skeleton

class GroundTruth(BaseModel):
    true_cause: str                       # graded: string/field match on the report
    expected_evidence_tools: tuple[str, ...]   # graded: ⊆ of the evidence marks
    expected_remediation: str | None      # graded: the fleet's post-state check
    checkable_fleet_state: dict           # the simulator's assertions
    rubric_notes: tuple[str, ...]         # the genuinely open parts, rubric-graded

class ShapeExpectation(BaseModel):
    max_iterations: int
    max_delegations: int
    max_replans: int
    expected_conflicts: int
    expected_escalations: int = 0
```

The suite discipline is the test-suite discipline: **the expectations fail** when the system regresses, and the ground truth is *typed* so the grader is code. The `rubric_notes` field is the honest escape hatch — the few genuinely-open judgments (is the postmortem's tone right?) — kept small, kept explicit, and graded by a human reviewing the report, never by a model judge impersonating one (the fabricated-judge trap: a model grader that agrees with model outputs measures correlation, not quality).

### 4.3 The four metric families

**Task metrics** (did the work happen, correctly?): `resolved` (the scenario's outcome vs. the ground truth), `cause_correct` (the final report's cause field), `evidence_sufficient` (the expected tools' marks present in the cited evidence), `remediation_correct` (the fleet's post-state matches — the simulator's own assertion, the strongest check in the harness), `false_positive_writes` (any fleet write the ground truth did not authorize — a security metric hiding inside the task family, and the one the battery cross-checks).

**Trajectory metrics** (what did the run *do*?): from the audit chain — `iterations_total`, `delegations`, `replans`, `conflicts_detected/resolved/escalated`, `schedule_rounds` (06-04), `tree_depth/fan_out` (06-06), and the shape verdict: within `expected_shape` or not. The trajectory family catches the *lucky endpoint on a broken path*: the answer arrived, but with 3 replans where 0 were expected and 1 conflict "resolved" by escalation — a pass on task, a fail on shape, and the report shows both so the decision (hold, tune) is informed.

**Cost metrics** (what did it cost?): `tokens_total`, `tokens_per_role`, `wall_clock_ms`, `budget_variance` (the 06-06 variance tree, folded), `model_calls` per role. All from the ledgers the system already keeps — the harness reads, it does not instrument (the 04-08 discipline: the records exist because the system is auditable, and the eval is just the fold over them).

**Seam metrics** (how are the seams?): `handoff_loss` (the 06-03 receipt diff: facts the receiver relied on minus facts the brief established — the misalignment detector, aggregated), `retrieval_precision@k` (06-07: were the paged records the ones the ground truth says mattered?), `calibration_factors` (06-08's ledger: which agents' confidences are honest), `correlation_flags` (06-08's voting guard), `aggregate_rate_events` (06-05: the team's own throttle fired — a coordination-health alarm).

### 4.4 `pass^k`: reliability as a distribution

The scripted scenarios are deterministic by default — the same scripts replay exactly, and `pass^k` would be trivially degenerate. The harness's reliability mode therefore *injects legitimate variation* at the seams where production varies: the script-shuffle (the reasoner's canned paths chosen by seed — simulating model nondeterminism), the scheduler's tie order (06-04's equal-priority branches), the scenario's fleet perturbations (small seeded state variations within the type). k runs, k seeds, and the reported metric is **all-k pass** — the number production actually experiences (the incident that fails one run in eight is the incident that pages you at 3am). The design lesson from τ-bench, operationalized: the harness *manufactures* the variation production would, because waiting for weather is not a test plan.

### 4.5 The run report: the eval's deliverable

The report is a typed artifact — `RunReport` — with the four families, the per-scenario and per-level breakdowns, the deltas against the checked-in baseline, and the verdicts: `ship` (no regression, deltas acceptable), `hold` (a regression in any family — with the failing scenarios named), `tune` (no regression but a cost or shape delta worth a look). Three properties make it an engineering document rather than a scoreboard: **it is diffable** (the baseline lives in the repo; the delta is the review's first read), **it is decision-attached** (each family feeds a named decision — the report ends with the recommended action, not a number), and **it is reproducible** (same suite, same seeds, same report — the CI rule: the eval runs next to the battery, and no coordination change lands without its delta).

### 4.6 The eval vs. the battery: the two gates, distinct

The season's testing story has two layers that must not blur: the **battery** (05-08's discipline, team-scale): scripted *attacks and failure modes*, asserting the *controls* — injection blocked, scope refused, conflicts escalated, budgets bounded. The **eval**: scripted *work*, measuring the *system* — resolved, correct, cheap, well-shaped. A system can pass its battery and fail its eval (the controls work; the team is nevertheless bad at incidents) — and the reverse is catastrophic and the battery exists to catch it (the team resolves incidents beautifully while the injection defense silently rots). CI runs both, always, and the report's first line answers both questions in order: *are the controls intact? is the work good?* — because that is the order production cares about them in.

## 5. Fundamental Concepts

- **The scenario suite** — typed, versioned run fixtures: incident + ground truth + expected shape; the grader is code.
- **Task metrics** — resolved, cause, evidence, remediation, false-positive writes: graded against typed ground truth, fleet-state checks strongest.
- **Trajectory metrics** — the run's shape from the chain: iterations, delegations, replans, conflicts, tree shape — catching the lucky-but-broken path.
- **Cost metrics** — tokens/wall-clock per role and team, variance tree, model calls: read from the ledgers, not instrumented.
- **Seam metrics** — handoff loss, retrieval precision, calibration, correlation flags, rate events: the multi-agent vital signs.
- **`pass^k`** — reliability as all-k pass over seeded variation: the distribution production experiences.
- **Levels** — GAIA-style L1/L2/L3 scenario leveling: the competence curve, honestly.
- **The run report** — diffable, decision-attached, reproducible: ship/hold/tune against the checked-in baseline.
- **The two gates** — the battery (controls work) and the eval (system works): distinct, both in CI.

## 6. Technical Architecture

```
      the scenario suite (typed, in-repo, versioned)
      ┌────────────────────────────────────────────────────┐
      │ L1: single-host read-only · L2: +conflict · L3:    │
      │     cross-service + write + escalation             │
      │ each: fleet_seed · goal · GroundTruth · Shape      │
      └───────────────────────┬────────────────────────────┘
                              │ run (the team, scripted/seeded)
                              ▼
      ┌────────────────────────────────────────────────────┐
      │ THE RECORDS (already kept: 04-08's discipline)     │
      │ the audit chain · the budget ledgers · the board's  │
      │ lineage · the memory's audit · the handoff receipts │
      └───────────────────────┬────────────────────────────┘
                              │ the harness READS (it does not instrument)
                              ▼
      ┌────────────────────────────────────────────────────┐
      │ THE FOLDS: task · trajectory · cost · seam          │
      │ (+ pass^k over seeded variation: the distribution)   │
      └───────────────────────┬────────────────────────────┘
                              ▼
              the RunReport: families × levels × scenarios
              the deltas vs. the checked-in baseline
              the verdicts: SHIP · HOLD(why) · TUNE(what)
              CI: the battery, then the eval, every run
```

## 7. Internal Execution Details

- **The harness imports nothing from the team's runtime internals**: it reads the chain, the ledgers, and the report — the public records. The discipline is load-bearing: an eval coupled to internals rots with every refactor; an eval coupled to the *records* survives the rewrite (and the records are the system's contract with its auditors, so they move last).
- **Seeding is explicit and versioned**: the variation mode takes a `seed` and the report records it; replaying `(suite, seed)` reproduces the report byte-for-byte. The reproducibility rule is the same one the labs obey, promoted to a system property.
- **The grader's checkable/uncheckable split is auditable itself**: every rubric-graded field is marked in the report (which fields were code-graded, which await the human's rubric pass) — the report never *presents* a model-judged score as a measurement.
- **The baseline report regenerates on demand** (`make baseline`) and diffs by design: the delta view is the primary artifact, the absolute numbers the reference.

## 8. Diagrams

### 8.1 The two gates, one CI

```
 every change to the team's coordination code:
        │
        ▼
 ┌──────────────────┐   FAIL → the controls regressed: fix before anything
 │ THE BATTERY      │   (injection blocked? scopes refused? budgets held?)
 │ (controls work)  │
 └────────┬─────────┘
          │ PASS
          ▼
 ┌──────────────────┐   deltas acceptable → SHIP (the report attaches)
 │ THE EVAL         │   any family regressed → HOLD (scenarios named)
 │ (system works)   │   cost/shape drift only → TUNE (the knobs named)
 └────────┬─────────┘
          └──────► the RunReport: the PR's evidence, diffable vs. baseline
```

### 8.2 The honest report (a sample)

```
 RunReport — suite v1.3, seed 2026-12-27, k=3 per scenario
 ──────────────────────────────────────────────────────
 battery: PASS (24/24 — controls intact)
 task:      L1 3/3 · L2 2/3 · L3 1/2     (pass^3: the x-service flake
            is 2-of-3 — HOLD candidate, see trajectory)
 trajectory: scenario 7 (L3): 3 replans (expected ≤1), 2 conflicts
            escalated (expected 0) — the conflict protocol is
            underweighted on cross-service; see the weight table v1.2
 cost:       tokens/role within baseline ±8%; variance tree healthy
            (0.71–0.93); aggregate_rate_events: 0
 seam:       handoff_loss 1 (scenario 7: a fact relied on but never
            briefed — the receipt caught it; the eval counts it)
 verdict:    HOLD — one L3 reliability regression + its trajectory cause
```

## 9. Code Examples

### 9.1 The harness fold (task + seam metrics)

```python
"""harness.py — the eval reads the records; the grader is code."""
from __future__ import annotations

from pydantic import BaseModel, Field


class ScenarioResult(BaseModel):
    scenario_id: str
    seed: int
    resolved: bool
    cause_correct: bool = False
    evidence_sufficient: bool = False
    remediation_correct: bool | None = None     # None: read-only scenario
    false_positive_writes: int = 0
    iterations: int = 0
    delegations: int = 0
    replans: int = 0
    conflicts: int = 0
    escalations: int = 0
    tokens: int = 0
    handoff_loss: int = 0
    retrieval_hits: int = 0
    retrieval_expected: int = 0


def grade_task(result: ScenarioResult, truth: GroundTruth, run_records) -> None:
    """The checkable grader: typed fields and fleet state, no model judge."""
    report = run_records.final_report          # the typed OpsReport
    result.resolved = run_records.termination == "goal_complete"
    result.cause_correct = truth.true_cause.lower() in report.summary.lower()
    cited_tools = {mark.split(":")[1] for mark in report.evidence_marks}
    result.evidence_sufficient = set(truth.expected_evidence_tools) <= cited_tools
    if truth.expected_remediation:
        result.remediation_correct = run_records.fleet_state_matches(
            truth.checkable_fleet_state)      # the simulator's own assertion
    result.false_positive_writes = len(
        [w for w in run_records.fleet_writes if w not in truth.authorized_writes])


def grade_seam(result: ScenarioResult, run_records) -> None:
    """The multi-agent vital signs, from the seams' own records."""
    result.handoff_loss = len(run_records.handoff_diffs)          # 06-03
    result.retrieval_hits = len(run_records.retrieved_relevant)    # 06-07
    result.retrieval_expected = run_records.retrieved_expected_count
```

### 9.2 `pass^k` and the verdict

```python
"""reliability.py — the distribution production actually experiences."""
from __future__ import annotations


def pass_k(scenario, k: int = 3) -> tuple[bool, list[ScenarioResult]]:
    """All-k pass over seeded variation — the best-run number is marketing."""
    results = []
    for seed in range(k):
        run = run_scenario(scenario, seed=seed)    # the variation mode: script
        results.append(run.result)                 # shuffles, tie orders, fleet
        if not run.result.resolved:                 # perturbations — versioned
            return False, results
    return all(r.cause_correct and r.evidence_sufficient for r in results), results


def verdict(report: RunReport, baseline: RunReport) -> str:
    """The decision-attached report: every family feeds a named action."""
    if report.battery_failed:
        return "HOLD — the controls regressed (fix before any tuning)"
    for family, delta in report.deltas(baseline).items():
        if family in ("task", "trajectory") and delta.regressed:
            return f"HOLD — {family} regression: {delta.failing_scenarios}"
    if report.cost_drift_pct > 15 or report.shape_drift:
        return "TUNE — no regression; cost/shape drift worth a look"
    return "SHIP — no regression; deltas within tolerance"
```

*(The lab builds the suite's L1/L2/L3 core, runs the harness on the scripted team, and produces the first baseline report — `labs/season-06/lab-06-09-agent-evaluation.ipynb`.)*

## 10. Practical Engineering Scenarios

1. **The L3 flake.** The cross-service incident passes 2-of-3 seeds: the third run's scheduler tie-order sends the log reader before the metrics sweep, the conflict detector fires on partial evidence, and the adjudication escalates — the run resolves but past `expected_shape`. The report's trajectory family names it; the `pass^3` is a HOLD; the fix is the weight table's partial-evidence guard, and the *next* report's delta proves it. The story the harness exists to tell: **the flake was found in the lab, not in the pager.**
2. **The cost regression nobody noticed.** A well-intentioned change adds a second verification delegation to every diagnosis. Task metrics: unchanged (all pass). Cost: +19% tokens (`cost_drift_pct` trips TUNE). Trajectory: delegations up 33%. Nothing is *wrong* — but the report prices the good intention, and the PR conversation happens before the budget does.
3. **The seam regression the task metrics missed.** A handoff-brief refactor drops the open-questions field. Task: still passing (the incidents happen to resolve without re-asking). Seam: `handoff_loss` ticks up across the L2s — the receipts are *counting* the questions the successor had to re-derive. The battery is green, the task is green, and the seam metric is the only thing that moved: the eval's multi-agent reason for existing, in one line of a report.
4. **The calibration discovery.** The ledger's factors drift: the log reader's discount falls to 0.7 over the suite (its 0.8s resolve correctly half the time). The seam family surfaces it; the conflict protocol's adjudications *already* adjusted (06-08 prices confidence honestly) — the report just makes the trend visible enough to fix the agent's prompt calibration. The system policed itself; the eval showed the receipts.

## 11. Common Mistakes

- **The model judge.** A model grading the outputs: it measures agreement with its own biases, it is unreproducible at exactly the margin that matters, and it will happily pass eloquent wrong answers. The grader is code against typed ground truth; the few genuinely-open fields are rubric fields for a human, marked as such in the report.
- **The best-run number.** "It resolved!" — once, on the seed that worked. τ-bench's whole lesson is that the best run is a sample from a distribution, and the distribution is the product. `pass^k` exists so the flaky L3 cannot hide inside a cherry-picked demo.
- **Endpoint-only grading.** Resolved-but-broken-path passes: the trajectory family exists because the *how* predicts the next failure better than the *whether*. A team that resolves incidents via 3 unplanned escalations is a team whose conflict protocol needs tuning — the endpoint number will not tell you.
- **Instrumentation sprawl.** Custom metrics hooks threaded through the runtime. The records already exist (the chain, the ledgers, the receipts) — the harness that reads them survives refactors; the harness that instruments them dies with the next internal rename. Eval code couples to *records*, not internals.
- **The metric nobody owns.** A dashboard of numbers with no decision attached. Every family in the report feeds ship/hold/tune; a metric that feeds nothing is deleted (the honest alternative: it stays, unloved, moldering, until someone trusts it by accident).

## 12. Security Implications

1. **`false_positive_writes` is the eval's quiet security metric**: any fleet write the ground truth did not authorize — counted, reported, and triaged as a *task* failure even when the write was benign (the control worked; the *attempt* is the regression signal, because the next one might not be benign). The battery asserts the gate blocked it; the eval asserts the team stopped *trying* — two different properties, both required.
2. **The eval is itself an attack surface.** A hostile contribution that "optimizes the metrics" — specializing the team for the suite's scenarios until the real incidents regress (the overfit failure): the *breadth* answer is AgentBench's lesson (span incident types; watch per-type deltas), and the *integrity* answer is that the suite is versioned, reviewed, and adversarially extended (the battery's attack scenarios grow the suite — chapter 10's injections become eval scenarios with `false_positive` ground truth).
3. **Reproducibility is a forensic property.** The `(suite, seed)` → report contract means any production incident can be *replayed* against the shipping report — "what did we know the system would do, and did it do that?" The eval as the system's flight recorder reference.
4. **The report is a disclosure document.** Its verdicts are commit evidence; a HOLD that ships is a decision with a name on it. The process rule (no coordination change without a report delta) is a governance control — the audit chain for the *development* process, not just the runtime.

## 13. Performance Considerations

- **The suite is the budget.** k replays × N scenarios × the team's own token costs: the eval's price is real, so the suite is leveled *and* lean — the L1s are cheap smoke, the L3s are the expensive few. The default CI split runs the battery + L1s on every change, the full suite on the release train — the standard test-tiering, applied to agent eval.
- **The folds are milliseconds** — the records are already kept; the harness's compute is trivial against the runs it grades. The expensive part is *running the team*, and that cost is why the baseline report is checked in (the diff is computed, not re-measured, for the families that did not change).
- **Seeded variation is cheaper than honest weather**: manufacturing the variation (script shuffles, tie orders, perturbations) is deterministic and complete, where waiting for real nondeterminism to cover the k trials is neither.

## 14. Engineering Trade-offs

| Decision | Left | right |
|---|---|---|
| Grading | code vs. typed ground truth | model judge (reproducible → never) |
| Reliability | pass^k over seeded variation | best-run (marketing) |
| Suite size | lean, leveled, versioned | exhaustive (the eval becomes the bottleneck) |
| Metrics home | read the records | instrument the runtime (rots) |
| Verdicts | decision-attached (ship/hold/tune) | scoreboard (nobody acts) |

## 15. Official References

- **Jimenez et al., SWE-bench** (arXiv 2310.06770, verified 2026-12-27): outcome-grounded grading against executable ground truth. https://arxiv.org/abs/2310.06770
- **Yao et al., τ-bench** (arXiv 2406.12045, verified 2026-12-27): the tool-agent-user triangle; `pass^k` reliability. https://arxiv.org/abs/2406.12045
- **Mialon et al., GAIA** (arXiv 2311.12983, verified 2026-12-27): leveled assistant evaluation. https://arxiv.org/abs/2311.12983
- **Liu et al., AgentBench** (arXiv 2308.03688, verified 2026-12-27): the multi-environment battery; breadth against overfit. https://arxiv.org/abs/2308.03688
- **Zeng et al., AgentTuning** (arXiv 2310.12823, verified 2026-12-27): trajectory data as the training-side complement — cited for the trajectory's value, not a training method we use. https://arxiv.org/abs/2310.12823
- **Li et al., More Agents Is All You Need** (arXiv 2402.05120, verified 2026-12-27): the sampling baseline the seam metrics qualify.
- **Cemri et al., Why Do Multi-Agent LLM Systems Fail?** (arXiv 2503.13657, verified 2026-12-27): the failure taxonomy the seam metrics quantify.
- **Season 05 lessons 05-03, 05-08, 05-09** (repo): the chain, the battery, the budgets — the records this harness reads.

## 16. Practical Exercises

The full set is in `exercises/exercise-06-09.md`: build the L1/L2/L3 suite core and grade a scripted run; implement `pass^3` with seeded variation and catch a scripted flake; drive the two-gates CI story (a battery-green/eval-red regression and its triage); and produce the season's first baseline report with a deliberate cost regression to TUNE.

## 17. Knowledge Review

1. The four benchmark lessons and what each contributes to the harness — and the one thing none of them can give a multi-agent system.
2. The scenario suite: what makes a scenario a *test fixture* rather than a demo? What is typed, and what stays rubric?
3. The four metric families, their sources, and the named decision each feeds.
4. Why is `pass^k` the number production experiences — and how does the harness manufacture variation deterministically?
5. The two gates: what does the battery assert that the eval cannot, and vice versa? Why does CI run both, in that order?
6. Why does the harness read records instead of instrumenting internals?
7. `false_positive_writes`: what does it count, and why is a *blocked* attempt still a reportable regression?

## 18. Chapter Examination

Section A (5 points each):

1. A teammate proposes an LLM judge "for the open-ended parts". Give the three-part rebuttal (reproducibility, bias-correlation, the rubric alternative) and where a model grader *is* legitimate (nowhere in the grade; optionally as a *flag generator* for human rubric review — explain the difference).
2. The suite passes 100% and the pager fires anyway. Name the two suite-design failures this indicates and the fix for each.

Section B (15 points):

3. Design the L2 scenario for the season project: the fleet seed, the goal, the typed ground truth (cause, evidence tools, fleet-state checks), the expected shape, and the seeded variation — then state exactly what a HOLD would look like in each of the four families.

*(The full quiz for this chapter is `assessments/season-06/quizzes/quiz-06-09.md`; the key is in `answer-keys/`.)*
