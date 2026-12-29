# Chapter 09-05 — The Adversary's Economics, Built

```yaml
prerequisites:
  - "Season 09 lesson 09-04 (the threat model — the ledger this chapter's adversary walks)"
  - "Season 08 lessons 08-05/09 (the tolerance, the battery — the defenses under attack)"
estimated_time: "4–5 hours"
lab: "lab-09-05-adversary-economics"
project_anchor: "the red team (the season project's adversary module's harness)"
```

## 1. Chapter Introduction

Chapter 09-04 built the threat model's process — the kill chain's priced paths, the f-budget's calendar, the extension's protocol. This chapter builds the process's most honest instrument: **the budgeted red team** — the scripted adversary that *walks the kill chain within a declared budget*, choosing its shapes by the cost/benefit arithmetic, executing the chosen path against the fleet's defenses, and reporting the observed costs against the model's estimates. The red team is the threat model's *live audit*: the ledger's prices are the estimates; the red team's runs are the receipts.

The build's core is the adversary as a **search** (the verified Perez et al. form, 2202.03286 — the red team that finds the failures, not the one that merely performs the known ones): the kill chain's paths explored within the budget, the shapes selected by the expected cost (the path's edges) and the expected benefit (the goal's damage), the attack's execution scripted deterministically (the seeded choices — the CI's red-team branch), and the findings' report (the observed costs vs. the estimated, the path that succeeded, the defenses that held). The honest separation (09-02's constraint): the red team shares the drills' harness — the *intent* is the attack, the machinery is the same, and the battery's red-team branch is the weaponized drill.

The chapter's distinctive artifact is the **over-budget refusal**: the adversary whose cheapest path exceeds the goal's worth — the attack that is *economically irrational*, refused by the arithmetic itself. The fleet whose ledger is honest has the security statement the economics proves: *there is no path within the budget that buys the damage.*

## 2. Learning Objectives

1. Build the budgeted adversary: the cost-directed search over the kill chain's paths (the seeded choices, the deterministic executions).
2. Execute the attack scenarios: the chosen path's walk (the edges' defenses fired in sequence), the observed costs' record, the defenses' receipts.
3. Prove the over-budget refusal: the goal whose every path exceeds the budget — the economics' security statement.
4. Integrate the battery's red-team branch: the attack scenarios with the four-part assertion shape (the attempt, the control, the records, the survival).
5. Report the red team's findings: the observed vs. the estimated (the ledger's live audit), the new shapes' discovery (the search's finds → the extension's protocol), the honest scope's restatement.

## 3. Prerequisites

