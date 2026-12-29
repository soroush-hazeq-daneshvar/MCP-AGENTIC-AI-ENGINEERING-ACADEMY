# Season 09 Architecture — 01: The Drills and the Weather

> Season 09 architecture reference · Companion lessons: 09-01 (the audit), 09-02 (the harness), 09-03 (the catalogue) · The fetched source: the chaos principles (2026-12-29) · Season 08 anchors: the logical clock (08-02), the quorum (08-03)

## 1. What this document fixes

The season's opening layers: the **weather's audit** (the four classes — the loss, the partition, the latency, the clock — with the fleet-level effects and the Season 08 coverage's gaps), the **drill harness** (the wrappers, the steady state's capture, the disproof's comparison, the tripwires, the receipt), and the **failure catalogue** (the complete entries — the parameters, the watched, the expected findings — including the flap and the island the S08 battery never ran). Together they are the first assignment's payment: the weather rehearsed, the receipts kept.

## 2. The harness's layers

```
   the FLEET FACTORY (the fresh instance per run — the control
     and the experimental never share the state)
        |
   the WRAPPERS (the seeded injects over the surfaces):
     the LossyLink (the transport's send — the seeded drops)
     the AsymmetricPartition (the direction's control)
     the LatencyInflation (the clock's draws, multiplied)
     the ClockSkew (the windows' bound)
        |
   the STEADY STATE's CAPTURE (the measurable outputs: the strict
     contract fields + the toleranced latency fields)
        |
   the DISPROOF's COMPARISON (the field diffs — the findings named;
     the empty list = the confidence earned)
        |
   the TRIPWIRES (the degradation's bound + the cascade's check;
     the firing recorded — the blast radius's ethics)
        |
   the RECEIPT (the itemized weather's cost — the budget's live
     audit: the drops, the retries, the overhead vs. the headroom)
        |
   the REPORT (the chains' entry: the hypothesis, the inject, the
     findings, the receipt — the postmortem as data)
```

## 3. The catalogue's form (the complete entry)

Each entry is the four-step contract per shape: the **parameters** (the seeded numbers), the **target** (the machinery stressed), the **watched** (the steady state's strict fields), the **tolerance** (the receipt's bound — the noise's home), the **tripwire's bound** (the declared degradation), and the **expected** finding (the hypothesis stated *before* the run — the refutable form). The two deepest entries: the **flap** (the heal-and-break, thrice — the idempotence's stress: the positions not doubled) and the **island** (the three-body partition — the writes' typed refusals, the reads' bounded staleness, the longest heal; the *declared* degraded pass).

## 4. The extension's protocol

The catalogue is the living artifact: the production's incident reports feed the new entries (the parameters extracted, the expected stated, the provenance's digest cited — the forged report's defense), the recurrence promotes to the fast set, and the quarterly's review is the decay map's entry. The pass rate (the green/total with the closures tracked) is the confidence's record — the honest display, never the "100%" theater.

## 5. What lives where (the chapter map)

The audit and the contract: 09-01. The harness's build: 09-02. The entries and the extension: 09-03. The red team's shared machinery (the same wrappers, the separated intent): 09-05. The receipts as the disputes' carve-out basis: 09-06/07. The game-day's phase 1: 09-11.
