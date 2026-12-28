# Chapter 07-10 — Audited Learning: Trajectories into Better Agents

```yaml
chapter_code: "07-10"
title: "Audited Learning: Trajectories into Better Agents"
season: "Season 07 — Distributed Agents & Trust Boundaries"
estimated_time: "4–5 hours"
prerequisites:
  - "Season 07 lessons 07-01..07-09 (the distributed system whose runs become the learning substrate)"
  - "Season 06 lessons 06-07, 06-09 (the calibration ledger; the eval gates — the learning's two rails)"
  - "The trajectory-learning anchors (verified 2026-12-28): AgentBank 2410.07706, FireAct 2310.05915, the curation study 2607.17205, and the no-fine-tuning license 2512.20629"
runtime: "Python 3.12, pydantic v2; policy-space learning only — no training runs, CPU-only, per the academy's constraint"
exercise_file: "exercises/exercise-07-10.md"
quiz_file: "assessments/season-07/quizzes/quiz-07-10.md"
doc_verification_date: "2026-12-28"
```

## 1. Chapter Introduction

Six seasons built the agent and the team; this chapter builds the thing that makes them *improve*: **audited learning** — the discipline that turns the runs' trajectories into better policies, with every learned change versioned, gated, and recorded. The chapter's scope is stated honestly up front, and the verified literature licenses it: **policy-space learning only** — the calibration ledgers, the retrieval weights, the prompts-as-config, the slot vocabularies, the arbitration weights — everything that is *already data* in the system's config. Model fine-tuning (the trajectory-data-for-weights lineage: AgentBank, FireAct, the LoRA-curation study) is the *map and the doctrine* — the territory the academy's constraint (CPU-only, no training runs) draws its line before, and the paper that licenses the season's scope is the verified one that does it without touching weights (2512.20629: strategy evolution in latent memory, not parameters).

The chapter's spine is the doctrine stated in the plan and proven here: **un-audited training is unauditable decision-making** — 06-12's most dangerous "quiet fix" now has its machinery. The build has four rails. **Rail 1, the trajectory store**: the runs' trajectories, versioned and typed (the merged chain's rendering — the delegation trees, the board lineages, the conflicts and their verdicts, the costs — the substrate the eval and the learning both read). **Rail 2, the candidate generation**: the curation (which trajectories are *worth* learning from — the verified curation study's question, answered in policy space: the successful-and-cheap runs, the conflict resolutions that held, the vendor interactions whose calibration entries converged) and the *diffs* (what changed between the good and the bad runs — the policy knobs that moved). **Rail 3, the eval gate**: every learned change carries a before/after report — the 06-09 harness, run on the baseline and the candidate, the deltas the review reads — and the gate's verdicts (SHIP/TUNE/HOLD) apply to *learning* exactly as to code: **a learned change is a PR**. **Rail 4, the audit**: the change's record (the trajectories that evidenced it, the gate's report, the human's approval, the config's version) — the chain of a decision, which is what makes the learning auditable rather than magical.

