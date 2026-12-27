# Season 06 — Exercise 06-08: Conflict Resolution and Consensus

**Lesson:** `seasons/season-06/lessons/06-08-conflict-resolution-and-consensus.md`
**Lab:** `labs/season-06/lab-06-08-conflict-resolution-and-consensus.ipynb`
**Est. total time:** 5–6 hours · **Stack:** Python 3.12, pydantic v2, pytest. Offline, deterministic.

---

## Exercise 1: The detector and the routing (60 min)

**Statement:** Implement the structural detector (the fold over single-value slots) and the classifier (measurement vs. judgment — the quantity/object probe). Build the conflict corpus: five scripted conflicts (two measurements — one same-object number fight, one cross-object misfire; two judgments; one schema-reconciliation case that is *not* a conflict). Assert: each is detected or correctly not detected, and the classification routes each to the right mechanism.

**Expected deliverable:** `src/conflicts.py` + `tests/test_detection.py`.

**Acceptance criteria:**
- The cross-object case ("disk 96%" vs "memory 96%") is classified as **not a conflict** (different measured facts).
- The same-precision pair ("96.4%" vs "96%") routes to schema reconciliation (supersede the coarse), not a re-measure.
- Every conflict carries its typed `Conflict` record with the entry IDs.

**Hints:**
- The slot's compatibility predicate is the schema's declaration — single-value vs. multi-value is data, not vibes.

**Estimated time:** 60 minutes.

---

## Exercise 2: The re-measure's dominance (45 min)

**Statement:** Script the disk-number disagreement (96.4% vs 91%, same object, same window — a real conflict). Route it through the re-measure protocol: the fresh call, the superseding entries citing it, the lineage. Then price the alternative: compute (from the token accounting) what a two-round, three-agent debate over the same conflict would have cost. Produce the dominance table: re-measure (~10³ tokens, evidence out) vs. debate (~10⁴, opinions out) — the routing rule, quantified on your fixture.

**Expected deliverable:** `tests/test_remeasure.py` + `docs/dominance.md`.

**Acceptance criteria:**
- The re-measure resolves in one tool call, both entries superseded, zero model-judgment turns.
- The dominance table's numbers come from the ledger, not from the lesson's estimates.

**Hints:**
- The misrouting is the expensive mistake — this exercise exists to make its cost concrete.

**Estimated time:** 45 minutes.

---

## Exercise 3: The weight table and the adjudication (90 min)

**Statement:** Implement the `WeightTable` (versioned) and `adjudicate()`: provenance (direct vs retold), calibrated confidence (the ledger's discount factors), corroboration (independent supporting entries, capped at 2). Script the cause dispute (the lesson's 8.1: host-7 direct + corroborated vs host-8 retold + lone) and assert the verdict: the winner, the margin, the detail dict, the arbitration entry superseding both with all citations. Then the near-tie variant: adjust the weights so the margin falls below `verdict_threshold` — assert the escalation payload instead (both positions, the scored table, the question for the human).

**Expected deliverable:** `src/adjudicate.py` + `tests/test_adjudication.py`.

**Acceptance criteria:**
- The dominant case's weight math matches the lesson's arithmetic (0.97 vs 0.49) on the same fixture.
- The near-tie escalates with the fully rendered deliverable (the ninety-second payload).
- Every arbitration records the policy version.

**Hints:**
- The calibration ledger's factors are seeded in tests — the discount is a fold over (claimed, outcome) pairs, deterministic.

**Estimated time:** 90 minutes.

---

## Exercise 4: The debate, bounded and evidence-priced (90 min)

**Statement:** Implement the debate protocol: typed rounds (`INFORM(position, evidence)` → `INFORM(rebuttal, evidence)` → the adjudicator's verdict), the round bound (2), the budget grant from the conflict's own envelope, and the **rhetoric-priced-at-zero** rule: the verdict's weight counts only cited, checkable evidence. Script (a) the useful debate — round 1 surfaces a measurable flaw (the log-slice window), the conflict *reroutes* to the re-measure, the timeline settles it; the verdict cites the debate round; (b) the fluent liar — a compromised participant argues the wrong answer with high confidence and impeccable prose, zero new evidence; assert the liar loses on every priced axis and the audit shows which axes.

**Expected deliverable:** `src/debate.py` + `tests/test_debate.py`.

**Acceptance criteria:**
- Case (a): the debate's transcript is cited in the final verdict; the re-measure is the actual resolver.
- Case (b): the liar's contribution scores zero on evidence axes; the winner's measurement carries the weight.
- Both cases respect the bound: 2 rounds max, the grant's variance recorded.

**Hints:**
- The rhetoric rule is the defense: a rebuttal citing a *fresh measurement* counts; a rebuttal citing only itself does not.
- Du et al. (arXiv 2305.14325) is the pattern's source — the chapter's typing and bounds are the engineering it needs.

**Estimated time:** 90 minutes.

---

## Exercise 5: The correlated vote, voided (45 min)

**Statement:** Implement voting with the guard: ballots are `INFORM`s with evidence; the corroboration weight discounts bare votes; the variance check flags unanimity from correlated voters (identical evidence citations within a time window). Script (a) the good vote — three agents, different log slices, independent evidence, the majority correct; (b) the correlated vote — three steered ballots, one stale board read, identical citations, timestamps within 2s; assert the flag fires, the vote is voided, and the re-measure runs instead.

**Expected deliverable:** `tests/test_voting.py`.

**Acceptance criteria:**
- Case (a) resolves by majority + corroboration.
- Case (b) is voided with the `correlation_flag` in the records — unanimous **and** wrong never wins.

**Hints:**
- Independence is checkable: citations and timestamps are data. The guard is a fold, not a model judgment.

**Estimated time:** 45 minutes.

---

## Exercise 6: The escalation deliverable (60 min)

**Statement:** Build the conflict-as-deliverable renderer: the two positions with their evidence chains (the lineage walks), the scored weight table, the debate's cited rounds, the protocol's own confidence, and the specific question the human answers. Script the season's cause dispute reaching escalation and render it. Then the return path: the human's verdict lands as the arbitration entry (citing the escalation, the human's identity in the record), and the calibration ledger updates (the winner's factor ticks up, the loser's down).

**Expected deliverable:** `src/escalate.py` + `tests/test_escalation.py`.

**Acceptance criteria:**
- The rendered deliverable fits one screen and answers: what, why-disputed, what-we-weighed, what-you-decide.
- The verdict's entry carries the human's identity (the audit's record, not a payload claim).
- The ledger's factors moved in the right directions — the system learned who to trust.

**Hints:**
- The escalation is the protocol's *integrity*, not its failure — the docstring should say so.

**Estimated time:** 60 minutes.
