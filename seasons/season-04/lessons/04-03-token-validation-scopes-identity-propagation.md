# Chapter 04-03 — Token Validation, Scopes, Identity Propagation

```yaml
chapter_code: "04-03"
title: "Token Validation, Scopes, Identity Propagation"
season: "Season 04 — Advanced MCP, Security and Production"
estimated_time: "6–7 hours"
prerequisites:
  - "Season 04 chapter 04-02 (OAuth 2.1, Protected Resource Metadata, the resource-server role this chapter defends)"
  - "Seasons 02–03: 02-04-connection-lifecycle-and-negotiation.md (the _meta and error layering), 03-02-tool-engineering-pydantic.md (tool handlers), 03-08-mcp-client-engineering.md"
  - "Season 03 project: seasons/season-03/season-project/monitoring-mcp/ (this chapter's drills run against it)"
sdk_versions:
  python_mcp: "2.4.0 (PyPI; Python 3.12)"
  pydantic: "v2"
  pyjwt: "the production verifier path (pinned at install time; the lab also builds the primitive by hand)"
spec_revision: "2026-07-28 (all MCP spec citations); OAuth 2.1 cited as draft-ietf-oauth-v2-1-13; RFCs by number"
exercise_file: "exercises/exercise-04-03.md"
quiz_file: "assessments/season-04/quizzes/quiz-04-03.md"
doc_verification_date: "2026-12-21 (local corpus: the four 2026-07-28 authorization spec pages + python-sdk docs/run/authorization.md + docs/client/identity-assertion.md + docs/client/oauth.md)"
```

## 1. Chapter Introduction

Chapter 04-02 ended with a working resource-server shell: `AuthSettings` advertising your issuer and scopes, Protected Resource Metadata published at the well-known path, a `TokenVerifier` stub returning `AccessToken | None`. Every `401` you now send correctly says *"I don't trust this request yet"* — but the trust decision itself is still `pass`.

This chapter is that decision. An access token arrives in the `Authorization: Bearer …` header; your job is to answer one question with engineering rigor: **did the issuer I pinned actually sign a token for me, for this caller, still valid, with the rights this action needs?** Get the order wrong and the attacker grades their own homework. Get the scope layer wrong and a read-only fleet grows an unguarded write path. Get identity propagation wrong and your server becomes a confused deputy forwarding other people's credentials.

We build the full stack: the validation checklist in its mandated order, algorithm pinning and JWKS rotation, scope mapping from `required_scopes` down to the per-action check inside a tool handler, the three-layer error model (401 / 403 / `-32021`), and both identity-propagation shapes — on-behalf-of and the SEP-990 enterprise identity assertion. Everything traces to the four authorization pages of the `2026-07-28` specification and the pinned Python SDK (`mcp` 2.4.0) authorization docs.

## 2. Learning Objectives

After completing this chapter you can:

1. Implement the resource-server token-validation checklist in the mandated order and explain what each skipped or reordered step buys an attacker.
2. Pin verification algorithms and operate JWKS correctly — `kid` selection, rotation re-fetch, issuer pinning — and name both `alg=none` and algorithm-confusion attacks.
3. Validate audience binding per RFC 8707 §2 and populate `AccessToken.resource` correctly for single- and multi-audience tokens, including the SDK's `validate_token_resource` behavior.
4. Distinguish `required_scopes` from `scopes_supported`, enforce per-action scopes inside tool handlers via `get_access_token()`, and design scopes that honor read-only-first.
5. Return the correct signal for each failure class — `401` with `WWW-Authenticate`, `403` with `insufficient_scope` and a `scope` parameter, `-32021` for capability problems — and drive the client-side step-up flow.
6. Implement both identity-propagation shapes: on-behalf-of token exchange, and SEP-990 enterprise identity assertion (ID-JAG) with its single-use, no-refresh-token discipline.
7. State and enforce the token-passthrough prohibition: an MCP server MUST NOT accept or transit tokens other than those issued for it.

## 3. Prerequisites

- Chapter 04-02 (you have an `AuthSettings`-configured server and know where Protected Resource Metadata lives).
- Season 03 tool engineering (tool handlers, `Context`, the fleet servers).
- Reading knowledge of JWT structure (header.payload.signature, base64url) — the lab rebuilds the verification primitive from scratch, so deep JWS experience is not assumed.

## 4. Theory: Detailed Explanation

### 4.1 The Validation Checklist and Its Order

The specification's token-handling section is three sentences of MUSTs (authorization spec, "Token Handling"): MCP servers, as OAuth 2.1 resource servers, **MUST** validate access tokens per OAuth 2.1 §5.2; **MUST** validate that tokens were issued specifically for them as audience per RFC 8707 §2; and on failure **MUST** respond per OAuth 2.1 §5.3 — invalid or expired tokens **MUST** receive HTTP `401`. Those MUSTs expand into a checklist with one non-negotiable property: **the signature is verified first**.