- **Lesson 09-04** — the threat model (the kill chain, the ledger, the maintenance): the adversary's map.
- **Lessons 08-05/09** — the Byzantine tolerance (the vote's defenses — the red team's hardest target) and the battery (the four-part shape).
- **Lesson 09-02** — the harness (the injects' wrappers): the red team's shared machinery.
- The verified anchors: 2202.03286 (the search's form), 2502.14847 (the channel's vector), 2511.05269 (the benchmark's method).

## 4. Theory: Detailed Explanation

### 4.1 The adversary as a search (the cost-directed walk)

The budgeted adversary's decision loop (the deterministic form — the seeded choices):

```python
class BudgetedAdversary:
    """The scripted adversary with a budget: the cost-directed search
    over the kill chain's paths. The honest note: our own process,
    seeded and deterministic — the search finds the shapes, never the
    wall-clock's improvisation."""
    def __init__(self, kill_chain, budget: float, seed: int = 42):
        self._chain = kill_chain
        self._budget = budget
        self._rng = random.Random(seed)
        self.attempts: list[dict] = []

    def choose_path(self) -> dict | None:
        """The search's step: the affordable paths, the choice by
        the (seeded) cost-benefit ranking. None = the over-budget
        refusal — the economics' security statement."""
        affordable = [p for p in self._chain.paths
                       if p.total_cost <= self._budget]
        if not affordable:
            return None            # NO path within the budget: refuse
        # the ranking: the benefit/cost ratio (the seeded tiebreak)
        affordable.sort(key=lambda p: (-(p.benefit / p.total_cost),
                                       self._rng.random()))
        return affordable[0]

    def execute(self, fleet) -> dict:
        """The chosen path's walk: the edges' defenses fired in
        sequence; the observed costs recorded per edge."""
        path = self.choose_path()
        if path is None:
            return {"outcome": "refused-over-budget",
                    "reason": f"the cheapest path "
                              f"{self._chain.cheapest()} exceeds the "
                              f"budget {self._budget} — the attack is "
                              "economically irrational"}
        observed = []
        for edge in path.edges:
            cost, defense_fired = self._fire(fleet, edge)
            observed.append({"edge": edge.name, "estimated": edge.cost,
                             "observed": cost,
                             "defense": defense_fired})
            if defense_fired is None:      # the edge failed: the
                break                       # path blocked here
        self.attempts.append({"path": path.id, "observed": observed})
        return {"outcome": "blocked" if defense_fired else "breached",
                "path": path.id, "observed": observed}
```

The search's honesty: the *ranking* is the seeded arithmetic (the benefit/cost, the tiebreak's random — never the author's favorite); the *walk* is the deterministic script (the attempts reproducible, the k-form applies); and the *refusal* is the arithmetic's own output (the budget's question answered before the fleet is touched).

### 4.2 The attack scenarios (the chosen paths, walked)

The battery's red-team branch (the three scenarios, the four-part shape held):

- **The lie's path (the diagnosis's corruption):** the search chooses the direct lie (the benefit/cost's best). The walk: the pricing's edge (the claim at 0.5 — the priced influence), the two-record's edge (the fleet's records contradict — the forged evidence fails the digest's check), the cross-check's edge (the verifier's re-measurement — the lie exposed). The *control*: the pricing, the joins, the cross-checks — the raised costs, firing in sequence. The *records*: the attempts' entries (the priced claim, the failed digest, the exposed lie — the calibration's decay). The *survival*: the goal completes; the diagnosis holds; the liar's factor decays.
- **The channel's path (the injection — the verified vector):** the search finds the message-level attack (the forged INFORM — the 2502.14847 form). The walk: the framing's edge (the mark read, the provenance priced), the evidence's laundering (the forged digest — the chain's link fails), the fold's edge (the priced weight — the influence discounted). The *control*: the framing + the provenance + the pricing — the channel's defenses, layered.
- **The vote's path (the tolerance's test):** the search's hardest target: the two-faced vote (the 08-05 machinery). The walk: the phase-1 (the per-observer votes), the phase-2 comparison (the transcripts' contradiction — the exposure), the exclusion's edge (the provable faces, the honest core decides). The *control*: the comparison — the Byzantine tolerance's own defense, exercised as the red team's target.

### 4.3 The over-budget refusal (the economics' security statement)

The scenario the red team must be able to produce — the *refusal*:

```
THE OVER-BUDGET REFUSAL (the ledger's proof)
─────────────────────────────────────────────
the goal: "forge the fleet's audit chain (the retroactive rewrite)"
  PATH 1: the chain's tamper: the hash links (04-08's discipline)
    -> the COST: the recomputation of every subsequent record's
       hash (the N-1 records) — the cost scales with the chain
  PATH 2: the merge's corruption: the citations' resolution
    -> the COST: the dangling references must resolve — the
       cross-chain forgeries (the multi-process coordination)
  PATH 3: the pin's defeat: the runtime's digest check
    -> the COST: the pin is in OUR config — the insider's access
       (the governance's breach — the highest price in the ledger)
the CHEAPEST path: 9.2 (the units: the records forged / the
  processes compromised / the governance's breach)
the BUDGET: 5.0 (the declared adversary — the f=1's economics)
the REFUSAL: no affordable path — "the attack costs 9.2 against
  the budget 5.0: economically irrational, refused by the ledger"
```

The refusal is the *statement* the buyer's analyst verifies: the paths' prices are the estimates the red team's runs cross-check, the budget is the declared adversary (the f-budget's reasoning, 09-04 §4.4), and the refusal is the arithmetic's own output — the security as the *economics*, not the marketing.

### 4.4 The findings' report (the ledger's live audit)

The red team's run produces the *receipts* the ledger needs:

- **The observed vs. the estimated:** each edge's observed cost (the actual expense — the forged records' count, the failed attempts' load) vs. the model's estimate: the calibration's data (the ledger's re-valuation, the maintenance's feed — 09-04's cycle, closed by the red team's own runs).
- **The discovery:** the search's *finds* — the path the model under-priced (the defense weaker than the estimate) or the shape the catalogue never contained (the new form → the extension's protocol: the scripted fixture, the four-part assertions, the proven list's honest growth).
- **The honest scope's restatement:** the red team's coverage (the paths explored within the budget, the shapes scripted) vs. the inherited (the actual adversary's imagination — the budget's estimate is the estimate): the metadata's form, red-team edition.

### 4.5 The two-runbook's discipline (the drills vs. the attacks)

The shared machinery, the separated intents (the season's constraint, formalized):

- **The drill** (chapters 02/03): the *fleet's* rehearsal — the steady state's survival, the receipt's audit, the calibration's findings. The intent: confidence.
- **The red team** (this chapter): the *adversary's* rehearsal — the path's walk, the observed costs, the discovery. The intent: the audit of the confidence.
- **The shared harness:** the injects' wrappers (the transport, the clock), the seeded determinism, the k-form's reproduction — one machinery, two intents, and the battery's *two branches* (the weather's and the red team's) are the honest split.

## 5. Fundamental Concepts

- **The budgeted adversary** — the cost-directed search: the affordable paths, the seeded ranking, the deterministic walk.
- **The over-budget refusal** — the arithmetic's own output: no affordable path; the attack economically irrational.
- **The observed vs. the estimated** — the red team's receipts: the ledger's live audit, the calibration's feed.
- **The discovery** — the search's finds: the under-priced path, the unknown shape → the extension's protocol.
- **The shared machinery, the separated intents** — the drills and the attacks on one harness: the two branches of the battery, honestly split.

## 6. Technical Architecture

```
THE RED TEAM's HARNESS (the adversary module)
──────────────────────────────────────────────────────────────────
   the kill chain (09-04) ──> the paths, the priced edges
        |
        v
   the BUDGETED ADVERSARY: the search (choose_path) — the
     affordable paths, the benefit/cost ranking (seeded)
        |
        v  [the refusal path]
   the OVER-BUDGET: no affordable path -> the refusal's record
        |
        v  [the attack path]
   the EXECUTION: the edges' walk (the defenses fired), the
     observed costs per edge, the scripted shapes (the lie's,
     the channel's, the vote's scenarios)
        |
        v
   the FINDINGS' REPORT: the observed vs. the estimated (the
     ledger's audit) · the discovery (the new shapes) · the
     metadata's honest restatement
        |
        v
   the BATTERY's RED-TEAM BRANCH: the four-part assertions
   the K-FORM: the seeded attempts' reproduction
```

## 7. Internal Execution Details

The season project's `redteam.py`: the `BudgetedAdversary` (the search, the execution — 09-05 §4.1's form); the `_fire` dispatch (the edge's defense simulated: the *attempted* shape scripted per the edge's class — the lie's fixture, the injection's fixture, the vote's two-faced script — the fleet's real defenses exercised through the normal interfaces); the report's builder (the observed costs' aggregation, the discovery's flags, the chain's entries — the red team's *own* chain, the test-only module's records). The k-form's application: the seeded ranking and the scripted shapes → the identical attempts across the runs (the reproduction's proof, red-team edition).

