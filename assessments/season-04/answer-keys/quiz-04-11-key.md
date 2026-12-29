# Answer Key — Quiz 04-11

**Chapter:** 04-11 CI/CD for MCP Services · **Total:** 100 points · **Pass:** ≥ 80
**Lesson:** `seasons/season-04/lessons/04-11-cicd-for-mcp-services.md`
**Sources:** `mcp-auth/py_run_authorization.md` (in-memory `Client(mcp)` skips the HTTP layer, authorization included; `get_access_token()` is always `None` in-memory and over stdio), Season 04 facts rule 7 (security tests run offline: fake authorization servers / local JWKS / token fixtures), Season 03 in-process testing pattern.

---

## Section A — Multiple Choice (5 points each)

### Q1 — Correct: B

**Why:** The prescribed order is **lint → test → build → scan → deploy**, organized by cost and gate strength: lint and unit tests are cheap and catch most regressions in minutes, so they run before anything expensive; the image is built once (per commit) and then **scanned as the artifact that will actually run** — scanning what ships, not what the source implies; deploy is last and gated on everything before it. **Traps:** A and D put deploy before validation — production becomes the test environment; C reorders two cheap stages with a rationale that is not the organizing principle (the important split is "source gates → artifact gates → deploy").
**Lesson:** `seasons/season-04/lessons/04-11-cicd-for-mcp-services.md` §4.1 The stage design: lint → test → build → scan → deploy.

### Q2 — Correct: C

**Why:** The in-memory `Client(mcp)` "connects straight to the server object and skips the HTTP layer, authorization included" — everything protocol-shaped (dispatcher, handlers, schema validation, structured outputs, subscriptions) runs for real, with no sockets, which is what makes it fast and deterministic in CI. But precisely because the HTTP layer is skipped, the token verifier is never consulted and `get_access_token()` "is always `None`" in-process: authorization logic must be tested at the HTTP layer (a test client with an `Authorization` header and fixture tokens) or by unit-testing the scope-check function directly. **Traps:** A claims the full production stack runs in-process — the documented opposite; B invents a tool-execution skip; D inverts the split (schema validation is not wire-only).
**Lesson:** `seasons/season-04/lessons/04-11-cicd-for-mcp-services.md` §4.2 The in-process client in CI: what it proves, what it skips.

### Q3 — Correct: A

**Why:** The fake-AS/token-fixture payoff is **offline determinism**: no network dependency to flake or throttle, identical runs on every runner, no live credentials appearing in job logs, and — the real testing power — you can fabricate exact claim sets that a real AS would never issue conveniently: tokens at `exp` boundaries, missing scopes, wrong audience, wrong issuer. Crucially the verifier under test still performs real cryptographic verification against the fixture JWKS: the trust chain is real, only the issuer is local. **Traps:** B names a real annoyance but not the reason — a slow AS is a symptom of the network dependency, not the design rationale; C is flatly wrong — fixture tokens are *signed* and must verify, or the battery proves nothing; D invents a GitLab platform policy.
**Lesson:** `seasons/season-04/lessons/04-11-cicd-for-mcp-services.md` §4.3 The fake AS and token fixtures: the offline payoff.

### Q4 — Correct: D

**Why:** A distinct stage is **fail-closed separation**: the battery's red is a security signal with its own name, its own owners, and its own review cadence — it cannot be muted as "that flaky feature test again," and a regression in *which attacks are refused* blocks the pipeline on its own authority. The battery's contracts (each attack class → required refusal) evolve with the threat model, faster and more independently than functional behavior. **Traps:** A — the battery is designed to run per-commit, offline, in seconds (fixtures, no network); B is false — that is the entire point of the fake AS; C — job ordering within a stage already parallelizes; the argument is signal separation, not minutes saved.
**Lesson:** `seasons/season-04/lessons/04-11-cicd-for-mcp-services.md` §4.4 Security tests as a distinct stage.

