# Season 08 Architecture — 01: The Distance and the Budgets

> Season 08 architecture reference · Companion lessons: 08-01 (the audit), 08-02 (the budgets) · Season 07 anchors: the transports (07-02), the ladder (07-03), the bands (07-04), the topology's validator (07-06)

## 1. What this document fixes

The season's opening layers: the **audit** (the loopback's four gifts, the distance's five takings, the three gifts returned) and the **budget machinery** (the latency matrix, the deadline's four-term arithmetic, the validator's leg, the logical clock, the tiered bands). Together they are the season's *substrate* — every later chapter's machinery (the quorum, the vote, the seams, the gate) pays the matrix's rows and obeys the budget's lines.

## 2. The audit's summary (the loopback's residue, itemized)

The four gifts, each with its Season 07 consumer and its Season 08 promotion:

| The gift | The S07 consumer | The S08 promotion |
|---|---|---|
| The negligible propagation | the ladder's flat 5s deadline | the per-pair derivation (the four terms) |
| The flat matrix | the board's equidistance | the ragged matrix (the placement's data) |
| The near-zero jitter | the bands' stable arithmetic | the profiles (the tail's term) |
| The reliable channel | the delivery's loss-free steady state | the drop rate as the retry rate (the budget's term) |

The five takings (the serialization, the deadline's misfire, the freshness horizon, the bands' horizon, the split-brain's window) are the audit's costs; the three gifts (the regional autonomy, the blast radius's containment, the placement's axis) are its returns — the tiering the single site never needed, now the robustness's source.

## 3. The budget machinery

### 3.1 The matrix and its invariants

The `RegionPair(a, b, median_ms, p99_ms, jitter_profile)` — the ragged table, invariant-checked: `median ≤ p99` (the tail is a ceiling); the intra pair's p99 < every inter median (the tiering's sanity); the flat form refused unless declared as the single-region fixture. The matrix is **measured data** — the quarterly re-measurement is the decay map's entry, and the deadlines re-derive on its change.

### 3.2 The deadline's arithmetic

`deadline(path) = work + rtt(median) + jitter_allowance(p99 − median) + retry_headroom` — the derivation **retained** in the `DeadlineSpec` (the four terms auditable: "why is this 578ms?"). The validator's refusal names the path, the configured, and the derived — the misbudget dies at build, never at 3 a.m.

### 3.3 The logical clock

The transport's accounting: the seeded draws per (pair, call-index), the ledger's append per call, the `logical_clock_ms` as the budget's ledger — **no wall-clock sleep ever enters the test's semantics**. The reproducibility gate (k=3) runs on the logical clock: the seeded draws reproduce exactly; the flake factory (the real sleeps) is structurally absent.

### 3.4 The tiered bands

The `TieredMonitor(local_row, cross_row)`: the interval at 3× the local median (sharp), the probe's deadline at 2× the cross p99 (honest), the detection bound *reported* (the ~1s cross bound — the operator's expectation set by the derivation, not the nostalgia). The tiering is the regional autonomy applied to the supervision: the local detection fast, the cross-region honest.

## 4. The eval's latency block

The four numbers: the observed-vs-budgeted (the derivation's honesty), the false-timeout rate (the cardinal sin, at 0), the staleness at decision (the horizon's price), the tail survivals (the allowance's proof). The block is the reconciliation's first addition — the Season 07 families extended with the distance's own observatory.

## 5. What lives where (the chapter map)

The audit and the budget's form: 08-01. The matrix, the arithmetic, the validator, the clock, the bands: 08-02. The quorum's deadlines (the fan-out's legs) and the dial's latency rows: 08-03. The vote's decision deadline (the budget's line) and the battery's geo branch: 08-04/05/09. The tenants' SLA numbers (the queue's waits, the budget's lines): 08-06/07. The gate's runtime (the eval's + the training's + the k=3's cost, budgeted): 08-08/09/10. The composition's budget block: 08-11.
