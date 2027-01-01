# Repository Inventory

**Reconciled:** 2027-01-01 · **Branch:** `main` (the audit branch `audit/2026-12-comprehensive` was merged to main and deleted) · the audit was performed 2026-12-29 against the then-baseline `298f6d4`; its findings were remediated and merged as commits `2ae3262`–`79df22a`

Every number below was counted from the working tree on the audit branch, not inferred from documentation.

## 1. Top-level layout

| Path | Purpose | Files (excl. .venv/__pycache__/node_modules/target) |
|---|---|---|
| `README.md` | The academy front door (root) | 1 |
| `MCP_Agentic_AI_Master_Course.md` | Master course document: policies, format, grading, acceptance criteria | 1 (210 lines) |
| `curriculum/` | Roadmap, prerequisites, dependency map, glossary, verified source register | 5 |
| `seasons/season-01 … season-10/` | Lessons, exercises, architecture, references, season projects | 2,537 |
| `labs/season-01 … season-10/` | Jupyter notebooks (+ solutions), TypeScript and Rust lab projects | 1,110 |
| `assessments/season-01 … season-10/` | Quizzes, answer keys, exams, practicals, rubrics, remediation | 300 |
| `AUDIT/` | This audit's deliverables | created by this audit |

**Total tracked files (git):** 2,949 · **Total commits:** 110 · **Git history begins:** `139a336` (initial README).

## 2. Per-season content inventory (actual, counted)

| Season | Lessons | Exercises | Quizzes | Answer keys | Exam/practical/rubric/remediation | Labs (student) | Solutions | Labs README |
|---|---|---|---|---|---|---|---|---|
| 01 | 14 | 14 | 14 | 16 | 4 | 11 | 11 | Y |
| 02 | 12 | 12 | 12 | 14 | 4 | 9 | 9 | Y |
| 03 | 12 | 12 | 12 | 14 | 4 | 10 | 10 | Y |
| 04 | 12 | 12 | 12 | 14 | 4 | 9 | 9 | Y |
| 05 | 10 | 10 | 10 | 12 | 4 | 8 | 8 | Y |
| 06 | 12 | 12 | 12 | 14 | 4 | 10 | 10 | Y |
| 07 | 12 | 12 | 12 | 14 | 4 | 10 | 10 | Y |
| 08 | 12 | 12 | 12 | 14 | 4 | 10 | 10 | Y |
| 09 | 12 | 12 | 12 | 14 | 4 | 10 | 10 | Y |
| 10 | 12 | 12 | 12 | 14 | 4 | 10 | 10 | Y |
| **Total** | **120** | **120** | **120** | **140** | **40** | **97** | **97** | 10 |

**Chapter total is 120, not the 116 claimed in the root README** (see BASELINE_STATUS.md).

Answer keys exceed quizzes by 2 per season (exam key + practical key), which is intentional design (keys kept separate from student material). Season 01 has 14 quizzes for 14 lessons — consistent.

## 3. Season projects (actual)

| Season | Project(s) | Language | Test files (counted) |
|---|---|---|---|
| 01 | `ops-assistant` | Python (+ TS/Rust labs in `labs/season-01/typescript/`, `labs/season-01/rust/`) | 6 (pytest) |
| 02 | `raw-mcp` | Python | 7 |
| 03 | `fleet-client`, `linux-ops-mcp`, `monitoring-mcp` (Python) · `k8s-status-mcp` (TypeScript) · `logsearch-mcp` (Rust) | Python + TS + Rust | 17 pytest (fleet-client/linux-ops/monitoring), 2 TS, Rust present |
| 04 | `secure-monitoring-mcp` | Python | 17 |
| 05 | `infrastructure-agent` | Python | 6 |
| 06 | `fleet-response-team` | Python | 4 |
| 07 | `fleet-team-distributed` | Python | 3 |
| 08 | `fleet-team-regional` | Python | 2 |
| 09 | `fleet-team-operational` | Python | 2 |
| 10 | `fleet-bridge` | Python | 4 (pytest, 4/4 pass at baseline) |

Note: test counts in this table are *file* counts found by name patterns; actual executed results are in AUDIT/VALIDATION_RESULTS.md (Phase 5/9).

## 4. Languages actually present

