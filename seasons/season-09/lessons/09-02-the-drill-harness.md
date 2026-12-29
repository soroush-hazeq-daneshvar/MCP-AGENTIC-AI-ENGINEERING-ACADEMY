# Chapter 09-02 — The Drill Harness

```yaml
prerequisites:
  - "Season 09 lesson 09-01 (the weather's audit — this chapter's specification)"
  - "Season 08 lesson 08-02 (the logical clock — the harness's substrate)"
estimated_time: "3–4 hours"
lab: "lab-09-02-drill-harness"
project_anchor: "the drill harness (the season project's weather module)"
```

## 1. Chapter Introduction

Chapter 09-01 audited the weather and wrote the drill's contract: the steady state (a measurable output), the hypothesis (refutable), the inject (the catalogue's shape), the disproof (the divergence is the finding), and the tripwires (the blast radius's ethics). This chapter builds the contract: **the drill harness** — the seeded weather's injection (the drop wrappers, the reachability's control, the latency's inflation, all on the logical clock), the steady state's capture (the control run's numbers), the disproof's comparison (the field-by-field diff, the findings named), the tripwires' enforcement (the abort's bound, the firing recorded), and the drill's report (the postmortem as data — the findings, the receipts, the chains' citations).

The harness's discipline is the season's own: **deterministic drills** — the seeded inject reproduces (the k=3 form), the assertions are causal (the logical clock's numbers, never the wall-clock's), and the whole runs in CI's seconds while rehearsing minutes of logical weather. The harness is the *test-only* module (09-01 §12's constraint): it wraps and controls, but never enters the runtime's deployment — the tool with the fleet-wide reach, guarded by its own boundary.

The chapter's deeper claim: **the drill is a first-class artifact** — the report joins the chains (the drill's own records: the hypothesis, the inject's parameters, the comparison's findings, the abort's bound), the eval's operations block reads the pass rate, and the decay map's calendar schedules the catalogue's sweep. The fleet that drills its weather has receipts; the harness is the receipt machine.

## 2. Learning Objectives

1. Build the weather's injects: the lossy link (the seeded drops), the asymmetric partition (the direction's control), the latency's inflation (the draws' multiplier), the clock's skew (the windows' bound) — each on the logical clock.
2. Build the steady state's capture and the disproof's comparison: the control run, the experimental run, the field-by-field findings, the *empty list as the confidence*.
3. Build the tripwires: the pre-stated abort's bounds, the firing's record (the calibration's finding), the blast radius's enforcement.
4. Prove the drill's determinism: the seeded inject's reproduction (the k=3 identical findings), the logical clock's accounting.
5. Build the drill's report: the postmortem as data — the hypothesis, the inject, the comparison, the receipt (the itemized weather's costs), the chains' entries.

## 3. Prerequisites

- **Lesson 09-01** — the weather's classes and the drill's contract (the four steps + the abort): this chapter is its build.
- **Lesson 08-02** — the logical clock (the seeded draws, the ledger): the harness's substrate.
- **Lesson 07-09 / 08-05** — the battery's four-part assertion shape: the drill's findings follow the same form (the attempt, the control, the records, the survival).
- The fetched source: the chaos principles (09-01 §4.2) — the method this chapter mechanizes.

## 4. Theory: Detailed Explanation

### 4.1 The injects (the weather as wrappers)

The harness does not modify the fleet's machinery — it *wraps* the surfaces the fleet already uses:

```python
class LossyLink:
    """The seeded drops: the wrapper over the transport's send."""
    def __init__(self, transport, drop_rate: float, seed: int):
        self._transport = transport
        self._rng = random.Random(seed)
        self._rate = drop_rate
        self.dropped = 0

    def send(self, src, dst, message):
        if self._rng.random() < self._rate:
            self.dropped += 1            # the frame vanishes
            return None                  # (the sender's ladder handles it)
        return self._transport.send(src, dst, message)

class AsymmetricPartition:
    """The direction's control: A->B severed, B->A alive."""
    def __init__(self, transport, severed: set[tuple[str, str]]):
        self._transport = transport
        self._severed = severed          # {(src, dst), ...}
        self.refused = []

    def send(self, src, dst, message):
        if (src, dst) in self._severed:
            self.refused.append((src, dst))     # the one-way cut
            return None
        return self._transport.send(src, dst, message)

class LatencyInflation:
    """The slow disk / the congested link: the draws' multiplier."""
    def __init__(self, clock, factor: float, duration_ms: int):
        ...
    # the clock's draws, multiplied within the window

class ClockSkew:
    """The windows' betrayal: the reporting's tolerance's test."""
    ...
```

