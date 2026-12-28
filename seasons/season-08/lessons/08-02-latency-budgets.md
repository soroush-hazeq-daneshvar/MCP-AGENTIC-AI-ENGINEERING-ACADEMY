# Chapter 08-02 — Latency Budgets

```yaml
prerequisites:
  - "Season 08 lesson 08-01 (the distance's audit — this chapter's specification)"
  - "Season 07 lessons 07-02/03/04 (the ladder, the delivery, the bands)"
estimated_time: "3–4 hours"
lab: "lab-08-02-latency-budgets"
project_anchor: "the latency matrix + the budget validator (the project's config)"
```

## 1. Chapter Introduction

Chapter 08-01 audited the distance: the loopback's four gifts, the five takings, the budget's *form*. This chapter builds the form's machinery — **the latency budget as executable design**. The budget is not documentation; it is config: the latency matrix (the measured or assumed RTTs with their tails), the deadline's arithmetic (each call-path's deadline derived, never guessed), the bands' re-tuning (the heartbeat and the probe as the matrix's multiples), and the **validator's leg** — the build-time check that refuses any deployment whose deadlines ignore their own arithmetic. The misbudget dies at build, named — exactly as the misconfigured token partition died in 07-06, exactly as the topology's split-brain rule died at the board's count.

The chapter's deeper claim: **the budget is the fleet's honesty about time**. A deadline is a *promise* the caller makes to itself about the callee's world — the promise "the answer arrives in 5 seconds" is really "the work plus the distance plus the tail plus the retry fits in 5 seconds." The promise made without the arithmetic is the promise that fires on healthy traffic, and the fleet that fires on healthy traffic is the fleet that restarts itself through every peak. The budget's discipline converts the promise into a *derivation* — checkable, auditable, and re-derivable when the matrix changes.

The build is fully deterministic: the matrix is config (the logical latency, reported by the transport's budget accounting — never the wall-clock sleep), the tests are causal (the deadline's consumption is asserted against the logical budget, not the clock), and the whole runs offline in milliseconds of real time while proving seconds of *logical* distance.

## 2. Learning Objectives

1. Build the latency matrix as typed config: the region pairs, the median and the p99, the seeded jitter's shape.
2. Build the deadline's arithmetic: the four terms (work, RTT, jitter's allowance, retry's headroom), derived per call-path.
3. Build the budget's validator: the build-time refusals (the deadline below its arithmetic, the band tighter than its RTT, the probe without its multiple) — the misbudget dying named.
4. Re-tune the Season 07 machinery: the ladder's deadline, the monitor's bands, the freshness policy — every constant the loopback gifted, now derived from the matrix.
5. Instrument the logical clock: the transport's budget accounting (the elapsed logical time per call), the eval's latency block (the observed vs. the budgeted), the false-timeout rate as a first-class metric.

## 3. Prerequisites

- **Lesson 08-01** — the audit this chapter builds: the four gifts, the five takings, the budget's form (§4.5). This chapter is that form, executable.
- **The Season 07 machinery** at the code level: `delivery.RetryLadder` (the flat 5.0s deadline — Gift 1's consumer), the monitor's constants (1.0s interval, 2-beat tolerance — Gifts 1 and 3's consumer), `board.BoardClient.repair_if_stale` (the re-read's implicit zero cost — Gift 1's consumer). The re-tuning's work items are 08-01 §7's list.
- **The 07-06 topology pattern** — the invariant-checked build: this chapter extends it with the placement's leg.

## 4. Theory: Detailed Explanation

### 4.1 The latency matrix (the deployment's distance, as data)

The matrix is the budget's substrate — a typed, validated table:

```python
class RegionPair(BaseModel):
    a: str; b: str
    median_ms: int          # the expected round-trip
    p99_ms: int             # the tail (the budget's real term)
    jitter_profile: str = "moderate"   # the seeded shape's name

class LatencyMatrix(BaseModel):
    pairs: dict[tuple[str, str], RegionPair]   # the ragged table
    # the invariants at build:
    #   every declared region appears in at least one pair
    #   median_ms <= p99_ms (the tail is a ceiling, not a floor)
    #   the intra-region pair's p99 < every inter-region median
    #     (the tiering's sanity: the local fast path must be fast)
```

The matrix's *shape* encodes 08-01's Gift 2: the raggedness is the data — the flat matrix (all pairs equal) is refused unless explicitly declared as the single-region fixture (the lab's control case). The **jitter profile** is the seeded distribution's name (`tight`, `moderate`, `fat-tail`): the transport's logical clock draws the per-call latency from the seeded profile — deterministic per (seed, call-index), so the tests assert the *distribution's* consequences (the p99's deadline's survival) without ever sleeping.

The matrix's sources, honestly: the real numbers come from measurement (the production's ping meshes, the cloud providers' published inter-region tables); the academy's numbers are *assumed* (the three simulated regions, the medians and tails stated in the project's config with their assumption noted). The assumption is the fixture's honesty: the matrix is data, and the data's provenance rides with it.

### 4.2 The deadline's arithmetic (the promise, derived)

Every call-path's deadline is a *derivation*, not a decision:

```
deadline(path) = work(path)              # the callee's expected work
               + rtt(path)               # the matrix's median
               + jitter_allowance(path)   # the tail's term: p99 − median
               + retry_headroom(path)    # the one retry's cost:
                                          #   the ladder's backoff + the rtt
```

The four terms' rationale, from 08-01's takings:

- **The work term** is the callee's *expected* processing (the scripted reasoner's turn, the board's fold) — the term the loopback let us ignore, because the RTT was smaller than the work's noise.
- **The RTT term** is the matrix's median: the distance's floor, the light's own constraint.
- **The jitter's allowance** is `p99 − median`: the tail's budget. A deadline without this term fires on the p99 traffic — the median's flattery, 08-01's mistake #2.
- **The retry's headroom** is one full retry's cost (the ladder's backoff plus the RTT): the ladder's *contract* is at-least-once with the dedupe absorbing the duplicate — the deadline must give the duplicate's resolution room to arrive, or the ladder escalates on the retry it itself caused.

The arithmetic's *output* is config: the `deadlines` table (the path → the derived ms), and the *derivation is retained* (the table records its terms: the work, the pair, the profile — the derivation's trace, auditable like the mint's 07-08 trace). A deadline changed without its derivation's update is the drifted budget — the validator's build check and the decay map's review calendar are the two controls.

### 4.3 The bands' re-tuning (the monitor across the matrix)

The monitor's constants become the matrix's multiples:

- **The heartbeat's interval**: `≥ 3 × the pair's median RTT` — the beat must be distinguishable from the wire: an interval at the RTT's scale makes every beat "late" by construction.
- **The 2-beat tolerance**: unchanged (the count is the evidence's form) — but the *detection bound* is now `2 × interval + probe_deadline`, stated per pair: the cross-region monitor detects slowly (the honest bound), the intra-region sharply.
- **The probe's deadline**: `≥ 2 × the pair's p99 RTT` — the active ask must outlast the tail: a probe deadline at the median kills the busy-but-alive process at every peak (08-01's scenario 2, the p99 pager storm).
- **The tiered monitors**: the *region-local* monitor (the beats and the probes within the region, at the local row's multiples) and the *cross-region supervisor's view* (the reports at the region's cadence, the escalation's timescale acknowledging the slow ladder). The tiering is 08-01 Gift A's autonomy, applied to the supervision: the local detection stays sharp; the global view stays honest about the distance.

### 4.4 The validator's leg (the budget, enforced at build)

The deployment's validator (the 07-06 pattern, extended):

```python
class Deployment(BaseModel):
    matrix: LatencyMatrix
    regions: dict[str, list[str]]        # the placement (the process -> the region)
    deadlines: dict[str, DeadlineSpec]   # path -> the deadline + its derivation
    bands: dict[str, BandSpec]           # the monitors' re-tuned constants

    @model_validator(mode="after")
    def _budget_holds(self):
        # (a) every deadline >= its arithmetic
        # (b) every band's interval >= 3x its pair's median
        # (c) every probe's deadline >= 2x its pair's p99
        # (d) the placement's tiering: the board's readers co-locate
        #     (the local fast path exists) or the read's budget states it
        ...
```

The refusals die named — `ValueError` with the path, the term, and the arithmetic — the same UX as 07-06's topology: the operator reads the *derivation's* failure, not a mystery. The validator's tests are the build's battery: every misbudget shape (the deadline below the arithmetic, the band tighter than the RTT, the probe at the median) is a scenario, asserted to refuse.

### 4.5 The logical clock (the budget's accounting, without the sleep)

The season's determinism discipline: **the latency is logical, never slept**. The transport's extension:

```python
class BudgetedTransport:
    """The transport with the logical clock: each call draws its latency
    from the matrix's seeded profile; the budget's accounting records
    the logical elapsed time; NO wall-clock sleep ever occurs."""
    def __init__(self, matrix, seed):
        self._matrix = matrix
        self._rng = random.Random(seed)
        self.logical_clock_ms = 0        # the ledger's time

    def send(self, src, dst, message):
        pair = self._matrix.rtt(region(src), region(dst))
        # the seeded draw: the profile's shape (median + the tail's draw)
        latency = self._draw(pair)
        self.logical_clock_ms += latency
        self.ledger.append((src, dst, latency, self.logical_clock_ms))
        return self._deliver(message)
```

The tests assert *causally*: "the deadline consumed 340ms of logical budget against its 400ms line" — an assertion about the accounting, not the clock. The reproducibility gate (07-06's k=3) runs on the logical clock: the seeded draws reproduce exactly; the wall-clock never enters the test's meaning. This is the season's answer to "how do you test latency without sleeping?" — **you test the budget's arithmetic and the machinery's decisions under the logical time, and the wall-clock stays outside the test's semantics.**

### 4.6 The eval's latency block (the budget's observatory)

The reconciliation's new family (the Season 07 eval + the distance's numbers):

```
"latency": {
    "delegation_end_to_end_ms": {"budgeted": 1200, "observed_logical": 1130},
    "false_timeout_rate": 0.0,        # the healthy traffic the deadline missed
    "staleness_at_decision": {"max_epochs": 2, "budgeted_horizon": 3},
    "tail_survivals": {"p99_calls": 14, "survived": 14}
}
```

The four numbers' meaning: the *observed vs. the budgeted* (the derivation's honesty), the *false-timeout rate* (the budget's cardinal sin, at zero), the *staleness at decision* (the freshness horizon's price, within the budgeted horizon), and the *tail survivals* (the p99 calls that survived *because* the deadline carried the allowance — the term's proof).

## 5. Fundamental Concepts

- **The latency matrix** — the ragged distance table, typed and invariant-checked; the flat matrix is the fixture.
- **The deadline's four terms** — work, RTT, jitter's allowance, retry's headroom: the promise derived, never guessed.
- **The derivation's trace** — the deadline's retained arithmetic: the audit's answer to "why is this deadline 400ms?"
- **The bands' multiples** — the interval at 3× the median, the probe at 2× the p99: the monitor's constants as the matrix's functions.
- **The tiered monitors** — the local sharp, the global honest: the supervision's autonomy.
- **The logical clock** — the seeded latency draw and the budget's accounting: the distance tested without the sleep.
- **The false-timeout rate** — the budget's cardinal metric: the healthy traffic the deadline declared lost.
- **The tail survivals** — the jitter allowance's proof: the p99 calls that survived the deadline that carried the term.

## 6. Technical Architecture

```
THE BUDGET'S LAYERS (the build order)
──────────────────────────────────────
   the matrix (config, invariant-checked)
      |
      v
   the arithmetic (the deadlines + the bands, derived per path)
      |
      v
   the validator (the build-time refusals — the budget's enforcement)
      |
      v
   the logical clock (the transport's accounting — the tests' substrate)
      |
      v
   the re-tuned machinery (the ladder, the monitor, the freshness policy)
      |
      v
   the eval's latency block (the observed vs. the budgeted — the observatory)
```

The layers' contracts: the matrix is *data* (re-measured, re-reviewed); the arithmetic is *pure* (the derivation from the matrix); the validator is *build-time* (the refusals); the clock is *runtime* (the accounting); the eval is *observatory* (the drift's detector — the budget's decay map entry: the matrix re-measured quarterly, the deadlines re-derived on the matrix's change).

## 7. Internal Execution Details

The re-tuning, at the Season 07 code's three sites (08-01 §7's list, now the work items):

1. **`RetryLadder`'s deadline** — the flat 5.0s becomes the per-pair derivation: the ladder is constructed with the path's `DeadlineSpec` (not a float), and the deadline's consumption is *logged to the logical clock* (the ledger's entry per attempt). The ladder's retries are budgeted: the second attempt's backoff draws from the same seeded profile, and the ledger's total is the eval's `delegation_end_to_end`.
2. **The monitor's constants** — the `Monitor(interval=1.0, slow_misses=2, probe_deadline=2.0)` becomes `TieredMonitor(local_matrix_row, cross_matrix_row)`: the beats' interval from the local row, the probes' deadline from the cross row's p99, and the detection bound *reported* (the monitor's `detection_bound_ms()` — the honest number the operator's expectations are set by).
3. **The freshness policy's price** — `repair_if_stale` becomes `repair_if_stale_priced(matrix_row)`: the re-read's cost is the row's median (the policy's input), the tolerance is stated in epochs *with* the horizon (the RTT/2's staleness floor), and the decision is logged with both numbers (the priced choice, auditable).

Each re-tune is a *derivation* (the constant becomes the matrix's function) — the fixture's residue, promoted to the deployment's data.

## 8. Diagrams

```
THE DEADLINE'S ARITHMETIC (one path, derived)
──────────────────────────────────────────────
   path: supervisor(fra) -> specialist(vir) : "the delegation"
   work          : 200ms  (the scripted turn)
   rtt (median)  :  88ms  (the matrix's row)
   jitter allow. : 152ms  (p99 240 − median 88)
   retry headroom: 138ms  (the backoff 50 + the rtt 88)
   ─────────────────────────────────────────────
   deadline      : 578ms  (the derived line, never the guess)

THE BANDS' TIER (the same matrix)
─────────────────────────────────
   the local monitor (vir->vir):  interval 3x2 = 6ms-equivalent
   the cross monitor (fra->vir):  interval 3x88 = 264ms
                                  probe deadline 2x240 = 480ms
   the detection bound, cross    : 2x264 + 480 = 1008ms (honestly slow)
   the detection bound, local    : the seconds-scale sharp (as S07)
```

## 9. Code Examples

The budget's build — the matrix, the arithmetic, and the validator (the lab's core, previewed):

```python
from pydantic import BaseModel, model_validator

class DeadlineSpec(BaseModel):
    path: str
    deadline_ms: int
    # the derivation, retained (the audit's trace):
    work_ms: int
    pair: tuple[str, str]
    retry_headroom_ms: int

    def required(self, matrix: "LatencyMatrix") -> int:
        p = matrix.rtt(*self.pair)
        return (self.work_ms + p.median_ms
                + (p.p99_ms - p.median_ms) + self.retry_headroom_ms)

class Budget(BaseModel):
    matrix: LatencyMatrix
    deadlines: list[DeadlineSpec]

    @model_validator(mode="after")
    def _arithmetic_holds(self) -> "Budget":
        for d in self.deadlines:
            req = d.required(self.matrix)
            if d.deadline_ms < req:
                raise ValueError(
                    f"{d.path}: deadline {d.deadline_ms}ms < the derived "
                    f"{req}ms (work {d.work_ms} + rtt + jitter + headroom) "
                    "— the timeout would fire on healthy traffic")
        return self
```

The refusal's *message* is the teaching: the operator reads the four terms and the derived line — the budget's discipline in one `ValueError`. The full build (the `TieredMonitor`, the `BudgetedTransport`, the freshness policy's pricing) is the lab and the project's `latency.py`.

## 10. Practical Engineering Scenarios

**Scenario 1 — The deployment that would not build.** The team copies the Season 07 config: the 5s ladder deadline (generous, fine), the 1s heartbeat (the flat matrix's constant). The validator refuses: the heartbeat's interval (1000ms) is *below* 3× the intra-region median (3×2=6ms — fine) but the *probe's* 2s deadline is checked against the cross pair's p99 (2×240=480ms — fine) — and the *board's read deadline* (500ms, inherited) is below its derivation (200 + 88 + 152 + 138 = 578ms — *refused*). The team fixes the read's deadline to 600ms; the build passes; the false-timeout rate stays zero. *The lesson:* the validator catches the *stale* budget — the constant that was right on the loopback and wrong across the ocean, dying at build instead of at 3 a.m.

**Scenario 2 — The tail's survival, proven.** The seeded fat-tail profile runs 100 board reads; 14 draw the p99's latency (240ms logical). The deadline carried the allowance (152ms), so all 14 *survive* — the ledger shows each one's consumption against the line. The control run (the deadline without the allowance) misses 9 of the 14: the false-timeout rate 9%, the ladder's duplicate flood, the cascade. *The lesson:* the jitter allowance is not padding; it is the difference between the tail and the timeout — the two runs, side by side, are the term's proof.

**Scenario 3 — The re-measured matrix.** The production's matrix is re-measured at the quarter: the inter-region p99 rose from 240ms to 320ms (the carrier's change). The budget's re-derivation flags three deadlines (their allowance term is now under-derived); the decay map's calendar fired the review. The re-derivation, the config's version bump, the chain's entry — the learning loop's PR form (07-10), applied to the budget itself. *The lesson:* the budget is a *maintained* document; the matrix's drift is the budget's decay, and the decay map is the discipline that catches it.

## 11. Common Mistakes

1. **The guessed deadline** — a number that "feels right" (the 5s, the 500ms) surviving into the deployment. Every deadline is a derivation or it is a bug.
2. **The median's flattery** — the allowance term skipped because "the p99 is rare." At fleet scale the p99 is *met every hundred calls*; the term is not optional.
3. **The headroom's omission** — the deadline at exactly the first attempt's cost: the ladder's own retry (the duplicate the dedupe absorbs) escalates as a miss — the self-inflicted cascade, built into the budget.
4. **The band tighter than the wire** — the heartbeat at the RTT's scale: every beat "late" by construction, the monitor in permanent suspicion — the DoS-by-impotence, one boundary up.
5. **The wall-clock leak** — the test that sleeps the latency instead of accounting it: the flake factory (the CI's 240ms real sleeps × the suite's size). The logical clock is the only clock the tests know.
6. **The budget's write-only form** — the matrix measured once, the deadlines derived once, the document never re-opened. The decay map's calendar is the budget's *maintenance*, not its decoration.

## 12. Security Implications

- **The deadline as the attack's amplifier:** the misbudgeted deadline turns the adversary's *cheap* attack (a slow response — the held frame) into the fleet's *expensive* failure (the timeout cascade, the restart, the re-plan). The budget caps the amplifier: the held frame costs the attacker one deadline's worth of the ladder's patience, and the ladder's escalation is *bounded* (the budget's line), never spiral.
- **The probe under the tail:** the zombie's forger (07-09) exploits the tail's cover — the forged beats and the real ones are both "late" at the peak. The re-tuned probe (2× the p99) keeps the active ask distinguishable: the forger must now *answer* within the tail's budget, and the answer requires the process's secret — the cost raised, the detection kept.
- **The replay's window, budgeted:** the poison replay's capture window grows with the RTT (08-01 §12); the budget's response is the *dedupe state's* provisioning (the window's TTL and the terminal table's retention derived from the matrix — the state's size is the distance's function, stated in config, not discovered in the pager).
- **The validator as the security floor:** the misbudget is the *precondition* of several attacks (the false-timeout's flood, the band's DoS); the build-time refusal is the cheapest defense in the season — the misbudget never deploys, so the attacks it enables never fire.

## 13. Performance Considerations

- **The round-trip count's dominance** (08-01, restated at the budget's level): the arithmetic shows it — the count's term (k×RTT) is the budget's biggest lever; the fan's parallelism is the optimization *before* any per-call tuning.
- **The state's provisioning:** the ladder's queues, the dedupe's window, the ledger's size — all budgeted at the *tail* (the p99's arrivals per second), because the tail is when the state matters.
- **The logical clock's cost:** the accounting's overhead is a dict's append per call — the ledger's memory is the budget's own footprint, and the eval's block summarizes it (the ledger's rows, the clock's total) without retaining the raw log (the 04-08 discipline: the digest, not the retention).
- **The eval's three numbers** (the observed vs. the budgeted, the false-timeout rate, the tail survivals) are the fleet's *time's health* — watched in CI like the doctrine's number, because the budget's drift is the outage's leading indicator.

## 14. Engineering Trade-offs

- **The sharp bands vs. the honest bound:** the cross-region detection is *slow* (the ~1s bound) — the honest number, against the local's sharpness. The temptation (the cross-region band at the local's scale) buys the false restarts; the tiering pays the detection latency and keeps both floors.
- **The deadline's generosity vs. the failure's latency:** a generous deadline (the headroom doubled) halves the false-timeout rate and doubles the *true* failure's detection time — the trade stated per path: the user-facing paths bias fast, the background paths bias generous, and the bias is config (the derivation's fifth term: the *policy*).
- **The matrix's re-measurement cost vs. the drift's cost:** the quarterly re-measurement (the decay map) costs an hour; the unmeasured drift costs the pager storm. The calendar is the cheapest line item in the season.
- **The logical clock's honesty vs. the real test's value:** the logical clock proves the *budget's* arithmetic and the machinery's decisions; it cannot prove the real network's weather (the BGP event, the cable cut) — the boundary 08-01 drew, restated: the simulation's three proofs (the arithmetic, the decisions, the refusals) and its one inherited limit (the weather).

## 15. Official References

- Lesson 08-01 (the audit): the budget's specification — this chapter is its build.
- The canonical lineage: Dean & Barroso, *The Tail at Scale* (CACM 2013) — the percentiles doctrine the allowance term implements.
- The verified geo papers (2505.23554, 2610.14571, resolved 2026-12-28) — the modern SLO-tension's context; the academy's budget is the fleet-layer form of the same discipline.
- The academy's own anchors: `07-06` (the validator's pattern), `07-03` (the ladder), `07-04` (the bands), `07-10` (the decay map's calendar — the budget's maintenance).

## 16. Practical Exercises

1. **The budget's build** (90 min): the matrix (three regions, the seeded profiles), the five call-paths' deadlines (the derivations shown), the validator's three refusal scenarios (each asserted to die named). The lab's §13.
2. **The tail's A/B** (45 min): the two runs (the allowance carried vs. skipped), the false-timeout rates compared, the ledger's survivals counted — the term's proof, your own numbers.
3. **The re-tune of the Season 07 monitor** (60 min): the `TieredMonitor` from the matrix's rows; the detection bounds reported; the pager-storm scenario (08-01's #2) re-run under the re-tuned bands — the cascade, absent.

*(The full exercise set: `seasons/season-08/exercises/exercise-08-02.md`.)*

## 17. Knowledge Review

1. The deadline's four terms: name them and derive one path's deadline from a stated matrix row (the work 150ms, the median 70ms, the p99 180ms, the headroom 120ms).
2. Why is the heartbeat's interval a *multiple* of the RTT (3×) rather than an absolute constant? What does the tiering buy at the detection bound's cost?
3. The logical clock: what does it prove about the budget, and what does it *never* claim about the wall-clock? State the determinism discipline in one sentence.
4. The false-timeout rate: why is it the budget's *cardinal* metric, and what does a nonzero value diagnose?
5. The budget's maintenance: the decay map's calendar, the re-measurement, the re-derivation — walk the matrix's drift (the p99's rise) through the whole loop.

## 18. Chapter Examination

**Question 1 (derivation):** Given the matrix row (median 95ms, p99 260ms) and the path's work (320ms), the ladder's headroom (the backoff 75ms + the RTT): derive the deadline, show the four terms, and state the two build-time refusals the validator would raise for a config that sets the deadline to 500ms.

**Question 2 (the tiering's design):** The fleet's monitor restarts a healthy specialist at every traffic peak. The postmortem: the probe's deadline was 1s; the cross-region p99 is 400ms; the probe crosses the region; the peak's draws hit the tail. Design the tiered fix: the two monitors' constants (derived from the stated matrix), the detection bounds (local and cross), and the one eval number that proves the fix (the false-restart rate's before/after).

**Question 3 (the honest limit):** The chapter's logical clock asserts "no wall-clock sleep; the latency is accounting." Name the three things the logical-clock tests prove and the one thing they cannot (the inherited limit), and explain why the season's reproducibility gate (the k=3 causal pass) runs *on the logical clock* — what a wall-clock-leaking test would do to the gate.

*(The exam's key, the rubric, and the remediation bank: `assessments/season-08/`.)*

*Chapter 08-02 of the MCP & Agentic AI Engineering Academy's Season 08. The honest notes: the regions are simulated (the deterministic latency matrix — the logical clock, never the sleep); the real network's weather stays inherited. All third-party material cited remains the property of its respective owners.*