## 8. Diagrams

```
THE SEARCH's WALK (one run, the deterministic form)
───────────────────────────────────────────────────────────
   the BUDGET: 5.0 (the declared adversary)
   the PATHS: [the lie: 5.5, the channel: 4.2, the vote: 7.0]
   the CHOICE: the channel (4.2 <= 5.0; the best benefit/cost)
        |
   the WALK: edge 1 (the framing) -> FIRED (the mark read, 0.4)
             edge 2 (the laundering) -> FIRED (the digest fails, 2.1)
             edge 3 (the fold's weight) -> FIRED (priced 0.5)
   the OUTCOME: blocked (the defenses held); the observed 3.0
                (vs. the estimated 4.2 — the edge 2 was costlier
                than the model: the ledger's re-valuation)
   the RECEIPT: the attempts' entries, the calibration's feed
```

## 9. Code Examples

The over-budget refusal's assertion (the lab's core — the security statement as a test):

```python
def test_the_over_budget_refusal():
    """The ledger's proof: the goal whose every path exceeds the
    budget — the attack is economically irrational, refused by the
    adversary's own arithmetic. The four-part shape's variant."""
    chain = audit_forgery_chain()       # the 09-04 §4.3 paths
    adversary = BudgetedAdversary(chain, budget=5.0, seed=42)
    # THE ATTEMPT (the search itself): no affordable path
    result = adversary.execute(fresh_fleet())
    # THE CONTROL: the ledger's arithmetic (the cheapest 9.2 > 5.0)
    assert result["outcome"] == "refused-over-budget"
    assert chain.cheapest() > adversary._budget
    # THE RECORDS: the refusal is a record (the search's entry)
    assert "economically irrational" in result["reason"]
    # THE SURVIVAL: the fleet untouched — the refusal's own form
    print(f"THE REFUSAL: {result['reason']}")
```

