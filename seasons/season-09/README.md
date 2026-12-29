# Season 09 — The Operational Fleet: Drills, Threats, Contracts, and Scale

> The MCP & Agentic AI Engineering Academy — Season 09 · Verification date: **2026-12-29** · Prerequisites: Seasons 01–08 (the regional fleet, the paid limits, the third manifesto)
> **Status: complete** — produced, validated, reviewed, approved (2026-12-29).

Season 08 paid the four limits and proved the contracts survive them; its third manifesto named the four assignments that remained: **the real-network drills, the threat model's maintenance, the contracts' process, and the real training's governance.** Season 09 pays the *operational* form of all four — the season that takes the fleet from *works* to *operational*: its failures rehearsed (the chaos lineage's method, built as a deterministic harness), its adversary priced (the threat model as an economics ledger, the red team with a budget), its tenants served by evidence (the SLA's negotiation-by-numbers, the dispute's query), and its learning deployed at the serving path (the adapter's registry, the hot-swap's drill, the rollback rehearsed).

**The thesis:** *a fleet is operational when its failures are boring — because they have been rehearsed.* The drill harness (the steady state, the inject, the disprove, the abort's tripwires) makes the weather a scheduled, measured, reported event; the cost ledger makes the adversary an economic actor whose budget the fleet estimates and whose paths the battery walks; the observability contract makes the tenants' SLAs a report served from the chains; the serving path makes the weights' deployment a governed, drilled, reversible operation.

**The honest notes, stated everywhere:** the weather is simulated (the seeded catalogue on the logical clock — the *harness* transfers, the actual production weather stays inherited); the adversary is scripted with a budget (the economics is real arithmetic, the actual imagination stays inherited); the contracts are fixture negotiations (the process and the evidence are the machinery); the serving is at lab scale (the forms transfer, the GPU scale remains the map).

## The chapters

| # | Lesson | The assignment paid |
|---|---|---|
| 01 | [The Weather](lessons/09-01-the-weather.md) | The production audit: the drills' method (the chaos lineage, fetched), the weather catalogue, the inherited limits restated |
| 02 | [The Drill Harness](lessons/09-02-the-drill-harness.md) | The steady state, the inject, the verify, the abort's tripwires — the postmortem as data |
| 03 | [The Failure Catalogue, Built](lessons/09-03-the-failure-catalogue.md) | The lossy link, the asymmetric partition, the slow disk, the clock skew — each with its drill and its metric |
| 04 | [The Threat Model's Maintenance](lessons/09-04-the-threat-models-maintenance.md) | The adversary's budget re-estimated; the imagination's reports → the battery's shapes; the kill chain's anatomy |
| 05 | [The Adversary's Economics, Built](lessons/09-05-the-adversarys-economics.md) | The cost ledger, the attack tree, the budgeted red team — the over-budget refusal |
| 06 | [The Contracts' Process](lessons/09-06-the-contracts-process.md) | The SLA's negotiation-by-numbers; the disputes' resolution from the records; the liability's attribution |
| 07 | [The Observability Contract, Built](lessons/09-07-the-observability-contract.md) | The per-tenant dashboards, the SLA's window report, the dispute's query — the evidence, served |
| 08 | [The Scaled Governance](lessons/09-08-the-scaled-governance.md) | The real training's card, the checkpoint's provenance, the adapter's serving — the governance at any scale |
| 09 | [The Serving Path, Built](lessons/09-09-the-serving-path.md) | The adapter's registry, the serving queue, the hot-swap's drill — the deployment, rehearsed |
| 10 | [The Operations Runbook](lessons/09-10-the-operations-runbook.md) | The on-call's triage, the incident's command, the decay map executed, the game-day's schedule |
| 11 | [The Production Fleet, End to End](lessons/09-11-the-production-fleet-end-to-end.md) | The composition: one deterministic game-day — the weather, the red team, the dispute, the hot-swap |
| 12 | [The Fourth Manifesto](lessons/09-12-the-fourth-manifesto.md) | The doctrine of operations: the laws, the checklist v4, the honest limits, the calendar |

## The labs

Ten labs (student + solution each), offline and deterministic — see [`labs/season-09/README.md`](../../labs/season-09/README.md). Chapters 01 and 12 have no notebook (the audit and the doctrine).

## The season project

**`fleet-team-operational`** — the Season 08 fleet + the drill harness + the budgeted red team + the tenants' observability + the serving path. Three commands: `test` (the extended battery: the weather, red-team, and operations branches + the suite), `demo` (the game-day: the weather injected, the budgeted attack walked, the dispute queried, the hot-swap drilled — the whole story rendered from the chains), `eval` (the report with the operations' numbers: `drill_pass_rate`, `adversary_budget_overrun: none`, `sla_windows_held`, `hot_swap_rollback_drilled: true`).

## The completion criteria

- 12 lessons (18 sections each), 12 exercise sets, 12 quizzes + keys, the exam + practical + rubric + remediation
- 10 labs (student + solution), all validated headless and deterministic
- The project: the extended battery, the suite, the three commands green
- The reconciliation against the Season 08 baseline: the shared fields match; the operations' fields added
- The references: every arXiv ID resolved via the export API (2026-12-29); the chaos principles fetched; the canonicals as lineage only

## The sources

Every claim traces to the verified sheet: [`references/official-sources.md`](references/official-sources.md) (the red-team set, the serving anchor, the carried papers, the fetched chaos principles, the canonicals — and the wrong-ID catch, logged) and [`references/further-reading.md`](references/further-reading.md).

*Season 09 of the MCP & Agentic AI Engineering Academy. Offline, deterministic, CPU-only, raw Python + pydantic + stdlib. The honest notes ride every artifact.*
