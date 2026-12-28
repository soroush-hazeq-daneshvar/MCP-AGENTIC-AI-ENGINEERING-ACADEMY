# The Fleet Incident Response Team v2 — Distributed

Season 07's project: the Season 06 team **redeployed across processes
and a simulated trust boundary** — the supervisor, the specialists,
the board server, and the vendor (our own process playing another
owner, honestly stated) — with the boundary's full machinery: the
delivery semantics (the two tables), the supervised process (the
write-ahead), the distributed board (the epochs), the trust boundary
(the verified card, the computed mint, the priced claims, the
expiring elevation), the battery (13 scenarios, the honest scope),
and the learning loop's discipline (a learned change is a PR).

**No frameworks. No brokers. No SDKs.** Raw Python + pydantic + the
stdlib transports (loopback). Fully offline and deterministic.

## Quickstart

```bash
make install && make test     # 29 tests: the contracts + the battery
make demo                     # the distributed incident (the merged chain, rendered)
make battery                  # the scenarios alone (the honest scope stated)
make eval                     # the report (the families + the boundary's block)
```

## The architecture (one diagram)

```
  ┌─ supervisor ─────────────────────────────────────────────────┐
  │ the policy (decompose/delegate/aggregate) · the monitors ·     │
  │ the merge collector · the escalation relay                    │
  │ token: scopes ∅ (the prohibition, deployed)                    │
  └──┬──────────┬──────────┬──────────┬────────────┬─────────────┘
     │pipe      │pipe      │pipe      │loopback HTTP│the board client
     ▼          ▼          ▼          ▼             ▼
  ┌────────┐ ┌─────────┐ ┌────────┐ ┌───────────┐ ┌────────────┐
  │diag-   │ │remedia- │ │report- │ │ THE VENDOR │ │ BOARD       │
  │nostics │ │tion (+  │ │ing     │ │ (our proc, │ │ (07-05; the │
  │(the    │ │ the     │ │        │ │ honestly    │ │ epochs; the │
  │ crash- │ │ fleet   │ │        │ │ noted)      │ │ chain)      │
  │ on-cue)│ │ sim)    │ │        │ │ card: pinned│ │ the single  │
  └────────┘ └─────────┘ └────────┘ │ mint: read  │ │ authority   │
                                     │ claims: 0.6 │ └────────────┘
                                     │ elev: expire│
                                     └────────────┘
  the merged chain: N processes' chains, causally sorted from the
  citations, verified (0 disagreements) — the doctrine's number in CI
```

## The component map

| Module | The concept | The chapter |
|---|---|---|
| `substrate.py` | The shared contracts: the digest, the envelope (the provenance depth, the replay flag), the chain, the fleet simulator, the anti-lattice mint | all |
| `delivery.py` | The three layers (the window, the terminal table = the chain, the replay), the retry ladder, the write-ahead (the intent + the arbiter) | 07-03/04 |
| `board.py` | The epoch protocol (the single authority), the visible conflict, the marked projection, the reconstruction | 07-05 |
| `trust.py` | The verified card (fetch/validate/pin), the pricing ladder (1.0/0.7/0.6/0.5), the three claim layers, the expiring elevation (our gate, per call), the pattern history, the calibration ledger | 07-07/08 |
| `runtime.py` | The topology (invariant-checked at build), the causal merge (the links, never the timestamps), the distributed team | 07-06/11 |
| `battery.py` | The 13 scenarios (the delivery, the process, the peer branches), the honest scope's metadata | 07-09 |
| `cli.py` | The three commands: demo (the merged chain rendered), battery (the scenarios), eval (the report) | 07-11 |

## The test matrix

| File | What it proves |
|---|---|
| `test_battery.py` | The 13 scenarios: the honest replay, the poison replay, the crash window, the crash loop, the zombie, the lying vendor's full walk, the honest twin, the card attacks, the over-asker, the elevation abuse, the two-record lie, the scope metadata |
| `test_contracts.py` | The digest's canonicity; the anti-lattice at the mint; the chain's tamper detection; the fleet's scope gate; the three delivery layers (the in-flight simulation); the write-ahead's three verdicts; the epoch protocol (the refused re-delivery does not advance); the visible conflict + the resolution in the lineage; the reconstruction (the fold byte-identical, the epoch = the chain's length); the card contract; the pricing ladder's four rungs; the calibration's convergence; the elevation's per-call expiry; the pattern history; the topology's build refusals; the merge's doctrine number |

## The three commands' contracts

- **`make test`** — 29 tests in < 1s: the controls proven (the battery), the contracts enforced (the validators), the doctrine's number in CI.
- **`make demo`** — the distributed incident: 4 delegations, the vendor's priced claim (0.6), the scripted crash and the recovery, the fleet's count 1, the merge verified (0 disagreements) — the merged chain rendered, never staged.
- **`make eval`** — the report: the four families + the boundary's block (`chain_merge_disagreements: 0`, the vendor's calibration trend), the verdict SHIP.

## The honest note (the design call, stated)

The "vendor" is **our own process playing another owner**: the machinery
(the card, the token, the pricing, the elevation) is real and exercised
in CI; the adversary is controlled and scripted. The three things that
change at a real boundary: the key management (the HMAC stand-in becomes
real certificates), the TLS (A3's mandate), and the organizational
consent (the human's approval gate becomes the contract).

## Known limitations (the honest limits, stated)

- **The processes are in-process for the tests**: the contracts are identical (the tests use the system's interfaces); the spawned form is the deployment — the season's labs build the real subprocess transports (07-02/04).
- **The Byzantine class is inherited**: the battery proves crash + malicious (the metadata says so); the inconsistent liar's tolerance (the N-of-M consensus) is Season 08's inheritance.
- **The learning loop's substrate is present** (the trajectory store's shape: the chains, the curation's filters, the gate's form) — the two-quarter simulation is the lab (07-10).
