# Engineering Quality

**Reconciled:** 2027-01-01 · **Branch:** `main` (the audit branch `audit/2026-12-comprehensive` was merged to main and deleted) · the audit was performed 2026-12-29 against the then-baseline `298f6d4`; its findings were remediated and merged as commits `2ae3262`–`79df22a` · **Basis:** the executed test evidence (332 Python + 26 TS + 13 Rust = 371 project tests across 14 projects (re-run 2027-01-01)), the source review of all projects, and the static consistency checks.

## 1. Architecture and separation of concerns

| Project | Verdict |
|---|---|
| S01 `ops-assistant` | clean layering (transport/protocol/domain), pydantic at boundaries |
| S02 `raw-mcp` | the repo's most ambitious build: dual-era protocol, HMAC requestState, a from-scratch HTTP transport; real caps/lifecycle defects found (fixed in this audit) |
| S03 (5 projects) | consistent SDK usage; parameterized SQL with echoed statements; lifespan-owned connections; best-in-repo Rust path containment |
| S04 `secure-monitoring-mcp` | excellent fixture auth (alg pinning, signature-first); the four PRACTICAL-GAPs are the practical's designed assessment surface |
| S05 `infrastructure-agent` | best-engineered project: verifiable control stack, double-gated writes, write-before-commit audit, proper subprocess shutdown ladder |
| S06 `fleet-response-team` | typed speech-act envelopes, bounded mailboxes, causal effect-asserting tests |
| S07 `fleet-team-distributed` | genuinely correct at-least-once/dedupe (terminal table = the chain); hosts the one outright bug (F-01, fixed) |
| S08 `fleet-team-regional` | derived-constant quorum + provable Byzantine exposure with logical clocks |
| S09 `fleet-team-operational` | thin but clean composition importing S08 as a real dependency |
| S10 `fleet-bridge` | good audit primitives (identity joins, environment pinning); the F-19 digest widening applied |

## 2. Type safety

Consistent pydantic-v2 boundary typing across all Python projects (envelopes, receipts, tool schemas are models, not dicts). Residual: the S07 board accepts raw dicts at its perimeter (`handle(message: dict)`) — the wire model exists server-side only (F-20, P3, documented). TypeScript uses Zod schemas; Rust uses serde types.

## 3. Error handling

Named exception types at protocol boundaries (`ToolError`, `MCPError` with JSON-RPC code partitions), `raise … from None` where the chain would leak, fail-closed stores on write paths. Residual: internal-error messages can carry exception text to the client (F-08, P3 — localhost scope).

## 4. Concurrency

- S05's subprocess shutdown ladder is exemplary (SIGTERM → wait → SIGKILL with process-group kill).
- S07's multi-process tests are **causally asserted** (seeded spawns, `restart_count == 1` assertions) — zero sleep-based synchronization in S06–S10 tests.
- The dedupe/at-least-once machinery is correct *in its declared single-threaded runtime*; the crash-window intent record exists (F-05's note: concurrency beyond the declared model would need the write-ahead path completed).
- S02's HTTP transport: fixed the uncapped body read (F-02); per-message clients (F-07) and detached tasks (F-06) remain as documented P3 posture items.

## 5. State management, persistence, idempotency

The chain-as-terminal-table design (S07) gives replay for free — the durability economy the lessons teach is actually implemented. MRTR requestState is HMAC-sealed. The S02 task registry is now bounded (F-15 fix).

## 6. Testing strategy

14 projects, 371 tests (332+26+13), all green at the 2027-01-01 re-run. Quality highlights: S06–S10's multi-process tests assert effects causally; the S07 battery runs fourteen named scenarios with a reproducibility gate (k=3 story-equivalence); the S02 protocol suite covers dual-era negotiation including the -32022 retry flow. Weaknesses: ~15 small `asyncio.sleep` scheduler-yields in S02's client tests (F-11, low risk); S07's battery re-export indirection could silently drop a scenario on a name typo (F-12, P3).

## 7. Dependency management

Every Python project: pyproject.toml, `.venv` in sync (zero ModuleNotFoundError at audit time). TS: package.json + lockfile (node_modules untracked by this audit — see REMEDIATION_LOG). Rust: Cargo.toml, `cargo test --offline` green. No unnecessary dependencies anywhere; the no-framework doctrine holds in imports, not just prose (verified by scan).

## 8. Observability

The S04/S09/S10 observability contract (JSON-to-stderr, request-scoped fields, the args digest, trail-vs-telemetry reconciliation) is implemented and tested. Earlier projects (S01–S03) predate the doctrine and use simpler logging — consistent with their chapters' scope.

## 9. Verdict

**Production-intent educational code of unusually high discipline.** The defects found were one dead-code landmine, four fixable P2s, and a set of honestly-scoped P3 posture items — against a backdrop of real containment, real auth, causal tests, and a coherent architecture. Every P1/P2 finding is fixed with test evidence; the P3s are documented in SECURITY_REVIEW.md §2 for future seasons' maintenance.