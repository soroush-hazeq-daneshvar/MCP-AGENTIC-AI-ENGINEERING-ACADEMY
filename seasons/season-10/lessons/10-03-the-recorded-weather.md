# Chapter 10-03 — The Recorded Weather

```yaml
prerequisites:
  - "Season 10 lesson 10-02 (the connector — the adapter this rung rides)"
  - "Season 09 lessons 09-02/03 (the harness, the catalogue — the seeded rung)"
estimated_time: "3–4 hours"
lab: "lab-10-03-recorded-weather"
project_anchor: "the replay adapter (the season project's connector module's rung)"
```

## 1. Chapter Introduction

The fidelity ladder's second rung: **the recorded weather** — the injects' parameters from the *traces* rather than the seeded profiles. The S09 catalogue's entries declare their shapes with the synthetic distributions (the drop rate, the burst's window — the *shaped* weather); this chapter builds the **replay adapter**: the trace-driven drill, where the inject's parameters are a *recorded sequence* — the per-message latencies, the per-window drops, the heal's timing — replayed deterministically against the fleet.

The rung's honesty is its own subtlety: the academy's traces are **synthesized** — shaped like the real telemetry (the RTT's distribution from the 08-02 scenarios, the drop's clustering from the burst's form) but *generated* by the seeded functions, honestly labeled **"fixture-recorded"** — never "production-recorded." The distinction is the rung's integrity: the replay adapter's *form* is the deliverable (the trace-driven inject, the deterministic replay); the production's *own* traces (the real incident's telemetry, ingested through chapter 04's pipeline) slot into the same form when they exist. The bridge's law holds: the method unchanged (the steady state, the disproof, the tripwires — the S09 forms), the surface swapped (the inject's source: the profile → the trace).

The chapter's technical heart: the **trace's determinism** — the recorded sequence is the most deterministic inject of all (the same trace, replayed, is the k-form's perfect form), and the trace's *generation* (the synthesized telemetry) is itself seeded and reproducible. The rung's tests: the replay's fidelity (the trace's parameters honored — the drops at the recorded times, the latencies at the recorded values), the comparison against the seeded rung (the same entry, two injects — the findings' comparison, the fidelity's own receipt), and the label's presence (the honest tier, riding the data).

## 2. Learning Objectives

1. Build the trace's form: the recorded sequence (the per-message latency, the per-window drop, the heal's timing) as the typed, verifiable data.
2. Build the replay adapter: the trace-driven inject (the recorded parameters honored), the deterministic replay (the k-form's perfect form).
3. Prove the fidelity's comparison: the same entry, the seeded vs. the recorded rung — the findings' comparison, the receipt.
4. State the rung's honesty: the synthesized traces, the "fixture-recorded" label — the form the production's traces will slot into.
5. Build the trace's generator: the seeded functions shaped like the telemetry (the RTT's distribution, the clustering) — the rung's own fixtures, reproducible.

## 3. Prerequisites

- **Lesson 10-02** — the connector: the replay adapter rides the same contract (the method unchanged, the surface swapped).
- **Lessons 09-02/03** — the harness and the catalogue: the seeded rung (the replay's comparison's baseline).
- **Lesson 08-02** — the latency matrix and the profiles: the shapes the synthesized traces imitate.

## 4. Theory: Detailed Explanation

### 4.1 The trace's form (the recorded sequence, typed)

The trace is the *sequence*, not the profile:

```
THE TRACE's FORM (the recorded rung's data)
───────────────────────────────────────────────────────────────
the LATENCY TRACE: the per-message sequence [(msg_id, latency_ms)]
  — the RTT's *actual* values in the order they occurred (the
  profile's distribution, SAMPLED: the seeded profile generates
  the trace; the real telemetry IS the trace)
the DROP TRACE: the per-window sequence [(window, dropped_count)]
  — the burst's *actual* clustering (the profile's rate, SAMPLED
  at the windows: the recorded rung honors the clustering, not
  just the average)
the HEAL TRACE: the event sequence [(t, event)]
  — the flap's *actual* timing (the heal's delay, the break's
  moment: the recorded sequence, replayed)
───────────────────────────────────────────────────────────────
the HONEST LABEL: "fixture-recorded" (the synthesized trace, the
  seeded generator — shaped like the telemetry, never claimed to
  BE the telemetry)
```

The trace's typed form (the pydantic model): the `LatencyTrace` (the message-latency pairs), the `DropTrace` (the window-count pairs), the `HealTrace` (the time-event pairs) — each with the `source` field (the label: "fixture-recorded: the seeded generator, the 08-02 profile's shape") and the `digest` (the trace's own pin — the replay's integrity: the same trace, the same digest, the k-form's proof).

### 4.2 The replay adapter (the trace-driven inject)

The adapter's core: the inject *honors the trace* — the drops at the recorded windows, the latencies at the recorded values, the heal at the recorded times:

```python
class ReplayInject:
    """The trace-driven inject: the recorded parameters honored,
    the deterministic replay — the k-form's perfect form. The
    honest label rides the output: the fixture-recorded source."""
    def __init__(self, trace, label: str = "fixture-recorded"):
        self._trace = trace
        self._cursor = 0
        self.label = label
        self.replayed = 0

    def next_latency(self, message_id: str) -> int:
        """The latency trace's next value: the recorded sequence,
        honored in order — the profile's sampling, replayed."""
        if self._cursor < len(self._trace.latencies):
            value = self._trace.latencies[self._cursor][1]
            self._cursor += 1
            self.replayed += 1
            return value
        return self._trace.default_latency   # the trace's tail

    def drops_in_window(self, window: int) -> int:
        """The drop trace's clustering: the recorded count honored
        — the burst's actual shape, not the average."""
        for w, count in self._trace.drops:
            if w == window:
                return count
        return 0
```

The replay's determinism: the *same trace* produces the *same inject* — the k-form's perfect form (the recorded sequence has no randomness left; the replay is the pure function of the trace). The adapter's tests run the drill twice with the same trace: the *identical* findings, the identical receipts — the determinism the seeded rung *approximates* (the seeded draws' k-form) and the recorded rung *is* (the trace's replay).

### 4.3 The fidelity's comparison (the two rungs' receipt)

The rung's own test: the same catalogue entry, run with the *seeded* inject (the S09 profile) and the *recorded* inject (the synthesized trace) — the findings' comparison:

- **The steady state's fields:** both rungs' findings on the *same* watched fields (the false-timeout, the goal's completion) — the comparison's subject.
- **The receipts' difference:** the seeded rung's receipt (the drops' count from the profile's draws) vs. the recorded rung's receipt (the drops' count from the trace's windows) — the *numbers differ* (the profile samples; the trace records), the *findings agree* (the steady state holds in both — or breaks in both, the fidelity's own finding).
- **The comparison's receipt:** the two rungs' outputs, side by side — the fidelity's own record: "the seeded profile and the recorded trace agree on the steady state; the receipts' numbers differ as expected (the sampling vs. the recording); the fidelity's comparison, kept."

The comparison's honesty: the two rungs are *different injects* (the profile and the trace) — the acceptance test is *not* the identity (the 10-02 form: the direct vs. the connector's *same* inject); the fidelity's comparison is the *agreement on the findings* (the steady state's verdict), never the identity of the receipts. The rung's own distinction, stated in the test's docstring — the conflation would be the rung's own confusion.

