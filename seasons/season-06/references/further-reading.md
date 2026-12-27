# Season 06 — Further Reading

> Season 06 curated secondary reading · Last updated: 2026-12-27 · Papers verified on arXiv 2026-12-27 · Runtime contract: the Ollama API (Season 01 register) · Position: every item below is *secondary* — the season's lessons cite only the verified primary set (`official-sources.md`)

## 1. Before chapter 06-01 — the decision

| Reading | Link | Why it earns its slot |
|---|---|---|
| **Building Effective Agents** (Anthropic, engineering post, 2024-12-19) | https://www.anthropic.com/engineering/building-effective-agents | The simplicity doctrine from a production team: "find the simplest solution possible" and the workflow taxonomy are the decision chapter's backbone. Read it *with* its own caveat — the post is dated, and the field's tooling has moved; the patterns are the durable part |
| **Why Do Multi-Agent LLM Systems Fail?** (Cemri et al., 2025) | https://arxiv.org/abs/2503.13657 | Read it before building anything multi-agent: the taxonomy is the season's diagnostic backbone, and its largest category (specification) is the one the typed envelopes exist to prevent. Note its empirical base (framework-built systems) — which is partly the point: the failures cluster where the seams are hidden |
| **More Agents Is All You Need** (Li et al., 2024) | https://arxiv.org/abs/2402.05120 | The naive scaling baseline: read it *against* the season's four-buys test — sampling-and-voting works when its two conditions hold, and the chapter's correlated-error guard exists because they often don't in agent teams |

## 2. Before chapters 06-02/06-03 — the supervisor and the channel

| Reading | Link | Why |
|---|---|---|
| **MetaGPT** (Hong et al., 2023) | https://arxiv.org/abs/2308.00352 | The SOP-as-contract idea: the paper's "standardized operating procedures" are the closest literature analogue to the typed delegation. Note how far the paper's coding-benchmark tasks are from a fleet of servers — the *pattern* transfers, the domain does not |
| **AutoGen** (Wu et al., 2023) | https://arxiv.org/abs/2308.08155 | The conversational frame: read it as the pattern inventory this season *types* (its "group chat" manager is the supervisor's cousin). Resist the library — the paper's value is the taxonomy of conversation patterns |
| **CAMEL** (Li et al., 2023) | https://arxiv.org/abs/2303.17760 | The role-inception prompting that 06-03 turns into typed acts. The paper's untyped free-text turns are precisely what the envelope's validators reject — read it as the "before" picture |
| **The A2A Protocol** (specification) | https://a2a-protocol.org/latest/specification/ | Not a paper — the inter-agent wire discipline. Read the Task and Message object definitions alongside 06-02/06-03's hand-rolled shapes: the near-identity is the point (your contracts are protocol-shaped, ready for the boundary) |

## 3. Before chapters 06-04/06-07 — the board, the tree, the memory

| Reading | Link | Why |
|---|---|---|
| **Hearsay-II** (Erman et al., 1980 — via any AI-history anthology) | (canonical; no arXiv) | The blackboard's origin story: the speech-recognition problem that produced the control-component insight ("who works next is a decision with state"). Read for the architecture's *reasons*, which have not changed in 45 years |
| **Exploring Advanced LLM Multi-Agent Systems Based on Blackboard Architecture** (Han et al., 2025) | https://arxiv.org/abs/2507.01701 | The revival: what changes when the knowledge sources are LLM agents. Compare its board design with 06-04's — note where lineage and projections appear (or don't) |
| **Tree of Thoughts** (Yao et al., 2023) | https://arxiv.org/abs/2305.10601 | The branching idea 06-06 bounds to one probe. Read the full search machinery to appreciate *why* the bound exists: unbounded search is the runaway that budget inheritance prevents |
| **Generative Agents** (Park et al., 2023) | https://arxiv.org/abs/2304.03442 | The memory chapter's anchor, and the best-written paper in the set: the three-factor retrieval and reflection are stated with unusual clarity. The simulated-town framing is charming and irrelevant — the memory architecture is the durable part |
| **MemGPT** (Packer et al., 2023) | https://arxiv.org/abs/2310.08560 | The OS metaphor that makes the hierarchy tractable. Read the paging design against 06-07's budget-policy version: the same idea, re-derived under token accounting instead of process semantics |

## 4. Before chapters 06-08/06-09 — consensus and evaluation

| Reading | Link | Why |
|---|---|---|
| **Multiagent Debate** (Du et al., 2023) | https://arxiv.org/abs/2305.14325 | The debate pattern's origin. Read it *critically* with 06-08's honest caveat in mind: debate amplifies articulateness, and the paper's own analysis of *when* debate helps is the useful part — not the headline effect |
| **SWE-bench** (Jimenez et al., 2023) | https://arxiv.org/abs/2310.06770 | The grading discipline: executable ground truth. The harness's task family is this paper's insight, miniaturized to a fleet simulator |
| **τ-bench** (Yao et al., 2024) | https://arxiv.org/abs/2406.12045 | The reliability distribution: `pass^k` is the single most transferable metric idea in the evaluation literature. Read the tool-agent-user triangle design — the simulated user is 06-09's seeded variation, one level up |
| **GAIA** (Mialon et al., 2023) | https://arxiv.org/abs/2311.12983 | The leveling discipline. Its L1/L2/L3 structure is the suite design in 06-09; its "deceptively simple for AI, hard for humans" framing calibrates expectations honestly |
| **AgentBench** (Liu et al., 2023) | https://arxiv.org/abs/2308.03688 | Breadth: the multi-environment battery. The overfit-to-one-suite failure it exists to catch is exactly what 06-09's per-type deltas watch for |
| **AgentTuning** (Zeng et al., 2023) | https://arxiv.org/abs/2310.12823 | The training-side complement: read it at Season 07's threshold — trajectory data's value is real, and *un-audited training is unauditable decision-making* (06-12's most dangerous quiet fix). The paper maps the territory; the season's records doctrine is the price of entry |

## 5. The contrast set (read one framework's docs, once, critically)

The season never cites framework documentation as authority — but the *contrast* is educational, once: read one framework's multi-agent guide (any of them) with the twelve questions in hand, and mark which seams it hides (the delegation's schema? the marks' chain? the bounds' config? the records' ownership?). The exercise is 06-12's: a framework that answers all twelve has stopped hiding — at which point it is a library of patterns you built this season. The contrast reading's purpose is calibration, not procurement.

## 6. The deep background (optional, for the curious)

- The HTN lineage: Erol, Hendler & Nau 1994 (complexity/expressivity) and the classical planning literature it sits in — 06-06's "governed HTN" statement is the honest delta: the model as the method library, bounded by types.
- The speech-act tradition (Searle; the FIPA-ACL lineage in multi-agent systems): the philosophical root of 06-03's act taxonomy — the agents literature formalized it decades before LLMs; the LLM version's contribution is the *typing* under token budgets.
- The distributed-systems classics (Lamport's time and state; the exactly-once folklore): 06-03's "no exactly-once mythology" and Season 07's distribution chapter inherit this whole tradition — the `message_id` exists from day one for exactly this reason.

*Season 06 of the MCP & Agentic AI Engineering Academy. Every arXiv link above was resolved via the export API on 2026-12-27; the classics are lineage citations. All third-party material remains the property of its respective owners.*
