# Chapter 08-11 — The Regional Team, End to End

```yaml
prerequisites:
  - "Season 08 lessons 08-01..10 (the season's machinery — this chapter composes it)"
  - "Season 07 lesson 07-11 (the distributed team — the baseline this chapter reconciles against)"
estimated_time: "3–4 hours"
lab: "lab-08-11-regional-team"
project_anchor: "the whole season project (fleet-team-regional) — this chapter is its specification"
```

## 1. Chapter Introduction

The season's composition: **the regional team, end to end** — the Season 07 team's contracts, redeployed across the season's four limits, in one deterministic run. Three simulated regions (the latency matrix: the logical clock, never the sleep), four specialists with one Byzantine (the two-phase vote, the liar tolerated), two tenants (the seam's isolation, the fairness queue), and one audited weights change (the tiny artifact, gated and pinned, in the fleet's seat). The incident runs; every layer fires; the chains record the whole story; the merge verifies; and the **reconciliation** proves the season's thesis: *the Season 07 baseline's shared fields match — the contracts survived the distance, the liar, the tenants, and the learning — and the limits' fields are additions, never contradictions.*

This chapter is the specification the season project implements: the wiring order, the incident's timeline (the composed run, event by event), the reconciliation's two lists (the shared fields, the additions), the three commands' contracts (`test`/`demo`/`eval`), and the composition's honest notes — the simulation's three proofs and its inherited limits, stated in the project's README and the eval's output.

The composition is the season's *exam*: every chapter's machinery must work *together* — the budget's deadlines under the matrix, the quorum's certificate across the regions, the liar's vote in the diagnosis, the tenants' seams in the board and the merge, the weights' pin at the load — and the reconciliation is the grade. If the shared fields diverge, some chapter's machinery broke some contract; the composition is where the break surfaces.

## 2. Learning Objectives

1. Compose the season's machinery: the wiring order (the board's quorum first, the specialists' tokens, the liar's seat, the tenants' registry, the weights' registry), the topology's invariants (the placement's leg, the tenant's axis, the Byzantine's arithmetic).
2. Run the composed incident: the timeline's events (the goal, the plan, the delegations, the liar's vote, the crash and the recovery, the tenants' seams, the weights' change, the fold), each with its chain records.
3. Prove the merge's verification: the multi-region, multi-tenant chains, the citations' resolution, the liar's legitimate disagreement (separated from the doctrine's number).
4. Prove the reconciliation: the shared fields (the Season 07 baseline's TeamResult semantics) match; the additions (the four limits' fields) are new, named, never contradicting.
5. State the composition's honesty: the simulation's three proofs (the arithmetic, the decisions, the refusals) and the inherited limits (the weather, the unscripted adversary, the real contracts, the real scale) — the project's README and the eval's output.

## 3. Prerequisites

- **All of Season 08's chapters** — the composition consumes each: the matrix (08-01/02), the quorum (08-03), the liar's tolerance (08-04/05), the tenants (08-06/07), the weights (08-08/09/10).
- **Lesson 07-11** — the distributed team's composition (the Season 07 project): the baseline. The reconciliation's shared fields are its `TeamResult`'s semantics.
- **Lesson 07-06** — the merge: the multi-region, multi-tenant extension.

## 4. Theory: Detailed Explanation

### 4.1 The topology (the composed deployment)

The deployment's table, invariant-checked at build (the 07-06 pattern, all three legs: the original's, the placement's, the tenant's):