Here is the checklist in the mandated order, with the attack each step blocks:

| # | Check | What runs | If skipped or reordered, the attacker gains… |
|---|---|---|---|
| 1 | **Signature** | Verify the JWS signature with a key from *your pinned issuer's* JWKS, under *your pinned algorithm* | Nothing else is trustworthy: header and claims are attacker-authored bytes. Every decision made before this point is the attacker grading their own homework. |
| 2 | **Issuer (`iss`)** | `iss` equals the `issuer_url` you configured | Tokens from any other AS (or an attacker's lookalike) read as valid. |
| 3 | **Audience (`aud`)** | This server's canonical URL is among the audiences (RFC 8707 §2; RFC 7519 §4.1.3 makes audience verification a MUST for the application) | A token minted for a *different* resource server — validly signed by your AS — is replayed against you: cross-resource confusion. |
| 4 | **Expiry (`exp`)** | `exp` is in the future; `nbf` if present is past | Expired (or not-yet-valid) tokens pass. |
| 5 | **Scopes** | Required scopes present (the SDK's door check); per-action scopes checked in the handler | Over-authorization: a valid token for read-only use drives a write path. |
| 6 | **Identity** | `sub`/`client_id` extracted for audit and downstream propagation | Actions become anonymous; audit trails and on-behalf-of flows break. |

The order argument deserves precision, because it is the single most-attacked property of real verifiers. Until step 1 succeeds, *every claim is unsigned text*. If you check `exp` first, an attacker forges a far-future `exp` — your code spends its attention on a value the attacker wrote. If you check `iss` first, the attacker writes *your* issuer string into their token. If you check `aud` first, they write *your* URL. None of it matters to them, because the signature check that would fail was never reached — or was reached only for tokens whose forged claims already steered your logic. Signature-first is not a style preference; it is the difference between *evaluating statements from the trusted issuer* and *evaluating statements from whoever sent the token*.

The response rule closes the loop: invalid or expired token → **`401 Unauthorized`** with a `WWW-Authenticate` header (the spec's error table: "Authorization required or token invalid"); valid token, insufficient scope → **`403 Forbidden`** with `error="insufficient_scope"` and a `scope` parameter naming what the operation needs (§4.4 below).

### 4.2 Algorithm Pinning and JWKS

Two mechanisms make step 1 sound.

**Algorithm pinning.** The `alg` field in the JWT header tells the *signer* which algorithm produced the signature. A verifier that *lets the token choose* the verification algorithm has delegated a security decision to the attacker. Two canonical exploits (the JWT Best Current Practice, RFC 8725, exists largely because of them):

- **`alg: none`** — a token with no signature, accepted as valid by libraries that honored the header. Your `alg == "none"` rejection is necessary but *not sufficient* pinning.
- **Algorithm confusion** — the attacker flips `alg` to `HS256` and signs the token using the server's RSA **public** key as the HMAC shared secret. The public key is public; the verifier, asked for HMAC verification, treats it as the secret; the signature verifies. Nothing about JWKS protects you: the attack needs only a key you publish.

The fix is to pin the accepted algorithm(s) **server-side** — `algorithms=["RS256"]` (or whatever your AS actually uses) — and reject every token whose header names anything else. A `none` check plus header-driven verification is the exact half-measure quiz 04-03's code question dissects.

**JWKS — the JSON Web Key Set.** Your AS publishes its public keys at a well-known JWKS endpoint. Correct operation:

1. **Fetch from the pinned issuer.** The JWKS URL comes from *your* `issuer_url`'s discovery document — never from a URL inside the token (that is the attacker choosing their own keys).
2. **Select by `kid`.** Each token's header names the key id it was signed with; you pick the matching JWK.
3. **Handle rotation.** Key sets change. A token presenting an *unknown* `kid` means one of two things: the AS rotated its keys (re-fetch the key set — the correct response), or the token is garbage (reject after the re-fetch finds nothing). Caching the key set is fine; caching it *forever* strands every client at the first rotation.
4. **The key set is only meaningful relative to the `iss` you already trust** — pinning the issuer and pinning the JWKS are one decision.

A library like PyJWT's `PyJWKClient` implements 2 and 3 (it re-fetches on unknown `kid`); 1 and 4 remain yours: the JWKS URL is derived from your configured issuer, and the issuer claim is checked against the same configuration. The lab builds the primitive by hand first — `hmac`, `base64url`, the exact bytes that get signed — so that "verify the signature" is never magic.

### 4.3 Scope Mapping and the Read-Only-First Doctrine

Scopes are the least-privilege unit. The Python SDK (`mcp` 2.4.0) draws the line precisely, and it is the line the docs state outright: **"The SDK checks only `required_scopes`, so `add_note` checks for `notes:write` itself."**

- **`required_scopes`** — the door check. Every token must carry *all* of them or the request never reaches your handler. Enforced by the SDK.
- **`scopes_supported`** — the advertisement. What goes into Protected Resource Metadata and the `WWW-Authenticate` scope hints; what clients *request*. Not a gate. The SDK docs add a sizing rule: clients ask for **every** scope in `scopes_supported`, so keep it short — `required_scopes` ⊆ `scopes_supported`, and the gap is exactly the set of tools that must self-check.
- **Per-action scopes** — the handler's responsibility. Inside the tool: `get_access_token()` returns the `AccessToken` your verifier minted for this request; a write tool reads `.scopes` and refuses the action (surfacing a scope challenge to the client) when its scope is absent.

That third layer is where the read-only-first doctrine becomes enforceable code. The academy's rule — established here, binding through the capstone — is that **a write operation requires two independent gates**: the *scope* (a technical right, checked in the handler) *and* an *approval gate* (a human decision, checked before the action executes). A scope alone means the model (or an attacker who steered the model) can spend it; an approval alone means every write needs a human even when policy already allows automation. Together they are the bounded-autonomy contract your Season 09 supervisor and Season 10 capstone will enforce.

Scope *naming* is part of the design: `resource:action` pairs (`notes:read`, `notes:write`, `metrics:query`) read as capabilities, audit cleanly, and map one-to-one onto the tool matrix — which is exactly the table your threat model from 04-01 filled in.

### 4.4 Error Layering: 401, 403, and -32021

Three failure classes, three different signals, two different protocol layers. Mixing them is the classic integration bug.

| Failure | Signal | Layer | Shape |
|---|---|---|---|
| No/invalid/expired token | **HTTP `401 Unauthorized`** | Transport (HTTP) | `WWW-Authenticate: Bearer resource_metadata="…", error="invalid_token"` |
| Valid token, missing scope | **HTTP `403 Forbidden`** | Transport (HTTP) | `WWW-Authenticate: Bearer error="insufficient_scope", scope="notes:write"` |
| Request needs a client capability the client never declared | **JSON-RPC `-32021`** (`MissingRequiredClientCapability`) | Protocol (message body) | JSON-RPC error with `data.requiredCapabilities` |

The spec's error table assigns them: `401` — "Authorization required or token invalid"; `403` — "Invalid scopes or insufficient permissions"; `400` — "Malformed authorization request". The spec also **SHOULD**s a `scope` parameter into the `WWW-Authenticate` challenge — it may match `scopes_supported`, be a subset, or be a superset — and that parameter is what powers step-up.

`-32021` is deliberately *not* in this table. It is a JSON-RPC protocol error (verified in the spec schema: `MissingRequiredClientCapabilityError`, with `data.requiredCapabilities`) for a request that requires a client capability the client never declared — a *capability* problem reported in the message body, not an authorization failure reported in HTTP status. You met it in Season 02's MRTR chapter: a server requiring the elicitation capability answers an uncapable client with `-32021`, not with a 403. An auth failure mis-filed as `-32021` (or the reverse) confuses clients twice: once about what failed, and once about which recovery path applies.

**Step-up — the flow that ties 403 to scope design.** The spec's "Scope Challenge Handling" defines the client behavior: on a `403` whose `WWW-Authenticate` names `insufficient_scope`, the client re-runs the authorization flow requesting the **union** of its current scope and the challenged one — *union*, never replacement, so already-granted rights survive the step-up — and retries the request. The spec also fixes the *initial* scope-selection priority: (1) the `scope` parameter from the initial `401`'s `WWW-Authenticate` header, if provided; (2) otherwise all of `scopes_supported` from the Protected Resource Metadata (omitting the scope parameter if undefined). Least privilege is the framing: `scopes_supported` is the *minimal* set for basic functionality, and additional scopes arrive incrementally through step-up.

### 4.5 Identity Propagation and On-Behalf-Of

Two shapes move *who the user is* past the MCP boundary.

**On-behalf-of.** Your MCP server, holding a token for itself, needs to call an upstream API *as the user*, not as itself. The shape is OAuth token exchange (RFC 8693): the server presents its own token plus proof of the user to the AS, and receives a downstream token. The MCP specification constrains the *server's* side of any such flow with a rule this chapter has already quoted and that deserves its own enforcement note: **"MCP servers MUST NOT accept or transit any other tokens"** — the server accepts only tokens issued for *it*, and it passes nothing else through. Propagating identity means propagating *claims you validated* (subject, scopes) into new, correctly-issued credentials — never forwarding the user's raw token downstream. The confused-deputy chapter (04-06) shows what happens when this rule bends.

**Enterprise identity assertion (SEP-990).** An enterprise that already runs an IdP (Okta, Entra ID) moves the *who may reach what* decision there. The extension mints a short-lived JWT — the **ID-JAG** (Identity Assertion JWT Authorization Grant): a signed statement that *this user*, through *this client*, may reach *this MCP server*. Two authorities are in play, and telling them apart is most of understanding the flow: the **enterprise IdP** issues the ID-JAG (policy lives there; the SDK never talks to it), while the **MCP authorization server** — the same party as in any other flow — accepts it and mints the ordinary access token your verifier already knows how to check. From the MCP server's point of view nothing changes: it is still the resource server validating the same kind of token; `get_access_token().subject` reports the user the ID-JAG named.

The flow has two token requests, and *who makes each* is the exam-worthy detail:

1. **To the enterprise IdP** — the client trades the user's OIDC sign-in for the ID-JAG. This is an RFC 8693 token exchange, **entirely your IdP's API, and the SDK does not make it**. You do, inside one async callback (`fetch_id_jag(audience, resource)` in the SDK's provider shape).
2. **To the MCP authorization server** — the client presents the ID-JAG under the RFC 7523 `jwt-bearer` grant (`grant_type=urn:ietf:params:oauth:grant-type:jwt-bearer`, the ID-JAG as `assertion`). **This is the request the SDK makes.**

Discipline points that make the design safe: the ID-JAG is **single-use** (an AS accepting it tracks `jti` until `exp`; a fresh one is requested per exchange — that is the point, and caching them is a bug); it is **minutes-lived**, not session-lived; there is **no refresh token anywhere in the flow** — when the access token expires, the next `401` mints a fresh ID-JAG and exchanges again, and *that* is precisely the lever the IdP holds over continued access; the JWT header's `typ` must be `oauth-id-jag+jwt` (the profile's guard against replaying some other JWT as a grant); the ID-JAG's `client_id` claim must equal the pre-registered client (dynamic client registration **refuses** this grant unconditionally — an ID-JAG client cannot register itself into existence); and the AS side gates everything on `identity_assertion_enabled=True`, advertising `urn:ietf:params:oauth:grant-profile:id-jag` in its metadata when on.

## 5. Fundamental Concepts

| Term | Definition |
|---|---|
| Resource server | The MCP server's OAuth role: it validates tokens issued for it; it never issues them |
| Signature-first | The validation order rule: no claim is read as trusted input before the signature verifies under a pinned algorithm |
| Algorithm pinning | The verifier fixes accepted algorithms server-side; the token's `alg` header is input, never instruction |
| Algorithm confusion | Forging `alg: HS256` and signing with the RSA public key, which the verifier then uses as an HMAC secret |
| JWKS | The issuer's published public key set; selected by `kid`, re-fetched on rotation |
| RFC 8707 audience binding | Tokens are issued for a specific `resource`; a server accepts only tokens whose audience includes itself |
| `required_scopes` | The SDK's door check — every token must carry all of them (enforced) |
| `scopes_supported` | The advertisement — what clients request; not a gate |
| Per-action scope | The handler reads `get_access_token().scopes` and refuses the action when its scope is absent |
| Read-only-first | Writes need a scope **and** an approval gate — two independent controls |
| Step-up | On `403 insufficient_scope`, the client requests the **union** of current + challenged scopes and retries |
| `-32021` | JSON-RPC `MissingRequiredClientCapability` — a protocol capability error, not an authorization failure |
| On-behalf-of | The server exchanges its validated identity for a downstream token (RFC 8693); never token passthrough |
| ID-JAG (SEP-990) | Single-use, minutes-lived identity assertion the enterprise IdP signs; traded for an ordinary access token |
| Token passthrough prohibition | "MCP servers MUST NOT accept or transit any other tokens" |

## 6. Technical Architecture

Where this chapter's machinery sits in the request path:

```
            ┌──────────────────────── request path ────────────────────────┐
 Client ───►│ Authorization: Bearer eyJ…                                     │
            │   ┌────────────────────────── HTTP layer ──────────────────┐  │
            │   │ 401 (invalid/expired) · 403 (insufficient_scope)       │  │
            │   │ WWW-Authenticate: resource_metadata, scope hints       │  │
            │   └───────────────┬───────────────────────────────────────┘  │
            │                   ▼  SDK door: required_scopes                │
            │   ┌──────────── TokenVerifier.verify_token() ─────────────┐  │
            │   │ 1 signature (pinned alg, issuer's JWKS, kid)          │  │
            │   │ 2 iss == AuthSettings.issuer_url                      │  │
            │   │ 3 aud ∋ resource_server_url   (RFC 8707)              │  │
            │   │ 4 exp / nbf                                           │  │
            │   │   → AccessToken(client_id, scopes, subject,           │  │
            │   │               expires_at, resource)                    │  │
            │   └───────────────┬───────────────────────────────────────┘  │
            │                   ▼  handler: get_access_token()              │
            │   ┌──── per-action scope + approval gate (writes) ─────────┐ │
            │   └───────────────┬───────────────────────────────────────┘  │
            └───────────────────┼───────────────────────────────────────────┘
                                ▼  identity propagation (validated claims →
                                   new credentials; never raw tokens)
```

## 7. Internal Execution Details

**How the SDK calls your verifier.** `TokenVerifier` is a protocol with one async method: `verify_token` receives the raw token from the `Authorization` header and returns `AccessToken` if valid, `None` if not — "there is nothing else to implement" (SDK docs). `token_verifier=` and `auth=AuthSettings(...)` always travel together; pass one without the other and `MCPServer(...)` raises `ValueError` before serving. The verifier runs *per request*, on the transport path, before the JSON-RPC method dispatch — which is why its `None` return becomes the HTTP-layer `401` and never a JSON-RPC error.

**Where `AccessToken.resource` comes from.** The docs' example is explicit: the verifier "reports who the token was issued for (its `aud`) in `AccessToken.resource`." For a single-audience token that is `aud` itself. For a multi-audience token the rule from `AuthSettings`' guidance: **"If `aud` is a list, put the entry that equals `resource_server_url` in `resource`"** — never `aud[0]`, because nothing guarantees the first entry is you, and the wrong entry weakens exactly the downstream check that consumes it.

**`validate_token_resource`.** The `AuthSettings` field that refuses any token whose `AccessToken.resource` is not `resource_server_url`. Unset today it warns (`MCPDeprecationWarning`) and behaves as `False`; **3.0 makes `True` the default** for resource servers. Turn it on when your AS binds tokens to the `resource` the client requested (MCP clients always send it); leave it off when your AS uses its own audience identifiers (an Auth0 API identifier, an Entra application ID) and check `aud` in the verifier instead.

**What the SDK publishes for you.** The Protected Resource Metadata document (RFC 9728) is built straight from `AuthSettings` — `scopes_supported` lands in the metadata and in the `WWW-Authenticate` scope hints of `401`/`403` responses. The spec adds the server-side rule that `offline_access` **SHOULD NOT** appear in `WWW-Authenticate` scope or `scopes_supported` (refresh tokens are not a resource requirement), and the client-side rule that `required_scopes` is not auto-added — you must include in `scopes_supported` everything a client must request for your door check to pass.

**The step-up machinery.** A `403` with `error="insufficient_scope"` and `scope="notes:write"` is a machine-readable negotiation: the SDK client (and any spec-conformant client) re-runs the authorization flow with the union of granted + challenged scopes and retries. The union rule is what keeps step-up from de-escalating a session; the retry discipline is what keeps it from looping — one step-up per distinct challenge.

## 8. Diagrams

```
VALIDATION ORDER — why signature is first
   raw token:  header.payload.signature      ← ALL THREE are attacker bytes now
        │
        ▼  1. verify signature (pinned alg, pinned issuer's JWKS)
   ───────────────── trust boundary crossed ─────────────────
        │  2. iss?   3. aud ∋ me?   4. exp/nbf?   5. scopes   6. sub
        ▼
   AccessToken → door check (required_scopes) → handler (per-action)

JWKS ROTATION
  token(kid=k2) ──► cache has k1 only ──► re-fetch JWKS ──► k2 present ──► verify
                        │                                       └─ absent ──► reject
                        └── cache-forever = every client stranded at rotation

ERROR LAYERS
  HTTP 401 ─ invalid/expired      HTTP 403 ─ valid token, insufficient scope
            │                               │ + WWW-Authenticate: insufficient_scope, scope="…"
            ▼                               ▼
       re-authenticate                step-up: request UNION, retry
  JSON-RPC -32021 ─ client capability missing (protocol layer, body) — NOT an auth failure

SEP-990 (two authorities)
  User ──sign-in──► IdP ──ID-JAG(single-use, minutes)──► Client
  Client ──jwt-bearer grant──► MCP AS ──access token──► Client ──► MCP server
  (server sees only the ordinary access token; subject arrives via get_access_token())
```

## 9. Code Examples

### 9.1 The production verifier: signature first, pinned algorithm, JWKS by issuer

```python
"""A JWKS-verifying TokenVerifier — the shape 04-02 deferred to this chapter.

Stack: pyjwt (PyJWKClient handles kid selection + rotation re-fetch).
Everything the docs leave to you is here; everything else the SDK does.
"""
from __future__ import annotations

import jwt  # pyjwt
from mcp.server.auth.provider import AccessToken, TokenVerifier
from mcp.server.auth.settings import AuthSettings


class JwksTokenVerifier(TokenVerifier):
    """Verify RS256 access tokens from the pinned issuer.

    The order is the contract (§4.1): signature first, then claims.
    jwt.decode enforces exactly that when given pinned algorithms,
    ``audience`` and ``issuer`` together — claims are only trusted
    after the signature verifies under the algorithm WE pinned.
    """

    def __init__(self, issuer_url: str, resource_url: str) -> None:
        # JWKS URL derives from OUR pinned issuer — never from the token.
        self._issuer = issuer_url
        self._resource = resource_url
        # PyJWKClient fetches {issuer}/.well-known/jwks.json, selects by kid,
        # and re-fetches on unknown kid (rotation) — rules 1–3 of §4.2.
        self._jwks = jwt.PyJWKClient(f"{issuer_url}/.well-known/jwks.json")

    async def verify_token(self, token: str) -> AccessToken | None:
        try:
            key = self._jwks.get_signing_key_from_jwt(token).key
            claims = jwt.decode(
                token,
                key=key,
                algorithms=["RS256"],          # PINNED — the header's alg is
                audience=self._resource,        #         input, not instruction
                issuer=self._issuer,
            )
        except jwt.PyJWTError:
            return None  # bad signature, wrong alg, wrong iss/aud, expired — 401

        aud = claims.get("aud", [])
        audiences = aud if isinstance(aud, list) else [aud]
        # AuthSettings guidance: if aud is a list, the resource entry is the
        # one equal to resource_server_url — never aud[0] (§7).
        resource = next(
            (a for a in audiences if a == self._resource), None
        ) or self._resource

        return AccessToken(
            token=token,                        # the raw bearer (verified above)
            client_id=claims.get("client_id", "unknown"),
            scopes=claims.get("scope", "").split(),
            subject=claims["sub"],
            expires_at=claims["exp"],
            resource=resource,
        )
```

### 9.2 Scope mapping: the door, the advertisement, and the handler's own check

```python
"""required_scopes vs scopes_supported vs the handler check — the full split.

The SDK docs' own sentence is the design: "The SDK checks only
required_scopes, so add_note checks for notes:write itself."
"""
from mcp.server import MCPServer
from mcp.server.auth.middleware.auth_context import get_access_token
from mcp.server.auth.provider import AccessToken
from mcp.server.auth.settings import AuthSettings
from mcp.server.mcpserver import Context
from mcp.server.mcpserver.exceptions import ToolError

mcp = MCPServer(
    "notes",
    auth=AuthSettings(
        issuer_url="https://auth.example.com/",
        resource_server_url="https://notes.example.com/mcp",
        required_scopes=["notes:read"],               # the DOOR (SDK-enforced)
        scopes_supported=["notes:read", "notes:write"],  # the ADVERTISEMENT
        validate_token_resource=True,                 # 3.0 default; on now
    ),
    token_verifier=JwksTokenVerifier(
        "https://auth.example.com/", "https://notes.example.com/mcp"
    ),
)


@mcp.tool()
def add_note(text: str, ctx: Context) -> dict[str, str]:
    """Add a note — requires the notes:write scope (checked here, not at the door)."""
    # get_access_token() is a module-level function (a contextvar set per
    # request by the auth middleware) — import it, don't hunt for it on ctx.
    token: AccessToken | None = get_access_token()
    if token is None or "notes:write" not in token.scopes:
        # Valid token, insufficient scope: refuse the ACTION. The 403 +
        # insufficient_scope challenge naming notes:write is what the
        # transport layer sends; the handler's job is to not act.
        raise ToolError("notes:write scope required for add_note")
    return {"stored": text, "by": token.subject or "unknown"}   # audit + OBO
```

### 9.3 The SEP-990 client half: the callback you write, the request the SDK makes

```python
"""SEP-990 identity assertion: fetch_id_jag is YOUR code (RFC 8693
against the enterprise IdP); the jwt-bearer exchange is the SDK's.

Single-use discipline: a fresh ID-JAG per exchange. Never cache one.
"""
from __future__ import annotations

import httpx


async def fetch_id_jag(audience: str, resource: str) -> str:
    """Exchange the user's OIDC sign-in for an ID-JAG at the enterprise IdP.

    The SDK never talks to the IdP — this callback is the entire
    integration. RFC 8693 token exchange, requested token type
    urn:ietf:params:oauth:token-type:id-jag.
    """
    async with httpx.AsyncClient() as client:
        resp = await client.post(
            "https://idp.corp.example.com/token",
            data={
                "grant_type": "urn:ietf:params:oauth:grant-type:token-exchange",
                "subject_token": get_signed_in_user_id_token(),   # your session
                "subject_token_type": "urn:ietf:params:oauth:token-type:id_token",
                "requested_token_type": "urn:ietf:params:oauth:token-type:id-jag",
                "audience": audience,   # the MCP AS issuer (ID-JAG aud)
                "resource": resource,   # the MCP server (ID-JAG resource)
            },
        )
        resp.raise_for_status()
        return resp.json()["access_token"]  # the ID-JAG — single-use, minutes-lived
```

The SDK then presents it under RFC 7523 (`grant_type=urn:ietf:params:oauth:grant-type:jwt-bearer`, `assertion=<ID-JAG>`) and receives the ordinary access token — the one `verify_token` in 9.1 already validates. Inside a tool, `ctx.get_access_token().subject` reports the user the ID-JAG named; the server never saw the IdP, its signature, or the ID token.

## 10. Practical Engineering Scenarios

**Scenario — the fleet's write path.** monitoring-mcp grows a `restart_service` tool. Design: `required_scopes=["metrics:read"]` (the door every caller passes); `metrics:admin` in `scopes_supported` only; the handler checks `metrics:admin` **and** consults the approval gate (a human confirmation via elicitation-style input or the approval store Season 09 formalizes) before acting; every refusal names the needed scope so the client can step up. Two gates, per the doctrine — and the audit line records `subject`, scope presented, and the approval reference.

**Scenario — the multi-audience token from a shared AS.** One corporate AS issues tokens with `aud: ["https://notes.example.com/mcp", "https://metrics.example.com/mcp"]` (the AS's policy, not yours). The metrics verifier must find *its own* URL among the audiences — not take `aud[0]` — and `validate_token_resource` then refuses any token whose `AccessToken.resource` isn't the metrics server. This is exactly the flaw quiz 04-03 Q10(c) plants: a `resource` of `aud[0]` on a notes-first token makes the metrics server believe a metrics-scoped token was issued for it.

## 11. Common Mistakes

1. **Claims before signature.** Checking `exp`/`iss`/`aud` first — the reordering §4.1 dissects; every pre-signature decision reads attacker-authored text.
2. **Trusting the header's `alg`.** An `alg == "none"` rejection is not pinning; algorithm confusion signs right past it. Pin `algorithms=[...]` server-side.
3. **`aud[0]` as the resource.** Multi-audience tokens are legal; pick *your* entry, or `validate_token_resource` guards the wrong resource.
4. **Caching JWKS forever.** First rotation strands every client; unknown `kid` must trigger a re-fetch.
5. **JWKS URL from the token.** The key set is only meaningful relative to your pinned `iss` — an in-token URL is the attacker choosing their own keys.
6. **Assuming `scopes_supported` is enforced.** It is the advertisement; the door checks `required_scopes` only; write tools without a handler-side check are unguarded.
7. **Step-up as replacement.** The client requests the *union*; replacing the scope set de-escalates the session and breaks retries.
8. **`-32021` for auth failures.** It is the capability error; auth failures are `401`/`403` at the HTTP layer. Mis-filing breaks both recovery paths.
9. **Caching ID-JAGs.** They are single-use by design; a cached assertion is a replay vulnerability the `jti` tracking exists to close.
10. **Token passthrough "just for this one upstream."** The MUST NOT is absolute; on-behalf-of exists precisely so you never forward raw tokens.

## 12. Security Implications

- This chapter *is* the security chapter: every section is a control. The checklist order, pinning, audience binding, scope gating, and the passthrough prohibition are the resource-server trust boundary.
- **Auditability is a control.** `subject` + `client_id` + scopes + the approval reference on every action is what makes post-incident forensics possible; anonymous actions are unattributable by construction.
- **The approval gate is not optional for writes** in this academy's architecture — scope-only write paths are recorded as findings in the season project's security tests.
- **Key rotation is an operational security event**: pin the issuer, monitor JWKS changes, and treat an unknown-`kid` storm as a signal (rotation or attack — the logs should let you tell which).

## 13. Performance Considerations

- **JWKS caching is a latency win with a correctness cost** — cache with a short TTL and re-fetch on unknown `kid` (the correct-by-construction pattern PyJWKClient uses).
- **Symmetric vs asymmetric verification cost is negligible** at request rates; never choose `HS256` for performance across a trust boundary — shared secrets with the AS mean every compromise is bilateral.
- **`required_scopes` at the door is the cheap check** — it runs in the SDK before your handler; per-action checks run per tool call. Keep both; measure neither.
- **Step-up adds a full authorization round trip** — acceptable per distinct challenge, pathological if your scope design makes it routine (a signal that `required_scopes` is too narrow for the common path).

## 14. Engineering Trade-offs

| Decision | Wins | Costs |
|---|---|---|
| JWKS + pinned RS256 | Standard, rotatable, no shared secret | Key-set fetch path to operate; rotation discipline |
| Introspection (RFC 7662) instead of local JWT validation | Revocation is immediate | A network call per request; AS becomes the availability bottleneck |
| `validate_token_resource=True` now | 3.0-ready; strict RFC 8707 binding | Requires your AS to bind tokens to the client-sent `resource` |
| Broad `required_scopes` | Fewer step-ups | Least privilege erodes; door failures instead of per-action refusals |
| Narrow door + handler checks | Least privilege, precise step-up challenges | Every write tool carries its own enforcement code (the doctrine accepts this) |
| SEP-990 | Enterprise IdP owns policy; no consent screens; no refresh tokens to protect | Two authorities to operate; hand-provisioned clients only |

## 15. Official References

All MCP citations are the `2026-07-28` revision; SDK behavior is the pinned `mcp` 2.4.0. Spec pages verified 2026-12-21 via the official GitHub repository (`modelcontextprotocol/modelcontextprotocol`) because the docs site was unreachable from the authoring environment (the academy's standing convention; see `curriculum/research-references.md`).

- MCP authorization specification — Token Handling, Error Handling, Scope Challenge Handling: https://modelcontextprotocol.io/specification/2026-07-28/basic/authorization (repo: `docs/specification/2026-07-28/basic/authorization/index.mdx`)
- OAuth 2.1 (draft-ietf-oauth-v2-1-13) §5.2 token validation, §5.3 error handling: https://datatracker.ietf.org/doc/html/draft-ietf-oauth-v2-1-13
- RFC 8707 — Resource Indicators for OAuth 2.0 (§2 audience binding): https://www.rfc-editor.org/rfc/rfc8707
- RFC 7519 — JSON Web Token (claim semantics; §4.1.3 `aud`): https://www.rfc-editor.org/rfc/rfc7519
- RFC 8725 — JWT Best Current Practices (algorithm substitution, pinning): https://www.rfc-editor.org/rfc/rfc8725
- RFC 9728 — Protected Resource Metadata: https://www.rfc-editor.org/rfc/rfc9728
- RFC 8693 — Token Exchange (on-behalf-of; the ID-JAG exchange): https://www.rfc-editor.org/rfc/rfc8693
- RFC 7523 — JWT Authorization Grant (the `jwt-bearer` ID-JAG presentation): https://www.rfc-editor.org/rfc/rfc7523
- RFC 7662 — OAuth Token Introspection (the alternative to local JWT validation): https://www.rfc-editor.org/rfc/rfc7662
- Python SDK authorization docs (`TokenVerifier`, `AuthSettings`, `get_access_token()`, scope split): https://py.sdk.modelcontextprotocol.io/run/authorization/ (repo: `modelcontextprotocol/python-sdk`, `docs/run/authorization.md`)
- Python SDK identity assertion docs (SEP-990, ID-JAG, `fetch_id_jag`): https://py.sdk.modelcontextprotocol.io/client/identity-assertion/ (repo: `docs/client/identity-assertion.md`)
- SEP-990 — Enterprise-Managed Authorization: https://github.com/modelcontextprotocol/modelcontextprotocol/issues/990

## 16. Practical Exercises

Full set in `exercises/exercise-04-03.md`. Highlights:

1. **Build the primitive by hand** — HMAC JWT verification from stdlib (`hmac` + `base64url`), then break it three ways (forged `exp`, `alg` confusion, wrong audience) to watch the checklist order matter.
2. **The verifier against a fake AS** — a scripted issuer with rotating JWKS; your `JwksTokenVerifier` must survive the rotation mid-test.
3. **Debug: the reordered verifier** — the exact half-measure from quiz Q10, fixed.
4. **Design: the fleet's write path** — scopes + approval gate for `restart_service`, with the audit line specified.

## 17. Knowledge Review

1. **Q:** Why must the signature be verified before any claim is read? **A:** Until it verifies under a pinned algorithm, the header and claims are attacker-authored bytes — every pre-signature decision (exp, iss, aud) evaluates the attacker's own text; the attacker grades their own homework.
2. **Q:** What two attacks does header-driven algorithm selection enable? **A:** `alg: none` (an unsigned token accepted as valid) and algorithm confusion (`alg: HS256` signed with the RSA public key used as the HMAC secret). Fix: pin algorithms server-side.
3. **Q:** A token presents an unknown `kid`. Reject or re-fetch? **A:** Re-fetch the JWKS — the AS likely rotated; reject only if the fresh key set still lacks it. Caching forever strands clients at rotation.
4. **Q:** Who enforces `required_scopes`? Who checks `notes:write` on `add_note`? **A:** The SDK enforces `required_scopes` (the door); the handler checks `notes:write` itself via `get_access_token().scopes` — "the SDK checks only `required_scopes`."
5. **Q:** What does an MCP server see in the SEP-990 flow, and how does the user's identity reach a tool? **A:** An ordinary access token from its own AS (the server is still just the resource server — it never sees the ID-JAG); the user arrives as `get_access_token().subject`.

## 18. Chapter Examination

Take the closed-book quiz: `assessments/season-04/quizzes/quiz-04-03.md` (100 points, pass ≥ 80). Lab: `labs/season-04/lab-04-03-token-validation-and-scopes.ipynb`.