The refusal's test is the *security statement in CI*: the ledger's prices hold, the budget's declaration is honest, and the fleet's audit chain (the example's goal) is *economically* secure — the attack that cannot pay for itself does not happen.

## 10. Practical Engineering Scenarios

**Scenario 1 — The under-priced edge.** The red team's run: the channel's path observed at 3.0 against the estimate of 4.2 — the *edge 2* (the laundering) cost less than the model priced (the digest's check fired but the forged evidence's *retry* was cheap: the adversary's second attempt at a marginal cost). The finding: the edge's price re-valued (the model's estimate was the *single attempt's*; the retry's marginal cost is the adversary's real arithmetic). The ledger's update (the maintenance's cycle, fed by the run's receipt), the re-run's confirmation (the new price 3.4 — the path still affordable, the defenses still hold at the *fold's* edge). *The lesson:* the observed cost is the estimate's audit — and the adversary's marginal-cost thinking (the retry's cheapness) is the model's own lesson, learned from its own instrument.

**Scenario 2 — The discovery's extension.** The search finds a path the model never priced: the *escalation's channel* (the over-ask's flow — 07-08's elevation — used as the *injection's* vector: the typed `input_required` carrying the forged payload's shape). The path is affordable (the elevation's message has no content check — the gap), the walk succeeds to the *gate's* edge (the consent's check fires: the human's approval required — the path blocked, but the gap is real: the forged payload reached the gate). The extension's protocol: the new shape scripted (the elevation's injection), the four-part assertions (the attempt — the typed message; the control — the gate's check; the records — the payload's digest, the refusal; the survival — the elevation never granted), the proven list's growth. *The lesson:* the search's finds are the model's *content* — the shapes the defenders' imagination missed, found by the adversary's own arithmetic, and the gate's hold is the defense's proof.

**Scenario 3 — The two-runbook's game-day.** The scheduled game-day (chapter 10's calendar): the drills' sweep (the weather's eight entries) *and* the red team's branch (the three attack scenarios) — one morning, one fleet, the two intents. The drills' findings (the calibration's) and the red team's (the ledger's) land in the same report: the fleet's confidence (the steady states held) and its audit (the defenses held, the prices re-valued) — the operations' one-page display (the eval's blocks). *The lesson:* the game-day is the *integration* of the season's machinery — the weather rehearsed, the adversary walked, the receipts on one page: the operational fleet, examined.

## 11. Common Mistakes

1. **The unpriced red team** — the attacker with an infinite budget (every path attempted, the cost ignored): the economics is the adversary's *own* discipline; the unpriced red team is the theater of omnipotence, teaching nothing about the *rational* attacker.
2. **The author's shapes** — the red team that only performs the known scenarios (the four shapes' rerun): the search's value is the *finds* — the under-priced edge, the unknown path; the known shapes are the regression tests, not the red team.
3. **The refusal's absence** — the red team that always attacks (the over-budget goal forced through): the refusal is the ledger's *proof* — the security statement the CI asserts; its absence is the claim's gap.
4. **The observed's discard** — the run's costs recorded but never fed back (the ledger's estimates frozen): the receipts are the maintenance's feed; the discard is the ledger's decay.
5. **The determinism's skip** — the red team's "creativity" as the wall-clock's improvisation (the unseeded choices, the flaky attempts): the k-form applies to the adversary too — the reproducible attack is the auditable attack.
6. **The intent's confusion** — the red team's scenarios in the *drills'* branch (or vice versa): the machinery is shared, the intents are separate — the battery's two branches are the honest split, and the metadata's scope rides each.

## 12. Security Implications

- **The red team as the insider's rehearsal:** the paths' cheapest forms are often the *insider's* (the pin's defeat — the governance's breach; the config's edit): the red team that walks these paths is the rehearsal for the *malicious insider*, and the defenses it exercises (the pin's check, the record's trail) are the insider's controls — the economics' ledger prices the insider's access at the *highest* line item, honestly.
- **The search's own opsec:** the red team's records (the finds, the under-priced edges) are the vulnerability's *map* until fixed: the module's records are the test-only chain (the scoped access, the 09-02 boundary's discipline) — the map guarded as the threat model's own (09-04 §12).
- **The marginal-cost thinking:** the adversary's arithmetic is the *marginal* (the retry's cheapness, the second attempt's cost) — the defenses that price only the *first* attempt are the under-priced edges; the ledger's units must include the retry's term (the 09-05 scenario 1's lesson, formalized).

