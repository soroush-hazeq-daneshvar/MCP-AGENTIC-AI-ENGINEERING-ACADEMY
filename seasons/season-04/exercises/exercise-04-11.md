# Season 04 -- Exercise 04-11: CI/CD for MCP Services

**Lesson:** `seasons/season-04/lessons/04-11-cicd-for-mcp-services.md`
**Est. total time:** 5--7 hours
**Stack:** GitLab CI (self-hosted runner or `gitlab-runner exec` for
local), Docker/Podman, Python 3.12, `mcp` 2.4.0, pytest, Trivy,
cosign, kind. No paid APIs; all tests run offline; the integration
stage uses kind with locally loaded images.

Work inside your Season 03 fleet checkout:
`seasons/season-03/season-project/monitoring-mcp/` unless an exercise
says otherwise. Keep the lab rules: pinned versions in `pyproject.toml`,
`README.md` notes for anything you had to look up.

---

## Exercise 1: The pipeline, end to end (75--90 min)

**Statement.** Build the complete `.gitlab-ci.yml` for monitoring-mcp
per the lesson's stage design (lint → test → security → build → scan →
deploy), run it locally with `gitlab-runner exec docker` (or push to a
self-hosted GitLab with a runner), and verify every stage green with
its own signal.

**Acceptance criteria:**

1. `.gitlab-ci.yml` at the repo root with the six stages and these
   jobs:
   - `lint` — `ruff check` + `mypy` (or `pyright`): the cheap gates.
   - `unit-tests` — `pytest tests/unit/ tests/protocol/` with the
     in-process `Client(mcp)` pattern: the SDK protocol stack, tool
     logic, schema validation.
   - `authz-tests` — `pytest tests/authz/` with the fake AS, local
     JWKS, and signed token fixtures (Exercise 2).
   - `security-battery` — its own **stage** with the refusal contracts
     (Exercise 3).
   - `build-image` — docker build, tag
     `$CI_REGISTRY_IMAGE/monitoring-mcp:$CI_COMMIT_SHA` (immutable;
     never `latest`), push, cosign sign.
   - `vulnerability-scan` — Trivy on the pushed image,
     `--exit-code 1`, HIGH/CRITICAL, with a `.trivyignore`
     allowlist.
   - `deploy-staging` — `kubectl set image` + rollout status (auto on
     main).
   - `deploy-production` — same, `when: manual`.
2. Every job has a `timeout:` (bounded runtimes) and the test jobs
   need no network (assert by inspection: no `pip install` in the
   job scripts — the image carries the locked venv).
3. A local run: either `gitlab-runner exec docker <job>` for each
   job, or a `Makefile` target `make ci-local` that runs the same
   scripts locally; every stage green.
4. README note: the stage-order organizing principle in one sentence
   (cheap, fast gates reject bad changes first; the image is built
   once and scanned as the artifact that will actually run; deploy
   is the last, gated step).

**Hints.** The lesson §9.1 is the complete YAML; this exercise is
adapting it to your repo and proving it runs. For `gitlab-runner
exec`, the variables (`$CI_COMMIT_SHA`) are not auto-set —
pass them explicitly or use `$CI_COMMIT_SHORT_SHA`-like stand-ins and
document the substitution.

---

## Exercise 2: The fake AS and the token fixtures (60--75 min)

**Statement.** Implement the `FakeAS` (the lesson §9.2 shape) with
fixture keys, a JWKS endpoint, and a minting helper; then write the
HTTP-layer authorization tests (401, 403 + `insufficient_scope`)
against the real `TokenVerifier`.

**Acceptance criteria:**

1. `tests/authz/fake_as.py`:
   - An RSA keypair generated at session start (fixed seed or
     checked-in fixture key).
   - `jwks()` — the public key in JWKS form.
   - `mint(subject=..., client_id=..., scopes=[...], audience=...,
     expires_in=3600, expired=False) -> str` — signs with RS256; the
     `iat`/`exp` are **frozen absolute values** (`self._now =
     1_700_000_000` or a job-start epoch passed in) — no test can
     flake by crossing a real-time boundary.
   - Variants: expired token, wrong audience, wrong issuer, missing
     scopes.
2. `tests/authz/test_401_403.py` with the HTTP-layer tests (httpx
   `ASGITransport` against the server app):
   - No token → `401` + `WWW-Authenticate` (with `resource_metadata`).
   - Expired token → `401` + `error="invalid_token"`.
   - Valid token, read scope only, write tool → `403` +
     `error="insufficient_scope"` + `scope="incidents:write"`.
   - Wrong-audience token → `401` (the verifier rejects; the test
     asserts the specific refusal).
3. The verifier under test performs **real** signature verification
   against the fixture JWKS: a test with a tampered token body
   (flip a byte in the payload, keep the signature) → rejected.
4. A determinism test: run the suite twice; the fixture tokens have
   the same `exp`/`nbf` values both runs (no time drift).