### Q5 — Correct: C

**Why:** The gate must scan **the artifact that runs**: the built image — its runtime-stage layers and its base — after build, before deploy. That captures vulnerable *dependencies* (the venv in the image), the *base image* (its distro packages), and config baked into layers — the things source-level scanning (which is also worth doing, earlier) cannot see. The gate fails the pipeline on high/critical findings, with an explicit allowlist for accepted findings so the exception is a reviewed, expiring decision, not a silent norm. With a multi-stage build (04-09) only the runtime stage ships, so the scan surface is exactly the deployment surface. **Traps:** A — the base matters but so do your installed dependencies; B — source scanning misses the image layers and base; D — post-deploy scanning reports on production after the vulnerable artifact is already serving.
**Lesson:** `seasons/season-04/lessons/04-11-cicd-for-mcp-services.md` §4.5 Image scanning: the artifact gate.

### Q6 — Correct: B

**Why:** Signing at build time in CI attaches provenance to the image (this exact commit, this pipeline, these inputs); verifying at deploy admission (cluster policy) means only images CI built and signed can run — a hand-crafted or registry-tampered image is refused at the gate. Rollback then has a fast path that preserves every guarantee: the previous tag is an **immutable, signed, already-scanned artifact** — re-deploy it, and you are back on something proven, in minutes. The alternative (A) builds a *new* artifact under incident pressure — new inputs, new scan, new risks. **Traps:** C inverts reality — immutability is *why* rollback is safe; D treats signing and scanning as alternatives when they answer different questions (integrity vs. known vulnerabilities), and rollback via a floating tag redeploys something undefined.
**Lesson:** `seasons/season-04/lessons/04-11-cicd-for-mcp-services.md` §4.6 Signed images and the rollback rule.

---

## Section B — Short Answer (15 points each)

### Q7 — Reference answer

**Stages/jobs and their proofs:** `lint` — ruff + type-check: the cheap gates, minutes, catch mechanical regressions. `test` — unit suite via in-process `Client(mcp)`: the SDK protocol stack, tool logic, schema validation, and structured outputs all behave (no sockets, no auth — that layer is covered elsewhere). `security` — the attack battery: each refusal contract holds (no token → 401; read-scope token against a write tool → 403 + `insufficient_scope` challenge; traversal payloads rejected by containment; injected tool results do not change authorization behavior). `build` — build the image once, tagged `$REGISTRY/mcp:$CI_COMMIT_SHA` (immutable per commit; never `latest`), push, and **sign** it: the artifact exists and its provenance is recorded. `scan` — Trivy (or equivalent) on the pushed image, `--exit-code 1` on HIGH/CRITICAL with a reviewed allowlist: the artifact that will run is clean of known criticals. `deploy` — verify the signature at admission, then `kubectl set image ... server=$REGISTRY/mcp:$CI_COMMIT_SHA` (auto for staging, manual approval for production): the exact scanned, signed artifact is what runs. **Offline test strategy:** in-process client for protocol/tool behavior; HTTP-layer tests with a starlette/FastAPI test client driving real `Authorization` headers; tokens signed by a **local JWKS fixture** (RSA keypair in the repo or generated per job), with frozen `exp`/`nbf`/scope/audience variants — no network, deterministic, no live credentials in logs. **Rollback path:** documented and rehearsed — `kubectl set image` back to the previous signed SHA tag (or `kubectl rollout undo`, which resolves to that prior revision): re-deploy the trusted previous artifact; no rebuild, no re-scan under pressure.

**Grading guide:** 6 pts the five stages with one-line proofs (≈1.2 each); 4 pts the offline strategy naming both layers (in-process + HTTP-layer with local JWKS fixtures); 3 pts tagging/signing scheme; 2 pts the rollback path as re-deploy of the previous signed tag.
**Common traps:** `latest` tags; authz tests written against the in-process client (they can never fail meaningfully — the verifier is skipped); rollback described as `git revert` + rebuild.
**Lesson:** `seasons/season-04/lessons/04-11-cicd-for-mcp-services.md` §4.1 The stage design; §4.2 The in-process client in CI; §4.6 Signed images and the rollback rule.

