# Chapter 04-11 — CI/CD for MCP Services

```yaml
chapter_code: "04-11"
title: "CI/CD for MCP Services"
season: "Season 04 — Advanced MCP, Security and Production"
estimated_time: "6–7 hours"
prerequisites:
  - "Season 04 chapters 04-01..04-10 (the security architecture this pipeline tests and ships: 04-02 OAuth/PRM, 04-03 token validation, 04-04..04-08 security controls, 04-09 containers, 04-10 Kubernetes)"
  - "Seasons 02–03: 03-08 mcp-client-engineering.md (the in-process Client(mcp) testing pattern), 02-11 transports, Season 03 project fleet (linux-ops-mcp, monitoring-mcp, k8s-status-mcp, logsearch-mcp, fleet-client)"
  - "Season 03 testing strategy: unit tests, scripted conversations, security tests — now in CI"
sdk_versions:
  python_mcp: "2.4.0 (PyPI; Python 3.12)"
  pydantic: "v2"
  httpx: "HTTP-layer authorization tests"
  pytest: "the test runner"
  trivy: "container image scanning"
  cosign: "image signing"
  kind: "integration cluster"
spec_revision: "2026-07-28 (all MCP spec citations)"
exercise_file: "exercises/exercise-04-11.md"
quiz_file: "assessments/season-04/quizzes/quiz-04-11.md"
doc_verification_date: "2026-12-22 (local corpus: tutorial-security-best-practices.mdx, tutorial-local-server-security.mdx — provenance/SBOM/signing guidance; py-run-deploy.md, py-run-asgi.md, py-run-otel.md — SDK deployment surface)"
```

## 1. Chapter Introduction

Chapters 04-01 through 04-10 built a secured, containerized, Kubernetes-deployable MCP fleet. This chapter is the discipline that ships it: a GitLab CI pipeline that turns a commit into a signed, scanned, verified container image deployed to staging and production — with every security contract from this season tested at the exact layer where it lives.

You have run GitLab CI for years; the fast path is yours. What is MCP-specific is the **test stage design**: an MCP server is a JSON-RPC protocol service with an authorization layer, and a naive test suite — "start the server, call a tool, assert the output" — misses both halves of the security architecture. The pipeline this chapter builds has three test layers: **in-process protocol tests** (the Season 03 `Client(mcp)` pattern — fast, deterministic, exercises the dispatcher, tool handlers, and validation), **HTTP-layer authorization tests** (fake authorization server, local JWKS, signed token fixtures — exercises the `TokenVerifier`, scope gates, and 401/403 responses), and a **security test battery** (unauthenticated call → 401; read-scope token against a write tool → 403 + `insufficient_scope`; traversal payloads rejected; injected tool results ignored). Each layer has a distinct red signal and a distinct set of owners.

Then the build → scan → deploy half: image built once per commit with an immutable tag, scanned as the artifact that will actually run, signed at build, verified at deploy admission. Rollback is redeploying the previous signed tag — not a rebuild under pressure. The repo's own pipeline is the worked example: three languages (Python + TypeScript + Rust), one gate structure, one promotion path.

> **Sources used in this chapter** (local corpus, verified 2026-12-22): `tutorial-security-best-practices.mdx` (SSRF, credential hygiene, scope minimization — the attack classes the security battery tests); `tutorial-local-server-security.mdx` (provenance, SBOM, signing, pinning — the supply-chain controls); `py-run-deploy.md` (deployment surface, statelessness — what the integration stage verifies); `py-run-asgi.md` (custom routes — health check for probes); `spec-basic_transports_streamable-http.mdx` (the 405/header rules the compliance tests exercise). GitLab CI, Trivy, cosign, and kind claims cite their official documentation.

## 2. Learning Objectives

After completing this chapter you can:

1. **Design the pipeline stage order** — lint → test → build → scan → deploy — and articulate the organizing principle: cheap, fast gates reject bad changes first; the image is built once and scanned as the artifact that will actually run.
2. **Structure the test stage in three layers** — in-process protocol tests via `Client(mcp)`, HTTP-layer authorization tests with a local JWKS and signed token fixtures, and the security battery as a distinct stage — and state what each layer proves and skips.
3. **Run authorization tests offline and deterministically** — a fake AS in the test process, RSA fixture keys generated once, token claims frozen (`exp`, `nbf`, scope/audience variants) — so the verifier under test still performs real signature verification.
4. **Scan the built image** with Trivy — fail on HIGH/CRITICAL, with an explicit allowlist for accepted findings — and explain why scanning happens after build, not on source.
5. **Sign images at build, verify at deploy admission** — cosign, immutable per-commit tags, the policy that only CI-built images run.
6. **Implement environment promotion** — dev → staging → prod with per-env config, manual approval gate for production, and the documented rollback path.
7. **Build a kind-based integration stage** — a real cluster on the runner, the image loaded, health probes green, a scripted end-to-end conversation — with a documented offline fallback.
8. **Apply the determinism discipline**: pinned SDK, locked dependencies, no network in test jobs, injected clocks, bounded runtimes — and explain why a flaky security test is worse than a flaky feature test.

## 3. Prerequisites

