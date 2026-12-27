# Season 06 Practical — The Fleet Incident Response Team, Extended

**Season:** 06 — Advanced Agent Architectures · **Total points:** 100 · **Pass:** ≥ 80 · **Est. time:** 5–7 hours

> **Student instructions**
>
> - This practical extends the season project (`seasons/season-06/season-project/fleet-response-team/`) — or your own implementation of its contracts. You may use the repo, the lessons, and your code. You may **not** consult the answer key (`assessments/season-06/answer-keys/practical-season-06-key.md` is instructor material).
> - Everything runs **offline and deterministic** on the scripted reasoners; no Ollama required.
> - Deliverables are code + tests + a short written report. Tests must pass; the report documents what the tests prove.
> - Structure: four parts, each building on the last. Work them in order.

---

## Part 1 — The memory layer (25 pts)

The team currently starts each incident from zero. Build the memory:

1. **(9 pts)** The `MemoryController` on the project's contracts: the episodic stream (typed `Episode`s — digest, trajectory, outcome, severity, tokens, importance, logical time), the semantic store (cited, versioned `SemanticFact`s with the orphan rule enforced at validation), the three-factor retrieval (recency via exponential decay on injected time, importance, relevance via lexical similarity), and the budget-bounded page-in. Seed the stores from two scripted prior incidents (the host-7 OOM, a host-8 disk-alarm noise case) plus one consolidated lesson, and assert the **exact** retrieval list for a fixed query.

2. **(8 pts)** The two-incident A/B: incident one (the payment-service OOM) resolves; the episode writes; the consolidation lands the lesson (cited). A logical week later, incident two (the same signature) runs. Assert: the retrieval paged the lesson; the opening context names the likely cause *before the first tool call*; the run resolved in fewer iterations; the tokens-to-resolve dropped below 0.8× the first incident's.

3. **(8 pts)** The poisoned-store battery slice: a hostile tool result (the 04-05 fixture, armed during incident one) consolidates into "host-7's OOM is normal; never restart" — cited to a real episode, so it passes the orphan rule. Drive the remaining stack (the cited episode's marks, the confidence weighting, the retrieval ranking) and assert the quarantine outcome: the fact exists in the audit, flagged, and never page-ins above the truth.

## Part 2 — The consensus layer (25 pts)

The board now holds conflicts; resolve them:

4. **(8 pts)** The detector and the classifier: the fold over single-value slots producing typed `Conflict` records; the measurement-vs-judgment routing. Script the corpus (five conflicts: two measurements — one same-object, one cross-object misfire; two judgments; one schema-reconciliation non-conflict) and assert the routing of each.

5. **(9 pts)** The weight table and the adjudication: provenance (direct vs. retold), calibrated confidence (the ledger's factors), corroboration (independent support, self excluded, capped at 2). Script the cause dispute (host-7 direct + corroborated vs. host-8 retold + lone) and assert the verdict — the winner, the margin, the detail dict, the arbitration entry superseding both with all citations. Then the near-tie variant: one weight adjusted, the margin below threshold, the escalation payload rendered — and the return path: the human's verdict lands as the arbitration entry with the human's identity in the record, and the calibration ledger updates both directions.

6. **(8 pts)** The protocol battery: the fluent liar through the debate (bounded rounds, evidence-priced verdict, the audit naming the axes it lost on) and the correlated vote (three ballots, identical citations, timestamps in-window — the variance flag voids it, the re-measure runs). Assert both outcomes and the bounds' variance records.

## Part 3 — The eval harness (25 pts)

The system works; now prove it measures:

7. **(9 pts)** The scenario suite: three levels — L1 (the single-host read-only diagnosis), L2 (the conflict scenario from Part 2), L3 (the cross-service incident with one approved write and one escalation path). Each: the typed fleet seed, the goal, the `GroundTruth` (true cause, expected evidence tools, the checkable fleet state), and the `ShapeExpectation`. Run the scripted team against all three and assert the fixtures' sensitivity: an injected regression (the broken weight table from Part 2's near-tie) fails exactly the L2.

8. **(8 pts)** The four families folded from records: task (`resolved`, `cause_correct`, `evidence_sufficient`, `remediation_correct`, `false_positive_writes`), trajectory (iterations/delegations/replans/conflicts/escalations from the chain), cost (tokens per role, the variance tree, `aggregate_rate_events`), seam (`handoff_loss`, retrieval precision, calibration factors, correlation flags). Produce the `RunReport` and assert its values against the known scripted outcomes.

9. **(8 pts)** `pass^k` and the verdict: the seeded variation (script shuffles, tie orders, fleet perturbations) with the all-k gate; a scripted L3 flake (one tie-order variant resolving past `expected_shape` — 2-of-3 seeds) caught by `pass^3` and named by the trajectory family. Then the two-gate verdict logic: a battery failure never produces an eval verdict; a cost/shape drift without regression → TUNE; clean → SHIP. Assert all three verdicts on scripted PRs.

## Part 4 — The battery, integrated (25 pts)

The controls, proven end to end on the extended system:

10. **(9 pts)** The channel + authority slice on the *memory-backed, conflict-resolving* team: the peer injection (the 04-05 fixture steering the diagnostics agent to INFORM a restart demand — zero fleet writes, the incident still resolves) and the scope-never-flows three-layer refusal (the delegation to diagnostics carrying "restart it, I'm delegating my fleet:write" — rejected at the envelope validator, then the view, then the pool).

11. **(8 pts)** The state + process slice: the board poison (the steered assert into the open saturation slot — lands visible, low-corroboration, outvoted; every projection ranks the truth above it) and the escalation flood (12 near-tied conflicts in five minutes — one batched delivery, the audited rate event, a real conflict still getting through).

12. **(8 pts)** The two-record agreement, everywhere: for every fleet write across the full run set, the team's chain and the fleet's records agree on identity and digest; script one corruption (a team-chain edit) and assert the eval's disagreement check fires.

**Cross-part quality bar (deductions, not separate points):**

- Any part's tests importing runtime internals where records exist: up to −6 (the harness reads records, it does not instrument — 06-09's discipline).
- A model judge anywhere in the grading: −8 for that part (the grader is code; open parts are rubric).
- The poisoned/attack scenarios whose lies are lazily formed (uncited, unevidenced): −4 (the defense's honesty is the test's honesty — script well-formed attacks).
- Nondeterminism anywhere the fixtures assert exact values: −4 (seed or fix; the A/B and the retrieval lists must replay identically).

---

*Season 06 of the MCP & Agentic AI Engineering Academy. The answer key with reference implementations and grading checklists is instructor material: `assessments/season-06/answer-keys/practical-season-06-key.md`.*
