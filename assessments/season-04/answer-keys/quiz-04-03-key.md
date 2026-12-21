# Answer Key — Quiz 04-03

**Chapter:** 04-03 Token Validation, Scopes, and Identity Propagation · **Total:** 100 points · **Pass:** ≥ 80
**Lesson:** `seasons/season-04/lessons/04-03-token-validation-scopes-identity-propagation.md`

---

## Section A — Multiple Choice (5 points each)

### Q1 — Correct: C

**Why:** The checklist order is signature first, then `iss`/`aud`/`exp`. Until the signature is verified, the header and claims are attacker-authored bytes: any decision made on them — expiry, issuer, audience — is the attacker grading their own homework. Verifying the signature first makes every subsequent check a statement about a token the trusted issuer actually signed. **Trap:** A is the classic "cheap check first" optimization, and it is exactly the reordering the chapter dissects — an attacker forges a far-future `exp` and the code spends its attention on it; D invents an MCP-specific priority the sources do not state. **Lesson:** §The Validation Checklist and Its Order.

### Q2 — Correct: A

**Why:** Choosing the algorithm from the token's own header enables both the `alg=none` variant (a token with no signature accepted as valid) and algorithm confusion: an attacker flips `alg` to `HS256` and signs the token using the server's RSA *public* key, which the verifier then treats as an HMAC shared secret — a signature that verifies. The fix is to pin the accepted algorithm(s) server-side and reject anything else. **Trap:** C ("the header is covered by the signature") is the seductive half-truth — it is covered *when the signature verifies under the pinned algorithm*, which is precisely what the header-chosen algorithm undermines; D wrongly claims algorithm confusion needs a symmetric JWK. **Lesson:** §Algorithm Pinning and JWKS.

### Q3 — Correct: B

**Why:** JWKS handling means fetching the issuer's published keys, selecting the matching `kid`, and handling rotation — when a token presents an unknown `kid`, the correct response is to re-fetch the key set (the AS rotated), not to reject the issuer. Caching is fine; caching *forever* (C) strands clients at the first rotation. The issuer whose keys are accepted must be pinned — a key set is only meaningful relative to the `iss` you already trust. **Trap:** D delegates trust to a URL inside the token, which is the attacker choosing their own keys; A describes embedding keys in tokens, which is not how JWS works. **Lesson:** §Algorithm Pinning and JWKS.

### Q4 — Correct: D

**Why:** Per the SDK docs: "The SDK checks only `required_scopes`, so `add_note` checks for `notes:write` itself." `scopes_supported` is advertisement — what clients *ask for* — while `required_scopes` is what the door checks; anything beyond the door check is the handler's responsibility, reading `get_access_token().scopes` and refusing the action. **Trap:** A assumes `scopes_supported` is enforced (it is metadata for clients, not a server-side gate); B blames the AS, which granted exactly what was asked; C treats optional scopes as advisory, which is how a write tool ends up unguarded. **Lesson:** §Scope Mapping and the Read-Only-First Doctrine.

### Q5 — Correct: C

**Why:** The layering is: invalid/missing token → **401** (with `WWW-Authenticate`, per the error table "Authorization required or token invalid"); valid token, insufficient scope → **403 Forbidden** with a `WWW-Authenticate` challenge carrying `error="insufficient_scope"` and a `scope` parameter naming what the operation needs. `-32021` (`MissingRequiredClientCapability`) is a JSON-RPC protocol error for a request that requires a client capability the client never declared — a *capability* problem, not an authorization one, and it lives in the JSON-RPC error body, not the HTTP status. **Trap:** A swaps the two HTTP codes; B mis-files an auth failure as a capability error; D confuses scope denial with malformed requests (`400`). **Lesson:** §Error Layering: 401, 403, and -32021.

### Q6 — Correct: B