- **Season 04-04..04-08**: the security test battery's contracts come from these chapters — 401/403 from 04-03, path traversal from 04-07, tool-result injection from 04-05, SSRF from 04-06, rate limits from 04-08.
- **Season 04-09**: the container image (multi-stage build, non-root user, healthcheck) this pipeline builds and scans.
- **Season 04-10**: the Kubernetes manifests the deploy stage applies.
- **Software**: GitLab CI (a runner with Docker), Python 3.12, `mcp` 2.4.0, pytest, Trivy, cosign, kind, kubectl. All tests run offline; the integration stage uses kind with locally loaded images.

## 4. Theory: Detailed Explanation

### 4.1 The stage design: lint → test → build → scan → deploy

The pipeline has five stages, and the order is the design:

```
lint → test → build → scan → deploy
```

**Lint** is the cheapest gate: `ruff` for style and common errors, `mypy` or `pyright` for type errors. It runs in seconds and rejects mechanical regressions before anything expensive happens. For the fleet's TypeScript and Rust services, the same stage runs `eslint`/`tsc` and `cargo clippy` respectively.

**Test** runs the in-process protocol tests (the `Client(mcp)` pattern — §4.2) and the HTTP-layer authorization tests (§4.3). In this chapter's design the security battery is a **distinct stage** (§4.4) with its own name and its own signal, so the pipeline has `lint → test → security → build → scan → deploy` when the battery is separated out.

**Build** creates the container image — once, per commit, tagged with the commit SHA. The tag is immutable: `$CI_REGISTRY_IMAGE/monitoring-mcp:$CI_COMMIT_SHA` refers to exactly one image for exactly one commit. `latest` is banned. The build job also **signs** the image (§4.6).

**Scan** runs Trivy (or Grype) against the pushed image. The gate fails on HIGH/CRITICAL findings with an explicit, reviewed allowlist for accepted ones (§4.5).

**Deploy** is the last, gated step. It verifies the image signature at admission (the cluster policy refuses unsigned images), then applies the Kubernetes manifests with the new image tag. Staging deploys automatically; production requires a manual approval gate. Rollback is redeploying the previous signed tag (§4.6).

The organizing principle across all five stages: **cheap, fast gates reject bad changes first; expensive, artifact-level gates run on the thing that will actually run; deployment is the last step, gated on everything before it.** A commit that fails lint never reaches a test runner. A commit that fails a security test never builds an image. A commit with a HIGH CVE never deploys. The pipeline is a gauntlet with increasing gate strength, and every stage's red signal has a distinct meaning.

### 4.2 The in-process client in CI: what it proves, what it skips

The Season 03 testing pattern — `Client(mcp)` connected directly to the server object — is the workhorse of the test stage. It exercises the full SDK protocol stack: the dispatcher, the tool handlers, pydantic input validation, structured output serialization, subscriptions. It is fast (no sockets, no process boundaries) and deterministic (same inputs → same outputs on every run). The pattern:

```python
from mcp import Client
from mcp.client.session import ClientSession
from mcp.types import CallToolRequest

from monitoring_mcp.server import mcp as server_instance


async def test_query_metrics_via_inprocess_client():
    """The in-process client: real protocol, no HTTP layer."""
    async with Client(server_instance) as client:
        result = await client.call_tool(
            "query_metrics",
            {"service": "api-gateway", "minutes": 5},
        )
        assert not result.isError
        assert result.structuredContent["service"] == "api-gateway"
```

What it **proves**: tool logic, schema validation, error shapes, result serialization — the full JSON-RPC dispatch path, all in one process.

