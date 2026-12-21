# Answer Key — Season 04 Final Examination

**Season:** 04 — Advanced MCP, Security and Production · **Total:** 100 points · **Pass:** ≥ 80
**Lessons:** `seasons/season-04/lessons/04-01-threat-modeling-for-mcp-services.md` … `04-12-observability-and-operations.md`
**Sources:** MCP Authorization spec 2026-07-28 (`spec_auth_index.mdx`, `spec_auth_discovery.mdx`, `spec_auth_security.mdx`, `spec_auth_client-reg.mdx`), MCP core spec 2026-07-28 (`basic__transports__streamable-http.mdx`, `deprecated.mdx`), Python SDK docs (`py_run_authorization.md`, `py_run_deploy.md`, `py_run_opentelemetry.md`, `py/docs_handlers_logging.md`, `py/docs_run_asgi.md`), SDK pin `mcp` 2.4.0 (verified 2026-12-21).
**Weight check:** A 20 × 1 = 20 · B 8 × 2.5 = 20 · C 2 × 10 = 20 · D 30 · E 10 = **100**.

---

## Section A — Conceptual Knowledge (20 × 1 pt)

Correct answers: **A1 B · A2 C · A3 C · A4 B · A5 D · A6 D · A7 C · A8 A · A9 B · A10 C · A11 B · A12 C · A13 C · A14 C · A15 D · A16 D · A17 D · A18 B · A19 A · A20 D**

### A1 — Correct: B (04-01)

**Why:** A threat model starts by drawing the trust boundaries — client, host, server, AS, upstream APIs, and the tool-result channels that cross them — and asking, from each attacker position, what is reachable. Controls chosen afterwards each map to a named threat; controls chosen first (A, C, D) have nothing to prove against.
**Lesson:** `04-01-threat-modeling-for-mcp-services.md` §4.1 Boundaries before controls.

### A2 — Correct: C (04-02)

**Why:** "MCP servers **MUST** implement OAuth 2.0 Protected Resource Metadata ([RFC9728])" and clients MUST use it for AS discovery. The mechanisms: the `WWW-Authenticate` `resource_metadata` pointer on 401s and/or the well-known URIs.
**Lesson:** `04-02-oauth-21-and-protected-resource-metadata.md` §4.1 The numbered requirements.

### A3 — Correct: C (04-02)

**Why:** Servers "SHOULD include a `scope` parameter in the `WWW-Authenticate` header … following the principle of least privilege," the header carries the `resource_metadata` URL (RFC 9728 §5.1), and "Clients **MUST** treat the scopes provided in the challenge as authoritative for the current request."
**Lesson:** `04-02-oauth-21-and-protected-resource-metadata.md` §4.2 Scope challenges.

### A4 — Correct: B (04-03)

**Why:** The token's header and payload are input the attacker authors until the signature is verified against a key *you* chose with an algorithm *you* pinned. Decisions made on unverified claims (trusting `exp`, scopes, or `iss`) are attacker-authored decisions, and letting the token's own header pick the algorithm (`alg` confusion) hands the attacker the verification scheme too. A is false (asymmetric verification is the expensive step), C invents an RFC rule, D is the classic "fail fast" trap — fast failure on forged data.
**Lesson:** `04-03-token-validation-scopes-identity-propagation.md` §4.1 Signature before claims, algorithm pinned.

### A5 — Correct: D (04-03)

**Why:** "Authorization is an HTTP concern. `stdio` and the in-memory test client never see it." A pipe has no `Authorization` header, the verifier is never consulted, and `get_access_token()` returns `None` outside an authenticated HTTP request — "a `stdio` server's security boundary is the process that launched it."
**Lesson:** `04-03-token-validation-scopes-identity-propagation.md` §4.4 Where identity exists: HTTP only.

### A6 — Correct: D (04-04)

**Why:** `streamable_http_app()` arms DNS-rebinding protection with a localhost-only Host allowlist by default; "deployed behind a real hostname, that same default rejects **every request** until you say otherwise," with `421 Misdirected Request` and the reason only in the server's log. The fix is `transport_security=` with the served hostnames.
**Lesson:** `04-04-tls-sessions-edge-security.md` §4.2 The Host allowlist: the 421 failure mode.

### A7 — Correct: C (04-05)