### 4.4 The trace's generator (the synthesized telemetry)

The rung's fixtures: the traces *generated* — the seeded functions shaped like the telemetry:

- **The latency's shape:** the 08-02 profile's distribution (the median + the tail's draws) — the generator samples the profile into the *sequence* (the per-message values, the recorded form).
- **The burst's shape:** the clustering (the windows' counts — the burst's *actual* form: the drops concentrated, not the average's spread) — the generator produces the *clustered* sequence from the burst's parameters.
- **The heal's shape:** the flap's timing (the heal's delay, the break's moment — the recorded sequence of the events).

The generator's own honesty: the *seeded* functions (the k-form's reproducibility — the same seed, the same trace), the *shape* from the profiles (the 08-02/09-03 forms), and the *label* ("fixture-recorded: the seeded generator, the profile's shape") — the trace's provenance is the rung's own integrity. The production's traces (the real telemetry, ingested) carry the *same form* with the *different label* ("production-recorded: the incident's telemetry, ingested") — the adapter's form is the bridge's own gift: the production's traces slot into the replay, and the drill runs on the reality's shape.

### 4.5 The ingestion's preview (the production's traces)

The production's traces arrive through chapter 04's pipeline (the incident ingestion): the postmortem's telemetry (the RTT's logs, the drop's records) → the trace's typed form (the same `LatencyTrace`, the same fields) with the honest label ("production-recorded") → the replay adapter's input. The preview's point: the *form is the same* — the academy's synthesized traces and the production's real traces are the *same data structure*, the different labels and sources; the replay adapter does not care which (the inject honors the trace), and the *drill's honesty* cares only about the label (the fidelity's tier, riding the data).

## 5. Fundamental Concepts

