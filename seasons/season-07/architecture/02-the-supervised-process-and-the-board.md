# Season 07 Architecture — 02: The Supervised Process and the Distributed Board

> Season 07 architecture reference · Companion lessons: 07-04 (the supervision), 07-05 (the distributed state) · Season 06 anchors: the task lifecycle (06-02), the board (06-04)

## 1. What this document fixes

The boundary's middle layers: the **supervised process** (the lifecycle, the heartbeat bands, the restart inventory, the budget) and the **distributed board** (the epoch protocol, the visible conflict, the split-brain refusal, the reconstruction). Together they answer the boundary's two hardest questions — *is the peer alive?* and *what is the truth, shared?* — as machinery, not as vigilance.

## 2. The supervised process

### 2.1 The policy/mechanism split

The transport executes the ladder (07-02's rungs, reported); the supervisor decides (when to restart, how many times, when to escalate). The lifecycle states: STARTING → READY (the probe — T3's discover shape as the health question) → RUNNING → DEGRADED → SUSPECT → RESTARTING → (READY | FAILED). Every transition audited; every kill names its rung.

### 2.2 The heartbeat bands

| Band | The signal | The response |
|---|---|---|
| Nominal | the beats on time | silence (the healthy case is quiet) |
| Slow (miss 1) | one missed beat | a note — no action (the DoS-by-impotence guard: healthy processes look briefly dead) |
| Degraded (miss 2) | two missed | the probe (an active ask, a short deadline): answered → nominal (busy, not stuck); timed out → suspect |
| Suspect | the probe failed | the restart decision (the evidence: 2 misses + 1 failed probe) |

The bands' tuning is the false-restart/detection curve; the defaults (1s interval, 2-beat tolerance, 2s probe) give a ~5s detection bound.

### 2.3 The restart inventory

**Survives** (durable by design): the chain, the board (07-05), the terminal table (the chain itself). **Lost** (ephemeral, deliberately): the heap (the in-flight turns — the fresh process re-seeds from the replay point), the fresh dedupe entries, the subscriptions (re-established per T2). **Re-enters**: the in-flight delegations, through 07-03's ladder — the verdict from the write-ahead's two sources (the intent + the arbiter).

### 2.4 The crash window and the budget

The window: [effect, record] — the write-ahead closes it (the intent record pre-execution; the arbiter's answer at recovery: reconstruct-and-replay or re-execute). The budget: `max_restarts` per window — exhausted → the degradation (the incident continues without the specialist) → ONE alarm with the crash history. The supervisor supervises itself.

## 3. The distributed board

### 3.1 The single authority

One board server process; every other process is a client (the marked projections). **No local boards** — the split-brain rule, structural: the partition's failures are loud (the ladder's deadlines, the reads' degradation), the heal is boring (the epoch ping, the staleness number, the repair read), and the lineage count is 1 throughout.

### 3.2 The epoch protocol

- Every write's response carries the new epoch (the causality token).
- Every read's response carries the epoch it read at (the annotation).
- **The causal-freshness guarantee**: a reader whose write was ACKed at epoch N reads at ≥ N (the read includes its own effects).
- The staleness is a number (`current − read`): the caller's priced choices (the hot slots re-read, the cold proceed).

### 3.3 The visible conflict

The concurrent supersession: both entries land (append-only), both are current (the fold), the conflict is *data* — 06-08's detector (unchanged, client-side) reads the epoch-annotated view, and the arbitration resolves it as another board event (superseding both, citing both). No silent winners, no timestamp roulette.

### 3.4 The chain is the board

The entries are the materialized view of the chain's own records: the reconstruction on restart replays the chain (the fold byte-identical, the epoch = the chain's length, never reset), and the `verify()` runs before the fold is served — a corrupted chain refuses to start. The durability (07-04's write-ahead) and the integrity (04-08's hashes) are one structure.

## 4. The two layers' composition

The supervised board: 07-04's machinery applied to 07-05's server — the heart (its beats), the crash (the scripted death), the restart (the reconstruction), and the clients' partition-shaped degradation during the death. The layers compose because their contracts are narrow: the monitor sees the beats and the probe; the clients see the messages and the epochs; neither knows the other's internals.

## 5. The reference shapes

```
  ┌─ the supervisor's process ──────────────────────────────┐
  │ the monitor (the bands) · the restart policy · the budget │
  └────┬──────────────────────────────────┬───────────────────┘
       │ the pipe (the ladder, the probe)  │ the board client
       ▼                                  ▼
  ┌─ the specialist ──┐            ┌─ the board server ─────┐
  │ the loop; the      │            │ the epochs; the fold;    │
  │ heart; the death-  │            │ the chain colocated;    │
  │ on-cue; the token  │            │ the single authority    │
  └────────────────────┘            └─────────────────────────┘
  the durable truth: the chain (the terminal table IS the chain;
  the board's entries ARE the chain's records — one structure,
  verified before served, reconstructed on restart)
```

## 6. What lives where (the chapter map)

The bands, the ladder, the inventory, the budget: 07-04. The epochs, the conflict, the staleness, the split-brain refusal, the reconstruction: 07-05. The write-ahead's recovery: 07-03/04. The battery's process branch (the crash window, the loop, the zombie, the split brain): 07-09.
