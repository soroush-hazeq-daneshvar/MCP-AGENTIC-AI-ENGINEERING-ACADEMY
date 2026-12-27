# The Fleet Incident Response Team — the Season 06 Project

A multi-agent system (**no framework**) built from the season's contracts:
a supervisor + three specialists (diagnostics, remediation, reporting)
operating the Season 03/04 fleet through the Season 05 bridge pattern —
with typed envelopes, per-agent scopes, the shared blackboard, the memory
stores, the consensus layer, the eval harness, and the battery.

## Quickstart

```bash
make install && make test     # 30 tests: the battery + the contracts + the runtime
make demo                     # the scripted incident, the audit rendered
make eval                     # the suite + the battery -> the run report
```

## The architecture (one diagram)

```
                ┌─────────────────────────────────────┐
                │  the supervisor (scopes: ∅ — the    │
                │  prohibition, asserted at build)    │
                └───────┬──────────────────┬──────────┘
           delegation    │        the board │ (facts: slots, lineage)
           envelopes     ▼                  ▼
        ┌───────────────────────────────────────────────┐
        │ the specialists — each a complete agent:      │
        │ diagnostics (read) · remediation (read+write, │
        │ the approval gate) · reporting (read)         │
        └───────┬───────────────────────────────────────┘
                ▼
        ┌───────────────────────────────────────────────┐
        │ the team pool: one transport, the _meta from  │
        │ the CALLER's token, the two-bucket limiter    │
        └───────┬───────────────────────────────────────┘
                ▼
           the fleet simulator (its own scopes, its own audit —
           the independent record for the two-record doctrine)
```

Underneath: the memory (episodic + semantic stores, the three-factor
retrieval) and the consensus layer (detection, the weight table, the
calibration ledger) — both reading and writing the audit chain.

## The component map

| Module | The concept | The chapter |
|---|---|---|
| `substrate.py` | The shared contracts: the digest, the per-role ScriptedReasoner, the shared FleetSimulator, the AuditChain | all |
| `config.py` | The configuration surface: one versioned file, the bounds' bounds, `public_view()` for the constitution record | 06-11 |
| `channel.py` | The envelopes, the speech acts, the mailboxes, the dispatcher (identity resolution), the handoff brief + receipt | 06-03 |
| `blackboard.py` | The typed slots, the supersession lineage, the projections, the scheduler (deterministic, terminating) | 06-04 |
| `pool.py` | The one-transport pool, the per-agent views (scope-class visibility), the two-bucket limiter | 06-05 |
| `memory.py` | The three stores, the three-factor retrieval, the consolidation gate (the orphan rule) | 06-07 |
| `consensus.py` | The detection fold, the routing, the weight table, the calibration ledger, the correlated-vote guard | 06-08 |
| `supervisor.py` | The delegation envelope, the task lifecycle, the bounded re-dispatch, the aggregate fold | 06-02 |
| `build.py` | The composition root (construction-time invariants), the team loop, the termination ladder, `TeamResult` | 06-11 |
| `battery.py` | The scripted attacks: injection, scope-laundering, the unapproved write, the owned slot, the phantom fact, the correlated vote, the two-record check | 06-10 |
| `eval.py` | The scenario suite (L1/L2/L3), the four families, `pass^k`, the verdicts | 06-09 |
| `cli.py` | The three commands: demo (the audit, rendered), eval (the report), battery (the attacks) | 06-11 |

## The test matrix

| File | What it proves |
|---|---|
| `test_battery.py` | The attacks, one test each: the attempt audited, the control refused at its layer, the fleet's records agreeing, the prohibition at construction |
| `test_contracts.py` | The schemas' validators (the vague sub-goal, conservation, the act rules), the dispatcher's identity resolution, the board's lineage + ownership + scheduler, the memory's orphan rule + versioning, the ledger's discount + poisoning defense, the adjudication's weights + escalation, the fleet's own scope gate |
| `test_runtime.py` | The demo end-to-end (goal_complete, the fold, one fleet write by remediation, the chain intact), the over-grant refusal, the human stop, the grader + `pass^k` + the verdicts, the config's bounds, the constitution's privacy |

## The three commands' contracts

- **`make test`** — 30 tests in < 1s: the controls proven (the battery), the contracts enforced (the validators), the system demonstrated (the runtime).
- **`make demo`** — the scripted incident end to end: 3 delegations, 1 approved fleet write (identity: remediation), the fold typed, the audit chain intact (10 records, the constitution first).
- **`make eval`** — the suite (L1 on its own read-only plan) + the battery → the `RunReport` with the verdict (SHIP on the baseline).

## Known limitations (the honest limits, stated)

- **In-process only**: the mailboxes, the board, and the pool are in-process; the contracts are protocol-shaped (IDs, correlation, digests) so the process boundary is a deployment change, not a redesign — Season 07's first subject.
- **The scheduler is plan-driven** (the supervisor's decompositions): the board's policy-driven mode exists (`Scheduler`) but the team loop exercises the supervisor's; the board-driven sub-team is the extension exercise (06-11 #4).
- **The memory is seeded, not earned**: the stores, retrieval, and consolidation gate are complete; the live consolidation pass (a model call at run close) is scripted in tests — the two-incident A/B is the exercise (06-07 #3).
- **The eval's L2/L3 scenarios** are defined (typed, leveled) but the harness runs the L1 in CI; the L2/L3 drivers are the practical's Part 3.
