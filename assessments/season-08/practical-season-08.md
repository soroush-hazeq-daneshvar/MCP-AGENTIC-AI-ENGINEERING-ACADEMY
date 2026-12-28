# Season 08 — Practical Examination

**The MCP & Agentic AI Engineering Academy · Season 08**
*Time: 4 hours · Total: 100 points · Pass ≥ 80 · Open lessons (the labs and the projects are the reference)*
*The practical's key is in `assessments/season-08/answer-keys/practical-season-08-key.md` (instructor use).*

---

## The Brief

Build the **miniature regional fleet** — a single-module composition (`regional_mini.py` + `test_regional_mini.py`) that exercises the season's four limits in one deterministic run. The constraints: pure Python + pydantic, offline, no sleeps (the logical clock), no frameworks — the same discipline as the season project, at the exam's scale.

## Task 1: The substrate (20 points)

Build the minimal substrate:

- **The logical clock** (5 pts): the `Clock` with `advance(ms)` and `now_ms` — the accounting, never the sleep; the seeded draws per (pair, call-index) from the matrix's profiles.
- **The latency matrix** (5 pts): the three regions (`intra: 2/5`, `inter: 88/240`), the `deadline_for(path)` derivation (the four terms), the validator's refusal (the deadline below the arithmetic — the named error).
- **The chain** (5 pts): the per-process chain (the S07 `Record` shape: seq, method, decision, args_digest, prev_hash; `verify()`) — the audit's substrate.
- **The fleet simulator** (5 pts): the S07 shape (the services, the scope gate, the count) — the two-record doctrine's independent side.

**Assert:** the validator refuses the 500ms deadline for the board read (the derived 578+ — the named error); the chain's tamper detection at the successor's link; the fleet's count 1 across the duplicate call.

## Task 2: The quorum and the liar (30 points)

- **The quorum writer** (10 pts): the fan-out to the three board replicas, the W=2 certificate (the ACKs' positions + the digests), the typed refusal at the deadline ("no quorum: 1/2"), the idempotence (the re-delivered write: the same position).
- **The Byzantine vote** (15 pts): the N=4 vote (the three honest + the scripted liar), the two phases (the votes, the reports), the comparison (the consistent core + the exposure — the two faces with the reporters), the certificate (the decision, the exposure, the provable exclusion).
- **The four shapes** (5 pts): the scripted liar's four methods — each a scenario with the defense asserted (the comparison, the digest's verification, the deadline's completion, the closed certificate).

**Assert:** the two-faced liar's exposure (the faces and the reporters in the certificate's records); the honest 3's decision completes with the liar voting; the withheld vote's deadline completion (the honest 3 commit); the late vote's record-not-count.

## Task 3: The tenants (25 points)

- **The registry and the mint** (10 pts): the two tenants (the SLAs: the quotas, the shares), the tokens (the namespaces' scopes, the anti-lattice's tenant rungs subtracted at construction).
- **The fairness queue** (10 pts): the weighted round-robin (the deficit's arithmetic), the burst's A/B (the naive's starvation vs. the fair's bounded wait — the derived SLO), the served ratio's convergence (the weights).
- **The seam's gates** (5 pts): the board's namespace read (the cross-tenant refusal, typed), the shared slot's write refusal (the fleet's tokens only), the export's emptiness (the tenant's story: its records + the shared digests, no foreign record).

**Assert:** the mint never contains a cross-tenant rung (the greedy cards' battery); the B's wait ≤ the derived SLO under the burst (the seeded k=3); the export contains zero foreign records (the positive proof).

## Task 4: The weights and the reconciliation (25 points)

- **The tiny model** (10 pts): the seeded MLP (6→8→1, the He init), the hand-written backprop (the MSE, the ReLU's gate, the two layers' chain rule), the k=2 identical digests (the three seeds).
- **The registry and the pin** (10 pts): the artifact's entry checks (the card, the four-way pin, the curve — the uncarded refusal), the runtime's load check (the drifted weights' refusal with both digests).
- **The composition's reconciliation** (5 pts): the composed run's result: the shared fields (the termination, the delegations, the cause, the report, the count — matching the S07 baseline's semantics) + the additions (the four blocks: the latency's false-timeout 0, the liar's exclusion true, the isolation's violations 0, the pin verified).

**Assert:** the k=2 digests identical; the drift's refusal names both digests; the reconciliation's two lists, asserted in one test.

## The Deliverables

1. `regional_mini.py` — the module (the four tasks' classes, the honest notes in the docstrings: the simulated regions, the scripted liar, the fixture tenants, the tiny model).
2. `test_regional_mini.py` — the suite (the four tasks' assertions, the whole run < 2 seconds real, no sleeps — the grep-clean).
3. `PRACTICAL.md` — the half-page honesty: the three proofs your run establishes and the four inherited limits it cannot (with the assets that transfer).

## The Grading Rubric (summary)

| Task | Points | The bands |
|---|---|---|
| 1 (the substrate) | 20 | the named refusal (5) · the tamper at the link (5) · the count 1 (5) · the clock's discipline (5) |
| 2 (the quorum + the liar) | 30 | the certificate's three properties (10) · the exposure's provable records (10) · the four shapes' defenses (10) |
| 3 (the tenants) | 25 | the mint's subtraction (10) · the SLO's derivation + the A/B (10) · the export's emptiness (5) |
| 4 (the weights + the reconciliation) | 25 | the k=2 digests (10) · the drift's refusal (10) · the reconciliation's two lists (5) |

**Pass ≥ 80.** The style's discipline (the honest notes, the no-sleep grep, the derivation's comments) is graded within the tasks' points — the academy's form is the exam's floor.