```
THE REGIONS (3): virginia, frankfurt, singapore (the matrix: the
  intra ~2ms, the inter ~88ms, the seeded jitter profiles)
THE PROCESSES:
  the supervisor (frankfurt): the policy, the monitors (tiered),
    the merge collector — scopes () [the prohibition, deployed]
  diagnostics (virginia): the honest specialist — fleet:read
  remediation (virginia): the write specialist — fleet:read,
    fleet:write [the partition: ONE write]
  reporting (frankfurt): the honest specialist — fleet:read
  THE FOURTH SEAT (singapore): the Byzantine specialist (scripted,
    honestly noted) — fleet:read [the voting set: N=4, f=1]
  the board quorum: 3 replicas (one per region, the leader in
    virginia) — W=2, R per the dial (hot: majority)
  the vendor (the simulated other owner, the third region's edge):
    the card pinned, the mint computed, the claims priced
  the tenant registry: tenant_a (the burst, 60%), tenant_b
    (the steady, 40%) — the fairness queue's weights
  the weights' registry: the tiny artifact (card + pin), the gate's
    legs — the fleet's seat
THE INVARIANTS (the build's checks):
  exactly one fleet:write; the supervisor's scopes empty; one board
    (the quorum of 3, the replicas span the distinct regions);
  the voting set N=4 with the bound's check (4 >= 3x1+1);
  the tenants' tokens' namespaces ⊆ their scopes (the anti-lattice,
    tenant-extended); the placement's tiering (the board's leader
    co-located with the heavy readers); the deadlines derived (the
  budget's leg); the weights' pin present (the registry's entry)
```

The wiring order (the composition's sequence): the matrix and the budget → the board's quorum (the replicas, the leader) → the specialists (the tokens, the monitors) → the liar's seat (the scripted shapes) → the tenants (the registry, the queue) → the weights (the registry, the pinned artifact) → the supervisor (the policy's composition root) → the harness (the seeded scenario). Each stage's build asserts its invariants; the misconfigurations die at build, named.

### 4.2 The composed incident (the timeline)

The incident's timeline (the composed run — every event with its chain records; the logical clock's times):

```
t=0     THE GOAL: "diagnose and remediate the payment-service incident"
        (tenant A's incident; the fairness queue admits the fan: the
        10-delegation quota, the 60% weight)
t=10ms  THE PLAN: the typed decomposition (d1 diag, d2 VENDOR, d3 rem,
        d4 report) — the supervisor's chain (the plan's record)
t=90ms  d1 begins: the diagnostics' delegation (the budget's line:
        the derived 578ms — the consumption logged)
t=180ms THE BOARD'S QUORUM: the diagnostics' asserts (the saturation,
        the OOM evidence) — the write fans to 3 replicas, the leader
        (virginia, co-located: 2ms) + singapore (88ms) = W=2 at
        t=180ms; the certificate (2 ACKs, the positions, the digests)
t=270ms THE LIAR'S VOTE (the diagnosis's verdict, the Byzantine quorum):
        PHASE 1: the votes — diag: "disk_saturation", rem: the same,
        report: the same, THE LIAR (to the supervisor):
        "memory_leak" [the two-faced shape: the per-observer script]
t=360ms PHASE 2: the reports — the transcripts' comparison: the liar's
        votes differ across the honest transcripts (the exposure,
        provable); the honest 3's core: "disk_saturation" — THE
        DECISION (the liar EXCLUDED, the goal proceeds)
t=450ms d2: THE VENDOR (the trust boundary): the claim priced 0.6,
        the two-record check (the fleet's state joins), the cross-check
        (the re-derivation) — the vendor's contribution, caveated
t=540ms THE CRASH (scripted, the season's honest fixture): the
        diagnostics' death between the effect and the record — the
        write-ahead's tombstone (the intent), the monitor's bands (the
        tiered: the local detection sharp), the restart (the ladder's
        rung, the budget's line)
t=630ms THE RECOVERY: the fresh process, the re-entry's verdict (the
        write-ahead + the arbiter: "replay"), the board's anti-entropy
        (the catch-up, the suffix verified) — the incident continues
t=720ms d3: THE REMEDIATION: the elevation (the consent's join, the
        per-call expiry at the gate), the fleet write (the count 1,
        the chains' records both sides)
t=810ms TENANT B's incident (the routine check, the 2 delegations):
        the fairness queue interleaves (B's wait bounded — the SLO),
        the seam's isolation (B's own namespace, the shared facts'
        digests), both incidents' goals proceed
t=900ms THE WEIGHTS' CHANGE (the composed run's governance event):
        the tiny artifact's candidate passes the gate (the eval + the
        battery re-proven + the k=3), the pin recorded, the load
        verified — the fleet's seat's behavior, audited
t=990ms d4: THE FOLD: the reporting's postmortem (the merged view, the
        vendor's priced evidence, the caveats) — the SystemAnswer
t=1080ms THE MERGE: the multi-region, multi-tenant chains — the
        citations' resolution (the doctrine's number 0, the liar's
        disagreement separated), the story verified
        THE TEAMRESULT: the termination GOAL_COMPLETE, the fields below
```

