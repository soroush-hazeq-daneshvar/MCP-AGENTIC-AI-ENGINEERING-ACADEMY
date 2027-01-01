# Baseline Status

**Reconciled:** 2027-01-01 · **Branch:** `main` (the audit branch `audit/2026-12-comprehensive` was merged to main and deleted) · the audit was performed 2026-12-29 against the then-baseline `298f6d4`; its findings were remediated and merged as commits `2ae3262`–`79df22a`

## 1. Actual completion status (evidence-based)

Completion is asserted only where a season has: 12/14 lessons (18 sections each), matching exercises, quizzes + separate keys, exam/practical/rubric/remediation, student+solution labs, and a season project. "Independently validated" additionally requires this audit's execution evidence (notebook runs, project test runs, link checks) — recorded in VALIDATION_RESULTS.md.

| Season | Title (from its README) | Chapters | Lessons | Quizzes/Keys | Labs/Sols | Project | Doc status | Execution status (this audit) |
|---|---|---|---|---|---|---|---|---|
| 01 | Software, AI and LLM Foundations | 14 | 14/14 | 14/16 | 11/11 | ops-assistant | complete, approved | pending execution evidence |
| 02 | MCP Architecture and Official Specifications | 12 | 12/12 | 12/14 | 9/9 | raw-mcp | complete, approved | pending |
| 03 | Professional MCP Server Engineering | 12 | 12/12 | 12/14 | 10/10 | fleet-client + 4 servers (Py/TS/Rust) | complete, approved | pending |
| 04 | Advanced MCP, Security and Production | 12 | 12/12 | 12/14 | 9/9 | secure-monitoring-mcp | complete, approved | pending |
| 05 | Agentic AI Fundamentals and Principles | 10 | 10/10 | 10/12 | 8/8 | infrastructure-agent | complete, approved | pending |
| 06 | Advanced Agent Architectures | 12 | 12/12 | 12/14 | 10/10 | fleet-response-team | complete, approved | pending |
| 07 | Distributed Agents & Trust Boundaries | 12 | 12/12 | 12/14 | 10/10 | fleet-team-distributed | complete, approved | pending |
| 08 | Regional Fleets and the Inherited Limits | 12 | 12/12 | 12/14 | 10/10 | fleet-team-regional | complete, approved | pending |
| 09 | The Operational Fleet: Drills, Threats, Contracts, and Scale | 12 | 12/12 | 12/14 | 10/10 | fleet-team-operational | complete, approved | pending |
| 10 | The First Real Events: The Harnesses Meet the Realities | 12 | 12/12 | 12/14 | 10/10 | fleet-bridge | complete, approved | 20/20 notebooks, 4/4 project tests, verdict SHIP (validated pre-baseline) |

**Seasons 06–10 share a deliberate doctrine shift:** from Season 05 onward the curriculum is explicitly **framework-free** (raw Python + `pydantic` + stdlib, no LangChain/CrewAI/AutoGen, no MCP SDK in the agent, no brokers), offline and deterministic (scripted reasoners, fixture-recorded labels), CPU-only with optional local Ollama. Seasons 07–10 extend one narrative arc (fleet → distributed → regional → operational → the bridge to real events). This is the actual curriculum; the roadmap documents an older plan.

## 2. What does NOT exist (despite documentation claims)

| Claimed artifact | Source of claim | Reality |
|---|---|---|
| `capstone/` directory | root README layout; master course §10 | Absent (0 matches repo-wide) |
| `interactive/` offline HTML portal | root README layout; master course §11 | Absent (0 HTML files in the entire repository) |
| Persistent local learning progress | master course §12 acceptance item 8 | Absent (no progress-tracking artifacts) |
| TypeScript and Rust lab projects (plural, across seasons) | root README layout ("TypeScript and Rust lab projects") | Partially true: seasons 01 and 03 only |
| Framework coverage chapters (LangGraph, OpenAI Agents SDK, Google ADK, CrewAI, etc.) | root README baseline section; roadmap S07 | Not built; superseded by the framework-free doctrine of S05–S10 |

## 3. The documentation-vs-reality drift (P0)

The root README and `curriculum/roadmap.md` describe a curriculum plan from 2026-12-19. The repository now contains a different (evolved, richer in the target domains) curriculum for seasons 07–10:

| # | Root README / roadmap say | Actually built |
|---|---|---|
| 07 | Agentic AI Frameworks (10 chapters) | Distributed Agents & Trust Boundaries (12 chapters) |
| 08 | MCP and Agentic AI Integration (10 chapters) | Regional Fleets and the Inherited Limits (12 chapters) |
| 09 | Multi-Agent Systems and Distributed Architectures (12 chapters) | The Operational Fleet: Drills, Threats, Contracts, and Scale (12 chapters) |
| 10 | Production Agentic AI Engineering + Capstone (12 chapters) | The First Real Events: The Harnesses Meet the Realities (12 chapters) |

Chapter totals: README claims 116; the repository contains **120**.

The evolved seasons 07–10 cover exactly the advanced subjects this audit's charter says to preserve (distributed execution, fault isolation, operational governance, adversarial testing, evidence integrity, production hand-off engineering). **Direction of reconciliation: update the roadmap/README/master course to describe the built curriculum — do not force the retired plan onto the built work, and do not delete built material.**

## 4. Stale status claims (P1)

- Root README "Current status" table: S05 "In production (STEP 2)", S06–10 "Planned". Reality: all ten complete, reviewed, approved, pushed.
- Every season README's own status line: all ten still say "in production".
- The master course's five-step season workflow (PLAN → PRODUCE → VALIDATE → REVIEW → APPROVAL) was in fact followed for all ten seasons (git history: per-season commits through `298f6d4`), but no document records the completion of seasons 05–10 except their git commits.

## 5. Versioned release status (introduced by this audit; to be maintained)

The academy adopts the five-level artifact ladder below. At baseline, before this audit's independent validation:

| Level | Meaning | Baseline state |
|---|---|---|
| L1 Content complete | all artifacts exist | all 10 seasons, all chapters |
| L2 Code implemented | projects present with source | all 10 seasons |
| L3 Tests passed | the project's own suite green, at last recorded run | recorded per season commit (S10: 4/4); re-verified in this audit |
| L4 Repository-validated | the academy's own QA process: notebook/project/link/consistency evidence, **reproducible by anyone from a clean checkout** via `make audit` (and CI) — *not* an external third-party review, and honestly not labeled as one | complete (re-run 2027-01-01; VALIDATION_RESULTS.md) |
| L5 Production validated | real-world execution receipts | **not claimed for anything** — seasons 05–10 fixtures are honestly labeled as such (fixture-recorded / the wall is a feature); the academy's own doctrine forbids L5 claims from simulation |

## 6. Recoverable baseline

- **Historical (2026-12-29):** the audit ran on branch `audit/2026-12-comprehensive` off the then-baseline `main` @ `298f6d4`, which stayed untouched during remediation.
- **Current (2027-01-01):** the audit branch was fast-forward-merged to `main` (`298f6d4` → `79df22a`), pushed to `origin/main`, and deleted. The pre-audit history remains fully recoverable at `298f6d4` (git history preserved; no force-pushes ever used).
