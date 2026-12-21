# Answer Key — Quiz 04-01

**Chapter:** 04-01 Threat Modeling for MCP Services · **Total:** 100 points · **Pass:** ≥ 80
**Lesson:** `seasons/season-04/lessons/04-01-threat-modeling-for-mcp-services.md`

---

## Section A — Multiple Choice (5 points each)

### Q1 — Correct: A

**Why:** The junior's model puts the LLM inside the boundary, but the model's context is assembled from channels an attacker can influence: tool results, resource contents, and tool descriptions all flow into it, and each can be authored by a hostile party. The model is therefore an *attacker-influenced component*, and the threat model draws boundaries around actions and data flows — what may write, where the server may connect, what crosses to the user — rather than around the model itself. **Trap:** B is the junior's exact claim; C invents a contractual responsibility no provider gives you; D collapses everything to TLS, which is confidentiality in transit, not a trust model. **Lesson:** `seasons/season-04/lessons/04-01-threat-modeling-for-mcp-services.md` §Trust Boundaries in the MCP Model.

### Q2 — Correct: D

**Why:** A privileged component acting on attacker-influenced input is the confused-deputy pattern, which STRIDE classifies as Elevation of Privilege — the attacker accomplishes something they could not do directly, through the deputy's privileges. The other pairings are deliberately rotated: a bearer token in a log is Information Disclosure, and a per-request `deep_scan` is a Denial-of-Service surface. **Trap:** A pairs the same attack with Repudiation (that is "no audit trail of who authorized what"); C pairs a resource-exhaustion surface with Spoofing. **Lesson:** §STRIDE Applied to MCP.

### Q3 — Correct: B

**Why:** The chapter's five-class catalog is: untrusted tool output, confused deputy, SSRF, credential exposure, and resource exhaustion. A substitutes generic web-app classics; C mixes in real MCP-adjacent items (token theft, DNS rebinding, CSRF) that are not the catalog's five; D keeps four correct classes and swaps the fifth for an invented "protocol downgrade" class. **Trap:** D is the strong distractor because four of five entries look right — the catalog must be reproduced exactly, which is the point of a named threat model. **Lesson:** §The MCP Threat Catalog.

### Q4 — Correct: C

**Why:** The authorization security considerations describe the confused-deputy problem exactly this way: attackers exploit MCP servers acting as intermediaries, and "by using stolen authorization codes, they can obtain access tokens without user consent." The proxy consent **MUST** (static client IDs → consent per dynamically registered client before forwarding to third-party AS) puts a human decision exactly where privilege would otherwise be delegated silently. **Trap:** A and D are real problems elsewhere in the season, but they are not what this requirement gates; B is a transport-level attack the consent requirement does not touch. **Lesson:** §User Consent as a Boundary; spec Authorization Security Considerations.

### Q5 — Correct: B

**Why:** A threat model is a living document keyed to the system's data flows and attack surface. Adding an outbound-fetch tool creates a *new data flow across the network boundary* — SSRF toward internal targets and injection via fetched content become reachable — so the model is stale until revised. Design-time-only models (A) and incident-only revisions (C) are the two classic failure modes; D wrongly limits attack surface to the wire format. **Trap:** C sounds pragmatic but is purely reactive — the model exists to anticipate, not just to record. **Lesson:** §The Threat Model as a Living Document.

### Q6 — Correct: C

**Why:** `deep_scan` is the long-running scan (progress reporting, cancellation-aware unwind in the Season 03 implementation): one request can occupy the server for a long time, which is the resource-exhaustion surface — hence the scan-handle design and cancellation support. `query_metrics` binds every value (its injection story is *defended*, not dominant); `list_hosts` is a trivial SELECT; the well-known route is unauthenticated metadata, not a deputy. **Trap:** A misreads which surface is slow; D imports a real threat class but attaches it to the wrong surface — the route publishes metadata and is intentionally reachable pre-auth. **Lesson:** §Case Study: The monitoring-mcp Surfaces.

---

## Section B — Short Answer (15 points each)

### Q7 — Reference answer

Four boundaries (any four defensible ones, each with crossing/validation/attack):

1. **User-agent ↔ authorization server:** credentials and consent cross; the AS authenticates the user and issues tokens. Without it: phishing/credential theft mints valid tokens (the AS mitigates with exact redirect-URI validation and PKCE).
2. **Client ↔ MCP server (transport):** the bearer token and JSON-RPC cross; the server validates the token (signature, `iss`/`aud`/`exp`, scopes) on every request. Without it: forged or replayed tokens act on the server (401/insufficient audience).
3. **Model context ↔ server:** tool results, resource contents, and descriptions cross *into* the model, and the model's `arguments` cross back; the server validates arguments against the schema, but results flowing *in* are untrusted channels — the model is attacker-influenced. Without that awareness: indirect prompt injection drives privileged tools.
4. **MCP server ↔ sqlite:** SQL and rows cross; the server binds every parameter (and whitelists the one unbindable thing, ORDER BY direction, in `top_hosts`). Without it: injection via arguments or via values stored in the DB.

**Grading guide:** 15 pts — roughly 3 pts per boundary (crossing + validating side + attack), 3 pts for including a model-context boundary. **Common traps:** putting the *model* inside the trusted side; treating TLS as a boundary that validates identity rather than one that protects a channel. **Lesson:** §Trust Boundaries in the MCP Model; §Case Study: The monitoring-mcp Surfaces.