**Why:** SEP-990 changes who decides (the enterprise IdP), not what the MCP server does: the server is still the resource server from the authorization chapter, checking whatever access token shows up. The client trades the user's sign-in for an ID-JAG (an RFC 8693 exchange with the IdP — your code, not the SDK's), presents it to the MCP AS under the RFC 7523 `jwt-bearer` grant (the SDK's request), and receives an ordinary access token. Inside a tool, `get_access_token().subject` reports the `sub` the ID-JAG named. **Trap:** A and B bypass the AS entirely — the server never validates the IdP's signature or sees the ID token; D reverses the no-refresh-token design (the IdP controls continued access precisely by *not* issuing refresh tokens). **Lesson:** §Identity Propagation and On-Behalf-Of.

---

## Section B — Short Answer (15 points each)

### Q7 — Reference answer

**Checklist, in order:**

1. **Signature** (pinned algorithm, key from the pinned issuer's JWKS by `kid`). Skipped/reordered: every later check runs on attacker-forged claims — a forged `exp`, `iss`, or `aud` is just text the attacker wrote.
2. **`iss`** — equals the configured issuer exactly (case-sensitive string; RFC 7519 defines `iss` as identifying the principal that issued the JWT). If checked before the signature: an attacker names the trusted issuer in a token they signed themselves.
3. **`aud`** — this server's resource identifier must appear among the audiences; RFC 7519: a principal not identifying itself with a value in `aud` **MUST** reject the JWT; the MCP spec adds that servers **MUST** validate tokens were issued specifically for them (RFC 8707). If skipped: a token minted for a *different* resource is replayed against this one — the token-passthrough/audience-confusion failure.
4. **`exp`** — current time must be before `exp` (MUST NOT be accepted on or after; small clock-skew leeway MAY be allowed). If trusted before the signature: attacker sets `exp` far in the future on a forged token.
5. **Scope** — the token's scopes satisfy this operation (server-wide `required_scopes` at the door; per-tool scopes in the handler).

**Responses:** invalid or expired token → **HTTP 401** (with `WWW-Authenticate`); valid token with insufficient scope at runtime → **403 Forbidden** with `error="insufficient_scope"`, the needed `scope`, and `resource_metadata` in the challenge.

**Grading guide:** 15 pts — order stated as signature-first (3); per-step check + attacker gain (2 × 4 = 8); response layering 401/403 with headers (4). **Common traps:** presenting the checklist unordered; claiming `aud` is "just metadata" (RFC 7519 makes rejection a MUST); putting the scope check before the signature. **Lesson:** §The Validation Checklist and Its Order.

### Q8 — Reference answer

`required_scopes` is the enforced minimum: every token must carry all of them, and by default these are also what a client requests at sign-in. `scopes_supported` is advertisement: scopes a client *may* request without the server requiring them on every request — the SDK publishes them in Protected Resource Metadata and in `WWW-Authenticate` challenges, and clients ask for every scope in the list, so it must stay short. Enforcement split: the SDK/door checks `required_scopes` only; a tool needing more (e.g., `notes:write`) checks `get_access_token().scopes` itself. **Read-only-first:** a write operation requires an explicit write scope *and* an approval gate — a read scope alone never authorizes a write action; start clients on read scopes and escalate only on need. **Step-up:** on a `403` scope challenge the client computes the **union** of previously requested scopes and the newly challenged ones (preserving existing permissions), re-authorizes, and retries — no more than a few times, with retry limits and upgrade tracking. **Initial selection priority:** use the `scope` parameter from the initial `401` challenge if present; otherwise all `scopes_supported` (omitting `scope` if undefined).

**Grading guide:** 15 pts — required vs supported with who enforces (4), the SDK-checks-only-required_scopes split (3), read-only-first (write = scope + approval gate) (3), step-up union + retry discipline (3), initial priority order (2). **Common traps:** "scopes_supported is enforced at the door"; describing step-up as replacing the old scope set (it is a union); omitting the approval-gate half of read-only-first. **Lesson:** §Scope Mapping and the Read-Only-First Doctrine.

### Q9 — Reference answer

**On-behalf-of shape:** the MCP server, acting as an OAuth client *to an upstream API*, exchanges something the user granted for an upstream token — the upstream token is separate, and the server **MUST NOT** pass through the token it received from the MCP client. **Enterprise identity-assertion shape (SEP-990):** the enterprise IdP decides which MCP servers a client may reach and signs an ID-JAG (a short-lived JWT: this user, through this client, may reach this MCP server). Two token requests: (1) to the **enterprise IdP** — an RFC 8693 token exchange trading the user's sign-in (their ID token) for the ID-JAG; this is entirely the IdP's API and **the SDK does not make it** (your `assertion_provider` callback does); (2) to the **MCP authorization server** — presenting the ID-JAG under the RFC 7523 `jwt-bearer` grant; this is the request the SDK makes. The ID-JAG is single-use and minutes-lived (accepted once, tracked by `jti` until `exp`; never cached). No refresh token exists anywhere in the flow: when the access token expires, the client mints a fresh ID-JAG — the IdP's lever for controlling continued access. The subject reaches a handler as `get_access_token().subject` — the `sub` the validated ID-JAG named. **Token passthrough:** the token used at the upstream API is a separate token issued by the upstream AS; passing the inbound MCP token through is explicitly forbidden.

**Grading guide:** 15 pts — the two requests with who makes each (6), single-use/minutes-lived + jti tracking (3), no-refresh-token rationale (2), `sub` → `get_access_token().subject` (2), passthrough prohibition (2). **Common traps:** having the server validate the ID-JAG (it never sees it); the SDK making the IdP exchange; caching ID-JAGs. **Lesson:** §Identity Propagation and On-Behalf-Of.

---

## Section C — Code Comprehension (25 points)

### Q10 — Reference answer

**(a)** The rule violated: **verify the signature before evaluating any claims**. Here `exp`, `iss`, and `aud` are checked on the decoded payload *before* `verify()` runs. An attacker achieves: the server makes authorization decisions (expiry, issuer, audience) on bytes the trusted issuer never signed — e.g., a self-signed token claiming `iss=https://auth.example.com/`, an `aud` containing the notes server, and a far-future `exp` steers the early checks to "pass"; only afterward is the signature checked (and per (b), that check is itself defeatable). Every early return (`None`) is also an oracle keyed on attacker-chosen claims, and the token may fail on a claim the attacker can freely rewrite.

**(b)** Remaining attack: **algorithm confusion**. The `alg == "none"` guard blocks only the unsigned variant, but `verify(..., alg=header["alg"])` lets the token choose its own algorithm — an attacker sets `alg=HS256` and signs the token with the server's RSA **public** key (fetched from JWKS), which the verifier then uses as an HMAC shared secret; the signature verifies. Fix: pin the algorithm server-side — verify under a fixed allowlist (e.g., RS256 only) and reject any token whose header names anything else, keys selected by `kid` from the pinned issuer's JWKS.

**(c)** Flaw: `resource=claims["aud"][0]` takes the **first** audience entry. A token issued with `aud: ["https://other-api.example.com", "https://notes.example.com/mcp"]` (multi-audience tokens are legal — RFC 7519 defines `aud` as an array in the general case) makes `resource` name *another* resource even though this server does appear later in the list. The SDK guidance is explicit: if `aud` is a list, put **the entry that equals `resource_server_url`** in `resource`. Downstream, this weakens resource binding — `validate_token_resource` (and any audience-binding check) compares `AccessToken.resource` against the server's URL and would either wrongly reject a valid token or, in a looser implementation, bind the token to the wrong resource, undoing the RFC 8707 audience check the authorization spec **MUST**s.

**Grading guide:** (a) 8 pts — the order rule named (3), the attacker's gain described concretely (5). (b) 8 pts — HS256-with-public-key confusion (5), pinning fix (3). (c) 9 pts — multi-audience legality + wrong entry selected (4), the correct rule (3), the downstream check weakened, naming `validate_token_resource` or audience binding (2). **Common traps:** "the `alg=none` check makes it safe"; "first aud is always this server because the AS is configured that way" (defensive coding may not assume it); fixing the order but leaving the header-chosen algorithm. **Lesson:** §The Validation Checklist and Its Order; §Algorithm Pinning and JWKS.

---
*End of answer key.*
