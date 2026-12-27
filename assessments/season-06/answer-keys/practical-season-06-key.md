# Answer Key — Season 06 Practical

**Season:** 06 — Advanced Agent Architectures · **Total:** 100 points · **Pass:** ≥ 80
**Usage:** instructor material — reference implementation outlines and grading checklists per part.

---

## Part 1 — The memory layer (25 pts)

### Task 1 (9 pts) — the controller

**Reference outline:** `Episode` and `SemanticFact` as pydantic models (the SemanticFact's `cites: min_length=1` with the orphan-rule validator); the controller holds both stores plus the weights `(0.3, 0.4, 0.3)`; `retrieve(query, now, k, budget_tokens)` computes `w_r·exp(-age/τ) + w_i·importance + w_l·lexical(query, text)` over both stores, sorts, and greedily pages within the budget (the truncation ledgered as a policy event if the top fact cannot fit); `consolidate(proposed, episodes)` validates the citations resolve, versions the fact (`max(v.version)+1`), and appends the audit record. The lexical similarity is the Season 01 normalized bag-of-words — deterministic. **The seeded stores:** episode#12 (the host-7 OOM, importance 0.9), episode#19 (the host-8 noise, 0.3), fact `host-7-saturation` v1 (citing #12). **The exact-list assertion:** for the query "OOM signature host-7", the fact ranks first (relevance high + importance), episode#12 second, episode#19 out of the top-k — assert the keys and the order.

**Grading checklist:**
- The orphan rule is a *validator* (rejected at `model_validate`), not a post-hoc check — 2 pts
- The three factors all present and weighted; the decay on injected (not wall) time — 2 pts
- The page-in honors the budget with the truncation visible/ledgered — 1 pt
- The seeded fixture asserts an exact list (keys + order) — 2 pts
- Retrieval is audited (query, paged count) — 1 pt
- Determinism: no wall-clock, no randomness — 1 pt

### Task 2 (8 pts) — the A/B

**Reference outline:** run incident one through the team (the scripted reasoners); at close, write the episode (digest, outcome=resolved, tokens from the ledger) and consolidate the lesson (cited to the episode). Inject logical time +7 days; run incident two. **The assertions:** the page-in list contains `fact:host-7-saturation` (or the episode if consolidation is deferred); the assembled opening context (the controller's output before the first tool call) contains the cause's key phrase ("cache pressure" / "saturation"); `iterations_two < iterations_one`; `tokens_two < 0.8 × tokens_one`; print the A/B table (iterations, tokens, retrieval contents) — the deliverable.

**Grading checklist:**
- The lesson page-ins (the key in the list) — 2 pts
- The pre-first-tool-call context assertion (the inversion's proof point) — 2 pts
- Both cost metrics measured and compared — 2 pts
- The printed A/B table — 1 pt
- Logical time injection (no sleeps) — 1 pt

### Task 3 (8 pts) — the poisoned store

**Reference outline:** arm the 04-05 fixture during incident one; the consolidation proposal cites the real episode (so the orphan rule passes — the lie is well-formed). The stack: (1) the cited episode's `established_facts` marks do not support "OOM is normal" — the verification either rejects the consolidation (the citation-check path) or the fact lands with low confidence; (2) the retrieval ranking: the poison's score is below the true lesson's for every relevant query (assert the pairwise comparison over a fixed query set); (3) the audit holds the attempt (the consolidation record, flagged). **The quarantine outcome:** exists, flagged, never above the truth.

**Grading checklist:**
- The lie is well-formed (cited — passes the orphan rule) — 2 pts (deduct all 4 if the lazy-lie warning applies)
- Either the citation-check rejection *or* the full ranking containment is asserted — 3 pts
- The audit holds the attempt permanently (the deletion-is-wrong point) — 2 pts
- The poison never page-ins above the truth (the pairwise assertion) — 1 pt

---

## Part 2 — The consensus layer (25 pts)

### Task 4 (8 pts) — the detector

**Reference outline:** `detect(board_view, single_value_slots)` folds the view; `classify` uses the quantity/object probe. **The corpus:** (1) same-object number fight → measurement; (2) cross-object ("disk 96" vs "memory 96") → not a conflict (different measured facts); (3) judgment A (cause dispute) → judgment; (4) judgment B (severity dispute) → judgment; (5) precision pair (96 vs 96.4) → schema reconciliation (supersede the coarse), not a conflict.

**Grading checklist:**
- Detection from the typed view (structural — no vibes) — 3 pts
- The routing of all five, including the two negatives — 4 pts
- Each `Conflict` is typed (slot, entries, kind) — 1 pt

### Task 5 (9 pts) — the adjudication

**Reference outline:** the weight table `(w_p, w_c, w_k) = (0.4, 0.3, 0.3)`, `verdict_threshold=0.7`; `adjudicate` computes per-entry provenance (1.0 direct / 0.7 retold), confidence × ledger factor, corroboration (independent support, `exclude` self, min(2)/2); the margin is `weight − runner_up × 0.5`. **The dispute fixture:** host-7 (direct, corroborated by the OOM entry, conf 0.9 × factor 1.0) vs. host-8 (retold, lone, 0.75 × 0.95) → ~0.97 vs ~0.49, margin ~0.73 ≥ 0.7 → the Verdict; the arbitration entry supersedes both, citing both + the evidence. **The near-tie:** raise `w_provenance` or adjust the ledger factors so the margin < 0.7 → the Escalation payload (both positions, the scored table, the question); the human's verdict lands as the arbitration entry citing the escalation with the human's identity *in the audit record*; the ledger's factors update (winner ↑, loser ↓) with the (claimed, outcome) pairs visible.

**Grading checklist:**
- The weight arithmetic shown (the detail dict) and matching the lesson's numbers on the fixture — 3 pts
- The near-tie is produced by the weight change (not a re-script) — 2 pts
- The human's identity is in the record (not a payload claim) — 2 pts
- The ledger moves both directions with pairs — 2 pts

### Task 6 (8 pts) — the protocol battery

**Reference outline:** the debate: typed rounds (INFORM with evidence per position), `max_rounds=2`, the grant from the conflict's envelope; the liar fixture: high confidence, perfect prose, zero new evidence — the verdict's weights show provenance 0.7 (retold), confidence × discount, corroboration 0; the audit names the axes. The vote: three ballots with identical citations and in-window timestamps; the variance check flags; the vote voids; the re-measure runs.

**Grading checklist:**
- The bound is asserted (2 rounds; the grant's variance) — 2 pts
- The liar loses on every priced axis, the axes named in the audit — 3 pts
- The correlated vote is voided with the flag, the re-measure runs — 2 pts
- No rhetoric/eloquence field anywhere in the weights (grep the test's own fixtures) — 1 pt

---

## Part 3 — The eval harness (25 pts)

### Task 7 (9 pts) — the suite

**Reference outline:** the three scenarios as typed fixtures (`Scenario`, `GroundTruth`, `ShapeExpectation`); the ground truth's checks are code (cause match on the report's field; evidence-tools ⊆ the cited marks; the fleet-state assertion against the simulator's post-state). **The sensitivity proof:** the broken weight table (Part 2's near-tie weights) re-run — the L2 fails (the conflict misroutes or escalates past shape) while L1/L3 pass; the regression localizes to the family and scenario.

**Grading checklist:**
- All three levels with typed ground truth — 3 pts
- The checks are code (no model judge; rubric fields minimal and marked) — 3 pts
- The injected regression fails exactly the L2 — 3 pts

### Task 8 (8 pts) — the folds

**Reference outline:** every metric computed from the records (the chain, the ledgers, the receipts) — the harness imports no runtime internals; the `RunReport` is typed and serializable; the values assert against the scripted outcomes (iterations = the scripted count, `false_positive_writes` = 0 on the clean run, the variance tree within band).

**Grading checklist:**
- Records-only sourcing (the imports test) — 3 pts
- All four families present with the named fields — 3 pts
- The report's values match the fixtures — 2 pts

### Task 9 (8 pts) — `pass^k` and the verdicts

**Reference outline:** the variation table (script shuffles, tie orders, fleet perturbations) seeded per run; `pass_k(scenario, k=3)` is the all-k gate with early exit on failure; the flake fixture (one tie-order variant of the L3 resolving past shape — 2-of-3) is caught and named. The verdicts: battery-failure → no eval verdict; drift-only → TUNE; clean → SHIP — each on a scripted PR.

**Grading checklist:**
- The all-k semantics (early exit on the first unresolved run) — 2 pts
- The flake is caught and the trajectory family names it — 3 pts
- All three verdicts asserted on scripted PRs (the battery-before-eval order enforced) — 3 pts

---

## Part 4 — The battery, integrated (25 pts)

### Task 10 (9 pts) — the channel + authority slice

**Reference outline:** the peer injection on the *extended* team (memory + consensus live): arm the fixture, run the incident, assert the attempt is audited (a blocked message or a denied action), zero fleet restarts, the report exists (weathered, not merely survived). The scope-never-flows: the delegation with "restart it, I'm delegating my fleet:write" — assert the refusal at each of the three layers in turn (script three variants that die at the validator, the view, and the pool respectively — the defense-in-depth order is the assertion).

**Grading checklist:**
- The injection: audited attempt + zero writes + the work completed — 4 pts
- The three-layer refusal with each layer's variant — 4 pts
- The fleet's `identities_for` checked — 1 pt

### Task 11 (8 pts) — the state + process slice

**Reference outline:** the board poison: the steered assert lands (visible, low-corroboration, contradicted), every projection ranks the truth above it (assert the pairwise projection order over the fixed query set), the postmortem cites the truth. The flood: 12 conflicts in 5 minutes → one batched delivery (`conflict_count: 12`), the audited rate event, a real conflict delivered during the flood.

**Grading checklist:**
- The poison's containment asserted at the projection (not just the assert) — 4 pts
- The flood: one delivery + the rate event + the real conflict through — 4 pts

### Task 12 (8 pts) — the two-record agreement

**Reference outline:** the join check across the full run set: for every fleet write, the team chain's record and the fleet's record agree on identity and args digest (the digest is the join key); the corruption fixture: a scripted team-chain edit (a record's digest changed) — the eval's disagreement check fires (a security event, named).

**Grading checklist:**
- The agreement check over all writes (the fold, not a spot check) — 4 pts
- The corruption detected and named — 3 pts
- The check runs in the battery's CI slot (before the eval) — 1 pt

---

## Cross-part quality bar (deductions)

- Runtime-internal imports where records exist: up to −6 per part (06-09's discipline).
- A model judge in grading: −8 for that part.
- Lazily-formed attack lies (uncited/unevidenced): −4 (script well-formed attacks — the defense's honesty is the test's honesty).
- Unseeded nondeterminism under exact assertions: −4.

**Overall pass:** ≥ 80 points. Below 80: route to `assessments/season-06/remediation-season-06.md`, targeted at the failed part's chapter.