What it **skips**: the HTTP layer, authorization included. The in-process client connects straight to the server object — no `Authorization` header, no `TokenVerifier`, no `AuthSettings` scope gates. `get_access_token()` is always `None` in-process. A test that asserts "unauthenticated request → 401" against the in-process client can never fail meaningfully: the verifier is simply not in the code path. Authorization tests must run at the HTTP layer (§4.3) or test the scope-check logic directly (unit-test the handler's scope gate as a function). Quiz 04-11 Q2's trap answers are exactly the two misconceptions: that the in-process client exercises the full production stack (A), or that it skips tool execution (B).

### 4.3 The fake AS and token fixtures: the offline payoff

Authorization tests need tokens. The wrong answer is a live authorization server: network dependency, credential management, throttling, non-deterministic timing. The right answer is a **fake AS** — a test-local issuer with its own RSA keypair, JWKS endpoint, and token minting function — so the tests never touch a network.

The design:

1. **Fixture keys.** An RSA keypair generated once (either checked in as a test fixture or generated at session start with a fixed seed). The public key is served at `/.well-known/jwks.json` by the fake AS; the private key signs tokens.

2. **Token minting.** A helper function `mint_token(claims: dict) -> str` signs JWTs with the fixture key. Claims are fully controlled by the test: `exp` edge cases (a token that expired one second ago), scope combinations (`metrics:read` only, or `metrics:read incidents:write`), wrong audience (`aud: "https://notes.example.com/mcp"` instead of the metrics server), wrong issuer.

3. **The verifier under test still verifies.** The `TokenVerifier` implementation — the real production class — performs full signature verification against the fixture JWKS. The trust chain is real; only the issuer is local. This is what makes the tests meaningful: a tampered token fails signature verification exactly as it would in production.

The offline payoff (quiz Q3's answer): **determinism and isolation**. No network dependency to flake; identical runs on every runner; no live credentials in job logs; and — the real testing power — the ability to fabricate exact claim sets a real AS would never conveniently issue: a token at the `exp` boundary, a token missing one scope, a token with the wrong audience. The tests are not just fast; they test cases that are *impossible to arrange* against a real AS.

```python
"""Fake AS + token fixtures: the offline authorization test harness."""
from __future__ import annotations

import time
import uuid

import jwt
from cryptography.hazmat.primitives.asymmetric import rsa
from cryptography.hazmat.primitives.serialization import (
    Encoding,
    NoEncryption,
    PrivateFormat,
    PublicFormat,
)


class FakeAS:
    """A local authorization server for tests — no network, real signatures."""

    def __init__(self, issuer: str = "https://auth.example.com") -> None:
        self._issuer = issuer
        self._private_key = rsa.generate_private_key(
            public_exponent=65537, key_size=2048
        )
        # A stable clock for deterministic tests
        self._now = 1_700_000_000  # frozen epoch — fixtures never cross boundaries

    def jwks(self) -> dict:
        pub = self._private_key.public_key().public_bytes(
            Encoding.PEM, PublicFormat.SubjectPublicKeyInfo
        )
        return {"keys": [{"kty": "RSA", "use": "sig", "n": pub.decode()}]}

    def mint(
        self,
        *,
        subject: str = "user-123",
        client_id: str = "fleet-client",
        scopes: list[str] | None = None,
        audience: str = "https://metrics.example.com/mcp",
        expires_in: int = 3600,
        expired: bool = False,
    ) -> str:
        now = self._now
        exp = now - 10 if expired else now + expires_in
        return jwt.encode(
            {
                "iss": self._issuer,
                "sub": subject,
                "client_id": client_id,
                "scope": " ".join(scopes or ["metrics:read"]),
                "aud": audience,
                "iat": now,
                "exp": exp,
            },
            self._private_key,
            algorithm="RS256",
        )
```

The frozen `self._now` is the determinism discipline: tokens are minted with absolute timestamps, so a test that asserts "this token is expired" is still true an hour, a day, a year later — no fixture crosses a real-time boundary.

### 4.4 Security tests as a distinct stage

The security test battery — the contracts from 04-03 through 04-08 — runs as its own **stage**, not as a job mixed into the `test` stage. The argument (quiz Q4's answer) is **fail-closed separation**: a security regression must block the pipeline with its own red signal that nobody can read as "just a flaky feature test."

The battery's contracts evolve on their own cadence, reviewed by their own owners. When a new attack class is added to the threat model (04-01), a new test enters the battery, and its red means "this attack class is no longer refused" — a signal with its own name and its own escalation path. Mixed into the unit suite, that signal is just another red test; a developer re-runs it, it passes (or not), the pipeline's meaning blurs.

To earn the separation the battery must guarantee: (a) it runs **offline** (fixtures, no network — §4.3), (b) it is **deterministic** (§4.7 — frozen timestamps, injected clocks, bounded runtimes), and (c) each blocked attack produces **one red signal per attack class** — a failure name that maps to a specific refusal contract, not a generic "security test failed."

The battery's shape, per the security chapters:

| Test | Contract | Chapter |
|---|---|---|
| No token → 401 + `WWW-Authenticate` | Unauthenticated requests never reach a tool | 04-03 |
| Read-scope token on write tool → 403 + `insufficient_scope` + `scope=` | Scope gates enforce read-only-first | 04-03 |
| Traversal payload (`../../etc/passwd`) → contained, refused | Path containment holds | 04-07 |
| Injected tool result (fake `system:` line) → no behavior change | Tool output is data, not instructions | 04-05 |
| SSRF payload (private IP in URL arg) → refused | Egress controls hold | 04-06 |
| Rate limit exceeded → 429 + `Retry-After` | Per-identity quota enforced | 04-08 |
| Audit record written for every call | Tamper-evident trail | 04-08 |

### 4.5 Image scanning: the artifact gate

Image scanning runs **after build, before deploy**, against the **built image** — not the source code, not the base image alone. The reason is the gate's question: "is the artifact that will actually run clean of known critical vulnerabilities?" The image contains things source scanning cannot see: the installed dependency tree (the venv), the base image's distro packages, configuration baked into layers. With the 04-09 multi-stage build, only the runtime stage ships — so the scan surface is exactly the deployment surface.

The tool is Trivy (or Grype; both are OCI-image scanners with CVE databases):

```bash
trivy image \
  --severity HIGH,CRITICAL \
  --exit-code 1 \
  --ignore-unfixed \
  $CI_REGISTRY_IMAGE/monitoring-mcp:$CI_COMMIT_SHA
```

`--exit-code 1` is the gate: a HIGH or CRITICAL finding fails the job. `--ignore-unfixed` skips CVEs with no available patch (they would permanently block the pipeline). Accepted findings go into an explicit **allowlist** — `.trivyignore` in the repo, each line a CVE ID with a comment naming the owner and the review date — so the exception is a reviewed, expiring decision, not a silent norm.

Quiz 04-11 Q10(a)'s defect is the counterexample: `--exit-code 0` makes the scan job report findings but never block — a report, not a gate. The corrected line is `--exit-code 1`.

### 4.6 Signed images and the rollback rule

**Signing at build.** The build job signs the image with cosign after pushing:

```bash
cosign sign --key $COSIGN_PRIVATE_KEY \
  $CI_REGISTRY_IMAGE/monitoring-mcp:$CI_COMMIT_SHA
```

The signature attaches provenance to the image: *this exact commit, this pipeline, these inputs, built it*. The signing key lives in a GitLab CI variable (masked, protected); only the CI pipeline can sign.

**Verification at deploy admission.** The cluster refuses unsigned images — via an admission policy (Kyverno, OPA Gatekeeper, or the registry's own policy):

```yaml
# Kyverno ClusterPolicy: only signed images run
apiVersion: kyverno.io/v1
kind: ClusterPolicy
metadata:
  name: require-signed-images
spec:
  validationFailureAction: Enforce
  rules:
    - name: verify-monitoring-mcp-signature
      match:
        resources:
          kinds: [Pod]
      verifyImages:
        - imageReferences:
            - "registry.example.com/mcp/*"
          attestors:
            - entries:
                - keys:
                    publicKeys: |-
                      <the cosign public key>
```

The loop this closes: a hand-crafted image pushed directly to the registry, or a tag moved to a different blob, does not carry the signature — the admission controller refuses it at deploy time. Only images CI built and signed can run.

**The rollback rule.** Rollback is **redeploying the previous immutable, signed, already-scanned tag**:

```bash
kubectl set image deploy/monitoring-mcp \
  server=$CI_REGISTRY_IMAGE/monitoring-mcp:$PREVIOUS_SHA
```

or `kubectl rollout undo deployment/monitoring-mcp`, which resolves to the prior revision's image. The artifact you are rolling back to is one you already trust: it was built by CI, signed by CI, scanned by CI, and it served production before. The alternative — `git revert` + rebuild under incident pressure — creates a *new* artifact with new inputs, a new scan, and new risks, exactly when you have the least attention to spare. Immutability is not an obstacle to rollback; it is what makes rollback safe.

### 4.7 Determinism discipline in CI

The test jobs obey a discipline that makes every red a real finding:

- **Pinned SDK.** `mcp==2.4.0` in `pyproject.toml`; the lockfile's hash recorded in CI. A dependency cannot change between runs.
- **No network in test jobs.** Only the build job pulls base images and packages. The test suite must pass in a network-less runner, which *proves* the offline property rather than asserting it.
- **Frozen token fixtures.** `exp`/`nbf`/`iat` are fixed absolute values (or a job-start epoch passed as an env var) — no test can flake by crossing a real-time boundary. Quiz Q10's trap: "now + 1h" fixtures cross boundaries as the job runs.
- **Injected clock for rate-limit tests.** The 04-08 `TokenBucket(clock=...)` pattern — deterministic refill assertions at exact boundaries, no sleeping.
- **Bounded runtimes.** A `timeout` on every job (e.g., `timeout: 10m`) — a hung test fails loudly instead of stalling the pipeline for the runner's default timeout.

The argument for why **a flaky security test is worse than a flaky feature test** (quiz Q8's answer): feature flakiness wastes minutes; security flakiness **destroys the signal**. The battery's value is that red means "an attack class is no longer refused." If that signal is intermittent, the team learns to re-run reds until they pass — and the day a real regression lands, it gets re-run too. A gate that is sometimes wrong is a gate nobody respects: fail-closed separation only works if the battery is deterministic enough that every red is a real finding. That is why determinism is a *security* property of this pipeline, not a convenience.

### 4.8 Supply-chain controls and provenance

Five controls, each mapped to the attack it defeats (quiz Q9's answer):

| Control | Mechanism | Attack defeated |
|---|---|---|
| **Sign images at build** | cosign signature over the image digest from the pipeline's key | **Tag mutation / registry tampering** — a pushed blob or moved tag does not carry the signature; admission rejects it |
| **Build provenance attestation** | SLSA-style attestation: repo, commit, pipeline id, inputs, build tool (cosign attest) | **Tampered promotion** — an image claiming to be v1.4.2 built from different sources or a different pipeline fails attestation verification |
| **Pin the base image by digest** | `FROM python:3.12-slim@sha256:...` — not the mutable `python:3.12-slim` tag | **Poisoned base image** — a compromised or maliciously updated upstream layer cannot silently enter every build; the digest also makes the scan meaningful (the thing scanned is the thing built) |
| **Lockfile-pinned dependencies** | `uv.lock` / `requirements.txt` with hashes; bit-for-bit reproducible venv | **Dependency confusion** — an attacker publishing a same-named package on a public index that the resolver picks up; the silent upgrade supply-chain hit |
| **Verify at deploy admission** | Kyverno/OPA policy: only signed, attested images with clean scans | **The loop closes** — the runtime refuses anything that did not pass the gauntlet |

Together: the artifact identity is continuous from commit to running pod, and every link is checkable. This is the fleet-level version of the `tutorial-local-server-security.mdx` guidance for local servers (pin versions, prefer artifacts with provenance metadata, verify signatures) — the same discipline, applied to the container fleet the academy ships.

## 5. Fundamental Concepts

| Term | Definition |
|---|---|
| Stage order | `lint → test → security → build → scan → deploy` — cheap gates first, artifact gates on what runs, deploy last |
| In-process client | `Client(mcp)` connected directly to the server object; exercises the protocol stack, skips the HTTP layer and authorization |
| Fake AS | A test-local authorization server with its own keypair and JWKS; the verifier under test still performs real signature verification |
| Token fixtures | JWTs with frozen `exp`/`nbf`/`iat` and controlled scope/audience variants; deterministic, offline |
| Security battery | The set of refusal contracts from 04-03..04-08, run as a distinct stage with its own red signal |
| Artifact gate | Scanning the built image (not source, not base alone) — the thing that will actually run |
| Immutable tag | `$CI_REGISTRY_IMAGE/name:$CI_COMMIT_SHA` — one tag, one image, one commit; `latest` is banned |
| Signed image | A cosign signature over the image digest, created at build; verified at deploy admission |
| Rollback rule | Redeploy the previous signed, scanned tag; never rebuild under incident pressure |
| Fail-closed separation | Security regressions block the pipeline with a signal that cannot be read as feature flakiness |
| Determinism discipline | Pinned SDK, no network, frozen fixtures, injected clocks, bounded runtimes — every red is a real finding |
| Supply-chain controls | Signing, attestation, digest-pinned base, locked dependencies, admission verification |

## 6. Technical Architecture

```
The pipeline, end to end:

commit ──► lint ──► test ──► security ──► build ──► scan ──► deploy
           │       │         │             │         │         │
           │       │         │             │         │         └─ staging (auto)
           │       │         │             │         │            production (manual)
           │       │         │             │         │
           │       │         │             │         └─ Trivy on the pushed image
           │       │         │             │            --exit-code 1, .trivyignore
           │       │         │             │
           │       │         │             └─ docker build, tag $CI_COMMIT_SHA,
           │       │         │                push, cosign sign
           │       │         │
           │       │         └─ the battery: 401/403, traversal, injection,
           │       │            SSRF, rate limits, audit — offline, fixtures
           │       │
           │       └─ in-process protocol tests + HTTP-layer
           │          authorization tests (fake AS, local JWKS)
           │
           └─ ruff, mypy (Python) / eslint, tsc (TS) / clippy (Rust)

Fleet structure (three languages, one gate structure):

linux-ops-mcp        (Python)     → lint: ruff+mypy · test: pytest · build/scan/deploy
monitoring-mcp       (Python)     → same + the security battery
k8s-status-mcp       (Rust)       → lint: clippy · test: cargo test · build/scan/deploy
logsearch-mcp        (TypeScript) → lint: eslint+tsc · test: vitest · build/scan/deploy
fleet-client         (TypeScript) → lint: eslint+tsc · test: vitest (client tests only)
```

## 7. Internal Execution Details

**Job parallelism within the test stage.** GitLab runs jobs within a stage in parallel by default. The in-process tests and the HTTP-layer authorization tests are separate jobs — they can run concurrently on different runners, and their red signals are distinct. The security battery as its own stage runs after `test` passes; a security failure blocks `build` regardless of test-stage results.

**The registry tag as the artifact identity.** `$CI_COMMIT_SHA` is the full 40-character commit hash — globally unique per commit. The tag is immutable in every registry that enforces tag immutability (GitLab's built-in registry supports it; enable it per-repository). Even without registry enforcement, the *convention* — only ever reference images by commit SHA in deployments — makes the tag functionally immutable: a deployment references `:abc123…`, and `kubectl rollout undo` resolves to the prior revision's SHA.

**cosign key management.** The private key is a GitLab CI **protected** variable — only available on protected branches (`main`, `release/*`). The public key is public: it is embedded in the Kyverno policy, the cluster's admission configuration, and the repo. A merge request from a non-protected branch cannot access the signing key — its builds are unsigned and cannot deploy to production even if the deploy stage were somehow reached.

**kind in the integration stage.** `kind create cluster --name ci-$CI_PIPELINE_ID`, `kind load docker-image --name ci-$CI_PIPELINE_ID $IMAGE`, `kubectl apply -f k8s/`, then the probe: wait for the deployment to report `Available=True`, hit the `/health` endpoint via `kubectl port-forward` or a temporary NodePort, and run a scripted end-to-end conversation (the fleet-client calls `query_metrics` and asserts a structured result). The cluster is destroyed after the job — `kind delete cluster --name ci-$CI_PIPELINE_ID` — in an `after_script` so a failed job does not leak a cluster.

## 8. Diagrams

```
IMAGE IDENTITY — commit to running pod

  git commit (SHA: abc123…)
        │
        ▼ build job
  docker build → registry.example.com/mcp/monitoring-mcp:abc123…
        │                (immutable tag)
        ├── cosign sign  → signature over the digest
        │
        ▼ scan job
  trivy image → HIGH/CRITICAL? → .trivyignore (reviewed exceptions)
        │
        ▼ deploy job
  kubectl set image → pod spec references :abc123…
        │
        ▼ admission (Kyverno)
  verify signature + attestation → RUN
        (unsigned/tampered → REFUSE)


DETERMINISM — what makes a red a finding

  pinned SDK       mcp==2.4.0 (lockfile hash in CI)
  no network       test jobs run network-less (proves offline property)
  frozen fixtures  exp/nbf/iat as absolute values — no boundary crossings
  injected clock   TokenBucket(clock=...) — no sleeps
  bounded runtime  timeout: 10m — hung tests fail loudly

  ⇒ every red in the security battery is a real attack-class regression
```

## 9. Code Examples

### 9.1 The complete `.gitlab-ci.yml` (Python service — monitoring-mcp)

```yaml
# .gitlab-ci.yml — monitoring-mcp (Python); the fleet's TS/Rust services
# follow the same shape with their own lint/test commands.

stages: [lint, test, security, build, scan, deploy]

variables:
  IMAGE: $CI_REGISTRY_IMAGE/monitoring-mcp
  TAG: $CI_COMMIT_SHA
  UV_CACHE_DIR: .uv-cache

default:
  image: python:3.12-slim
  cache:
    key:
      files: [uv.lock]
    paths: [$UV_CACHE_DIR]
  before_script:
    - pip install --no-cache-dir uv
    - uv sync --frozen

lint:
  stage: lint
  script:
    - uv run ruff check src/ tests/
    - uv run mypy src/
  timeout: 5m

unit-tests:
  stage: test
  script:
    - uv run pytest tests/unit/ tests/protocol/ -q --timeout=120
  timeout: 10m

authz-tests:
  stage: test
  script:
    # HTTP-layer authorization tests: fake AS, local JWKS, fixture tokens.
    # No network: the fake AS runs in-process on a test port.
    - uv run pytest tests/authz/ -q --timeout=120
  timeout: 10m

security-battery:
  stage: security
  script:
    # The refusal contracts from 04-03..04-08.
    # Offline (fixtures), deterministic (frozen claims, injected clock).
    - uv run pytest tests/security/ -q --timeout=120
  timeout: 10m

build-image:
  stage: build
  image: docker:27
  services: [docker:27-dind]
  variables:
    DOCKER_TLS_CERTDIR: "/certs"
  before_script:
    - docker login -u $CI_REGISTRY_USER -p $CI_REGISTRY_PASSWORD $CI_REGISTRY
  script:
    - docker build -t $IMAGE:$TAG .
    - docker push $IMAGE:$TAG
    - cosign sign --key env://COSIGN_PRIVATE_KEY $IMAGE:$TAG
  timeout: 10m
  rules:
    - if: $CI_COMMIT_BRANCH == "main"

vulnerability-scan:
  stage: scan
  image:
    name: aquasec/trivy:latest
    entrypoint: [""]
  variables:
    TRIVY_NO_PROGRESS: "true"
  before_script: []
  script:
    - trivy image
      --severity HIGH,CRITICAL
      --exit-code 1
      --ignore-unfixed
      $IMAGE:$TAG
  timeout: 10m
  rules:
    - if: $CI_COMMIT_BRANCH == "main"

deploy-staging:
  stage: deploy
  image: bitnami/kubectl:latest
  before_script: []
  script:
    - kubectl -n mcp-staging set image deploy/monitoring-mcp
      server=$IMAGE:$TAG
    - kubectl -n mcp-staging rollout status deploy/monitoring-mcp
      --timeout=120s
  environment:
    name: staging
    url: https://staging-mcp.example.com
  timeout: 5m
  rules:
    - if: $CI_COMMIT_BRANCH == "main"

deploy-production:
  stage: deploy
  image: bitnami/kubectl:latest
  before_script: []
  script:
    - kubectl -n mcp-production set image deploy/monitoring-mcp
      server=$IMAGE:$TAG
    - kubectl -n mcp-production rollout status deploy/monitoring-mcp
      --timeout=180s
  environment:
    name: production
    url: https://mcp.example.com
  when: manual
  timeout: 5m
  rules:
    - if: $CI_COMMIT_BRANCH == "main"
```

### 9.2 The HTTP-layer authorization test — fake AS, real verifier

```python
"""tests/authz/test_write_scope_gate.py — 403 + insufficient_scope contract."""
from __future__ import annotations

import pytest
from httpx import ASGITransport, AsyncClient

from mcp import Client
from monitoring_mcp.server import build_app
from tests.authz.fake_as import FakeAS


@pytest.fixture
def fake_as() -> FakeAS:
    return FakeAS(issuer="https://auth.example.com")


async def test_read_scope_token_cannot_call_write_tool(fake_as: FakeAS):
    """A metrics:read-only token hits a write tool → 403 + insufficient_scope."""
    token = fake_as.mint(scopes=["metrics:read"])
    app = build_app(jwks=fake_as.jwks(), issuer=fake_as.issuer)

    async with AsyncClient(
        transport=ASGITransport(app=app), base_url="https://test"
    ) as http:
        resp = await http.post(
            "/mcp",
            headers={
                "Authorization": f"Bearer {token}",
                "MCP-Protocol-Version": "2026-07-28",
                "Mcp-Method": "tools/call",
                "Mcp-Name": "restart_service",
            },
            json={
                "jsonrpc": "2.0",
                "id": 1,
                "method": "tools/call",
                "params": {
                    "name": "restart_service",
                    "arguments": {"service": "api-gateway"},
                },
            },
        )

    assert resp.status_code == 403
    www_auth = resp.headers.get("www-authenticate", "")
    assert "insufficient_scope" in www_auth
    assert "incidents:write" in www_auth
```

### 9.3 The kind-based integration stage (reusable job)

```yaml
# .gitlab-ci.yml (excerpt) — the kind integration job

integration-kind:
  stage: deploy
  image: alpine:3.20
  needs: [vulnerability-scan]
  variables:
    KIND_VERSION: v0.23.0
  before_script:
    - apk add --no-cache curl bash
    - curl -sLo kind "https://kind.sigs.k8s.io/dl/$KIND_VERSION/kind-linux-amd64"
    - chmod +x kind && mv kind /usr/local/bin/
    - curl -sLO "https://dl.k8s.io/release/stable.txt"
    - K8S_VERSION=$(cat stable.txt)
    - curl -sLO "https://dl.k8s.io/release/$K8S_VERSION/bin/linux/amd64/kubectl"
    - chmod +x kubectl && mv kubectl /usr/local/bin/
  script:
    - kind create cluster --name ci-$CI_PIPELINE_ID --wait 60s
    - kind load docker-image --name ci-$CI_PIPELINE_ID $IMAGE:$TAG
    - kubectl apply -f k8s/
    - kubectl set image deploy/monitoring-mcp server=$IMAGE:$TAG
    - kubectl rollout status deploy/monitoring-mcp --timeout=180s
    # Probe: the custom /health route (never authenticated — 04-10)
    - kubectl port-forward deploy/monitoring-mcp 18080:8080 &
    - sleep 5
    - curl --fail http://127.0.0.1:18080/health
    # End-to-end conversation: the fleet-client against the in-cluster server
    - cd tests/integration && uv run pytest -q --timeout=300
  after_script:
    - kind delete cluster --name ci-$CI_PIPELINE_ID || true
  timeout: 15m
  rules:
    - if: $CI_COMMIT_BRANCH == "main"
```

## 10. Practical Engineering Scenarios

**Scenario — the fleet's three languages.** The repo hosts linux-ops-mcp and monitoring-mcp (Python), k8s-status-mcp (Rust), logsearch-mcp (TypeScript), and fleet-client (TypeScript). The pipeline uses one stage structure for all: each service's lint and test jobs run its native tooling (`ruff`/`mypy`, `cargo clippy`/`cargo test`, `eslint`/`tsc`/`vitest`). The build, scan, and deploy stages are shared templates with per-service variables (`IMAGE`, the deployment name, the namespace). The security battery exists only for the servers that implement authorization (monitoring-mcp, linux-ops-mcp); the client and the Rust service have their own contract tests but not a battery. One pipeline, one gate structure, three languages — the MCP part (the in-process client tests, the authorization fixtures, the battery) is Python-specific, and the pattern is the same in the other languages' native test frameworks.

**Scenario — the base image bump.** `python:3.12-slim` is republished upstream with a critical patch. Because the pipeline pins the base by digest, the build does not silently pick up the change; the next build using the same digest produces a bit-for-bit identical image. The bump is a deliberate commit: update the digest, run the pipeline, scan the new image (which now contains the patch), sign, deploy. The scan result changes only when the input changes — that is the reproducibility property the supply-chain controls buy.

## 11. Common Mistakes

1. **`--exit-code 0` on the scan job.** The scanner reports findings; the gate never blocks. Scanning becomes documentation, not a control.
2. **`latest` tags in deployments.** The deploy references an image that can silently change; rollback is undefined ("latest of what?"). Tag by commit SHA.
3. **Authorization tests against the in-process client.** `get_access_token()` is always `None` there; the verifier is not in the code path. The tests can never fail meaningfully.
4. **Fixture tokens with "now + 1h" expiry.** The fixture crosses a real-time boundary as jobs queue; a token that was valid becomes invalid. Freeze absolute timestamps.
5. **Live authorization server in CI.** Network dependency, flaky runs, live credentials in logs — the fake AS gives strictly better testing power (exact claim fabrication).
6. **Security battery mixed into the unit suite.** The red signal blurs into "flaky test" — the exact failure mode the distinct stage exists to prevent.
7. **Rollback as `git revert` + rebuild.** A new artifact under incident pressure — new inputs, new scan, new risks. Roll back to the previous signed tag.
8. **Sleeping in rate-limit tests.** Non-deterministic, slow, and the assertion is at an approximate boundary. Inject the clock.
9. **Base image pinned by tag.** `python:3.12-slim` is mutable upstream; a poisoned rebuild enters silently. Pin by digest.
10. **The signing key available on unprotected branches.** Merge-request pipelines can sign images → a tampered MR can produce a "CI-built" image. Restrict the key to protected branches.

## 12. Security Implications

- **The pipeline is part of the security architecture.** The battery, the scan gate, the signature, and the admission policy are four layers of defense that operate on the artifact path. A regression that slips past code review is caught by the battery; a vulnerable dependency is caught by the scan; a tampered image is caught by admission.

- **Fail-closed separation is a security property.** A security regression that blocks the pipeline under its own name forces a review; the same regression buried in a feature suite can be re-run to green. The pipeline's design decides whether "red" means "broken feature" or "attack class no longer refused."

- **Supply-chain integrity is the artifact's identity.** Signing, attestation, digest pinning, and locked dependencies make it possible to answer — during an incident — "exactly what code is running, built from what, by whom?" in minutes. Without them, the answer is a guess.

## 13. Performance Considerations

- **The in-process tests run in seconds** — no sockets, no process boundaries, no fixtures requiring a live server. The full protocol test suite for monitoring-mcp (17+ tests) runs in under 30 seconds.

- **The security battery is designed to run per-commit** — offline, fixtures, injected clocks. It is not a nightly job; it is a gate on every merge to `main`.

- **Trivy's first run downloads the CVE database** (~40 MB). Cache it between runs (`cache:` with the `TRIVY_CACHE_DIR` path) or use a `services:` sidecar with a warmed cache.

- **kind create/delete adds ~60–90 seconds** per integration job. It is worth it for the end-to-end signal; it is not worth it for every commit — run it on `main` merges and release branches, not on MR pipelines.

- **`uv sync --frozen` is cached by lockfile hash** — a lockfile that hasn't changed gives a near-instant sync on a warm cache.

## 14. Engineering Trade-offs

| Decision | Wins | Costs |
|---|---|---|
| In-process protocol tests | Fast, deterministic, full SDK stack | Skips HTTP layer and authorization — must be paired with HTTP-layer tests |
| Fake AS with fixture keys | Offline, deterministic, exact claim fabrication | The fake AS is not the real AS — protocol drift between fixture and production issuer is a blind spot |
| Security battery as distinct stage | Fail-closed separation; distinct red signal | One more stage in the pipeline; requires its own review cadence |
| Digest-pinned base image | Reproducible builds; poisoned upstream cannot enter silently | The bump is a manual commit; patches wait for a human |
| Signed images + admission policy | Only CI-built images run; tampering detected at admission | Key management; the admission controller is a new critical component |
| kind-based integration | A real cluster, real probes, real end-to-end | ~90 seconds per job; Docker-in-Docker requirement on runners |
| Frozen fixture timestamps | No boundary-crossing flakes | Fixtures need regeneration when the policy changes (rare, deliberate) |

## 15. Official References

All MCP citations are the `2026-07-28` revision; SDK behavior is the pinned `mcp` 2.4.0. URLs accessed 2026-12-22. The MCP spec and SDK docs are published at their official sites; the underlying sources are the GitHub repositories `modelcontextprotocol/modelcontextprotocol` (spec) and `modelcontextprotocol/python-sdk` (SDK docs) — the academy verified all claims against the local corpus mirrors of these repositories.

- MCP Streamable HTTP transport (the 405/header rules the compliance tests exercise): https://modelcontextprotocol.io/specification/2026-07-28/basic/transports/streamable-http (repo: `docs/specification/2026-07-28/basic/transports/streamable-http.mdx`)
- Security Best Practices tutorial (the attack classes the battery tests): https://modelcontextprotocol.io/docs/2026-07-28/tutorials/security/security_best_practices (repo: `docs/tutorials/security/security-best-practices.mdx`)
- Local Server Security tutorial (provenance, SBOM, pinning, signing): https://modelcontextprotocol.io/docs/2026-07-28/tutorials/security/local-server-security (repo: `docs/tutorials/security/local-server-security.mdx`)
- Python SDK deployment docs: https://py.sdk.modelcontextprotocol.io/run/deploy/ (repo: `modelcontextprotocol/python-sdk`, `docs/run/deploy.md`)
- Python SDK ASGI docs (custom routes, the `/health` probe target): https://py.sdk.modelcontextprotocol.io/run/asgi/ (repo: `docs/run/asgi.md`)
- GitLab CI/CD documentation — pipeline configuration, `rules`, environments, protected variables: https://docs.gitlab.com/ee/ci/ (accessed 2026-12-22; official docs site)
- Trivy — container image scanning: https://github.com/aquasecurity/trivy (accessed 2026-12-22)
- cosign — container signing, verification, and storage of artifacts in an OCI registry: https://github.com/sigstore/cosign (accessed 2026-12-22)
- SLSA — supply-chain integrity levels and attestation model: https://slsa.dev/ (accessed 2026-12-22)
- kind — Kubernetes IN Docker: https://kind.sigs.k8s.io/ (accessed 2026-12-22)
- Kyverno — Kubernetes-native policy management (image verification): https://kyverno.io/docs/ (accessed 2026-12-22)

## 16. Practical Exercises

Full set in `exercises/exercise-04-11.md`. Highlights:

1. **Build the pipeline** — the complete `.gitlab-ci.yml` for monitoring-mcp; run it locally with `gitlab-runner exec` or a self-hosted runner; every stage green.
2. **The fake AS** — implement the `FakeAS` class, the JWKS endpoint, and the fixture-token minting; write the 401/403 tests against a real verifier.
3. **The security battery** — seven refusal contracts, each with a distinct failure name; inject a deliberate regression and watch the battery catch it.
4. **Debug: the broken scan gate** — `--exit-code 0`, floating tags, and the mixed-in battery: the exact defects from quiz Q10, fixed.
5. **Design: three languages, one pipeline** — the fleet's TS and Rust services on the same gate structure; what is shared, what is per-service.
6. **kind integration** — the full job: cluster, load, deploy, probe, end-to-end conversation, teardown.

## 17. Knowledge Review

1. **Q:** Why lint → test → build → scan → deploy, in that order? **A:** Cheap, fast gates reject bad changes first; the image is built once and scanned as the artifact that will actually run; deploy is the last, gated step.
2. **Q:** What does the in-process `Client(mcp)` exercise, and what does it skip? **A:** It runs the full SDK protocol stack — dispatcher, tool handlers, validation, structured outputs — fast, with no sockets. It skips the HTTP layer, authorization included: `get_access_token()` is always `None` there.
3. **Q:** Why sign tokens with a local JWKS instead of calling the staging AS? **A:** Determinism and offline isolation; the tests fabricate exact claim sets (`exp` edge cases, wrong audience) while the verifier still performs real signature verification against the fixture keys.
4. **Q:** What does `--exit-code 1` on the Trivy job do? **A:** Makes the scan a gate: HIGH/CRITICAL findings fail the job, blocking deploy. `--exit-code 0` reports findings but never blocks.
5. **Q:** Why is rollback "redeploy the previous signed tag" and not "rebuild from a reverted commit"? **A:** The previous tag is an immutable, signed, already-scanned artifact you already trust; a rebuild under incident pressure is a new artifact with new risks.
6. **Q:** Why is a flaky security test worse than a flaky feature test? **A:** Feature flakiness wastes minutes; security flakiness destroys the signal — red must mean "an attack class is no longer refused," and an intermittent red teaches the team to re-run rather than investigate.

## 18. Chapter Examination

Take the closed-book quiz: `assessments/season-04/quizzes/quiz-04-11.md` (100 points, pass ≥ 80).