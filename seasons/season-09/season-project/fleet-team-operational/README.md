# The Fleet Incident Response Team v4 — Operational

Season 09's project: the Season 08 regional fleet, **operationalized**
— the drill harness (the seeded weather, the receipts), the budgeted
red team (the cost-directed search, the over-budget refusal), the
tenants' observability (the window report, the dispute's query), the
serving path (the two pins, the rehearsed rollback), and the
**game-day's composition** with the reconciliation: *the S08
contracts survived the operations — the shared fields match through
the four phases; the operations' additions green.*

**No frameworks. No brokers. No PyTorch, no numpy.** Raw Python +
pydantic + the stdlib + the Season 08 substrate
(`fleet-team-regional`, installed as the dependency). Fully offline
and deterministic — the logical clock, never the sleep.

## Quickstart

```bash
make install && make test     # 4 tests: the reconciliation + the battery + the k-form
make demo                     # the game-day: the four phases, the records' derivation
make battery                  # the 14 scenarios + the honest scope
make eval                     # the report: the four blocks + the doctrine's lines
```

## The component map

| Module | The concept | The chapter |
|---|---|---|
| `weather.py` | The drill harness: the steady state's capture, the disproof, the wrappers (the lossy link), the tripwires, the catalogue's complete entries (the expected findings stated) | 09-02/03 |
| `threat.py` | The kill chain (the priced edges, the cited defenses), the expense ledger, the f-budget's record, the budgeted adversary (the seeded search, the over-budget refusal) | 09-04/05 |
| `contracts.py` | The derived SLA clauses, the dispute's query (the digest → the join → the carve-out → the verdict), the attribution's split, the window report | 09-06/07 |
| `serving.py` | The two pins per request, the graceful switch (the boundary by construction), the drift's honest fallback, the hot-swap's drill (the rollback rehearsed) | 09-09 |
| `weights.py` | The tiny base (the 08-09 build, carried), the adapter's delta (the rank-2 form) | 09-08 |
| `game_day.py` | The composition: the four phases in one deterministic run, the reconciliation's two lists | 09-11 |
| `battery.py` | The 14 scenarios (the weather, the red-team, the operations branches), the honest scope's metadata | 09-05/09/12 |
| `cli.py` | The three commands: demo (the game-day, rendered), battery, eval | 09-11 |

## The reconciliation (the thesis, operational edition)

The **shared fields** (the S08 semantics — held through the four
phases): the termination `goal_complete`, the false-timeout 0.0
*through the weather*, the isolation 0, the merge 0, the liar
excluded, the pin verified. The **operations' additions** (the four
assignments — green): the drill pass rate 100% (the catalogue's
sweep), the attacks blocked 3 + the over-budget refusals 1 (the
economics' statement), the SLA's windows held (the partial
carve-out's verdict), the rollback drilled (the timings recorded).

The assertion lives in CI (`test_the_game_days_reconciliation`) —
*the contracts' survival is a per-run property.*

## The three commands' contracts

- **`make test`** — the reconciliation + the battery's 14 scenarios +
  the k-form's reproduction (the seeded phases identical) in < 1s.
- **`make demo`** — the game-day's four phases, rendered from the
  records: the substrate's shared fields, the weather's receipts, the
  red team's walk, the contracts' verdicts, the swap's timings —
  every line the derivation, the honest note riding the output.
- **`make eval`** — the report: the four blocks (the drills, the
  threat, the contracts, the serving) + the doctrine's lines + the
  verdict **SHIP — the operations rehearsed; the receipts kept; the
  harnesses ready**.

## The honest notes (stated everywhere)

- **The weather is simulated** — the seeded catalogue on the logical
  clock; the harness (the method, the tripwires, the receipts)
  transfers; the actual production weather remains the inherited
  destination, named.
- **The adversary is our own process, scripted with a budget** — the
  economics is real arithmetic; the actual imagination stays
  inherited, named.
- **The contracts are fixture negotiations** — the forms (the derived
  clauses, the joined queries, the attribution's trails) are the
  machinery; the actual law is the tenant's own.
- **The serving is at lab scale** — the two pins, the graceful
  switch, the rollback's drill are the forms; the GPU scale remains
  the map, taught as doctrine.

## Known limitations (the honest limits, stated)

- **The drills' steady-state comparison** is modeled on the S08
  invariants (the battery's own assertions as the drill's evidence)
  — the full harness (the injects over the live fleet's surfaces) is
  the labs' and the exercises' terrain.
- **The red team's edges' costs** are the estimates (the units
  declared, the defenses cited) — the observed-costs' feed (the
  maintenance's cycle) is the exercise set's build.
- **The realities** (the actual weather, adversary, law, scale) are
  the next season's curriculum — the harnesses are the inheritance.