**Why:** Tool results and tool/resource descriptions are untrusted channels — content fetched from tickets, logs, or web pages can carry instructions that hijack the model's reasoning (indirect prompt injection). The defense is structural: the host treats that content as data, and privileged actions require scope plus approval no matter what the text claims. A, B, D are protocol-level fields the client itself authored.
**Lesson:** `04-05-prompt-injection-and-tool-poisoning.md` §4.1 The untrusted channel.

### A8 — Correct: A (04-06)

**Why:** The SSRF discipline: allowlist the destinations, deny private/link-local ranges (the metadata-service and internal-network targets), and never follow redirects (an allowed URL can redirect to a denied one). B alone misses new internal ranges; C alone misses unallowlisted public hosts and redirect escapes; D defends the wrong asset.
**Lesson:** `04-06-ssrf-credential-exposure-confused-deputy.md` §4.1 SSRF controls.

### A9 — Correct: B (04-06)

**Why:** "The access token used at the upstream API is a separate token, issued by the upstream authorization server. The MCP server **MUST NOT** pass through the token it received from the MCP client" — tokens are audience-bound, and forwarding the inbound token both leaks it upstream and mis-attributes the caller.
**Lesson:** `04-06-ssrf-credential-exposure-confused-deputy.md` §4.3 Token passthrough is forbidden.

### A10 — Correct: C (04-07)

**Why:** Argv-only execution: a list with `shell=False` makes the user-supplied string a single *argument* — it can never become shell syntax. A and B keep the shell and its metacharacter parsing (quoting helpers are famously bypassable); D's denylist does not cover `;`, backticks, `$(...)`, newlines, or encoded forms.
**Lesson:** `04-07-sandboxing-and-access-control.md` §4.4 Argv-only execution.

### A11 — Correct: B (04-07)

**Why:** The reference implementation resolves the joined path (`..`, absolute inputs, symlink targets folded in) and then verifies containment with `relative_to(root)` — the `ValueError` is the escape signal. A is the prefix bug (`/srv/data-evil`, lexically-joined `../`), C misses absolute paths and symlinks, D checks after the open.
**Lesson:** `04-07-sandboxing-and-access-control.md` §4.2 Path containment.

### A12 — Correct: C (04-08)

**Why:** The audit schema: request id, verified identity, method/tool, **args digest**, outcome, duration. A and B store exactly what must not be retained (raw payloads, credentials); D is deployment telemetry, not per-request attribution.
**Lesson:** `04-08-audit-trails-rate-limiting-resource-management.md` §4.1 The audit record.

### A13 — Correct: C (04-08)

**Why:** Rate limiting is transport-level resource protection: HTTP 429 with `Retry-Before`/`Retry-After` before JSON-RPC runs. A misreports a refusal as a failed operation (the model retries into the limit); B conflates quota with the spec's *scope* semantics (`insufficient_scope` on 403); D invents a fault.
**Lesson:** `04-08-audit-trails-rate-limiting-resource-management.md` §4.6 429 semantics.

### A14 — Correct: C (04-09)

**Why:** `ARG` values persist in the image configuration and history; each `RUN` is an immutable layer, so a file deleted later leaves the earlier layer intact — `docker history` or layer export recovers it. Secrets arrive at runtime (mounted files, injected env, Secret store), never as build args.
**Lesson:** `04-09-packaging-containers-and-systemd.md` §4.2 Secrets never live in layers.

### A15 — Correct: D (04-10)

**Why:** On 2026-07-28 a request is "one self-contained POST: no `initialize` handshake before it, no `Mcp-Session-Id` on the response, nothing for a second request to come back *to*" — any replica serves any request; the load balancer needs nothing. A/B/C describe the legacy leg.
**Lesson:** `04-10-kubernetes-deployment-and-scaling.md` §4.1 The statelessness payoff.

### A16 — Correct: D (04-10)

**Why:** The fix has two halves: the same `RequestStateSecurity(keys=[...])` secret on every instance (the default key is per-process `os.urandom(32)`) **and** the same server name — the sealed token carries the server's `name` as an audience claim, checked strictly on the way in. Keys without the shared name still fail cross-instance retries.
**Lesson:** `04-10-kubernetes-deployment-and-scaling.md` §4.3 `requestState` across replicas.

