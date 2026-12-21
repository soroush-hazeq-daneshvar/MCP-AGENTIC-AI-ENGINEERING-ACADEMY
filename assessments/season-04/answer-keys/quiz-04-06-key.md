# Answer Key — Quiz 04-06

**Chapter:** 04-06 SSRF, Credential Exposure, and the Confused Deputy · **Total:** 100 points · **Pass:** ≥ 80
**Lesson:** `seasons/season-04/lessons/04-06-ssrf-credential-exposure-confused-deputy.md`

---

## Section A — Multiple Choice (5 points each)

### Q1 — Correct: B

**Why:** From a server's network position, the high-value targets are the ones *not* reachable from outside: the cloud metadata service on the link-local address (`169.254.169.254`) — which hands out instance credentials — internal admin panels with no public exposure, and services bound to localhost (databases, dashboards, health endpoints). SSRF's entire value to an attacker is precisely this reach asymmetry. **Trap:** A lists infrastructure the attacker can already reach directly, which makes the forgery pointless; C arbitrarily excludes internal panels; D denies the asymmetry that defines the attack. **Lesson:** §SSRF Targets and Defenses.

### Q2 — Correct: C

**Why:** The chapter's defense set: **destination allowlists** (only pre-approved scheme/host/path combinations), **denial of private/link-local ranges** (blocks metadata services and internal nets even when an allowlist entry is spoofed or a DNS name resolves inward), **no redirect-following** (a redirect from an allowed-looking URL to `169.254.169.254` otherwise defeats the allowlist), and **response size caps** (bounded reads so a hostile endpoint cannot exhaust memory or flood the model context). **Trap:** A and B are adjacent security controls (WAF, transport security, encoding) that do not decide *where* a server-side request may go; D addresses availability, not destination. **Lesson:** §SSRF Targets and Defenses.

### Q3 — Correct: A

**Why:** The authorization security considerations say ASs fetching metadata documents **SHOULD** consider SSRF risks, and the reason the note exists at all: with Client ID Metadata Documents, the AS fetches a **client-supplied** HTTPS URL — the document at the client's `client_id` — so the AS performs an outbound request driven by a party it does not yet trust. That fetch is SSRF-shaped and must be hardened like any other untrusted-party-driven fetch. **Trap:** B denies server-side fetches that the flow explicitly performs; C and D hand the fetch to the wrong parties (clients fetch AS metadata; resource servers do not proxy token requests). **Lesson:** §SSRF Targets and Defenses; spec Authorization Security Considerations (CIMD SSRF note).

### Q4 — Correct: C