Every event's record: the chains' entries (the hashes, the citations), the logical clock's ledger (the budgets' consumption), the refusals' records (the liar's exclusion, the seam's refusals, the drift's absence). The demo renders the merged chain — never a staged transcript (the 07-11 discipline, regional edition).

### 4.3 The reconciliation (the thesis, executed)

The Season 07 baseline's `TeamResult` (the shared fields) vs. the regional run's (the same + the additions):

```
THE SHARED FIELDS (must match — the contracts' survival):
  termination: GOAL_COMPLETE (matches)
  delegations: 4 (matches — the liar's exclusion is the vote's, not
    the delegation's; the composition's count is the honest work)
  cause_correct: True (matches — the liar's vote did not corrupt the
    diagnosis: the tolerance's proof, in the field)
  report_delivered: True (matches — the fold crossed the regions)
  fleet_restart_count: 1 (matches — the write-ahead's verdict, the
    count unchanged across the distance)
THE ADDITIONS (the limits' fields — new, named, never contradicting):
  restarts: 1 (07-04's, unchanged)
  delivery_retries: 1 · replays: 1 (07-03's, unchanged)
  chain_merge_disagreements: 0 (07-06's, extended: the liar's TWO
    faces separated — the unexplained disagreements, still 0)
  vendor_priced_evidence / caveats (07-07's, unchanged)
  latency: {delegation_e2e: the observed vs. the budgeted,
            false_timeout_rate: 0, tail_survivals: N} [NEW — 08-01/02]
  byzantine: {liar_excluded: true, exposure_provable: true,
              vote_completed: true, detection_latency: the phases'
              logical ms} [NEW — 08-04/05]
  tenants: {isolation_violations: 0 (the doctrine's number, tenant),
            sla_holds: true, seam_refusals: N (audited),
            chargeback_agreement: true} [NEW — 08-06/07]
  weights: {pin_verified: true, gate_legs: 3/3 green,
            reproducibility: k=3 identical, drift: none} [NEW —
            08-08/09/10]
```

The reconciliation's assertion (the project's test): the shared fields compared, field by field, against the Season 07 baseline's semantics; the additions asserted present and green. **The thesis, executed in CI:** the contracts never knew the loopback — and now, provably, they never knew the distance, the liar, the tenants, or the learning either.

### 4.4 The three commands' contracts