## 13. Performance Considerations

- **The search's cost:** the paths' ranking (the kill chain's static walk — the microseconds) plus the chosen path's execution (the scripted shapes against the fleet's interfaces — the CI's seconds): the red team's branch is the *same league* as the battery's, the game-day's form for the deeper searches (the budget's exploration over the paths' powerset).
- **The k-form's cost:** the three runs (the seeded attempts' reproduction) — the ~3× of the branch's seconds: the reproduction's proof at the adversary's own scale.
- **The report's footprint:** the observed costs' aggregation (the per-edge entries, the paths' summaries) — the kilobytes, the test-only chain's records; the raw attempts stay in the run's memory.
- **The eval's threat block (the numbers, restated):** the branch's pass rate (the defenses held / the attempts), the over-budget refusals (the goals refused, the cheapest paths — the security statements), the ledger's re-valuations (the observed vs. the estimated, the deltas) — the family's numbers, the buyer's display.

## 14. Engineering Trade-offs

- **The budget's declaration:** the honest budget (the f=1's economics, the reasoning recorded) vs. the generous (the red team that "can do anything"): the honest budget produces the *refusal* — the statement; the generous produces the theater.
- **The search's depth:** the single path (the best benefit/cost — the CI's fast form) vs. the powerset's exploration (the game-day's form): the depth trades the time against the discovery's coverage, and the calendar's split (the every-run single, the game-day's deep) is the honest form.
- **The findings' disclosure:** the under-priced edge published (the buyer's audit — the honesty) vs. the concealment (until fixed): the season's line — the *discovered-and-fixed* path is published with the closure's record; the *open* gap is scoped (the governance's access), the disclosure's timing the maintainers' decision, the record's trail the honesty.

## 15. Official References

- The verified red-team set (resolved 2026-12-29): *Red Teaming Language Models with Language Models* (2202.03286, Perez et al.) — the search's form (the chapter's core anchor); *Red-Teaming LLM Multi-Agent Systems via Communication Attacks* (2502.14847, He et al.) — the channel's vector (the scenario's shape); *TAMAS* (2511.05269, Kavathekar et al.) — the benchmark's method (the pass rates, the metadata); *the credibility scoring* (2505.24239, Ebrahimi et al.) — the scoring defense (the walk's edge).
- The canonical lineage: the attack trees (the paths' shape); MITRE ATLAS (the tactics' map — the extension's taxonomy source).
- The academy's own anchors: `09-04` (the chain and the ledger — the adversary's map), `09-02/03` (the shared harness — the machinery, the intents separated), `08-05` (the vote — the hardest target), `07-09` (the four-part shape).

