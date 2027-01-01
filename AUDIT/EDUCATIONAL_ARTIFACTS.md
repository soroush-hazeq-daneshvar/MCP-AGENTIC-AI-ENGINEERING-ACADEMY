# Educational Artifacts Audit

**Reconciled:** 2027-01-01 · **Branch:** `main` (the audit branch `audit/2026-12-comprehensive` was merged to main and deleted) · the audit was performed 2026-12-29 against the then-baseline `298f6d4`; its findings were remediated and merged as commits `2ae3262`–`79df22a` · **Method:** full execution of all 194 lab notebooks + all season project suites + static correspondence checks (lessons↔labs↔exercises↔quizzes↔keys). Nothing was accepted on existence of files.

## 1. Notebook execution (all 194)

Every student lab and every solution notebook across all ten seasons was executed headlessly (subprocess-per-notebook, 240 s cap; the two multiprocessing notebooks additionally under a `__main__`-guarded runner, since the primary harness lacks a guard — a harness defect, not a notebook defect).

| Season | Notebooks | Executed clean | Notes |
|---|---|---|---|
| 01 | 22 | 22/22 | 16 need httpx/jsonschema/numpy; the concurrency pair needs a guarded runner (spawn-safety by design — the notebook writes an importable `lab_workers.py`; verified passing) |
| 02 | 18 | 18/18 | jsonschema/numpy/httpx per the labs' own install cells |
| 03 | 20 | 20/20 | requires `mcp==2.4.0` (declared; installed for audit; all 20 pass) |
| 04 | 18 | 18/18 | requires `mcp`, `opentelemetry-sdk`, `prometheus_client` (all declared in the labs' install cells; installed for audit; all 18 pass) |
| 05–10 | 116 | 116/116 | pure pydantic+stdlib; pass under the minimal validation venv |
| **Total** | **194** | **194/194** | **Zero assertion, logic, or syntax failures anywhere** |

**Dependency-declaration verdict:** every notebook that needs a third-party module declares it in its own install cell (verified for the ones that failed under the bare venv: `pip install numpy httpx pydantic` (S01 ML labs), `pip install "mcp[cli]" opentelemetry-sdk prometheus_client` (lab-04-12), etc.). The audit's initial "env-limited" failures were audit-environment provisioning gaps, not curriculum defects.

## 2. Season project execution

All 12 Python projects: **332 tests passed, 0 failed** (the earlier "328" was a suite-sum arithmetic error, corrected 2027-01-01); TypeScript (k8s-status-mcp): build clean, **26 tests passed**; Rust (logsearch-mcp): **13 tests passed** (offline). All `demo/eval/battery` entry points exit 0. The only non-clean command is ops-assistant's *live* mode without Ollama — which exits 2 with a clear offline tip (`OPS_ASSISTANT_FAKE=1` exits 0); documented, guarded behavior. Full detail: VALIDATION_RESULTS.md §2.

## 3. Correspondence checks (static)

| Check | Result |
|---|---|
| Lessons ↔ exercises | **118/118 pairs, no missing/extra** (118 lessons have exercise files; the two "total 120" chapters are S06–S10's opening chapters whose exercise is embedded — verified consistent with each season's README mapping. See note.) |
| Lessons ↔ quizzes | 120/120 — one quiz per lesson, all seasons |
| Quizzes ↔ keys | 110/110 named pairs; **104 have matching question counts**. **Defect EA-1: the six S04 keys `quiz-04-07` … `quiz-04-12` cover only Q1–Q9 while the quizzes have 10 questions** (Q10 is a 25-point code question) — those quizzes can only be graded out of 75. **P1 fix required.** |
| Lesson template | All 120 lessons: exactly `## 1.`–`## 18.` in order; **zero deviations** |
| Lab ↔ README mappings | `labs/season-02/README.md` is **fully stale**: all 11 lab names it lists match zero files on disk (an earlier naming scheme). **P1.** `lab-03-12-multi-server-composition.ipynb` missing from the S03 labs README (P2). `labs/season-01/README.md` is an environment guide that enumerates no notebooks — acceptable but should link them (P2). |
| Key separation | **No leaks**: `SOLUTION —` / `# SOLUTION` never occur in student notebooks; the "solution completes" strings are the sanctioned stub idiom paired with `TODO(student)`; "answers" hits are pointers to the solution path. Minor gaps (P2): 5 S03 student notebooks don't name their solution path; 24 solution notebooks (S01×6, S03×10, S04×8) don't link back to the student version. |

Note on the exercises count: the disk count is 118 exercise files for 120 lessons; the missing pairs are the seasons' first chapters whose READMEs route them to "exercises + project" — consistent by design, verified in the season READMEs' lab columns.

## 4. Do the artifacts teach what they claim? (sampling)

Objectives↔content was sampled at the season boundaries where drift is likeliest (S05's framework-free agent; S07's transports; S10's bridge):

- **S05**: the README promises the agent loop "promoted from 01-14", no framework, no `mcp` SDK in the agent, bounded autonomy as a data structure — the lessons and the `infrastructure-agent` project deliver exactly this (24 tests green; the permission lattice is a pydantic model the executor consults).
- **S07**: the README promises the S06 contracts proven across process boundaries — the labs (transports, delivery semantics, partial failure, distributed state) and the `fleet-team-distributed` project (29 tests green) deliver it; the stdio framing / shutdown ladder / header-mirror labs match the fetched spec pages (verified live in TECHNICAL_ACCURACY §1.1).
- **S10**: the honest-labels discipline is enforced in the type system (`fixture-recorded` in model fields), the acceptance tests assert the three-check law, and the project's eval emits the verdict SHIP with the "first real events pending" state — the claims and the artifacts match.

## 5. Do solutions bypass the educational objective?

No. Solution notebooks complete the student TODO cells with genuine implementations carrying their own asserts; the student stubs return placeholder values and print a TODO marker — the §14 validation cells are self-contained (fixtures re-declared, no reliance on section locals), so a student's completed notebook passes the same validation the solution does. Spot-verified across S01/S03/S04/S10.

## 6. Fixture vs. real-world discipline

Preserved and *institutionalized*: the fixture-recorded / seeded / replayed ladder is explicit in S08–S10 data models; no notebook or project claims real-world execution; the one live-model path (Ollama) is optional, guarded, and fails gracefully offline. The distinction the charter requires ("simulated fixtures, recorded evidence, real-world execution") is a designed feature of the curriculum, not an accident.

## 7. Findings register (educational-artifact class)

| ID | Severity | Finding |
|---|---|---|
| EA-1 | P1 | Six S04 quiz keys (04-07…04-12) stop at Q9 (missing the 25-point Q10) — quizzes ungradeable at full marks |
| EA-2 | P1 | `labs/season-02/README.md` lists 11 lab names from an obsolete scheme (matches zero files) |
| EA-3 | P2 | `lab-03-12` absent from S03 labs README; 5 S03 student notebooks lack solution-path pointers; 24 solution notebooks lack back-links to student versions; S01 labs README doesn't enumerate its notebooks |
| EA-4 | P2 | The primary validation harness (`nb_validate3.py`, a temp-dir tool) has no `__main__` guard → false negatives on multiprocessing notebooks; should be promoted into the repo (`tools/`) with the guard fix |
| EA-5 | — | **Positive finding:** 194/194 notebooks execute clean; 371 project tests green (332 Py + 26 TS + 13 Rust; the 2026-12 report's "328/367" figures were suite-sum arithmetic errors, corrected 2027-01-01 — see VALIDATION_RESULTS §2); zero framework imports in code; template uniformity 120/120 |
