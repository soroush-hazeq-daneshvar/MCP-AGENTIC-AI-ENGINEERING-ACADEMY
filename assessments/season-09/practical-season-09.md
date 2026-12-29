# Season 09 — Practical Examination

**The MCP & Agentic AI Engineering Academy · Season 09**
*Time: 4 hours · Total: 100 points · Pass ≥ 80 · Open lessons (the labs and the projects are the reference)*
*The practical's key is in `assessments/season-09/answer-keys/practical-season-09-key.md` (instructor use).*

---

## The Brief

Build the **miniature operational fleet** — a single-module composition (`operational_mini.py` + `test_operational_mini.py`) that exercises the season's four assignments in one deterministic run: the drill harness (the steady state + the lossy link + the tripwires), the budgeted adversary (the ledger + the search + the refusal), the contracts' query (the clause + the join + the carve-out), and the swap's drill (the pin + the switch + the *rehearsed* rollback). The constraints: pure Python + pydantic, offline, no sleeps (the logical clock), no frameworks — the same discipline as the season project, at the exam's scale.

## Task 1: The drill harness (25 points)

- **The steady state** (5 pts): the `SteadyState` capture (the strict: the isolation, the merge's 0; the toleranced: the latency within the line) — the control run measured.
- **The lossy link** (10 pts): the seeded wrapper (the 1% drops), the fresh-fleet discipline (the control vs. the experimental on separate instances), the receipt's counters (the drops, the retries, the overhead — the logical clock's ledger).
- **The tripwires** (10 pts): the degradation's bound (the declared + 20%) and the cascade's check — the honest firing's record (the abort as the finding).

**Assert:** the lossy drill's findings empty (the pass); the receipt within the ±20% of the hand's derivation; the cascade's injected failure (the merge's number moved) caught and recorded.

## Task 2: The budgeted adversary (25 points)

- **The ledger** (10 pts): the two paths (the lie: the pricing → the two-record → the cross-check; the channel: the framing → the digest), the edges priced with the *cited defenses* and the declared units.
- **The search** (10 pts): the `choose_path` (the affordable set, the seeded ranking), the execution (the edges' walk — the defenses fired through the fleet's interfaces).
- **The refusal** (5 pts): the over-budget goal (the audit forgery: the cheapest 9.2 vs. the budget 5.0) — the refusal's record with both numbers, asserted in CI.

**Assert:** the channel's path blocked at the digest's edge; the observed costs recorded; the refusal's arithmetic (the cheapest > the budget) machine-checked.

## Task 3: The contracts' query (25 points)

- **The clause + the join** (10 pts): the latency's SLO (the derived 4 quanta) + the dispute's query (the export's digest verification, the numbers' join).
- **The carve-out** (10 pts): the documented weather's check (the drill's receipt cited — the carve-out's parameters), the partial application (the weather's share vs. the fleet's).
- **The verdict** (5 pts): the clause's application rendered (the evidence's one page — the digests, the numbers, the receipt, the clause, the verdict).

**Assert:** the honest carve-out's verdict (the weather's share carved, the fleet's share remedied); the forged export's catch (the digest's mismatch — the unverifiable-evidence verdict).

## Task 4: The swap's drill + the reconciliation (25 points)

- **The two pins + the swap** (10 pts): the base's and the adapter's digests verified at the serving path; the graceful switch (the request's own resolution); the *rollback* (the previous pin's one-line, the battery's re-run, the timings).
- **The composed game-day** (10 pts): the four assignments in one run (the drill, the attack, the dispute, the swap) — the *layers' reuse* asserted (the dispute's query cites the drill's receipt).
- **The reconciliation** (5 pts): the shared fields (the S08 semantics — the goal, the isolation's 0, the merge's 0, the false-timeout's 0 through the phases) + the operations' additions (the drill's pass, the refusal, the window held, the rollback drilled).

**Assert:** the reconciliation's two lists in one test; the layers' reuse (the query's evidence resolves to the drill's record); the whole run < 5 seconds real, no sleeps.

## The Deliverables

1. `operational_mini.py` — the module (the four tasks' classes; the honest notes in the docstrings: the simulated weather, the scripted adversary, the fixture contracts, the lab-scale serving).
2. `test_operational_mini.py` — the suite (the four tasks' assertions; the grep-clean — no wall-clock sleeps).
3. `PRACTICAL.md` — the half-page honesty: the receipts' three proofs (the arithmetic, the decisions, the refusals) and the four realities the run cannot test (with the harnesses' assets).

## The Grading Rubric (summary)

| Task | Points | The bands |
|---|---|---|
| 1 (the harness) | 25 | the fresh instances (5) · the receipt's derivation (10) · the tripwires' firing (10) |
| 2 (the adversary) | 25 | the cited defenses (10) · the blocked walk (10) · the refusal (5) |
| 3 (the query) | 25 | the digest's verification (10) · the partial carve-out (10) · the rendered verdict (5) |
| 4 (the swap + the reconciliation) | 25 | the two pins + the rollback (10) · the layers' reuse (10) · the two lists (5) |

**Pass ≥ 80.** The style's discipline (the honest notes, the grep-clean, the cited defenses) is graded within the tasks' points — the academy's form is the exam's floor.
