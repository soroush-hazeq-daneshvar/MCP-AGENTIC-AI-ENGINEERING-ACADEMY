# MCP & AGENTIC AI ENGINEERING ACADEMY
## Master Course Document

**Version:** 1.0 · **Season 01 production baseline** · **Ecosystem verification date:** 2026-12-19

This document is the governing charter of the academy: mission, audience, language strategy, curriculum structure, delivery formats, assessment policy, source-validation rules, and acceptance criteria. Season-specific details live in `seasons/<season>/README.md`.

---

## 1. Mission

Transform an experienced infrastructure engineer into an engineer capable of independently:

1. Designing and implementing **production-grade MCP servers and clients** (Python, TypeScript, Rust).
2. Engineering **autonomous and multi-agent AI systems** with controlled autonomy, memory, planning, and human oversight.
3. **Securing** those systems (authentication, authorization, injection defense, sandboxing, audit).
4. **Deploying and operating** them (containers, Kubernetes, CI/CD, observability, evaluation pipelines).
5. **Evaluating** them rigorously (benchmarks, trajectory evaluation, cost/latency analysis).

The academy teaches the engineering behind the technology, not merely how to use its libraries. Every abstraction is first built by hand, then replaced by a framework, so the framework is understood rather than mystified.

---

## 2. Audience Profile

**Assumed (15 years of professional experience):**
Linux administration and engineering, platform engineering and DevOps, Python and FastAPI, REST APIs, Kubernetes, OpenStack, Docker and Podman, Ansible, PostgreSQL and MongoDB, GitLab and CI/CD, distributed infrastructure, monitoring and observability (Prometheus, Grafana), local LLM deployment (Ollama), RAG and vector databases, AI gateways.

These are leveraged, not re-taught. Infrastructure engineering is the practical domain of all exercises.

**Explicitly taught from first principles (no prior knowledge assumed):**
formal protocol engineering (wire formats, negotiation, versioning), asyncio internals, TypeScript, Rust, neural-network and transformer mechanics, tokenization, embeddings, inference parameters, function-calling protocol mechanics, agent architecture theory, formal evaluation methods, AI security engineering.

**Hardware policy:** all core material runs on a general/minimum-capable machine (8–16 GB RAM, CPU-only) with small quantized local models (`llama3.2` 3B, `all-minilm` — both verified in official Ollama documentation). Scale-up guidance for larger hardware is included. No paid API is required for any core learning objective; external LLM providers appear only as clearly-marked optional extensions.

---

## 3. Language Strategy

| Language | Role | Toolchain |
|---|---|---|
| **Python** (primary) | MCP servers/clients, agents, orchestration, LLM integration, testing, evaluation, production prototypes | Python 3.12+, `uv`, pydantic v2, httpx, pytest |
| **TypeScript** (secondary) | MCP TypeScript SDK, server/client implementation, SDK comparison, Node services | Node 22+/26, npm, TypeScript 5 strict |
| **Rust** (tertiary) | Where it provides meaningful engineering advantages: performance, memory safety, resource-efficient deployments; official `rmcp` SDK | rustup stable, tokio, serde, edition 2024 |

Rules: Rust is never forced where Python or TypeScript is more appropriate; language-comparison exercises demonstrate the same engineering concept across languages where useful; dependency decisions are made once, documented, and kept consistent across seasons.

---

## 4. Curriculum Structure

Ten seasons, 116 chapters, ≈ 685–890 study hours (plan on ~800). Full chapter lists: `curriculum/roadmap.md`. Dependencies: `curriculum/dependency-map.md`.