**Why:** The chapter walks four distinct runtime paths — **environment variables** (what the host passes, what subprocesses inherit, what crash dumps capture), **logs** (request logging that captures the `Authorization` header), **error messages** (stack traces and tool errors echoing inputs or token-bearing URLs), and **tool outputs** (secrets fetched from internal services, then returned into the model's context) — plus the stored/cached tokens the spec's token-theft section covers. Each path needs its own control; they are not variants of one another. **Trap:** A collapses the model into "env with extra steps"; B treats TLS as covering disk and process state; D limits exposure to a source-control mistake. **Lesson:** §Credential Exposure Paths.

### Q5 — Correct: B

**Why:** The confused-deputy definition needs both halves: the component holds **privileges the attacker lacks** (upstream credentials, network position, the ability to act) **and** acts on **attacker-influenced input**. In MCP the model's output is that input — tool results and other untrusted channels steer it — so a privileged server executing model-chosen actions is a deputy that can be confused. Running as root (A) is neither necessary nor sufficient; C and D confuse incidental properties with the structural one. **Trap:** A is the classic intuitive-but-wrong answer: an unprivileged process holding one API key is just as much a deputy if its inputs are steerable. **Lesson:** §The Confused Deputy in MCP.

### Q6 — Correct: D

**Why:** Privileged actions are checked **at the moment of action**, per operation, against the current request's token — in handler code (`get_access_token().scopes`), not at connection time and not on the client. A verdict computed earlier, in a different request, or against a different action is exactly a time-of-check/time-of-use (TOCTOU) gap: the world can change between check and use (token revoked, scope changed, destination re-validated, different user). **Trap:** A caches a verdict across requests — the gap the chapter's TOCTOU material dismantles; B moves enforcement to the party that cannot be trusted to enforce it; C mislabels scopes as hints (that is *tool annotations*, not scopes). **Lesson:** §Action-Time Scope Checks and TOCTOU.

---

## Section B — Short Answer (15 points each)

### Q7 — Reference answer

**Targets and yield:** the cloud metadata service (`169.254.169.254`) — instance credentials, often enough to escalate into the whole cloud account; internal admin panels and dashboards — actions and data with no public exposure and often weak auth; localhost-bound services — databases, caches, and health/debug endpoints reachable only from the box. **Defenses, with reasons:** exact-destination allowlists (the request may only go where operations has pre-approved — decided by policy, not by the input); private/link-local range denial (the metadata service and internal nets become unreachable even when a hostname or redirect tries to resolve inward); no redirect-following (an allowed-looking URL that bounces to `169.254.169.254` otherwise defeats the allowlist — validate every hop or follow none); size caps (a hostile endpoint cannot exhaust memory or flood the model's context with an endless body). **Spec-level instance:** the authorization security considerations tell authorization servers fetching Client ID Metadata Documents to **SHOULD**-consider SSRF — because the AS fetches a client-supplied HTTPS URL (the client's metadata document), an outbound request driven by an untrusted party.

**Grading guide:** 15 pts — three target classes with yield (5), four defenses with reasons (8), the CIMD/AS instance with its keyword (2). **Common traps:** naming defenses without the *reason* (the why is the credit); forgetting that redirects defeat allowlists. **Lesson:** §SSRF Targets and Defenses.

### Q8 — Reference answer

**Environment:** the host's launcher passes variables; every subprocess the server spawns inherits the environment, and a crash dump captures it. Control: pass only the variables the server needs — one upstream credential in one variable, not a dump of the parent env; scrub before spawning subprocesses. **Logs:** request/access logging that captures the `Authorization` header or full request bodies writes working tokens to disk. Control: redact `Authorization` (and any token-bearing field) at the logging layer; never log raw request headers. **Errors:** stack traces and tool error messages that echo inputs, or URLs with embedded tokens (`https://…?token=…`), push credentials to whoever sees the error — including the model itself. Control: sanitize error text; log full detail server-side only. **Tool outputs:** a tool that fetches from an internal service and returns the response body can carry that service's secrets straight into the model's context — where injected instructions can exfiltrate them. Control: never return raw secret-bearing payloads; filter and scope what tools may echo. **Spec requirements/expectations:** clients and servers **MUST** implement secure token storage (OAuth 2.1 §7.1); authorization servers **SHOULD** issue short-lived access tokens to reduce the impact of leaked tokens, and **MUST** rotate refresh tokens for public clients.

**Grading guide:** 15 pts — four paths with a concrete instance and a control each (12), the two spec points (3). **Common traps:** treating "use a secrets manager" as the control for all four (it covers storage, not logs/errors/outputs); forgetting the tool-output path, which is the MCP-specific one. **Lesson:** §Credential Exposure Paths.

### Q9 — Reference answer

**Deputy in MCP terms:** the server holds privileges the attacker lacks — upstream credentials, internal network position, the right to act — and it acts on input that is attacker-influenced. The subtlety: the input arrives as the *model's* output, and the model is steerable because its context is assembled from untrusted channels (tool results, fetched content, descriptions). Privilege + attacker-influenced input = confused deputy, regardless of OS privileges. **Spec's concrete instances:** (1) "MCP proxy servers using static client IDs **MUST** obtain user consent for each dynamically registered client before forwarding to third-party authorization servers" — the consent gate is placed exactly where privilege would otherwise be delegated silently; (2) the stolen-authorization-code path — attackers using stolen codes to obtain access tokens *without user consent* through an intermediary server. **TOCTOU between tool calls:** a check performed in one call (validate a destination, approve a path, mint a scan handle) authorizes nothing in a *later* call: between check and use, the token can be revoked, scopes changed, the user different, or the stored verdict reused by another request. The window is the gap between requests — the verdict must be re-established at the moment of use, bound to the current request and its token (and stored per-request, never in shared module state).

**Grading guide:** 15 pts — deputy definition with the model-as-steerable-input point (5), the consent MUST quoted/paraphrased with keyword + the stolen-code path (5), TOCTOU window between tool calls + the bound-to-current-request fix (5). **Common traps:** defining the deputy as "server with root"; quoting consent as SHOULD; fixing TOCTOU by "checking faster" instead of revalidating at action time. **Lesson:** §The Confused Deputy in MCP; §Action-Time Scope Checks and TOCTOU.

---

## Section C — Code Comprehension (25 points)

### Q10 — Reference answer

**(a) Deputy structure:** the server holds privileges users do not have — read access to the reports database including salary data, and the network position to POST anywhere the validated prefix allows. The attacker-influenced arguments are `report_id` and `destination`: they originate in the model's output, and the model is steerable — an injected instruction in a tool result (or a hostile page fetched by another tool) can dictate both, so the attacker chooses *what* is exported and *where* it goes while the server's own privileges do the work. The `reports:read` check does not match the action: the operation is a **write/egress** (an outbound transfer of report content), but the gate is a read scope — a scope-to-action mismatch; under the read-only-first doctrine, exporting data needs an explicit export/write scope, not a read one.

**(b) TOCTOU flaw:** what was "checked" is only the string shape of `destination` (prefix match) — performed in a *different tool call* (`validate_destination`), possibly under a different token, user, or policy state, and the verdict is stored in a **module-global set shared by all requests**. The acting request (`export_report`) never re-establishes: that the current user/token validated this destination, that the validation still reflects current policy, or that the destination even belongs to this requester. Consequences: any user's validation authorizes any other user's export (cross-user contamination through shared state), and revocations/scope changes between check and use never take effect — a textbook time-of-check/time-of-use gap between tool calls. Fix: validate at the **moment of action**, inside `export_report`, bound to the current request — the current token's subject and scopes — with no shared cross-request state (and the set is also unbounded growth, a minor resource-exhaustion note).

**(c) Read-only-first gating:** beyond `reports:read`, the export requires an explicit write/export scope (e.g., `reports:export`) **and an approval gate** — a human confirms the export — because it is a write action moving data out of the boundary. Egress controls for `destination`: an exact-destination allowlist validated *inside* the acting handler (not pre-validated in a separate call), denial of private/link-local ranges and no redirect-following on the POST, plus output limits (bounded content) — and per action-time scope discipline, every check re-reads the current request's token.

**Grading guide:** (a) 8 pts — privilege named (2), which arguments are attacker-influenced and via what channel (3), the read-scope/write-action mismatch (3). (b) 9 pts — check and use in different calls (3), shared module-global consequence incl. cross-user (3), the bound-to-current-request fix (3). (c) 8 pts — explicit export scope + approval gate (4), egress controls applied at action time incl. allowlist/ranges/redirects (4). **Common traps:** "the prefix check is the bypass" (the prefix includes the separator — the flaw is *when and where* the check runs, not the string test); crediting the `reports:read` check as "at least there is a check"; proposing per-user sets as the fix without revalidating at action time. **Lesson:** §The Confused Deputy in MCP; §Action-Time Scope Checks and TOCTOU; §SSRF Targets and Defenses.

---
*End of answer key.*
