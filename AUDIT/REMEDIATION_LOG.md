# Remediation Log

**Reconciled:** 2027-01-01 · **Branch:** `main` (the audit branch `audit/2026-12-comprehensive` was merged to main and deleted) · the audit was performed 2026-12-29 against the then-baseline `298f6d4`; its findings were remediated and merged as commits `2ae3262`–`79df22a`

## P0 — Critical (misleading claims; all fixed)

### R-01 · The root README described a different academy
- **Defect:** the season table listed the retired plan's S07–S10 titles; "Current status" said S05 "in production", S06–10 "planned"; the layout diagram listed `capstone/` and `interactive/` (0 files exist); the baseline section advertised framework chapters never built; the chapter total was 116 vs. 120 on disk.
- **Why a defect:** the front door contradicted the repository — a student would mis-plan the entire second half of the curriculum and hunt for artifacts that do not exist.
- **Files:** `README.md` (rewritten).
- **Correction:** the built academy's table (120 chapters, actual titles), the true status (all ten complete with dates), the actual layout (+ `AUDIT/`), the framework-free doctrine, the three deliberate exclusions disclosed, the honest-labels statement, the artifact ladder, the release status line.
- **Validation:** three-way consistency re-scan (README ↔ roadmap ↔ season READMEs) — zero mismatches; link scan clean.