The chapter's honest core is the **calibration generalization**: Season 06's ledger (the per-agent claimed-vs-outcome history) becomes the *vendor-extended, cross-run, persisted* trust machinery — and the retrieval weights (06-07's), the arbitration weights (06-08's), and the budgets' partitions (06-06's) join it as the learnable surface. Each knob's learning loop is the same shape: *measure the outcomes → curate the evidence → propose the diff → gate on the eval → record the change* — the loop the lab builds once, then instantiates per knob. And the loop's *limits* are as honest as its builds: what the system may learn (its own policies, from its own records, through its own gates) and what it may not (its weights — out of scope; its goals — never; the controls themselves — the anti-lattice and the gates are *code*, and the learning that touches them is not learning but an attack, which the battery's 07-09 scenarios assert).

## 2. Learning Objectives

After completing this chapter you can:

1. State the doctrine and its scope: un-audited training is unauditable decision-making; the season learns in policy space (the verified license), and the fine-tuning lineage is the map.
2. Build the trajectory store: the merged chain's typed rendering, versioned, queryable — the substrate the curation reads.
3. Implement the curation, in policy space: which trajectories teach (the success-and-cheap, the resolved conflicts, the converged vendors) and which do not (the lucky, the expensive, the unreproducible).
4. Build the learning loop: measure → curate → propose (the config diff) → gate (the 06-09 before/after) → record (the change's chain entry) — instantiated for the calibration ledger, the retrieval weights, and the arbitration weights.
5. Apply the PR doctrine: a learned change is a pull request — the config's version, the eval's report, the human's approval, the rollback's path.
6. State the learning's limits: the weights (out of scope, the constraint honored), the goals (never), the controls (code, not data — and the learning that touches them is the attack the battery catches).
7. Prove the loop end to end: the two-quarter simulation (seeded incidents, the ledger's convergence, the retrieval weights' improvement, the eval's SHIP on the learned config) — deterministically.

## 3. Prerequisites

- **Season 07 lessons 07-01..07-09** — the system whose runs become the substrate (especially 07-06's merge: the trajectory store's source).
- **Season 06 lessons 06-07, 06-08, 06-09** — the learnable knobs (the ledger, the weights) and the gate (the eval harness).
- **The verified trajectory anchors** — AgentBank (the 50k-trajectory capability lineage), FireAct (the fine-tuning map), the curation study (the quality question), and 2512.20629 (the no-weights license).
- **Environment**: Python 3.12, `pydantic` v2 — no training infrastructure, by design.

## 4. Theory: Detailed Explanation

### 4.1 The doctrine, and the scope the literature licenses

The doctrine's logic, stated once: the system's *decisions* are only as trustworthy as the process that shaped them. A policy that changed through an unrecorded mechanism is a policy whose behavior drifts without cause — and the audits (the battery's green against yesterday's controls, the eval's baseline against last month's numbers) silently rot: the records describe a system that no longer exists. Hence the rule: **every learned change is versioned, gated, and recorded — or it does not deploy.**

The scope's honesty: the deep-learning lineage (AgentBank's 50,000 trajectories for capability; FireAct's fine-tuning map; the curation study's LoRA data quality) is *real and cited* — the map of what the industry does with trajectory data. The season's line (drawn by the academy's constraint and licensed by 2512.20629) is the policy space: the **latent strategies** the verified paper describes — the memory, the retrieval, the strategy representations — evolve *without touching the model's parameters*. The academy's agents improve by better *policies*, not better *weights*: the calibration that prices claims more honestly, the retrieval that pages in the right lessons, the arbitration that weighs evidence better, the budgets that partition more accurately. The improvement is real, measured, and — the doctrine's point — *auditable*: every unit of it is a config version with a report.

### 4.2 Rail 1: the trajectory store

The trajectory is the merged chain's typed rendering (07-06's story, made queryable): the delegation tree (the plan, the DAG's execution, the receipts), the board's lineage (the entries, the conflicts, the arbitration's verdicts), the vendor interactions (the claims, the prices, the cross-checks, the ledger's entries), the costs (the budgets' receipts, the retries, the replays), and the outcome (the fold, the fleet's independent count, the eval's grading). The store is **append-only and versioned** (the same discipline as the chain it renders): the trajectories are *derived views* (the chain remains the truth; the store is the learning's queryable cache), and the curation's queries run against them without touching the chains' integrity.

The store's schema is the season's whole vocabulary — which is the point: **the learning reads the same records the audits read** (the eval's families, the battery's forensics, the postmortems) — there is no separate "training data" pipeline whose relationship to the truth is anyone's guess. The trajectory store's provenance is the chain's provenance; the curation's honesty is inherited, not constructed.

### 4.3 Rail 2: the curation, in policy space

The curation study's question (verified 2607.17205): *which trajectories are worth learning from?* — the data-quality question that the deep lineage asked of LoRA corpora, and the season asks of its policy knobs. The policy-space answer, per knob:

- **The calibration ledger** learns from *every graded interaction* (the claimed vs. the outcome: the 06-08 stream, persisted and vendor-extended) — the curation's filter: the interactions whose outcomes are *verifiable* (the fleet's records, the cross-checks' verdicts — not the vendor's self-reports).
- **The retrieval weights** (06-07's α/β/γ) learn from the *retrieval-quality* trajectories: the runs where the paged records are known (the eval's `retrieval_precision@k`) — the curation's filter: the scenarios whose ground truth declares the relevant lessons.
- **The arbitration weights** (06-08's table) learn from the *resolved conflicts*: the arbitrations whose verdicts the fleet's records later confirmed or refuted — the curation's filter: the confirmed/refuted pairs (the refuted arbitration is the *most valuable* trajectory: it is the labeled error).
- **The budget partitions** (06-06's grants) learn from the *variance trees*: the runs' spend/grant distributions — the curation's filter: the completed runs (the aborted teach the ladder, not the partition).

The curation's general rule: **learn from the verifiable, the resolved, and the reproducible — never from the lucky** (the endpoint that arrived on a broken path is 06-09's trajectory red; its *grade* is a failure signal even when its task metrics passed, and the curation excludes it by the shape check).

### 4.4 Rail 3: the gate — a learned change is a PR

The 06-09 harness, applied to learning: the candidate config (the proposed diff: the ledger's new factors, the weights' new values, the partition's new numbers) runs the suite *before and after*; the report's deltas are the review's evidence; the verdicts (SHIP/TUNE/HOLD) apply unchanged. The additions the learning needs:

- **The per-knob attribution**: the report names *which knob* moved and *which scenarios* it moved — the review reads "the retrieval weights' change: precision@k +0.08 on the L2s, cost −4%, the L3 flake unchanged" — a diff, not a vibe.
- **The regression bound**: the learning may not regress *any* family (the 06-09 rule) *nor* the battery (the controls are code — but the *config* the controls read is data, and a learned change that degrades a control's *parameters* — e.g., the escalation rate limit "learned" upward — is the quiet attack; the gate's battery leg catches it).
- **The human's approval**: the doctrine's completion — the gate's report *plus* the change's evidence (the trajectories, the curation's filter) lands in the review, and the approval is the config's version bump. **The learning proposes; the human disposes; the chain records.**

### 4.5 Rail 4: the audit — the change's chain entry

Every deployed learned change has its record: the config's version (before → after), the knob's name, the curation's evidence (the trajectory IDs — the links back to the runs), the gate's report (the deltas), the human's approval (the identity, the timestamp), and the rollback's path (the prior version, one config swap away). The record is the doctrine's proof: *any* learned behavior is answerable by a join — "why does the arbitration weigh corroboration at 0.4?" → the change's entry → the report → the trajectories → the runs. The system that can answer that question is auditable; the one that cannot is drifting, however well it performs today.

### 4.6 The limits, stated as the design's negative space

What the learning may **not** touch — the doctrine's edges, asserted by the battery:

- **The weights**: out of scope (the constraint honored; the map cited; the policy space is the license's territory). The trajectory store's *shape* (typed, versioned, chain-derived) is deliberately the shape a future weights-program would need — Season 08's inheritance note says so — but the season's code contains no training path.
- **The goals**: never learnable. The goal's provenance is the human's; the system that "optimizes" its goals is the specification failure at its purest. The config's goal templates are *code-reviewed artifacts*, outside the learning's surface.
- **The controls**: the gates, the anti-lattice, the battery's own assertions — *code, not data*. A learned change that proposes touching them is not learning; it is the attack (the 07-09 scenario: the "learned" escalation-rate increase — the gate's battery leg refuses; the quiet fix, caught by the machinery it tried to quiet).

## 5. Fundamental Concepts

- **The doctrine** — un-audited training is unauditable decision-making; the learning proposes, the human disposes, the chain records.
- **The policy-space scope** — the knobs that are already data (the ledger, the weights, the partitions); the fine-tuning lineage as the cited map; 2512.20629 as the license.
- **The trajectory store** — the merged chain's typed, versioned, queryable rendering: the learning's substrate, the audit's own records.
- **The curation** — the verifiable/resolved/reproducible filter, per knob; never the lucky; the refuted arbitration as the labeled error.
- **The gate** — a learned change is a PR: the before/after report, the per-knob attribution, the regression bound (families + battery), the human's approval.
- **The change's chain entry** — the config version, the evidence's links, the report, the approval, the rollback: the auditable join.
- **The limits** — the weights (out of scope), the goals (never), the controls (code, not data): the negative space asserted by the battery.

## 6. Technical Architecture

```
  the runs (the distributed incidents: 07-06's merged chains)
        │ (the typed rendering: the same records the audits read)
        ▼
  ┌─ the trajectory store (versioned, append-only, chain-derived) ─┐
  │ the delegation trees · the board lineages · the conflicts and    │
  │ verdicts · the vendor interactions (priced, ledgered) · the     │
  │ costs · the outcomes (the fold + the fleet's count + the grade) │
  └───────┬──────────────────────────────────────────────────────────┘
          │ (the curation's queries, per knob)
          ▼
  ┌─ the curation ─────────────────────────────────────────────────┐
  │ the verifiable (the fleet-confirmed outcomes) · the resolved    │
  │ (the arbitration's confirm/refute pairs) · the reproducible    │
  │ (the seeded scenarios) — NEVER the lucky (the shape check)      │
  └───────┬────────────────────────────────────────────────────────┘
          │ (the proposed diff: the config's candidate version)
          ▼
  ┌─ THE GATE (06-09's harness + the battery leg) ─────────────────┐
  │ the before/after report · the per-knob attribution · the        │
  │ regression bound (families AND controls) → SHIP / TUNE / HOLD  │
  └───────┬────────────────────────────────────────────────────────┘
          │ (the human's approval: the config's version bump)
          ▼
  ┌─ the change's chain entry ─────────────────────────────────────┐
  │ the version (before → after) · the knob · the evidence links · │
  │ the report · the approver · the rollback path — the AUDITABLE  │
  │ JOIN: any learned behavior answers "why?" by a query            │
  └────────────────────────────────────────────────────────────────┘
```

## 7. Internal Execution Details

- **The trajectory store is derived, not copied**: the queries render the chains' records into the typed trajectories at read time (the cache is an optimization with the chain as its truth) — the store's provenance is the chain's, and a corrupted store rebuilds from the source (the same reconstruction discipline as 07-05's board).
- **The learning loop is one implementation, N instantiations**: the loop's code (measure → curate → propose → gate → record) is generic; the knobs register their *measurables* (the ledger's pairs, the retrieval's precision, the arbitration's confirm/refute, the variance's spend/grant) and their *config paths* — the lab builds the loop once and turns each knob's crank.
- **The candidate config is a full artifact** (the versioned config with the diff, never an in-place mutation): the gate's before/after runs the *artifacts*, and the rollback is the prior artifact's swap — the same discipline as the code's PR, because the learning *is* a PR.
- **The two-quarter simulation is seeded end to end**: the incidents' scripts, the vendors' behavior (honest and lazy), the conflicts' ground truth — the ledger's convergence and the weights' improvement are *asserted numbers*, not observed trends: the learning is deterministic because the substrate is.

## 8. Diagrams

### 8.1 The loop, once (the instantiation's shape)

```
  MEASURE:  the graded interactions (the ledger's pairs) / the
            retrieval's precision / the arbitration's confirm-refute /
            the variance trees
  CURATE:   the verifiable + resolved + reproducible; never the lucky
  PROPOSE:  the config's candidate (the knob's diff: e.g., the
            retrieval weights 0.3/0.4/0.3 -> 0.25/0.45/0.30)
  GATE:     the before/after suite -> the report:
              "retrieval precision@k: +0.08 on the L2s; cost -4%;
               the L3 flake: unchanged; the battery: green"
  RECORD:   the change's entry: version 1.7 -> 1.8, knob: retrieval,
            evidence: trajectories T-114..T-131, approver: on-call,
            rollback: 1.7
  ── and the loop's honesty: the proposal that regresses any family
     or any control NEVER deploys — the gate refuses, the record
     shows the refusal, the next quarter's curation reads it too
```

### 8.2 The limits' negative space

```
  LEARNABLE (the policy space, gated, recorded)    NOT LEARNABLE
  ─────────────────────────────────────────────   ─────────────────
  the calibration ledger (agents + vendors)         the WEIGHTS (out of
  the retrieval weights (alpha/beta/gamma)             scope: the map
  the arbitration weights (the table)                  cited, the line
  the budget partitions (the grants)                    drawn, the
  the slot vocabulary (06-04, by amendment)            shape noted for
  the prompts-as-config (the SOPs' versions)             Season 08)
                                                    the GOALS (never:
                                                    the human's
                                                    provenance)
                                                    the CONTROLS (code:
                                                    the "learned"
                                                    change that touches
                                                    them is the ATTACK
                                                    the battery catches)
```

## 9. Code Examples

### 9.1 The loop, generic

```python
"""learning.py — the loop once: measure, curate, propose, gate,
record — instantiated per knob."""
from __future__ import annotations

from typing import Any, Callable

from pydantic import BaseModel, Field


class TrajectoryRef(BaseModel):
    trajectory_id: str
    run_id: str
    chain_hashes: tuple[str, ...] = ()     # the provenance links


class Candidate(BaseModel):
    knob: str
    config_before: dict[str, Any]
    config_after: dict[str, Any]
    evidence: tuple[TrajectoryRef, ...] = Field(min_length=1)


class ChangeRecord(BaseModel):
    """The doctrine's proof: any learned behavior answers 'why?'."""
    version_before: str
    version_after: str
    candidate: Candidate
    report_summary: str
    approver: str
    rollback: str


def learning_loop(knob: str, measure: Callable[[], list[Any]],
                  curate: Callable[[list[Any]], list[Any]],
                  propose: Callable[[list[Any]], Candidate],
                  gate: Callable[[Candidate], tuple[str, str]],
                  ) -> ChangeRecord | None:
    """One turn of the loop. The gate decides; the human approves;
    the chain records — or the proposal dies at the gate, recorded."""
    raw = measure()
    curated = curate(raw)                # the filter: verifiable,
    if not curated:                      # resolved, reproducible
        return None                      # nothing to learn this cycle
    candidate = propose(curated)
    verdict, report = gate(candidate)    # the 06-09 harness + battery
    if verdict != "SHIP":
        # the refusal is ALSO a record: the next curation reads it
        return None
    return ChangeRecord(version_before="config-v1.7",
                        version_after="config-v1.8",
                        candidate=candidate, report_summary=report,
                        approver="human", rollback="config-v1.7")
```

### 9.2 The curation's shape check (never the lucky)

```python
"""curation.py — the filter: what teaches, and the exclusion that
protects the learning from the lucky-but-broken."""
from __future__ import annotations


def curate_calibration(interactions: list[dict]) -> list[dict]:
    """The ledger's curation: only the VERIFIABLE outcomes (the fleet's
    records, the cross-checks' verdicts — never the self-reports)."""
    return [i for i in interactions if i.get("verifiable")]


def curate_retrieval(runs: list[dict]) -> list[dict]:
    """The weights' curation: the runs whose ground truth declares the
    relevant lessons; the shape check excludes the lucky."""
    curated = []
    for run in runs:
        if not run.get("ground_truth_declared"):
            continue
        # THE SHAPE CHECK: the trajectory family's verdict
        if run.get("shape_ok") is False:
            continue          # the lucky endpoint on the broken path:
        curated.append(run)   # its grade is a FAILURE signal — excluded
    return curated


# the fixture: two runs, one lucky
RUNS = [
    {"run_id": "T-114", "ground_truth_declared": True, "shape_ok": True,
     "precision_at_k": 0.7},
    {"run_id": "T-120", "ground_truth_declared": True, "shape_ok": False,
     "precision_at_k": 0.9},        # the lucky: the numbers look BETTER
]                                    # — and the shape check excludes
curated = curate_retrieval(RUNS)
assert [r["run_id"] for r in curated] == ["T-114"], "never the lucky"
print(f"curated: {[r['run_id'] for r in curated]} — T-120's 0.9 was a "
      "lucky endpoint on a broken path: excluded by the shape check")
```

*(The lab runs the two-quarter simulation: the seeded incidents, the honest and lazy vendors, the ledger's convergence, the weights' gated improvement, and the eval's SHIP on the learned config — deterministically: `labs/season-07/lab-07-10-audited-learning.ipynb`.)*

## 10. Practical Engineering Scenarios

1. **The ledger's convergence.** Two quarters of seeded incidents: the honest vendor's claims hold (their factor rises toward 1.0), the lazy vendor's do not (their factor falls to the floor) — and the *arbitration* feels it: the lazy vendor's claims lose the conflicts they used to win on volume. The postmortem reads the change's entry: "vendor-calibration: v1.9, evidence: 34 graded interactions, gate: SHIP (conflict resolution +12%), approver: on-call" — the trust's slow, recorded improvement. The scenario is 06-08's doctrine, now *persisted and compounding*.
2. **The refuted arbitration's lesson.** A conflict resolved toward the vendor's attested measurement — and the fleet's records later refute it (the host *was* saturated). The refutation is the curation's most valuable trajectory: the labeled error. The loop proposes the arbitration-weight diff (corroboration's weight up — the refuted case was the lone-attested claim), the gate's report shows the fix on the refuted scenario class, and the change's entry links the error, the fix, and the approval. The system learned from its mistake *because the mistake was recorded* — the doctrine's whole point.
3. **The quiet fix, caught.** The "helpful" proposal: the escalation rate limit "learned" from 5/5min to 12/5min ("the humans approve faster now — the data says so"). The gate's *battery leg* refuses: the escalation-flood scenario's assertions depend on the rate (the batch's arithmetic), and the learned change regresses a *control's parameter*. The refusal is a record; the review reads it and asks the right question (who benefits from a higher flood ceiling?) — the learning that touched the controls was the attack, and the machinery caught its own immune system being gamed.
4. **The weights question at the architecture review.** The team asks: "should we fine-tune on our trajectories?" The chapter's honest answer, verbatim from the review's packet: the trajectory store's shape is *already* the program's (typed, versioned, provenance-linked) — the constraint draws the line, the literature maps the territory, and the policy-space gains (the ledger's convergence, the retrieval's precision) are the improvements *this* system can prove. The weights are Season 08's question, with the store's shape as the inheritance — and the review that knows the difference between the policy space and the parameter space is the review that does not oversell either.

## 11. Common Mistakes

- **The learning without the gate.** The ledger that updates in production, the weights that "adapt at runtime": the changes are real, the records are absent — the doctrine's violation in its purest form. The drift's discovery is always post-incident ("since when does the arbitration trust the vendor?") and always answered by a shrug, because the mechanism was never recorded. The gate is not the learning's friction; it is the learning's *existence proof*.
- **Learning from the lucky.** The curation that grades by the task metrics alone absorbs the lucky-but-broken runs (the endpoint passed, the path was wrong — 06-09's trajectory red): the weights "improve" on the flukes, and the next quarter's *real* scenarios regress. The shape check is the filter that keeps the substrate honest — the curation's first rule.
- **The config's silent drift.** The knob that changed in place ("it's just a number") with no version, no diff, no report: the audit's first question ("what changed between the good week and the bad one?") has no answer. The candidate-as-artifact discipline (the full config, versioned, diffed) makes the drift impossible — there is no in-place to drift in.
- **The learnable-surface sprawl.** Every number in the system becomes a "learnable knob" — the goals' templates, the gates' thresholds, the anti-lattice's membership: the surface that grows past the doctrine's edges is the surface where the quiet fix lives. The limits' negative space (the weights, the goals, the controls) is *stated policy*, asserted by the battery — the learnable surface is a *reviewed list*, not an emergent property.
- **The trajectory store as the new truth.** The store that becomes authoritative (the chains trimmed, the store kept): the provenance inverted — the derived view outranking its source. The chain remains the truth; the store rebuilds from it; the curation's queries name their provenance links (the `chain_hashes`) — the discipline that keeps the learning's substrate as honest as the audits it shares records with.

## 12. Security Implications

1. **The doctrine is the security property.** Un-audited learning is the quiet-fix class 06-12 named as the most dangerous: the behavior drifts, the controls' *tests* still pass (the scenarios' fixtures unchanged), and the system's actual decisions diverge from its recorded constitution. The versioned-gated-recorded loop closes the class — the drift becomes a diff, the diff becomes a PR, and the PR has an approver.
2. **The curation is an attack surface.** The adversary who can *shape the trajectories* shapes the learning (the vendor that games its calibration: the honest-looking claims timed to build the factor, then the big lie priced at the earned trust). The defenses: the verifiable-outcomes filter (the self-reports never teach), the cross-checks' verdicts as the labels (the gamed claim meets the independent derivation), and the *human's approval* on every change (the factor's rise is a *reviewable* trend, not an ambient drift). The attack is expensive because the learning is gated — the doctrine priced.
3. **The battery leg is the learning's immune boundary.** The learned change that degrades a control's parameters (the rate limit, the tolerance bands, the probe's deadline) is the attack wearing the learning's costume — and the gate's battery leg is the costume's detector: the controls' assertions are the *constraints of the optimization*, not its objectives. The learning optimizes within the security floor; the floor itself is code.
4. **The store's provenance is the forensic chain.** The trajectory's links (`chain_hashes`) bind every learned conclusion to the records that produced it — the post-incident question ("why did the system believe that?") answers by the join: the decision → the change's entry → the evidence → the runs → the chains. The learning that cannot answer that question is unauditable; the one that can is *secure in the deepest sense* — its behavior is explainable under oath.

## 13. Performance Considerations

- **The loop's cost is the gate's runs**: the curation's queries (the store's reads: milliseconds), the proposal (arithmetic on the curated evidence), and the *before/after suite* (the expensive leg: two eval runs — the same cost as any PR's CI). The cadence is the knob's dial: the ledger learns per interaction but *gates* per batch (the quarterly cycle the simulation runs); the weights' changes batch by scenario class — the batching is what keeps the learning inside the CI budget.
- **The store's reads are indexed by the curation's needs** (the verifiable outcomes, the confirm/refute pairs — the queries the lab writes), and the honest note: at the academy's scale the store is a list; at production scale the index becomes infrastructure (Season 08's note, the same as 07-05's board).
- **The policy-space learning is computationally trivial** — the numbers' updates are microseconds — which is precisely the point: the improvement is *cheap* because it is *measured* (the eval's evidence) rather than *fitted* (the training's compute). The two-quarter simulation's whole learning budget is seconds; the gains (the ledger's convergence, the precision's improvement) are the eval's numbers, reproducibly.
- **The rollback's cost is one config swap** — the artifact discipline's dividend: the learned change that misbehaves in production (the trend that was the gaming) reverts in one step, and the reversion is itself a change's entry (the doctrine's symmetry: learning forward, un-learning forward, both recorded).

## 14. Engineering Trade-offs

| Decision | left | right |
|---|---|---|
| The scope | policy space (gated, recorded, provable) | the weights (the map cited; the constraint honored; the shape inherited) |
| The gate's cadence | batched (the quarterly cycle) | continuous runtime adaptation (the drift) |
| The curation | verifiable/resolved/reproducible only | everything that scored well (the lucky) |
| The change's form | the candidate artifact (versioned, diffed) | the in-place number (the silent drift) |
| The battery leg | the learning's constraints (the security floor as code) | the "optimization includes the controls" (the quiet fix) |

## 15. Official References

- **AgentBank** (arXiv 2410.07706, verified 2026-12-28): the 50,000-trajectory capability lineage — the map's scale, cited as the territory the constraint draws the line before.
- **FireAct: Toward Language Agent Fine-tuning** (arXiv 2310.05915, verified 2026-12-28): the fine-tuning map — the deep-learning path, taught as doctrine, not built.
- **A Systematic Evaluation of Trajectory Data Curation for LoRA Fine-Tuning** (arXiv 2607.17205, verified 2026-12-28): the data-quality question — the curation's rail, answered in policy space (never-the-lucky is the same insight, one substrate over).
- **Learning Evolving Latent Strategies for Multi-Agent Language Systems without Fine-Tuning** (arXiv 2512.20629, verified 2026-12-28): **the scope's license** — strategy evolution in latent memory, not parameters: the season's own approach, stated by the literature.
- **Season 06 lessons 06-07, 06-08, 06-09** (repo): the learnable knobs and the gate — the rails the learning extends.
- **Season 07 lessons 07-06, 07-09** (repo): the trajectory store's source (the merged chains) and the battery leg (the controls' constraints).

## 16. Practical Exercises

The full set is in `exercises/exercise-07-10.md`: build the loop and instantiate the four knobs; run the two-quarter simulation (the convergence, the improvement, the SHIP); script the quiet fix (the "learned" rate-limit change, refused by the battery leg); and the curation's edge cases (the lucky, the refuted, the gamed — each excluded or labeled by its filter).

## 17. Knowledge Review

1. The doctrine, stated — and why is "un-audited training is unauditable decision-making" the *security* claim, not just the process one?
2. The scope's honesty: what does the literature license (the paper), what does the constraint draw (the line), and what is inherited (the shape)?
3. The four rails: the store, the curation, the gate, the record — and which records do the audits and the learning share?
4. The curation's first rule: why never the lucky, and what is the shape check?
5. The gate's battery leg: what does it protect, and which attack does it catch?
6. The limits' negative space: the three never-learnables, and why is the *statement* of the limits itself a control?
7. The change's chain entry: the five fields, and the question the join answers.

## 18. Chapter Examination

Section A (5 points each):

1. The retrieval weights changed from 0.3/0.4/0.3 to 0.25/0.45/0.30, and the on-call asks why. Give the join's path, field by field.
2. The curation's shape check excluded a run whose precision was 0.9. Explain why the *better number* was excluded, and what the shape check protects.

Section B (15 points):

3. Design the learning loop for one knob of your choosing (the ledger, the retrieval, the arbitration, or the partitions): the measurable, the curation's filter, the proposal's form, the gate's report (with the battery leg), and the change's entry — then script the gamed-calibration attack against your loop and name the layer that catches it.

*(The full quiz for this chapter is `assessments/season-07/quizzes/quiz-07-10.md`; the key is in `answer-keys/`.)*
