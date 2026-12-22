# Season 04 — Exercise 04-11: CI/CD for MCP Services

**Lesson:** `seasons/season-04/lessons/04-11-cicd-for-mcp-servicecs.md`
**Lab:** no notebook (per the season README: exercises + the season
project's pipeline carry this chapter)
**Est. total time:** 4–5 hours
**Stack:** Python 3.12, `mcp[cli]` 2.4.0, pytest, GitLab CI syntax
(runner optional — the exercises are writable and testable locally),
docker/podman for the build exercises. Offline for all test
exercises. No paid APIs.

---

## Exercise 1: The Q10 pipeline, repaired and proven (60–90 min)

Take the quiz's first-cut `.gitlab-ci.yml` (five defects: the
`--exit-code 0` scan, the `:latest` tags, security-tests inside the
test stage, no signing, no admission verification) and repair it as
`pipeline/ci.yml` — then *prove* each repair:

1. **The gate**: write a local `scan-gate.sh` that runs
   `trivy image --severity HIGH,CRITICAL --exit-code 1 …` against a
   fixture image (or a stub scanner emitting fixture findings) —
   assert the script exits 1 on a HIGH finding and 0 on a clean one.
   With `--exit-code 0`, assert it exits 0 *despite* the finding (the
   defect, demonstrated).
2. **The tags**: assert (grep) the deploy job references
   `$CI_COMMIT_SHA`, never `latest`; write the two-sentence
   provenance/rollback justification as a comment at the deploy job.
3. **The separation**: promote `security-tests` to its own stage;
   assert (grep) the stages list contains it between test and build.
4. **Signing + admission**: add `cosign sign` at build and
   `cosign verify --key …` as the deploy job's first line; stub both
   (echo-based) if cosign is unavailable locally.

**Acceptance:** the repaired yaml; the gate script's two assertions
(blocking vs reporting); a one-paragraph note per repair naming the
defect it closes (§4.4–§4.6's language).

---

## Exercise 2: The frozen-fixture auth matrix (75–90 min)

Build `tests/http_auth/` for the monitoring-mcp shape (a small SDK
server + the lab-04-03 verifier pattern, HMAC fixtures):

1. `fixtures.py`: the fake AS (fixture key + token minter
   `make_token(scope=, sub=, exp=, aud=, iss=)`) and the **frozen**
   constants: `FROZEN_NOW`, `VALID_TOKEN` (exp = FROZEN_NOW + 3600),
   `EXPIRED_TOKEN` (exp = FROZEN_NOW - 1), `READ_ONLY_TOKEN`,
   wrong-issuer and wrong-audience tokens.
2. `test_edge.py`: the matrix — valid → 200-path; expired → 401;
   wrong iss/aud → 401; read-only against the write tool → the
   handler's refusal/403. All against a loopback server (ephemeral
   port, same-cell teardown).
3. **The determinism proof**: run the suite twice in a row and diff
   the runtimes (both under a second); assert zero network syscalls
   by running with sockets-to-non-localhost blocked (or simply: the
   suite passes with the network interface name impossible — the
   honest version: grep the suite for httpx calls to non-127.0.0.1
   and assert none).

**Acceptance:** the matrix green, twice, fast; the frozen-constants
grep (no `time.time()` in the fixtures — constants only).

---

## Exercise 3: The flaky test, felt (45 min)

Take this deliberately wall-clock-dependent security test and fix it:

```python
def test_expired_token_is_rejected(server_with_auth):
    token = make_token(exp=time.time() - 1)   # depends on NOW
    resp = server_with_auth.post(auth=token, json=tools_call("query"))
    assert resp.status_code == 401

def test_rate_limit_blocks_the_hammer(server):
    for _ in range(100):
        resp = server.post(json=tools_call("query"))
    time.sleep(1.0)                            # real sleep
    assert server.bucket.tokens == 5.0        # depends on real elapsed
```

**Task:** (a) Make the first test *deterministic*: the frozen
`EXPIRED_TOKEN` fixture (a constant `exp`), the verifier's clock left
production-real (the fixture is frozen, not the verifier). (b) Make
the second deterministic: the injected clock (lab-04-08's harness).
(c) Write the argument as a docstring: why a wall-clock security test
is a rehearsal for ignoring the alarm (§4.7's thesis, in your words).

**Acceptance:** both tests pass twice in a row with identical
runtimes; the docstring argument; grep proves zero `time.sleep` in
the file.

---

## Exercise 4: Debug — the pipeline that deploys on red (45 min)

```yaml
stages: [lint, test, build, scan, deploy]
security-tests:
  stage: test
  allow_failure: true              # "security findings shouldn't block"
  script:
    - uv run pytest tests/security -q
vulnerability-scan:
  stage: scan
  script:
    - trivy image --severity HIGH,CRITICAL --exit-code 0 $IMAGE:latest
deploy-production:
  stage: deploy
  when: on_success
  script:
    - kubectl set image deploy/mcp server=$IMAGE:latest
```

**Task:** (a) Name the three defects that each independently let a
red pipeline deploy (`allow_failure: true` on the battery; the
`--exit-code 0` scan; `:latest` masking what deployed). (b) For each,
the failure story in one sentence — what attack ships to production
through that hole. (c) Fix all three; assert (grep) the fixed file:
no `allow_failure` on security jobs, `--exit-code 1`, `$CI_COMMIT_SHA`
in deploy. (d) State the principle the three fixes share (§4.1's
organizing rule).

**Acceptance:** the three one-sentence failure stories; the fixed
file passing the grep assertions; the principle named.

---

## Exercise 5: Design — the fleet's pipeline (60 min)

Write `fleet-pipeline.md` — one page, the secure-monitoring-mcp
pipeline as a specification:

| Field | Your decision |
|---|---|
| Stages + jobs | (the full list; one "proves" line each) |
| The offline test strategy | (in-process + http-auth + battery; what each sees) |
| The fixture set | (fake AS, frozen tokens, injected clocks — the determinism contract) |
| Image naming + promotion | (per-commit tag; sign at build; the promotion path dev→staging→prod) |
| The scan gate | (severities, exit-code, the exception process with owner+expiry) |
| Admission control | (signature verification at deploy; the pinned key's home) |
| Rollback | (the rule; the exact command; what the audit+provenance join answers) |
| Supply-chain controls | (signing/attestation/digest-base/lockfile/admission — each mapped to its attack) |

**Acceptance:** every row with exact values or named components; the
supply-chain row citing §4.8's five controls with their attacks; the
rollback row naming both evidence systems (04-08's trail + this
chapter's attestations).

---

## Exercise 6 (stretch): The local pipeline, run (45–60 min)

Make Exercise 1's pipeline *actually run* locally: a `run-local.sh`
that executes the stages in order (lint → unit → battery → build →
scan-stub → deploy-stub) against the monitoring-mcp checkout, each
stage a real command, the scan stub emitting a fixture finding once
then clean. Assert: the run stops at scan when the finding is
present, completes when clean — the fail-closed ordering, felt.

**Acceptance:** two runs (red-run stops at scan with the finding
named; green-run completes) captured in your notes; the stage order
grep-verified in the script.