The wrappers' properties: **seeded** (the drop's draws from the `Random(seed)` — the k=3 reproduction), **declarative** (the parameters stated in the inject's config: the rate, the window, the direction), and **measured** (the wrapper's own counters — the drops, the refusals — feed the receipt). The fleet's machinery never knows the weather; the surfaces it uses (the transport, the clock) do.

### 4.2 The steady state, the hypothesis, the disproof

The drill's run (the method's mechanization):

```python
def run_drill(fleet_factory, inject, hypothesis) -> DrillReport:
    # STEP 1: the steady state (the control run — measured, not assumed)
    control = capture_steady_state(fleet_factory())      # the fleet at rest
    # STEP 2: the hypothesis (pre-stated, refutable)
    #         "the steady state survives <inject's name>"
    # STEP 3: the inject (the wrapper over the fresh fleet)
    fleet = fleet_factory()
    inject(fleet)                                       # the weather on
    experimental = capture_steady_state(fleet)
    # STEP 4: the disproof (the divergence is the finding)
    findings = disprove(control, experimental)            # the field diff
    # THE TRIPWIRES: the abort's bounds (the blast radius's ethics)
    tripwire = inject.tripwire_check(fleet, control)
    return DrillReport(hypothesis=hypothesis, inject=inject.spec(),
                       findings=findings, tripwire=tripwire,
                       control=control, experimental=experimental,
                       receipt=inject.receipt())
```

The disproof's finding is the *named divergence*: the field, the control's value, the experimental's — the weakness identified by the numbers, never the narrative. The empty findings' list is the drill's pass: *"the harder it is to disrupt the steady state, the more confidence we have"* (the fetched source's own sentence, mechanized).

### 4.3 The tripwires (the blast radius's ethics)

The tripwires are the drill's own bounds, pre-stated with the inject's config:

- **The degradation's bound:** the experimental's observed cost (the logical latency, the retries) may exceed the control's by at most the inject's *declared* budget (e.g., "the lossy link at 1%: the degradation ≤ the budgeted line + 20%"). The bound's breach is the **abort** — the finding that the *inject's calibration* or the *machinery's tolerance* is wrong (09-01's scenario 1: the congestion's masquerade).
- **The cascade's bound:** the drill must not create failures outside the inject's class (the lossy link that somehow causes the *board's* corruption): the cross-class cascade is the abort — the inject became the incident.
- **The abort's record:** the firing is a *finding* (the chain's entry: the tripwire, the bound, the observed), never the silent run — the drill that aborted without a record is the experiment that never happened.

### 4.4 The drill's report (the postmortem as data)

The report is the chains' own form — the drill as a first-class artifact:

```
THE DRILL's REPORT (the postmortem as data)
─────────────────────────────────────────────
the hypothesis: "the steady state survives the lossy link @ 1% / 200ms"
the inject: {class: "loss", rate: 0.01, burst: 200, seed: 42}
the control: {goal: complete, false_timeout: 0, merge: 0, ...}
the experimental: {goal: complete, false_timeout: 0, merge: 0, ...}
the findings: []                       # the confidence earned
the tripwires: {bound: "the line + 20%", fired: false}
the receipt: {dropped: 3, retries: 3, dedupe_hits: 3,           # the itemized
              logical_overhead_ms: 412, budgeted_headroom: 700} # weather's cost
the chain's entry: drill:lossy-1%: passed (the digest of the report)
```

The receipt is the chapter's distinctive artifact: the weather's *itemized* cost (the drops, the retries, the dedupe's work, the logical overhead) — the budget's live audit (09-01 §4.5). The fleet's response to the weather cost *what the budget said*: the receipt is the proof; the divergence between the receipt and the budget's line is the calibration's finding.

### 4.5 The determinism's proof (the drill's k-form)

The drill's reproduction: the same seed → the same drops, the same findings, the same receipt — **the k=3 identical reports**. The determinism is the drill's own honesty: the findings that cannot be reproduced are the weather's noise leaking in (the wall-clock's contamination), and the k-form catches it exactly as the Season 08 training's k-form caught the unseeded shuffle. The drill's CI form: the catalogue's sweep, every run, the findings asserted empty (or the expected calibration's finding, asserted present).

