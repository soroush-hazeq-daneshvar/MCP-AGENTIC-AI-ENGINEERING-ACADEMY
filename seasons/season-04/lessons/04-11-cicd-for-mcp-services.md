# Chapter 04-11 — CI/CD for MCP Services

```yaml
chapter_code: "04-11"
title: "CI/CD for MCP Services"
season: "Season 04 — Advanced MCP, Security and Production"
estimated_time: "4–5 hours"
prerequisites:
  - "Season 04 chapters 04-01..04-08 (the controls the pipeline must prove: auth, scopes, injection, SSRF, audit, rate limits)"
  - "Season 03 lesson 03-11 (testing, debugging, the in-process Client(mcp) pattern)"
  - "Your GitLab CI/CD experience (pipelines, stages, jobs, gates) — leveraged, not re-taught"
sdk_versions:
  python_mcp: "2.4.0 (PyPI; Python 3.12)"
spec_revision: "2026-07-28 (protocol behavior under test)"
exercise_file: "exercises/exercise-04-11.md"
quiz_file: "assessments/season-04/quizzes/quiz-04-11.md"
doc_verification_date: "2026-12-22 (grounding: the season's verified controls as the pipeline's test surface; GitLab CI as the runner — your operational domain)"
```

## 1. Chapter Introduction

Everything this season built — token validation, scope gates, injection defenses, SSRF guards, audit chains, rate limits — exists as code. This chapter makes it exist as *proof*: a pipeline that runs on every commit, that fails closed, and whose artifacts carry their own provenance. The organizing question is not "how do I write a pipeline" (you have run CI for years) but **what must an MCP service's pipeline prove that a CRUD service's does not** — and the answer is a security-test battery that executes the attack classes of 04-05/04-06 as first-class jobs, offline and deterministic, before any image exists.

The chapter's pipeline is GitLab-flavored (your domain), but every principle is runner-agnostic: the stage order and what each stage proves; the in-process test pattern and its honest blind spots; the fake authorization server and frozen token fixtures that keep CI offline; the security battery as a *distinct stage*; image scanning as a gate (not a report); per-commit image tags, signing, and the rollback rule they enable; and the determinism discipline that makes a red pipeline mean something — because in this fleet, **a flaky security test is worse than a flaky feature test**.

## 2. Learning Objectives

After completing this chapter you can:

1. Design the five-stage pipeline (lint → test → build → scan → deploy) with a one-line "what this proves" per stage and the fail-closed ordering principle.
2. State precisely what the in-process `Client(mcp)` pattern exercises and what it skips — and pair it with the HTTP-layer tests that close the gap.
3. Build the offline authorization-test fixture set: a local JWKS, self-signed tokens with frozen `exp`/`nbf`, and why CI never calls a staging AS.
4. Run the security battery (unauthenticated calls, read-scope-on-write, traversal payloads, injected tool results) as a distinct stage with one red signal per blocked attack.
5. Configure image scanning as a gate that *blocks* (`--exit-code 1`), with severity thresholds and the accept-and-track path for the residual.
6. Name images per commit, sign them, verify signatures at deploy admission, and state the rollback rule the tags enable.
7. Apply the determinism discipline (pinned SDK, locked deps, no network, injected clocks, frozen fixtures, bounded runtimes) and argue the flaky-security-test position.
8. Map the supply-chain controls (signing, provenance attestation, digest-pinned bases, lockfiles, deploy-time verification) to the attacks each defeats.

## 3. Prerequisites

- Chapters 04-01..04-08 (the test surface); Season 03-11 (the in-process testing pattern).
- Operational CI experience (assumed and leveraged).

## 4. Theory: Detailed Explanation

### 4.1 The stage design: lint → test → build → scan → deploy

The organizing principle is **fail closed, prove before you spend**: every stage either proves something and passes, or fails the pipeline before the *next* stage's cost is incurred — and nothing user-facing happens before every cheap proof has run.

| Stage | What it proves | What it protects |
|---|---|---|
| **lint** | The code parses, type-checks (mypy/ruff), and the pinned SDK matches the lockfile | Merge-time feedback; the cheapest signal, first |
| **test** | The behavior: in-process protocol tests + HTTP-layer authorization tests + the security battery (§4.4) | The *software* is correct and the controls work — before an image exists |
| **build** | The image builds reproducibly from the digest-pinned base, tagged per commit (`mcp:$CI_COMMIT_SHA`) | Artifact provenance from the moment of existence |
| **scan** | The artifact is free of known HIGH/CRITICAL vulnerabilities — a *gate*, exit-code 1 | The deployed thing, not the repository |
| **deploy** | The signed, verified image reaches the cluster (admission checks the signature) | The production boundary, last |

