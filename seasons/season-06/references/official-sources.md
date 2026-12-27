# Season 06 — Official Sources

> Season 06 reference · Verification date: **2026-12-27** · Protocols verified directly: the **MCP spec (2026-07-28 revision)** and the **A2A Protocol v1.0** · Papers verified on **arXiv, 2026-12-27** (via the official export API — titles, authorships, identifiers confirmed) · SDK pin: **none** — the season uses no SDK and no framework

## 1. Verification protocol

- **The protocols were fetched and read in full on 2026-12-27**: the MCP spec's tools page and the Tasks extension overview; the A2A protocol's home and core-concepts pages. Every protocol claim in Season 06 traces to a row in §2.
- **The papers were verified via arXiv's official export API on 2026-12-27** (`export.arxiv.org/api/query`): identifiers, titles, and first authorships confirmed for every row in §3. During verification, several candidate IDs were **rejected** — the papers at those IDs did not match the expected titles (2305.16903 is not AutoGen; 2404.19136 is not an agents paper; several other guesses resolved to unrelated physics papers). The rejected IDs appear nowhere in the season's materials. **Never cite an arXiv identifier without resolving it.**
- **"Verified" markers**: **(spec)** — fetched from modelcontextprotocol.io on 2026-12-27; **(a2a)** — fetched from a2a-protocol.org on 2026-12-27; **(arxiv)** — resolved via the arXiv export API on 2026-12-27; **(canonical)** — a classic reference cited for a pattern's lineage only (no live fetch attempted; standard bibliographic knowledge).
- The season's code verifies against nothing outside this sheet and the Season 01–05 anchors. **No framework's documentation is ever cited as authority** — the frameworks' papers are cited for their *patterns*, per the source-tier policy (§5).

## 2. The protocols

| Source | URL | What Season 06 uses it for | Verified |
|---|---|---|---|
| MCP spec 2026-07-28 — server/tools | https://modelcontextprotocol.io/specification/2026-07-28/server/tools | The tool-set invariants (MUST NOT vary per-connection; MAY vary by per-request authorization); deterministic ordering (prompt-cache friendliness); **the name-collision guidance and `serverInfo.name` non-uniqueness** (06-05's prefix rule); stateful tools via explicit handles (a handle is a name, not a capability); the protocol-error vs tool-execution-error split; annotations untrusted | 2026-12-27 (spec) |
| MCP Tasks extension | https://modelcontextprotocol.io/extensions/tasks/overview | The delegation primitive's study: `CreateTaskResult`/`taskId`, the status lifecycle (`working`, `input_required`, `completed`, `failed`, `cancelled`), the poll as default, `pollIntervalMs`, cooperative `tasks/cancel`, `tasks/update` for mid-flight input, capability negotiation in per-request `_meta` — hand-rolled in 06-02, no SDK | 2026-12-27 (spec) |
| A2A Protocol v1.0 (Linux Foundation / Agentic AI Foundation) | https://a2a-protocol.org/latest/ · https://a2a-protocol.org/latest/topics/key-concepts/ | The inter-agent communication study: Agent Cards (discovery), Task (the lifecycle's inter-agent form), Message/Part (the envelope's ancestor), Artifact (deliverables vs. chatter), `contextId`; the **opacity discipline** (no shared memory — everything arrives in a message); "MCP connects an agent to tools; A2A connects agents to agents" | 2026-12-27 (a2a) |
| Anthropic — Building Effective Agents | https://www.anthropic.com/engineering/building-effective-agents | The workflow/agent distinction; the workflow taxonomy (prompt chaining, routing, parallelization [sectioning/voting], orchestrator-workers, evaluator-optimizer); "find the simplest solution possible"; the ACI/poka-yoke tool guidance. Note the post's own banner: much has changed since Dec 2024 | 2026-12-27 (fetched) |
| Carry-over: MCP spec core, Ollama API | per the Season 02–05 anchors | The JSON-RPC discipline (correlation, error splits); the Ollama `/api/chat` contract (tools, tool_calls, `format`, options, stats) — re-confirmed 2026-12-26 in the Season 05 sheet | S01–S05 sheets |

## 3. The papers (all verified via the arXiv export API, 2026-12-27)

### 3.1 The orchestration and communication papers

| Paper | arXiv | First author | Used for |
|---|---|---|---|
| MetaGPT: Meta Programming for A Multi-Agent Collaborative Framework | 2308.00352 | Sirui Hong | 06-02: roles + SOPs as the coordination contract; the manager-employee decomposition discipline |
| HuggingGPT: Solving AI Tasks with ChatGPT and its Friends in Hugging Face | 2303.17580 | Yongliang Shen | 06-02: task decomposition; the model-as-router |
| CAMEL: Communicative Agents for "Mind" Exploration of Large Language Models | 2303.17760 | Guohao Li | 06-03: the role-playing turn-taking this chapter types |
| AutoGen: Enabling Next-Gen LLM Applications via Multi-Agent Conversation | 2308.08155 | Qingyun Wu | 06-03: the conversational multi-agent frame — patterns taught raw, never installed |