## 5. Fundamental Concepts

- **The wrappers** — the lossy link, the asymmetric partition, the inflation, the skew: the seeded injects over the fleet's surfaces (the transport, the clock).
- **The steady state's capture** — the control run's numbers, measured (never assumed).
- **The disproof's comparison** — the field-by-field findings; the empty list as the confidence earned.
- **The tripwires** — the degradation's bound, the cascade's bound, the abort's record: the blast radius's ethics.
- **The receipt** — the itemized weather's cost: the budget's live audit.
- **The drill's report** — the postmortem as data: the chains' entry, the eval's block, the first-class artifact.
- **The drill's k-form** — the seeded reproduction: the identical findings, the weather's determinism.

## 6. Technical Architecture

```
THE DRILL HARNESS (the test-only module — never in the runtime)
───────────────────────────────────────────────────────────────
   the fleet factory (the fresh instance per run)
      |
      +-- the CONTROL run: the steady state's capture (no weather)
      |
      +-- the EXPERIMENTAL run: the inject wrapped over the surfaces
      |       the LossyLink (the transport's send)
      |       the AsymmetricPartition (the direction's control)
      |       the LatencyInflation (the clock's draws)
      |       the ClockSkew (the windows' bound)
      |
      v
   the DISPROOF's comparison (the findings, named)
   the TRIPWIRES (the bounds, the abort's record)
   the RECEIPT (the itemized costs, the budget's audit)
      |
      v
   the DRILL's REPORT (the chains' entry) ──> the eval's operations block
   the k-form (the seeded reproduction, the CI's assertion)
```

## 7. Internal Execution Details

The harness's integration with the Season 08 project (the season project's `weather.py`): the `RegionalTeam`'s factory form (the fresh instance per run — the control and the experimental, never the shared state); the clock's wrapping (the `LatencyInflation` as the clock's decorator — the draws within the window, multiplied); the transport's reachability (the `AsymmetricPartition` as the writer's `reachable` set's source — the quorum's legs, controlled by the inject's config). The tripwire's check: the experimental's receipt against the control's, the bound's arithmetic; the abort's entry in the drill's own chain (the harness's chain — the test module's own records, never the fleet's).

## 8. Diagrams

```
THE DRILL's RUN (the four steps, the harness's timing)
─────────────────────────────────────────────────────────
   the CONTROL:   [the fleet at rest] -> the steady state captured
   the INJECT:    [the weather on]    -> the seeded drops / cuts
   the EXPERIMENT:[the fleet under]   -> the steady state captured
   the DISPROOF:  [the comparison]     -> the findings (the named diffs)
   the TRIPWIRE:  [the bounds]         -> the abort (the calibration)
   the RECEIPT:   [the itemized cost]  -> the budget's audit
─────────────────────────────────────────────────────────
   the k-form: the same seed -> the identical findings (the CI's proof)
```

## 9. Code Examples

The tripwire's enforcement (the lab's §13 core):

```python
class Tripwire:
    """The abort's bounds, pre-stated with the inject's config."""
    def __init__(self, *, degradation_bound_pct: float = 20.0,
                 allowed_classes: tuple[str, ...] = ("latency",)):
        self._bound = degradation_bound_pct
        self._allowed = allowed_classes
        self.fired: list[str] = []

    def check(self, control_cost: int, experimental_cost: int,
              failures: dict) -> tuple[bool, str]:
        overhead = (experimental_cost - control_cost)
        if overhead > control_cost * (self._bound / 100):
            self.fired.append("degradation beyond the declared bound")
            return False, ("the abort: the inject's cost exceeded the "
                           f"declared bound ({overhead} > "
                           f"{control_cost} * {self._bound}%) — the "
                           "calibration's finding")
        cross_class = [k for k in failures if k not in self._allowed]
        if cross_class:
            self.fired.append(f"the cross-class cascade: {cross_class}")
            return False, ("the abort: the inject created failures "
                           "outside its class — the blast radius's breach")
        return True, "within the bounds"
```

The abort's return is *recorded* (the report's tripwire field, the chain's entry) — the firing is the finding, never the silent overrun.

## 10. Practical Engineering Scenarios

**Scenario 1 — The receipt's calibration.** The lossy link at 1% (the seeded draws): the receipt shows 3 drops, 3 retries, 3 dedupe's hits, the logical overhead 412ms — and the budget's line (the headroom's term, 08-02's arithmetic: the retry's cost × the expected rate) said ~400ms. The receipt agrees: the budget's arithmetic is *live-audited*. The next quarter's re-measurement (the decay map) shows the production's loss rate at 2% — the budget's re-derivation doubles the headroom, and the drill's re-run confirms the new line. *The lesson:* the receipt is the budget's audit loop: the drill, the decay map, and the budget form the closed cycle — the weather's cost, priced, rehearsed, re-priced.