### A17 — Correct: D (04-11)

**Why:** The in-memory `Client(mcp)` "connects straight to the server object and skips the HTTP layer, authorization included" — `get_access_token()` is always `None` there, so authorization tests run at the HTTP layer with fixed tokens (local JWKS fixtures) or test the scope check directly. A, B, C are all things it *does* exercise.
**Lesson:** `04-11-cicd-for-mcp-services.md` §4.2 The in-process client in CI.

### A18 — Correct: B (04-11)

**Why:** Rollback re-deploys the previous immutable, signed, already-scanned tag — minutes, zero new inputs. A builds a new artifact under incident pressure; C floats to whatever `latest` currently is (undefined); D treats the symptom.
**Lesson:** `04-11-cicd-for-mcp-services.md` §4.6 Signed images and the rollback rule.

### A19 — Correct: A (04-12)

**Why:** "Every inbound message becomes a `SERVER` span," named for method and target, carrying `mcp.method.name` and `mcp.protocol.version` — emitted by plain `MCPServer(...)` with no instrumentation code, and "with no SDK and no exporter installed, creating a span is a no-op." B, C, D contradict the docs on scope, failure-only tracing, and opt-in.
**Lesson:** `04-12-observability-and-operations.md` §4.2 What the SDK traces for free.

### A20 — Correct: D (04-12)

**Why:** "Standard error is yours" — stdout belongs to the protocol on stdio servers, the SDK's handler points at stderr, and an unflushed `print()` can "drain … at exit, straight onto the protocol stream." A over-trusts the diversion; C is the deprecated capability; B bypasses container log shipping.
**Lesson:** `04-12-observability-and-operations.md` §4.1 JSON logs to stderr.

---

## Section B — Technical Depth (8 × 2.5 pts)

### B1 — Discovery flow, step by step

