# Technical Accuracy

**Reconciled:** 2027-01-01 · **Branch:** `main` (the audit branch `audit/2026-12-comprehensive` was merged to main and deleted) · the audit was performed 2026-12-29 against the then-baseline `298f6d4`; its findings were remediated and merged as commits `2ae3262`–`79df22a` · **Method:** live re-verification of the load-bearing external claims (arXiv export API, modelcontextprotocol.io, SDK doc hosts) + internal cross-checks of lessons against labs and projects. Nothing was accepted on the strength of the curriculum's own verification register alone.

## 1. External claim verification (live, this audit)

### 1.1 The MCP specification

| Claim in curriculum | Verified against | Result |
|---|---|---|
| The `2026-07-28` revision exists and is current; `2025-11-25` is the previous revision | `https://modelcontextprotocol.io/specification/2026-07-28` | **HTTP 200 — correct** |
| stdio transport: newline-delimited framing, no embedded newlines, stderr as diagnostics, EOF → wait → SIGTERM → SIGKILL shutdown ladder, restart semantics | live page fetch (this audit) | **Present**: SIGTERM ladder and newline framing confirmed in the served page |
| Streamable HTTP: single-endpoint POST, SSE-scoped responses, `MCP-Protocol-Version` header mirror, Origin validation, `text/event-stream` | live page fetch (this audit) | **Present**: 16 hits `MCP-Protocol-Version`, 12 `text/event-stream`, 10 `Origin` |
| Sampling / Roots / Logging deprecated per SEP-2577; `ping` removed at `2026-07-28` | S02/S03 reference registers (verified 2026-12-19 against the spec repo snapshot, git tree `4f01812…`); deprecation flags appear at every point of use in lessons | **Consistent and honestly labeled** — the deprecated features are taught *with explicit flags* (e.g. S03's SDK mapping table marks all three as "capability deprecated (SEP-2577), not replaced") |
| JSON-RPC 2.0 wire format | RFC/literature; lessons' hand-built protocol implementations match the wire format in the spec | **Correct** |

The verification method itself is honest: S02's register documents that `modelcontextprotocol.io` was unreachable from the authoring environment on 2026-12-19 and that the spec was verified against the official GitHub repository snapshot (tree SHA recorded). The register's durability note ("the repository remains the durable source") is sound practice.

### 1.2 Research citations (all 47 arXiv IDs cited across the curriculum)

**Method:** every unique `arxiv.org/abs/<id>` in `seasons/` and `curriculum/` was queried live against the official arXiv export API (`export.arxiv.org/api/query?id_list=…`) in two batches. **Result: 47/47 resolve; 0 fabricated identifiers.**

Title spot-checks against the curriculum's stated use (sample):

| arXiv ID | Live title | Curriculum's use | Match |
|---|---|---|---|
| 2210.03629 | ReAct: Synergizing Reasoning and Acting in Language Models | S05 ReAct planning | ✅ |
| 2303.11366 | Reflexion: Language Agents with Verbal Reinforcement Learning | S05 reflection | ✅ |
| 2305.04091 | Plan-and-Solve Prompting… | S05 planning | ✅ |
| 2507.01078 | yProv4ML: Effortless Provenance Tracking for ML Systems | S10 training provenance | ✅ |
| 2612.13716 | SCRIBE: A Source-Cumulative Retrospective Incident-Briefing Engine… | S10 postmortem ingestion | ✅ |
| 2612.21360 | PostScore: Measuring Incident Postmortem Quality… | S10 closure quality | ✅ |
| 2608.07786 | Who Built This Model? Tracing LLM Lineage via Spectral Fingerprints in Weight Space | S10 weights identity | ✅ |
| 2608.30387 | Attesting Outputs and Delegation Ancestry in Multi-Agent AI Systems | S09/S10 evidence integrity | ✅ |
| 2610.39109 | PCM: A Proof-Carrying Message Protocol for Verifiable Multi-Agent Communication | S09/S10 | ✅ |
| 1706.03762 | Attention Is All You Need | S01 attention | ✅ |

The complete 47-ID → title table is preserved in REFERENCE_VALIDATION.md.

### 1.3 Other cited hosts (existence spot-check, this audit)

| Host | Role in curriculum | Live check |
|---|---|---|
| `py.sdk.modelcontextprotocol.io` | Python SDK docs (S03/S04) | HTTP 200 ✅ |
| `ts.sdk.modelcontextprotocol.io` | TypeScript SDK docs (S03) | HTTP 200 ✅ |
| `a2a-protocol.org` | A2A protocol (glossary, S06 handoff) | HTTP 200 ✅ |
| `docs.ollama.com` | Ollama docs (S01/S05) | HTTP 200 ✅ |
| `github.com` (spec + SDK repos, Ollama docs/api.md) | primary fallbacks | repo API confirms `modelcontextprotocol/modelcontextprotocol` exists ✅ |

Known honestly-logged failures preserved from the seasons' own registers: the Sedona Conference site (HTTP 522, logged in S10's register as canonical lineage, not as a fetched source) and the authoring-environment reachability note for modelcontextprotocol.io (2026-12-19, resolved via the GitHub snapshot).

