# MCP & AGENTIC AI ENGINEERING ACADEMY

**Advanced Professional Learning, Research, Laboratory and Capstone Program**

A ten-season engineering curriculum that develops the ability to independently design, implement, test, secure, deploy, and maintain **production-grade MCP servers and Agentic AI systems** — taught from first principles, not from library tutorials.

---

## What this academy is

This is not a "get started with agents in 30 minutes" course. It is a master's-level engineering program combining:

- Protocol engineering (JSON-RPC 2.0, the MCP specification, transports, negotiation)
- Software architecture and distributed systems
- Agentic AI principles, agent architectures, and multi-agent orchestration
- AI security (threat modeling, OAuth 2.1, prompt injection, sandboxing)
- Production deployment and operations (containers, Kubernetes, CI/CD, observability)
- Research-grade evaluation and technical assessment

**Primary language:** Python · **Secondary:** TypeScript · **Third:** Rust (where it earns its place)

**Practical domain:** infrastructure engineering (incident response, log analysis, service health, Kubernetes, PostgreSQL, monitoring).

**Local-first:** every core learning objective runs on a minimum-capable machine (8–16 GB RAM, CPU-only) using Ollama with small quantized models (`llama3.2`, `all-minilm`). No paid API is required for any core objective; external LLM providers appear only as optional extensions.

## Repository layout

```
MCP-AGENTIC-AI-ENGINEERING-ACADEMY/
├── README.md                          ← you are here
├── MCP_Agentic_AI_Master_Course.md    ← master course document (policies, format, grading)
├── curriculum/                        ← roadmap, prerequisites, glossary, dependency map, references
├── seasons/season-01 … season-10/     ← lessons/, exercises/, architecture/, references/, season-project/
├── labs/season-01 … season-10/        ← Jupyter notebooks (+ solutions), TypeScript and Rust lab projects
├── assessments/season-01 … season-10/ ← quizzes, exams, practicals, rubrics (answer keys kept separate)
├── capstone/                          ← the independent production capstone (built in Season 10)
└── interactive/                       ← offline HTML learning portal (built after all seasons)
```

## The ten seasons

| # | Season | Chapters | Est. hours |
|---|---|---|---|
| 01 | Software, AI and LLM Foundations | 14 | 70–90 |
| 02 | MCP Architecture and Official Specifications | 12 | 55–70 |
| 03 | Professional MCP Server Engineering | 12 | 80–100 |
| 04 | Advanced MCP, Security and Production | 12 | 65–85 |
| 05 | Agentic AI Fundamentals and Principles | 10 | 50–65 |
| 06 | Advanced Agent Architectures | 12 | 75–95 |
| 07 | Agentic AI Frameworks | 10 | 60–80 |
| 08 | MCP and Agentic AI Integration | 10 | 55–70 |
| 09 | Multi-Agent Systems and Distributed Architectures | 12 | 75–95 |
| 10 | Production Agentic AI Engineering (+ Capstone) | 12 | 100–140 |

**Total:** 116 chapters, ≈ 685–890 hours (plan on ~800). See `curriculum/roadmap.md` for pacing scenarios.

## How to study (the workflow)

1. **One season at a time.** Seasons are produced, validated, and reviewed one by one (see the master course document for the five-step season workflow: PLAN → PRODUCE → VALIDATE → REVIEW → APPROVAL).
2. **Chapters in order.** Each chapter: read the lesson → do the exercises → run the lab notebook → take the quiz (pass ≥ 80).
3. **Build the season project.** Every season ends with an integration project.
4. **Pass the season examination** (≥ 80) before advancing. Progression is explicitly gated.
5. **Answer keys are separate.** `assessments/*/answer-keys/` is instructor material — stay out of it until you have passed.

## Current status

| Season | Status |
|---|---|
| 01 — Software, AI and LLM Foundations | **Complete — approved 2026-12-19** |
| 02 — MCP Architecture and Official Specifications | **Complete — approved 2026-12-21** |
| 03 — Professional MCP Server Engineering | **Complete — approved 2026-12-21** |
| 04 — Advanced MCP, Security and Production | **Complete — approved 2026-12-22** |
| 05 — Agentic AI Fundamentals and Principles | **In production (STEP 2)** |
| 06–10 | Planned (see `curriculum/roadmap.md`) |

## Verified ecosystem baseline (2026-12-19)

All materials are written against the current, verified state of the ecosystem:

- **MCP specification:** latest stable revision `2026-07-28` (`2025-11-25` fully supported; JSON-RPC 2.0 wire format; STDIO + Streamable HTTP transports).
- **Official SDKs:** Python `mcp` v2 (`MCPServer`/`Client`), TypeScript v2 (`@modelcontextprotocol/server` + `@modelcontextprotocol/client`), Rust `rmcp`.
- **Deprecation flags:** Sampling, Roots, and Logging are deprecated per SEP-2577 (still functional; taught with explicit flags).
- **Agent frameworks:** LangGraph, OpenAI Agents SDK, Google ADK 2.0, Microsoft Agent Framework (successor of AutoGen and Semantic Kernel), CrewAI, PydanticAI, LlamaIndex.
- **A2A protocol:** Linux Foundation / Agentic AI Foundation project; complements MCP (agents-as-peers vs tools).

Full source register with URLs and verification dates: `curriculum/research-references.md`.

## License and use

Personal professional learning program. All third-party specifications, SDKs, and documentation remain the property of their respective owners and are cited, never re-licensed, in `curriculum/research-references.md` and per-season reference files.
