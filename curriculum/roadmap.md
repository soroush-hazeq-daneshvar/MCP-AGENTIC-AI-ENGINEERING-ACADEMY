# Academy Roadmap

**Baseline:** ecosystem verified 2026-12-19 · **Pacing model:** ~800 total hours · **Progression:** gated by explicit approval after each season

---

## Pacing scenarios

| Commitment | Weekly hours | Total duration |
|---|---|---|
| Sustainable | 8 h/week | ≈ 24 months |
| Focused | 15 h/week | ≈ 13 months |
| Intensive | 20 h/week | ≈ 10 months |

Estimates include lessons, labs, exercises, projects, and assessments.

---

## SEASON 01 — Software, AI and LLM Foundations (14 chapters, 70–90 h)

| Code | Chapter | Lab |
|---|---|---|
| 01-01 | Protocols, APIs, and System Boundaries | — (exercises) |
| 01-02 | Data Serialization: JSON and JSON Schema | lab-01-02 |
| 01-03 | JSON-RPC 2.0 | lab-01-03 |
| 01-04 | HTTP and Transport Fundamentals | lab-01-04 |
| 01-05 | Concurrency, Parallelism, and Asynchronous Execution Models | lab-01-05 |
| 01-06 | Python asyncio Engineering | lab-01-06 |
| 01-07 | TypeScript/Node.js Asynchronous Engineering | typescript/async-ts-lab |
| 01-08 | Rust Foundations and Async with Tokio | rust/async-rust-lab |
| 01-09 | AI, ML, and Deep Learning: An Engineer's Map | lab-01-09 |
| 01-10 | Neural Networks and the Transformer | lab-01-10 |
| 01-11 | Tokens, Tokenization, and Context Windows | lab-01-11 |
| 01-12 | Embeddings, Vector Similarity, and a RAG Primer | lab-01-12 |
| 01-13 | LLM Inference Engineering | lab-01-13 |
| 01-14 | Function Calling, Structured Outputs, and Tool Use | lab-01-14 |

**Project:** *Ops Assistant* — local read-only CLI over Ollama (`llama3.2`) with Pydantic structured outputs and a manually implemented tool-calling loop (no framework, no MCP SDK).

**Exit criteria:** quizzes ≥ 80 average; season exam ≥ 80; project tests pass offline; every notebook executes headlessly.

---

## SEASON 02 — MCP Architecture and Official Specifications (12 chapters, 55–70 h)

1. Protocol Engineering and MCP Design Philosophy · 2. Core Architecture: Hosts, Clients, Servers · 3. MCP Messages: Requests, Responses, Notifications · 4. Connection Lifecycle and Negotiation (`initialize` + the `2026-07-28` discovery lifecycle) · 5. Tools · 6. Resources and Resource Templates · 7. Prompts · 8. Server Utilities: Logging, Completions, Ping (deprecation flags per SEP-2577) · 9. Client Capabilities: Sampling, Roots, Elicitation (form + URL modes; deprecation flags) · 10. Progress, Cancellation, Pagination, and Tasks · 11. Transports: STDIO and Streamable HTTP · 12. Versioning, Protocol Errors, Interoperability, and the SEP Process

**Project:** complete MCP connection lifecycle (initialize → capability/version negotiation → tool listing/calls → shutdown) implemented over raw JSON-RPC on both STDIO and Streamable HTTP, without a framework abstraction.

---

## SEASON 03 — Professional MCP Server Engineering (12 chapters, 80–100 h)

1. Python SDK v2 Architecture · 2. Tool Engineering with Pydantic and JSON Schema · 3. Resources, Templates, and Subscriptions · 4. Prompts and Completions · 5. Structured Tool Outputs · 6. TypeScript SDK v2 (Standard Schema, Zod) · 7. Rust SDK (`rmcp`) Engineering · 8. MCP Client Engineering and Lifecycle Modes · 9. Errors, Timeouts, Retries, Cancellation · 10. Concurrency, State, and Database Integration · 11. Testing, Debugging, MCP Inspector, Conformance · 12. SDK Comparison and Multi-Server Patterns