## 2. Internal technical accuracy (sampling across seasons)

- **Protocol shapes in code match the taught protocol:** S02's raw lifecycle/negotiation and S05's fleet bridge (`per-request _meta`, `server/discover`, `tools/list`, `tools/call`) are consistent lesson↔lab↔project (the S05 README's claims were checked against lesson 05-xx content and the infrastructure-agent project's actual modules).
- **The honest-labels doctrine is technically enforced, not just stated:** the fixture-recorded/seeded distinction appears in data structures (`LatencyTrace.source`, `source: str = "fixture-incident: …"`, `honest_label` fields) — the labels are part of the type system, not prose.
- **Determinism claims hold under execution:** 332 Python + 26 TS + 13 Rust pass (PROJECT_TESTS.md); multi-process tests (S07) are causally asserted, not sleep-based; the 19 `time.sleep(` sites in *labs* are all in student-facing blocking-simulation demonstrations (teaching loop lag), not in tests or projects — acceptable and clearly framed.
- **numpy usage (8 notebook imports, S01/S02 only):** declared in the labs' own install cells (`pip install numpy httpx pydantic`) and load-bearing for the ML-foundations chapters (array ops, stable softmax, seeded `default_rng`). The framework-free/no-numpy doctrine begins at S05 and is stated there; S01–S04 never claimed it. **Classification: correct, not a defect.**
- **The ops-assistant live mode** requires a local Ollama (graceful error with offline tip; fake mode exits 0) — documented behavior, correctly guarded.

## 3. Defects found (technical-accuracy class)

| ID | Severity | Defect | Fix |
|---|---|---|---|
| TA-1 | P0 (misleading claim) | Root README's "Verified ecosystem baseline" cites framework chapters (LangGraph, ADK, CrewAI…) as academy content — never built | Rewrite the baseline section to describe the built doctrine |
| TA-2 | P0 (misleading acceptance criteria) | Master course §10–§12 require the capstone and the interactive HTML portal — neither exists | Amend §10–§12 to the built truth (season projects + the honest-labels assessment regime) |
| TA-3 | P0 (fabricated-adjacent status) | Root README status table (S05 "in production", S06–10 "planned") contradicts the pushed reality | Regenerate from the season READMEs |
| TA-4 | P1 | Roadmap S07–S10 describe the retired plan (including "MCP and Agentic AI Integration" S08 chapters that were never written) | Rewrite S07–S10 sections from the built seasons |
| TA-5 | P1 | dependency-map §1 and glossary stale for S06–S10 (see PREREQUISITE_VALIDATION) | Rewrite/extend |
| TA-6 | P1 | 20 dangling relative links (wrong `../` depth) in 5 files | Fix the relative paths |

**No fabricated technical claims, citations, benchmark results, or spec behavior were found.** Every load-bearing external claim either verified live in this audit or is traceable to a recorded, dated verification against a primary source, with the failures honestly logged. The defects are concentrated in the *status and planning documents*, not in the technical content.
