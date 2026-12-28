# Season 07 — Further Reading

> Season 07 curated secondary reading · Last updated: 2026-12-28 · Papers verified on arXiv 2026-12-28 · Runtime contract: the MCP 2026-07-28 transports + the A2A v1.0 enterprise model · Position: every item below is *secondary* — the lessons cite only the verified primary set (`official-sources.md`)

## 1. Before chapter 07-01 — the boundary's mindset

| Reading | Link | Why it earns its slot |
|---|---|---|
| **Time, Clocks, and the Ordering of Events in a Distributed System** (Lamport, 1978, CACM) | (canonical; any anthology) | The causality-without-shared-time insight the whole season stands on: the links over the clocks is this paper's thesis, one boundary up. Read it for the *shape* of the argument — the partial order that precedes any timestamp |
| **Designing Data-Intensive Applications** (Kleppmann, 2017) | (reference book) | The distributed-state chapters (the epochs, the single-writer, the log-structured reconstruction): the vocabulary the season uses, at book length. Read chapters 5–9 alongside 07-05/06 — and note where the academy's single-board honesty diverges from the book's replication chapters (the divergence is the design) |
| **The fallacies of distributed computing** (the classic eight) | (canonical folklore) | "The network is reliable; latency is zero; bandwidth is infinite..." — the eight assumptions 07-01's audit formalizes. Read them as the audit's checklist's ancestors |

## 2. Before chapters 07-02/03 — the wire and the delivery

| Reading | Link | Why |
|---|---|---|
| **The MCP stdio + Streamable HTTP pages** (the 2026-07-28 revision) | https://modelcontextprotocol.io/specification/2026-07-28/basic/transports/stdio · …/streamable-http | The primary sources — read them *before* the secondary material: the framing rules, the ladder, the header mirror are the lab's own specifications (fetched 2026-12-28) |
| **The exactly-once folklore debates** (the classic discussions) | (canonical folklore) | The "exactly-once delivery" myth's anatomy: the ack-can-always-be-lost argument, the effects-vs-delivery distinction. Read *against* 07-03's trilemma: the folklore says "impossible"; the season says "possible for *effects*, and here is the machinery" |
| **Jepsen's distributed-systems analyses** (the public reports) | https://jepsen.io | The crash-and-partition discipline at industry scale: the failure injection the season's battery scripts, done to real databases. Read one analysis (any) for the *method* — the causal assertions, the failure classes, the honest scope statements (the season's metadata is Jepsen's honesty, one boundary up) |

## 3. Before chapters 07-04/05/06 — the supervision and the state

| Reading | Link | Why |
|---|---|---|
| **The Byzantine Generals Problem** (Lamport, Shostak & Pease, 1982, ACM TOPLAS) | (canonical) | The faulty-general model: read it *before* 07-09's honest-ceiling section — the ⌊(N−1)/3⌋ bound is the tolerance the season names and inherits, and the paper's clarity about what tolerance *means* (deciding correctly despite faults, not detecting them) is the distinction the metadata encodes |
| **BFT Multi-Agent System for Healthcare** (Chadderwala, 2025) | https://arxiv.org/abs/2512.17913 | The LLM-era application of the BFT frame: where the classic meets the agents. Read it for the honest ceiling's modern shape — the gossip protocol's tolerance is Season 08's inheritance, stated in the literature |
| **The supervision patterns** (the Erlang/OTP lineage) | (canonical lineage) | The "let it crash" philosophy: 07-04's restart-as-repair-rung is OTP's supervisor, one boundary up. Read the OTP design principles for the *bands'* ancestors (the restart intensity, the escalation) — and note where the academy's write-ahead discipline adds what OTP's trees never had (the durable intent + the arbiter) |

## 4. Before chapters 07-07/08 — the trust boundary

