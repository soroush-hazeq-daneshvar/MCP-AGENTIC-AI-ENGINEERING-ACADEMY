# Season 04 — Exercise 04-03: Token Validation, Scopes, Identity Propagation

**Lesson:** `seasons/season-04/lessons/04-03-token-validation-scopes-identity-propagation.md`
**Est. total time:** 5–7 hours
**Stack:** Python 3.12, `mcp` 2.4.0, pytest, httpx. Offline; the
hand-built JWT primitive needs only the stdlib (`hmac`, `hashlib`,
`base64`). No paid APIs, no external services, no real IdP.

Work inside your Season 03 fleet checkout
(`seasons/season-03/season-project/monitoring-mcp/`) unless an
exercise says otherwise. Keep the lab rules: pinned versions, and a
`README.md` note for anything you had to look up.

---

## Exercise 1: The primitive, by hand — HMAC JWTs from stdlib (60–90 min)

Before trusting a library with the trust decision, build it. Implement,
using only `hmac`, `hashlib`, and `base64`:

- `b64url_encode(data: bytes) -> str` / `b64url_decode(s: str) -> bytes`
  (mind the padding: base64url strips `=`).
- `sign_hs256(claims: dict, secret: bytes) -> str` — header
  `{"alg": "HS256", "typ": "JWT"}`, payload, signature over
  `ascii(header_b64 + "." + payload_b64)`.
- `verify_hs256(token: str, secret: bytes, *, audience: str, issuer: str) -> dict | None`
  — **in the mandated order**: (1) split and re-derive the signature with
  `hmac.compare_digest` (constant time); only then (2) `iss`, (3) `aud`
  (this server's URL must be *among* the audiences — handle `aud` as
  string or list), (4) `exp`/`nbf`. Return the claims, or `None`.

**Then break it, deliberately** — three attacker scripts, each
demonstrating one lesson from §4.1:

- `attack_forged_exp()`: craft an unsigned payload with a far-future
  `exp` and *your* issuer/aud strings. Show that a
  check-order of `exp → signature` accepts what the correct order
  rejects (simulate the buggy order with a flag).
- `attack_alg_none()`: a token whose header says `{"alg": "none"}` and
  whose signature slot is empty.
- `attack_wrong_audience()`: a correctly-signed token for
  `https://notes.example.com/mcp` presented to a verifier pinned to
  `https://metrics.example.com/mcp` — signed, valid, not yours.

**Acceptance:** each attack prints one line naming the check that
catches it (signature / algorithm pin / audience); a pytest parameter
over all three attacks asserts the correct-order verifier returns
`None` for every one.

---

## Exercise 2: JWKS by hand — rotation without a library (60 min)

Extend Exercise 1 into a mini key-set service:

- `MiniJwks`: holds `{kid: secret}` entries (HMAC secrets stand in for
  public keys — the *protocol* is the point, not the crypto family);
  `fetch()` returns the set; `rotate()` drops the old `kid` and adds a
  new one.
- `RotatingVerifier`: fetch → select by `kid` → verify. On an unknown
  `kid`, **re-fetch once** (rotation), then reject if still absent.
  Cache the key set between calls.

**Test:** sign a token under `kid=k1`; verify. Call `rotate()` (k1
gone, k2 present); sign under `k2`; verify again — the verifier's
re-fetch must make this pass. Then present a token with a `kid` that
exists nowhere: assert `None`.

**Acceptance:** a pytest that proves (a) rotation mid-session is
survived, (b) a bogus `kid` is rejected *after* exactly one re-fetch
(count the fetches), (c) the cache means a repeated `kid` costs zero
fetches.

---

## Exercise 3: The SDK integration — TokenVerifier + AuthSettings + scope split (90 min)

Wire the real SDK (in-process, per the Season 03 testing pattern):

- Build `MCPServer("notes", auth=AuthSettings(...), token_verifier=...)`
  with `required_scopes=["notes:read"]`,
  `scopes_supported=["notes:read", "notes:write"]`, and
  `validate_token_resource=True`.
- Your verifier wraps Exercise 2's machinery (the fake AS mints tokens
  with the right `iss`/`aud`/`scope` claims; the SDK docs' demo shape).
- `add_note` checks `"notes:write" in token.scopes` itself and raises
  `ToolError` naming the scope; `list_notes` needs nothing extra.