**Project:** infrastructure MCP servers (Linux ops, monitoring) + clients in Python and TypeScript, one server in Rust.

---

## SEASON 04 — Advanced MCP, Security and Production (12 chapters, 65–85 h)

1. Threat Modeling for MCP Services · 2. OAuth 2.1 and Protected Resource Metadata · 3. Token Validation, Scopes, Identity Propagation · 4. TLS, Sessions, Edge Security · 5. Prompt Injection and Tool Poisoning · 6. SSRF, Credential Exposure, Confused Deputy · 7. Sandboxing and Access Control · 8. Audit Trails, Rate Limiting, Resource Management · 9. Packaging: Containers and systemd · 10. Kubernetes Deployment and Scaling · 11. CI/CD for MCP Services · 12. Observability and Operations

**Project:** secure remote MCP service — authentication, authorization, audit logging, testing, deployment automation (GitLab CI).

---

## SEASON 05 — Agentic AI Fundamentals and Principles (10 chapters, 50–65 h)

1. From LLM Applications to Agents · 2. Anatomy of an Agent · 3. The Agent Loop: Observe, Reason, Act · 4. Tool Selection and Task Decomposition · 5. Planning: ReAct and Plan-and-Execute · 6. Reflection and Self-Correction · 7. Human-in-the-Loop and Bounded Autonomy · 8. Agent Safety and Reliability · 9. Context Engineering Fundamentals · 10. Building a Controlled Agent Loop (No Framework)

**Project:** from-scratch agent with a controlled reasoning and tool-execution loop (evolves the Ops Assistant).

---

## SEASON 06 — Advanced Agent Architectures (12 chapters, 75–95 h)

1. Agent Runtime and Lifecycle Design · 2. State Machines and Graph-Based Execution · 3. Planning Engines and Hierarchical Planning · 4. Memory Architecture (working/short/long-term; episodic/semantic/procedural) · 5. RAG, Vector Databases, Knowledge Graphs for Agents · 6. Persistent State and Durable Execution · 7. Error Recovery Patterns · 8. Advanced Context Engineering · 9. Agent Evaluation · 10. Reliability Engineering for Multi-Step Work · 11. Agent Observability · 12. Season Integration Project

**Project:** *Infrastructure Diagnosis Agent* — persistent state, memory, planning, tool selection, error recovery.

---

## SEASON 07 — Distributed Agents & Trust Boundaries (12 chapters, 75–95 h)

1. The Process Boundary: What Actually Breaks · 2. Transports: Pipes, Sockets, and Local HTTP · 3. Delivery Semantics: At-Least-Once + Dedupe · 4. Partial Failure and the Supervised Process · 5. Distributed State: The Board Across the Boundary · 6. The Multi-Process Runtime · 7. Trust Boundaries: Opaque Agents from Other Owners · 8. Cross-Trust Authorization · 9. The Adversarial Peer Battery · 10. Audited Learning: Trajectories into Better Agents · 11. The Distributed Team, End to End · 12. The Second Manifesto: Systems That Cross Boundaries

**Project:** the S06 team proven across real process boundaries and a simulated trust boundary — the same envelopes, board, and pool; at-least-once delivery with dedupe, supervised processes, cross-trust authorization, the adversarial-peer battery. **No frameworks, no brokers.**

> **Curriculum evolution note (2026-12):** the original plan's Season 07 was a framework survey (LangGraph, OpenAI Agents SDK, ADK, CrewAI, …). The built academy superseded it: from Season 05 the doctrine is framework-free (agents built from raw primitives — "every framework is an opinion about your machine"), and the framework-survey chapter was deliberately excluded. Frameworks are named and positioned in prose (S05's rationale; the glossary) but never depended on.

---