### Q8 — Reference answer

**Discipline:** the SDK is pinned (`mcp==2.4.0`) and the lockfile's hash recorded, so a dependency can't change between runs; test jobs run with **no network** (only the build job pulls base images and packages) — the test suite must pass in a network-less runner, which *proves* the offline property rather than asserting it; token fixtures carry **frozen timestamps** (`exp`, `nbf`, `iat` fixed absolute values or a job-start epoch) so no test can flake by crossing a real-time boundary; rate-limit tests use an **injected clock** (the 04-08 pattern) rather than sleeps — deterministic, fast, and assertable at exact refill boundaries; suite runtime is bounded (timeout) so a hung test fails loudly instead of stalling the pipeline. **Why a flaky security test is worse:** feature flakiness wastes minutes; security flakiness destroys the *signal*. The battery's value is that red means "an attack class is no longer refused" — if that signal is intermittent, the team learns to re-run reds until they pass, and the day a real regression lands it gets re-run too. A gate that is sometimes wrong is a gate nobody respects: fail-closed separation only works if the battery is deterministic enough that every red is a real finding. That is why determinism is a *security* property of this pipeline, not a convenience.

**Grading guide:** 3 pts pinned SDK/lockfile; 2 pts no-network test jobs; 3 pts frozen fixture timestamps and the injected clock; 2 pts bounded runtime; 5 pts the flaky-security-test argument (signal destruction, re-run culture, gate credibility).
**Common traps:** sleeps in rate-limit tests; fixtures whose `exp` is "now + 1h" (crosses boundaries); treating determinism as polish.
**Lesson:** `seasons/season-04/lessons/04-11-cicd-for-mcp-services.md` §4.7 Determinism discipline in CI.

### Q9 — Reference answer

**Sign images at build** (cosign-style): every image leaving CI carries a signature over its digest from the pipeline's key — defeats **tag mutation and registry tampering**: a pushed blob or moved tag in the registry does not carry the signature, so admission rejects it. **Build provenance attestation** (SLSA-style: repo, commit, pipeline id, inputs, build tool): the cluster can prove *what built the artifact and from what* — defeats **tampered promotion** (an image that claims to be v1.4.2 but was built from different sources or a different pipeline) and gives the incident review its ground truth. **Pin the base image by digest** (`FROM python:3.12@sha256:...`): a tag like `python:3.12` is mutable — the registry can silently move it — so digest pinning defeats the **poisoned base image** (a compromised or maliciously updated upstream layer entering every build); the digest also makes the scan meaningful (the thing scanned is the thing built). **Lockfile-pinned dependencies** (hash-pinned venv): defeats **dependency confusion** (an attacker publishing a same-named package on a public index that your resolver picks up) and the silent-upgrade supply-chain hit; hashes make the resolved set bit-for-bit reproducible. **Verify at deploy admission** (Kyverno/OPA-style policy: only signed, attested images with clean scan results): closes the loop — the runtime refuses anything that did not pass the gauntlet. Together: the artifact identity is continuous from commit to running pod, and every link is checkable.

**Grading guide:** 5 control-mechanism points each are too generous; award 3 pts per control (mechanism 2, mapped attack 1) = 15; accept equivalent framings (sigstore, in-toto).
**Common traps:** signatures described as "encrypting the image"; base pinning by tag; attestation confused with scanning.
**Lesson:** `seasons/season-04/lessons/04-11-cicd-for-mcp-services.md` §4.8 Supply-chain controls and provenance.

### Q10 — Reference answer