**Model answer:** (1) The client sends an MCP request without a token. (2) The server answers `401 Unauthorized` with a `WWW-Authenticate: Bearer` header carrying the `resource_metadata` URL (RFC 9728 §5.1) — and SHOULD a `scope` parameter. (3) The client GETs the Protected Resource Metadata document (from the header's URL; if no pointer, it falls back to probing the well-known URIs in order: `/.well-known/oauth-protected-resource/<mcp-path>` first, then `/.well-known/oauth-protected-resource` at the root). The document contains `resource` and `authorization_servers` (at least one). (4) For each AS, the client discovers AS metadata, trying the RFC 8414/OIDC endpoints in priority order: for issuers with path components, `.well-known/oauth-authorization-server/<path>` → `.well-known/openid-configuration/<path>` → `<path>/.well-known/openid-configuration`; without paths, `.well-known/oauth-authorization-server` → `.well-known/openid-configuration`; the fetched document's `issuer` must match the issuer used to build the URL, or it is rejected. (5) Client registration: the current path is a Client ID Metadata Document (publish a metadata document at an HTTPS URL; that URL *is* the client ID — stateless); DCR (`POST /register`, RFC 7591) is deprecated but kept for legacy interop; pre-registration is the third mechanism. (6) The client generates PKCE (S256), records the expected issuer, and opens the browser with the authorization request including `code_challenge` and the RFC 8707 `resource` parameter (the MCP server's canonical URI), applying the scope-selection priority (challenge scope first, else `scopes_supported`). (7) The AS redirects back with the code (SHOULD include `iss` per RFC 9207 — validated against the recorded issuer). (8) The client redeems the code at the token endpoint with `code_verifier` and the same `resource`. (9) The client retries the MCP request with `Authorization: Bearer <token>`; the server (a resource server) validates signature, issuer, audience, scopes, and expiry.
**Grading:** 0.5 per step-ish; full credit for the 401 → PRM → AS metadata (with one probe order) → registration (Client ID Metadata Documents current) → PKCE + resource → token → retry chain.
**Lesson:** `04-02-oauth-21-and-protected-resource-metadata.md` §4.3 The complete flow.

### B2 — Signature before claims, algorithm pinned

**Model answer:** Until the signature is verified, the header and payload are bytes an attacker wrote — every claim in them (`exp`, `iss`, `aud`, scopes) is a statement the attacker authors. Checking `exp` (or worse, trusting scopes) first means making authorization decisions on forged data: the classic failure validates expiry on an unsigned token, accepts it as "valid, just expired," or branches on attacker-chosen claims that then never get verified. The signature check — with the algorithm pinned to the verifier's allowlist (e.g., `RS256` only) and the key chosen by *your* key set — is what converts the token from attacker text to issuer statements. Pinning matters because otherwise the token's own `alg` header selects the verification scheme: the attacker sets `alg: none` (no signature to check) or switches `RS256` → `HS256` and signs with the *public* RSA key (published in the JWKS) as an HMAC secret — the verifier then validates an attacker-forged token. Order and pinning together: verify signature (pinned alg, issuer's key) → then and only then read claims (aud, iss, exp, scopes).
**Grading:** 1 pt unverified-claims-are-attacker-input (with an exp example); 1 pt alg confusion/none attack named; 0.5 the correct order.
**Lesson:** `04-03-token-validation-scopes-identity-propagation.md` §4.1.

### B3 — The statelessness scaling argument

**Model answer:** The 2026-07-28 revision removed protocol-level sessions and the GET stream: a modern exchange is one self-contained POST carrying the request metadata headers (`MCP-Protocol-Version`, `Mcp-Method`, `Mcp-Name`), answered with a single JSON object or a request-scoped SSE stream — "no `initialize` handshake before it, no `Mcp-Session-Id` on the response, nothing for a second request to come back *to*." Consequence: any replica serves any request — the load balancer needs no affinity, HPA-added replicas are useful from their first request (no session cache to warm), and rolling updates need no session drain. Two exceptions keep state: (1) **multi-round-trip `requestState`** — the client holds an opaque sealed token between rounds; the default key is per-process `os.urandom(32)`, so the fix is shared `RequestStateSecurity(keys=[...])` plus the same server name (audience claim) on every instance; (2) **`subscriptions/listen` streams** — each long-lived response is pinned to one replica for its life; cross-replica fan-out requires a shared `SubscriptionBus` (the SDK ships only the in-process implementation; the two-method Protocol over your own pub/sub is yours to write), and streams are not resumable — clients re-listen after a replica loss.
**Grading:** 1 pt what was removed (sessions/GET stream, one POST); 0.5 any-replica consequence; 1 pt the two exceptions with fixes (0.5 each).
**Lesson:** `04-10-kubernetes-deployment-and-scaling.md` §4.1, §4.3; `04-04-tls-sessions-edge-security.md` §4.3.

### B4 — Scope-in-challenge semantics

**Model answer:** The challenged scope set "MAY match `scopes_supported`, be a subset or superset of it, or an alternative collection that is neither" — clients **MUST NOT** assume any set relationship, and **MUST** treat the challenge's scopes as authoritative *for the current request*. Rationale: `scopes_supported` is a static, minimal-set advertisement; the challenge is computed for the operation at hand (its required scopes "may be determined dynamically based on the specific request arguments and context"). On `insufficient_scope` (403), the client SHOULD step up: compute the **union** of previously requested scopes and the challenged ones — the union preserves permissions other operations need — then re-authorize and retry "no more than a few times," with retry limits and per-resource/operation tracking. Servers SHOULD emit **all** scopes required for the operation in one challenge: incremental dripping (one missing scope per retry) forces multiple authorization round-trips and degrades the user experience. Initial selection priority: challenge scope first; if absent, all of `scopes_supported` (omitting `scope` if undefined).
**Grading:** 1 pt no-subset/superset assumption + authoritative-for-request; 1 pt step-up union + bounded retries; 0.5 single-challenge-all-scopes rule.
**Lesson:** `04-02-oauth-21-and-protected-resource-metadata.md` §4.2; `04-03-...` §4.2.

### B5 — Confused-deputy defense

**Model answer:** The deputy: an MCP server holding powerful upstream credentials (a service account over the ticketing API, the database). Attackers reach it through untrusted input — requests, and tool results that try to steer it. If the server acts on input using *its own* authority without validating the *caller's* authority, it becomes a confused deputy: the attacker's instructions execute with the server's powers. The defense stack: (1) **audience binding** — every inbound token must have been issued for *this* server (RFC 8707 `resource` binding; the server "MUST only accept tokens that are valid for use with their own resources"), so a token minted for another service cannot ride in; (2) **no token passthrough** — the upstream call uses a separate token from the upstream's AS, so the inbound token never leaks and upstream actions are attributed to the server, not the user; (3) **action-time scope checks** — the handler reads the current request's verified token (`get_access_token()`) and checks the required scope immediately before the privileged effect, never a cached or shared decision made at entry (C2's bug); (4) for servers acting as OAuth proxies with static client IDs, per-client user consent before forwarding. Together: every privileged action is attributable to a verified principal whose own scopes covered it, at the moment it happened.
**Grading:** 0.5 the deputy definition; 1 pt audience binding + passthrough prohibition; 1 pt the action-time check as the piece that closes it (entry-time checks are the hole).
**Lesson:** `04-06-ssrf-credential-exposure-confused-deputy.md` §4.2; `spec_auth_security.mdx` (confused deputy, token privilege restriction).

### B6 — DCR deprecation + migration

**Model answer:** Dynamic Client Registration (RFC 7591: `POST /register` on the AS to obtain a client ID and secret at runtime) is **deprecated in the 2026-07-28 revision** (deprecation registry, PR #2858) and retained only for backwards compatibility with ASes that do not support the replacement. The current path is **Client ID Metadata Documents** (draft-ietf-oauth-client-id-metadata-document-00): the client publishes a JSON metadata document (redirect URIs, client name, token endpoint auth method, grant types) at an HTTPS URL it controls, and *that URL is the client ID* — a stateless identifier requiring no registration endpoint, no shared secret issuance, and no server-side state. ASes and clients SHOULD support it; ASes validate the document (fetching it carries SSRF considerations they must handle; localhost redirect URIs carry impersonation risks they must warn about). Teaching posture: teach Client ID Metadata Documents as the current registration path; teach DCR as legacy interop — what to recognize in older deployments, and what the AS-side requirements were (per-client consent for proxy servers using dynamic registration, per the security considerations).
**Grading:** 1 pt deprecated-2026-07-28 + registry; 1 pt the mechanism (URL-is-client-ID, stateless, no secrets); 0.5 legacy posture.
**Lesson:** `04-02-oauth-21-and-protected-resource-metadata.md` §4.4 Client registration: current and legacy.

### B7 — Provenance marking

**Model answer:** In the runtime sense: every piece of untrusted content — tool results, resource reads, tool descriptions from third-party servers — is marked with its origin (which server/tool produced it, fetched when, from what upstream source), and the marks change how downstream consumers treat it: a host that knows a block of text came from an untrusted tool result renders it as data, strips or demotes any instruction-like content, and never lets it satisfy a privileged gate (scope + approval still required). It is defense in depth for indirect prompt injection: even if injection slips past content filters, the consumer's handling is origin-aware. In the artifact sense (the CI/CD analogue): provenance for what the system *runs* — images signed at build, attestations recording repo/commit/pipeline inputs, base images pinned by digest — so the deployment can prove which pipeline built what runs, and a tampered or substituted artifact is refused at admission. Both apply the same principle: attach verifiable origin to everything that crosses a trust boundary, and make handling conditional on that origin.
**Grading:** 1 pt the runtime mechanism (mark origin of tool results; origin-conditional handling); 1 pt linkage to injection defense; 0.5 the artifact analogue.
**Lesson:** `04-05-prompt-injection-and-tool-poisoning.md` §4.4 Provenance marking; `04-11-cicd-for-mcp-services.md` §4.8.

### B8 — The audit-args-digest trade-off

**Model answer:** The digest (hash of the canonicalized arguments) preserves the two properties that make the trail useful: **tamper-evidence** — recompute the digest from a captured request and the record proves (or disproves) that the recorded action matches the payload actually sent — and **correlation** — records join to logs, traces, and metrics by request id with the payload fingerprint attached. What it costs: **reconstruction** — you cannot read back what the arguments *were*, only verify them against something you still hold. That is deliberate: raw arguments carry secrets and PII (tokens pasted in incident text, paths, personal data), and anything retained is retained everywhere the log goes — shippers, backups, dashboards, grep history. When raw arguments are genuinely needed (e.g., regulated incident forensics where the payload itself is evidence), the store that holds them must then upgrade: sealed/restricted access separate from the audit readers, encryption at rest with separate key custody, and the same append-only/immutability guarantees — a raw-args store becomes a *higher-assurance* tier, not a convenience. The trade: forensic completeness vs. the blast radius of a log leak; the default errs on the side of not retaining secrets at all.
**Grading:** 1 pt what the digest preserves; 0.5 what it costs; 1 pt the raw-args exception with its store requirements.
**Lesson:** `04-08-audit-trails-rate-limiting-resource-management.md` §4.2.

---

## Section C — Code Comprehension (2 × 10 pts)

### C1 — Token validation

**(a) The bug (4 pts):** `algorithms=[header["alg"]]` — the **verification algorithm is chosen by the token's own header**, i.e., by the attacker. The violated discipline: the verifier must pin the algorithm(s) it accepts (and thereby the key type and verification scheme); trust decisions may never be parameterized by unverified input. (Note the audience and issuer checks are present, and the `exp` check happens after `jwt.decode` — the signature *is* verified before claims are read; the sole defect is the unpinned algorithm.)

**(b) The attack (4 pts):** Algorithm confusion (RS256 → HS256). The server's verification keys are RSA **public** keys, published in the JWKS. The attacker: (1) reads a public key from the JWKS (or reuses a captured one with a known `kid`); (2) forges a token whose header says `{"alg": "HS256", "kid": "<that kid>"}` and whose claims grant any scopes and expiry they like; (3) signs it with HMAC-SHA256 using the RSA public key's bytes as the HMAC secret; (4) presents it. The verifier fetches the key by `kid`, sees `alg: HS256` from the header, and verifies the HMAC with the public-key bytes — which the attacker also used — so the signature **validates**. The attacker is now any identity with any scopes. (`alg: none` is the sibling attack where a library permits it.)

**(c) The fix (2 pts):**

```python
    claims = jwt.decode(
        raw_token,
        key=key,
        algorithms=["RS256"],          # pinned; never header["alg"]
        audience=EXPECTED_AUDIENCE,
        issuer=EXPECTED_ISSUER,
    )
```

Adjacent hardening: reject unknown `kid`s explicitly (fail closed on key lookup), keep the JWKS fetch behind the egress allowlist with caching and a rotation-safe TTL, and treat library exceptions (signature, audience, issuer) as `return None` — never as exceptions that leak which check failed to the caller.

**Lesson:** `04-03-token-validation-scopes-identity-propagation.md` §4.1 Signature before claims, algorithm pinned.

### C2 — Scope-gated write tool

**(a) The bug (4 pts):** The authorization decision is stored as **instance state on a shared object** (`self.authorized`), not in the request-scoped context. It is a **check-then-act (TOCTOU) flaw across an `await`**: the decision is written at the entry point by one request's middleware, then *read* by whichever request's `acknowledge()` happens to be executing after its `await self.store.fetch(...)` — the flag is global, so the check and the action can belong to different requests. Any interleaving between the write (`check_scope`) and the read (`acknowledge`) can pair the wrong decision with the wrong action.

**(b) The interleaving (4 pts):** Request A arrives with a token bearing `incidents:write`; request B arrives with only `incidents:read` (e.g., an attacker using a read-scoped token, or the confused-deputy shape of a shared connection). Sequence: A's middleware calls `check_scope(token_A)` → `self.authorized = True`. A's `acknowledge()` starts and suspends at `await self.store.fetch(...)`. B's middleware calls `check_scope(token_B)` → sets `self.authorized = False`… for the *dangerous* ordering, B enters **after** A's check but the key is which request reads the flag last: B's `acknowledge(incident)` runs `await self.store.fetch(incident)` and suspends; A's middleware already set `authorized = True`; A's own fetch completes and A finishes; then B resumes — `self.authorized` is still `True` (A's decision; B's `check_scope` either ran before A's, setting `False`, or B arrived between A's check and A's read). The clean exploit: B calls `acknowledge` first (its `check_scope` sets `False`), suspends at the fetch; A's request then runs `check_scope` → `True`; B resumes from its `await` and passes `if not self.authorized` — **B's read-scoped token performs the write**. This is the confused deputy/TOCTOU across an await: the write executed under a decision minted from another request's token.

**(c) The fix (2 pts):** Delete the shared flag. The tool reads the **current request's** token from the request-scoped context — `token = get_access_token()` — and checks `"incidents:write" in token.scopes` **immediately before the mutation** (action time), or the verified token/scopes are passed *per call* into `acknowledge()`. The decision and the privileged effect must be adjacent in the same request's context; nothing shared, nothing cached across an await.

```python
    async def acknowledge(self, incident_id: str) -> str:
        token = get_access_token()               # request-scoped, never shared
        if token is None or "incidents:write" not in token.scopes:
            raise ToolError("insufficient scope: incidents:write")
        incident = await self.store.fetch(incident_id)
        return await self.store.acknowledge(incident_id)
```

**Lesson:** `04-03-token-validation-scopes-identity-propagation.md` §4.3 Action-time checks; `04-06-ssrf-credential-exposure-confused-deputy.md` §4.2.

---

## Section D — Take-Home Practical (30 pts)

### Reference solution outline

**Tool + gate (10).** `silence_alert(alert_id, duration_minutes, reason)` registered with the project's tool conventions. Scope model: `alerts:read` in `required_scopes` (the baseline), `alerts:write` advertised in `scopes_supported` — so the SDK accepts a read token and the *tool* enforces the write scope, exactly the documented optional-scope pattern. Action-time check (C2's lesson): inside the handler, `token = get_access_token()`; `None` or missing `alerts:write` → `raise ToolError` / the project's refusal result, with the 403+`insufficient_scope`-shaped challenge at the HTTP layer per the project's middleware. Approval gate: the project's approval mechanism (recorded human/policy approval for the `(alert_id, duration)` pair) consulted immediately before the effect; no approval → refusal that names the required approval. The mutation then runs, and the audit record is written *before* the effect commits (04-08 ordering).

**Security battery (8).** Three tests at the HTTP layer (a test client with real `Authorization` headers, per A17 — the in-process client skips auth): (1) no token → **401** with `WWW-Authenticate` carrying `resource_metadata` (and the bearer error); (2) token signed by the fixture JWKS with only `alerts:read` → **403** with `error="insufficient_scope"` and `scope="alerts:write"` in the challenge; (3) `alerts:write` token without approval → the approval-required refusal, no state change (assert the store's silence-set is untouched). Each test asserts *precisely* (status, challenge fields, state unchanged), runs offline against the fixture keys, and is deterministic (frozen `exp`).

**Audit assertion (6).** A test calling the happy path (write scope + approval) captures the audit sink and asserts: exactly one record; fields present — request id, verified identity (subject/client_id from the token), method/tool `silence_alert`, **args digest** (recomputed from the sent arguments and compared — proving it is a digest of the actual payload, and that the raw args string does **not** appear anywhere in the record), status, duration ≥ 0.

**Rate-limit regression (4).** Using the governor with an injected clock: fill the bucket with N allowed calls (clock fixed at t0), assert call N+1 is rejected with 429; advance the injected clock past one refill interval, assert exactly ⌊refill⌋ further calls pass; assert `Retry-After` present. No sleeps — time is an input.

**Code quality (2).** Follows the project's module layout and patterns; no new hard dependencies (fixtures + existing test stack); README section documenting the tool's scope requirement, gate, audit record, and wire-level refusals.

### Point-split checklist

| Component | Points | Signal of full credit |
|---|---|---|
| Tool + action-time scope check + approval gate | 10 | scope read from `get_access_token()` inside the handler (4) · approval consulted before the effect (3) · refusal shapes correct (2) · audit written before commit (1) |
| Security battery | 8 | 401 + challenge (2) · 403 + `insufficient_scope` + `scope="alerts:write"` (3) · no-approval refusal with state unchanged (2) · offline + deterministic (1) |
| Audit assertion | 6 | record exists with all fields (2) · digest proven (recomputed match) (2) · raw args proven absent (2) |
| Rate-limit regression | 4 | injected clock (1) · exact boundary assertions at capacity/refill (2) · 429 + Retry-After (1) |
| Code quality | 2 | conventions (1) · README (1) |

**Lesson:** `04-07-…` §4.2; `04-08-…` §4.1–§4.4; `04-11-…` §4.3, §4.4.

---

## Section E — Architecture and Design (10 pts)

### Model answer — db-admin-mcp hardening plan (control → threat)

**Trust boundaries (1 pt for naming them):** engineer/user ↔ AS; client (agent or CLI) ↔ db-admin-mcp (HTTP, MCP endpoint); db-admin-mcp ↔ production databases (upstream); tool results ↔ model (the untrusted content channel). Assets: production data, database write capability, engineer credentials, the audit trail. The attacker positions: a stolen engineer token, a compromised client host, an injected tool result steering the model, a compromised server process, an insider deleting evidence.

**Authentication & authorization (3 pts):** The server is an OAuth 2.1 **resource server**; the AS is the organization's existing IdP (Keycloak/Entra-class), never embedded (`auth_server_provider=` is legacy). It MUST publish RFC 9728 Protected Resource Metadata (`/.well-known/oauth-protected-resource/...`) and challenge unauthenticated calls with 401 + `resource_metadata` → defeats anonymous access and gives standard clients automatic discovery. Token validation: **pinned RS256, signature before claims**, `iss`/`aud` verified, and **audience binding** via RFC 8707 (tokens issued for *this* server's canonical URI) → defeats token replay from other services (the audience-confusion attack) and algorithm-confusion forgeries. Scopes: `db:read` baseline; `db:write` as a separate scope obtained by **step-up** (403 + `insufficient_scope` challenge carrying the needed scope) → least privilege by default; write calls additionally pass an **approval gate** (per the read-only-first doctrine) → defeats the hijacked-model/stolen-token write, because scope alone never suffices for mutation. Identity propagation: the verified subject lands in every audit record and log line; the upstream DB credential is a **separate** server credential — **no token passthrough** → defeats upstream mis-attribution and inbound-token leakage.

**Sandboxing & least privilege (2 pts):** A dedicated OS user/container identity whose permissions *are* the tool capability — read-only key material, DB credentials scoped to the diagnostic role, no shell, dropped capabilities, read-only rootfs with one writable state path, rlimits (NOFILE/CPU/AS/FSIZE) per handler → an RCE in a tool body lands in an account that cannot reach anything else (defeats lateral movement from a compromised tool). argv-only helper execution and path containment (resolve + relative_to) for any file-touching tool → defeats command injection and traversal. Network: default-deny egress with allows only to the AS/JWKS, the databases, and DNS → defeats SSRF/exfiltration from injected content and post-compromise beaconing.

**Deployment topology (2 pts):** Kubernetes (or systemd units with equivalent hardening on VMs): non-root multi-stage image, digest-pinned base, secrets via Secret → env at runtime (never in layers → defeats registry/layer leakage); probes — liveness on an unauthenticated custom health route, readiness POSTing the MCP endpoint (401 counts as serving → proves the full path incl. auth middleware); requests/limits derived with the per-tenant governors so 429s fire before OOMKills; 2026-07-28 statelessness means any replica serves any request — HPA on saturation metrics (in-flight, queue depth) not CPU; if multi-round-trip approval flows exist, shared `RequestStateSecurity` keys + one server name; NetworkPolicies as above.

**Observability (2 pts):** JSON logs to **stderr** with request-scoped fields (request id, method/tool, identity, outcome, duration) correlated by the W3C trace context the SDK propagates; the SDK's per-message SERVER spans lit up via an OTel exporter — per-method latency, tool durations, auth-failure counter by reason, 429 rate, in-flight gauge in Prometheus; **audit trail** (id, identity, method, args digest, status, duration) written pre-commit to an append-only store the server cannot rewrite (hash-chained, forwarded by a separate writer) → the trail survives server compromise (defeats evidence tampering); security monitoring: auth-failure-rate deviations, scope-denial spikes on `db:write` (privilege probing), injection counters, audit↔metrics reconciliation (divergence = incident); every alert maps to a runbook entry with a diagnosis ladder; rollback = re-deploy the previous signed image tag.

**Grading:** 1 pt boundaries; 3 pts authz (RS-only if "OAuth" is asserted without the resource-server shape, audience binding, or step-up); 2 pts sandboxing with per-control threats; 2 pts topology (probes/statelessness/limits must appear); 2 pts observability (audit immutability + security signals must appear). Unjustified controls earn half credit at most.
**Lesson:** spans `04-01`–`04-12`; anchors in `04-03` §4.1, `04-06` §4.2–§4.3, `04-07` §4.1, `04-08` §4.3, `04-10` §4.4–§4.7, `04-12` §4.6.