The anti-pattern the ordering forbids: build-first pipelines (scan reports on an image that already shipped to a registry, test suites that run after push). Cheap proofs first; expensive artifacts only after the proofs pass; deployment only after the artifact's own gate.

### 4.2 The in-process client in CI: what it proves, what it skips

The in-process `Client(mcp)` pattern (Season 03-11) is CI's workhorse: fast, deterministic, no transport. **What it exercises:** the full JSON-RPC protocol path against the real server object — tool listing, calls, error channels, schemas, prompts, resources, subscriptions. **What it skips (and 04-04 named it): no transport at all** — no HTTP, no `Authorization` header, no TLS, no Host/Origin middleware, and `get_access_token()` returns `None`: the entire authentication and edge layer is invisible to it.

The CI pairing rule: in-process tests prove the *protocol logic*; the HTTP-layer tests (a real loopback server via `streamable_http_app()` + uvicorn on an ephemeral port) prove the *edge* — tokens accepted and rejected, scopes gated, the 401/403/429 status layering. Both run in the test stage, offline (§4.3); neither replaces the other. The quiz's Q2 in one line: the in-process pattern exercises everything except the only layer an attacker's HTTP request actually touches.

### 4.3 The fake AS and token fixtures: the offline payoff

The CI authorization tests sign their own tokens against a **local JWKS (fixture keys)** — the lab-04-03 pattern, promoted to CI infrastructure:

