# Answer Key — Quiz 06-08

**Chapter:** 06-08 Conflict Resolution and Consensus · **Total:** 100 points · **Pass:** ≥ 80
**Lesson:** `seasons/season-06/lessons/06-08-conflict-resolution-and-consensus.md`

---

## Section A — Multiple Choice (5 points each)

### Q1 — Correct: B

**Why:** Conflict is what independent verification *produces* — two contexts measuring or judging independently disagree sometimes, and that disagreement is evidence the redundancy was real. The never-disagreeing team is the diagnostic: either the agents share one context (no independence — the buy was fake) or the conflicts are being suppressed (silent last-write-wins). **Lesson:** 06-08 §1, §4.1.

### Q2 — Correct: B

**Why:** The routing decides the mechanism, and the mechanisms differ by ~an order of magnitude in cost *and* in epistemics: the re-measure produces evidence; the debate produces opinions about evidence. A measurement conflict is settled by one fresh tool call — routing it to debate pays ~10⁴ tokens for what ~10³ would have decided *better*. **Lesson:** 06-08 §4.2, §13.

### Q3 — Correct: A

**Why:** Provenance: a directly-measured claim outranks a retold one (each hop is interpretation risk — the marks say how many); calibrated confidence: the ledger tracks each agent's claimed-vs-outcome history and discounts the over-confident; corroboration: independent entries pointing the same way — the strongest signal, and the hardest for a steered peer to fake (it would need to corrupt two independent evidence chains). **Trap:** D is 06-07's retrieval factors — a different three-term function for a different problem.
**Lesson:** 06-08 §4.3.

### Q4 — Correct: B

**Why:** Debate does not *find* truth; it prices disagreement — its honest caveat is that it amplifies articulateness, which is orthogonal to correctness. Its best use is the near-tie where a rebuttal surfaces a *measurable* flaw (the log-slice window): the conflict reroutes to the re-measure, and the debate's transcript is cited in the verdict — the discovery is the value, not the eloquence. **Lesson:** 06-08 §4.4, §10.3.

### Q5 — Correct: B

**Why:** Voting's own literature conditions (Li et al., verified 2026-12-27): independence and checkability. Agent teams violate independence structurally (shared board, fleet, prompt family → correlated errors voting confidently together), and open-ended judgments violate checkability (no ground truth → majority = fashion). The guards: corroboration weighting on ballots + the variance check on suspicious unanimity. **Lesson:** 06-08 §4.5, §10.4.

### Q6 — Correct: B

**Why:** The escalation rung is the protocol admitting its own limits *with the evidence priced*: both positions, the weight table's numbers, the debate's cited rounds, and the specific question for the human — the deliverable is designed for ninety seconds. A team that never escalates is a team deciding below its confidence threshold — and those quiet sub-threshold decisions are exactly what the battery (and the postmortem) finds. **Lesson:** 06-08 §4.6, §11.

---

## Section B — Short Answer (15 points each)

### Q7 — Reference answer

**Schema reconciliation:** same measured object (host-7's disk), same metric, same window — not a precision pair (96 vs 96.4 would supersede the coarse) and not a cross-object misfire (disk vs memory) — a *real* measurement conflict. **Classification:** `measurement` (both claims decompose to (quantity, object, window) disagreeing on the quantity) → routed to the re-measure, not debate. **Why two calls:** distrust is symmetric — each entry was produced by a *different* agent's tool call, and either agent's instrument (or its reading of the fleet's state) could be the stale one; one fresh call adjudicates only if we assume one side was right, which is the question — two independent fresh calls (one per measuring path, or one plus a different window) resolve the disagreement without trusting either original claimant. **The lineage after:** the fresh result (say 96.6%) lands as a new entry superseding *both* originals, citing the re-measure's tool digests; both originals remain linked, visible, and the postmortem's number (96.6) walks its lineage: coarse (96) → refined (96.4) → disputed (91) → measured (96.6). One tool call each, zero model-judgment rounds, and the audit tells the whole story.

**Grading guide:** 15 pts — reconciliation's verdict with the near-miss cases named (4); classification + routing (3); the two-calls symmetry rationale (4); the lineage walk (4).
**Lesson:** 06-08 §4.2, §10.1.

### Q8 — Reference answer

