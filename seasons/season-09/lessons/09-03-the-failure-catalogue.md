# Chapter 09-03 — The Failure Catalogue, Built

```yaml
prerequisites:
  - "Season 09 lesson 09-02 (the drill harness — the machinery this catalogue drives)"
  - "Season 08 lessons 08-02/03 (the budget, the quorum — the targets)"
estimated_time: "3–4 hours"
lab: "lab-09-03-failure-catalogue"
project_anchor: "the catalogue (the season project's weather module's entries)"
```

## 1. Chapter Introduction

Chapter 09-02 built the harness — the wrappers, the steady state, the disproof, the tripwires, the receipt. This chapter fills the **catalogue**: the weather's entries as *drills* — each class's shapes (09-01 §4.1), each shape's parameters, its target (which machinery it stresses), its metric (which doctrine number the disproof watches), its tripwire's bound, and its *expected finding* (the calibration's or the pass's form). The catalogue is the drill harness's menu: the CI's fast set (the every-run legs), the scheduled sweep (the full form), and the extension protocol (the production's incident reports feeding the new entries — the catalogue's maintenance).

The catalogue's discipline is the season's: each entry is a *complete drill specification* — not a vague shape ("make the network bad") but the four-step contract per entry: the steady state's watched fields, the inject's seeded parameters, the disproof's assertion, the tripwire's declared bound. The entry's *receipt* feeds the budget's audit; the entry's *pass* earns the confidence; the entry's *finding* (when it fires) is the calibration's or the machinery's named weakness.

The chapter also builds the **flap and the island** — the two shapes the Season 08 battery never ran: the partition that heals and breaks (the idempotence's stress), and the three-body partition (the region isolated from both others — the quorum's arithmetic at the edge). These are the catalogue's deepest entries, and their drills are the game-day's centerpiece.

## 2. Learning Objectives

1. Build the catalogue's entries: the four classes' shapes as complete drill specifications (the parameters, the targets, the metrics, the bounds, the expected findings).
2. Drill the loss class: the baseline drops, the burst, the asymmetry — the delivery's layers' receipts.
3. Drill the partition class: the clean cut (08-03's re-run), the flap (the idempotence's stress), the degradation (the inflation's masquerade), the island (the three-body arithmetic).
4. Drill the latency and clock classes: the slow disk (the bands' calibration), the skew (the reporting's tolerance).
5. Establish the extension protocol: the production's incident reports → the new entries (the catalogue's maintenance, the decay map's calendar).

## 3. Prerequisites

- **Lesson 09-02** — the harness (the wrappers, the capture, the disproof, the tripwires): the catalogue drives it.
- **Lesson 09-01** — the weather's classes (the shapes' production forms).
- **Lessons 08-02/03** — the budget (the receipts' lines) and the quorum (the partition's target).
- **Lesson 07-03** — the delivery's layers (the loss class's target).

## 4. Theory: Detailed Explanation

### 4.1 The catalogue's form (the complete entry)

```
A CATALOGUE ENTRY (the drill's complete specification)
───────────────────────────────────────────────────────
id: "loss/burst-1pct-200ms"
class: the loss
shape: the burst (the 1% rate within the 200ms window)
target: the delivery's layers (the window, the terminal table, the ladder)
metric watched: false_timeout_rate (the deadline's misfire — the
  steady state's field), delivery_retries (the receipt's counter)
steady state's fields asserted: goal_completes, isolation_violations,
  chain_merge_disagreements (the contract fields, strict)
tolerance: the retries ≤ the budgeted headroom's count (the noise's home)
tripwire: the degradation ≤ the line + 20%; the cascade = none outside
  the delivery's class
expected: PASS (the receipt agrees the budget: ~the headroom's cost);
  the finding's form if it fires: the dedupe's TTL vs. the burst's
  rate (the window's calibration)
schedule: every-run (the fast set)
```

