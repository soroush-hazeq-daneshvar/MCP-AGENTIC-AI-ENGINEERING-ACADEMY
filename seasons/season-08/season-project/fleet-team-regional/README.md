# The Fleet Incident Response Team v3 — Regional

Season 08's project: the Season 07 team's contracts, **redeployed
across the four inherited limits** — three simulated regions (the
deterministic latency matrix), one Byzantine specialist (our own
process, scripted, honestly stated), two tenants (the isolation and
the fairness), and one audited weights change (the tiny pure-Python
model, gated and pinned).

**No frameworks. No brokers. No SDKs. No PyTorch, no numpy.** Raw
Python + pydantic + the stdlib. Fully offline and deterministic —
the logical clock, never the sleep.

## Quickstart

```bash
make install && make test     # 17 tests: the contracts + the battery
make demo                     # the composed incident (the records' derivation)
make battery                  # the scenarios + the honest scope's metadata
make eval                     # the report: the four blocks + the doctrine's lines
```

## The component map

| Module | The concept | The chapter |
|---|---|---|
| `substrate.py` | The digest, the chain, the fleet simulator, the scripted reasoner, the token, the anti-lattice (tenant-extended) | the base |
| `latency.py` | The latency matrix (the ragged table, the tiering's sanity), the deadline's four-term derivation, the budget's validator, the logical clock (the accounting, never the sleep), the tiered bands | 08-01/02 |
| `consensus.py` | The crash-model quorum (the replicas, the write-ID dedupe, the certificate, the dial, the anti-entropy's suffix) + the Byzantine quorum (the two-phase vote, the comparison, the provable exposure, the bound's constants) | 08-03/04/05 |
| `tenants.py` | The tenant as principal (the SLA), the mint (the structural subtraction), the seam's gates (the typed refusals), the fairness queue (the deficit's arithmetic, the derived SLO) | 08-06/07 |
| `weights.py` | The tiny MLP (65 parameters), the hand-written backprop, the numerical gradient's check, the LoRA mechanics (the frozen base + the rank-2 adapter), the canonical artifact | 08-09 |
| `governance.py` | The registry (the entry's checks), the three-legged gate (the eval, the battery, the k=3), the runtime's pin check (the drift's refusal), the decay map's entries | 08-10 |
| `fleet.py` | The topology (invariant-checked: the partition, the prohibition, the bound, the regions), the composed incident, the merge's check, the reconciliation | 08-11 |
| `battery.py` | The 14 scenarios (the geo, Byzantine, tenant branches + the S07 core), the honest scope's metadata | 08-09 |
| `cli.py` | The three commands: demo (the records' derivation), battery, eval | 08-11 |

## The reconciliation (the thesis, executed)

The Season 07 baseline's shared fields — the termination
(`GOAL_COMPLETE`), the delegations (4), the cause (correct), the
report (delivered), the fleet's count (1) — **match across every
limit paid**. The additions — the false-timeout rate (0), the liar's
exclusion (provable), the isolation's violations (0), the SLO's
hold, the weights' pin (verified, the gate's 3 legs green), the
doctrine's number (0) — are new, named, never contradicting.

The assertion lives in CI (`test_the_composed_incident_and_reconciliation`):
the contracts' survival is a per-run property.

## The three commands' contracts

- **`make test`** — 17 tests in < 1s: the battery's 14 scenarios (the
  four-part shape held), the contracts (the derivations, the k=3
  digests, the numerical gradient, the frozen base, the drift's
  refusal), and the reconciliation.
- **`make demo`** — the composed incident: the timeline's 10 events,
  each rendered from the chains' records — the liar's two faces shown
  with the reporters, the certificate's ACKs, the seam's refusals
  counted, the honest note riding the output.
- **`make eval`** — the report: the four families + the four limits'
  blocks + the doctrine's five lines (`chain_merge_disagreements: 0`,
  `tenant_isolation_violations: 0`, `false_timeout_rate: 0`,
  `weights_pin_verified: true`, the reconciliation's verdict) — the
  SHIP line.

## The honest notes (stated everywhere)

- **The regions are simulated** — the deterministic latency matrix,
  the logical clock (the accounting, never the sleep). The real
  network's weather stays inherited.
- **The liar is our own process, scripted** — the four shapes, the
  seeded scripts; the tolerance is proven against the controlled
  adversary; the unscripted one remains inherited, named.
- **The tenants are simulated principals** — the isolation machinery
  is real and battery-exercised; the production's contracts remain
  the fixture's honest limit.
- **The weights are the tiny pure-Python model** — the pipeline's
  visibility is the purpose; the scale's capability is never claimed
  (the card's known limits state it).

## Known limitations (the honest limits, stated)

- **The Byzantine tolerance is proven at f=1** (N=4, the controlled
  shapes) — the bound's arithmetic scales, the production's
  adversary's budget is the inherited limit.
- **The quorum is the crash model** (the certificate trusts the ACK's
  honesty); the Byzantine vote is the liar's defense — the two are
  composed, and the metadata states the scope.
- **The weights' governance is exercised at the kilobytes** — the
  questions are scale-free (the card, the pin, the gate, the record);
  the real training's costs re-derive at the gigabytes.
