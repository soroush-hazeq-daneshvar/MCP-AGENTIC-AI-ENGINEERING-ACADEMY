# Season 10 Architecture — 01: The Bridge and the Connector

> Season 10 architecture reference · Companion lessons: 10-01 (the bridge's audit), 10-02 (the connector), 10-03 (the recorded weather) · The fetched target: the AWS FIS user guide (2026-12-29) · Season 09 anchors: the harness (09-02), the catalogue (09-03)

## 1. What this document fixes

The season's opening layers: the **bridge's law** (the method unchanged, the surface swapped — the acceptance test's three checks), the **fidelity ladder** (the seeded → the recorded → the replayed, with the wall as the feature), the **connector** (the mapping to the FIS's template — the cited translation, the fixture target, the acceptance), and the **recorded weather** (the trace's forms, the replay's determinism, the fidelity's comparison). Together: the bridge's first adapter and its substrate — the pointing at the actual weather, built from the tested side.

## 2. The bridge's law (the acceptance test)

```
THE ADAPTER's CONTRACT (the machine-checkable law)
──────────────────────────────────────────────────────────────
1. THE INVARIANTS: the same drill through the adapter → the
   identical findings (the method's forms survived the swap)
2. THE SURFACE: the target declared (the FIS's template / the
   report's schema / the artifact's form) — never implicit
3. THE LABEL: the fidelity's rung riding the data (the seeded /
   the recorded / the replayed) — the label IS the data
──────────────────────────────────────────────────────────────
the FORK's catch: the findings' inequality; the UNLABELED's
catch: the rung's absence — the acceptance is the CI's own test
```

## 3. The fidelity ladder (the honest approach)

- **The seeded** (the S09 form): the profiles' draws — the shaped weather, the k-form's approximation.
- **The recorded** (10-03): the synthesized traces — the sequence (the per-message latency, the per-window drop, the heal's timing), the digest (the trace's own pin), the "fixture-recorded" label; the replay's determinism is the *perfect* k-form (the same trace → the same inject).
- **The wall** (explicit): the academy builds and validates the rungs 1-2; the rung 3 (the *replayed* — the real service's execution) is the hand-off's deferral — the mapping verified against the target's docs, the execution the production's act.
- **The wall as the feature**: the reproducibility (the k-form, the deterministic fixtures) is the confidence's source; the bridge that ran real events would be the bridge that cannot be tested.

## 4. The connector's mapping (the cited translation)

The catalogue entry → the FIS's experiment template (per the fetched docs): the **actions** (the kind + the duration), the **targets** (the tags — the narrowest selection, the blast radius's precision), the **stop conditions** (the alarm's threshold = the tripwires' bound, the same guardrail), the **guardrails** (the auto-rollback = the graceful abort), and the **citation** (the fetched page's concept, quoted). The gaps named (the flap's scheduled repetition → the chained experiments); the translate is the pure function (the execution is the separate, labeled step); the fixture target is the test double (the interface, the recorded rung's execution — the honest label riding).

## 5. What lives where (the chapter map)

The law and the ladder: 10-01. The mapping and the fixture target: 10-02. The traces, the replay, and the comparison: 10-03. The battery's bridge branch (the replay's fidelity, the export's integrity): 10-11. The hand-off's first protocol (the drill's checklist): 10-10.
