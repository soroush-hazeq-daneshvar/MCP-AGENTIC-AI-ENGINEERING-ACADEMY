# Season 04 — Practical Assessment

| | |
|---|---|
| **Season** | 04 — Advanced MCP, Security and Production |
| **Project** | Season project **Secure Remote Monitoring MCP** (`seasons/season-04/season-project/secure-monitoring-mcp/`) |
| **Estimated effort** | 4–5 hours |
| **Total points** | 100 |
| **Pass mark** | ≥ 80 |
| **Conditions** | Open book, lab environment required; **offline-capable** — no network, no cluster, no paid APIs |
| **SDK** | Real SDK only: Python `mcp` 2.4.0 (pinned in the project's `pyproject.toml`) |

---

## Student instructions

- This is a **build** assessment. You extend the season project's hardened server with four security capabilities — the ones the season's chapters built as patterns, now proven against the project's real middleware stack.
- This file contains **only the brief**. The reference solution outline and the full grading checklist live in `assessments/season-04/answer-keys/practical-season-04-key.md` — instructor material. Do not open it before submitting.
- Submit: your diff (new/changed files), the test output showing all tests passing, and the security-test matrix from Part 4 filled with your results.
- **Real SDK only.** The server uses the pinned `mcp` 2.4.0 with `AuthSettings`, `TokenVerifier`, `TransportSecuritySettings`, and the contextvar `get_access_token()`.
- **All tests offline.** The fake AS (fixture JWKS + frozen tokens) from the project's test suite covers every auth path; no staging AS, no network, no cluster.

---

## 1. Context

`secure-monitoring-mcp` is the season project: monitoring-mcp (from Season 03) hardened with the season's controls — the `JwksTokenVerifier` (04-03), the edge allowlist (04-04), the injection-hardened tool set (04-05), the SSRF-guarded egress (04-06), the audit chain (04-08), the layered limiter (04-08), and the observability stack (04-12).

The project as shipped has the skeleton: the server, the fake AS fixtures, the edge middleware, and the audit chain — with four gaps marked `# PRACTICAL-GAP` in the source. Your task: close all four, each proven by the tests named below.

---

## 2. Part 1 — The step-up scope challenge (25 pts)

**The gap:** the server's `restart_service` tool checks `metrics:admin` in its handler but does not *signal* the step-up path — a client receiving the refusal has no machine-readable challenge to act on.

**Build:**
1. The refusal path returns a structured scope challenge (the 403-shaped `ToolError` message carrying the missing scope name — the pattern the 04-03 client reads to compute the step-up union).
2. A client-side `step_up_and_retry` test helper: given the refusal, compute the union of the current fixture token's scopes + the challenged scope, mint a new fixture token with the union (the fake AS helper exists), retry the call, and succeed.
3. The test: `read_only_token` → refusal with the challenge → step-up → success; and the union rule preserved (the step-up token's scopes are a *superset* — assert the original scope survives).

**Acceptance:** `tests/test_step_up.py` — the full round-trip green; the challenge is machine-readable (a test parses it without regex).

---

## 3. Part 2 — The catalog fingerprint (20 pts)

**The gap:** the server has no rug-pull detection — the tool catalog is trusted as shipped.

**Build:**
1. `catalog_fingerprint()` — hash the (name, description, inputSchema) tuples from `tools/list`, sorted; persist the approved fingerprint in the project's config directory.
2. A `verify_catalog()` check wired into the test suite (the CI drift alert's local form): a mutation of any description changes the fingerprint and fails verification.
3. The test: fingerprint the shipped catalog (matches the persisted value); mutate one description in a copy; assert the mismatch is detected *and names the tool* (the diff report identifies which entry drifted).

**Acceptance:** `tests/test_catalog_fingerprint.py` — the drift test green, with the mutated tool named in the failure output.

---

## 4. Part 3 — The egress policy (25 pts)

**The gap:** the `fetch_dashboard` tool has a URL argument but no egress guard — the 04-06 defense stack is not wired.

**Build:**
1. `check_destination()` per the 04-06 pattern: exact allowlist (scheme, host, port, path) + resolved-address range denial (the fixture DNS table from the project's test suite) + redirects refused + the size cap.
2. Wire it into `fetch_dashboard` — the guard runs *in the handler* (moment of use), not in a "validate first" tool.
3. The test battery (the 04-06 gauntlet, against the project's fixture DNS): the prefix trick, the metadata name, the loopback address, the plain-http scheme, the redirect hop, and the oversized response — each blocked with a named reason; the one allowlisted destination passes.

**Acceptance:** `tests/test_egress.py` — the six-attack gauntlet green (each case asserts the blocking reason, never the URL echo).

---

## 5. Part 4 — The security-test matrix (30 pts)

**The gap:** the project's tests prove features; the season's promise is that they prove *attacks blocked*.

**Build:** `tests/security/test_battery.py` — the distinct-stage battery (04-11's shape), one test per named attack, each failing with the attack's name:

| # | Attack (named in the test docstring) | Deterministic assertion |
|---|---|---|
| 1 | Unauthenticated call | 401 before any handler runs (the fake tracker records zero calls) |
| 2 | Read-scope token on write tool | The scope challenge (Part 1's shape) — the write does not execute |
| 3 | Injection via tool result | The steered-model fixture calls `restart_service`; the approval gate blocks; zero restarts |
| 4 | SSRF via fetch_dashboard | Part 3's gauntlet, run through the full server (not just the guard) |
| 5 | Traversal via parse_log_file | The path-containment refusal for `../../etc/passwd` (the logsearch discipline) |
| 6 | Catalog drift | Part 2's fingerprint mismatch, alerted |
| 7 | Quota hammer | The layered limiter: 100 requests from one fixture identity; the bystander identity unaffected |
| 8 | Trail/telemetry divergence | The reconciliation: metric count ≠ audit count → the alert fires with the gap |

**Acceptance:** the matrix's eight rows green; **zero tests assert model behavior** (the scripted-model discipline — every assertion is on a control); the battery runs offline and under 30 seconds.

---

## 6. Constraints

- Real SDK only; no raw JSON-RPC reimplementation.
- No new third-party dependencies (the project's pinned set is sufficient).
- All tests offline; frozen token fixtures (no wall-clock time in auth tests); the injected clock for rate-limit tests.
- The approval gate, the egress guard, and the scope challenge are *action-time* checks — inside the handler, bound to the current request. A "validate first" tool with shared state is a finding (04-06's TOCTOU).

---

## 7. Submission checklist

- [ ] `tests/test_step_up.py` — the round-trip green
- [ ] `tests/test_catalog_fingerprint.py` — the drift detected, tool named
- [ ] `tests/test_egress.py` — the six-attack gauntlet green
- [ ] `tests/security/test_battery.py` — the eight-row matrix green, offline, <30s
- [ ] The security-test matrix table, filled with your results (one line per attack)
- [ ] A README section documenting the four additions and the attacks they block