| Season | Theme | Chapters | Season project |
|---|---|---|---|
| 01 | Software, AI and LLM Foundations | 14 | Ops Assistant (local LLM app: structured outputs + tool execution, no framework) |
| 02 | MCP Architecture and Official Specifications | 12 | Complete MCP connection lifecycle over raw JSON-RPC, no framework abstraction |
| 03 | Professional MCP Server Engineering | 12 | Several independent MCP servers + clients (Python, TypeScript, one Rust) |
| 04 | Advanced MCP, Security and Production | 12 | Secure remote MCP service: authn/authz, audit, tests, deployment automation |
| 05 | Agentic AI Fundamentals and Principles | 10 | Agent with controlled reasoning and tool-execution loop, built from scratch |
| 06 | Advanced Agent Architectures | 12 | Infrastructure Diagnosis Agent: persistent state, memory, planning, recovery |
| 07 | Agentic AI Frameworks | 10 | Same ops workflow in ≥ 2 frameworks + engineering trade-off evaluation |
| 08 | MCP and Agentic AI Integration | 10 | One agent interacting with several independent MCP servers |
| 09 | Multi-Agent Systems and Distributed Architectures | 12 | Supervisor + specialized agents with independent MCP integrations |
| 10 | Production Agentic AI Engineering | 12 + capstone | **Agentic Infrastructure Operations Platform** (capstone) |

**Progression is gated:** no season begins until the previous season is validated, reviewed, and explicitly approved by the learner.

---

## 5. Chapter Delivery Format

Every chapter is an independent learning unit delivered as `seasons/<season>/lessons/<NN-NN-slug>.md` containing, in order:

1. Chapter introduction
2. Learning objectives
3. Prerequisites
4. Detailed theoretical explanations
5. Fundamental concepts
6. Technical architecture
7. Internal execution details
8. Diagrams
9. Code examples
10. Practical engineering scenarios
11. Common mistakes
12. Security implications
13. Performance considerations
14. Engineering trade-offs
15. Official references (with URLs and access dates)
16. Practical exercises (pointer to `exercises/exercise-<NN-NN>.md`)
17. Knowledge review (self-check with answers)
18. Chapter examination (pointer to `assessments/<season>/quizzes/quiz-<NN-NN>.md`)

Progressive complexity is mandatory: no prerequisite concept is skipped.

---

## 6. Laboratory Standards

- Notebooks live in `labs/<season>/` as modular, independently executable `.ipynb` files (Python kernel).
- Required notebook structure (16 sections): title, purpose, learning objectives, prerequisites, required packages, environment setup, conceptual introduction, step-by-step implementation, code explanations, expected output, experiments, practical tasks, student exercises (TODO-marked), automated validation (assert cells), final knowledge check, further reading.
- Notebooks must execute headlessly; any cell requiring an external service (e.g., Ollama) must degrade to a clearly-marked skip or a fixture-based offline path.
- Solution notebooks are separate files under `labs/<season>/solutions/` and are clearly marked.
- TypeScript and Rust labs are standalone projects with their own build/test instructions.
- Reproducible environments use Docker/Podman Compose where relevant; installation instructions cover macOS and Ubuntu Linux.
- Local and open-source tooling is preferred; no paid API access is required for core objectives.

---

## 7. Assessment and Grading Policy

- **Per chapter:** a knowledge quiz (`assessments/<season>/quizzes/quiz-<NN-NN>.md`), 100 points, pass ≥ 80.
- **Per season:** a comprehensive examination, a practical assessment, and a grading rubric.
- **Season grade weights:** Conceptual knowledge 20% · Technical knowledge 20% · Code comprehension 20% · Practical implementation 30% · Architecture and design 10%.
- **Passing score:** 80% (quiz and season examination).
- **Answer keys are always separate** (`assessments/<season>/answer-keys/`) and never inside student-facing documents.
- **Failure protocol:** identify knowledge gaps → explain incorrect assumptions → recommend specific lesson sections → targeted remediation exercises (`remediation-<season>.md`) → reassessment after 24 hours.
- **Progression gate:** the next season is not started until the learner explicitly approves the current one.

---

## 8. Research and Source-Validation Policy

Priority order for sources:

1. Official specifications
2. Official technical documentation
3. Official SDK repositories
4. RFCs and standards documents
5. Original research papers
6. Peer-reviewed publications
7. Reputable engineering publications
8. Community discussions (supplementary only)

For every important technical claim: identify the source, include its URL, identify version and publication date where available, distinguish specification requirements from recommendations, identify stable vs experimental features, and explain version-dependent behavior.

