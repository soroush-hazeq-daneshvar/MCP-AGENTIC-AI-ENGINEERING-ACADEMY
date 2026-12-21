# Answer Key — Quiz 04-02

**Chapter:** 04-02 OAuth 2.1 and Protected Resource Metadata · **Total:** 100 points · **Pass:** ≥ 80
**Lesson:** `seasons/season-04/lessons/04-02-oauth-21-and-protected-resource-metadata.md`

---

## Section A — Multiple Choice (5 points each)

### Q1 — Correct: B

**Why:** The protocol requirements say authorization is **OPTIONAL** for MCP implementations; when supported, HTTP-based transports **SHOULD** conform to the specification, STDIO implementations **SHOULD NOT** follow it and instead retrieve credentials from the environment, and alternative transports **MUST** follow established security best practices for their protocol. B reproduces the OPTIONAL/SHOULD/SHOULD-NOT triple exactly. **Trap:** A upgrades SHOULD to mandatory and invents a prohibition; C downgrades the HTTP SHOULD to MAY and adds a false STDIO MUST; D replaces "best practices for their protocol" with "the authorization specification unchanged." **Lesson:** §Protocol Requirements: Authorization Is Optional.

### Q2 — Correct: C

**Why:** Numbered requirement 4: MCP servers **MUST** implement OAuth 2.0 Protected Resource Metadata (RFC 9728) — and MCP clients **MUST** use it for authorization server discovery. C quotes the server half with the right keyword. **Trap:** A upgrades the Client ID Metadata Documents SHOULD to MUST; B downgrades the client-side discovery MUST to SHOULD; D inverts the client obligation — clients **MUST support both** discovery mechanisms, not exactly one. **Lesson:** §The Numbered Requirements.

### Q3 — Correct: C

**Why:** The flow starts with a `401 Unauthorized` whose `WWW-Authenticate` header carries a `resource_metadata` URL (RFC 9728 §5.1); the client fetches that Protected Resource Metadata document and reads `authorization_servers` (which **MUST** list at least one AS). Everything downstream — AS metadata, registration, PKCE — hangs off that document. **Trap:** A is the *runtime insufficient-scope* signal, which arrives later and only for a token that is already valid; B is the malformed-request code; D invents a body-carried token endpoint and a client secret the client does not yet have. **Lesson:** §The 401 Challenge and Protected Resource Metadata.

### Q4 — Correct: A

**Why:** With no `resource_metadata` in the challenge, the client **MUST** fall back to constructing the well-known URIs **in the listed order**: first the path-inserted form for the MCP endpoint's path (`https://example.com/.well-known/oauth-protected-resource/public/mcp`), then the root form (`https://example.com/.well-known/oauth-protected-resource`). Clients **MUST** support both discovery mechanisms (header and well-known) and use the header when present. **Trap:** B reverses the order; C invents a path-appending form that RFC 9728 does not define for PRM (the well-known string is *inserted between* host and path); D skips Protected Resource Metadata entirely, which the spec forbids — clients use PRM for AS discovery. **Lesson:** §Discovery: WWW-Authenticate, Well-Known URIs, and AS Metadata.

### Q5 — Correct: D

