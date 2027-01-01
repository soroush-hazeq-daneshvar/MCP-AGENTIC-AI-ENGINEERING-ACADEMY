# Curriculum Review

**Reconciled:** 2027-01-01 · **Branch:** `main` (the audit branch `audit/2026-12-comprehensive` was merged to main and deleted) · the audit was performed 2026-12-29 against the then-baseline `298f6d4`; its findings were remediated and merged as commits `2ae3262`–`79df22a` · **Scope:** the educational progression of all ten seasons, reconciled against the built repository (not the retired plan).

## 1. The actual progression (as built)

| # | Season (actual title) | Chapters | The season's own doctrine |
|---|---|---|---|
| 01 | Software, AI and LLM Foundations | 14 | protocols → serialization → JSON-RPC → HTTP → concurrency (Py/TS/Rust) → AI/ML → tokens → RAG → inference → tool calling; three languages |
| 02 | MCP Architecture and Official Specifications | 12 | the protocol from first principles; no SDK yet |
| 03 | Professional MCP Server Engineering | 12 | production servers in Python, TypeScript, Rust (five projects) |
| 04 | Advanced MCP, Security and Production | 12 | threat modeling, auth, injection defense, deployment, observability |
| 05 | Agentic AI Fundamentals and Principles | 10 | the agent built from first principles — **no framework, no MCP SDK in the agent**; bounded autonomy as data structure; scripted reasoner |
| 06 | Advanced Agent Architectures | 12 | one agent → many: topologies, supervisor, envelopes, shared state, planning, memory, consensus, the first manifesto |
| 07 | Distributed Agents & Trust Boundaries | 12 | process boundaries, transports, at-least-once + dedupe, partial failure, distributed state, trust boundaries, the adversarial peer, the second manifesto |
| 08 | Regional Fleets and the Inherited Limits | 12 | geographic latency, quorums, Byzantine tolerance, multi-tenancy, isolation/fairness, the weights question, the third manifesto |
| 09 | The Operational Fleet: Drills, Threats, Contracts, and Scale | 12 | chaos drills, failure catalogue, adversary economics, contracts process, observability contract, scaled governance, runbook, the fourth manifesto |
| 10 | The First Real Events: The Harnesses Meet the Realities | 12 | the bridge: four adapters (FIS drill connector, incident ingestion, evidence export, training/deployment audits), the hand-off, the fifth manifesto |

**Total: 120 chapters** (not the 116 in the root README).

## 2. Progression validity (verified against content)

The built progression is coherent and, in the audited chapters, **superior to the retired plan** for the academy's stated mission:

- **S01→S02→S03→S04** matches the mission's required arc (foundations → MCP fundamentals → MCP engineering → MCP security/production) chapter-for-chapter. No gaps found: every S02 concept (lifecycle, negotiation, transports) is load-bearing in S03; every S03 server is what S04 hardens.
- **S05** correctly positions the agent as *the machine under frameworks* ("every framework is an opinion about your machine") — the built justification for the framework-free doctrine.
- **S06→S07→S08→S09→S10** form a single designed arc with an explicit inheritance discipline: each season's manifesto names the honest limits the next season pays (S07's four limits → S08 pays them → S09 pays the operational four → S10 bridges to real events). The advanced subjects the charter requires are all present: distributed execution (07), fault isolation (07), operational governance (09), adversarial testing (07/09), evidence integrity (10), production hand-off engineering (10).
- **The retired plan's subjects are not lost; they are relocated or superseded:**
  - Retired S07 "Agentic AI Frameworks" (LangGraph, CrewAI, OpenAI SDK, ADK…) — **superseded by the framework-free doctrine** (S05–S10). The evaluation-of-frameworks skill is explicitly promised in S05's README ("the position Season 07 will put you in") but the evolved S07 became the distribution season instead. *Gap to disclose honestly: no chapter of the built curriculum surveys the frameworks themselves.* (Recommendation: state this as a deliberate, documented exclusion — an "evaluation lab" could be a P3 addition with approval, since it would need real framework dependencies, contradicting the offline/deterministic doctrine.)
  - Retired S08 "MCP + Agent Integration" (A2A, multi-server clients) — **substantially covered earlier and differently**: S05 builds the raw JSON-RPC fleet bridge to the S03/S04 servers (multi-server, namespaced); the A2A protocol is taught in curriculum/glossary [08] and S06's handoff/speech-act material. *Partial gap: no dedicated A2A deep-dive chapter exists in the built lessons.* (Disclose as documented exclusion.)
  - Retired S10 production-infrastructure topics (PostgreSQL state, Redis, OTel/Langfuse, k8s HA, CI/CD for agents) — **partially covered inside the built seasons** (S04 deployment/observability; S09 serving path/registry/hot-swap; S10 lineage trails), but the retired plan's specific infrastructure-stack chapters were not built. *Disclose as out-of-scope under the offline/no-services doctrine.*