The entry's *expected* field is the honesty: the drill's author states the finding's form *before* the run — the refutable hypothesis, the chaos method's own step 2, made explicit. The finding that arrives in the *unexpected* form is the double finding: the machinery's weakness *and* the catalogue's calibration (the entry's author did not model the shape correctly).

### 4.2 The loss class's entries (the delivery's receipts)

- **The baseline drops** (`loss/baseline-0.01`): the steady 0.01% — the *always-on* weather (the production's floor). The receipt: the rare retry, the deadline's survival, the budget's headroom barely touched. The drill's value: the *steady* form — the receipt's baseline, the comparison's ground.
- **The burst** (`loss/burst-1pct-200ms`): the window's rate — the drops clustered. The receipt: the retries clustered (the ladder's backoff within the window), the dedupe's hits (the duplicates absorbed), the overhead itemized. The stress: the *burst* is the dedupe's TTL test (07-03's window — the duplicates arriving within the window's life).
- **The asymmetry** (`loss/asymmetric-ack`): the request survives, the response dies (the direction's cut — 09-01's scenario 3). The receipt: the retry against the *landed* write (the dedupe's proof: the count stays 1), the ladder's termination (the replayed receipt — the ambiguity resolved). The stress: the symmetric drills never exercised the *response's* death alone.

### 4.3 The partition class's entries (the quorum's edge cases)

- **The clean cut** (`partition/clean`): the 08-03 re-run at the harness's level — the minority's typed refusal, the majority's continuation, the heal's catch-up. The entry's role: the *baseline* — the new drills' comparison.
- **The flap** (`partition/flap-3x`): the heal-and-break, three times. The stress: the *idempotence* (09-01's scenario 2): the catch-up runs three times; the positions must not double; the anti-entropy's suffix must be the *same* the third time as the first. The metric watched: `chain_merge_disagreements` (the merge's number — the flap's corruption would show) and the fleet's count (the writes' exactly-once). The expected finding's form: the dedupe's TTL vs. the flap's interval (the window that expired between the flaps — the poison replay's shape, at the partition's scale).
- **The degradation** (`partition/degraded-10pct`): the link at 10% capacity — the partition that is also a congestion. The stress: the *metamorphosis* (09-01's class 3): the latency's inflation masquerading as the partition; the fleet's bands must not restart the healthy (the tripwire's cascade check: the restarts are outside the inject's class). The metric: the false-timeout rate (the deadline's misfire under the inflation).
- **The island** (`partition/island-3body`): the region isolated from *both* others (the three-body form: virginia↔frankfurt alive, singapore alone). The stress: the *quorum's arithmetic at the edge* — the island's writes refuse (1 of 3 — the minority), the island's *reads* serve (the local replica's staleness bounded), and the *heal* must catch the island up (the suffix's length — the longest catch-up). The metric: the island's degraded completion (the honest availability), the heal's lag (the anti-entropy's receipt).

### 4.4 The latency and clock classes (the calibration's drills)

- **The slow disk** (`latency/slow-disk-3x`): the board's reads at 3× — the bands' calibration test (09-01's scenario 1). The watched: the false-timeout rate *and* the restarts' count (the tripwire's cascade: the restarts are the *monitor's* response to the latency class — the mis-calibration's signature). The expected finding's form: the bands' tolerance vs. the inflation's bound (the re-tune's derivation, 08-02's arithmetic).
- **The congested link** (`latency/congestion-p99-4x`): the tail's inflation (the p99 at 4×) — the budget's allowance test: the deadline carried the jitter's term (the 4× within the allowance) or not (the finding: the allowance's re-derivation).
- **The clock's skew** (`clock/skew-50ms`): the windows' betrayal — the reporting's tolerance test. The watched: the SLA's window's numbers (the events at the boundary — the window's edge), the merge's order (the links, never the timestamps — the structural defense, asserted under the skew). The expected: the *causal* machinery is immune (the links), the *reporting* is tolerant (the boundary's events counted in both windows — the tolerance's form).

### 4.5 The extension protocol (the catalogue's maintenance)

The catalogue is a *living* artifact (09-01's mistake #6, prevented): the production's incident reports feed the new entries. The protocol:

1. **The report's shape extraction:** the incident's weather class (which class? which parameters? — the postmortem's own numbers: the drop rate observed, the partition's shape, the latency's inflation).
2. **The entry's authoring:** the four-step contract (§4.1's form), the expected finding stated, the tripwire's bound calibrated from the incident's own numbers.
3. **The entry's schedule:** the new shape in the *next* full sweep (the game-day's form), promoted to the fast set if the incident's class recurs.
4. **The decay map's entry:** the catalogue's re-review per quarter (the entries' pass rates, the findings' closures) — the maintenance's calendar, drills' edition.

## 5. Fundamental Concepts

- **The complete entry** — the four-step contract per shape: the parameters, the target, the metric, the bound, the *expected finding* (the hypothesis made explicit).
- **The flap** — the heal-and-break: the idempotence's stress (the catch-up run thrice, the positions not doubled).
- **The island** — the three-body partition: the quorum's arithmetic at the edge (the minority's refusal, the local reads' bound, the longest heal).
- **The metamorphosis drill** — the degradation: the latency masquerading as the partition; the bands' calibration test.
- **The skew's tolerance** — the reporting's boundary events (counted in both windows); the causal machinery's structural immunity.
- **The extension protocol** — the incidents → the entries: the catalogue's maintenance, the decay map's calendar.

## 6. Technical Architecture

```
THE CATALOGUE (the season project's weather module's entries)
───────────────────────────────────────────────────────────────
   THE FAST SET (the every-run legs, the CI's seconds):
     loss/baseline-0.01 · loss/burst-1pct-200ms · partition/clean
     latency/slow-disk-3x
   THE SCHEDULED SWEEP (the game-day's form, the full set):
     + loss/asymmetric-ack · partition/flap-3x
     + partition/degraded-10pct · partition/island-3body
     + latency/congestion-p99-4x · clock/skew-50ms
   THE EXTENSION (the protocol):
     the production's incidents -> the new entries (the quarterly
     review; the recurrence -> the fast set)
```

## 7. Internal Execution Details

The catalogue's implementation (the season project's `catalogue.py`): the entries as the declarative configs (the pydantic models — the `CatalogueEntry` with the class, the parameters, the watched fields, the tolerance, the bound, the expected, the schedule); the sweep's runner (the entries' loop, the harness's call per entry, the findings' collection, the report's chain entries). The flap's implementation: the partition's schedule (the seeded heal/break times — the `[(0, cut), (150, heal), (300, cut), (450, heal)]` form, the logical clock's timeline); the island's: the reachability's map (the per-direction sets — the two-body cut's generalization).

## 8. Diagrams

```
THE SWEEP's TIMELINE (the game-day's form, one line per entry)
─────────────────────────────────────────────────────────────────
   loss/baseline-0.01      [....] PASS: the receipt agrees the budget
   loss/burst-1pct-200ms   [....] PASS: 3 drops, 3 retries, 412ms
   partition/clean         [....] PASS: the minority refused, typed
   partition/flap-3x       [....] PASS: the positions not doubled
   partition/degraded-10pct[TRIP] the finding: the bands restarted the
                            healthy (the metamorphosis) — the re-tune
   partition/island-3body  [....] PASS: the island's degraded form
   latency/slow-disk-3x    [....] PASS: the deadline's allowance held
   clock/skew-50ms         [....] PASS: the links immune, the windows
                            tolerant
   ── the pass rate: 7/8 green, 1 finding (the calibration's, closed)
```

## 9. Code Examples

The catalogue's entry (the project's form, the lab's build):

```python
class CatalogueEntry(BaseModel):
    """A drill's complete specification: the four-step contract."""
    id: str
    weather_class: str          # loss | partition | latency | clock
    parameters: dict           # the seeded shape's numbers
    target: str                 # the machinery stressed
    watched: tuple[str, ...]    # the steady state's fields
    tolerance: dict             # the receipt's bound (the noise's home)
    tripwire_bound_pct: float = 20.0
    expected: str               # the finding's form, stated BEFORE
    schedule: str = "sweep"     # fast | sweep

FLAP = CatalogueEntry(
    id="partition/flap-3x", weather_class="partition",
    parameters={"schedule": [(0, "cut"), (150, "heal"),
                             (300, "cut"), (450, "heal")]},
    target="the anti-entropy's idempotence (the catch-up run thrice)",
    watched=("goal_completes", "chain_merge_disagreements",
             "fleet_restart_count"),
    tolerance={"fleet_restart_count": "== 1 (the flap must not double "
                "the writes)"},
    expected="PASS if the catch-up is idempotent; the finding's form: "
             "the dedupe's TTL vs. the flap's interval (the poison "
             "replay's shape at the partition's scale)",
    schedule="sweep")
```

The `expected` field is the entry's hypothesis — the chaos method's step 2, stated per shape and refuted or confirmed by the run.

## 10. Practical Engineering Scenarios

**Scenario 1 — The flap's finding, closed.** The first flap drill fires the tripwire: the third catch-up doubled a position (the anti-entropy's suffix re-appended — the idempotence's failure the entry predicted). The finding's closure: the write-ID's map extended to the suffix's path (the re-delivered entries return the recorded positions — the 07-03 discipline applied to the catch-up); the re-drill's pass (the positions stable across the three runs). The catalogue's entry updated: the *expected* field now cites the fixed form (the finding's history, the entry's own provenance). *The lesson:* the entry's `expected` is a living field — the finding's closure is the entry's revision, and the history is the drill's own audit trail.

**Scenario 2 — The island's arithmetic.** The three-body partition: singapore isolated from both. The island's writes refuse (1 of 3 — the minority, the typed failures); the island's *reads* serve (the local replica's fold — the staleness's bound, annotated); the heal's catch-up is the *longest* (the two regions' writes to fetch — the suffix's length doubled). The receipt: the island's degraded completion (the honest availability — the writes deferred, the reads bounded), the heal's lag (the anti-entropy's longest run, the logical cost itemized). The steady state holds (the goal completes — in the degraded form the entry declared). *The lesson:* the island is the quorum's *edge case* the two-body drills never modeled — and the degraded completion is the *declared* pass, not the failure: the honesty's form, drills' edition.

**Scenario 3 — The incident's entry.** The production's postmortem lands: the BGP recalculations caused a 45-second burst at 3% drops (the incident report's own numbers). The extension protocol runs: the entry `loss/burst-3pct-45s` authored (the parameters from the report, the expected finding stated — the dedupe's window at the 3% rate, the tolerance's question), the schedule set (the next sweep), the tripwire calibrated (the incident's own degradation as the bound's reference). The sweep runs the entry: the fleet's receipt (the retries at the 3% rate, the overhead itemized) — and the budget's headroom re-derived from the *observed* burst (the decay map's cycle, closed). *The lesson:* the extension is the catalogue's heartbeat — the production's weather, priced and rehearsed, the quarter's new entry.

## 11. Common Mistakes

1. **The vague shape** — "make it lossy" without the parameters: the receipt's arithmetic requires the rate, the window, the direction; the vague shape is the unpriced weather.
2. **The unstated hypothesis** — the entry without the `expected` field: the finding arrives without the comparison's frame, and the confidence is the theater's form.
3. **The first-run trust** — the flap's pass on the *first* heal (the idempotence untested): the flap's value is the *third* run; the drill that stops at the first is the rehearsal of the easy case.
4. **The island's absence** — the two-body partition as the catalogue's whole partition class: the three-body is the production's real shape (the regions are three; the *pairwise* cut is the special case).
5. **The degradation's misread** — the congestion drill's restarts reported as "the fleet's fragility": the finding is the *calibration's* (the bands' tolerance vs. the inflation's bound) — the machinery's re-tune, not the machinery's condemnation.
6. **The catalogue's snapshot** — the entries written once, the incidents never feeding: the extension protocol is the catalogue's life; the snapshot is the decay's map, skipped.

## 12. Security Implications

- **The weather's weaponized forms (restated, at the catalogue's level):** the catalogue's entries are also the attack's rehearsal menu — the DDoS is the burst's weaponized form; the BGP hijack is the asymmetric partition's; the resource exhaustion is the slow disk's. The drills' findings are the defenses' calibrations, and the red team (chapter 05) *uses the same harness* — the honest separation is the intent (the drill rehearse, the red team attacks), the machinery shared.
- **The skew's reporting attack:** the clock's betrayal is also the *forensic's* corruption (the timestamps that disagree — the evidence's ordering questioned in the dispute): the structural defense (the links, never the timestamps) is the catalogue's *clock entry's* assertion — the drill proves the merge's immunity, the report's tolerance, and the dispute's evidence stands on the links.
- **The extension's integrity:** the production's incident reports feeding the catalogue — the *forged* report (the adversary's disinformation: the weather shape that never happened, the entry that drills the wrong thing): the protocol's defense is the two-record doctrine's own (the report's numbers cross-checked against the telemetry — the incident's own receipts), and the entry's provenance (the source report's digest, cited in the entry).

## 13. Performance Considerations

- **The fast set's cost:** the four every-run entries (the baseline, the burst, the clean cut, the slow disk) — the ~8 runs (the control + the experimental per entry), the ~4-5s real at the logical clock's speed: the CI's every-run budget, the same league as the battery's.
- **The sweep's cost:** the full catalogue (the 8-10 entries) — the tens of seconds, the game-day's form (the scheduled run, the runbook's chapter); the CI's fast set is the subset, honestly split.
- **The flap's cost:** the three heals (the anti-entropy's runs) — the entry's runs are the *longest* in the catalogue (the logical duration: the three partitions' windows); the receipt's itemization is the drill's own overhead, accepted for the idempotence's proof.
- **The eval's operations block (the numbers, restated):** the pass rate (7/8 — the expected finding's closure tracked), the findings' count (the calibration's record), the receipt's summary (the itemized weathers) — the family's numbers, the game-day's display.