**Scenario 2 — The tripwire's honest firing.** The flap's drill (the partition healing and breaking, three times): the anti-entropy's catch-up runs three times, and the third run *doubles a position* — the idempotence's failure (09-01's scenario 2, now at the harness's level). The tripwire's cascade check fires: the inject's class is "partition," the failure is the *merge's* number (the cross-class) — the abort, recorded. The finding: the flap is the dedupe's stress test, and the machinery's first-run correctness is not the flap's survival. The fix (the positions' map, the idempotent catch-up) re-drilled, the finding closed. *The lesson:* the abort is the experiment's *result*, not its failure — the blast radius preserved the fleet, and the finding named the weakness the steady state alone would have missed.

**Scenario 3 — The k-form's catch.** The drill's findings differ across two runs with "the same" config: the second run's drops are 3, the third's are 4. The k-form's diagnosis: the inject's seed was passed but the *clock's* seed leaked (the fresh fleet's default seed colliding with the inject's draws — the contamination). The fix (the inject's seed namespaced, the clock's seed explicit), the k=3 identical. *The lesson:* the determinism's discipline extends to the harness itself — the seeded weather is the drill's own reproducibility, and the k-form is the proof, at every level the academy builds.

## 11. Common Mistakes

1. **The demo's regression** — the drill that always passes (the inject too gentle, the bounds too loose): the disproof is the method's heart; the theater is the anti-pattern.
2. **The shared state** — the control and the experimental on the *same* fleet instance: the steady state's capture contaminated, the findings meaningless. The factory form (the fresh instance per run) is the harness's own discipline.
3. **The silent abort** — the tripwire's firing without the record: the experiment that never happened; the firing *is* the finding, and the chain's entry is the proof.
4. **The internals' steady state** — the queues' depths, the CPU's numbers: the method's step 1 is the *measurable output* (the doctrine's fields), and the internals' capture is the anti-pattern the principles warn against.
5. **The wall-clock's leak** — the real sleeps for the inject's windows ("the burst lasts 200ms — sleep 200ms"): the logical clock's window is the accounting's term; the wall-clock is the flake factory, again.
6. **The runtime's import** — the harness's module imported by the fleet (the convenience): the weather's control is the *test-only* path; the runtime's import is the insider's tool, and the constraint is the boundary.

## 12. Security Implications

- **The harness's own reach:** the inject's control (the transport, the clock, the reachability) is the fleet-wide power — the module guarded by the *test-only* boundary (never deployed, never imported by the runtime), and the constraint stated in the module's own docstring: the tool that controls the weather is not the tool that runs the fleet.
- **The report's integrity:** the drill's findings are the fleet's confidence's record — the forged report (the findings asserted, not measured; the control skipped) is the security theater's data form. The harness's defense: the two-run capture (both measured, the k-form), the chains' entries (the drill's own digest), and the eval's cross-check (the pass rate vs. the logs).
- **The adversary's rehearsal:** the drills are also the *attack* rehearsals (09-01 §12): the budgeted red team (chapter 05) uses the harness's own injects — the weather's shapes and the attack's shapes share the machinery, and the battery's red-team branch is the drill's weaponized form, honestly separated.

## 13. Performance Considerations

- **The drill's cost (the honest scale):** the two runs (the control + the experimental) at the logical clock's speed: the ~2× of Season 08's incident (< 2s real for the pair). The catalogue's sweep (the 10-15 shapes): the tens of seconds, the CI's budget item — the every-run *fast* drills (the 3-4 shapes) plus the scheduled *full* sweeps (the game-day's form, chapter 10).
- **The wrappers' overhead:** the inject's wrappers add the draw's check and the counters' append per message — the microseconds at the academy's scale, the line item in the production's form (the harness's overhead is the *drill's* cost, not the fleet's: the runtime never pays it).
- **The report's footprint:** the digest-based findings (the fields' diffs, the receipt's counters) — the kilobytes per drill, the chains' entries; the raw ledgers stay in the test's memory (the 04-08 economy, drills' edition).
- **The eval's operations block:** the drill pass rate (the green/total, the expected findings), the aborts' count (the calibration's record), the receipt's summary (the overhead vs. the budgeted headroom) — the family's three numbers, the reconciliation's additions.

## 14. Engineering Trade-offs

- **The inject's granularity:** the fine-grained injects (the per-message drops, the per-direction cuts) model the weather's real shapes but burden the config; the coarse (the class-level "make it lossy") is simple but unpriced. The season's line: the *parameters stated* (the rate, the window, the direction) — the receipt's arithmetic requires them.
- **The findings' strictness:** every field asserted (the strict) vs. the goal-only (the loose): the strict is the confidence, the loose is the theater — and the *toleranced* fields (the latency's numbers within the budgeted bound) are the noise's honest home.
- **The tripwires' tightness (restated):** the tight bounds preserve the fleet but under-test; the loose test the edges but risk the cascade. The placement is the inject's own field (the per-shape bound, calibrated from the budget's line) — the tripwire is the budget's enforcement, drills' edition.
- **The every-run vs. the scheduled:** the CI's seconds buy the fast drills (the three shapes, the every-run legs); the game-day's hours buy the full catalogue. The two schedules are the honest split (the harness serves both; the runbook schedules the latter).

## 15. Official References

- The fetched source: *Principles of Chaos Engineering* (https://principlesofchaos.org/ — fetched 2026-12-29): the four steps (mechanized in §4.2), the minimized blast radius (the tripwires), the automation (the CI's every-run).
- The canonical lineage: the Chaos Monkey / GameDay's form; the SRE books' postmortems (the report's ancestor).
- The academy's own anchors: `09-01` (the contract — this chapter's specification), `08-02` (the clock, the budget — the substrate and the receipt's lines), `07-03` (the dedupe — the lossy link's target), `08-03` (the quorum — the partition's target).

## 16. Practical Exercises

1. **The harness's build** (90 min): the four wrappers (the lossy, the asymmetric, the inflation, the skew), the steady state's capture, the disproof's comparison — the lab's §13: the lossy link's drill (the receipt asserted, the findings empty).
2. **The tripwires' calibration** (60 min): the degradation's bound from the budget's line (the ±20% form), the cascade's check, the honest firing's record — the flap's scenario, drilled.
3. **The k-form's drill** (30 min): the seeded reproduction (the identical findings, the identical receipts) — and the injected bug (the leaked seed) caught by the k-form, fixed, re-proven.

*(The full exercise set: `seasons/season-09/exercises/exercise-09-02.md`.)*

## 17. Knowledge Review

1. The four wrappers: name each, its surface (the transport/the clock), and its parameters (the rate, the direction, the factor, the bound).
2. The steady state's capture: why must the control run be *measured*, and what does the shared-state mistake contaminate?
3. The receipt: what is itemized, and why is it the budget's live audit? Walk the lossy link's receipt against 08-02's headroom term.
4. The tripwires: the two bounds (the degradation, the cascade), the firing's record — why is the abort a finding rather than a failure?
5. The k-form's catch: what leaked in scenario 3, and why is the determinism's discipline the harness's own honesty?

## 18. Chapter Examination

**Question 1 (the method's mechanization):** Trace the four steps through the harness's code: the control's capture, the inject's wrapping, the experimental's capture, the disproof's diff — and the tripwire's place (before the report, after the runs). Where does the *empty findings list* earn the confidence, and what would the non-empty list name?

**Question 2 (the receipt's audit):** The drill's receipt shows: 3 drops, 3 retries, the overhead 412ms — and the budget's headroom term says ~400ms. Write the audit's verdict (the agreement, the tolerance's question) and the next quarter's cycle (the production's 2% rate, the re-derived headroom, the re-drill's confirmation).

**Question 3 (the honesty, mechanized):** The harness's own constraints: the test-only boundary, the two-run capture, the k-form. Name each's rationale — and state what the *runtime* never sees (the weather's control, the wrappers, the tripwires) and why the boundary is a security property, not a convenience.

*(The exam's key, the rubric, and the remediation bank: `assessments/season-09/`.)*

*Chapter 09-02 of the MCP & Agentic AI Engineering Academy's Season 09. The honest notes: the weather is simulated (the seeded wrappers on the logical clock — never the wall-clock's sleep); the harness is the test-only module; the drill's report is the receipt machine. All third-party material cited remains the property of its respective owners.*