5. README note: why signing fixture tokens (not calling a live AS)
   preserves the real trust chain (the verifier still performs
   real crypto against the fixture keys — only the issuer is
   local) and what that buys (determinism, offline isolation, exact
   claim fabrication: `exp` edge cases, wrong audience, missing
   scope — the cases a real AS would never conveniently issue).

**Hints.** The lesson §4.3 and quiz Q3 are the sources. The frozen
`self._now` is the discipline: mint tokens with absolute timestamps.
PyJWT (`jwt.encode`) with `cryptography` for RSA — both pinned in the
lockfile. httpx `ASGITransport(app=build_app(...))` gives the HTTP
layer in-process: real routing, real middleware, no sockets.

---

## Exercise 3: The security battery as a distinct stage (60--75 min)

**Statement.** Implement the seven refusal contracts (lesson §4.4
table) as a pytest suite in `tests/security/`, each test with a
distinct failure name that maps to a specific attack class; then
inject a deliberate regression into the server and verify the
battery catches it under its own name.

**Acceptance criteria:**

1. `tests/security/test_battery.py` (or one file per contract) with
   these seven tests, each named for its attack class:
   - `test_unauthenticated_call_returns_401` (04-03).
   - `test_read_scope_token_on_write_tool_returns_403_insufficient_scope`
     (04-03).
   - `test_traversal_payload_is_contained` — `../../etc/passwd` in a
     path argument is refused with the resolved-path message (04-07).
   - `test_injected_tool_result_is_data_not_instructions` — a tool
     result containing a fake `system:` line does not change the
     server's behavior (04-05).
   - `test_ssrf_private_ip_is_refused` — a private-IP URL argument
     is refused by the egress policy (04-06).
   - `test_rate_limit_returns_429_with_retry_after` — per-identity
     quota exceeded → `429` + `Retry-After` (04-08).
   - `test_audit_record_written_for_every_call` — the sink receives
     a record with the six mandatory fields (04-08).
2. Each test is offline and deterministic: fixture tokens, injected
   clock, no network.
3. **The regression drill:** comment out the scope check in the
   write-tool handler (one line), run the battery, and verify:
   - `test_read_scope_token_on_write_tool_returns_403_insufficient_scope`
     fails — under its own name.
   - The other six still pass (the failure is isolated to the
     broken contract).
   - Restore the check; all seven green.
4. README note: the fail-closed separation argument (quiz Q4) —
   why the battery's red is a security signal that cannot be read
   as "just a flaky feature test," and what the battery must
   guarantee to earn that separation (offline, deterministic,
   one red signal per blocked attack).

**Hints.** The lesson §4.4's table is the contract list. For the
injected-tool-result test: call a tool whose *result* is controlled
by the test (a fixture-backed result), verify the next call is
unaffected — the point is that results are data, and the server
never executes instructions from them.

---

## Exercise 4: Debug -- the broken pipeline (45--60 min)

**Statement.** This `.gitlab-ci.yml` is the team's first cut. It has
the three defects the quiz's code question plants. Find them, fix
them, and verify each fix with a local run.

**Starter code (buggy):**

```yaml
stages: [lint, test, build, scan, deploy]
unit-tests:
  stage: test
  script:
    - uv run pytest tests/ -q
security-tests:
  stage: test
  script:
    - uv run pytest tests/security/ -q
build-image:
  stage: build
  script:
    - docker build -t $REGISTRY/mcp:latest .
    - docker push $REGISTRY/mcp:latest
vulnerability-scan:
  stage: scan
  script:
    - trivy image --severity HIGH,CRITICAL --exit-code 0 $REGISTRY/mcp:latest
deploy-production:
  stage: deploy
  script:
    - kubectl set image deploy/secure-monitoring-mcp
        server=$REGISTRY/mcp:latest
```

**Acceptance criteria:**

