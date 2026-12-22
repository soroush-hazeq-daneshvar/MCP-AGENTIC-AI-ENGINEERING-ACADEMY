# Secure Remote Monitoring MCP — the Season 04 Project

`monitoring-mcp` (Season 03) hardened with every control the season
built. The shipped skeleton proves the controls; the **practical
assessment** (`assessments/season-04/practical-season-04.md`) closes
the four `PRACTICAL-GAP` markers as its build tasks.

## Architecture

```
              ┌──────────────── the control stack ────────────────┐
 client ─────►│ pre-auth bucket (per-IP, 50 burst)                │ 04-08
              │ token verification (fixture JWKS, 04-03 checklist)│ 04-03
              │ post-auth bucket (per-identity, 10 burst)         │ 04-08
              │ tool dispatch:                                    │
              │   read tools (scope-gated, output-capped)         │ 04-05
              │   fetch_dashboard (egress guard — PRACTICAL-GAP 3)│ 04-06
              │   restart_service (scope + approval + audit)      │ 04-08
              │ audit chain (hash-chained, args-digest only)      │ 04-08
              │ catalog fingerprint (PRACTICAL-GAP 2)             │ 04-05
              │ reconciliation (trail vs telemetry)               │ 04-12
              └───────────────────────────────────────────────────┘
```

## The doctrine, operative

Every write requires **two independent controls**: the
action-matched scope (`metrics:admin`, checked at the handler) **and**
a human approval (the `APPROVALS` store) — either blocks alone. Every
attempt, approved or refused, lands in the audit chain
(write-before-commit). All other tools are read-only.

## Quickstart

```bash
make install && make test    # the skeleton suite: offline, deterministic
make demo                    # the control transcript (no server)
make run                     # stdio mode (the real server)
```

## The fixtures (`src/secure_monitoring_mcp/fixtures.py`)

The offline substrate — no network, no wall-clock time:

- **The frozen clock** (`FROZEN_NOW`): every time-dependent test
  (limiter, token expiry) is arithmetic, never sleep.
- **The fake AS**: HMAC fixture keys; frozen token mints
  (`VALID_TOKEN`, `READ_ONLY_TOKEN`, `EXPIRED_TOKEN`,
  `WRONG_ISSUER_TOKEN`, `WRONG_AUDIENCE_TOKEN`); the verifier with
  04-03's checklist (signature first, algorithm pinned).
- **The fixture DNS**: the crafted metadata name
  (`metadata.internal.example → 169.254.169.254`) for the egress
  gauntlet.
- **The audit chain**: 04-08's schema + tamper detection.
- **The layered limiter**: pre-auth per-IP, post-auth per-identity.

## The PRACTICAL-GAP markers

Four gaps in `server.py`, closed by the practical assessment:

| Gap | Part | The control |
|---|---|---|
| `restart_service`'s refusal message | 1 | The machine-readable step-up scope challenge |
| `catalog_fingerprint` / `verify_catalog` | 2 | The rug-pull drift detection (named) |
| `fetch_dashboard`'s egress guard | 3 | The 04-06 gauntlet (moment-of-use) |
| `tests/security/test_battery.py` | 4 | The 8-attack security battery (distinct stage) |

## What each control demonstrates (the season, one page)

| Control | Chapter | Proven by |
|---|---|---|
| Token validation (checklist order, pinning) | 04-03 | `test_valid/expired/issuer/audience` |
| The limiter layers (flood blinding, quota fairness) | 04-08 | `test_pre_auth_burst`, `test_post_auth_isolation` |
| The audit chain (append-only, tamper-evident, digest-only) | 04-08 | `test_chain_*` |
| Path containment (traversal refused) | 04-06/03-03 | `test_traversal_refused` |
| The reconciliation (divergence = incident) | 04-12 | `test_reconciliation_*` |
| Scope + approval on the write path | 04-08 §4.9 | The practical's battery |

## The deployment path (04-09..04-11)

The project's `deploy/` artifacts (containers, manifests, CI) are the
packaging/deployment chapters' deliverables — see
`seasons/season-04/season-project/deploy/` (added with those
chapters' project work; the server itself is transport-complete
today).

## Known limitations

- The fixture verifier is HMAC (the lab pattern), not production
  RS256/JWKS — the *checklist* is identical; the crypto family is the
  stand-in (04-03's lab rationale).
- The in-process `Client(mcp)` path does not exercise the auth edge
  (04-04's blindness caveat) — the HTTP-layer tests in the practical's
  battery do.
- The approval store is in-memory (the single-replica form); the
  fleet-scale form is the store-backed handle pattern (04-08/04-10).
