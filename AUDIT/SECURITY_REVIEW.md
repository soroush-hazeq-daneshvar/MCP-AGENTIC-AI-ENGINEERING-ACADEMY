# Security Review

**Reconciled:** 2027-01-01 · **Branch:** `main` (the audit branch `audit/2026-12-comprehensive` was merged to main and deleted) · the audit was performed 2026-12-29 against the then-baseline `298f6d4`; its findings were remediated and merged as commits `2ae3262`–`79df22a` · **Method:** static review of every source file across all eleven projects (Python, TypeScript, Rust) + verification-by-execution of the load-bearing controls. No destructive operations; no external infrastructure.

## 1. Verified clean (zero findings — evidenced)

| Class | Result | Evidence |
|---|---|---|
| Hardcoded credentials/secrets | **Clean** | all keys/tokens are labeled fixtures (`FIXTURE_KEY`, `auth.test.internal` issuer, `ci-user` subject); alg-pinned, signature-first |
| Command injection | **Clean** | only `create_subprocess_exec`/`subprocess.run` with fixed list-argv, `shell=False` everywhere |
| SQL injection | **Clean** | fully parameterized statements; keyword allowlists |
| Unsafe deserialization | **Clean** | no `pickle`/`yaml.load`/`eval`/`exec` in shipped code; MRTR state HMAC-verified with `compare_digest` |
| Path traversal (server tools) | **Clean** | resolve + `relative_to` (S01/S04), `_resolve_within` (S02), basename + null-byte check (S03), triple-check in Rust (logsearch) |
| Unrestricted tool execution | **Clean** | explicit allowlists; scope + approval double-gate checked at action time |
| Unsafe defaults | **Clean** | all servers bind `127.0.0.1`; no debug-on; no TLS-disabled |
| Secrets in logs | **Clean** | digests logged by design, never raw args |

The reviewed projects implement a security architecture — allowlist → scope lattice → approval gate → audit chain — that many production MCP servers do not provide.

## 2. Findings (with state after remediation)

| ID | Sev | Class | File:line | Finding | State |
|---|---|---|---|---|---|
| F-01 | P1 | Code defect | `season-07/.../delivery.py:13` | `class DeliveryReceipt(BaseModel := Any):` — walrus in class bases rebinds `BaseModel` to `typing.Any` at import (verified). Dead, unreferenced code. | **FIXED** — removed; 29/29 tests green |
| F-02 | P2 | Missing input cap | `season-02/.../http_transport.py:157` | No cap on Content-Length → hostile client dictates memory. Also uncapped file reads in ops-assistant's log tools. | **FIXED** — 1 MiB cap, 413 on excess (verified); the uncapped log-read is an S01 lab teaching area, recorded as an accepted bound |
| F-03 | P2 | SSRF gap, live tool | `season-04/.../server.py:98-106` | `fetch_dashboard` accepted any URL; the egress guard (built) never invoked. | **FIXED** — fails closed until the student wires `check_destination` (the PRACTICAL-GAP preserved as the practical's Part 3, but the unguarded path no longer silently succeeds). 14/14 green |
| F-04 | P2 | Unwired controls shipped | same file | The rug-pull control (`catalog_fingerprint`) and the scope challenge `NotImplementedError` gaps. | **BY DESIGN** — these are the practical's Parts 1–2; the key carries the reference outline; documented as the assessment's intentional gaps, not shipped defects |
| F-05 | P2 | Dedupe not concurrency-safe | `season-07/.../delivery.py:53-77` | check-then-act dedupe holds only in the single-threaded runtime the project honestly declares. | **ACCEPTED** — the project's single-threaded event-loop model is its declared scope; recorded as a real limit |
| F-15 | P2 | Unbounded registry | `season-02/.../server.py:1108` | `self._tasks` never evicted → unbounded minting. | **FIXED** — 1024-cap; evict oldest terminal task; refuse when all live. 77/77 green |
| F-19 | P2 | 64-bit digests in trust positions | `season-10/.../audit.py:80`, `connector.py:96` | `hexdigest()[:16]` for identity attestation and the trace pin. | **FIXED** — `[:32]` (128-bit) in trust positions; 4/4 tests green, verdict SHIP |
| F-06 | P3 | Detached tasks | `season-02/.../http_transport.py:250` | `get_event_loop().create_task` (deprecated), untracked exceptions. | documented |
| F-07 | P3 | Per-message TCP client | same file | new httpx client per message, no keep-alive. | documented |
| F-08 | P3 | Exception text on the wire | `raw_mcp/server.py:390` | `-32603 "internal error: {exc}"` can leak internals (localhost lab). | documented |
| F-09 | P3 | Hot-spin retry | `season-07/.../delivery.py:105` | `in-flight → continue` skips backoff (busy-loop). | documented |
| F-10 | P3 | Broad excepts | several, all `noqa: BLE001` + commented | `_open_state` is the correct pattern (attacker input); battery-level catches could mask regressions. | documented |
| F-11 | P3 | Sleep-based test timing | `raw-mcp/tests/test_client.py` (~15 sleep 0.01–0.05s) | mostly scheduler yields, low flake risk; S06–S10 are causal/sleep-free. | documented |
| F-13 | P3 | Origin allowlist breadth, no auth | `season-02/.../http_transport.py:138` | localhost-any-port; no auth — fine for a lab, must not be copied. | documented |
| F-14 | P3 | Fixture HMAC key module constant | `season-04/.../fixtures.py:32` | clearly a fixture; named as such. | documented |
| F-17 | P3 | Blocking fs in async fn | `logsearch-mcp/src/lib.rs:201` | `std::fs::read_to_string` in `async fn` (comments acknowledge it). | documented |
| F-18 | P3 | Symlink TOCTOU window | `logsearch-mcp/src/lib.rs:126` | small race if attacker writes inside `data_dir` post-validation — lab-acceptable. | documented |
| F-20 | P3 | Raw dicts at board boundary | `season-07/.../board.py:43` | `message["entry"]` raises `KeyError`; wire model exists server-side only. | documented |

## 3. Overall security verdict

**Substantially sound — the strongest engineering dimension after the reference discipline.** No secrets, no injection, no unsafe deserialization, real containment, and a defense-in-depth authorization model. The one outright defect (F-01) was dead code; the four P2s in shipped runtime paths (uncapped read, live SSRF-shaped tool, unbounded registry, short digests) are all fixed with test evidence. The P3 items are posture improvements (and some, like the S07 single-thread dedupe and the S04 no-auth transport, are the projects' *declared scope*, correctly documented rather than hidden).

**Residual risks (honest):** the projects are educational fixtures — they must not be copied verbatim as production services; the single-threaded runtime guarantees (dedupe), the localhost-only no-auth transports, and the 64-bit digests elsewhere (audit *display* paths, which are fine) are the boundaries. These are stated in the curriculum and re-stated here.