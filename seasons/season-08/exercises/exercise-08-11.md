# Season 08 — Exercise 08-11: The Regional Team, End to End

**Lesson:** `seasons/season-08/lessons/08-11-the-regional-team-end-to-end.md`
**Lab:** `labs/season-08/lab-08-11-regional-team.ipynb`
**Est. total time:** 5–7 hours · **Stack:** Python 3.12, pydantic v2, pytest. Offline, deterministic — the composition consumes the season's machinery.

---

## Exercise 1: The wiring's build (90 min)

**Statement:** The composition's stages, each with its invariants asserted at build — the misconfigurations dying named:

**Deliverables:**
1. `topology.py` — the composed deployment (the lesson's §4.1 table): the three regions, the processes (the supervisor, the three honest specialists, the Byzantine seat, the quorum's replicas, the vendor, the tenants, the weights' registry) — the wiring's order in the module's structure, the invariants per stage:
   - The S07 base: one `fleet:write`, the supervisor's scopes empty, one board (the quorum of 3).
   - The placement's leg: the deadlines derived (08-02's validator), the leader co-located.
   - The Byzantine's leg: the voting set N=4 (the bound's check `4 ≥ 3×1+1`).
   - The tenant's leg: the tokens' namespaces ⊆ the scopes (the anti-lattice, tenant-extended).
   - The weights' leg: the registry's entry (the card + the pin present).
2. `test_topology.py` — the four misconfigurations' refusals: the two write tokens, the mis-spanned quorum (the replicas in two regions), the tenant's cross-namespace token, the unpinned weights' seat — each dying at build with the named invariant; the healthy topology's pass.

**Assertions:**
- Each refusal names the **invariant and the stage** (the operator's map from the error to the config's section).
- The wiring's order is *asserted* (the later stages' constructors require the earlier's products — the board before the specialists, the tenants before the incident).
- The Byzantine seat's spec carries the **honest note** (the scripted adversary, stated in the `ProcessSpec`'s docstring).

---

## Exercise 2: The timeline's trace (60 min)

**Statement:** Run the composed incident (the lab-scale version of the project's demo) and assert the timeline: every event's chain records, the clock's consumption, the liar's exposure, the reconciliation's two lists.

**Deliverables:**
1. `test_timeline.py` — the composed run (the seeded scenario, the logical clock), the assertions:
   - **The events:** the 12 timeline moments (the goal, the plan, the delegations, the liar's vote + exposure, the vendor's claim, the crash, the recovery, the write, the tenant's interleave, the weights' change, the fold, the merge) — each with its chain records asserted (the method's name, the decision's field).
   - **The clock:** the budget's consumption (the delegation's line observed vs. derived; the false-timeout 0).
   - **The liar:** the exposure's records (the two faces, the reporters), the exclusion, the honest core's decision.
   - **The reconciliation:** the shared fields (the termination, the delegations, the cause, the report, the count — each matching the S07 baseline's semantics), the additions (the four blocks: the latency, the Byzantine, the tenant, the weights — each green).

**Assertions:**
- The reconciliation's shared fields are **compared to the baseline's constants** (the `GOAL_COMPLETE`, the 4 delegations, the count 1 — the thesis's proof, the assertion's form).
- The liar's faces are **separated from the doctrine's number** (the exposure's count ≥ 1; the unexplained disagreements: 0 — the accounting's discipline).
- The whole run completes in **< 2 seconds** real (the logical clock's ~1080ms composed distance — the accounting, never the sleep).

---

## Exercise 3: The commands' contracts (45 min)

**Statement:** The three commands' deliverables, exercised and read as the reviewer:

**Deliverables:**
1. `test_commands.py` — the three:
   - **`test`:** the suite's order (the battery *before* the eval — the 07-09 discipline, asserted by the execution's log), the battery's four branches green, the contracts' suite passing.
   - **`demo`:** the output is the **records' derivation** (each timeline line cites the chain's records — the merge's story walked, the citations' resolution shown; no staged narrative).
   - **`eval`:** the four families + the four blocks + the doctrine's five lines (`chain_merge_disagreements: 0`, `tenant_isolation_violations: 0`, `false_timeout_rate: 0`, `weights_pin_verified: true`, the reconciliation's summary) — the numbers, displayed and asserted.
2. `review.md` — the reviewer's read: the eval's output on one page, the 07-12 checklist's five sampled questions (the seeded pick), each answered by the artifact's location — the composition's review, rehearsed.

**Assertions:**
- The demo's every line is **derivable** (the test asserts: each printed event corresponds to chain records — the rendering's fidelity, machine-checked).
- The eval's five lines are the **suite's assertions** too (the numbers the CI keeps, not just the report prints).
- The battery-before-eval order is **asserted** (the runner's log — the meaning's floor, the order's proof).

---

## Exercise 4: The composed forensic (60 min)

**Statement:** The postmortem's questions, answered from the joins — the lesson's §10 scenario 2 and the exam's question 2, executable:

**Deliverables:**
1. `test_forensic.py` — the three queries:
   - **The verdict's trace:** "who excluded the liar, on whose evidence?" — the certificate's records (the transcripts, the exposure), the join's walk (the answer from the links).
   - **The write's authorization:** "who authorized the tenant's remediation write?" — the elevation's chain (the consent → the elevation → the action → the effect), the four-record join.
   - **The independence:** the liar's exclusion did not affect the tenant B's own incident's authorization — the two records' paths asserted disjoint (the composition's modularity, proven).
2. The queries' output: each answer rendered from the records (the chain entries' digests cited — the forensic's form).

**Assertions:**
- Each query's answer **names the records** (the chain's seqs, the digests — the links, never the memory).
- The independence's assertion: the verdict's certificate and the authorization's chain share **no records** (the disjoint paths — the composition's isolation of concerns, machine-checked).
- The queries run on the *merged* story (the multi-region, multi-tenant join — the composition's forensic's substrate, exercised).

---

## Exercise 5: The honest composition (30 min)

**Statement:** The composition's honesty, written: the three proofs (the arithmetic, the decisions, the refusals) and the four inherited limits (the weather, the adversary, the contracts, the scale) — the README's section, drafted from your own run's evidence.

**Deliverables:**
1. `honesty.md` — the two sections:
   - **What this run proves:** the three, each with *your run's* evidence (the budget's numbers, the liar's exposure, the refusals' records — the specifics, not the claims).
   - **What it cannot:** the four, each with the asset that transfers (the harness, the raised costs, the seam's form, the governance) and the Season 09 assignment's name.

**Assertions:**
- Each proof cites a **number from your run** (the observed-vs-budgeted, the exposure's count, the refusals' ledger).
- Each limit names its **asset** (the machinery that transfers) — the inheritance's discipline, not the apology.
- The section reads as the project's README would (the operator's voice, the honest form).

---

## Grading

| Exercise | Points | Pass |
|---|---|---|
| 1 (the wiring) | 25 | the four refusals named; the order asserted |
| 2 (the timeline) | 30 | the reconciliation's two lists; the accounting's separation |
| 3 (the commands) | 20 | the demo's derivability; the eval's five lines |
| 4 (the forensic) | 20 | the joins' answers; the independence's proof |
| 5 (the honesty) | 5 | the run's numbers; the assets named |

**Total: 100 · Pass ≥ 80.**