### Q8 — Reference answer

- **S (Spoofing):** a token presented as another user's — control: signature + `iss`/`aud` validation on every request.
- **T (Tampering):** a modified request in transit — control: TLS (and JSON-RPC id correlation); on the data side, tampered rows in sqlite.
- **R (Repudiation):** no record of which user invoked `query_metrics`/`deep_scan` with what arguments — control: request-id correlated logging (Season 03's `ctx.request_id` discipline); largely *missing* for attribution.
- **I (Information Disclosure):** log lines containing tokens or query arguments; tool results echoing data a scope should have gated — control: redaction, scope checks.
- **D (Denial of Service):** `deep_scan` per request — control: scan handles, cancellation, bounded concurrency.
- **E (Elevation of Privilege):** the server exporting DB access to a model steered by an injected instruction — control: least privilege, per-tool scope checks, approval gates.

**Grading guide:** 15 pts — 1 pt per category for a monitoring-mcp-specific instance, 1.5 pts per category for a real or named-missing control. Generic answers ("hacker attacks the server") get the instance point only. **Common traps:** mapping SQL injection to S; naming a control that the Season 03 code does not have without flagging it as missing. **Lesson:** §STRIDE Applied to MCP; §Case Study: The monitoring-mcp Surfaces.

### Q9 — Reference answer

(a) Consent is where the human *authority* for a delegation crosses the boundary: the user grants a client the right to act, which is why the spec places a **MUST** exactly there — "MCP proxy servers using static client IDs MUST obtain user consent for each dynamically registered client before forwarding to third-party authorization servers." Without that gate, a proxy holding a broad credential would silently extend its privilege to clients the user never saw, and stolen authorization codes would redeem into tokens with no human in the loop.
(b) Two revision triggers (any two): a new tool that makes outbound network calls (new data flow → SSRF/injection surface); turning on OAuth where there was none (new AS, tokens, redirect URIs → new boundaries); switching transport (stdio → streamable HTTP adds Origin/DNS-rebinding concerns); a new upstream dependency or DB. One monitoring signal: unexpected outbound destinations, 401/403 rates on the MCP endpoint, or scan-duration spikes — each should feed back into the model as evidence about which threats are live.

**Grading guide:** (a) 7 pts — authority/delegation framing (3), the MUST quoted or closely paraphrased with the static-client-ID context (4). (b) 8 pts — 3 pts per concrete trigger (must be a *surface* change, not a bug fix), 2 pts for a monitorable signal. **Common traps:** quoting the consent rule as SHOULD; triggers that are code changes with no new data flow. **Lesson:** §User Consent as a Boundary; §The Threat Model as a Living Document.

---

## Section C — Code Comprehension (25 points)

### Q10 — Reference answer

**(a) New threat classes:** (1) **SSRF** — `url` is model-controlled and the server's network position differs from the user's; targets include the cloud metadata service (`169.254.169.254`), internal admin panels, and localhost-only services; `follow_redirects=True` means an allowlisted-looking URL can bounce to any internal target. (2) **Indirect prompt injection** — `resp.text` is attacker-authored content returned into the model's context, so the fetched page can steer subsequent tool calls. (3) **Credential exposure** — a URL with an embedded token is echoed into the result string (and into logs), and the fetched body may itself contain secrets. (4) **Resource exhaustion** — the full body is downloaded before the slice (see (c)); a huge or streaming-endless response occupies the process.

**(b) Trace:** the `url` originates in the model's output (attacker-influenced via the untrusted channels in its context) → crosses the boundary into server code (schema-validated as a string, but nothing validates the *destination*) → crosses the network boundary outward (the server's privileges exercised toward an attacker-chosen target) → the response body crosses back into the server and then into the model's context, where it becomes instruction-bearing untrusted input. One argument, three boundaries.

**(c) Controls:** an exact-destination allowlist (scheme + host + path prefix, validated at action time), denial of private/link-local ranges (blocks metadata service and internal panels at resolution time), no redirect-following (or re-validating each hop), and a **streaming** size cap enforced while reading (cap the bytes as they arrive). The `[:200_000]` slice runs *after* `client.get` has already downloaded the entire body — it bounds what the model sees, not what the server reads, so it is not the network-layer size cap the threat model needs. Add provenance marking/structured output for what is returned, since the text is untrusted content entering the context.

**Grading guide:** (a) 10 pts — SSRF with at least metadata-service/internal/localhost targets and the redirect point (4), injection via fetched text (3), exposure or exhaustion (3). (b) 7 pts — origin in model output/attacker-influenced (2), outbound network boundary (2), return path into the model's context (3). (c) 8 pts — the four SSRF defenses with the streaming distinction (5), provenance/structured output (3); full credit on the size-cap point requires saying the cap must apply *during* the read. **Common traps:** "the cap at 200_000 bytes handles DoS" (it doesn't — the download already happened); treating `url` as user input because the user asked for the dashboard (the model, steered by untrusted content, is what chose it). **Lesson:** §The MCP Threat Catalog; §The Threat Model as a Living Document; Season 01-04 SSRF controls.

---
*End of answer key.*
