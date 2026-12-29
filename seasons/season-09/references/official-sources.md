# Season 09 — Official Sources

> Season 09 reference · Verification date: **2026-12-29** · Papers verified on **arXiv, 2026-12-29** (via the official export API — identifiers, titles, first authors, and abstracts confirmed; **one wrong-ID catch this season**, logged in §4) · The fetched reference: the **Principles of Chaos Engineering** (retrieved in full, 2026-12-29) · SDK pin: **none** — the season uses no SDK, no broker, no framework, no PyTorch, no numpy

## 1. Verification protocol

- **Every arXiv identifier below was resolved via the export API on 2026-12-29**, with the titles, the first authorships, and (for the new anchors) the abstracts read and confirmed. **The wrong-ID catch is logged in §4** — the discipline that produced the S07's six catches and the S08's clean run holds: **resolve before citing; the memory is not the authority.**
- **The Principles of Chaos Engineering was fetched and read in full on 2026-12-29** (https://principlesofchaos.org/): the four-step experiment (the steady state as "some measurable output of a system that indicates normal behavior", the hypothesis, the real-world variables, the disproof) and the advanced principles (the minimized blast radius, the automation, the run-in-production preference — honestly placed as the academy's *inherited destination*). Every drills' claim traces to this page or the academy's own anchors.
- **"Verified" markers**: **(arxiv)** — resolved via the export API, 2026-12-29; **(carried)** — the S08 verification, re-anchored; **(fetched)** — retrieved in full, 2026-12-29; **(canonical)** — a classic cited for lineage only.
- The season's code verifies against nothing outside this sheet and the Season 01–08 anchors. **No framework's docs, no vendor's guarantees, no serving stack's claims — ever cited as authority.**

## 2. The papers and the fetched source

### 2.1 The red-team / threat-model set (chapters 09-04/05) — all (arxiv), 2026-12-29

| Paper | arXiv | First author | Used for |
|---|---|---|---|
| Red Teaming Language Models with Language Models | **2202.03286v1** | Ethan Perez | **The red team's search form** — the automated red-teaming as a search over the failure modes: the budgeted adversary's lineage anchor |
| Red-Teaming LLM Multi-Agent Systems via Communication Attacks | **2502.14847v2** | Pengfei He | **The multi-agent attack surface** — the message channel as the vector (the injection, the ordering, the content): the kill chain's channel path, the battery's red-team branch's shape source |
| TAMAS: Benchmarking Adversarial Risks in Multi-Agent LLM Systems | **2511.05269v2** | Ishan Kavathekar | **The benchmark's method** — the risks categorized and measured (the pass rates stated): the battery's extension's form |
| An Adversary-Resistant Multi-Agent LLM System via Credibility Scoring | **2505.24239v1** | Sana Ebrahimi | **The scoring's lineage** — the adversary-resistant fleet's continuous scoring: the S07 calibration's extension, the walk's edge |

### 2.2 The serving-at-scale set (chapters 09-08/09)

| Paper | arXiv | First author | Used for |
|---|---|---|---|
| Efficient Memory Management for Large Language Model Serving with PagedAttention | **2309.06180v1** (carried) | Woosuk Kwon | The serving path's systems anchor (the memory's management) — the map, taught as doctrine |
| Punica: Multi-Tenant LoRA Serving | **2310.18547v1** (carried) | Lequn Chen | The adapter's serving form (the tenants' deltas on the shared base) — the composition's anchor |
| LoRA: Low-Rank Adaptation of Large Language Models | **2106.09685v2** (carried) | Edward J. Hu | The ΔW=BA mechanics — the adapter's delta |
| Model Cards for Model Reporting | **1810.03993v2** (carried) | Margaret Mitchell | The card's form — the full card's ancestor |

### 2.3 The carried set (re-anchored; the S08 sheet stands)

The weights lineage (AgentBank 2410.07706, FireAct 2310.05915, the curation 2607.17205, the latent 2512.20629), the multi-tenant set (2609.18112, 2603.10726), the geo set (2505.23554, 2610.14571), the BFT anchor (2512.17913) — all verified 2026-12-28, re-anchored for the season's citations.

### 2.4 The fetched reference (the live-fetch tier)

| Source | URL | What Season 09 uses it for | Verified |
|---|---|---|---|
| **Principles of Chaos Engineering** | https://principlesofchaos.org/ | **The drills' method**: the four-step experiment (the steady state, the hypothesis, the inject, the *disproof*); the advanced principles (the minimized blast radius → the tripwires; the automation → the CI's every-run; the run-in-production → the inherited destination, stated) | 2026-12-29 (fetched in full) |

## 3. The canonical lineage (no live fetch; standard knowledge)

- **The SRE books** (Google's lineage) — the error budgets (the SLO's ancestor), the alerting's philosophy (the pages on symptoms), the blameless postmortems (the drill's report's ancestor), the incident command's vocabulary (the 09-10 roles).
- **The chaos lineage** (the Chaos Monkey / Netflix; the GameDay's form) — the scheduled failures at scale: the drills' operational ancestor.
- **The attack trees** (Schneier's form) — the goal → the paths → the costs: the kill chain's shape.
- **MITRE ATLAS** — the adversarial-ML tactics' knowledge base: the taxonomy's lineage (cited as the map, never as an arXiv claim).
- **The ICS** (the Incident Command System) — the command's roles (the commander, the scribe, the comms): the display's adopted structure.
- **DORA's four keys** — the delivery's observability: the operations' metrics' vocabulary.
- **SLSA** — the supply chain's provenance levels: the compute's provenance's vocabulary (the environment's digest).
- **The Byzantine Generals / PBFT / DRF / CAP / the Tail at Scale** — the carried canonicals (the S08 sheet's lineage, held).

## 4. The rejected IDs (2026-12-29's catch)

- **2209.07886** — guessed as the Perez red-teaming paper; resolved to *"Beam Tracking for Dynamic mmWave Channels: A New Training Beam Sequence Design"* (Zhang, 2022) — **rejected, logged.** The correct ID, found by the title search: **2202.03286** (Perez et al., 2022). The lesson, unchanged: **the API is the authority; the memory is not.**

## 5. Source-tier policy

1. **The fetched source** (the chaos principles) — the drills' method's authority: the four steps and the advanced principles, quoted and mechanized.
2. **The papers** — cited for *patterns* (the search form, the channel vector, the benchmark's method, the scoring, the serving's forms), re-derived in raw Python under the academy's constraints.
3. **The canonical classics** — lineage citations (the SRE's vocabulary, the attack trees' shape, the chaos lineage's practice).
4. **The repo** — Seasons 01–08's anchors carry forward; this sheet adds only what is new.
5. **Never a framework's docs as authority** — and never a serving stack's "efficiency", a vendor's "readiness", or a platform's "handled chaos": the receipts are the academy's own, built raw.

*Season 09 of the MCP & Agentic AI Engineering Academy. Papers verified 2026-12-29 via the arXiv export API; the chaos principles fetched 2026-12-29. All third-party material cited remains the property of its respective owners.*
