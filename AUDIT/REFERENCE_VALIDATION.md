# Reference Validation

**Reconciled:** 2027-01-01 · **Branch:** `main` (the audit branch `audit/2026-12-comprehensive` was merged to main and deleted) · the audit was performed 2026-12-29 against the then-baseline `298f6d4`; its findings were remediated and merged as commits `2ae3262`–`79df22a` · **Method:** every unique arXiv identifier cited anywhere in `seasons/` and `curriculum/` was queried live against the official arXiv export API (`export.arxiv.org/api/query?id_list=...`) on the audit date. Titles below are the API's returned titles. No identifier was accepted without resolution.

## 1. arXiv citations: 47 cited, 47 resolved, 0 fabricated

| arXiv ID | Live title (arXiv API) | Cited in (files) |
|---|---|---|
| [1706.03762](https://arxiv.org/abs/1706.03762) | Attention Is All You Need | curriculum, season-01 (4 files) |
| [1810.03993](https://arxiv.org/abs/1810.03993) | Model Cards for Model Reporting | season-08 (1 file) |
| [2005.11401](https://arxiv.org/abs/2005.11401) | Retrieval-Augmented Generation for Knowledge-Intensive NLP Tasks | season-01 (1 file) |
| [2106.09685](https://arxiv.org/abs/2106.09685) | LoRA: Low-Rank Adaptation of Large Language Models | season-08 (1 file) |
| [2202.03286](https://arxiv.org/abs/2202.03286) | Red Teaming Language Models with Language Models | season-09 (1 file) |
| [2205.14135](https://arxiv.org/abs/2205.14135) | FlashAttention: Fast and Memory-Efficient Exact Attention with IO-Awareness | season-01 (1 file) |
| [2210.03629](https://arxiv.org/abs/2210.03629) | ReAct: Synergizing Reasoning and Acting in Language Models | season-05 (8 files) |
| [2302.01560](https://arxiv.org/abs/2302.01560) | Describe, Explain, Plan and Select: Interactive Planning with Large Language Models Enables Open-World Multi-Task Agents | season-06 (1 file) |
| [2303.11366](https://arxiv.org/abs/2303.11366) | Reflexion: Language Agents with Verbal Reinforcement Learning | season-05 (5 files) |
| [2303.17580](https://arxiv.org/abs/2303.17580) | HuggingGPT: Solving AI Tasks with ChatGPT and its Friends in Hugging Face | season-06 (1 file) |
| [2303.17760](https://arxiv.org/abs/2303.17760) | CAMEL: Communicative Agents for "Mind" Exploration of Large Language Model Society | season-06 (2 files) |
| [2304.03442](https://arxiv.org/abs/2304.03442) | Generative Agents: Interactive Simulacra of Human Behavior | season-06 (2 files) |
| [2305.04091](https://arxiv.org/abs/2305.04091) | Plan-and-Solve Prompting: Improving Zero-Shot Chain-of-Thought Reasoning by Large Language Models | season-05 (5 files) |
| [2305.10601](https://arxiv.org/abs/2305.10601) | Tree of Thoughts: Deliberate Problem Solving with Large Language Models | season-06 (2 files) |
| [2305.14325](https://arxiv.org/abs/2305.14325) | Improving Factuality and Reasoning in Language Models through Multiagent Debate | season-06 (2 files) |
| [2307.03172](https://arxiv.org/abs/2307.03172) | Lost in the Middle: How Language Models Use Long Contexts | season-01 (1 file) |
| [2308.00352](https://arxiv.org/abs/2308.00352) | MetaGPT: Meta Programming for A Multi-Agent Collaborative Framework | season-06 (3 files) |
| [2308.03688](https://arxiv.org/abs/2308.03688) | AgentBench: Evaluating LLMs as Agents | season-06 (2 files) |
| [2308.08155](https://arxiv.org/abs/2308.08155) | AutoGen: Enabling Next-Gen LLM Applications via Multi-Agent Conversation | season-06 (2 files) |
| [2309.06180](https://arxiv.org/abs/2309.06180) | Efficient Memory Management for Large Language Model Serving with PagedAttention | season-09 (1 file) |
| [2310.06770](https://arxiv.org/abs/2310.06770) | SWE-bench: Can Language Models Resolve Real-World GitHub Issues? | season-06 (2 files) |
| [2310.08560](https://arxiv.org/abs/2310.08560) | MemGPT: Towards LLMs as Operating Systems | season-06 (2 files) |
| [2310.12823](https://arxiv.org/abs/2310.12823) | AgentTuning: Enabling Generalized Agent Abilities for LLMs | season-06 (2 files) |
| [2310.18547](https://arxiv.org/abs/2310.18547) | Punica: Multi-Tenant LoRA Serving | season-08, season-09 (2 files) |
| [2311.12983](https://arxiv.org/abs/2311.12983) | GAIA: a benchmark for General AI Assistants | season-06 (2 files) |
| [2402.05120](https://arxiv.org/abs/2402.05120) | More Agents Is All You Need | season-06 (2 files) |
| [2406.12045](https://arxiv.org/abs/2406.12045) | $τ$-bench: A Benchmark for Tool-Agent-User Interaction in Real-World Domains | season-06 (2 files) |
| [2410.07706](https://arxiv.org/abs/2410.07706) | AgentBank: Towards Generalized LLM Agents via Fine-Tuning on 50000+ Interaction Trajectories | season-07, season-08 (2 files) |
| [2502.14847](https://arxiv.org/abs/2502.14847) | Red-Teaming LLM Multi-Agent Systems via Communication Attacks | season-09 (1 file) |
| [2503.13657](https://arxiv.org/abs/2503.13657) | Why Do Multi-Agent LLM Systems Fail? | season-06, season-07, season-08 (8 files) |
| [2505.23554](https://arxiv.org/abs/2505.23554) | Sustainable Carbon-Aware and Water-Efficient LLM Scheduling in Geo-Distributed Cloud Datacenters | season-08 (1 file) |
| [2505.24239](https://arxiv.org/abs/2505.24239) | An Adversary-Resistant Multi-Agent LLM System via Credibility Scoring | season-09 (1 file) |
| [2507.01078](https://arxiv.org/abs/2507.01078) | yProv4ML: Effortless Provenance Tracking for Machine Learning Systems | season-10 (1 file) |
| [2507.01701](https://arxiv.org/abs/2507.01701) | Exploring Advanced LLM Multi-Agent Systems Based on Blackboard Architecture | season-06 (2 files) |
| [2509.18415](https://arxiv.org/abs/2509.18415) | Context Lineage Assurance for Non-Human Identities in Critical Multi-Agent Systems | season-07 (1 file) |
| [2510.01285](https://arxiv.org/abs/2510.01285) | LLM-Based Multi-Agent Blackboard System for Information Discovery in Data Science | season-06 (1 file) |
| [2511.05269](https://arxiv.org/abs/2511.05269) | TAMAS: Benchmarking Adversarial Risks in Multi-Agent LLM Systems | season-09, season-10 (2 files) |
| [2512.17913](https://arxiv.org/abs/2512.17913) | Byzantine Fault-Tolerant Multi-Agent System for Healthcare: A Gossip Protocol Approach to Secure Medical Message Propagation | season-07, season-08 (2 files) |
| [2512.20629](https://arxiv.org/abs/2512.20629) | Learning Evolving Latent Strategies for Multi-Agent Language Systems without Model Fine-Tuning | season-07, season-08 (2 files) |
| [2603.10726](https://arxiv.org/abs/2603.10726) | CacheSolidarity: Preventing Prefix Caching Side Channels in Multi-Tenant LLM Serving Systems | season-08, season-09 (2 files) |
| [2608.07786](https://arxiv.org/abs/2608.07786) | Who Built This Model? Tracing LLM Lineage via Spectral Fingerprints in Weight Space | season-10 (1 file) |
| [2608.30387](https://arxiv.org/abs/2608.30387) | Attesting Outputs and Delegation Ancestry in Multi-Agent AI Systems | season-07 (1 file) |
| [2609.18112](https://arxiv.org/abs/2609.18112) | Token Latency Fairness: Performance Isolation for Multi-Tenant LLM Serving | season-08, season-09 (2 files) |
| [2610.14571](https://arxiv.org/abs/2610.14571) | Dissecting the Carbon-SLO Tension in Geo-Distributed LLM Serving | season-08 (1 file) |
| [2610.39109](https://arxiv.org/abs/2610.39109) | PCM: A Proof-Carrying Message Protocol for Verifiable Multi-Agent Communication | season-07 (1 file) |
| [2612.13716](https://arxiv.org/abs/2612.13716) | SCRIBE: A Source-Cumulative Retrospective Incident-Briefing Engine for Automated Postmortem Generation | season-10 (1 file) |
| [2612.21360](https://arxiv.org/abs/2612.21360) | PostScore: Measuring Incident Postmortem Quality and Its Relationship to Future Incident Rates | season-10 (1 file) |

**Verdict: PASS.** All 47 identifiers resolve on arXiv and the load-bearing title/subject pairs (checked individually for the S05 agent papers, the S10 evidence/provenance papers, and the S01 transformer papers) match the curriculum's stated use of each source.

## 2. Non-arXiv references (existence + role verification, this audit)

| Host / source | Role in curriculum | Live check (2026-12-29) | Verdict |
|---|---|---|---|
| `modelcontextprotocol.io/specification/2026-07-28` | The MCP spec revision taught throughout | HTTP 200; stdio page carries the SIGTERM ladder + newline framing; Streamable HTTP page carries `MCP-Protocol-Version` (16×), `text/event-stream` (12×), Origin validation | PASS |
| GitHub `modelcontextprotocol/modelcontextprotocol` repo | The spec's durable source (S02's verification method) | Repo exists (API 200); S02 records the exact git tree SHA used | PASS |
| `py.sdk.modelcontextprotocol.io` | Python SDK docs | HTTP 200 | PASS |
| `ts.sdk.modelcontextprotocol.io` | TypeScript SDK docs | HTTP 200 | PASS |
| `a2a-protocol.org` | A2A protocol | HTTP 200 | PASS |
| `docs.ollama.com` + `github.com/ollama/ollama/blob/main/docs/api.md` | Ollama API contract | HTTP 200 | PASS |
| Sedona Conference site (S10's legal-lineage citation) | Canonical lineage only — logged as unreachable (HTTP 522, two attempts, 2026-12-29) in S10's register | Not fetched; the register logs the failure honestly and does not cite it as a fetched source | PASS (honest) |

## 3. Standards and library documentation

The curriculum's dominant non-arXiv citations are IETF datatracker/RFC-editor (RFCs cited by number), `docs.python.org`, `docs.pydantic.dev`, `docs.pytest.org`, `www.encode.io` (httpx), `json-schema.org`, `www.jsonrpc.org`, `kubernetes.io`, `opentelemetry.io`, `www.typescriptlang.org`, `docs.rs`. These are stable, canonical locations and are cited for features (not versions) except where the register pins a version (`mcp` SDK 2.4.0, spec revision 2026-07-28). No dead or invented documentation hosts were found in the citation scan.

## 4. Internal reference integrity

- Per-season `references/official-sources.md` registers exist for all ten seasons, each with a verification date and the honest-failure log. This is the academy's own source-validation policy, executed.
- **20 dangling relative links** (all wrong-depth `../` paths, targets exist) — see VALIDATION_RESULTS.md for the list and REMEDIATION_LOG.md for the fixes. Not citation fabrication; path arithmetic errors.

## 5. Verdict

**The reference discipline is the strongest dimension of this repository.** Every external claim checked by this audit — 47/47 arXiv identifiers, the spec revision and its transport pages, the SDK doc hosts, the Ollama contract — resolves and matches its stated use. The defects in this class are all in the *planning documents* (roadmap/README describing unbuilt content), remediated separately.
