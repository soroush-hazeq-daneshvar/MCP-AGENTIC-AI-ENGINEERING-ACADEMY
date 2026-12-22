# Season 04 Remediation Bank

**Scope:** All twelve chapters (04-01 through 04-12) — threat modeling, OAuth 2.1 and Protected Resource Metadata, token validation/scopes/identity propagation, TLS and edge security, prompt injection and tool poisoning, SSRF/credential exposure/confused deputy, sandboxing and access control, audit trails/rate limiting/resource management, packaging, Kubernetes deployment, CI/CD, and observability.

**Purpose:** If you scored below 80 on a chapter quiz, this file helps you identify what went wrong, re-study the specific lesson section, complete a targeted re-practice exercise, and retake the quiz after at least 24 hours. This is not a punishment — it is the standard engineering loop: identify the gap, close it, verify it is closed.

**How to use this file:**

1. Find the chapter you failed below.
2. Read the misconception patterns. Each has a one-line diagnostic question — try to answer it from memory.
3. If you cannot answer a diagnostic question confidently, you have found your gap.
4. Re-read the exact lesson section listed for that gap.
5. Complete the re-practice exercise. Do not skip it — reading alone does not close conceptual gaps.
6. Wait **at least 24 hours** from completing the exercise, then retake the quiz (see the Retest Rule at the end).
7. If you fail again, repeat the cycle for the same gap at greater depth.

**A note on versions:** every gap pattern below is pinned to the `2026-07-28` protocol revision and the Python SDK `mcp` 2.4.0. Most Season 04 failures come from importing pre-`2026-07-28` habits (initialize handshakes, `Mcp-Session-Id`, `logging/setLevel`) into answers about the current revision, or from treating community sources (OWASP) as normative for MCP behavior.

---

## Chapter 04-01 — Threat Modeling for MCP Services

**Gap 1.1 — "The threat model starts at the network."**
- *Diagnostic:* What is the first artifact a threat model produces, before any control is chosen?
- The asset inventory and trust boundaries — *which data crosses which boundary* — not a firewall rule. Controls are chosen to close specific boundary violations; without the map, controls are decoration.
- **Re-read:** `seasons/season-04/lessons/04-01-threat-modeling-for-mcp-services.md` §4 (the threat-modeling workflow).
- **Re-practice:** Draw the trust-boundary diagram for Season 03's monitoring-mcp (one page: client, server, DB, the tool-result channel). Mark every arrow where untrusted input crosses into a privileged context. Each marked arrow is a 04-05 or 04-06 attack surface.

**Gap 1.2 — "The model is part of the security boundary."**
- *Diagnostic:* Can a system prompt *guarantee* the model will not follow instructions embedded in tool output?
- No — and 04-05's thesis is why the threat model treats the model as *steerable infrastructure*, not as a control. The boundary is the action layer (scopes, gates), and the threat model must place the controls there.
- **Re-read:** 04-01 §4 (trust boundaries including the model-as-channel); cross-reference `04-05` §Why Prompt-Hardening Is Not a Control.
- **Re-practice:** Take your boundary diagram from Gap 1.1 and mark the *action* boundary separately. List which controls live there and which attacks each defeats.

---

## Chapter 04-02 — OAuth 2.1 and Protected Resource Metadata

