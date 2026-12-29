# Season 09 — Further Reading

> Season 09 curated secondary reading · Last updated: **2026-12-29** · Papers verified on arXiv **2026-12-29** (via the export API); the chaos principles fetched **2026-12-29** · Position: every item below is *secondary* — the lessons cite only the verified primary set (`official-sources.md`)

## 1. Before chapters 09-01/02/03 — the weather and the drills

| Reading | Link | Why it earns its slot |
|---|---|---|
| **Principles of Chaos Engineering** | https://principlesofchaos.org/ | The primary source (fetched 2026-12-29) — read it *before* the secondary material: the four steps are the harness's specification, and the "disprove the hypothesis" framing is the drills' whole epistemology |
| **The SRE book** (Google, the error budgets' chapters) | (reference book) | The SLO's ancestor's vocabulary: the error budget as the *policy* (what to do when the budget burns) — read alongside 09-06's clauses for the operational continuity |
| **The Chaos Monkey / Netflix lineage** (the engineering blogs and the postmortems) | (canonical practice) | The practice's origin: the scheduled kills at scale, the GameDay's form — read one account for the *history* the academy's harness re-derives |

## 2. Before chapters 09-04/05 — the threat model and the red team

| Reading | Link | Why |
|---|---|---|
| **Red Teaming Language Models with Language Models** (Perez et al., 2022) | https://arxiv.org/abs/2202.03286 | The search's form: the red team that *finds* the failures — read the method's section for the cost-directed search's ancestor (the budgeted adversary's lineage) |
| **Red-Teaming LLM Multi-Agent Systems via Communication Attacks** (He et al., 2025) | https://arxiv.org/abs/2502.14847 | The channel's vector: the message-level attacks (the injection, the ordering) — read it against the kill chain's PATH 2 and the battery's red-team branch |
| **TAMAS** (Kavathekar et al., 2025) | https://arxiv.org/abs/2511.05269 | The benchmark's method: the risks categorized, the pass rates measured — read for the metadata's form (the honest scope, the extension's scoring) |
| **The credibility scoring** (Ebrahimi et al., 2025) | https://arxiv.org/abs/2505.24239 | The continuous scoring defense: the calibration's extension — read for the walk's edge and the eventual-exclusion's faster form |
| **Schneier's attack trees** (the classic essay) | (canonical) | The goal → the paths → the costs: the kill chain's shape — read for the anatomy's vocabulary |
| **MITRE ATLAS** | https://atlas.mitre.org | The adversarial-ML tactics' knowledge base: the taxonomy's map — read as the extension's source of the *named* shapes |

## 3. Before chapters 09-06/07 — the contracts and the observability

| Reading | Link | Why |
|---|---|---|
| **Token Latency Fairness** (Bali, 2026) | https://arxiv.org/abs/2609.18112 | The isolation as the latency SLO: the serving-layer's form of the clause 1 — read for the SLA's negotiation's modern exhibit |
| **CacheSolidarity** (Pennas, 2026) | https://arxiv.org/abs/2603.10726 | The side channel's anatomy: the timing leak — read for the rendering's seam (the observability's newest surface) and the granularity's bound |
| **The SRE workbook's postmortem chapters** (the Google lineage) | (reference book) | The blameless postmortem's form: the attribution's human side — read alongside 09-06's split for the *culture* the records automate |
| **The DORA research** (the four keys) | (the annual reports) | The delivery's observability: the deployment's metrics — read for the eval's blocks' vocabulary |

## 4. Before chapters 09-08/09/10 — the governance, the serving, the runbook

| Reading | Link | Why |
|---|---|---|
| **SLSA** | https://slsa.dev | The provenance's levels: the full card's vocabulary (the data's lineage, the compute's environment) — read for the fullness's *walkability's* standard |
| **Punica** (Chen et al., 2023) | https://arxiv.org/abs/2310.18547 | The multi-tenant adapters' serving: the composition's form — read for the serving path's *map* (the batching the academy cites, never claims) |
| **PagedAttention / vLLM** (Kwon et al., 2023) | https://arxiv.org/abs/2309.06180 | The serving's systems anchor: the memory's management — read for the production's optimizations (the map's territory) |
| **The ICS's form** (the Incident Command System's guides) | (canonical practice) | The command's roles (the commander, the scribe, the comms): the display's adopted structure — read for the 3 a.m.'s *human* architecture |

## 5. Before chapters 09-11/12 — the composition and the doctrine

| Reading | Link | Why |
|---|---|---|
| **The GameDay's accounts** (the industry's published game-days) | (canonical practice) | The composed exam's real-world forms: the weather + the attack + the swap in one morning — read one account for the agenda's shape the 09-11 runner re-derives |
| **The blameless postmortem's exemplars** (the public postmortems) | (canonical practice) | The findings' closure's culture: the "what did we learn" that the game-day's first item enforces — read for the closure's form |
| **The four manifestos** (the academy's own) | `seasons/season-06..09/lessons/*-12-*.md` | The doctrine's stack: read the four in sequence for the arc the fourth closes — the agent → the boundary → the limits → the operations |

## 6. The contrast set (read one "managed" operations platform's docs, once, critically)

The doctrine's standing exercise, fifth edition: read one managed "AIOps" platform's "automated remediation" page or one observability vendor's "single pane of glass" with the checklist v4 in hand. Mark which of the thirty questions the page answers (the honest form: the receipts' locations, the tripwires' bounds) and which it waves ("AI-powered insights", "self-healing", "actionable intelligence" — the hiding forms). The platform that answers the questions has stopped hiding; the one that cannot is a hiding place — and the buyer's checklist is the tool that tells them apart.

## 7. The deep background (optional, for the curious)

- The formal verification of the drills' assertions (the property-based testing's lineage: the steady state's fields as the *properties*, the injects as the *generators*) — the harness's shape is the QuickCheck form, one boundary up.
- The incident-response's research literature (the socio-technical lineage): the human-factors studies of the 3 a.m.'s cognition — the runbook's shallow-tree design's empirical ancestor.
- The security economics' literature (the attack/defense's cost modeling): the ledger's units' academic form — the budget's estimation's deeper methods.

*Season 09 of the MCP & Agentic AI Engineering Academy. Every arXiv link above was resolved via the export API on 2026-12-29; the chaos principles fetched 2026-12-29; the canonicals are lineage citations. All third-party material remains the property of its respective owners.*