**Test matrix (the quiz's Q4 made executable):**

| Token scopes | `list_notes` | `add_note` |
|---|---|---|
| `notes:read` | succeeds | `ToolError: notes:write scope required` |
| `notes:read notes:write` | succeeds | succeeds |
| none | door rejection (never reaches the handler) | — |

**Acceptance:** all rows pass; one test asserts a token with an empty
scope string never reaches a handler (the door check fired); one test
asserts `AccessToken.resource` equals `resource_server_url` for a
multi-audience token (`aud` as a list with another server's URL first —
§4.1's Q10(c) trap, now guarded).

---

## Exercise 4: Debug — the verifier from the quiz (45 min)

Here is the `TokenVerifier` from quiz 04-03 Q10 (all three bugs
intact). Working from your Exercises 1–3:

```python
class Verifier(TokenVerifier):
    async def verify_token(self, token: str) -> AccessToken | None:
        header_b64, payload_b64, _sig = token.split(".")
        header = json.loads(b64url_decode(header_b64))
        claims = json.loads(b64url_decode(payload_b64))
        if claims.get("exp", 0) <= now():
            return None
        if claims.get("iss") != self.issuer:
            return None
        if self.resource_url not in claims.get("aud", []):
            return None
        if header.get("alg") == "none":
            return None
        verify(token, keys=self.jwks, alg=header["alg"])
        return AccessToken(
            client_id=claims.get("client_id", "unknown"),
            scopes=claims.get("scope", "").split(),
            subject=claims["sub"],
            expires_at=claims["exp"],
            resource=claims["aud"][0],
        )
```

**Task:** write one pytest per bug, each demonstrating the exploit
against the buggy version and passing against your fixed version:

1. **(a) Order** — the `attack_forged_exp` script from Exercise 1,
   adapted: the forged `exp` steers the buggy order.
2. **(b) Algorithm** — an `alg=none` token is caught, but an
   algorithm-confusion token (`HS256` header over RSA-shaped material,
   or in the HMAC world: a secret *published in your JWKS* used by an
   attacker who knows it) is not — header-chosen `alg` is the flaw.
   Fix: pinned `algorithms=` list.
3. **(c) Resource** — a multi-audience token where `aud[0]` is another
   server; the buggy verifier reports the wrong `resource`, which
   weakens `validate_token_resource`. Fix per the SDK guidance.

**Acceptance:** three failing-then-passing tests; a comment above each
fix naming the rule (§4.1 order / §4.2 pinning / §7 resource rule).

---

## Exercise 5: Design — the fleet's write path (60–90 min)

Design (do not fully implement) `restart_service` for monitoring-mcp:

1. **Scope scheme:** name the door scope, the action scope, and where
   each lives (`required_scopes` / `scopes_supported` / handler check).
   Justify the split in 3–4 sentences (least privilege; step-up cost).
2. **The approval gate:** specify the second control — what the handler
   must consult before acting (an approval reference from a human
   confirmation flow), and what the audit line records (subject,
   scopes presented, approval id, timestamp, action, target).
3. **The step-up contract:** what exactly the `403` +
   `insufficient_scope` challenge contains for this tool, what the
   client requests on step-up (the union), and what the retry looks
   like.
4. **The refusal path:** the `ToolError` message the model sees when
   the scope is missing vs. when the approval is missing — worded so
   the model can explain the gap to the user without inventing rights.

**Acceptance:** a `design-04-05.md`-style writeup (a page is enough)
covering all four; the scope table from §4.3 filled in for this one
tool; one paragraph on why scope-only would be a finding in the season
project's security tests.

---

## Exercise 6 (stretch): SEP-990 shapes, scripted (45 min)

No IdP available — script the flow with three fakes:

- `idp.exchange(id_token) -> id_jag` (single-use: the second call with
  the same `jti` raises; `typ: "oauth-id-jag+jwt"`, minutes-lived
  `exp`, `client_id` claim set).
- `mcp_as.jwt_bearer(id_jag) -> access_token` (asserts the `typ` guard,
  the `client_id` match, tracks `jti` until `exp` — replay refused).
- The client: `fetch_id_jag` callback shape from §9.3, then the
  grant presentation, then `verify_token` on the resulting access
  token — `subject` must equal the user the ID-JAG named.

**Acceptance:** the happy path round-trips; a replayed ID-JAG is
refused by `jti` tracking; there is no refresh token anywhere in the
script (assert its absence — the expiry path mints a *fresh* ID-JAG).
