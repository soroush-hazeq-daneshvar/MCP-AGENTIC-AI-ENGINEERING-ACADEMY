# Documentation Map

**Reconciled:** 2027-01-01 · **Branch:** `main` (the audit branch `audit/2026-12-comprehensive` was merged to main and deleted) · the audit was performed 2026-12-29 against the then-baseline `298f6d4`; its findings were remediated and merged as commits `2ae3262`–`79df22a`

What each document is, what it claims, and whether it matches the built repository. "Drift" = the document describes something other than what exists.

## 1. Root-level documents

| Document | Role | State vs. reality |
|---|---|---|
| `README.md` | Front door: what the academy is, layout, season table, study workflow, status, verified baseline | **DRIFTED (P0/P1)**: layout lists nonexistent `capstone/`, `interactive/`; season table lists retired S07–S10 titles and wrong chapter counts (116 vs 120); "Current status" stale (S05 "in production", S06–10 "planned"); baseline section advertises framework chapters never built; "TypeScript and Rust lab projects" overstated (S01/S03 only) |
| `MCP_Agentic_AI_Master_Course.md` | Policies: mission, audience, languages, curriculum structure, chapter format (18 sections), lab standards, grading (≥80, keys separate), source-validation policy, season workflow | **§1–§9: accurate and honored** (18-section format verified across all 120 lessons; keys separate; ≥80 policy present; source-validation policy followed — per-season `references/official-sources.md` files exist). **§10 (Capstone), §11 (Interactive Portal), §12 (acceptance items 7, 8, 10): describe artifacts that do not exist (P0 misleading acceptance criteria)** |

## 2. Curriculum documents (`curriculum/`)

| Document | State vs. reality |
|---|---|
| `roadmap.md` | Seasons 01–06 accurate (titles, chapters, hours, labs). **Seasons 07–10 drifted (P0)**: describes retired plan (Frameworks / MCP Integration / Multi-Agent / Production+Capstone). Pacing model (~800 h) still serviceable but per-season hours for 07–10 need re-derivation from the actual season READMEs |
| `prerequisites.md` | Verified 2026-12-19; hardware policy (8–16 GB, CPU-only) matches the built seasons' policies |
| `dependency-map.md` | Chapter-level dependency graph. Needs spot-check against evolved S07–S10 chapter codes (Phase 2) |
| `glossary.md` | "Living document — grows every season". Needs verification that S06–S10 terms (the fold, the priced hop, the seam, fixture-recorded, the wall) are present (Phase 2) |
| `research-references.md` | Verified source register (2026-12-19) + pointer to per-season reference files. Per-season files carry later verification dates (e.g. S10: 2026-12-29) — consistent design |

## 3. Per-season documents

| Document | State vs. reality |
|---|---|
| `seasons/season-XX/README.md` | Structure accurate (chapter arcs, lab mapping, quiz mapping, project). **Status lines stale in all ten** ("in production") — P1. Seasons 05–10 carry the doctrine banners (no frameworks, offline/deterministic, honest labels) accurately |
| `seasons/season-XX/lessons/*.md` | 120 lessons, 18 numbered sections each — uniform template honored (heading scan, all seasons) |
| `seasons/season-XX/exercises/*.md` | 120 sets, one per lesson |
| `seasons/season-XX/architecture/*.md` | 4–5 per season (design docs) |
| `seasons/season-XX/references/official-sources.md` | Per-season verified source register with fetch dates — the source-validation policy's per-season evidence |
| `seasons/season-XX/season-project/` | Present for all ten (S03 has five projects across three languages) |

## 4. Labs

| Document | State |
|---|---|
| `labs/season-XX/README.md` | Present for all ten; maps chapters → labs (chapters without labs are named, e.g. the season's opening and closing chapters) |
| `labs/season-XX/lab-*.ipynb` + `solutions/*-solution.ipynb` | 97 + 97. Student notebooks link their solution; solutions link back (verified for S10 in its review; full-repo scan in VALIDATION_RESULTS.md) |
| `labs/season-01/typescript/async-rust-lab` equivalents | `labs/season-01/typescript/async-ts-lab` (package.json) and `labs/season-01/rust/async-rust-lab` (Cargo.toml) — real, runnable multi-language labs |

## 5. Assessments

| Document | State |
|---|---|
| `assessments/season-XX/quizzes/*.md` | One per lesson (120 total) |
| `assessments/season-XX/answer-keys/*.md` | 140 total: quiz keys + exam key + practical key (2 extra per season — intentional) |
| `exam-season-XX.md`, `practical-season-XX.md`, `grading-rubric-season-XX.md`, `remediation-season-XX.md` | Present for all ten seasons |

## 6. The single-source-of-truth problem (Phase 8 target)

Today, season facts (titles, chapter counts, hours, status) are stated in **four places**: root README, roadmap, master course, and each season README. They disagree. The remediation establishes: **season READMEs are the source of truth for season facts**; root README, roadmap, and master course are derived views that must quote them; the status table is generated from a single machine-readable source (see VALIDATION_RESULTS.md / REMEDIATION_LOG.md for the fix).