- **The trace's form** — the recorded sequence (the per-message latency, the per-window drops, the heal's timing): the typed, pinned data.
- **The replay adapter** — the trace-driven inject: the recorded parameters honored, the deterministic replay (the k-form's perfect form).
- **The fidelity's comparison** — the same entry, the two rungs: the findings' agreement (never the receipts' identity), the comparison's receipt.
- **The trace's generator** — the seeded functions shaped like the telemetry: the rung's fixtures, the honest label.
- **The form's universality** — the academy's synthesized and the production's real traces: the same structure, the different labels — the adapter's gift.

## 6. Technical Architecture

```
THE RECORDED RUNG (the replay adapter's stack)
───────────────────────────────────────────────────────
   the GENERATOR (the seeded functions, the profile's shape)
        |
        v
   the TRACE (the typed form: the latencies, the drops, the
     heals — the digest [the pin], the label [the source])
        |
        v
   the REPLAY ADAPTER (the inject honors the trace: the
     recorded values, the deterministic replay)
        |
        v
   the DRILL (the S09 method, unchanged: the steady state, the
     disproof, the tripwires — the trace-driven inject)
        |
        v
   the FINDINGS + the RECEIPT + the LABEL ("fixture-recorded")
        |
        v  [the comparison: the seeded rung's output, side by side]
   the FIDELITY's RECEIPT (the findings agree; the receipts'
     numbers differ as expected — the rungs' own record)
        |
        v  [the future: the production's traces, ingested]
   the SAME FORM, the different label ("production-recorded")
```

## 7. Internal Execution Details

The season project's `connector.py` (the replay's extension): the `Trace` models (the `LatencyTrace`, `DropTrace`, `HealTrace` — the pydantic forms with the `source` and the `digest` fields); the `generate_trace(entry, seed)` (the seeded generator: the profile's shape sampled into the sequence, the label "fixture-recorded: the seeded generator"); the `ReplayInject` (the 4.2 form — the trace-driven wrapper over the S09 fleet's surfaces); the `compare_rungs(entry)` (the fidelity's comparison: the seeded run's findings vs. the recorded run's findings — the agreement asserted, the receipts' difference named).

## 8. Diagrams

```
THE TWO RUNGS' COMPARISON (the fidelity's receipt)
─────────────────────────────────────────────────────────────
   the ENTRY: loss/burst-1pct (the watched: the false-timeout)
        |
   the SEEDED RUNG: the profile's draws (the drops ~ the rate)
     -> the findings: [] (the steady state held)
     -> the receipt: {drops: 3, overhead: 390ms}
        |
   the RECORDED RUNG: the trace's windows (the drops at the
     recorded clustering)
     -> the findings: [] (the steady state held — the AGREEMENT)
     -> the receipt: {drops: 4, overhead: 415ms} (the DIFFERENCE:
        the trace's clustering, not the profile's average)
        |
   the FIDELITY's RECEIPT: "the findings agree (the steady state
     held in both); the receipts differ as expected (the sampling
     vs. the recording) — the comparison, kept"
```

## 9. Code Examples

The trace's generator (the synthesized telemetry — the lab's core):

```python
import random

def generate_latency_trace(profile: dict, count: int,
                           seed: int = 42) -> "LatencyTrace":
    """The synthesized telemetry: the profile's shape sampled
    into the SEQUENCE — the recorded form, the honest label. The
    generator is seeded (the same seed -> the same trace: the
    k-form's reproducibility at the generation's level)."""
    rng = random.Random(seed)
    latencies = []
    for i in range(count):
        median = profile["median_ms"]
        spread = profile["p99_ms"] - profile["median_ms"]
        # the tail's shape: the rare draws at the p99's edge
        value = median + int(rng.random() * spread *
                            (3.0 if rng.random() > 0.98 else 0.4))
        latencies.append((f"msg-{i}", value))
    return LatencyTrace(
        latencies=latencies,
        default_latency=profile["median_ms"],
        source="fixture-recorded: the seeded generator, the "
               "08-02 profile's shape",
        digest=canonical_digest(latencies))

# the replay's determinism: the same seed -> the same trace
t1 = generate_latency_trace({"median_ms": 88, "p99_ms": 240},
                            count=50, seed=42)
t2 = generate_latency_trace({"median_ms": 88, "p99_ms": 240},
                            count=50, seed=42)
assert t1.digest == t2.digest, "the trace's own k-form"
```

The generator's `source` field is the label — the honest tier, riding the data; the production's trace would carry the different label, the same structure.

## 10. Practical Engineering Scenarios