## 14. Engineering Trade-offs

- **The fast set's selection:** the four entries (the every-run) vs. the full sweep (the scheduled): the selection's criterion is the *class's coverage* (one entry per class in the fast set — the classes' representatives) plus the *recurrence* (the production's incidents promoting the entries); the selection is the catalogue's own config, reviewed quarterly.
- **The tolerance's placement:** the strict fields (the contract: the isolation, the merge) vs. the toleranced (the receipt's counters within the budgeted bounds): the placement is the entry's `watched` vs. `tolerance` split — the strict is the confidence, the toleranced is the noise's honest home.
- **The expected's honesty:** the entry's author states the finding's form (the hypothesis) — the risk: the author's bias (the expected that mirrors the machinery's *intended* behavior, not its actual); the mitigation: the red team's entry authorship (chapter 05's adversary writes the entries for the attack-class shapes — the adversary's imagination, enlisted).

## 15. Official References

- The fetched source: *Principles of Chaos Engineering* (the vary-the-events principle — the catalogue's menu; the impact/frequency prioritization — the fast set's selection).
- The canonical lineage: the Chaos Monkey's schedule (the fast set's ancestor); the GameDay's form (the sweep).
- The academy's own anchors: `09-01` (the classes — the catalogue's source), `09-02` (the harness — the catalogue's driver), `08-02/03` (the budget and the quorum — the targets and the receipts' lines), `07-03` (the dedupe — the loss class's stress).

## 16. Practical Exercises

1. **The entries' authorship** (75 min): the eight entries (the four classes' shapes) as the complete specifications — the lab's §13: the parameters, the watched, the tolerance, the expected, the bound — and the runner's sweep (the pass rate displayed).
2. **The flap's drill** (60 min): the heal-and-break schedule, the idempotence's watched fields, the finding's form stated — the lab runs the *first-run trust's* counterfactual (the doubled position, injected, caught).
3. **The incident's entry** (45 min): the postmortem's numbers → the new entry (the 3% burst) — the extension protocol's walk: the extraction, the authoring, the sweep's run, the receipt's audit.

