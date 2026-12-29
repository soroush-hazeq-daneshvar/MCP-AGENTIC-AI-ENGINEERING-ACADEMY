# Season 08 — Further Reading

> Season 08 curated secondary reading · Last updated: **2026-12-29** · Papers verified on arXiv **2026-12-28** (via the export API) · Position: every item below is *secondary* — the lessons cite only the verified primary set (`official-sources.md`)

## 1. Before chapters 08-01/02 — the distance and the budgets

| Reading | Link | Why it earns its slot |
|---|---|---|
| **The Tail at Scale** (Dean & Barroso, CACM 2013) | (canonical; the CACM archive) | The percentiles' doctrine the whole budget stands on: why the p99 is the fleet's experience, and why the median-tuned deadline times out its own tail. Read it *against* 08-02's four terms — the jitter allowance is this paper's argument, one term of arithmetic |
| **Designing Data-Intensive Applications** (Kleppmann, 2017) | (reference book) | The replication chapters (the leader/follower vocabulary, the read-your-writes) — the secondary anchor for 08-03's dial. Note again where the academy diverges: the single-board honesty vs. the book's multi-leader surveys — the divergence is the design |
| **The geo-scheduling papers** (Moore 2025; Topcu 2026) | https://arxiv.org/abs/2505.23554 · https://arxiv.org/abs/2610.14571 | The modern placement tension at the serving layer (the carbon vs. the SLO). Read one for the *form* of the tension — the academy's fleet-layer version (the placement's validator leg) is the same question, one boundary down |

## 2. Before chapters 08-03 — the quorums