**Scenario 1 — The clustering's difference.** The seeded rung's burst (the profile's rate, the draws' spread) drops 3 messages across the window; the recorded rung's trace (the *clustered* sequence — the drops concentrated in two windows) drops 4 in the *same* window's span. The receipts differ (the 3 vs. the 4, the spread vs. the concentration); the findings *agree* (the steady state held in both — the dedupe absorbed the duplicates in either form). The fidelity's receipt names the difference's *cause*: "the trace's clustering is the burst's actual shape; the profile's spread is the average's approximation — the receipts differ, the verdicts agree." *The lesson:* the recorded rung's value is the *clustering* — the burst's real shape (the concentrated drops) is the dedupe's truer stress test than the profile's spread, and the comparison's receipt is the fidelity's own finding.

**Scenario 2 — The production's trace, slotted.** The first real incident's telemetry arrives (chapter 04's ingestion): the RTT's log (the 45-second BGP burst's actual latencies), the drop's record (the actual counts per window). The pipeline renders the *typed form* (the `LatencyTrace` with the label "production-recorded: the incident's telemetry, ingested") — and the replay adapter runs the drill on the *reality's shape*: the drops at the actual windows, the latencies at the actual values. The drill's findings (the steady state's verdict on the *real* burst) — the first drill whose inject is the reality's own sequence, and the receipt's label is the bridge's own crossing: the form held, the label honest. *The lesson:* the adapter's gift is the *form's universality* — the production's traces slot into the replay without the adapter's change, and the drill's honesty is the label's honesty ("production-recorded" — the reality, finally, in the machinery).

**Scenario 3 — The trace's tamper.** The replay's integrity check: the trace's digest (the pin) is verified before the drill (the tampered trace — the latencies altered after the generation — fails the digest's check, the refusal named). The tamper's scenario: the "improved" trace (the drops' counts reduced — the drill's expected findings "cleaned") is caught by the digest's verification: the trace's pin is the inject's own supply chain, and the tampered trace is the drill's own corruption. *The lesson:* the trace's digest is the replay's integrity — the recorded rung's supply chain is the trace's own pin, and the verification (the digest's check before the drill) is the rung's own gate.

## 11. Common Mistakes

1. **The label's lie** — the synthesized trace labeled "production-recorded": the rung's own corruption (10-01's scenario 2, the recorded form) — the label is the data, and the honest tier is the adapter's integrity.
2. **The comparison's conflation** — the fidelity's comparison *asserted as the identity* (the receipts' numbers "should match"): the two rungs are different injects; the findings' agreement is the comparison's subject, never the receipts' identity.
3. **The trace's tail** — the replay that runs past the trace's end (the cursor's overflow): the trace's `default_latency` (the tail's form) is the honest fallback — the replay that *extrapolates* (the profile's draws after the trace's end) is the rung's silent fork.
4. **The digest's omission** — the trace without the pin: the tampered inject's catch is the digest's verification; the unpinned trace is the replay's own supply-chain gap.
5. **The generator's unseeded form** — the trace's generation from the global `random`: the k-form's break at the *generation's* level (the same "trace" differing across the runs) — the generator is seeded, or the rung is not reproducible.
6. **The clustering's loss** — the trace's generation that *averages* the burst (the drops spread evenly, the clustering lost): the recorded rung's value is the *actual shape*; the averaged trace is the seeded profile wearing the recorded label.

## 12. Security Implications

- **The trace as the inject's supply chain:** the recorded sequence is the drill's *input* — the tampered trace (the "cleaned" drops, the "improved" latencies) is the drill's own corruption: the digest's verification (before the drill) is the supply chain's gate, and the trace's provenance (the label, the source) is the audit's own trail.
- **The production's trace's sensitivity:** the real telemetry (the incident's RTT's log) is the *operational data* — the trace's handling (the ingestion's pipeline, the storage's scoping) follows the tenants' discipline (the operational data's own seam): the trace that leaks the production's topology (the hosts' names, the paths) is the side channel's recorded form, and the ingestion's sanitization (the names' pseudonymization) is the pipeline's own defense.
- **The replay's determinism as the forensic's form:** the same trace, replayed, produces the same findings — the *reproducibility* that makes the drill's findings auditable (the third party's re-run: the same trace, the same verdict) is the recorded rung's own forensic value: the evidence's form, drills' edition.

## 13. Performance Considerations

- **The replay's cost: the pure function's microseconds** — the trace's cursor (the next value, the window's count) is the in-memory lookup; the drill's cost is the S09 run's (the seconds); the adapter adds nothing (the translation, not the re-implementation).
- **The trace's footprint:** the per-message latencies (the 50-100 entries per drill at the academy's scale), the per-window drops — the kilobytes per trace; the production's traces (the 45-second burst's thousands of messages) are the ingestion's storage's honest line item, and the *sampled* form (the trace's representative windows) is the storage's trade.
- **The generator's cost:** the seeded sampling (the profile's shape into the sequence) — the milliseconds; the trace generated *once*, replayed forever (the most deterministic inject of all — the storage's amortization).
- **The eval's bridge block (the recorded's lines):** the traces' digests (the pins verified), the replays' determinism (the k-form's identity), the fidelity's comparisons (the findings' agreements), the labels' presence (the honest tiers) — the family's numbers, the rung's own display.

## 14. Engineering Trade-offs

- **The trace's length vs. the drill's coverage:** the full telemetry (the thousands of entries — the reality's complete shape) vs. the sampled trace (the representative windows — the storage's economy): the season's line is the *representative sampling with the honest label* ("the sampled trace: the burst's clustering preserved, the tail's windows selected") — the form supports both, and the label names the choice.
- **The two rungs' maintenance:** the seeded profiles (the S09 catalogue's entries) and the recorded traces (the new rung) — the *duplication's* question: the season's answer is the *comparison's receipt* (the two rungs' agreement is the catalogue's own validation — the profile's shape confirmed by the trace's shape, or the finding: the profile's drift, named).
- **The generator's fidelity vs. the simplicity:** the generator that models the telemetry's *every* statistic (the autocorrelation, the diurnal's shape) vs. the simple (the profile's median + the tail): the season's line is the *simple + the named gaps* (the generator's model is the profile's shape — the autocorrelation's absence is the gap, named in the trace's source field).

## 15. Official References

- The carried method (the chaos principles — fetched 2026-12-29): the four steps the replay honors, unchanged (the method's invariants).
- The academy's own anchors: `10-01/02` (the bridge's law and the connector — the replay's contract), `09-02/03` (the harness and the catalogue — the seeded rung, the comparison's baseline), `08-02` (the profiles — the shapes the generator imitates), `10-04` (the ingestion — the production's traces' pipeline, the preview).

## 16. Practical Exercises

1. **The trace's build** (75 min): the three forms (the latency, the drop, the heal), the generator (the seeded, the profile's shape), the digest (the pin) — the lab's §13: the replay's determinism (the same trace, the identical findings).
2. **The fidelity's comparison** (60 min): the same entry, the two rungs — the findings' agreement asserted, the receipts' difference named, the comparison's receipt kept.
3. **The tamper's catch** (45 min): the trace's digest verification (the "improved" trace caught), the refusal named — the supply chain's gate, the recorded rung's own.

*(The full exercise set: `seasons/season-10/exercises/exercise-10-03.md`.)*

## 17. Knowledge Review

1. The trace's three forms: name each with its data (the sequence, not the profile).
2. The replay's determinism: why is the recorded trace "the k-form's perfect form"?
3. The fidelity's comparison: what agrees (the findings), what differs (the receipts) — and why is the identity the wrong assertion?
4. The generator's honesty: the seeded functions, the profile's shape, the label — and the production's traces' slotting (the same form, the different label).
5. The trace's digest: what does it protect, and when is it verified?

## 18. Chapter Examination

**Question 1 (the comparison's authorship):** Run the `loss/burst-1pct` entry on both rungs: the seeded profile's receipt (the drops ~3, the spread) vs. the recorded trace's receipt (the drops 4, the clustering). Write the fidelity's receipt: the findings' agreement (the steady state's verdict), the receipts' difference's cause (the sampling vs. the recording), and the comparison's own honesty (why the identity would be the wrong assertion).

**Question 2 (the production's trace):** The first real incident's telemetry (the 45-second burst) is ingested: the RTT's log, the drops' records. Walk the slotting: the typed form (the same `LatencyTrace`), the label ("production-recorded"), the digest (the telemetry's own pin), and the drill's run (the reality's shape, the machinery's verdict). What changes in the adapter (nothing — the form's universality), and what changes in the honesty (the label — the reality, finally, in the machinery)?

**Question 3 (the rung's integrity):** The trace's tamper scenario: the "cleaned" drops (the counts reduced, the expected findings improved). Write the catch: the digest's verification (the pin's mismatch), the refusal's form (the tampered inject, named), and the supply chain's lesson (the trace is the drill's input — its integrity is the drill's integrity).

*(The exam's key, the rubric, and the remediation bank: `assessments/season-10/`.)*

*Chapter 10-03 of the MCP & Agentic AI Engineering Academy's Season 10. The honest notes: the traces are synthesized (the "fixture-recorded" label, riding the data); the replay's form is the deliverable — the production's traces slot in when they exist; the digest is the inject's own supply chain. All third-party material cited remains the property of its respective owners.*