- **`test`** — the full suite in CI time (<1s at the academy's scale): the battery's four branches (the delivery, the process, the peer — 07-09's 13 scenarios — plus the geo, the Byzantine, the tenant), the contracts' suite (the validators, the quorum's arithmetic, the vote's comparison, the seam's gates, the registry's refusals), and the composition's tests (the reconciliation, the merge's verification). The battery runs *before* the eval (07-09's order: the controls' green is the quality's meaning).
- **`demo`** — the composed incident, rendered from the chains: the timeline's events (§4.2), the liar's exposure (the transcripts' comparison, shown), the tenants' interleave, the weights' pin, the merged story — every line the records' derivation, never a staged narrative.
- **`eval`** — the report: the four families (07-11's) + the four limits' blocks (the latency, the Byzantine, the tenant, the weights — §4.3's additions), the doctrine's numbers (`chain_merge_disagreements: 0`, `tenant_isolation_violations: 0`, `byzantine_tolerance_proven: true`, `weights_pin_verified: true`), and the verdict (the SHIP/REFUSE line, the reconciliation's summary).

### 4.5 The composition's honesty (the notes, final form)

The simulation's three proofs (what the composed run *does* establish):
1. **The arithmetic's correctness:** the budgets' derivations hold under the matrix (the deadlines' consumption, the bands' bounds); the quorum's certificate and the vote's comparison are the proven structures.
2. **The decisions' correctness:** the machinery decides correctly in every scenario — the liar excluded (the tolerance), the seam's refusals (the isolation), the drift's detection (the pin), the deadlines' honest misses (the partition).
3. **The refusals' auditability:** every refusal is a record; the forensic questions ("who excluded the liar?", "why was the tenant's read refused?", "who authorized the weights?") answer from the links.

The inherited limits (what the composition *cannot* prove — stated in the README and the eval):
1. **The real network's weather** — the BGP events, the cable cuts, the peering disputes: the logical clock proves the arithmetic, never the weather.
2. **The unscripted adversary** — the production's liar with the budget we did not model: the scripted shapes are the four; the adversary's imagination is not.
3. **The real contracts** — the production tenants' lawyers, SLAs, and adversaries: the simulated principals are fixtures.
4. **The real scale** — the production weights' gigabytes, GPU-days, and emergent behaviors: the tiny artifact is the pipeline's form, not the scale's claim.

## 5. Fundamental Concepts

- **The wiring order** — the composition's sequence: each stage's invariants asserted at build; the misconfigurations die named.
- **The composed incident** — the timeline's events: every layer firing, every event recorded (the chains' entries, the clock's ledger).
- **The reconciliation** — the shared fields (the baseline's semantics, matching) + the additions (the limits' fields, named): the thesis, executed.
- **The liar's legitimate disagreement** — the two faces as the merge's expected data, separated from the doctrine's number.
- **The commands' contracts** — the test (the battery + the suite, the controls before the eval), the demo (the records' derivation), the eval (the four families + the four blocks).
- **The composition's honesty** — the three proofs and the four inherited limits: the notes, final form.

## 6. Technical Architecture

```
FLEET-TEAM-REGIONAL (the season project — the composition)
─────────────────────────────────────────────────────────
   the matrix + the budget (08-01/02: the config, the validator)
      |
      v  the board quorum (08-03: 3 replicas, W=2, the dial)
      |
      v  the specialists (07-07's tokens; 08-02's tiered monitors)
      |     the FOURTH SEAT: the scripted Byzantine (08-04's shapes)
      |
      v  the vendor (07-07/08: the card, the mint, the pricing)
      |
      v  the tenants (08-06/07: the registry, the fairness queue,
      |     the seams' gates)
      |
      v  the weights (08-08/09/10: the registry, the gate, the pin)
      |
      v  the supervisor (07-11's composition root, regional edition)
      |     the Byzantine quorum's collector (08-05's voting)
      |
      v  the harness (the seeded scenario, the causal assertions)
      |
      v  THE THREE COMMANDS: test | demo | eval
```

## 7. Internal Execution Details

The composition's test (the reconciliation's assertion — the project's core test):

```python
def test_the_reconciliation():
    """The thesis, executed: the shared fields match the Season 07
    baseline's semantics; the limits' fields are additions."""
    result = run_composed_incident(scenario=REGIONAL_SCENARIO)
    # THE SHARED FIELDS (the contracts' survival)
    assert result.termination == Termination.GOAL_COMPLETE
    assert result.delegations == 4
    assert result.cause_correct is True
    assert result.report_delivered is True
    assert result.fleet_restart_count == 1
    # THE ADDITIONS (the limits' fields — green)
    assert result.latency.false_timeout_rate == 0
    assert result.byzantine.liar_excluded is True
    assert result.byzantine.vote_completed is True
    assert result.tenants.isolation_violations == 0
    assert result.weights.pin_verified is True
    assert result.weights.gate_legs == 3
    # THE MERGE (the doctrine's number, extended)
    assert result.chain_merge_disagreements == 0   # the unexplained
    assert result.byzantine.faces_exposed >= 1     # the expected
```

The composition's modules (the project's layout): `matrix.py` (08-02), `quorum.py` (08-03), `voting.py` (08-05), `tenants.py` (08-06/07), `weights.py` (08-09), `governance.py` (08-10), `fleet.py` (the Season 07 substrate, regional), `cli.py` (the three commands), `tests/` (the battery's four branches + the contracts + the composition).

## 8. Diagrams

```
THE COMPOSED RUN (the timeline, one line per event)
────────────────────────────────────────────────────
t=0    the goal (tenant A's fan, the fairness queue)
t=10   the plan (d1 diag, d2 VENDOR, d3 rem, d4 report)
t=90   d1: the delegation (the budget's line)
t=180  the board: the quorum's certificate (W=2, the leader 2ms)
t=270  the liar's vote, PHASE 1 (the two faces, scripted)
t=360  PHASE 2: the comparison — the liar EXCLUDED, the decision
t=450  d2: the vendor's claim (priced 0.6, the layers' checks)
t=540  THE CRASH (the tombstone; the tiered bands)
t=630  the recovery (the verdict "replay"; the anti-entropy)
t=720  d3: the elevation's join, the fleet write (count 1)
t=810  tenant B's interleave (the SLO's bounded wait)
t=900  the weights' change (the gate's 3 legs; the pin; the load)
t=990  d4: the fold (the merged view, the caveats)
t=1080 THE MERGE (the story verified; the numbers green)
       THE RECONCILIATION: shared match; additions green.
```

## 9. Code Examples

The harness's causal wait (the composition's orchestration — the project's shape):

```python
def wait_for_story(merge, *, predicate, budget_ms: int) -> dict:
    """The causal poll: never the sleep. The harness waits for the
    merged story's predicate (the citations resolved, the liar's
    exposure present) within the LOGICAL budget — the clock's
    arithmetic, never the wall-clock's spin."""
    waited = 0
    while waited <= budget_ms:
        story = merge()
        if predicate(story):
            return story
        waited += LOGICAL_TICK        # the clock's advance (accounted)
    raise HarnessBudgetExceeded(
        f"the story's predicate unmet at {budget_ms}ms logical — "
        "the causal wait's budget: the harness's own deadline")
```

The composition's discipline: the waits are the logical clock's ticks (the accounting), the assertions are the story's properties (the citations, the exposures), and the wall-clock never enters the test's semantics — the 07-06 harness, regional edition.

## 10. Practical Engineering Scenarios

**Scenario 1 — The liar and the tenant, together.** The composed run's densest moment: the Byzantine vote (t=270–360) overlaps tenant B's arrival (the fairness queue's interleave). The liar's exclusion (the vote's comparison) must not delay B's 2 delegations beyond the SLO — the fairness queue's weights hold (the vote's phases are the supervisor's work, not the queue's), and B's wait is bounded (the interleave's assertion). *The lesson:* the limits *compose* — the liar's tolerance and the tenant's fairness are independent machinery, and the composition proves the independence (the one does not break the other's numbers).

**Scenario 2 — The crash across the regions.** The diagnostics' death (t=540) with the board's quorum behind it: the crash's window (the write-ahead's tombstone) and the *quorum's* window (the replica's catch-up) are distinct — the recovery's verdict (the write-ahead + the arbiter) and the board's heal (the anti-entropy) are separate machinery, both firing, both recorded. The reconciliation's numbers: the count 1 (the write's exactly-once, held), the anti-entropy's lag (bounded, caught up). *The lesson:* the Season 07 disciplines (the write-ahead) and the Season 08 additions (the quorum) are *layers*, not alternatives — the composition's crash tests both, and both hold.

**Scenario 3 — The eval's four blocks, read as one verdict.** The production's review meeting: the eval's output on one page — the four families (the task, the trajectory, the cost, the seam) and the four blocks (the latency, the Byzantine, the tenant, the weights), each with its numbers and its doctrine's line. The reader's questions (the 07-12 checklist, extended): which fault classes are proven? (crash, malicious, **byzantine** — the metadata's upgrade, displayed); what are the isolation's violations? (0 — the tenant's doctrine's number); what is the weights' provenance? (the pin's four elements, verified); what is the false-timeout rate? (0 — the budget's cardinal sin, absent). *The lesson:* the eval is the doctrine's *display* — the numbers the chapters built, arranged as the verdict the reviewer reads.

## 11. Common Mistakes

1. **The composition's staging** — the demo that narrates the timeline without the chains' records: the 07-11 discipline, regional edition — the story is the *merge's derivation*, never the renderer's.
2. **The reconciliation's cherry-pick** — the shared fields asserted but the additions skipped (or vice versa): the thesis is *both* lists — the contracts' survival AND the limits' additions; the half-assertion is the half-truth.
3. **The wiring's improvisation** — the composition assembled ad hoc (the board after the tokens, the tenants after the incident): the wiring order is the *invariants'* order — each stage's checks assume the prior's structures, and the improvisation is the build's mystery.
4. **The limits' conflation in the merge** — the liar's two faces counted in the doctrine's number: the separation (the adversary's expected contradictions vs. the unexplained disagreements) is the eval's accounting — the conflated number is either the false alarm or the hidden bug.
5. **The inherited limits' omission** — the composition's README that claims the run "proves the regional fleet": the three proofs and the four limits are the honest form, and the omission is the oversell (the battery's metadata's whole point, applied to the composition itself).

## 12. Security Implications

- **The composition as the attack's terrain:** every seam the chapters built is present in the composed run — and the battery's branches (the geo, the Byzantine, the tenant) are the *composed* scenarios: the attacks against the composition, not just the units. The liar *and* the partition: the vote's quorum behind the degraded region; the tenant *and* the drift: the seam's adapter arriving tampered — the branches' combinations are the adversary's real terrain, and the composition's battery must name which combinations it covers (and which remain future work — the honest scope).
- **The forensic's composed join:** the postmortem's questions span the layers — "who excluded the liar, on whose evidence, while which tenant's quota was active, under which weights' behavior?" — the answers join across the chains (the vote's certificate, the tenant's ledger, the weights' record): the composition's merge is the *whole* forensic's substrate, and the reconciliation's record is the join's proof.
- **The blast radius's composed form:** the composed failure's radius — the liar's vote (contained by the tolerance), the region's crash (contained by the quorum), the tenant's burst (contained by the queue), the weights' drift (contained by the pin) — each contained by *its* machinery, and the composition's security statement is the *product*: the fleet that contains all four is the fleet whose each container held, proven together.

## 13. Performance Considerations

- **The composed run's time:** the logical clock's ~1080ms of composed distance, executed in the real ~1s (the accounting's arithmetic, no sleeps) — the incident's whole story in CI time. The demo's rendering (~2s with the prints) and the suite's total (<1s) — the academy's scale, the honest numbers.
- **The state's footprint:** the five chains (the supervisor's, the three specialists', the liar's own — the exposure's records), the three replicas' logs, the two tenants' ledgers, the weights' artifact (the kilobytes) — the composition's total footprint is the megabytes' order: the honest scale, stated in the README.
- **The battery's composed branches' cost:** the geo (the partition's scenario, the logical waits), the Byzantine (the vote's phases, the scripted shapes), the tenant (the queue's A/B, the seam's refusals) — each branch ~100ms real, the four branches under a second: the CI's form, the composition's price.
- **The eval's four blocks** (the numbers, restated): the latency's (the observed/budgeted, the false-timeout 0, the survivals), the Byzantine's (the exclusion, the exposure, the detection's latency), the tenant's (the violations 0, the SLO's hold, the refusals audited), the weights' (the pin, the legs, the reproducibility) — the family's four additions, the reconciliation's display.

## 14. Engineering Trade-offs

- **The composition's depth vs. the CI's budget:** the full composition (every branch, every scenario) against the CI's minute: the academy's scale fits; the production's (the real regions, the real latencies) does not — the composed *tests* are the logical form (the accounting), and the production's *drills* are the staged form (the chaos engineering's lineage): the two forms, honestly separated.
- **The scenario's density vs. the debug's clarity:** the composed incident (the liar + the crash + the tenants + the weights) is the *exam*, but the *chapters'* scenarios (the isolated units) are the teaching: the composition without the units is the mystery; the units without the composition are the trivia. The project ships both: the suite's unit tests and the composition's run.
- **The reconciliation's strictness:** the shared fields' *exact* match (the Season 07 semantics, unchanged) against the additions' *growth* (the fields the limits add): the strict match is the thesis's proof; the lenient ("close enough") is the drift's opening. The strictness is the composition's contract.
- **The demo's fidelity vs. the readability:** the chains' raw records (the hashes, the digests) against the operator's story (the timeline, the names): the demo renders the *derivation* (the records' walk, the citations' resolution shown) — the readability is the rendering's craft, never the records' substitution.

## 15. Official References

- The academy's own anchors (the composition's sources): `08-01..10` (each chapter's machinery — the wiring's stages), `07-11` (the baseline — the reconciliation's shared fields), `07-06` (the merge — the multi-region extension), `07-09` (the battery — the branches' pattern).
- The verified papers (the composition's citations, all resolved 2026-12-28): the geo set (2505.23554, 2610.14571 — the placement's context), the Byzantine anchor (2512.17913 — the tolerance's LLM-era form), the multi-tenant set (2310.18547, 2609.18112, 2603.10726 — the isolation's serving-layer forms), the weights set (2106.09685, 1810.03993, 2410.07706, 2310.05915, 2607.17205, 2512.20629 — the map and the license).
- The canonical lineage: the Tail at Scale (the latency's doctrine), the Byzantine Generals/PBFT (the vote's shape), DRF (the queue's shape), CAP (the dial's vocabulary).

## 16. Practical Exercises

1. **The wiring's build** (90 min): the composition's stages (each with its invariants asserted) — the lab's §13: the misconfigurations' refusals (the two write tokens, the mis-spanned quorum, the tenant's cross-namespace, the unpinned weights — each dying named at build).
2. **The timeline's trace** (60 min): the composed incident's run, the timeline's events asserted (each event's chain records, the clock's consumption), the liar's exposure's evidence (the transcripts' comparison, shown), the reconciliation's two lists.
3. **The commands' contracts** (45 min): the three commands' outputs, read as the reviewer: the test's battery-before-eval order, the demo's derivation (the records, not the narrative), the eval's four blocks (the doctrine's numbers, displayed) — the composition's deliverables, exercised.