*(The full exercise set: `seasons/season-09/exercises/exercise-09-03.md`.)*

## 17. Knowledge Review

1. The complete entry's fields: name them, and state why the `expected` (the stated hypothesis) is the entry's honesty.
2. The flap: what is stressed, what is watched, and what does the first-run trust miss?
3. The island: the three-body arithmetic — the writes, the reads, the heal — and the *declared* degraded pass's form.
4. The metamorphosis drill: why is the finding the calibration's, and which tripwire catches the masquerade?
5. The extension protocol's four steps: the extraction, the authoring, the schedule, the calendar — and the forged report's defense.

## 18. Chapter Examination

**Question 1 (the entry's authorship):** Write the complete catalogue entry for `latency/congestion-p99-4x`: the parameters (the tail's inflation), the target (the budget's allowance), the watched and the toleranced fields, the tripwire's bound (from the budget's line), and the expected finding's form (the allowance's re-derivation if it fires).

**Question 2 (the island's walk):** The three-body partition (singapore isolated). Walk the drill: the island's writes (the typed refusals — the count and the record), the reads (the local fold — the staleness's bound, annotated), the heal (the longest catch-up — the suffix's length), and the steady state's *declared* pass (the degraded completion). What makes the degraded form a pass rather than a failure, and where is the honesty recorded?

**Question 3 (the extension's protocol):** The production postmortem reports: "a 45-second BGP burst at 3% drops; the fleet's retries tripled; two false restarts occurred." Write the protocol's walk: the entry's parameters (from the report's numbers), the expected finding (which *two* calibrations does the report implicate — the dedupe's window and the bands' tolerance?), the sweep's run, and the two budgets' re-derivations.

*(The exam's key, the rubric, and the remediation bank: `assessments/season-09/`.)*

*Chapter 09-03 of the MCP & Agentic AI Engineering Academy's Season 09. The honest notes: the weather is simulated (the seeded entries on the logical clock); the catalogue is the living artifact (the incidents feed the entries); the game-day's pass rate is the confidence, earned. All third-party material cited remains the property of its respective owners.*