**Never fabricate** API methods, specification requirements, citations, research results, or SDK capabilities. When a claim cannot be verified at authoring time, it is either omitted or explicitly flagged for verification. The full verified source register lives in `curriculum/research-references.md`; each season maintains its own reference file with access dates.

**Verified ecosystem baseline (2026-12-19):** MCP spec `2026-07-28` (stable) with `2025-11-25` supported; official SDKs Python `mcp` v2, TypeScript v2 split packages, Rust `rmcp`; Sampling/Roots/Logging deprecated (SEP-2577) but functional; Microsoft Agent Framework is the successor of AutoGen and Semantic Kernel; A2A is a Linux Foundation / Agentic AI Foundation protocol complementary to MCP; Ollama API verified against official `docs/api.md`.

---

## 9. Season Production Workflow (strict)

For every season:

1. **PLAN** — present the complete outline, chapter list, prerequisites, objectives, deliverables; wait for confirmation.
2. **PRODUCE** — generate lessons, architecture diagrams, references, notebooks, exercises, assessments (answer keys separate), season project.
3. **VALIDATE** — verify markdown structure, technical accuracy, code syntax, notebook JSON validity, notebook headless execution where possible, dependency compatibility, documentation links, examination completeness, answer-key consistency, exercise feasibility.
4. **REVIEW** — deliver a season completion report: files produced, lessons completed, labs completed, tests performed, known limitations, technical issues, validation results.
5. **APPROVAL** — stop and wait for explicit learner approval before the next season. Repair discovered issues before requesting approval.

Naming, terminology, project architecture, and dependency decisions remain consistent across seasons.

---

## 10. Capstone: Agentic Infrastructure Operations Platform

The final engineering project (Season 10, `capstone/`) is independent of tutorial examples and demonstrates everything taught:

```
User Interface
    |
Supervisor Agent
    |
Agent Orchestration Layer
    |
    +-- Infrastructure Analyst      +-- Monitoring Analyst
    +-- Kubernetes Specialist        +-- Database Specialist
    +-- Security Analyst
    |
MCP Client Layer
    |
    +-- Linux MCP Server     +-- Kubernetes MCP Server
    +-- Monitoring MCP Server +-- PostgreSQL MCP Server
    +-- Security Intelligence MCP Server
    |
Infrastructure and External Systems
```

Requirements: independent MCP servers; multiple agent types; delegation and supervisor architecture; tool discovery and execution; persistent agent state and memory; PostgreSQL integration; local LLM via Ollama (optional external LLM); authentication, authorization, RBAC; human approval; audit trails; OpenTelemetry; agent evaluation; unit/integration/security tests; container and Kubernetes deployment; CI/CD; operational runbooks.

**Safety rules:** initial operation is read-only; every write operation requires explicit permissions and human approval; failure handling, rollback strategies, rate limiting, and operational safety are mandatory. The deliverable is a working implementation, not just architectural documentation.

---

## 11. Interactive Learning Portal

Built **after** all seasons are complete (`interactive/`: `index.html`, `styles.css`, `app.js`): dashboard, season/chapter navigation, search, lesson viewer, quizzes with immediate feedback, chapter/season scores, progress and completion tracking, bookmarks, glossary, references, capstone checklist. Progress persists via browser local storage (single-device only — the portal never claims cross-device synchronization). The portal links to the actual Jupyter notebooks and never claims to execute notebook code in-browser. The portal is usable offline wherever technically possible.

---

## 12. Final Acceptance Criteria

The academy is complete only when:

1. All ten seasons are documented.
2. All chapters have learning materials.
3. All relevant chapters have practical notebooks.
4. All chapters have examinations.
5. All seasons have comprehensive final examinations.
6. Answer keys are available separately.
7. The interactive HTML portal works.
8. Learning progress is persistent locally.
9. Documentation references are verified.
10. The capstone has a complete implementation.
11. Automated tests have been executed where possible.
12. Known limitations are documented.

The final project must demonstrate actual engineering capability.
