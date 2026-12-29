# Season 08 — Official Sources

> Season 08 reference · Verification date: **2026-12-28** · Papers verified on **arXiv, 2026-12-28** (via the official export API — identifiers, titles, first authors, and abstracts confirmed; **zero wrong-ID catches this season**: every candidate resolved on the first query) · SDK pin: **none** — the season uses no SDK, no broker, no framework, no PyTorch, no numpy (the weights are pure Python) · The honest notes: the regions are simulated (the deterministic matrix), the liar is our own process (scripted), the tenants are fixtures, the weights are tiny — stated in every artifact

## 1. Verification protocol

- **Every arXiv identifier below was resolved via the export API on 2026-12-28**, with the titles, the first authorships, and (for the new anchors) the abstracts read and confirmed. The Season 07 protocol's six wrong-ID catches remain logged in the S07 sheet — the discipline that produced them holds: **resolve before citing.** This season's candidates all resolved on the first query (§4's empty rejection log).
- **The protocols carry over** (the S07 verification, 2026-12-28, stands): the MCP 2026-07-28 transports (T1–T6) and the A2A v1.0 enterprise facts (A1–A3). Season 08 makes **no new protocol claims** — the regional deployment uses the same transports, the same framing, the same header channel; the season's new machinery (the quorum, the vote, the seams, the gate) is the academy's own, built raw.
- **"Verified" markers**: **(arxiv)** — resolved via the export API, 2026-12-28; **(carried)** — the S07 verification, re-anchored; **(canonical)** — a classic cited for lineage only (no live fetch; standard bibliographic knowledge).
- The season's code verifies against nothing outside this sheet and the Season 01–07 anchors. **No framework's documentation is ever cited as authority; no broker's "guarantees"; no GPU vendor's "solutions."**

## 2. The papers (all verified via the export API, 2026-12-28)

### 2.1 The weights set (chapters 08-08/09/10)

| Paper | arXiv | First author | Used for |
|---|---|---|---|
| LoRA: Low-Rank Adaptation of Large Language Models | **2106.09685v2** | Edward J. Hu | **The ΔW=BA mechanics** — the frozen base, the rank-r adapter: chapter 09's hand-built demonstration's authority (the form at any scale) |
| Model Cards for Model Reporting | **1810.03993v2** | Margaret Mitchell | **The card's form** — the intended use, the training data, the eval's numbers, the known limits: chapter 10's diff's proxy |
| AgentBank: Towards Generalized LLM Agents via Fine-Tuning on 50000+ Interaction Trajectories | **2410.07706v1** (carried) | Yifan Song | The trajectory-for-capability map — the scale's anchor, taught as doctrine |
| FireAct: Toward Language Agent Fine-tuning | **2310.05915v1** (carried) | Baian Chen | The fine-tuning path — the map's method |
| A Systematic Evaluation of Trajectory Data Curation for LoRA Fine-Tuning of Language Models | **2607.17205v1** (carried) | Yunze Han | The curation's rails — the data's quality gates (07-10's insight, one substrate over) |
| Learning Evolving Latent Strategies for Multi-Agent Language Systems without Fine-Tuning | **2512.20629v3** (carried) | Wenlong Tang | The policy-space license — the contrast axis (the constraint's line, stated by the literature) |

### 2.2 The multi-tenant set (chapters 08-06/07)

| Paper | arXiv | First author | Used for |
|---|---|---|---|
| Punica: Multi-Tenant LoRA Serving | **2310.18547v1** | Lequn Chen | **The multi-tenant serving form** — the tenants' adapters on the shared base: the chapter 06's serving anchor, the chapter 09's adapter's tenant form |
| Token Latency Fairness: Performance Isolation for Multi-Tenant LLM Serving | **2609.18112v1** | Dev Bali | **The noisy neighbor's isolation** — the latency SLO's modern form: the fairness queue's anchor |
| CacheSolidarity: Preventing Prefix Caching Side Channels in Multi-Tenant LLM Serving Systems | **2603.10726v3** | Panagiotis Georgios Pennas | **The cross-tenant side channel** — the timing leak's shape: the isolation's hardest test, the honest limit's source |

### 2.3 The geo set (chapters 08-01/02)

| Paper | arXiv | First author | Used for |
|---|---|---|---|
| Sustainable Carbon-Aware and Water-Efficient LLM Scheduling in Geo-Distributed Cloud Datacenters | **2505.23554v1** | Hayden Moore | The geo-scheduling frame — the placement's modern context (the carbon angle cited honestly as out of scope) |
| Dissecting the Carbon-SLO Tension in Geo-Distributed LLM Serving | **2610.14571v1** | Burak Topcu | **The latency-vs-placement tension** — the SLO under distance: the budget's modern anchor |

### 2.4 The Byzantine set (chapters 08-04/05)

| Paper | arXiv | First author | Used for |
|---|---|---|---|
| Byzantine Fault-Tolerant Multi-Agent System for Healthcare: A Gossip Protocol | **2512.17913v1** (carried) | Nihir Chadderwala | The LLM-era BFT application — the build's anchor (the same tolerance, the voting form at the academy's scale) |

### 2.5 The canonical classics (lineage citations only)

| Reference | Status | Used for |
|---|---|---|
| Lamport, Shostak & Pease, "The Byzantine Generals Problem" (1982, ACM TOPLAS) | **(canonical)** | The model, the four shapes' ancestors, the bound's proof — the phases' origin |
| Castro & Liskov, "Practical Byzantine Fault Tolerance" (OSDI 1999) | **(canonical)** | The practical certificates' shape — the leader's aggregation's lineage (the optimization's trade) |
| Ongaro & Ousterhout, "Raft" (2014) / Lamport, "Paxos" (1998) | **(canonical)** | The consensus vocabulary — the leader's lineage (taught, not built) |
| Dean & Barroso, "The Tail at Scale" (CACM 2013) | **(canonical)** | The latency percentiles' doctrine — the jitter allowance's term |
| Brewer (2000); Gilbert & Lynch, "Perspectives on the CAP Theorem" (2012) | **(canonical)** | The consistency-availability vocabulary — the dial's framing |
| Ghodsi et al., "Dominant Resource Fairness" (NSDI 2011) | **(canonical)** | The fairness scheduler's shape — the queue's max-min property |
| Kleppmann, *Designing Data-Intensive Applications* (2017) | **(canonical, secondary)** | The replication's vocabulary — never the authority |
| The SLSA framework's provenance levels | **(canonical)** | The weights' pin's lineage — the supply chain's vocabulary |
| The backpropagation's classic derivation (the 1986 lineage) | **(canonical)** | The chain rule's application — the hand-written form's ancestor |

## 3. The protocols (carried — the S07 verification stands)

The MCP 2026-07-28 transports (stdio T1–T3, Streamable HTTP T4–T6) and the A2A v1.0 enterprise facts (A1–A3): verified 2026-12-28, per the S07 anchor sheet. Season 08 makes no new protocol claims — the regional fleet's wires are the same transports; the season's new machinery is built raw on the same contracts.

## 4. The rejected IDs (this season's log)

**None.** Every candidate in the season's plan (§1.1–1.4's 13 IDs) resolved on the first query — the verification's protocol (the export API, the title/author/abstract confirmation) ran clean. The S07 sheet's six catches remain the discipline's teaching; the empty log is the discipline's fruit, not its relaxation.

## 5. Source-tier policy

1. **The papers** — cited for *patterns* (the LoRA mechanics, the card's form, the fairness's shape, the side channel's warning, the BFT application), re-derived in raw Python under the academy's constraints.
2. **The canonical classics** — lineage citations (the pattern's history, not its implementation); the bound's full proof is the 1982 paper's; the academy derives the honest sketch.
3. **The repo** — Seasons 01–07's anchors carry forward; this sheet adds only what is new.
4. **Never a framework's docs as authority** — and never a GPU vendor's, a cloud's, or a serving stack's: the constraint is the teacher, and the ecosystem is taught as doctrine, never cited as the reason.

*Season 08 of the MCP & Agentic AI Engineering Academy. Papers verified 2026-12-28 via the arXiv export API. All third-party material cited remains the property of its respective owners.*