**(a) The defect:** `trivy image --exit-code 0` tells trivy to **exit 0 regardless of findings** — the scan job therefore *always succeeds* while HIGH/CRITICAL vulnerabilities are merely printed to the log. The gate is decorative: the pipeline's `scan` stage passes on a fully vulnerable image and `deploy-production` proceeds. A gate that cannot fail is a report, not a gate. The corrected line:

```yaml
- trivy image --severity HIGH,CRITICAL --exit-code 1 $REGISTRY/mcp:$CI_COMMIT_SHA
```

`--exit-code 1` makes any HIGH/CRITICAL finding fail the job, which (with GitLab's default stage ordering) blocks the `deploy` stage from starting — the scan *blocks*, as a gate must. (Full credit also requires the tag fix from (b) to appear in the same line — scanning `:latest` scans whatever happens to be newest, not what this pipeline built.)

**(b) The two consequences of `mcp:latest`:**

1. **Provenance/reproducibility breaks:** `latest` is a mutable reference — it points at whatever was pushed most recently, so "what is deployed?" is unanswerable from the manifest (the audit trail's evidence chain — the args-digest discipline of 04-08, the image-digest discipline of 04-09 — breaks at the artifact boundary: the deployed artifact cannot be named). Two deploys of "latest" may be different images; an incident investigation cannot pin what ran.
2. **Rollback becomes impossible:** you cannot roll back to a tag that means "whatever is newest now" — re-deploying `latest` after a bad push re-deploys the bad image. Rollback requires an *immutable* reference to the previously-good artifact.

The correct scheme: **per-commit immutable tags** — build and push `mcp:$CI_COMMIT_SHA` (and/or the registry **digest** form `mcp@sha256:…`, the fully immutable reference), deploy exactly that reference, and pin deployment manifests to digest-or-commit-tag (04-09's rule: no `:latest` in deployment manifests; third-party bases digest-pinned).

**(c) The argument for a distinct security stage:** **fail-closed separation** — a security failure must block build and deploy *as a class*. Mixed into the `test` stage, a red security test is absorbed by the same culture that absorbs "known flaky" feature tests: it gets retried, skipped, or mentally filed as noise, because unit tests fail for many reasons that are not findings. A distinct stage has its own name in the pipeline UI; its red is a *finding*, not flakiness — and it orders the economics: the cheap, high-signal security proof runs before the expensive build/scan/deploy stages spend their cost. What it must still guarantee to earn that separation: the battery is **offline and deterministic** (no network, no sleeps, no flakiness — a flaky security test trains the team to ignore the one signal that gates attacks), and it produces **one red signal per blocked attack** — each test maps to a named attack from the season (injection → the write gate; SSRF → the range denial; traversal → path containment) and fails with a message naming that attack, so the pipeline's red output reads as a security report (§4.7's thesis: a flaky feature test costs a re-run; a flaky security test costs the team's trust in the gate).

**Grading guide:** (a) 4 pts the `--exit-code 0` mechanism (always-succeed ⇒ decorative gate) + 5 pts the corrected `--exit-code 1` line (with the tag fix); (b) 4 pts provenance (unanswerable "what is deployed", broken evidence chain) + 5 pts rollback (mutable reference cannot be rolled back) + the per-commit-SHA/digest scheme; (c) 4 pts the fail-closed separation argument (the flaky-culture absorption) + 5 pts what it must guarantee (offline, deterministic, one-red-signal-per-attack).
**Common traps:** "the scan still logs findings, so it works" (logging ≠ blocking); fixing the exit code but keeping `latest`; "security tests are just tests" (the separation is the point); a security stage that sleeps or needs the network (forfeits the separation it is asking for).
**Lesson:** `seasons/season-04/lessons/04-11-cicd-for-mcp-services.md` §4.4 The scan as a gate (`--exit-code 1`); §4.6 Tagging and provenance (per-commit tags, digests); §4.7 The security battery's stage (fail-closed separation, one red signal per attack).
