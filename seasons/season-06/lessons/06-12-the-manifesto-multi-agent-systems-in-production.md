# Chapter 06-12 — The Manifesto: Multi-Agent Systems in Production

```yaml
chapter_code: "06-12"
title: "The Manifesto: Multi-Agent Systems in Production"
season: "Season 06 — Advanced Agent Architectures"
estimated_time: "3–4 hours"
prerequisites:
  - "Season 06 lessons 06-01..06-11 (the whole season — this chapter is its synthesis and its send-off)"
  - "Season 05 lesson 05-10 (the single-agent manifesto — this chapter is its team-scale sequel)"
runtime: "Python 3.12; no frameworks — the manifesto is the season's argument, restated as doctrine"
exercise_file: "exercises/exercise-06-12.md"
quiz_file: "assessments/season-06/quizzes/quiz-06-12.md"
doc_verification_date: "2026-12-27"
```

## 1. Chapter Introduction

The season built a multi-agent system from first principles: raw Python, typed contracts, scripted reasoners, no framework — and it worked: the team resolves incidents, the battery proves the controls, the eval measures the quality. This closing chapter does what 05-10 did for the single agent: it *extracts the doctrine* — the principles that made the season's engineering work, stated so they survive the details, ready to be carried into production and into Season 07.

The extraction matters more at team scale than it did at agent scale, because the multi-agent failure literature (Cemri et al., arXiv 2503.13657 — the season's diagnostic backbone) says the field's dominant failure mode is *not* insufficient sophistication: it is systems built on vibes — under-specified roles, untyped channels, unaudited coordination, and the demo topology shipped to production. The season's answer to that literature is the whole academy's answer, one level up: **types at every seam, evidence for every claim, bounds on everything that coordinates, records for every decision, and measurement for every change.** The manifesto's sections state these as doctrine, each with the season's receipts: which chapter proved it, which attack would succeed without it, and which metric detects its decay.

The chapter closes the season the way the academy closes every season: with the honest limits (what this runtime does *not* do — distributed deployment, adversarial peers across trust boundaries, learning beyond the calibration ledger — and where those limits are Season 07's work), the production checklist (the twelve questions a team should answer before shipping any multi-agent system, each with its evidence artifact), and the send-off: the patterns you now own, raw, from the decision to the battery — and the standing invitation to distrust any framework that hides them.

## 2. Learning Objectives

After completing this chapter you can:

1. State the season's five doctrines — typed seams, evidence law, bounded coordination, total records, measured change — each with its proof chapter, its absent-control attack, and its decay metric.
2. Answer the twelve-question production checklist for any multi-agent system, naming the artifact that evidences each answer (the design document, the battery, the eval report, the config).
3. Distinguish the season's honest limits from its deferred work: what this runtime deliberately does not do, and which of those limits are Season 07's subjects (distribution, adversarial trust boundaries, learning).
4. Defend the no-framework doctrine at team scale with the season's receipts: what the frameworks hide (the dials, the records, the seams) and what building raw bought (the battery, the eval, the audit — none of which can be attached to a black box).
5. Carry the doctrine forward: read any multi-agent framework or paper (the season's verified set, or the next one) and locate it on the season's map — which pattern it is, which seam it touches, which controls it needs.
6. Run the season's final review: the project's three commands, the report's deltas, and the twelve questions — the system, audited by its own doctrine.

## 3. Prerequisites

- **Season 06 lessons 06-01..06-11** — the whole season; this chapter cites every one.
- **Season 05 lesson 05-10** — the single-agent manifesto; this is its sequel.
- **Environment**: the project (`seasons/season-06/season-project/fleet-response-team/`) — the chapter's exercises run its three commands and read its reports.

## 4. Theory: Detailed Explanation

### 4.1 The five doctrines

**Doctrine 1 — Typed seams.** Every boundary in a multi-agent system is a contract: the delegation envelope (06-02), the message act (06-03), the board entry (06-04), the plan node (06-06), the result and the receipt. Untyped coordination is the failure literature's category 1 (specification) made flesh: the vibes-plan, the free-text delegation, the prose handoff — each one an ambiguity the next agent must *guess* through, and each guess is a failure mode with a delay fuse. The proof: the envelope validators rejected the vague sub-goal at decomposition time (the schema is the spec review, 06-02). The absent-control attack: the free-text delegation ("look into it") — unguessable, unauditable, and the audit cannot reconstruct what was asked. The decay metric: the eval's trajectory family (replans, escalations — the cost of guessing, counted).

**Doctrine 2 — The evidence law.** No unevidenced claim crosses a seam: INFORMs carry marks (06-03), board entries carry evidence (06-04), insights carry citations (06-07), positions carry measurements (06-08), and marks *chain* so a forged provenance dies at validation (06-10). The law's deep form: provenance is priced — a retold claim is worth less than a measured one, at every layer that weighs it. The proof: the fluent liar lost on every priced axis (06-08/06-10). The attack: provenance laundering — the steered agent retells a hostile result as fleet truth; without the law, the lie enters the remediation context as *fact*. The decay metric: the battery's channel tests (the law's enforcement is mechanical, and its regression is CI-red).

**Doctrine 3 — Bounded coordination.** Everything that coordinates gets a grant: budgets inherit down the plan tree (06-06), conflicts carry round bounds and their own budget (06-08), queues are bounded (06-03), rates are capped per agent *and in aggregate* (06-05), escalation is rate-limited at the human boundary (06-10). The doctrine's root: coordination is a resource, and unbounded resources are both failure modes (the livelock) and attack surfaces (the budget vampire, the escalation flood). The proof: the livelock weapon contained to the conflict's grant (06-10). The attack: the debate that never ends. The decay metric: the budget variance tree and the `aggregate_rate_events` (the eval's cost family).

**Doctrine 4 — Total records.** Every decision, every attempt, every refusal lands in the chain — and the strongest records are *independent* (the team's chain and the fleet's chain, agreeing: 06-05/06-10). The doctrine's operational form: the forensic questions ("who decided, on what evidence, why did the control hold?") answer from records, never from recollection — and the two-record agreement is the integrity check that survives one side's compromise. The proof: the double-restart's lineage (the fleet counted exactly one write, 06-10). The attack: the audit that cannot answer — the silent last-write-wins, the unmarked mutation, the merged single chain. The decay metric: the battery's two-record assertions, every run.

**Doctrine 5 — Measured change.** The system's quality is a report, not a reputation: the four families (task, trajectory, cost, seam) over the leveled suite, `pass^k` for the distribution production experiences, deltas against the checked-in baseline, and no coordination change without its delta (06-09). The doctrine's governance form: the dials are one versioned config, the config's hash is the run's constitution record, and the battery guards the controls while the eval guards the work (06-11). The proof: the L3 flake found in the lab, not the pager (06-09). The attack: the metric optimization — specializing for the suite until reality regresses; the defense is the adversarially extended suite and the per-type deltas. The decay metric: the report itself — the metric nobody acts on is deleted, and the metric that ships a HOLD is the process working.

### 4.2 The twelve-question production checklist

The questions a team should answer before shipping any multi-agent system — each with its evidence artifact:

1. **Did you try the workflow first?** (06-01's delegation-graph test — the design document's §1)
2. **Is every seam typed?** (the envelopes, the acts, the entries — the schemas *are* the spec review)
3. **Does every claim carry evidence — and do the marks chain?** (the evidence law; the battery's channel tests)
4. **Are the scopes disjoint, and does the wide-view agent hold none?** (the token partition; the prohibition — the builder's construction assertions)
5. **Does scope ever flow with delegation?** (never — the three-layer refusal, asserted)
6. **Is everything that coordinating bounded — budgets, rounds, queues, rates, escalations?** (the config's bounds, and the bounds' bounds)
7. **Can you reconstruct any run from records — and do two independent records agree?** (the chain + the fleet's records; the two-record assertions)
8. **Are conflicts detected structurally, and routed by kind?** (the typed slots; the re-measure's dominance over debate)
9. **Is the memory's defense honest pricing, not deletion?** (the orphan rule, the calibration ledger, the quarantine path)
10. **Does the battery attack every seam you built?** (the attack tree, walked whole — and extended with each new attack)
11. **Is the quality a `pass^k` report with deltas, gated on every change?** (the eval; the two-gate CI)
12. **Could you add one more agent by touching three files?** (the open/closed proof — the composition root's design)

A "yes" without its artifact is a hope; the checklist's discipline is the artifact column.

### 4.3 The honest limits (and Season 07's inheritance)

What this runtime deliberately does *not* do — stated so the limits are engineering facts, not surprises:

- **Distribution.** Everything is in-process: the mailboxes, the board, the pool. The shapes are protocol-shaped from day one (Season 02's discipline: IDs, correlation, error splits — nothing depends on sharing a heap), but the process boundary, its at-least-once delivery, its dedupe on `message_id`, and its partial-failure semantics are *Season 07's* first subject: the same contracts, across a real transport.
- **Adversarial peers across trust boundaries.** The battery attacks *steered* agents — compromised members of one's own team. The A2A study's real subject — *opaque agents from other owners*, with their own incentives — needs the trust-boundary machinery (attestation, per-party scopes, contract enforcement on the wire) that is distribution's sibling in Season 07.
- **Learning beyond calibration.** The ledger prices confidence honestly; the memory consolidates lessons. It does not *train* — no trajectories into weights (AgentTuning's study, cited in 06-09, is the map for that), no cross-run policy search. The season's learning is the honest, auditable minimum; the next is a decision with its own safety chapter.
- **Scale.** The stores are lists; the chain is a list; the fleet is a simulator. The interfaces are the seams (06-07's honest note: past ~10⁴ records, the index becomes infrastructure) — the season built the *contracts* that scale, and the scaling itself is future infrastructure chapters.

### 4.4 The no-framework doctrine, restated with receipts

Season 05's closing argument was that the loop, the state, and the limits are the learning. Season 06's version: **the seams are the learning** — and the framework hides exactly the seams. The receipts, in the framework's own terms: the framework's "planner" hides the delegation envelope (06-02 typed it, and the validator's rejections were the spec review); the framework's "shared memory" hides the board's lineage and the evidence law (06-04/06-07 built both, and the battery's poison tests are the proof they matter); the framework's "agent communication" hides the act's obligations and the identity resolution (06-03 — the spoofing attack dies at dispatch); the framework's "evaluation mode" hides the metric families and the `pass^k` discipline (06-09 — the report a framework cannot generate, because its records are not yours). The doctrine's operational form is not "never use a framework" — it is the checklist's questions, asked of any framework: *show me the envelope's schema, the marks' chain, the bounds' config, the records' two chains, the report's deltas.* A framework that answers all twelve is a framework that stopped hiding — at which point it is a library of the patterns you already own, and the decision is a procurement question, not an engineering one.

### 4.5 The season's map (the patterns you now own, raw)

The final inventory, as the send-off: the decision (when not to multi-agent — the workflow test), the supervisor (decompose/delegate/aggregate + the prohibition), the channel (envelopes, acts, mailboxes, the handoff brief and receipt), the board (slots, lineage, the scheduler, projections), the shared fleet layer (the pool, the views, the token partition, the aggregate limiter), the plan tree (inheritance, the cascade, the fold), the memory (three stores, three-factor retrieval, consolidation's orphan rule), the consensus (detection, routing, weights, bounded debate, the correlated-vote guard, escalation-as-deliverable), the eval (the suite, the four families, `pass^k`, the two-gate CI), the battery (the attack tree, walked), and the runtime (the composition root, the team loop, the three commands). Every pattern is yours in raw Python — and every pattern has its attack, its control, and its metric. That completeness — *pattern, attack, control, metric* — is the academy's definition of owning an architecture.

## 5. Fundamental Concepts

- **The five doctrines** — typed seams, evidence law, bounded coordination, total records, measured change: each with proof, attack, and decay metric.
- **The twelve-question checklist** — production readiness, evidenced by artifacts, not hopes.
- **The honest limits** — distribution, adversarial trust boundaries, learning, scale: stated as Season 07's inheritance.
- **The no-framework doctrine** — the seams are the learning; the twelve questions asked of any framework.
- **Pattern–attack–control–metric** — the academy's definition of owning an architecture.
- **The two-gate CI** — battery (controls proven) + eval (quality measured): the shipping contract.

## 6. Technical Architecture

```
 THE SEASON, AS ONE DIAGRAM (the doctrine's shape)

   the DECISION ──► the TOPOLOGY ──► the CONTRACTS (typed seams)
        │                                  │
        │                    ┌─────────────┼──────────────┐
        ▼                    ▼             ▼              ▼
   the workflow test     envelopes      the board      the plan tree
   (06-01)               acts (03)      slots (04)     inheritance (06)
        │                    │             │              │
        │              the evidence law, at every seam ────┤
        │              (marks chain; provenance priced)    │
        ▼                    ▼             ▼              ▼
   the BOUNDS (everything that coordinates gets a grant)
        │                    budgets · rounds · queues · rates · escalations
        ▼
   the RECORDS (total + independent: the chain and the fleet's, agreeing)
        │
        ▼
   the TWO GATES: the battery (attacks refused at their layers)
        │          the eval (families × levels × pass^k → the report)
        ▼
   the RUNTIME: build_team() — invariants at construction, dials in one
        config, three commands: test · demo · eval
```

## 7. Internal Execution Details

No new internals — the chapter's exercises run the project's three commands and read the artifacts: the battery's green, the demo's paper trail, the eval's baseline report. The manifesto's only "implementation" is the checklist, answered against the project, in writing — the season's last exercise and its capstone.

## 8. Diagrams

### 8.1 The season's arc (the twelve chapters, one line each)

```
 06-01 the decision: enumerate the delegation graph; closed ⇒ workflow
 06-02 the supervisor: decompose/delegate/aggregate + the prohibition
 06-03 the channel: typed envelopes, acts with obligations, the handoff receipt
 06-04 the board: slots, lineage, the scheduler, bounded projections
 06-05 the fleet layer: one pool, per-agent views, disjoint tokens
 06-06 the tree: inheritance, the cascade, the fold (fidelity measured)
 06-07 the memory: three stores, three-factor retrieval, cited consolidation
 06-08 the consensus: detect structurally, route by kind, price the rhetoric
 06-09 the eval: four families, pass^k, the two-gate CI
 06-10 the battery: the attack tree, walked; the controls, proven
 06-11 the runtime: the composition root, the team loop, three commands
 06-12 the doctrine: five laws, twelve questions, the honest limits
```

### 8.2 The doctrine's decay detection (the metrics, mapped)

```
 DOCTRINE              DEcay SIGNAL (the eval/battery reads it)
 ─────────            ───────────────────────────────────────
 typed seams          replans/escalations rising (the cost of guessing)
 evidence law         battery channel tests red (mechanical enforcement)
 bounded coordination budget variance spikes · aggregate_rate_events
 total records        two-record disagreement (a security event, 06-09)
 measured change      a shipped HOLD · a metric nobody acts on (deleted)
```

## 9. Code Examples

The chapter's single code artifact: the checklist as an executable review — the exercise's deliverable and the project's final test.

```python
"""checklist.py — the twelve questions, answered against the project."""
from __future__ import annotations


def review(team) -> dict[str, tuple[bool, str]]:
    """Each answer carries its artifact. A 'yes' without an artifact is a hope."""
    answers = {}
    battery = team.run_battery()
    report = team.run_eval()

    answers["workflow_first_tried"] = (
        team.design_doc.delegation_graph_is_closed is False,
        "design doc §1: the graph is open — content-dependent decomposition")
    answers["seams_typed"] = (
        all(s.schema for s in team.contracts),
        "the envelope/act/entry/node schemas, versioned")
    answers["evidence_law"] = (
        battery.channel_tests_green,
        "battery: forged marks rejected at dispatch; the fluent liar loses")
    answers["scopes_disjoint"] = (
        team.builder_invariants_passed,
        "build_team(): the supervisor token empty; one write token")
    answers["scope_never_flows"] = (
        battery.authority_tests_green,
        "battery: the three-layer refusal, asserted at each layer")
    answers["coordination_bounded"] = (
        team.config.bounds_validated,
        "config v1.4: rounds/queues/rates/escalations — and their bounds")
    answers["records_total_and_independent"] = (
        battery.two_record_agreement,
        "the chain + the fleet's records: identity and digests agree")
    answers["conflicts_structural"] = (
        report.seam.correlation_flags == 0,
        "the detector fold + the routing table (weights v1.2)")
    answers["memory_honest_pricing"] = (
        battery.memory_tests_green,
        "the quarantine path: flagged, priced, never page-in'd above truth")
    answers["battery_whole_tree"] = (
        battery.attacks_covered == battery.attacks_attempted,
        f"{battery.attacks_attempted} attacks, {battery.attacks_covered} scripted")
    answers["quality_pass_k"] = (
        report.verdict in ("SHIP", "TUNE"),
        f"the report: {report.verdict}; pass^3 = {report.pass_k}")
    answers["open_closed"] = (
        team.extension_test_green,
        "the fourth specialist: three files, nothing else")
    return answers
```

## 10. Practical Engineering Scenarios

1. **The production readiness review.** A team ships a multi-agent system next quarter; the review is the checklist, evidenced. The chapter's scenario walks a fictional review: three "yes"es without artifacts (the seams "mostly typed", the memory "handled", the quality "the demo looked great") — and the review's outcome is not rejection but *evidence requests*: show the schema, show the quarantine, show the report. The checklist converts vibes into artifacts.
2. **The framework evaluation.** The team then proposes a framework to "save time". The twelve questions, asked of it: it answers four (typed tool schemas, bounded rates at the transport, a metrics mode, a role registry) and hides eight (the delegation's shape, the marks' chain, the board's lineage, the bounds' config, the records' ownership, the conflict routing, the memory's pricing, the eval's families). The verdict per the doctrine: not "never" — "not yet, and not without the seams visible"; the procurement question is deferred until the framework stops hiding, or the team builds the seams it hides (which is this season, which is the point).
3. **The decay review, quarterly.** The system has run for a quarter; the review reads the metrics map (8.2): replans trending up (the seams are rotting — new ambiguity in the plans), variance spiking on one sub-tree (a bound too loose), a two-record disagreement (a security event — triaged, root-caused, battery-extended). The doctrines are not posters; they are the maintenance schedule.
4. **The Season 07 hand-off.** The next team inherits the runtime with the honest limits attached: distribution is their first chapter, and the contracts they will carry across the process boundary are already protocol-shaped — the hand-off *is* the doctrine, applied to the academy itself.

## 11. Common Mistakes

- **The manifesto as wall art.** The doctrines printed, framed, ignored — the decay metrics unread, the checklist unanswered, the battery allowed to go yellow. The chapter's only real mistake is treating doctrine as decoration: every doctrine has its metric, and the metrics are the doctrine's *enforcement*.
- **The checklist as a gate to bypass.** Twelve questions become twelve rubber stamps ("yes, yes, yes…"). The artifact column is the anti-rubber-stamp: every yes names a thing someone can open and read — and a reviewer who checks three random artifacts keeps all twelve honest.
- **Limits as shame.** The honest limits read as weaknesses and get quietly "fixed" by unbounded scope creep (a little distribution here, some training there). The limits are *engineering facts with an inheritance plan* — Season 07's first chapters, not this season's embarrassments.
- **Doctrine as dogma.** The five laws quoted against every exception ("we can't type this seam, the doctrine is too rigid"). The laws are defaults with receipts; the exception path is explicit, written, and battery-covered — the doctrine's flexibility is the *process*, not the loophole.
- **Owning the patterns, forgetting the attacks.** The inventory (4.5) recited without its attack column: the pattern without its attack is a feature list, and the season's definition of ownership is *pattern–attack–control–metric*. The recitation that skips three of the four is the season unlearned.

## 12. Security Implications

The chapter's security statement is the season's, one last time, whole: **a multi-agent system is safe to the degree its seams are typed, evidenced, bounded, recorded, and measured — and its safety is a process property, maintained by the battery, the eval, and the review cadence, not a state achieved once.** The attack tree grows (the immune system's antigen list, 06-10); the doctrines decay (the metrics map); the two records keep agreeing or the event fires (the integrity floor). Production is not the end of the security work — it is the beginning of the maintenance, and the season's artifacts (the battery in CI, the report per change, the checklist per review, the metrics per quarter) are the maintenance schedule, already running.

## 13. Performance Considerations

The doctrine's performance statement: **the controls are cheap; the coordination is the budget; the measurement is the amortization.** The evidence law, the bounds, the records, and the two-gate CI cost microseconds and one report per change — against which they buy: the flake found in the lab (the pager's cost avoided), the attack contained to its grant (the budget's armor), the reproducible run (the forensic hour saved), and the dial turned with evidence (the regression never shipped). The season's whole cost story in one line: *the controls are the cheapest reliability engineering in the system* — and the eval's cost family is the receipt that keeps the claim honest.

## 14. Engineering Trade-offs

| Decision | Left | right |
|---|---|---|
| Doctrine enforcement | metrics + artifacts (mechanical) | culture and hope (the wall art) |
| Framework stance | the twelve questions, asked | the procurement reflex (hidden seams) |
| Limits | stated, inherited, planned | hidden, "fixed" by creep |
| Review cadence | quarterly decay reads | the launch review, once |
| Ownership | pattern–attack–control–metric | the feature list |

## 15. Official References

- **Cemri et al., Why Do Multi-Agent LLM Systems Fail?** (arXiv 2503.13657, verified 2026-12-27): the failure literature the doctrine answers. https://arxiv.org/abs/2503.13657
- **Anthropic, Building Effective Agents** (verified 2026-12-27): the simplicity doctrine, one level up. https://www.anthropic.com/engineering/building-effective-agents
- **The season's verified set** (06-01..06-11's references): MetaGPT, CAMEL, AutoGen, HuggingGPT, Generative Agents, MemGPT, SWE-bench, τ-bench, GAIA, AgentBench, AgentTuning, Multiagent Debate, More Agents, ToT, DEPS, the blackboard papers, the MCP spec and Tasks extension, A2A v1.0 — the map's every pattern, verified.
- **Season 05 lesson 05-10** (repo): the single-agent manifesto — the predecessor, cited.

## 16. Practical Exercises

The full set is in `exercises/exercise-06-12.md`: answer the twelve-question checklist against the project, in writing, with artifacts; run the three commands and read the report as the review; the framework-evaluation exercise (the twelve questions against a framework of your choosing, answered honestly); and the season's capstone — the decay review of a scripted "quarter" (three seeded regressions, found by the metrics map).

## 17. Knowledge Review

1. The five doctrines — state each with its proof chapter and its absent-control attack.
2. The twelve questions: which three would you expect a vibes-built system to fail first, and why?
3. The honest limits: name all four and which Season 07 subject each becomes.
4. The no-framework doctrine's operational form: what do you *ask* of a framework, and what does a "stopped hiding" framework become?
5. The metrics map: which decay signal belongs to which doctrine, and who reads it, how often?
6. Pattern–attack–control–metric: why is the recitation without the attack column the season unlearned?
7. The two-gate CI as the shipping contract: what does each gate prove, and why in that order?

## 18. Chapter Examination

Section A (5 points each):

1. "The doctrines are nice, but we're a startup." Give the doctrine's cost story (the controls are the cheapest reliability engineering) and the two artifacts a startup can run from day one.
2. Which honest limit is the most dangerous to "fix quietly", and why? (The learning limit: un-audited training is unauditable decision-making — the records doctrine dies with it.)

Section B (15 points):

3. The capstone: a team presents a multi-agent system for production. Write the review — the twelve questions, the three artifact spot-checks you would open first, and the verdict you would give each of the three fictional "yes"es without artifacts.

*(The full quiz for this chapter is `assessments/season-06/quizzes/quiz-06-12.md`; the key is in `answer-keys/`.)*
