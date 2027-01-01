# MCP & AGENTIC AI ENGINEERING ACADEMY

**Advanced Professional Learning, Research, and Laboratory Program**

A ten-season engineering curriculum that develops the ability to independently design, implement, test, secure, deploy, and maintain **production-grade MCP servers and Agentic AI systems** — taught from first principles, not from library tutorials.

---

## What this academy is

This is not a "get started with agents in 30 minutes" course. It is a master's-level engineering program combining:

- Protocol engineering (JSON-RPC 2.0, the MCP specification, transports, negotiation)
- Software architecture and distributed systems
- Agentic AI principles, agent architectures, and multi-agent orchestration — **built from raw primitives (no frameworks): the machine every framework is an opinion about**
- AI security (threat modeling, OAuth 2.1, prompt injection, sandboxing)
- Production deployment and operations (containers, Kubernetes, CI/CD, observability) and the operational disciplines (drills, contracts, evidence integrity, hand-off engineering)
- Research-grade evaluation and technical assessment

**Primary language:** Python · **Secondary:** TypeScript · **Third:** Rust (where it earns its place)

**Practical domain:** infrastructure engineering (incident response, log analysis, service health, Kubernetes, monitoring).

**Local-first:** every core learning objective runs on a minimum-capable machine (8–16 GB RAM, CPU-only) using Ollama with small quantized models (`llama3.2`, `all-minilm`). No paid API is required for any core objective; external LLM providers appear only as optional extensions.

**The honest-labels doctrine (Seasons 05–10):** every lab and test is **offline and deterministic** — scripted reasoners, seeded fixtures, and honestly-labeled traces (`fixture-recorded`). No artifact claims real-world execution: the academy builds and validates the *protocols*; the first real events are the production team's own (Season 10's hand-off delivers the runbooks; the receipts are theirs to keep).

---

## Repository layout

```
MCP-AGENTIC-AI-ENGINEERING-ACADEMY/
├── README.md                          ← you are here
├── MCP_Agentic_AI_Master_Course.md    ← master course document (policies, format, grading)
├── curriculum/                        ← roadmap, prerequisites, glossary, dependency map, references
├── seasons/season-01 … season-10/     ← lessons/, exercises/, architecture/, references/, season-project/
├── labs/season-01 … season-10/        ← Jupyter notebooks (+ solutions); TypeScript and Rust lab projects (S01, S03)
├── assessments/season-01 … season-10/ ← quizzes, exams, practicals, rubrics (answer keys kept separate)
└── AUDIT/                             ← the 2026-12 comprehensive audit: findings, evidence, remediation log
```

## The ten seasons

| # | Season | Chapters | Est. hours |
|---|---|---|---|
| 01 | Software, AI and LLM Foundations | 14 | 70–90 |
| 02 | MCP Architecture and Official Specifications | 12 | 60–80 |
| 03 | Professional MCP Server Engineering | 12 | 80–100 |
| 04 | Advanced MCP, Security and Production | 12 | 65–85 |
| 05 | Agentic AI Fundamentals and Principles | 10 | 50–65 |
| 06 | Advanced Agent Architectures | 12 | 75–95 |
| 07 | Distributed Agents & Trust Boundaries | 12 | 75–95 |
| 08 | Regional Fleets and the Inherited Limits | 12 | 75–95 |
| 09 | The Operational Fleet: Drills, Threats, Contracts, and Scale | 12 | 75–95 |
| 10 | The First Real Events: The Harnesses Meet the Realities | 12 | 75–95 |

**Total:** 120 chapters, ≈ 755–995 hours (plan on ~850). Per-season effort estimates (chapters + project + exam) are stated precisely in each season's README; `curriculum/roadmap.md` carries the pacing scenarios.

**How the curriculum evolved:** the original 2026-12-19 plan placed framework survey (S07), MCP+Agent integration (S08), generic multi-agent systems (S09), and a production-infrastructure capstone (S10) in the final seasons. The built curriculum evolved: from Season 05 the academy adopted the **framework-free doctrine** (agents built from raw primitives; frameworks evaluated as *opinions about your machine*, not as dependencies), and Seasons 06–10 became a single designed arc — multi-agent in-process (06) → distributed across process and trust boundaries (07) → regional fleets, Byzantine tolerance, multi-tenancy (08) → operational governance: drills, threat economics, contracts, scale (09) → the bridge to real events with the four adapters and the hand-off (10). The advanced subjects the arc covers (distributed execution, fault isolation, adversarial testing, evidence integrity, production hand-off engineering) are preserved in depth. **Deliberately excluded and disclosed:** a framework-survey chapter (LangGraph/CrewAI/ADK etc. are named and positioned in prose but never depended on), a dedicated A2A deep-dive chapter (A2A is covered in the glossary and the handoff material), and the retired plan's infrastructure-stack chapters (Redis/PostgreSQL/OTel-backend operations) — excluded by the offline, no-services doctrine.