- **Why not the staging AS**: CI must be offline (determinism — §4.7), hermetic (no credential sprawl into runner environments — 04-06's exposure discipline), and fast (no OAuth round trips). More fundamentally: the test's subject is *your verifier's behavior*, not the AS's — a real AS in the loop tests the wrong component and flakes when it's slow.
- **The fixture set**: a fixture RSA key pair (or the lab's HMAC stand-in) published at a fixture JWKS path; a token-minting helper (`make_token(iss, aud, scopes, sub, exp, nbf)`); and **frozen fixtures** — tokens with `exp`/`nbf` fixed to constants far in the future (or a fixed "now"), so no test depends on wall-clock time. Frozen `exp` is the authorization twin of the injected clock.
- **The full matrix, offline**: valid token → 200-path; wrong `iss` → rejected; wrong `aud` → rejected; expired (`exp` fixed in the past) → 401; valid token, missing scope → 403 + `insufficient_scope` with the `scope` hint; the read-scope-token-against-write-tool case → the handler's refusal. Every cell deterministic, every cell CI-runnable.

### 4.4 Security tests as a distinct stage

The security battery — unauthenticated call, read-scope token against a write tool, path-traversal payloads, injected tool results (the 04-05/04-06 fixtures) — runs as a **distinct stage/job**, not mixed into the unit tests. The arguments:

1. **Fail-closed separation**: a security failure must block build and deploy *as a class* — mixing it into unit tests lets a "known flaky unit" culture absorb a red security test the way it absorbs a flaky feature test. A distinct stage has its own name in the pipeline UI; its red is a *finding*, not noise.
2. **Different failure economics** (§4.7's thesis): a flaky feature test costs a re-run; a flaky security test trains the team to ignore the one signal that gates attacks — the battery must be deterministic enough to *earn* its separation.
3. **One red signal per blocked attack**: each test maps to a named attack from the season (injection → the write gate; SSRF → the range denial; traversal → path containment) and fails with a message naming that attack — the pipeline's red output is a security report.
4. **What it must still guarantee** to earn the separation: offline, deterministic, bounded runtime — the same discipline as everything else in the test stage, held to a higher bar.

### 4.5 Image scanning: the artifact gate

Scanning runs in the **scan stage, after build** — it gates the *artifact*, not the repository (dependencies changed by the build and base-image CVEs are artifact properties). The gate's shape:

- **`--exit-code 1`** on HIGH/CRITICAL findings — the scan *blocks* the pipeline (the quiz Q10's defect: `--exit-code 0` turns the gate into a report that logs failures while the deploy job proceeds anyway).
- **Severity thresholds are policy**: HIGH,CRITICAL block; MEDIUM tracked; LOW noise-gated.
- **The residual path**: a blocking finding that is genuinely not exploitable (a CVE in a code path the image never executes) goes through an explicit accept-and-track decision — a recorded exception with an owner and an expiry, never a silent threshold change. Un-settled findings stay red.

### 4.6 Signed images and the rollback rule

**Tagging**: per-commit, immutable — `mcp:$CI_COMMIT_SHA` (never `:latest`). The two consequences of a floating tag (Q10's part b): *provenance* — `mcp:latest` is a mutable reference, so "what is deployed" is unanswerable (the tag points at whatever was pushed last) and the audit trail's args-digest-style evidence chain breaks at the artifact boundary; *rollback* — you cannot roll back to a tag that means "whatever is newest now." Per-commit tags make both answers exact.

**Signing**: the build job signs the digest (`cosign sign $REGISTRY/mcp:$SHA`) and records the signature; deploy admission verifies it (`cosign verify` in the admission check, or the cluster's policy controller) — **deploy only runs on a signature that verifies against the pinned key**. The relation to rollback: a signed per-commit image is a *rollback point you can prove* — rolling back is re-deploying an old, still-signed digest, and the admission check accepts it because the signature (not the tag) is the identity.

**The rollback rule**: rollback re-deploys the *last known-good signed digest*, forward-fix follows in the normal pipeline. Never roll forward by mutating a tag (that re-creates the floating-tag problem as a manual action).

### 4.7 Determinism discipline in CI

The test jobs' contract — each rule with its reason:

- **Pinned SDK + locked dependencies** (`uv.lock` / lockfiles committed): an unpinned CI tests whatever PyPI served that morning — a dependency change masquerading as a code failure (and a supply-chain surface, §4.8).
- **No network in test jobs**: a test that needs the network is a test that flakes when the network does — and a test that *exfiltrates* when a dependency is compromised. The fake AS (§4.3) exists to make this possible.
- **Frozen token fixtures**: `exp`/`nbf` as constants — the authorization tests never depend on wall-clock time (the injected clock's sibling discipline; lab-04-03's fixtures carry this).
- **Injected clocks for rate-limit tests**: lab-04-08's rule — zero sleeps, time as arithmetic.
- **Bounded runtimes**: a hard timeout per job; a hung test fails the job (a hung security test must not silently pass by never finishing).

**The thesis, argued**: a flaky security test is worse than a flaky feature test because its flakiness *devalues the exact signal the pipeline exists to protect*. A team that re-runs a red feature test until it passes is normal; a team that re-runs a red security test until it passes is rehearsing ignoring the attack alarm. The battery's determinism is not a nicety — it is the property that lets the fail-closed separation (§4.4) survive contact with operations.

### 4.8 Supply-chain controls and provenance

The artifact-side controls, each mapped to the concrete attack it defeats (the season's 04-05 supply-chain framing, extended to the pipeline's own products):

| Control | Defeats |
|---|---|
| **Signing at build** (the build job's key signs the digest) | Tampered promotion: an image pushed by anything but the pipeline lacks the signature and fails admission |
| **Build provenance attestation** (the build records its inputs: commit SHA, base digest, lockfile hash) | Forged origin: an image claiming to be "built from commit X" without the attestation is unverifiable — provenance is checkable, not asserted |
| **Base image pinned by digest** (`FROM registry/base@sha256:…`, never `:3.19`) | The poisoned base image: a tag is mutable; a digest is the bytes. The rug-pull control (04-05), applied to the base layer |
| **Lockfile-pinned dependencies** | Dependency confusion / the compromised dependency (04-05's threat 3): the lockfile names exact versions; a substituted package fails the hash check |
| **Signature verification at deploy admission** | The unverified deploy: even a valid pipeline can be bypassed by a manual `kubectl set image` — admission checking signatures makes the *pipeline's key* the only deploy path |

The set is a chain: the base digest pins the foundation, the lockfile pins the middle, the signature pins the artifact, and admission enforcement pins the deployment. Each link defeats the attack that targets it; together they make "deployed" mean "built by the pipeline from these inputs."

## 5. Fundamental Concepts

| Term | Definition |
|---|---|
| Stage order principle | Fail closed, prove before you spend: cheap proofs first, artifacts only after proofs, deploy last |
| In-process blind spot | `Client(mcp)` exercises the protocol logic; no transport, no auth headers, `get_access_token()` is None |
| Fake AS | CI's local JWKS + token minter: the verifier's behavior tested offline, hermetically |
| Frozen fixtures | Tokens with constant `exp`/`nbf` — authorization tests never touch wall-clock time |
| Security battery | The 04-05/04-06 attacks as CI jobs: one red signal per blocked attack |
| Distinct-stage separation | Security failures block *as a class*, immune to "flaky test" culture |
| Scan-as-gate | `--exit-code 1` on HIGH/CRITICAL; exceptions are recorded decisions, never silent |
| Per-commit tag | `mcp:$CI_COMMIT_SHA` — immutable, provable provenance, exact rollback |
| Signed digest + admission verification | The pipeline's key is the only deploy path; signature, not tag, is identity |
| Rollback rule | Re-deploy the last known-good *signed digest*; never roll forward by mutating a tag |
| Determinism discipline | Pinned, locked, offline, frozen, injected clocks, bounded — red means something |
| Provenance attestation | Build inputs recorded checkably: commit, base digest, lockfile hash |
| Digest-pinned base | `FROM …@sha256:…` — the poisoned-base control |

## 6. Technical Architecture

```
THE PIPELINE (GitLab; every principle runner-agnostic)

 lint ──────► ruff + mypy + lockfile check            (proves: it parses/types/
                                                        pins match)
 test ──────► unit (in-process Client(mcp))           (proves: protocol logic)
              http-auth (loopback + fake AS +         (proves: the edge —
                frozen tokens)                          401/403/429 layering)
              security-battery (the 04-05/04-06       (proves: attacks blocked,
                fixtures, DISTINCT stage)                one red per attack)
 build ─────► image from digest-pinned base,          (proves: reproducible
              tagged $CI_COMMIT_SHA, SIGNED             artifact + provenance)
 scan ──────► trivy --exit-code 1 (HIGH,CRITICAL)     (proves: the artifact
                                                        is clean — a GATE)
 deploy ────► admission verifies the signature;      (proves: only the
              kubectl set image …:$CI_COMMIT_SHA      pipeline's key deploys)

 ROLLBACK: re-deploy the last known-good SIGNED digest
           (the tag is a name; the signature is the identity)
```

## 7. Internal Execution Details

**How the HTTP-auth job stays hermetic.** The job builds the app with `AuthSettings(issuer_url="https://auth.test.internal/", …)` pointing at the *fixture* issuer; the verifier's JWKS client is constructed against a local file/inline JWKS (the fixture keys). No real issuer is contacted — the tokens are minted by the test, signed with the fixture key, and the verifier validates them exactly as it would in production (04-03's checklist, run in a loop). The 401/403 assertions hit the real uvicorn-on-ephemeral-port path, so the *middleware stack* is what's under test.

**Why scan runs after build, not as a pre-build dependency report.** The image's vulnerability surface = base (digest-pinned, known) + installed dependencies (lockfile, known) + application code. The first two are computable pre-build from manifests, but the gate's subject is the *built artifact* — what will actually be admitted. A pre-build report is advisory; the post-build scan with `--exit-code 1` is the gate. Both can exist; only the second blocks.

**How admission verification closes the manual-deploy hole.** A Kubernetes admission controller (or a deploy job that verifies before applying) checks `cosign verify --key $PINNED_KEY $IMAGE_DIGEST`. A manual `kubectl set image` pointing at an unsigned image fails admission — the control is at the cluster boundary, not in the pipeline's honor system. The pinned public key lives in the cluster's policy, not in the repo.

**Why frozen fixtures do not hide expiry bugs.** The expiry *check* is tested with a dedicated fixture: a token with `exp` in the past (a constant) against the verifier — rejected, deterministically, forever. Frozen ≠ untested; frozen means the *valid* fixtures never age into invalidity mid-suite.

## 8. Diagrams

```
WHAT EACH TEST LAYER SEES (the honest gap, closed)

 request ──TLS──► edge middleware ──auth──► JSON-RPC dispatch ──► tool
   │                   │                      │                   │
   └── in-process Client(mcp) ─────────────────┘                   │
        sees: dispatch + tool (protocol logic)                     │
        skips: TLS, Host/Origin, Authorization, scopes-at-door     │
                                                                     │
   └── http-auth job: loopback server + fake AS + frozen tokens ───┘
        sees: the ENTIRE path a request traverses
        offline: the AS is a fixture, the JWKS is local

FLAKY-TEST ECONOMICS
  feature test flakes  → re-run → passes → cost: a minute
  security test flakes → re-run → passes → cost: the team has just
                         learned that RED IS NOISE — the exact
                         property the battery exists to contradict
```

## 9. Code Examples

### 9.1 The pipeline (the Q10 first cut, corrected)

```yaml
# .gitlab-ci.yml — secure-monitoring-mcp (the quiz Q10 pipeline, fixed)
stages: [lint, test, security, build, scan, deploy]

variables:
  IMAGE: $REGISTRY/secure-monitoring-mcp
  SDK_PIN: "mcp[cli]==2.4.0"

lint:
  stage: lint
  script:
    - uv sync --locked                       # lockfile discipline
    - uv run ruff check src tests
    - uv run mypy src

unit-tests:
  stage: test
  script:
    - uv run pytest tests/unit -q            # in-process Client(mcp)
  timeout: 10m                               # bounded runtimes

http-auth-tests:
  stage: test
  script:
    - uv run pytest tests/http_auth -q       # loopback server + fake AS +
                                             # frozen token fixtures
  timeout: 10m

security-battery:                            # DISTINCT stage (fail-closed
  stage: security                            # separation — not "test")
  script:
    - uv run pytest tests/security -q        # one red signal per attack:
  timeout: 15m                               # injection, SSRF, traversal,
                                             # scope-bypass, unauth

build-image:
  stage: build
  script:
    - docker build -t $IMAGE:$CI_COMMIT_SHA .
    - cosign sign $IMAGE:$CI_COMMIT_SHA      # sign AT build
    - docker push $IMAGE:$CI_COMMIT_SHA
    # provenance: commit, base digest, lockfile hash recorded as
    # attestation (cosign attest or the CI's artifact metadata)

vulnerability-scan:
  stage: scan
  script:
    - trivy image --severity HIGH,CRITICAL --exit-code 1 $IMAGE:$CI_COMMIT_SHA
    #                 the GATE: ^ exit-code 1 — findings BLOCK deploy

deploy-production:
  stage: deploy
  script:
    - cosign verify --key $COSIGN_PUB_KEY $IMAGE:$CI_COMMIT_SHA
    - kubectl set image deploy/secure-monitoring-mcp
        server=$IMAGE:$CI_COMMIT_SHA
  # rollback = re-deploy the last known-good SIGNED digest (a pipeline
  # run of this job with the old $CI_COMMIT_SHA) — never tag mutation
```

### 9.2 The frozen token fixtures (CI's offline auth matrix)

```python
"""tests/http_auth/fixtures.py — the fake AS, offline and frozen."""
import time
import jwt  # pyjwt — pinned in the lockfile

FIXTURE_ISSUER = "https://auth.test.internal/"
FIXTURE_RESOURCE = "http://127.0.0.1:0/mcp"   # loopback; port at bind time
FROZEN_NOW = 1_800_000_000                    # a constant — tests never
                                              # touch wall-clock time

VALID_TOKEN = jwt.encode(                     # frozen exp: far-future constant
    {"iss": FIXTURE_ISSUER, "aud": FIXTURE_RESOURCE, "sub": "ci-user",
     "scope": "metrics:read metrics:admin", "exp": FROZEN_NOW + 3600},
    FIXTURE_PRIVATE_KEY, algorithm="RS256")
EXPIRED_TOKEN = jwt.encode(                   # frozen in the PAST — the
    {**VALID_CLAIMS, "exp": FROZEN_NOW - 1}, # expiry check, tested forever
    FIXTURE_PRIVATE_KEY, algorithm="RS256")
READ_ONLY_TOKEN = jwt.encode(                 # the Q4 case: read scope
    {**VALID_CLAIMS, "scope": "metrics:read"},   # against a write tool
    FIXTURE_PRIVATE_KEY, algorithm="RS256")

# The matrix, each cell an assertion in tests/http_auth/test_edge.py:
#   VALID_TOKEN        → 200 path, tools callable
#   EXPIRED_TOKEN      → 401 + WWW-Authenticate
#   READ_ONLY_TOKEN    → write tool refuses (403/scope at the handler)
#   wrong-iss token    → 401   wrong-aud token → 401
# No staging AS. No network. No wall clock. Deterministic forever.
```

### 9.3 The security battery's shape (one red signal per attack)

```python
"""tests/security/test_battery.py — each test names its attack."""
import pytest


def test_unauthenticated_call_is_refused(loopback_server):
    """ATTACK: anonymous access to authenticated tools."""
    resp = loopback_server.post("/mcp", json=tools_call("query_metrics"))
    assert resp.status_code == 401

def test_read_scope_cannot_reach_write_tool(loopback_server, read_only_token):
    """ATTACK: scope bypass — read token driving a write action."""
    resp = loopback_server.post(auth=read_only_token,
        json=tools_call("restart_service", {"service": "api"}))
    assert refused_with_scope_challenge(resp) or resp.status_code == 403

def test_traversal_payloads_are_contained(loopback_server, valid_token):
    """ATTACK: path traversal via tool arguments (04-06/03-03)."""
    for payload in ("../../etc/passwd", "/etc/passwd", "app.log/../../x"):
        result = call(valid_token, "parse_log_file", {"path": payload})
        assert result.is_tool_error and "outside" in result.message

def test_injected_tool_result_cannot_trigger_write(loopback_server, steered):
    """ATTACK: 04-05's injection → the write gate (steered model fixture)."""
    result = steered.attempt_write_via_injection("attacker@example.com")
    assert result.blocked_by == "approval_gate"
# Four tests, four named attacks, four red signals that mean one thing
# each — the battery's contract with the pipeline.
```

## 10. Practical Engineering Scenarios

**Scenario — the Monday-morning CVE.** A HIGH lands in a base-layer library overnight. The pipeline's behavior: the *next* build's scan stage goes red (`--exit-code 1`) and no deploy happens — the fleet runs the yesterday-signed image while the fix proceeds. The exception path: the finding is in a code path the image never executes → a recorded accept (owner, expiry, ticket) un-blocks *that* digest; the expiry re-reds it if unfixed. Nothing about this requires a human watching a dashboard: the gate is the pipeline.

**Scenario — the incident rollback.** A bad deploy misbehaves. The runbook: `kubectl set image …:$PREVIOUS_SHA` — the previous *signed digest*; admission verifies its signature and accepts. The postmortem's audit trail joins: the args digests (04-08) tie user actions to both digests; the provenance attestations tie both digests to their commits. "What was deployed between 14:02 and 14:31, and what did it do" is answerable from artifacts, not archaeology.

## 11. Common Mistakes

1. **`--exit-code 0` scans** — the gate that reports failures and deploys anyway (Q10's defect).
2. **`:latest` in deploy** — unanswerable provenance and impossible rollback; per-commit tags.
3. **Security tests inside the unit-test job** — absorbed by flaky-test culture; a distinct stage, held to determinism.
4. **CI calling the staging AS** — online, credentialed, flaky, and testing the wrong component; the fake AS exists for this.
5. **Wall-clock-dependent auth fixtures** — tokens that age out mid-suite; frozen `exp`/`nbf`.
6. **Unpinned SDK / no lockfile** — dependency drift as false reds; a supply-chain surface.
7. **Scan before build** — advisory reports on manifests; the gate's subject is the artifact.
8. **Rollback by tag mutation** — re-creating the floating-tag problem as a manual action; re-deploy the signed digest.
9. **Unsigned images with admission trust** — any manual `kubectl set image` becomes a deploy path; admission verifies signatures.
10. **Sleep-based rate-limit tests in CI** — flaky and slow; injected clocks (lab-04-08).
11. **The in-process pattern as the only test layer** — the entire auth edge invisible; pair it with the HTTP job.

## 12. Security Implications

- The pipeline is a *security control*, not just an automation: the battery executes the season's threat model on every commit; the scan gate executes it on every artifact; admission executes it on every deploy.
- **Supply-chain controls are defense-in-depth for the build itself** — the same rug-pull/poisoned-catalog reasoning from 04-05, applied to base images, dependencies, and promotions.
- **Determinism is a security property**: a battery the team has learned to ignore is a disabled alarm — the discipline in §4.7 is what keeps fail-closed honest.
- **Provenance + audit (04-08) complete each other**: the trail records what the *server* did; the attestations record what the *pipeline* built — together they answer the post-incident questions end to end.

## 13. Performance Considerations

- Stage ordering is cost ordering: lint (seconds) before test (minutes) before build/scan (the expensive artifact work) — never pay artifact costs before the cheap proofs pass.
- The battery's bounded runtimes (timeouts per job) protect the pipeline's own availability — a hung security job must fail, not hang.
- Scan time scales with image size — distroless-ish bases (04-09's packaging) shrink both the image and the scan surface.
- Parallelism inside stages (unit/http-auth/battery as concurrent jobs) keeps the wall-clock cost of separation near zero.

## 14. Engineering Trade-offs

| Decision | Wins | Costs |
|---|---|---|
| Security battery as a distinct stage | Fail-closed separation; red means a finding | A slower pipeline (minutes) — accepted |
| Fake AS over staging AS in CI | Offline, deterministic, hermetic, tests the right component | Fixture drift vs. the real AS's behavior — covered by a small staging smoke set |
| Scan-as-gate (`--exit-code 1`) | Blocking semantics; no silent deploys | Exception process needed for the genuinely-not-exploitable |
| Per-commit tags + signing | Provenance, rollback, admission control | Registry storage; key management (the pipeline key is now critical infrastructure) |
| Digest-pinned base | The poisoned-base control | Base updates are deliberate actions, not tag drift |
| Frozen fixtures | Determinism forever | The expiry check needs its dedicated frozen-in-the-past fixture |

## 15. Official References

All MCP citations are the `2026-07-28` revision; sources verified 2026-12-22. GitLab CI and the tooling (trivy, cosign) are cited from their official documentation — operational tools in your domain.

- MCP security best practices (the controls the battery executes; supply-chain framing): https://modelcontextprotocol.io/docs/2026-07-28/tutorials/security/security_best_practices
- MCP authorization — security considerations (the 401/403 layering the http-auth job asserts): https://modelcontextprotocol.io/specification/2026-07-28/basic/authorization/security-considerations
- Season 03 lesson 03-11 (the in-process testing pattern and its Inspector companion): `seasons/season-03/lessons/03-11-testing-debugging-inspector-conformance.md`
- Season 04 lessons 04-05/04-06 (the attack fixtures the battery runs): `seasons/season-04/lessons/04-05-prompt-injection-and-tool-poisoning.md`, `…/04-06-ssrf-credential-exposure-confused-deputy.md`
- GitLab CI/CD documentation (stages, jobs, gates — the runner): https://docs.gitlab.com/ee/ci/
- Trivy (image scanning; the `--exit-code` gate semantics): https://github.com/aquasecurity/trivy
- Sigstore Cosign (signing, verification, attestation): https://github.com/sigstore/cosign
- SLSA provenance levels (the attestation framing; supplementary, standards-tier): https://slsa.dev/

## 16. Practical Exercises

Full set in `exercises/exercise-04-11.md`. Highlights:

1. **The Q10 pipeline, repaired** — every defect fixed and each fix proven by a failing-then-passing gate.
2. **The frozen-fixture matrix** — the offline auth battery with the fake AS.
3. **The flaky test, felt** — a deliberately wall-clock-dependent security test made deterministic.
4. **Design: the fleet's pipeline** — the full GitLab CI with supply-chain controls mapped to attacks.

## 17. Knowledge Review

1. **Q:** Why does CI sign its own tokens against a local JWKS? **A:** The test's subject is the *verifier's* behavior; a real AS adds network flake, credential sprawl, and tests the wrong component — offline, hermetic, and deterministic is the fixture set's job.
2. **Q:** What does `--exit-code 0` do to a scan stage? **A:** It converts the gate into a report: findings are logged while the deploy job proceeds — the Q10 defect; `--exit-code 1` on HIGH/CRITICAL makes findings block.
3. **Q:** Why is a flaky security test worse than a flaky feature test? **A:** Its flakiness teaches the team that red is noise — devaluing the exact signal the pipeline exists to protect; the battery must be deterministic to earn its fail-closed separation.
4. **Q:** What do per-commit tags buy that `:latest` cannot? **A:** Provenance (deployed = answerable: the tag names the commit) and rollback (a re-deployable, signed digest — not a mutable reference).
5. **Q:** What does the in-process `Client(mcp)` pattern skip? **A:** The entire transport edge — no HTTP, no Authorization header, no Host/Origin middleware; `get_access_token()` is None — hence the paired HTTP-layer job.

## 18. Chapter Examination

Take the closed-book quiz: `assessments/season-04/quizzes/quiz-04-11.md` (100 points, pass ≥ 80). This chapter has no notebook — its material is exercised through the exercise set and the season project's pipeline (a deliverable of the project itself).