**Gap 2.1 — "The MCP server issues the tokens."**
- *Diagnostic:* In the OAuth 2.1 flow, what is the MCP server's role?
- Resource server only. It validates tokens and publishes Protected Resource Metadata; it never issues tokens. The authorization server (discovered from the PRM) issues them.
- **Re-read:** `04-02-oauth-21-and-protected-resource-metadata.md` §The resource-server role.
- **Re-practice:** Trace the full discovery walk (lab-04-02's §8.3): 401 → PRM at the well-known path → AS metadata. Point at each step and name which party acts.

**Gap 2.2 — "PKCE is optional for public clients."**
- *Diagnostic:* What does the security-considerations page say about PKCE, and with which keyword?
- Clients **MUST** implement PKCE (per OAuth 2.1 §7.5.2) and MUST use `S256` when technically capable. Not optional; not `plain`.
- **Re-read:** 04-02 §PKCE; the authorization security considerations (verified locally).
- **Re-practice:** Write the PKCE exchange shape (verifier → challenge → the token request's `code_challenge` field) from memory; check against the lesson's figure.

**Gap 2.3 — "The trailing slash on the issuer doesn't matter."**
- *Diagnostic:* Why does the SDK's AuthSettings preserve empty URL paths?
- Issuer comparison is *exact string* comparison — a spurious trailing slash breaks it. The lab-04-02 comparison bug you (or the validator) fixed is this trap, live.
- **Re-read:** 04-02 §AuthSettings (the `url_preserve_empty_path` note).
- **Re-practice:** Two issuers, `https://auth.example.com` and `https://auth.example.com/` — write the comparison that treats them as equal *without* weakening exact-match semantics elsewhere (normalize both sides once, at the boundary).

---

## Chapter 04-03 — Token Validation, Scopes, Identity Propagation

**Gap 3.1 — "Check exp first — it's the cheap check."**
- *Diagnostic:* What does the mandated validation order require, and why?
- Signature first: claims read from an unverified token are attacker-authored text — every decision made before signature verification is made on untrusted input.
- **Re-read:** `04-03-token-validation-scopes-identity-propagation.md` §The Validation Checklist and Its Order.
- **Re-practice:** Lab-04-03 §8.2's attack 1 — the forged-far-future-exp token that the claims-first order accepts. Run it; watch the buggy verifier accept and the correct one reject.

**Gap 3.2 — "`scopes_supported` is enforced at the door."**
- *Diagnostic:* The SDK checks only one scope list — which, and who checks the other?
- `required_scopes` (the SDK door check). `scopes_supported` is the advertisement for clients; tools needing more check `get_access_token().scopes` themselves.
- **Re-read:** 04-03 §Scope Mapping and the Read-Only-First Doctrine.
- **Re-practice:** Implement the scope matrix from lab-04-03 §8.5 — read-only token vs write tool, and the ToolError that names the missing scope.

**Gap 3.3 — "A 403 means the client capability was missing."**
- *Diagnostic:* What signals a missing *client capability* vs a valid token with insufficient *scope*?
- Missing capability → JSON-RPC `-32021` (protocol layer). Insufficient scope → HTTP `403` with `WWW-Authenticate: error="insufficient_scope"` + the `scope` parameter. Different layers, different recovery paths.
- **Re-read:** 04-03 §Error Layering: 401, 403, and -32021.
- **Re-practice:** Write both failure responses (headers + body) for the notes server from memory; compare with §4.4's table.

---

## Chapter 04-04 — TLS, Edge Security, and Local Hardening

**Gap 4.1 — "The 421 means authentication failed."**
- *Diagnostic:* A freshly deployed server rejects every request with 421. What is the actual cause, and where does the reason appear?
- The Host allowlist: the default accepts only `127.0.0.1:<port>`, `localhost:<port>`, `[::1]:<port>`; the check runs *before* anything MCP-shaped (including auth). The reason is a single warning line in the *server's* log only.
- **Re-read:** `04-04-tls-edge-security-local-hardening.md` §Origin Validation and DNS Rebinding.
- **Re-practice:** Exercise 04-04 #1 — reproduce the 421, read the log line, fix it with both allowlist entries (bare AND port-wildcard).

**Gap 4.2 — "Mounting the app runs its lifespan."**
- *Diagnostic:* What breaks when `streamable_http_app()` is mounted in FastAPI, and what is the fix?
- A mounted sub-application's lifespan never runs — `session_manager.run()` is dead code; the first `/mcp` request raises RuntimeError. The host app must enter it in its own lifespan ("the line everyone forgets").
- **Re-read:** 04-04 §The ASGI Path and the Reverse Proxy.
- **Re-practice:** Exercise 04-04 #3, defect 2 — wire the host lifespan and prove the RuntimeError disappears.

**Gap 4.3 — "stdio servers should run the OAuth flow."**
- *Diagnostic:* What does the authorization spec say about STDIO transports, and why?
- They **SHOULD NOT** follow the spec — retrieve credentials from the environment instead. A pipe carries no headers, redirects, or browser prompts; the real boundary is the launching process.
- **Re-read:** 04-04 §STDIO: Environment Credentials and Hygiene.
- **Re-practice:** Write the minimal-env launcher (Exercise 04-04 #4): no secrets in argv, constructed child env, and the one-line proof that `Client(mcp)` in-process never exercises any of this.

---

## Chapter 04-05 — Prompt Injection and Tool Poisoning

**Gap 5.1 — "The poisoned tool has to be invoked for the attack to work."**
- *Diagnostic:* How does a poisoned *description* steer the agent without its tool ever being called?
- Descriptions are instructions the model reads from every `tools/list` — the directive is in the planning context of every turn; the handler is never executed. Tool *shadowing* is the cross-server variant.
- **Re-read:** `04-05-prompt-injection-and-tool-poisoning.md` §Tool Results and Descriptions as Untrusted Channels.
- **Re-practice:** Exercise 04-05 #2 — build the two-server catalog, assert the steering works with the poisoned tool's call counter at zero, then fingerprint the catalog and catch the drift (the rug pull).

**Gap 5.2 — "One-time consent covers the tool catalog."**
- *Diagnostic:* What is the rug pull, and why don't consent dialogs and package pinning cover it?
- A server can change its tool definitions *after* approval — consent covers install-time, pinning covers code, neither covers the data the code emits. Fingerprint-on-every-listing is the control.
- **Re-read:** 04-05 §Tool Poisoning as a Supply-Chain Problem.
- **Re-practice:** Implement `catalog_fingerprint()` (§9.3 of the lesson) — hash (name, description, schema) per tool, sorted; mutate one description; assert the drift is detected.

**Gap 5.3 — "We'll just tell the model to ignore tool output."**
- *Diagnostic:* Why is prompt-hardening not a control, and what is?
- It cannot be tested or guaranteed — a security requirement that cannot fail a test is a hope. The control is the action boundary: write scope + approval gate; the agent is safe even when the model *is* steered.
- **Re-read:** 04-05 §Why Prompt-Hardening Is Not a Control.
- **Re-practice:** Write the Q9 review memo (Exercise 04-05 #3) — the unsatisfiability argument and the replacement controls, each with its "deterministically prevents" sentence.

---

## Chapter 04-06 — SSRF, Credential Exposure, Confused Deputy

**Gap 6.1 — "The URL string starts with https://internal. so it's safe."**
- *Diagnostic:* Why must URL checks run on the *resolved* destination?
- A hostname that resolves into a denied range (169.254.169.254, RFC 1918, loopback) passes string-level checks; the connection opens on the address — the address is what the guard must judge. And a passing URL can redirect to a failing one.
- **Re-read:** `04-06-ssrf-credential-exposure-confused-deputy.md` §SSRF Targets and Defenses.
- **Re-practice:** Lab-04-06 §8.1-8.2 — the five-attack gauntlet against the naive guard, then the full guard. Add the metadata name to the allowlist (the experiment) and watch range denial catch what the allowlist let through.

**Gap 6.2 — "The validated set is a cache — it's fine to share it."**
- *Diagnostic:* What is the TOCTOU flaw in the module-global verdict set?
- Verdicts from *other* requests (other users, other tokens, other moments) are spent by the acting request — cross-request authorization reuse. The fix: revalidate at the moment of use, bound to the current request and token.
- **Re-read:** 04-06 §Action-Time Scope Checks and TOCTOU.
- **Re-practice:** Lab-04-06 §8.3-8.4 — user B's export on user A's stored validation, then the repair (delete the shared set; action-matched scope; approval bound to the subject).

**Gap 6.3 — "Pass the user's token through to the upstream API."**
- *Diagnostic:* What is token passthrough, and what does the spec say?
- Accepting tokens from a client *without validating they were issued to this server* and forwarding them downstream — the anti-pattern. Servers **MUST NOT** accept or transit any other tokens; on-behalf-of (exchange for new, correctly-audience'd credentials) exists instead.
- **Re-read:** 04-06 §The Confused Deputy in MCP.
- **Re-practice:** Write the on-behalf-of shape (the server exchanges its validated identity) vs the passthrough shape — one diagram, and the spec's MUST NOT quoted at the arrow that differs.

---

## Chapter 04-07 — Sandboxing and Access Control

**Gap 7.1 — "Path prefix checks are enough for filesystem tools."**
- *Diagnostic:* Why is `startswith()` a path-containment failure, and what is the correct check?
- Prefix checks match `/srv/data-evil/…` as well as `/srv/data/…`; the correct check resolves the path (canonicalizing `..`, absolute inputs, symlinks) and verifies the *real* path is inside the root (`starts_with` in Rust, `relative_to` in Python — which raises on escape). The logsearch-mcp `resolve_contained` implementation is the reference.
- **Re-read:** `04-07-sandboxing-and-access-control.md` (containment section).
- **Re-practice:** The quiz 04-07 Q-code: craft the three bypasses (prefix sibling, `..` traversal, symlink) and prove the resolved check catches all three.

**Gap 7.2 — "Container sandboxing replaces code-level controls."**
- *Diagnostic:* What does each layer (argv discipline, env allowlists, path containment, rlimits, timeouts, container) *deterministically* prevent?
- Each layer has a named failure it prevents; containers complement (isolate the blast radius) but do not replace per-request controls (a bug inside the container still executes with the container's privileges).
- **Re-read:** 04-07 (the sandbox stack).
- **Re-practice:** Fill the defense table: each layer, its failure, one sentence. The quiz's Section B is this table from memory.

---

## Chapter 04-08 — Audit Trails, Rate Limiting, Resource Management

**Gap 8.1 — "Store the raw arguments — forensics needs them."**
- *Diagnostic:* Why the args digest instead of the raw arguments?
- Tamper-evidence (recompute and prove the record matches) + correlation (join to logs/traces) *without* replicating sensitive payloads into every system that copies the trail — shippers, backups, grep history.
- **Re-read:** `04-08-audit-trails-rate-limiting-resource-management.md` §Args-digest, not raw args.
- **Re-practice:** Lab-04-08 §8.3 — build the chain, assert the raw args string appears in no record, then verify a digest by recomputation.

**Gap 8.2 — "The refill happens on each call."**
- *Diagnostic:* What are the two failure modes of call-driven refill?
- An idle legitimate client faces a nearly-empty bucket (no calls ran to trigger refill); a hammering client *refills its own bucket with every rejection*. Refill is a function of elapsed time only.
- **Re-read:** 04-08 §Token buckets: burst and sustained rate.
- **Re-practice:** Lab-04-08 §8.1-8.2 — both failure modes against the buggy bucket, then the four regression cases (burst, sustained, idle, hammer-invariance) against the fixed one, all with the injected clock.

**Gap 8.3 — "The server can update its own audit records."**
- *Diagnostic:* What is the threat model for the audit store, and what property does the design need?
- The compromised server itself — an attacker with code execution wants to erase the evidence. Append-only from the server's perspective: a forwarder with separate credentials, hash chains + external anchors. Tampering becomes *detectable* (rewrite detection needs the anchor — replay alone passes a consistent fake).
- **Re-read:** 04-08 §Append-only and immutability.
- **Re-practice:** Lab-04-08 §8.4 — the three attacks (edit, delete, full rewrite) and the anchor's role in catching the third.

---

## Chapter 04-09 — Packaging: Containers and systemd

**Gap 9.1 — "The container runs as root; the host isolates it."**
- *Diagnostic:* What do runAsNonRoot, the read-only root filesystem, and dropped capabilities each prevent?
- Each is a named control: non-root prevents privilege escalation paths inside the container; read-only fs prevents persistence (backdoors written to disk); dropped capabilities remove kernel interfaces the tool never needs.
- **Re-read:** `04-09-packaging-containers-and-systemd.md` (the container hardening section).
- **Re-practice:** Write the Dockerfile for monitoring-mcp from memory: multi-stage, non-root uid 10001, digest-pinned base, no secrets in layers. Compare with the lesson's example line by line.

**Gap 9.2 — "systemd hardening options are optional decoration."**
- *Diagnostic:* Name three systemd unit hardening directives and what each prevents.
- e.g. `NoNewPrivileges` (setuid escalation), `ProtectSystem=strict` (writes to /usr, /boot, /etc), `PrivateTmp` (shared /tmp attacks). Each is a boundary, not a style.
- **Re-read:** 04-09 (the systemd section).
- **Re-practice:** Write the unit file for the stdio-mode server with five hardening directives; one sentence per directive naming the attack class it closes.

---

## Chapter 04-10 — Kubernetes Deployment and Scaling

**Gap 10.1 — "2026-07-28 servers need sticky sessions."**
- *Diagnostic:* Why does the 2026-07-28 protocol make multi-replica deployment trivial?
- The modern protocol is stateless by construction: no `initialize` handshake, no `Mcp-Session-Id` — a request is one self-contained POST. Any worker serves any request; sticky sessions are the *legacy* leg's requirement only.
- **Re-read:** `04-10-kubernetes-deployment-and-scaling.md` (the statelessness section).
- **Re-practice:** Lab-04-10 — the round-robin demo: 10 requests across 2 replicas, both serve equally. Then note the asterisk: *per-process state* (server-minted handles) does not cross replicas — the 04-08 handle pattern must be store-backed at fleet scale.

**Gap 10.2 — "Probes are the same as health checks."**
- *Diagnostic:* What do liveness and readiness probes each control, and what should the MCP endpoint answer for each?
- Liveness controls restart (dead process); readiness controls traffic (overloaded/starting). The health endpoint answers readiness; a liveness failing on a slow tool call restarts a *healthy* server — the classic misconfiguration.
- **Re-read:** 04-10 (the probes section).
- **Re-practice:** Write both probes for the deployment manifest; one sentence on why the tool path is *not* the liveness path.

---

## Chapter 04-11 — CI/CD for MCP Services

**Gap 11.1 — "The scan report is advisory."**
- *Diagnostic:* What does `--exit-code 0` do to a scan stage?
- Converts the gate into a report: findings are logged while the deploy job proceeds — the defect. `--exit-code 1` on HIGH/CRITICAL makes findings *block*.
- **Re-read:** `04-11-cicd-for-mcp-services.md` §Image scanning: the artifact gate.
- **Re-practice:** Exercise 04-11 #1 — the gate script's two assertions (blocking exits 1 on a finding; reporting exits 0 despite it).

**Gap 11.2 — "`:latest` is fine; the registry tracks versions."**
- *Diagnostic:* What do per-commit tags buy that floating tags cannot?
- Provenance (deployed = answerable: the tag names the commit) and rollback (a re-deployable, *signed* digest — not a mutable reference). `mcp:latest` answers "what is deployed" with "whatever was pushed last."
- **Re-read:** 04-11 §Signed images and the rollback rule.
- **Re-practice:** The rollback command from memory: re-deploy the last known-good *signed digest*; then the two-sentence provenance/rollback justification as a comment.

**Gap 11.3 — "CI should call the staging AS for realistic auth tests."**
- *Diagnostic:* Why does CI sign its own tokens against a local JWKS?
- The test's subject is the *verifier's* behavior; a real AS adds network flake, credential sprawl, and tests the wrong component. Offline, hermetic, deterministic — frozen fixtures, injected clocks.
- **Re-read:** 04-11 §The fake AS and token fixtures.
- **Re-practice:** Exercise 04-11 #2 — the frozen-fixture matrix, run twice, identical runtimes, zero network.

---

## Chapter 04-12 — Observability and Operations

**Gap 12.1 — "The SDK needs OpenTelemetry code added to trace."**
- *Diagnostic:* What does an `MCPServer` instrument out of the box, and what does it cost?
- Every inbound message — a SERVER span named `method target`, `mcp.method.name`, `jsonrpc.request.id` on requests, GenAI attributes on tools/call, error status on exceptions and `is_error`. With no SDK installed, span creation is a no-op (the API half only) — almost nothing; the exporter is the switch.
- **Re-read:** `04-12-observability-and-operations.md` §What the SDK traces for free; §It costs nothing until you want it.
- **Re-practice:** Lab-04-12 §8.1 — capture the spans with the in-memory exporter; assert the names, the attributes, and the error-status behavior.

**Gap 12.2 — "Logs go to stdout — that's the convention."**
- *Diagnostic:* Why must MCP server logs go to stderr?
- In stdio mode, stdout **belongs to the protocol** — the host reads JSON-RPC frames from it. The SDK diverts flushed stdout (a safety net), but block-buffered output can corrupt the wire at exit. Stderr, always, both transports.
- **Re-read:** 04-12 §JSON logs to stderr: the SDK rule.
- **Re-practice:** Lab-04-12 §8.2 — the fixed config; assert the raw pattern string appears nowhere in the (JSON, request-scoped, 4,096-truncated) output.

**Gap 12.3 — "The audit trail and the metrics are separate systems; they don't need to agree."**
- *Diagnostic:* What does trail/telemetry divergence mean, and why is it an incident signal?
- The two records of the same events disagree: metric >> trail = a replica not writing (the compromised-server fingerprint); trail >> metric = broken metrics or forged records. The reconciliation job is the design that makes it detectable.
- **Re-read:** 04-12 §When the trail and the telemetry disagree.
- **Re-practice:** Lab-04-12 §8.4 — both divergences planted and caught; the agreement case silent.

---

## The Retest Rule

- Wait **at least 24 hours** after completing the re-practice exercise before retaking the quiz. The wait is part of the method: it distinguishes recall from recognition.
- Retake the full quiz (not just the failed questions — the gap may have neighbors).
- Failed twice on the same chapter: write a one-paragraph explanation of the concept *in your own words* before the third attempt. If you cannot write it, you have found the deeper gap — re-read the full §4 of the lesson, not just the cited section.
- Three failures: escalate to the season project's relevant chapter — build the component the gap is about. A concept you can *implement* is a concept you own.