## How to study (the workflow)

1. **One season at a time.** Seasons are produced, validated, and reviewed one by one (see the master course document for the five-step season workflow: PLAN → PRODUCE → VALIDATE → REVIEW → APPROVAL).
2. **Chapters in order.** Each chapter: read the lesson → do the exercises → run the lab notebook → take the quiz (pass ≥ 80).
3. **Build the season project.** Every season ends with an integration project (Season 03 has five projects across Python, TypeScript, and Rust).
4. **Pass the season examination** (≥ 80) before advancing. Progression is explicitly gated.
5. **Answer keys are separate.** `assessments/*/answer-keys/` is instructor material — stay out of it until you have passed.

## Validating the repository

From a clean checkout (requires `uv`, Node.js, a Rust toolchain):

```bash
make audit          # everything: 12 Python suites, TS, Rust, docs, 194 notebooks
make audit-python   # the 12 Python project suites (332 tests)
make audit-ts       # the TypeScript suite (npm ci + build + 26 tests)
make audit-rust     # the Rust suite (13 tests, offline)
make audit-docs     # links, quiz/key correspondence, lesson template, key separation
make audit-notebooks# all 194 lab notebooks, executed headlessly
```

Every target exits non-zero on failure; environments are created on first run. The same checks run in CI (`.github/workflows/academy-validation.yml`).

## Current status

**All ten seasons are complete, validated, and reviewed** (production through 2026-12-29; the full audit evidence is in `AUDIT/`).

| Season | Status |
|---|---|
| 01 — Software, AI and LLM Foundations | **Complete — approved 2026-12-19** |
| 02 — MCP Architecture and Official Specifications | **Complete — approved 2026-12-21** |
| 03 — Professional MCP Server Engineering | **Complete — approved 2026-12-21** |
| 04 — Advanced MCP, Security and Production | **Complete — approved 2026-12-22** |
| 05 — Agentic AI Fundamentals and Principles | **Complete — approved 2026-12-26** |
| 06 — Advanced Agent Architectures | **Complete — approved 2026-12-27** |
| 07 — Distributed Agents & Trust Boundaries | **Complete — approved 2026-12-28** |
| 08 — Regional Fleets and the Inherited Limits | **Complete — approved 2026-12-28** |
| 09 — The Operational Fleet | **Complete — approved 2026-12-29** |
| 10 — The First Real Events | **Complete — approved 2026-12-29** |

Artifact ladder (per `AUDIT/BASELINE_STATUS.md`): **content complete ✓ · code implemented ✓ · own tests passed ✓ · repository-validated ✓ (reproducible via `make audit`: 194/194 notebooks, 371 project tests, doc checks — all runnable from a clean checkout) · production validated — not claimed** (the academy's own doctrine forbids it: the fixtures are honestly labeled; the first real events' receipts are the production team's).

## Verified ecosystem baseline

All materials are written against the verified state of the ecosystem (verification register: `curriculum/research-references.md` + per-season `references/official-sources.md`; independently re-verified 2026-12-29 — see `AUDIT/REFERENCE_VALIDATION.md`):

- **MCP specification:** revision `2026-07-28` (`2025-11-25` fully supported; JSON-RPC 2.0 wire format; stdio + Streamable HTTP transports).
- **Official SDKs (used where the season's doctrine allows):** Python `mcp` 2.4.0 (Seasons 03–04), the TypeScript SDK (Season 03's k8s-status-mcp), the Rust SDK (Season 03's logsearch-mcp). Seasons 05–10 use **no SDK and no framework** — raw Python + pydantic + stdlib, by doctrine.
- **Deprecation flags:** Sampling, Roots, and Logging are deprecated per SEP-2577 (still specified; taught with explicit deprecation flags everywhere they appear).
- **A2A protocol:** Linux Foundation / Agentic AI Foundation project; complements MCP (agents-as-peers vs tools); covered in the glossary and the multi-agent handoff material.
- **Research corpus:** 47 arXiv-cited papers, every identifier verified against the official arXiv export API.

## License and use

Personal professional learning program. All third-party specifications, SDKs, and documentation remain the property of their respective owners and are cited, never re-licensed, in `curriculum/research-references.md` and per-season reference files.

---

**Release status:** `v2027.01` — content complete through Season 10; repository-validated with reproducible evidence (`make audit`; the audit trail in `AUDIT/`). Not a third-party certification and not a production-readiness claim — see `AUDIT/FINAL_AUDIT_REPORT.md` §13.