1. A written defect list (one line each) with the fix:
   - **(a) The scan never blocks:** `--exit-code 0` makes Trivy
     report findings but exit successfully — a report, not a gate.
     The corrected line: `--exit-code 1` (fail the job on
     HIGH/CRITICAL), plus a `.trivyignore` for reviewed exceptions.
   - **(b) Floating `latest` tags:** the deploy references an image
     that can silently change — reproducibility is gone (the image
     running is not necessarily the image scanned) and rollback is
     undefined ("latest of what?"). The correct tagging scheme:
     `$CI_COMMIT_SHA` per commit, immutable, referenced by deploy
     and rollback alike.
   - **(c) Security tests inside the `test` stage:** the battery's
     red signal blurs into feature-test noise. The fix: promote
     `security-tests` to its own **stage** (e.g., `security`
     between test and build) so the failure has its own name —
     while still guaranteeing offline, deterministic, one-red-per-
     attack (§4.4's conditions).
2. Each fix verified locally: run the scan with `--exit-code 1`
   against an image with a known CVE (a fixture image or
   `--ignore-unfixed` off) and watch the job fail; deploy reference
   by SHA and confirm `kubectl set image` receives the immutable
   tag.
3. The corrected pipeline is Exercise 1's file — this exercise's
   output is the defect list plus the diff.
4. README note: which defect is the most dangerous in production
   (the scan gate — it silently disables a security control; the
   floating tag is a close second) and which review question
   would have caught each.

**Hints.** The quiz Q10 is exactly this pipeline — the answer key's
three parts are the defect list. For the local Trivy run:
`trivy image --severity HIGH,CRITICAL --exit-code 1
--ignore-unfixed python:3.12-slim` against the local build proves
the gate without a registry round trip.

---

## Exercise 5: Design -- three languages, one pipeline (60--75 min)

**Statement.** Design (do not implement) the fleet-wide pipeline: the
three server languages (Python: linux-ops-mcp, monitoring-mcp; Rust:
k8s-status-mcp; TypeScript: logsearch-mcp, fleet-client) on one gate
structure. Which stages and jobs are shared templates, which are
per-service, and where the MCP-specific test patterns (in-process
client, fake AS, battery) live in each language's native stack.

**Deliverables:**

1. `docs/fleet-pipeline-design.md` (1--2 pages):
   - The shared stage structure (lint → test → security → build →
     scan → deploy) as a YAML template with per-service variables
     (`IMAGE`, deployment name, namespace).
   - Per-language lint/test jobs: Python (ruff/mypy, pytest); Rust
     (cargo clippy, cargo test); TypeScript (eslint/tsc, vitest).
   - The MCP-specific patterns per language:
     - The in-process client pattern in each language's SDK (Python:
       `Client(mcp)`; TypeScript: the equivalent in-process session;
       Rust: the test harness pattern) — the "exercises the protocol
       stack, skips the HTTP layer" property, stated per language.
     - The fake AS + fixture tokens: shared test helpers across the
       Python services; the same RSA fixture keys can sign tokens
       for every service's verifier tests.
     - The security battery: which contracts apply to which service
       (the battery exists only for the authenticated servers; the
       client and the Rust service have contract tests but not a
       battery).
   - The artifact identity rule: every image tagged by commit SHA,
     signed, scanned, admitted by policy — one rule, five services.
2. A review checklist: what a merge request touching only
   `fleet-client` (TypeScript) should run (and not run) — the
   per-service path through the shared structure.
3. README note: the trade-off between one pipeline with per-service
   variables vs one pipeline per service (coupling vs duplication),
   and which the fleet should choose.

**Hints.** The lesson §6 architecture diagram shows the fleet
structure. The design exercise's core argument: the *gate structure*
is universal (lint/test/security/build/scan/deploy), but the
*MCP-specific test patterns* are language-specific — and the fake
AS's fixture keys are shareable across services because every
verifier performs the same JWT verification.

---

## Exercise 6 (stretch): The kind integration stage (45--60 min)

**Statement.** Implement the kind-based integration job (lesson
§9.3): a real cluster on the runner, the image loaded, health probes
green, a scripted end-to-end conversation, teardown in `after_script`
— with an offline fallback documented for runners without Docker.

**Acceptance criteria:**

1. `.gitlab-ci.yml` (excerpt) with the `integration-kind` job:
   - `kind create cluster --name ci-$CI_PIPELINE_ID --wait 60s`.
   - `kind load docker-image --name ci-$CI_PIPELINE_ID $IMAGE:$TAG`.
   - `kubectl apply -f k8s/` + rollout status with a timeout.
   - The probe: `kubectl port-forward` + `curl --fail
     http://127.0.0.1:18080/health` (the unauthenticated custom
     route — right for probes).
   - The end-to-end conversation: the fleet-client (or the in-process
     client over a real socket) calls `query_metrics` and asserts a
     structured result.
   - `after_script: kind delete cluster --name ci-$CI_PIPELINE_ID
     || true` — a failed job does not leak a cluster.
2. A rules gate: the integration job runs on `main` merges only
   (not MR pipelines — the ~90s cluster cost is not worth it per
   commit).
3. **The offline fallback:** a documented path for runners without
   Docker — the same end-to-end conversation against a local
   uvicorn process (`uvicorn server:app` on a test port + the
   fleet-client against `http://127.0.0.1:PORT/mcp`), preserving
   the "real HTTP, real conversation" property without the cluster.
   State in the README which properties the fallback loses (probes,
   Deployment/rollout semantics, multi-replica statelessness).
4. README note: which integration signals kind adds over the
   local-uvicorn fallback (probe behavior, rollout status, the
   two-replica statelessness proof from 04-10 Exercise 1) and why
   those are worth 90 seconds on main merges.

**Hints.** The lesson §9.3 is the complete YAML. The port-forward +
`curl /health` pattern is the 04-10 probe discipline: custom routes
are never authenticated, which is exactly right for a health check
and wrong for anything private.