### R-02 · The master course required nonexistent artifacts as acceptance criteria
- **Defect:** §10 (capstone platform), §11 (interactive portal), §12 items 7/8/10 described unbuilt deliverables as completion criteria.
- **Why a defect:** unverifiable acceptance criteria are a misleading completion claim.
- **Files:** `MCP_Agentic_AI_Master_Course.md`.
- **Correction:** §10 rewritten around the ten built season projects (with the amendment note); §11 rewritten as the built assessment regime; §12 criteria struck through with supersession notes, the ten verifiable criteria carry their audit evidence. §4's curriculum table amended (120 chapters, built titles).
- **Validation:** no remaining `capstone/`/portal references outside the amendment prose (S07's own "capstone" chapter-term is a different, legitimate usage).

### R-03 · The roadmap's S07–S10 described the retired plan
- **Defect:** "Agentic AI Frameworks", "MCP and Agentic AI Integration", "Multi-Agent Systems", "Production + Capstone" — none built as planned.
- **Why a defect:** the authoritative curriculum document contradicted the built seasons.
- **Files:** `curriculum/roadmap.md` (S07–S10 sections + milestones M7–M10 rewritten from the built seasons, with two evolution notes).
- **Validation:** roadmap ↔ season READMEs title/chapter match, all four seasons.

## P1 — High (all fixed)

### R-04 · Six Season 04 quiz keys missing the Q10 answer (EA-1)
- **Defect:** `quiz-04-07…04-12-key.md` stopped at Q9; each quiz's Q10 is a 25-point code question → the quizzes were ungradeable beyond 75/100.
- **Files:** the six key files (appended `### Q10 — Reference answer` in the established format: answer + grading guide + common traps + lesson citation).
- **Validation:** quiz/key correspondence re-scan 110/110; each new answer traced to the lesson's own doctrine (resolve-then-verify, time-driven bucket, layer rule, probe planes, scan gate, stderr/JSON/args-digest).

### R-05 · `labs/season-02/README.md` listed an obsolete lab set (EA-2)
- **Defect:** all 11 listed notebook names matched zero files on disk (an earlier naming scheme).
- **Correction:** the table rewritten to the 9 actual notebooks with their actual titles + the by-design note for the three lab-less chapters.
- **Validation:** README↔disk match 9/9.

### R-06 · 20 dangling relative links (TA-6)
- **Defect:** wrong `../` depth in 5 files (targets existed one level up).
- **Files:** `labs/season-01/README.md`, `labs/season-03/README.md`, `further-reading.md` ×3 (seasons 03/04/05).
- **Validation:** strict link scan over 840 files → 0 genuinely dangling (remaining hits are code-text false positives, individually verified).

### R-07 · Stale season status lines
- **Defect:** all ten season READMEs said "in production" (or had no status) — all ten seasons are complete.
- **Files:** all ten `seasons/season-XX/README.md`.
- **Validation:** 10/10 carry "complete — produced, validated, reviewed, approved (date)".

### R-08 · `curriculum/dependency-map.md` §1 stale for S07–S10 (PV-1)
- **Correction:** the season graph and hard-dependency table rewritten for the built arc (S06→S07→S08→S09→S10 inheritance discipline); the arc note added.
- **Validation:** table matches the season READMEs' prerequisite lines.

### R-09 · `curriculum/glossary.md` missing the arc's vocabulary (PV-2)
- **Correction:** 12 new entries (the envelope, the board, the fold, the priced hop, the seam, fixture-recorded, the drill harness, the tripwire, the evidence export, the two proofs, the hand-off, the wall) with season tags; the stale "forward terms" footer replaced.
- **Validation:** the terms now resolve for S06–S10 readers.

### R-10 · The S07 walrus-in-class-bases defect (F-01)
- **Defect:** `class DeliveryReceipt(BaseModel := Any):` rebinds `BaseModel` to `typing.Any` at import (verified by execution). Dead code.
- **Files:** `seasons/season-07/.../delivery.py` (removed).
- **Validation:** 29/29 tests green.

### R-11 · The validator harness defect (EA-4)
- **Defect:** the notebook validator (a) lived only in an ephemeral temp directory, (b) had no `__main__` guard → multiprocessing (spawn) notebooks re-executed in pool children (false negatives on lab-01-05).
- **Files:** `tools/validate_notebooks.py` (promoted + guarded), `tools/README.md` (usage + dependency story).
- **Validation:** lab-01-05 student + solution PASS under the fixed harness; the full 194-notebook sweep green (VALIDATION_RESULTS §1). *Honest note:* an intermediate version of this fix (setting the notebook namespace `__name__` to `"__main__"`) broke pydantic forward-ref resolution and produced false S08–S10 failures; it was reverted the same session — the guard alone is the correct fix.

## P2 — Medium (fixed unless noted)

### R-12 · Uncapped HTTP body read (F-02)
- `raw_mcp/http_transport.py`: Content-Length no longer dictates memory — 1 MiB cap, 413 on excess. **Validation:** 77/77 tests + a direct cap probe.

### R-13 · Live SSRF-shaped tool (F-03)
- `secure-monitoring-mcp/server.py`: `fetch_dashboard` fails closed until the practical's Part 3 wires the egress guard (the PRACTICAL-GAP preserved as assessment surface; the unguarded fetch no longer silently succeeds). **Validation:** 14/14 tests.

### R-14 · Unbounded task registry (F-15)
- `raw_mcp/server.py`: 1024-record cap; evict oldest terminal; refuse when all live. **Validation:** 77/77 tests.

### R-15 · 64-bit digests in trust positions (F-19)
- `fleet-bridge` `audit.py`/`connector.py`: identity and trace pins widened to `[:32]` (128-bit). **Validation:** 4/4 tests; demo/eval green; verdict SHIP.

### R-16 · lab-08-11's undeclared project dependency
- **Defect:** the lab imports `fleet_team_regional` but its §5 declared only pydantic.
- **Files:** both lab-08-11 notebooks (§5 now carries the `pip install -e` instruction).
- **Validation:** 2/2 PASS with the package present; the other seasons' composition labs checked — no similar imports.

### R-17 · Vendored node_modules in git (1,893 files)
- **Correction:** untracked + gitignored; `package.json`/lockfile remain the reproducibility contract (build + 26 tests verified offline against the on-disk tree, which is untouched).
- **Validation:** tracked file count 2,949 → 1,066; `git ls-files | grep node_modules` → 0.

### R-18 · Missing lab cross-references (EA-3)
- 11 student notebooks gained solution-path pointers; 24 solution notebooks gained back-links; `lab-03-12` added to the S03 labs README; S01's labs README now enumerates its 11 notebooks.
- **Validation:** 194/194 notebooks name both directions; the 34 modified notebooks re-executed clean.

## P3 — Documented, not changed (per the charter's discipline)

- F-05 (dedupe single-thread scope — the project's declared runtime), F-06/F-07/F-08/F-09/F-13 (S02 transport posture), F-10 (annotated broad excepts), F-11 (S02 scheduler-yield sleeps), F-12 (battery re-export indirection), F-14 (fixture key), F-17/F-18 (Rust blocking IO / TOCTOU window), F-20 (board's raw dicts) — all recorded in SECURITY_REVIEW.md §2 with file:line evidence.
- The competency framework's judgment layer (architecture defense, postmortem requirement) is recommended, not built (COMPETENCY_FRAMEWORK §3) — requires approval.
- numpy in S01/S02 labs: declared and load-bearing (ML foundations); the no-numpy doctrine is S05+ — classification, not a defect.

## Commit map (audit branch)

| Commit | Content |
|---|---|
| `2ae3262` | Batch 1: the six Q10 keys, the 20 links, the S02 labs README, cross-references |
| `d615fe2` | Batch 2: root README (P0), F-01/F-02/F-03/F-15/F-19 |
| `ef6097d` | Batch 3: roadmap, dependency-map, glossary, master course, season statuses, tools/ |
| `457abf5` | The node_modules untracking |
| (this commit) | Batch 4: lab-08-11 dependency declaration, the validator's forward-ref regression fix, AUDIT/ deliverables |

---

## Batch 5 — The 2027-01-01 final reconciliation (this batch)

The charter for this pass: verify everything against current `main`; correct the audit package's own inconsistencies; never present a fixed issue as active; make the validation reproducible.

| ID | Category | Defect | Correction | Validation |
|---|---|---|---|---|
| RC-01 | Statistics | The audit package reported **339 Python / 378 total / 572 combined** — arithmetic errors across the twelve suites (the true sums: 66+77+28+22+17+14+24+30+29+17+4+4 = **332**; 332+26+13 = **371**; 371+194 = **565**). Earlier documents also said "328" (a different miscount) and "367" | All figures corrected across the package; the two execution classes (project tests vs notebook executions) are now reported separately and never conflated | Re-run 2027-01-01 via `make audit-python` (332), `make audit-ts` (26), `make audit-rust` (13), `make audit-notebooks` (194) |
| RC-02 | Claim | "Independently validated (L4)" overstated the evidence: the audit was the academy's own QA process (same author as the curriculum), not external third-party review | Reclassified as **"repository-validated (L4)"** everywhere (README, BASELINE_STATUS §5, VALIDATION_RESULTS §6, FINAL_AUDIT_REPORT §9); L1–L4 defined explicitly in COMPETENCY_FRAMEWORK §5; L5 (production) never claimed | Text scan: no remaining "independently validated" claims outside the historical-annotation context |
| RC-03 | Baseline | The package described the pre-merge state ("main @ 298f6d4 untouched", "merge the audit branch", the deleted branch in every header) | All 14 headers reconciled; BASELINE_STATUS §6 and REPOSITORY_INVENTORY §8 rewritten to the current state (merged, pushed, branch deleted, `main` @ `79df22a`); FINAL_AUDIT_REPORT's merge recommendation marked done | git inspection + the stale-reference scan (0 remaining unannotated) |
| RC-04 | Reproducibility | No single validation entry point; the CI absence undocumented | `Makefile` with `make audit` (+ per-suite targets, non-zero exit on failure) and `tools/validate_docs.py` (links/quiz-key/template/key-separation) — both executed green end-to-end this pass; `.github/workflows/academy-validation.yml` created (5 jobs, the same targets) | `make audit-docs`, `audit-rust`, `audit-ts`, `audit-python`, `audit-notebooks` all run green; the workflow's YAML parses and its commands are the verified targets — **its first GitHub-runner execution is pending (OF-4, honestly NOT VERIFIED until then)** |
| RC-05 | Hygiene | The merge itself removed the working-copy `node_modules` (tracked at the old commit, untracked at the new one) — the earlier "tree stays on disk" statement became false after the merge; the TS suite was unrunnable until `npm ci` | Reproduced the reproducibility contract: `npm ci` restores the tree; the suite passes (26/26); REMEDIATION_LOG R-17's wording annotated; `.auditvenv/` added to `.gitignore` | `make audit-ts` green on the restored tree |
| RC-06 | Historical traceability | Risk: reconciling could erase the audit's own history | Preserved: every historical figure/finding remains, annotated with its correction (e.g. EA-5, VALIDATION_RESULTS §2's correction note); the headers state both the audit date and the reconciliation date | This log + the annotated documents |

