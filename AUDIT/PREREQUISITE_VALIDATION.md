# Prerequisite Validation

**Reconciled:** 2027-01-01 · **Branch:** `main` (the audit branch `audit/2026-12-comprehensive` was merged to main and deleted) · the audit was performed 2026-12-29 against the then-baseline `298f6d4`; its findings were remediated and merged as commits `2ae3262`–`79df22a`

Validation of (a) the academy's stated study prerequisites and (b) the internal season-to-season and chapter-to-chapter dependency claims.

## 1. Stated entry prerequisites (external students)

Source: `curriculum/prerequisites.md` (verified 2026-12-19), root README "Audience Profile" (master course §2).

| Claim | Verified against | Verdict |
|---|---|---|
| Python fluency required at entry | S01 lessons use Python from chapter 01-01 onward with no hand-holding; TS/Rust labs assume prior async knowledge | **Consistent** |
| 8–16 GB RAM, CPU-only sufficient | Every lab is offline/deterministic (scripted reasoners; no GPU); the heaviest artifacts are the S07 multi-process labs (subprocess-based, memory-light) | **Consistent** |
| No paid APIs | Banned-dependency scan of labs/projects (see VALIDATION_RESULTS.md): no openai/anthropic/etc. imports; Ollama optional and guarded | **Consistent** |
| Optional local Ollama (`llama3.2`-class) | Live-model sections are guarded/optional; the one live-mode CLI path fails gracefully offline (ops-assistant exit 2 with a clear tip; fake mode exit 0) | **Consistent** |

## 2. Season-to-season prerequisites (the gate chain)

Each season README states its prerequisites; the built content was checked for whether the prerequisite is actually load-bearing:

| Season | Stated prerequisite | Load-bearing in content? | Verdict |
|---|---|---|---|
| 02 | S01 (JSON-RPC, async, transports) | Yes — S02's lifecycle/negotiation builds directly on 01-03/01-04 | OK |
| 03 | S02 (lifecycle, negotiation) | Yes — servers implement S02's protocol shapes | OK |
| 04 | S03 (working servers) | Yes — hardens the S03 fleet | OK |
| 05 | S04 complete + named chapters (01-14, 02-04/11, 03's fleet, 04-05/06/08) | Yes — the S05 README names them and S05's agent loop is 01-14's loop promoted; the fleet bridge speaks S02's protocol to the S03 servers | OK — the most specific prerequisite statement in the repo |
| 06 | S05 (loop, bounded autonomy, HITL) | Yes — S06's executor *is* S05's, extended to many agents | OK |
| 07 | S06 (in-process MAS, contracts) | Yes — S07's stated purpose is to prove S06's contracts survive the process boundary | OK |
| 08 | S07 (distributed team, boundary, doctrine) | Yes — pays S07's four named limits one-for-one | OK |
| 09 | S08 (regional fleet, paid limits, third manifesto) | Yes — pays S08's four named assignments | OK |
| 10 | S09 (operational fleet, fourth manifesto's inheritance) | Yes — bridges S09's four named realities | OK |

**Verdict: the season gate chain is sound and unusually well-documented** (each README names both the season and the specific load-bearing chapters). The progression requirement in the charter (foundations → MCP fundamentals → MCP engineering → MCP security/production → agentic fundamentals → advanced architectures → distributed systems → production hand-off) is satisfied by the built sequence, with the framework-survey and A2A-deep-dive exclusions disclosed in CURRICULUM_REVIEW.md §2.

## 3. Chapter-level prerequisites (dependency-map.md)

- `curriculum/dependency-map.md` contains chapter-level dependency tables **only for Season 01** (§2). Seasons 02–10 have **no chapter-level dependency tables** — a documentation gap (P2), not a content defect: the per-lesson §3 "Prerequisites" sections were spot-checked in S05/S07/S10 and are specific (e.g. S05's lesson 05-01 lists 01-14 and the Ops Assistant project).
- The season-level graph (§1) is **stale for S07–S10** (still shows Frameworks → Integration → Multi-Agent → Capstone). P1 fix (see CURRICULUM_REVIEW §3).
- §3 "Cross-season artifact continuity" table and §4 "Progression gates" were checked against the built artifacts: the continuity entries (Ops Assistant → S05's agent; S03 fleet → S04 hardening → S05 tools) are accurate; the gates (quiz ≥ 80, exam ≥ 80, review approval) match the master course's policy and the observed git history.

## 4. Environment prerequisites (reproducibility)

| Project | Declared deps | Reproducible offline? | Evidence |
|---|---|---|---|
| All 12 Python projects | pyproject.toml each | Yes (12/12 `.venv`s in sync; 332 tests pass without network) | PROJECT_TESTS.md |
| k8s-status-mcp (TS) | package.json + lockfile; node_modules vendored | Yes (build + 26 tests pass offline) — but the vendored tree is a hygiene defect (see INVENTORY §5) | PROJECT_TESTS.md |
| logsearch-mcp (Rust) | Cargo.toml; `cargo test --offline` passes | Yes (13 tests) | PROJECT_TESTS.md |
| Notebooks (194) | pydantic (+ stdlib); some S01/S02 labs use httpx/websockets-style stdlib-adjacent deps | Being validated (NOTEBOOK_VALIDATION.md) | in progress |

## 5. Findings summary

| ID | Severity | Finding |
|---|---|---|
| PV-1 | P1 | dependency-map §1 season graph stale for S07–S10 (retired plan) |
| PV-2 | P1 | glossary missing S06–S10 terms (0–2 entries for seasons carrying the arc's densest vocabulary) |
| PV-3 | P2 | chapter-level dependency tables exist only for S01 |
| PV-4 | P1 | root README season table/status contradicts the built prerequisites chain (a student reading it would mis-plan seasons 07–10 entirely) |
| PV-5 | P3 (disclose, don't build) | No framework-survey chapter and no dedicated A2A deep-dive chapter — deliberate exclusions under the framework-free doctrine; must be stated as such in the roadmap rather than silently absent |