### 3.2 The memory and planning papers

| Paper | arXiv | First author | Used for |
|---|---|---|---|
| Generative Agents: Interactive Simulacra of Human Behavior | 2304.03442 | Joon Sung Park | 06-07: the memory stream; the recency/importance/relevance retrieval; reflection (consolidation) |
| MemGPT: Towards LLMs as Operating Systems | 2310.08560 | Charles Packer | 06-07: the memory hierarchy; paging as budget policy |
| Tree of Thoughts: Deliberate Problem Solving with Large Language Models | 2305.10601 | Shunyu Yao | 06-06: the branch-and-select idea, bounded by the budget mathematics |
| Describe, Explain, Plan and Select (DEPS) | 2302.01560 | Zihao Wang | 06-06: the explain-then-replan loop (the cascade's context rule) |
| Plan-and-Solve Prompting | 2305.04091 | Lei Wang | (verified in Season 05) 06-06: the flat decomposition the tree recurses |

### 3.3 The blackboard papers

| Paper | arXiv | First author | Used for |
|---|---|---|---|
| Exploring Advanced LLM Multi-Agent Systems Based on Blackboard Architecture | 2507.01701 | Bochen Han | 06-04: the blackboard's LLM revival |
| LLM-Based Multi-Agent Blackboard System for Information Discovery in Data Science | 2510.01285 | Alireza Salemi | 06-04: the information-discovery use case |

### 3.4 The consensus and evaluation papers

| Paper | arXiv | First author | Used for |
|---|---|---|---|
| Improving Factuality and Reasoning through Multiagent Debate | 2305.14325 | Yilun Du | 06-08: the debate pattern — implemented typed, bounded, evidence-priced |
| More Agents Is All You Need | 2402.05120 | Junyou Li | 06-08: the sampling-and-voting baseline and its conditions |
| Why Do Multi-Agent LLM Systems Fail? | 2503.13657 | Mert Cemri | The season's diagnostic backbone: the 3-category, 150+-failure-point taxonomy — read as both the failure map (06-01) and the attack map (06-10) |
| SWE-bench: Can Language Models Resolve Real-World GitHub Issues? | 2310.06770 | Carlos E. Jimenez | 06-09: outcome-grounded grading against executable ground truth |
| τ-bench: A Benchmark for Tool-Agent-User Interaction in Real-World Domains | 2406.12045 | Shunyu Yao | 06-09: reliability as a distribution — `pass^k` |
| GAIA: a benchmark for General AI Assistants | 2311.12983 | Grégoire Mialon | 06-09: leveled evaluation (the L1/L2/L3 suite design) |
| AgentBench: Evaluating LLMs as Agents | 2308.03688 | Xiao Liu | 06-09: the multi-environment battery; breadth against overfit |
| AgentTuning: Enabling Generalized Agent Abilities for LLMs | 2310.12823 | Aohan Zeng | 06-09/12: trajectory data's value (the training-side complement — cited as the map for Season 07's learning limit, not a method used) |

### 3.5 The canonical classics (lineage citations only)

| Reference | Status |
|---|---|
| Erman, Hayes-Roth, Lesser & Reddy, "The Hearsay-II Blackboard Model of Problem Solving" (1980) | **(canonical)** — the blackboard architecture's origin; cited for lineage, never for page-level claims |
| Erol, Hendler & Nau, "HTN Planning: Complexity and Expressivity" (AAAI-94, 1994) | **(canonical)** — the HTN formalism; 06-06's "governed HTN" statement is the honest delta from it |

## 4. The rejected IDs (the verification protocol's catches)

During source verification, these candidate identifiers were resolved via the export API and **found not to match the expected papers** — they are excluded from every Season 06 artifact: 2305.16903 (a submodular optimization paper, *not* AutoGen), 2404.19136, 2407.18926, 2407.21145, 2409.04121 (as guessed — an unrelated physics paper), 1811.03373, 1812.02947, 1705.09628, 2408.14864, 2407.17785, 2405.19337, 2505.13406, 2510.12763, 2510.20585, 2109.11094 (all resolving to unrelated papers). The lesson is the protocol's: **resolve before citing; the API is the authority, the memory is not.**

## 5. Source-tier policy

1. **The protocols** (MCP, A2A) — the wire-level authority for every shape the season hand-rolls. Immutable in intent; the pinned revision (2026-07-28) and version (v1.0) are the season's contract.
2. **The papers** — cited for *patterns*, with the patterns re-derived in raw Python under the season's constraints (offline, deterministic, no frameworks). A paper's benchmark numbers are never cited as claims about *this* system.
3. **The canonical classics** — lineage citations: the pattern's history, not its implementation.
4. **The repo** — Seasons 01–05's anchors carry forward; this sheet adds only what is new.
5. **Never a framework's docs as authority** — the frameworks' *papers* (AutoGen, MetaGPT) appear in tier 2; their documentation appears nowhere.

*Season 06 of the MCP & Agentic AI Engineering Academy. Protocols and papers verified 2026-12-27. All third-party material cited remains the property of its respective owners.*
