# Validation Results

**Reconciled:** 2027-01-01 · **Branch:** `main` (the audit branch `audit/2026-12-comprehensive` was merged to main and deleted) · the audit was performed 2026-12-29 against the then-baseline `298f6d4`; its findings were remediated and merged as commits `2ae3262`–`79df22a` · **Method:** every result below was produced by executing the artifact in question. Nothing is reported as passing without an observed PASS.

## 1. Notebooks (the full-repo sweep, post-remediation)

Harness: `tools/validate_notebooks.py` (promoted + fixed in this audit — see §5), interpreter: a dedicated validation venv with every lab's declared dependencies (`pydantic 2.14.4`, `mcp 2.4.0`, `opentelemetry-sdk`, `prometheus_client`, `httpx`, `jsonschema`, `numpy`, `anyio`, `pytest`, plus the S08 project package for lab-08-11).

| Season | Notebooks | Result |
|---|---|---|
| 01 | 22 | 22/22 PASS |
| 02 | 18 | 18/18 PASS (lab-02-11 is loopback-binding; one transient port race cleared on re-run, then 2/2 stable) |
| 03 | 20 | 20/20 PASS |
| 04 | 18 | 18/18 PASS |
| 05 | 16 | 16/16 PASS |
| 06 | 18 | 18/18 PASS |
| 07 | 20 | 20/20 PASS |
| 08 | 20 | 20/20 PASS (after the dependency-declaration fix on lab-08-11 — the lab imports the season project's package, now declared in its §5) |
| 09 | 20 | 20/20 PASS |
| 10 | 20 | 20/20 PASS |
| **Total** | **194** | **194/194 PASS** |

**Zero code defects found in any notebook.** The initial failures triaged to: (a) the audit venv missing declared dependencies (fixed by provisioning); (b) one missing dependency *declaration* (lab-08-11 — fixed in the lab); (c) two harness defects (the missing `__main__` guard; a venv whose anyio `entry_points.txt` was clobbered by an editable install — both fixed); (d) one transient port race (loopback-binding lab, stable on re-run).

## 2. Season projects (post-remediation re-run)

| Project | Suite | Result |
|---|---|---|
| ops-assistant | pytest | **66 passed** (live Ollama mode: env-limited by design — needs the local service; `OPS_ASSISTANT_FAKE=1` exits 0) |
| raw-mcp | pytest | **77 passed** (incl. the new 413-cap and registry-bound behavior) |
| fleet-client | pytest | **28 passed** |
| linux-ops-mcp | pytest | **22 passed** |
| monitoring-mcp | pytest | **17 passed** |
| k8s-status-mcp (TS) | tsc + node --test | build clean, **26 passed / 0 failed** |
| logsearch-mcp (Rust) | cargo test --offline | **13 passed / 0 failed** |
| secure-monitoring-mcp | pytest | **14 passed** (incl. the fail-closed fetch_dashboard) |
| infrastructure-agent | pytest | **24 passed** |
| fleet-response-team | pytest | **30 passed** |
| fleet-team-distributed | pytest | **29 passed** (incl. the F-01 fix) |
| fleet-team-regional | pytest | **17 passed** |
| fleet-team-operational | pytest | **4 passed** |
| fleet-bridge | pytest | **4 passed**; `demo`/`eval`/`battery` exit 0; the eval's verdict **SHIP** |

**Totals (re-run 2027-01-01 against current `main` @ `79df22a`, correcting the earlier arithmetic): 332 Python tests + 26 TypeScript + 13 Rust = 371 project test executions, 0 failures.** Separately, 194 notebook executions (§1). *The 2026-12 audit report previously stated "339 Python / 378 total" — that was an addition error across the twelve suites (66+77+28+22+17+14+24+30+29+17+4+4 = 332); the corrected figures here are from the re-run, executed via `make audit-python`.* Every project installs offline from its pyproject/package.json/Cargo.toml; no network access is needed for any green result above. `npm ci` restores the TypeScript tree from the lockfile (verified on a clean tree after the merge removed the working-copy node_modules).

## 3. Static consistency (post-remediation)

| Check | Result |
|---|---|
| Dangling relative links (strict scanner, 840 files) | **0** (the 15 loose-regex hits are code-text false positives, e.g. regex literals like `[a-zA-Z0-9._-]*` — verified individually) |
| Quiz ↔ key correspondence | 110/110 pairs; question counts now match in **110/110** (the six S04 Q10 gaps fixed) |
| Key separation | **0 leaks** (student notebooks never contain solution content; the stub idiom is the sanctioned `TODO(student)` pattern) |
| Lesson template | 120/120 lessons with §1–§18 in order, zero deviations |
| Cross-references | 194/194 notebooks now name both directions (student → solution path; solution → student path) |
| Framework/broker imports | **0** in code (prose mentions only, all clearly positional) |
| Season status lines | 10/10 updated to complete-with-dates |
| README/roadmap/master-course vs. disk | reconciled (the three-way drift table closed — see REMEDIATION_LOG) |

## 4. External claims (live re-verification)

| Claim | Result |
|---|---|
| 47/47 arXiv identifiers cited across the curriculum | **all resolve** via the official export API; titles match their stated use (REFERENCE_VALIDATION.md) |
| MCP spec `2026-07-28` pages (stdio, Streamable HTTP) | **live**: the SIGTERM shutdown ladder, newline framing, `MCP-Protocol-Version` (16×), `text/event-stream` (12×), Origin validation all present in the served pages |
| SDK doc hosts (py/ts), a2a-protocol.org, docs.ollama.com | all HTTP 200 |
| Sedona Conference (S10's legal lineage) | honestly logged unreachable (HTTP 522) in the season's register; never cited as fetched |

## 5. Known limitations (honest)

1. `lab-01-05` (concurrency) and other multiprocessing notebooks depend on the harness's `__main__` guard — the promoted validator has it; the older ephemeral copy does not. Both fixed-copy runs are PASS.
2. `lab-02-11` binds loopback sockets; under heavy parallel load a port race can transiently fail the first run (observed once, stable on re-run). This is a real (if minor) flake surface, inherent to loopback-binding labs — documented, not fixed (the alternative — fixed ports — is worse).
3. `lab-08-11` imports the season project's package; the declaration is now in the lab, but a student running an isolated notebook venv must `pip install -e` the project first (the README table notes it too).
4. The S04 `PRACTICAL-GAP`s are intentionally unwired (the practical's assessment surface); `fetch_dashboard` now fails closed rather than silently succeeding.
5. The `ops-assistant` live mode requires a local Ollama (graceful, documented).
6. Sleep-based timing exists in ~15 S02 client tests as scheduler yields (low risk, documented); S06–S10 tests are causally asserted and sleep-free.

## 6. Verdict

**Repository-validated (L4, per the corrected ladder definition in BASELINE_STATUS §5):** all 194 notebooks execute clean; all 371 project tests pass; the static invariants hold; the external claims verify. All of it is reproducible from a clean checkout via `make audit` and in CI (`.github/workflows/academy-validation.yml`). This is *repository* validation — performed by the academy's own QA process, not an external third-party review; the distinction is stated in COMPETENCY_FRAMEWORK §5. The remaining limitations above are documented, bounded, and none is a correctness defect in the curriculum's content.