**Batch 5 commits:** on `main`, following the merged audit batches (the branch workflow ended with the merge; this reconciliation works on `main` directly, per the standing authorization to publish the audited state).

---

## Batch 6 — The first CI run's findings (2027-01-01, after push)

The push triggered `academy-validation`'s first run (run 53176249228): **rust-tests PASS, docs-validation PASS; python-tests, ts-tests, notebooks FAIL.** The logs API requires admin rights, so the diagnosis below combines the check-run annotations ("exit code 2" = recipe failure) with a **clean-clone reproduction** (`git clone` to /tmp, run the targets) — which exposed a real defect the pre-built `.venv`s had masked:

| ID | Category | Defect | Correction | Validation |
|---|---|---|---|---|
| RC-07 | Dependency declaration (P1) | **S06's async tests need `pytest-asyncio`, which was installed ad hoc in the original `.venv` but never declared in the `dev` extra** — a fresh install (`uv pip install -e .`) has no pytest at all (pytest also undeclared as a *transitive* guarantee), and no async plugin: 9 of 30 tests fail in a clean environment. The pre-built venvs masked this for every earlier validation run. | `Makefile`: install `-e ".[dev]"`; S06's `pyproject.toml` dev extra now declares `pytest-asyncio>=1.5`; S03's three projects' dev extras now declare `anyio>=4` explicitly (their tests use `@pytest.mark.anyio`; previously it rode in transitively via the `mcp` SDK) | Clean-clone repro: before = 9 failed; after the fix, `make audit-python` passes 332/332 from scratch |
| RC-08 | CI observability (P2) | The failed jobs died silently: `npm ci --silent` under `set -e`, and the notebook sweep's output swallowed by the log file — no error surfaced in the annotations | `make audit-ts` and `make audit-notebooks` now print the failing output (the npm log tail / the FAIL lines) to stderr on failure; `npm ci` no longer `--silent`; the TS target also asserts `fail 0` explicitly | Local re-run green; the next CI run's log will carry the actual errors for any residual runner-specific failure |
| RC-09 | Open finding | The ts-tests and notebooks failures could not be reproduced in the clean clone (both pass locally: 26/26 and 194/194) — runner-specific causes remain unknown until the hardened recipes print them | OF-4 stays open until a CI run is green | The next run's evidence |