| Reading | Link | Why |
|---|---|---|
| **The quorum protocol's classic literature** (the read/write quorums' lineage) | (canonical; any distributed-systems anthology) | The R+W>N arithmetic's home: the pigeonhole's application. The academy derives it in the lesson; the classic treatment is the full proof's depth |
| **CAP** (Brewer 2000; Gilbert & Lynch 2012) | (canonical) | The consistency-availability vocabulary for the dial's framing — read the *Perspectives* paper for the theorem's honest scope (the trade's terms, not the slogan) |
| **Jepsen's consistency analyses** (the public reports) | https://jepsen.io | The partition's discipline at industry scale — the same questions the geo battery scripts (the divergence vs. the unavailability), done to real databases. The season's "the local-board failover is the silent fork" is Jepsen's recurring finding, one boundary up |

## 3. Before chapters 08-04/05 — the liar and the tolerance

| Reading | Link | Why |
|---|---|---|
| **The Byzantine Generals Problem** (Lamport, Shostak & Pease, 1982) | (canonical; ACM TOPLAS) | The model's origin and the bound's proof — read it *before* 08-05's build: the paper's oral-messages phases are the two-phase vote's ancestor, and the paper's clarity about *tolerance* (deciding correctly despite faults) is the metadata's vocabulary |
| **PBFT** (Castro & Liskov, OSDI 1999) | (canonical; the OSDI archive) | The practical form: the leader's aggregation, the view changes, the certificates' verification — the optimization the academy's all-to-all build *notes* as the trade (the leader-trusting assumption stated) |
| **BFT Multi-Agent System for Healthcare** (Chadderwala, 2025) | https://arxiv.org/abs/2512.17913 | The LLM-era application: the gossip form of the same tolerance. Read it for the modern shape — the season's voting form is the same bound, different transport |

## 4. Before chapters 08-06/07 — the tenants and the fairness

| Reading | Link | Why |
|---|---|---|
| **Dominant Resource Fairness** (Ghodsi et al., NSDI 2011) | (canonical; the NSDI archive) | The fairness scheduler's shape: the max-min property's derivation — the academy's weighted queue is the delegation-scale form |
| **Token Latency Fairness** (Bali, 2026) | https://arxiv.org/abs/2609.18112 | The noisy neighbor's isolation as the latency SLO — the modern serving-layer form of the chapter's queue; read the abstract's framing against the SLA's typed refusal |
| **CacheSolidarity** (Pennas, 2026) | https://arxiv.org/abs/2603.10726 | The side channel's anatomy: the prefix-cache timing leak. Read it for the isolation's hardest test — and the honest limit the academy names (the production's countermeasures as the inherited class) |
| **Punica** (Chen, 2023) | https://arxiv.org/abs/2310.18547 | The multi-tenant LoRA serving: the tenants' adapters on the shared base — the chapter 09 adapter's tenant form, one layer up |

## 5. Before chapters 08-08/09/10 — the weights

| Reading | Link | Why |
|---|---|---|
| **LoRA** (Hu et al., 2021) | https://arxiv.org/abs/2106.09685 | The ΔW=BA mechanics' authority — read the method's section before the lab's hand-built demonstration: the rank-r arithmetic at 8×6 is the paper's at 4096×4096, the same mathematics |
| **Model Cards for Model Reporting** (Mitchell et al., 2018) | https://arxiv.org/abs/1810.03993 | The card's form: the intended use, the training data, the eval, the limits — read it as the *governance* document it became, not just the reporting form |
| **AgentBank** (Song et al., 2024) · **FireAct** (Chen et al., 2023) · **the curation study** (Han, 2026) | https://arxiv.org/abs/2410.07706 · …/2310.05915 · …/2607.17205 | The trajectory-to-weights map — the territory the constraint's line draws before. Read AgentBank for the scale, FireAct for the path, the curation study for the rails — then 08-08's honest line: the policy space's sufficiency, licensed by 2512.20629 |
| **Learning Evolving Latent Strategies without Fine-Tuning** (Tang et al., 2025) | https://arxiv.org/abs/2512.20629 | The license: the strategy evolution in latent memory — the season's own approach, stated by the literature |
| **The SLSA framework** | https://slsa.dev | The supply-chain provenance's vocabulary — the four-way pin's lineage (the levels' discipline, one boundary up) |

## 6. Before chapters 08-11/12 — the composition and the doctrine

| Reading | Link | Why |
|---|---|---|
| **Why Do Multi-Agent LLM Systems Fail?** (Cemri et al., 2025) | https://arxiv.org/abs/2503.13657 | (Carried from S06/S07, re-read here) the failure taxonomy the battery's branches map to — the composition's exam reads against it |
| **The chaos engineering lineage** (the practice's classics) | (canonical practice) | The *real-network drills* — the Season 09 assignment's form: the staged failures at the real deployment, the practice the logical clock cannot replace. Read one chaos report for the *method* (the hypothesis, the blast radius's declaration, the abort's criteria) |
| **The SRE workbook's postmortem chapters** (the Google lineage) | (reference book) | The composed forensic's human-side discipline: the merge's story is the postmortem *as data* — the workbook's chapters are the culture the chain automates |

## 7. The contrast set (read one "managed" platform's docs, once, critically)

The doctrine's standing exercise, third edition: read one geo-distributed database's "consistency" page or one managed agent platform's "reliability" page with the checklist v3 in hand. Mark which of the twenty questions the page *answers* (the honest form) and which it *waves* ("highly available", "self-healing", "AI-powered resilience" — the hiding form). The platform that answers the questions has stopped hiding; the one that cannot is a hiding place — and the buyer's checklist is the tool that tells them apart.

## 8. The deep background (optional, for the curious)

- The consensus literature's full depth: Paxos to Raft to the BFT protocols — the tolerance the season builds, at the production scale (the leader elections, the view changes, the epochs' full theory).
- The formal verification of distributed protocols (TLA+ and its lineage): the quorum's intersection and the vote's phases are the shapes the model checkers verify — the academy's tests are the executable form of the same discipline.
- The GPU-era serving systems' literature (the batching, the paged attention, the adapters' serving): the real weights' deployment's territory — the map the academy teaches as doctrine, at full depth for the curious.

*Season 08 of the MCP & Agentic AI Engineering Academy. Every arXiv link above was resolved via the export API on 2026-12-28; the canonicals are lineage citations. All third-party material remains the property of its respective owners.*