**On adjudication's priced axes:** (1) *Provenance* — its claim about host-8 is retold (a hop deep: the marks show the chain, `[tool:...]` direct vs. retold) — priced 0.7 against the direct measurement's 1.0; (2) *Calibrated confidence* — its claimed 0.9 is multiplied by its ledger factor (its history of over-claiming, tracked by (claimed, outcome) pairs) — the discount is earned and visible; (3) *Corroboration* — its only support is *itself* (the same agent's earlier entry — excluded as non-independent), while the true claim is corroborated by an independent agent's OOM evidence. **On debate:** the *rhetoric-priced-at-zero* rule — its flawless prose contributes nothing to the weight; only cited, checkable evidence counts, and it brought none; its round is in the transcript (the audit holds every position and rebuttal) but the verdict's math never read its eloquence. **The audit lines:** the verdict's `detail` dict — provenance 0.7, confidence 0.9 × factor (e.g., 0.71), corroboration 0 — and the debate's cited rounds showing the rebuttal with empty evidence fields. The fluent liar loses on every priced axis, and the record shows *which* axes — the whole defense against the steered peer is keeping those axes evidence-only.

**Grading guide:** 15 pts — the three adjudication axes with the mechanism (6); the debate's rhetoric-zero rule (5); the audit lines named (4).
**Lesson:** 06-08 §4.3, §4.4, §8.1, §12.1.

### Q9 — Reference answer

**What it measures:** per agent, the history of (claimed confidence, actual outcome) pairs — every resolved conflict and every escalation's returned verdict is a data point: did the agent's 0.9s come true 90% of the time? **What it discounts:** the fold of that history becomes a factor (≤ 1.0) multiplying the agent's claimed confidence in every adjudication, debate verdict, and ballot — the over-confident peer's 0.9 contributes its *earned* value (say 0.6), and honest contributors' claims keep full weight. **Why cheapest:** it costs one store update per conflict — microseconds — and converts over-confident votes into noise *before* they win adjudications; no rounds, no model calls, no human time: an order of magnitude cheaper than any other reliability mechanism in the layer, and it compounds (every conflict makes every future conflict's weights more honest). **Its attack (ledger poisoning):** fabricate a rival's failures to deflate its factor — a slow-burn reputation attack. **Its defense:** the orphan law, applied to the ledger: every factor update must cite its conflict and outcome *verifiably* (the conflict record and its resolution in the chain) — a fabricated failure cites a conflict that does not exist, and the validation refuses. The ledger is a 06-07 store: cited, versioned, audited.

**Grading guide:** 15 pts — measures (4); discounts with the multiplication named (3); the cheapness argument (4); the poisoning attack + the citation defense (4).
**Lesson:** 06-08 §4.3, §4.6, §12.3, §13.

---

## Section C — Code Comprehension (25 points)

### Q10 — Reference answer

**(a) — 10 pts:** It violates the doctrine that **rhetoric is priced at zero** — the weight function's components are all *evidence* properties (provenance, calibrated confidence, corroboration); articulateness is a *stylistic* property, orthogonal to correctness and (the crucial fact) *positively correlated with the steered-peer attack*: a compromised agent is often the most fluent. The attack that ships the day it lands: the steered peer (already confident, already polished) gains +0.2 on every position it argues — its host-8 claim, previously losing 0.49 to 0.97, now scores 0.69-close or wins outright depending on the honest side's articulateness; the defense that was designed for exactly this attacker (evidence-only weights) is repealed by the feature. The audit would even show it: the winner's `detail` dict would contain an `articulateness` field — the postmortem's smoking gun.

**(b) — 8 pts:** It is a *working margin*, not a smell — the threshold's purpose is not "confidence is high" but "the weights can decide": the margin (winner minus discounted runner-up) is the protocol's measure of decisiveness, and 0.725 vs 0.70 means the decision cleared its bar by a hair — which is fine, because the bar's *function* is to route near-ties to debate or escalation. The smell would be a design where the threshold is set so that the common case is a near-miss (thrashing between verdict and escalation); the check is empirical (the eval's distribution of margins): healthy systems decide most conflicts with large margins and escalate genuinely contested ones — a 0.025 margin on a 0.97/0.49 pair means the *formula* is conservative (the runner-up's 0.5 discount makes 2:1 landslides barely clear), which is the safe direction: more escalations, fewer over-confident verdicts.

**(c) — 7 pts:** Operationally, "independent" means *different evidence chains*: entries whose supporting marks derive from different tools, different agents, or different measurement paths — not the same claim restated (the `exclude` parameter removes self-corroboration, and `count_independent_support` walks the board's view discounting shared-mark entries). The steered peer's cost: to earn corroboration weight it must produce entries from *other* evidence chains — i.e., corrupt another agent's measurements or the board's own lineage — each of which is a separate, auditable attack surface (the marks chain, the ownership policy, the two-record doctrine). Faking confidence or prose is cheap; faking independence is expensive by construction — which is precisely why corroboration carries a third of the weight.

**Grading guide:** (a) 10 — the doctrine named + the traced attack with numbers. (b) 8 — the threshold-as-router argument; accept "smell" only with a defensible empirical criterion. (c) 7 — independence as distinct-evidence-chains + the structural expense for the attacker.
**Lesson:** 06-08 §4.3, §4.4, §11, §12.1.