| Language | Evidence |
|---|---|
| Python | All seasons: lessons' examples, 94 of 97 labs (notebooks), 8 of 11 season projects |
| TypeScript | `labs/season-01/typescript/async-ts-lab/` (7 source/test files, package.json present), lesson 01-07, `seasons/season-03/season-project/k8s-status-mcp/` (node_modules vendored in git — see finding below) |
| Rust | `labs/season-01/rust/async-rust-lab/` (src + tests, Cargo.toml present), lesson 01-08, `seasons/season-03/season-project/logsearch-mcp/` (target/ build output on disk, untracked) |

## 5. Generated / vendored files in git (hygiene finding)

| Class | Count | Location | Tracked? |
|---|---|---|---|
| `node_modules/` trees | 1,893 files | `seasons/season-03/season-project/k8s-status-mcp/node_modules/` | **YES — committed to git** |
| `target/` build outputs | ~21 source files under `labs/season-01/rust/async-rust-lab/target/` and `logsearch-mcp/target/` | both | No (untracked, but also **absent from .gitignore**) |
| `.venv/` | 12 dirs | per-project | No (gitignored) |
| `node_modules/` in .gitignore | — | — | **ABSENT** |
| `target/` in .gitignore | — | — | **ABSENT** |

The vendored `node_modules/` (1,893 tracked files, including compiled `.bin/` shims and package internals) is the single largest hygiene defect: it bloats every clone and can drift from `package-lock.json`. Remediation candidate (P1): add `node_modules/` and `target/` to `.gitignore`, `git rm --cached` the vendored tree, and preserve the project's `package.json`/lockfile as the reproducibility contract.

## 6. Duplicate / obsolete / contradictory documents

| Item | Finding |
|---|---|
| Root README season table | Describes the *original plan* (S07 "Agentic AI Frameworks", S08 "MCP and Agentic AI Integration", S09 "Multi-Agent Systems…", S10 "Production Agentic AI Engineering + Capstone") — contradicts the built seasons 07–10 (see BASELINE_STATUS.md §3) |
| Root README "Current status" | Stale: says S05 "In production (STEP 2)", S06–10 "Planned" — all ten seasons are in fact complete and pushed (main through `298f6d4`) |
| Root README "Repository layout" | Lists `capstone/` and `interactive/` directories — **neither exists in the repository** |
| Master course §10 (Capstone) and §11 (Interactive Learning Portal) | Describe deliverables that do not exist; §12 Final Acceptance Criteria requires the portal and capstone — unverifiable criteria |
| `curriculum/roadmap.md` | Seasons 07–10 sections describe the original plan, not the evolved actual curriculum; seasons 01–06 match |
| Per-season README status lines | All ten season READMEs carry a "Status: in production" style line — all ten are stale (see check 8 in AUDIT/VALIDATION_RESULTS.md) |
| Lesson templates | Uniform: every one of the 120 lessons carries 18 numbered sections (verified by heading scan) |

## 7. Authoritative document determination

| Role | Authoritative source (actual content) | Notes |
|---|---|---|
| Per-chapter ground truth | `seasons/season-XX/lessons/`, `exercises/`, `labs/season-XX/` | 120 lessons, 120 exercise sets, 97 labs — the built work |
| Per-season structure | `seasons/season-XX/README.md` | Accurate per season (chapter arcs, labs, quizzes); status lines stale |
| Roadmap | `curriculum/roadmap.md` | Accurate for seasons 01–06; **drifts for 07–10** |
| Policies/grading | `MCP_Agentic_AI_Master_Course.md` | §1–§9 accurate and honored by the built work; §10–§12 describe unbuilt deliverables |
| Front door | `README.md` | Most drifted document (status, season table, layout) |

## 8. Git state

- Branch at audit start: `main` @ `298f6d445eb418be6697cb8571a3a5ba995c3283` ("Season 10 review pass: the honest note completed, all scans green").
- Audit work was performed on branch `audit/2026-12-comprehensive` (created from that baseline; `main` untouched during remediation), then fast-forward-merged: **`main` is now at `79df22a`** (the audit-batch head), pushed to `origin/main`, branch deleted.
- Working tree: clean throughout.
- **Note (2027-01-01 reconciliation):** the tracked-file count in §1 (2,949) was the pre-remediation figure; after the node_modules untracking it is **1,072** (1,066 at `79df22a` + this reconciliation's additions). The commit count was 110 at baseline; it is now 115+.