| Reading | Link | Why |
|---|---|---|
| **A2A Enterprise Features** (the spec's page) | https://a2a-protocol.org/latest/topics/enterprise-ready/ | The primary source (fetched 2026-12-28): the header-carried credentials, the per-skill scopes, the gatekeeper duty, the least-privilege MUST. Read it *with* 07-07/08's builds — the season implements its model, raw |
| **PCM: A Proof-Carrying Message Protocol** (Ghosh, 2026) | https://arxiv.org/abs/2610.39109 | The claim-verification gap, named precisely: "when one AI agent tells another 'the tests passed,' the receiver has only the sender's word." Read it for the gap's anatomy — the season's three layers are the closable parts, and the residue's labeling is the honest remainder |
| **Attesting Outputs and Delegation Ancestry** (Liu, 2026) | https://arxiv.org/abs/2608.30387 | The post-incident forensics across independently operated deployers: which deployer, whose delegation. Read it for the attested card's lineage — the season's simplified attestation is this paper's question, at the academy's scale |
| **Context Lineage Assurance** (Malkapuram, 2025) | https://arxiv.org/abs/2509.18415 | The non-human-identity trust frame: read it for the per-party discipline's literature anchor |

## 5. Before chapters 07-09/10/11 — the battery, the learning, the team

| Reading | Link | Why |
|---|---|---|
| **Why Do Multi-Agent LLM Systems Fail?** (Cemri et al., 2025) | https://arxiv.org/abs/2503.13657 | (Carried from Season 06, re-read here) the failure taxonomy the battery's branches map to — read it *against* 07-09's tree: the delivery and process branches are the taxonomy's categories, one boundary up |
| **AgentBank** (Song et al., 2024) · **FireAct** (Chen et al., 2023) · **The curation study** (Han et al., 2026) | https://arxiv.org/abs/2410.07706 · …/2310.05915 · …/2607.17205 | The trajectory-for-weights lineage: the map 07-10 teaches as doctrine. Read AgentBank for the scale (50k trajectories), FireAct for the path, and the curation study for the quality question — then read 07-10's honest line: the constraint draws before the territory |
| **Learning Evolving Latent Strategies without Fine-Tuning** (Tang et al., 2025) | https://arxiv.org/abs/2512.20629 | **The license**: strategy evolution in latent memory, not parameters. Read it as the season's own approach, stated by the literature — the policy space is not a compromise; it is a result |
| **The SRE workbook's postmortem chapters** (the Google lineage) | (reference book) | The honest postmortem's form: the merged chain's story (07-06/11) is the postmortem *as data* — read the workbook's chapters for the human-side discipline the chain automates |

## 6. The contrast set (read one "managed" platform's docs, once, critically)

The season never cites platform documentation as authority — but the contrast is educational: read one message broker's "delivery guarantees" page or one service mesh's "reliability" page with 07-12's questions in hand. Mark which semantics are *named per message class* (the honest form) and which are a single adjective ("guaranteed" — the hiding form); which retry bounds are *configurable and visible* and which are "handled"; whether the split-brain's answer is a *design statement* or a "highly available" checkbox. The exercise is the doctrine's: the platform that answers the questions has stopped hiding; the one that cannot is a hiding place.

## 7. The deep background (optional, for the curious)

- The consensus literature's lineage: Paxos to Raft to the BFT protocols — the tolerance the season inherits, at full depth (Season 08's reading list).
- The formal verification of distributed protocols (TLA+ and its lineage): the merge's causal sort and the epoch protocol are the shapes the model checkers verify — the academy's tests are the executable form of the same discipline.
- The supply-chain security lineage (the SLSA framework and its ancestors): the card's pinning is the software-supply-chain discipline applied to the agent boundary — read SLSA's provenance levels for the attestation's vocabulary, one boundary up.

*Season 07 of the MCP & Agentic AI Engineering Academy. Every arXiv link above was resolved via the export API on 2026-12-28; the canonicals are lineage citations. All third-party material remains the property of its respective owners.*