## SEASON 08 — Regional Fleets and the Inherited Limits (12 chapters, 75–95 h)

1. The Distance · 2. Latency Budgets · 3. Quorums Across Distance · 4. The Inconsistent Liar · 5. Byzantine Tolerance, Built · 6. The Multi-Tenant Fleet · 7. Isolation and Fairness · 8. The Weights Question · 9. The Local Weights · 10. The Audited Weights · 11. The Regional Team, End to End · 12. The Third Manifesto

**Project:** the regional fleet — geographic latency paid and budgeted, quorum under distance, Byzantine tolerance built (not assumed), multi-tenant isolation with fairness, the weights lineage (local training, audited provenance). Pays the four honest limits S07's manifesto named.

---

## SEASON 09 — The Operational Fleet: Drills, Threats, Contracts, and Scale (12 chapters, 75–95 h)

1. The Weather · 2. The Drill Harness · 3. The Failure Catalogue · 4. The Threat Models' Maintenance · 5. The Adversary's Economics · 6. The Contracts Process · 7. The Observability Contract · 8. The Scaled Governance · 9. The Serving Path · 10. The Operations Runbook · 11. The Production Fleet, End to End · 12. The Fourth Manifesto

**Project:** the operational fleet — deterministic chaos drills (the chaos-engineering lineage built as a seeded harness), the failure catalogue, the threat model as an economics ledger, the contracts process (SLA negotiation by numbers; the dispute's query), the serving path (adapter registry, hot-swap drill, rehearsed rollback), the runbook.

---

## SEASON 10 — The First Real Events: The Harnesses Meet the Realities (12 chapters, 75–95 h)

1. The Bridge · 2. The Live Drill Connector · 3. The Recorded Weather · 4. The Incident Ingestion · 5. The Adversary's Ladder · 6. The Evidence Export · 7. The Integrity's Proof · 8. The Real Training's Audit · 9. The Deployment's Audit Trail · 10. The Operations' Hand-off · 11. The Bridged Fleet, End to End · 12. The Fifth Manifesto

**Project:** `fleet-bridge` — the four adapters through which real events enter the academy's forms (the FIS-mapped drill connector, the incident ingestion pipeline, the evidence exporter for counsel, the training/deployment audits) + the operations hand-off (four fillable runbook protocols) + the bridged game-day with reconciliation. The honest frame: no real events are run — the bridge is built from the tested side; the crossing is the production team's act.

> **Curriculum evolution note (2026-12):** the original plan's Season 10 was a production-infrastructure capstone (PostgreSQL state, Redis, OTel backends, k8s HA/DR, cost management) plus an interactive learning portal. The built academy superseded both: the production disciplines are taught inside the S04/S09/S10 arc under the offline, no-services doctrine (deployment, observability, serving, audits, runbooks), and neither the capstone platform nor the portal was built. The end-of-academy integration is Season 10's project and its hand-off.

---

## Milestones

| Milestone | Reaches | Capability checkpoint |
|---|---|---|
| M1 | End of S01 | Build an LLM application with structured outputs and tool execution, by hand |
| M2 | End of S02 | Explain and implement the complete MCP connection lifecycle without frameworks |
| M3 | End of S03 | Ship production-quality MCP servers/clients in three languages |
| M4 | End of S04 | Secure and operate a remote MCP service |
| M5 | End of S05 | Build a controlled agent loop from scratch |
| M6 | End of S06 | Design agent runtime, memory, planning, recovery |
| M7 | End of S07 | Prove a multi-agent system across process and trust boundaries (at-least-once, dedupe, supervised processes, cross-trust auth) |
| M8 | End of S08 | Pay the inherited limits: distance, quorum, Byzantine tolerance, multi-tenancy, weights lineage |
| M9 | End of S09 | Operate a fleet: drills, threat economics, contracts, the serving path, the runbook |
| M10 | End of S10 | Bridge to real events: the four adapters, the hand-off, the reconciliation — with the honest labels |