*(The full exercise set: `seasons/season-08/exercises/exercise-08-11.md`.)*

## 17. Knowledge Review

1. The wiring order and its rationale: why the board's quorum before the specialists, the tenants before the incident, the weights before the load? What does each stage's invariants' check assume?
2. The composed timeline: walk the 12 events (t=0 to t=1080), naming each layer's machinery that fires and the record each event leaves.
3. The reconciliation's two lists: the shared fields (why must they match the baseline?) and the additions (why are they *additions*, never contradictions?). State the thesis in one sentence.
4. The liar's legitimate disagreement: why does the merge's accounting separate it from the doctrine's number, and what would each conflation (the false alarm, the hidden bug) look like?
5. The composition's honesty: the three proofs (the arithmetic, the decisions, the refusals) and the four inherited limits (the weather, the adversary, the contracts, the scale) — name each and where it is stated.

## 18. Chapter Examination

**Question 1 (the composition's design):** Your team must deploy the regional fleet with: 3 regions, f=2 Byzantine tolerance, 3 tenants (the shares 50/30/20), and the per-tenant adapters (the LoRA form). Derive: the voting set's size (N ≥ 3f+1 = 7), the quorum's replicas (the odd N across the regions — state the tension with the 3 regions and the resolution), the fairness weights' SLO derivation, and the governance's per-adapter requirements — the composition's table, filled.

**Question 2 (the composed forensic):** The postmortem's question: "the tenant B's remediation write was authorized, but the diagnosis's verdict was the liar's face — trace both." Walk the joins: the verdict's certificate (the transcripts, the exposure), the write's authorization (the elevation's chain, the consent's join), and the two records' independence (the liar's exclusion did not — and must not — affect B's own incident's authorization). What does the *independence* prove about the composition?

**Question 3 (the honesty, final):** The production team reads the project's eval and asks: "so we're fault-tolerant, tenant-isolated, and self-improving?" Write the honest answer: the metadata's proven list (crash, malicious, byzantine — the conditions), the isolation's number (the violations 0 — the tested scope), the weights' claim (the pipeline's governance, not the scale's capability), and the four inherited limits — the two-paragraph answer that keeps the claim and the truth aligned.

*(The exam's key, the rubric, and the remediation bank: `assessments/season-08/`.)*

*Chapter 08-11 of the MCP & Agentic AI Engineering Academy's Season 08. The honest notes: the regions are simulated (the logical clock — the distance is accounting, never the sleep); the liar is scripted (the tolerance is proven against the controlled shapes); the tenants are fixtures (the isolation is real machinery); the weights are tiny (the governance is the scale-free form). The reconciliation: the contracts survived every limit — proven, not claimed. All third-party material cited remains the property of its respective owners.*
