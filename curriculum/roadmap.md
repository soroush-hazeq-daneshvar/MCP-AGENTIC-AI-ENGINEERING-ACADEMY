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

## SEASON 07 — Agentic AI Frameworks (10 chapters, 60–80 h)

1. Framework Taxonomy (orchestration vs workflow engine vs model SDK vs protocol) · 2. LangGraph · 3. OpenAI Agents SDK · 4. Google ADK · 5. Microsoft Agent Framework (and the AutoGen/AG2 lineage) · 6. CrewAI · 7. PydanticAI and the Pydantic Stack · 8. LlamaIndex and Other Significant Frameworks · 9. Same Workflow, Multiple Frameworks · 10. Production Suitability Matrix

**Project:** the same ops workflow implemented in at least two frameworks, with an engineering trade-off evaluation.

---

## SEASON 08 — MCP and Agentic AI Integration (10 chapters, 55–70 h)

1. MCP Clients Inside Agent Runtimes · 2. Tool Discovery and Selection · 3. Multiple MCP Servers: Namespacing, Context Propagation · 4. Resources and Prompts in Agent Contexts · 5. Authorization Boundaries and Agent Identity · 6. Tool Permissions and Consent · 7. Cross-Boundary Error Handling · 8. MCP in Multi-Agent Systems · 9. The A2A Protocol · 10. MCP vs A2A and Agent Delegation

**Project:** one agent interacting with several independent MCP servers.

---

## SEASON 09 — Multi-Agent Systems and Distributed Agent Architectures (12 chapters, 75–95 h)

1. Single vs Multi-Agent Systems · 2. Agent Specialization · 3. Supervisor Architecture · 4. Hierarchical Agents · 5. Peer-to-Peer Collaboration and Delegation · 6. Communication: Message Passing vs Shared Memory · 7. Coordination and Conflict Resolution · 8. Distributed Execution and Failure Isolation · 9. Agent Concurrency and Consensus · 10. Multi-Agent Security and Observability · 11. Multi-Agent Evaluation, Cost, Latency · 12. Supervisor System Integration Project

**Project:** supervisor agent + specialized agents (Infrastructure Analyst, Monitoring, Kubernetes, Database, Security), each with independent MCP integrations — the structural rehearsal for the capstone.

---

## SEASON 10 — Production Agentic AI Engineering (12 chapters + capstone, 100–140 h)

1. Production Agent Architecture · 2. Scalable Runtimes and Distributed Orchestration · 3. Durable Execution and Workflow Persistence · 4. PostgreSQL-Backed State, Queues, Background Execution · 5. Model Abstraction and Local LLM Production Deployment (Ollama) · 6. Redis and Vector Databases in Production · 7. OpenTelemetry, Langfuse, LangSmith, Phoenix · 8. Security Monitoring and Incident Response · 9. Evaluation Pipelines and Benchmarking · 10. CI/CD for Agent Systems · 11. Kubernetes, HA, Disaster Recovery · 12. Cost Management and Production Operations

**Deliverable:** the **Agentic Infrastructure Operations Platform** capstone (see `MCP_Agentic_AI_Master_Course.md` §10).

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
| M7 | End of S07 | Choose and justify a framework with engineering evidence |
| M8 | End of S08 | Integrate agents with multiple MCP servers; position A2A correctly |
| M9 | End of S09 | Architect multi-agent systems with supervision and isolation |
| M10 | End of S10 + capstone | Deploy, observe, evaluate, and operate a production agentic platform |