**Why:** Dynamic Client Registration (RFC 7591) is **deprecated as of protocol version `2026-07-28`** (the deprecation registry, PR #2858); it remains in the specification for backwards compatibility with authorization servers that do not support Client ID Metadata Documents, and new implementations should use Client ID Metadata Documents. Under the feature lifecycle policy it stays at least twelve months before becoming eligible for removal — deprecated is not removed. **Trap:** A confuses "most common scenario" for CIMD with a requirement; B jumps from deprecated to removed; C inverts the relationship — CIMD needs no pre-registration, which is precisely why it replaced DCR. **Lesson:** §Client Registration: Client ID Metadata Documents and the DCR Deprecation.

### Q6 — Correct: B

**Why:** The scope selection strategy is explicit: the challenged scopes **MAY** match `scopes_supported`, be a subset or superset, or be an alternative collection; clients **MUST NOT** assume any set relationship, and **MUST** treat the scopes in the challenge as authoritative for the current request — they are required to satisfy it. When re-authorizing, clients **SHOULD** include previously granted scopes (the step-up union). **Trap:** A violates least privilege and the priority order (challenge scope first); C inverts which list is authoritative; D invents a misconfiguration — subset challenges are explicitly permitted. **Lesson:** §Scope Semantics of the Challenge.

---

## Section B — Short Answer (15 points each)

### Q7 — Reference answer

1. Authorization servers **MUST** implement OAuth 2.1 (`draft-ietf-oauth-v2-1-13`, cited as a draft) with appropriate security measures for confidential and public clients.
2. Authorization servers and MCP clients **SHOULD** support OAuth Client ID Metadata Documents — so an implementation may omit them, but interop suffers.
3. Authorization servers and MCP clients **MAY** support OAuth 2.0 Dynamic Client Registration (RFC 7591) — and it is **deprecated** as of `2026-07-28`, retained only for backwards compatibility.
4. MCP servers **MUST** implement OAuth 2.0 Protected Resource Metadata (RFC 9728), and MCP clients **MUST** use it for authorization server discovery — neither side may opt out.
5. MCP authorization servers **MUST** provide at least one of RFC 8414 Authorization Server Metadata or OpenID Connect Discovery 1.0; MCP clients **MUST** support **both** mechanisms to obtain the information required to interact with the AS.

Operationally: MUST items are conformance gates (a server without RFC 9728 is non-conforming); SHOULD items are expected defaults an implementer must consciously decline (CIMD support); MAY items are optional extras with a deprecation flag attached (DCR — treat as legacy interop only).

**Grading guide:** 15 pts — 3 pts per requirement: keyword exact (1), content right (1), operational meaning (1). A DCR answer missing the deprecation flag loses the keyword point for item 3. **Common traps:** flattening client "MUST support both" into "MUST implement both on the server side"; upgrading CIMD to MUST; presenting OAuth 2.1 as a finished RFC. **Lesson:** §The Numbered Requirements.

### Q8 — Reference answer

1. Client POSTs an unauthenticated request; the server returns **401 Unauthorized** (and **MUST** be able to parse/respond to these) with `WWW-Authenticate: Bearer resource_metadata="…"` per RFC 9728 §5.1, optionally with `scope`.
2. Client **MUST** use the `resource_metadata` URL when present; otherwise it **MUST** fall back to probing well-known URIs in order: `/.well-known/oauth-protected-resource/<mcp-path>` first, then `/.well-known/oauth-protected-resource` at the root.
3. The PRM document **MUST** include `authorization_servers` (at least one). The client selects one (its choice, per RFC 9728 §7.6).
4. For AS metadata, the client **MUST** attempt multiple well-known endpoints. Issuer **with** path (e.g. `https://auth.example.com/tenant1`), in priority order: (1) `/.well-known/oauth-authorization-server/tenant1` (path insertion), (2) `/.well-known/openid-configuration/tenant1` (OIDC path insertion), (3) `/tenant1/.well-known/openid-configuration` (OIDC path appending). Without path: `/.well-known/oauth-authorization-server`, then `/.well-known/openid-configuration`.
5. **Issuer validation (RFC 8414 §3.3):** the `issuer` value in the document **MUST** be identical to the issuer identifier used to construct the well-known URL; on mismatch the client **MUST NOT** use the metadata (rejecting, e.g., a document fetched from `attacker.example` claiming `issuer: honest.example`).
6. Registration priority when the client supports all options: (1) pre-registered credentials if available, (2) Client ID Metadata Documents if the AS advertises `client_id_metadata_document_supported`, (3) DCR as fallback via `registration_endpoint`, (4) prompt the user.

**Grading guide:** 15 pts — 401 mechanics (2), well-known fallback with order (2), `authorization_servers` + client's choice (2), the three-endpoint priority order for path issuers (4), issuer-validation MUST NOT (3), registration priority order (2). **Common traps:** reversing the well-known probe order; putting OIDC path-appending before path insertion; issuer "matching" by normalization instead of exact identity. **Lesson:** §Discovery: WWW-Authenticate, Well-Known URIs, and AS Metadata; §Client Registration: Client ID Metadata Documents and the DCR Deprecation.

### Q9 — Reference answer

(a) **PKCE** prevents the authorization code interception attack (an attacker who intercepts the code cannot redeem it without the verifier). MCP clients **MUST** implement PKCE per OAuth 2.1 §7.5.2, **MUST** verify PKCE support *before* proceeding with authorization, and if `code_challenge_methods_supported` is absent from AS metadata the client **MUST** refuse to proceed (for OIDC providers the field is required to be present too). When technically capable, the client **MUST** use `S256` (plain only when S256 is impossible).
(b) The **`resource` parameter** (RFC 8707) **MUST** be included in *both* authorization and token requests, **MUST** identify the MCP server the token is for (canonical URI, no fragment), and **MUST** be sent regardless of AS support. It binds the issued token's audience to that server, which is what lets resource servers reject tokens minted for other resources.
(c) **`iss`** (RFC 9207): ASs **SHOULD** include it in authorization responses, advertising via `authorization_response_iss_parameter_supported`; a future revision is expected to upgrade this to MUST. The client compares it to the recorded issuer by **simple string comparison** — **MUST NOT** apply scheme/host case folding, default-port elision, trailing-slash, or percent-encoding normalization. On a mismatch in an error response, the client **MUST NOT** act on or display `error`, `error_description`, or `error_uri`.

**Grading guide:** 15 pts — (a) 6: attack named (1), MUST-implement + refuse-if-absent (3), S256 (2). (b) 4: both requests (1), identifies the server/canonical URI (2), why audience binding matters (1). (c) 5: SHOULD + advertised flag (2), exact string comparison with forbidden normalizations (2), error-field suppression on mismatch (1). **Common traps:** "PKCE is optional in OAuth 2.1" (it is required there — that is one of 2.1's changes); allowing `plain` when S256 is available; normalizing `iss` before comparing. **Lesson:** §PKCE, the resource Parameter, and Authorization Response Validation.

---

## Section C — Code Comprehension (25 points)

### Q10 — Reference answer

**(a) Four violations:**

1. **Wrong well-known fallback (MUST):** clients **MUST** fall back to constructing well-known URIs *in the listed order* — the path-inserted form (`/.well-known/oauth-protected-resource/<mcp-path>`) first, then the root form. The code probes only the root, so a server that publishes path-scoped metadata is undiscoverable (the client fails or falls back to pre-configured values).
2. **No issuer validation (MUST / MUST NOT):** RFC 8414 §3.3 requires the document's `issuer` to be identical to the issuer identifier used to build the well-known URL; on mismatch the client **MUST NOT** use the metadata. The code trusts `as_meta` unconditionally — an attacker-controlled "AS" can point the client at attacker endpoints (authorization + token) and harvest codes and tokens.
3. **Single AS-metadata endpoint (MUST):** clients **MUST** attempt multiple well-known endpoints (OAuth 2.0 and OIDC forms, with the path-insertion/appending priority). The code hardcodes the single `oauth-authorization-server` URL and even concatenates it naively, so issuers publishing OIDC-style discovery are unreachable.
4. **PKCE fabricated (MUST refuse):** when `code_challenge_methods_supported` is absent, the client **MUST** refuse to proceed — the code instead injects `["S256"]` and continues, silently downgrading the code-interception protection the requirement exists to guarantee.

(A fifth, acceptable answer: the scope selection ignores the `401`'s `scope` parameter and requests all `scopes_supported`, violating the least-privilege priority order.)

**(b)** A conforming client **must not use the metadata**: the document's `issuer` (`https://honest.example`) is not identical to the issuer identifier used to construct the well-known URL (`https://attacker.example`), so it MUST be rejected. Violation #2 (and #3, which limited the client to the one URL form) lets it through — the code never performs the comparison at all.

**(c)** Rewrite of the fallback branch:

```python
if meta_url is None:
    path = urlsplit(mcp_url).path.strip("/")
    candidates = [f"{origin}/.well-known/oauth-protected-resource/{path}",   # path form first
                  f"{origin}/.well-known/oauth-protected-resource"]          # then root
    meta_url = first_that_returns_200(candidates)
```

(and the AS-metadata fetch must try the OAuth/OIDC well-known forms in priority order and validate `as_meta["issuer"] == issuer` before use, refusing to proceed when `code_challenge_methods_supported` is absent). Scope selection: the challenge carried `scope="files:read"`, so per the priority order the authorization request **SHOULD** use the challenge scope — `files:read` — not the full `scopes_supported` list.

**Grading guide:** (a) 12 pts — 3 per violation, keyword + risk each. (b) 5 pts — MUST NOT use (2), which violations (3). (c) 8 pts — both URI forms in the right order (4), issuer validation + PKCE refusal mentioned as the rest of the fix (2), challenge-scope selection (2). **Common traps:** calling the root-only probe "just less thorough" rather than a MUST violation; accepting the metadata with a warning instead of rejecting it; choosing `scopes_supported` over the challenge scope. **Lesson:** §Discovery: WWW-Authenticate, Well-Known URIs, and AS Metadata; §PKCE, the resource Parameter, and Authorization Response Validation; §Scope Semantics of the Challenge.

---
*End of answer key.*