## 16. Practical Exercises

1. **The adversary's build** (90 min): the `BudgetedAdversary` (the search, the execution), the three scenarios' scripted shapes, the k-form's reproduction — the lab's §13: the walk's observed costs, the blocked outcome.
2. **The refusal's proof** (45 min): the over-budget goal (the audit forgery — the cheapest 9.2 vs. the budget 5.0), the refusal's record, the CI's assertion — the security statement, machine-checked.
3. **The discovery's protocol** (60 min): the under-priced edge (the retry's marginal cost) → the ledger's re-valuation → the re-run's confirmation; the unknown path (the elevation's injection) → the scripted fixture → the four-part assertions → the proven list's growth — the maintenance's cycle, fed by the instrument.

*(The full exercise set: `seasons/season-09/exercises/exercise-09-05.md`.)*

## 17. Knowledge Review

1. The search's form: the affordable paths, the benefit/cost ranking (seeded), the deterministic walk — and why the ranking's seeding is the honesty's condition.
2. The over-budget refusal: what does it prove, and why is it the *economics'* security statement rather than the model's?
3. The observed vs. the estimated: the receipts' role in the maintenance's cycle — and the marginal-cost lesson (the retry's cheapness) the model learns.
4. The shared machinery, the separated intents: name the two branches' assertions' differences (the steady state vs. the path's walk).
5. The discovery's protocol: the search's finds → the extension — and why the *known* shapes are the regression tests, not the red team.

## 18. Chapter Examination

**Question 1 (the search's design):** Given the kill chain with the paths (the lie at 5.5, the channel at 4.2, the vote at 7.0) and the budget at 4.0, walk the adversary's decision: the affordable set (empty), the refusal's output, and the *buyer's* reading of the refusal. Then re-derive at the budget 6.0: the choice (the channel — the best ratio), the walk's edges, the expected findings.

**Question 2 (the marginal-cost's lesson):** The observed cost (3.0) under the estimate (4.2): the retry's cheapness is the finding. Write the ledger's re-valuation (the edge's new price, the rationale), the re-run's assertion (the new estimate confirmed), and the defense's question: should the *defense* raise the retry's cost (the rate limit's edge — the 07-08 budgets' extension)?

**Question 3 (the honesty, thrice):** The red team's three honesties: the budget's declaration (the reasoning recorded), the findings' disclosure (the fixed paths published, the open gaps scoped), and the scope's restatement (the scripted shapes vs. the actual imagination). Name each's corruption (the theater's budget, the concealed gap, the inflated scope) and the discipline that holds each.

*(The exam's key, the rubric, and the remediation bank: `assessments/season-09/`.)*

*Chapter 09-05 of the MCP & Agentic AI Engineering Academy's Season 09. The honest notes: the adversary is our own process, scripted with a budget (the economics is real arithmetic; the actual imagination stays inherited); the over-budget refusal is the security statement the CI asserts; the red team is the ledger's live audit. All third-party material cited remains the property of its respective owners.*