## 3. Prerequisite correctness

- Season READMEs carry explicit prerequisite lines (verified present for all ten; e.g. S10: "Prerequisites: Seasons 01–09"), and the S05/S07 READMEs name load-bearing chapters (01-14, 02-04/02-11, 03's fleet, 04-05/06/08) — specific, checkable, and consistent with the built content.
- `curriculum/dependency-map.md`'s **season-level graph and hard-dependency table are accurate for S01–S06 but stale for S07–S10**: it still shows "S07 Frameworks → S08 MCP+Agent Integration → S09 Multi-Agent → S10 Production + CAPSTONE" and its hard-dependency rows reference the retired plan (e.g. "S09 → S10: the supervisor skeleton becomes the production capstone"). The *actual* dependency is the arc: S06 (in-process MAS) → S07 (process/trust boundaries) → S08 (distance/tenancy/weights) → S09 (operations) → S10 (the bridge). **P1 fix: rewrite §1's graph and table for the built seasons; add chapter-level rows for 07–10 (only S01 has chapter-level rows today).**
- `curriculum/glossary.md` is stale: entries tagged [06], [07], [08], [09], [10] are 0/…/2/1/0 respectively; the arc's vocabulary (the fold, the priced hop, the seam, the wall, fixture-recorded, manifesto, the board, the envelope, the tripwire) is absent despite S06–S10 using it densely. **P1 fix: extend the glossary with the evolved seasons' terms.**
- `curriculum/prerequisites.md` (environment/hardware) is season-agnostic and still accurate (verified 2026-12-19 policy matches the built seasons' hardware policies: CPU-only, 8–16 GB, optional Ollama, no paid APIs).

## 4. Theory-to-practice balance

Healthy and consistent across seasons: every chapter has a lesson (18 sections, incl. code examples, trade-offs, mistakes, security), an exercise set, a quiz, and 97 of 120 chapters have a lab notebook (the exceptions are the seasons' opening/closing chapter pairs, documented in each labs README). Each season closes with an integration project — all ten present, all with real test suites (see VALIDATION_RESULTS.md: 332 Python tests green, 26 TS, 13 Rust).

## 5. Repetition / duplication

Deliberate, labeled revision ("recap: S07's four limits") rather than copy-paste duplication — sampled across S07–S10 lesson introductions; no verbatim duplication found in the sample. The per-season re-declaration of fixture primitives (chains, simulators, scripted reasoners) is a documented self-containment choice, not accidental repetition.

## 6. Estimated hours

Per-season READMEs carry effort estimates (e.g. S05: ≈48 h chapters + 10–14 h project + 2–4 h exam); the roadmap's ~800 h pacing model remains reasonable for the built 120 chapters. The root README's season-hours table is wrong for 07–10 (retired plan values). **P1 fix: re-derive the table from season READMEs.**

## 7. Verdict

The curriculum as built is **architecturally sound, internally consistent, and pedagogically stronger than the retired plan** in the advanced seasons — but three curriculum documents (roadmap S07–S10, dependency-map §1, glossary) and the root README still describe the retired plan. The remediation direction (per the charter: do not force the retired roadmap onto the evolved seasons; preserve the advanced subjects) is: **update the documents to the built truth, and disclose the two deliberate exclusions (framework survey; A2A deep-dive) and one scope reduction (production infrastructure-stack chapters) explicitly rather than leaving them implicit.**
