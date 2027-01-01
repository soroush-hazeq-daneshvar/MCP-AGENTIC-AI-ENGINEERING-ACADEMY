# Competency Framework

**Reconciled:** 2027-01-01 · **Branch:** `main` (the audit branch `audit/2026-12-comprehensive` was merged to main and deleted) · the audit was performed 2026-12-29 against the then-baseline `298f6d4`; its findings were remediated and merged as commits `2ae3262`–`79df22a`

Whether the academy actually **measures** engineering competence — and what it should require per season. Three dimensions: **Knowledge** (can the student explain protocols/algorithms/architectures and defend decisions), **Implementation** (can they build/test/debug independently), **Engineering Judgment** (can they spot inappropriate architectures, weigh trade-offs, respond to failures).

## 1. What the academy measures today (evidence-based)

| Instrument | What it measures | Verdict |
|---|---|---|
| 120 per-chapter quizzes (Q1–Q9 MC/short + Q10 code-analysis, 100 pts, pass ≥ 80) | Knowledge + applied reading of real code defects (the Q10s are all "find the flaw in this teammate's code") | **Strong** — the Q10 code questions are genuine engineering-judgment probes (path containment, call-driven rate limiters, Dockerfile secrets, probe planes, CI gates, logging wire rules) |
| 10 season exams (pass ≥ 80) | Knowledge breadth + design essays (e.g. S07's cross-organization consortium design question) | **Strong** — essay questions demand defended trade-offs, not recall |
| 10 season practicals (rubric-graded) | Implementation + judgment: S04's closes four `PRACTICAL-GAP`s (SSRF guard, scope challenge, catalog fingerprint, security battery) with named acceptance tests | **Strong** — the gap-closing model is real implementation with security-test proof |
| 97 labs (student TODO + self-contained §14 validation) | Implementation (the student's code must pass the same validation the solution passes) | **Strong** — solutions don't bypass the objective (verified) |
| 10 season projects with test suites | Integration-level implementation; the reconciliation projects assert contracts in CI | **Strong** — but completion is self-reported |

**Gap analysis:** Knowledge and Implementation are measured rigorously. **Engineering Judgment is measured by the Q10/exam/practical design questions but not *certified* separately** — nothing requires the student to defend an architecture *choice* live, or to diagnose an *unfamiliar* failure. The exam essays approach this; a viva/oral-defense layer is the honest addition (below).

## 2. Recommended per-season criteria (the framework)

For every season: **Quiz ≥ 80 per chapter** · **Exam ≥ 80** · **Practical: all named acceptance tests green** · **Lab validation cells pass** · **the season project's own suite green**. Season-specific:

| Season | Knowledge floor | Implementation requirement | Judgment requirement |
|---|---|---|---|
| 01 | JSON-RPC/async/token math (quizzes 01-03/05/11) | ops-assistant runs offline (fake mode); TS or Rust lab tests green | Explain why the tool loop is hand-rolled (01-14's Q10 family) |
| 02 | Lifecycle, negotiation, -32022/-32020 (quizzes) | raw-mcp 77 tests green; the interop harness lab | Diagnose a dual-era failure from a trace (exam's interop essay) |
| 03 | SDK mapping + when-not-to-use (03-01) | one Python server + the client; TS/Rust labs green | The three-language trade-off defended (exam) |
| 04 | Threat classes: injection, SSRF, TOCTOU (Q10s) | **All four PRACTICAL-GAPs closed with tests** (the practical) | The security battery: one red signal per blocked attack |
| 05 | Bounded autonomy as data, not prompt (05-07) | infrastructure-agent 24 tests; the permission lattice | Why no framework: the opinion-about-your-machine argument, defended |
| 06 | Topologies, the fold, the board (manifesto) | fleet-response-team 30 tests | When a multi-agent topology is the *wrong* answer |
| 07 | At-least-once/dedupe, the priced hop (Q10s) | The distributed team's 29 tests; the k=3 battery | The trust-boundary design (the consortium essay) |
| 08 | Quorum, Byzantine, tenancy, the seam | fleet-team-regional 17 tests | The four limits' costs, priced and defended |
| 09 | Drills, contracts, the ledger (Q10s) | fleet-team-operational suite + the three commands | "Boring because rehearsed": design a drill for a novel failure |
| 10 | The bridge's law, the two proofs, the honest labels (Q10s) | fleet-bridge 4/4 + demo/eval/battery | **The hand-off walkthrough**: fill the four leaves' fields (the recognition exercise) and defend the honest state |

## 3. Certification discipline (recommended, per the charter)

1. **Do not award completion for file existence** — completion = the instruments above, evidenced by the student's own artifacts (quiz scores, test runs, filled leaves).
2. **The judgment layer**: add a per-season *architecture defense* — the student presents one design decision (their own, from the project) and one rejection (an approach they chose *against*), with the trade-offs priced. 20 minutes, pass/revise.
3. **Failure analysis**: the student must file one honest postmortem per season (the PostScore discipline the curriculum itself teaches — the closure's content, not "fixed").
4. **Reproducibility requirement**: any submitted project run must reproduce from a clean clone (`uv venv && uv pip install && pytest` — all projects already satisfy this; the notebooks must state their interpreter).
5. **The completion ladder** (per BASELINE_STATUS §5): content complete → code implemented → tests passed → **independently validated** (the audit's own level, achieved 2026-12-29) → production validated (never claimed; the wall's doctrine).

## 4. Honest limits of this framework

- The academy cannot verify quiz integrity (self-administered); the practicals and projects are the verifiable core.
- The judgment layer (§3.2) is a recommendation, not a built instrument — adopting it is a P3 enhancement requiring approval.
- The academy's own completion status (L4) attests the *materials*, not any student.
- **What L1–L4 mean, precisely (defined 2027-01-01):** L1 content complete (artifacts exist) · L2 code implemented (source present) · L3 own tests passed (the project suites green at their recorded run) · **L4 repository-validated: the full evidence — 371 project tests, 194 notebook executions, doc scans, citation checks — re-run against current `main` and reproducible by anyone from a clean checkout via `make audit`/CI.** L4 is *repository* validation performed by the academy's own QA process (the same author as the curriculum): it is not external third-party review, and it is never labeled as such. L5 (production validated) is a separate category the academy never claims: it would require real-world operation receipts, which the honest-labels doctrine assigns to the production team.
- Completing the academy demonstrates **knowledge acquisition, implementation capability, and exercised engineering judgment** (the Q10 code-defect analysis, the design essays, the practicals' gap-closing). It does **not** automatically certify professional production expertise; the recommended architecture-defense examination (§3.2) would strengthen the judgment dimension if adopted.