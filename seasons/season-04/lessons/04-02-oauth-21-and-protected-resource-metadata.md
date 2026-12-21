# Chapter 04-02 — OAuth 2.1 and Protected Resource Metadata

```yaml
chapter_code: "04-02"
title: "OAuth 2.1 and Protected Resource Metadata"
season: "Season 04 — Advanced MCP, Security and Production"
estimated_time: "6–7 hours"
prerequisites:
  - "Season 04 chapter 04-01 (threat model; the 'no caller identity' open threat this chapter closes)"
  - "Seasons 02–03: 02-11-transports-stdio-and-streamable-http.md, 03-01-python-sdk-v2-architecture.md, 03-08-mcp-client-engineering.md"
  - "Season 03 project: seasons/season-03/season-project/monitoring-mcp/ (this chapter adds the resource-server half)"
sdk_versions:
  python_mcp: "2.4.0 (PyPI; Python 3.12)"
  pydantic: "v2"
  httpx: "client-side discovery walker"
spec_revision: "2026-07-28 (all MCP spec citations); OAuth 2.1 cited as draft-ietf-oauth-v2-1-13; RFCs by number"
exercise_file: "exercises/exercise-04-02.md"
quiz_file: "assessments/season-04/quizzes/quiz-04-02.md"
doc_verification_date: "2026-12-21 (local corpus: mcp-auth/ + mcp-spec/ + mcp-sdks/, official sources)"
```

## 1. Chapter Introduction

Chapter 04-01 left you with a threat model whose largest open row reads: *the HTTP endpoint has no caller identity*. Anyone who can route to `POST /mcp` can call `query_metrics`. This chapter closes that row with the mechanism the protocol itself prescribes: the MCP authorization model, built on OAuth 2.1 (draft -13) and RFC 9728 Protected Resource Metadata.

The design is more interesting than "add a login." An MCP client and an MCP server typically have **no prior relationship** — a user pastes a server URL into a host, and the host's client must figure out, from that URL alone, who issues credentials and how to get one. The spec's answer is a discovery chain with almost no human configuration: the server rejects an unauthenticated request with `401` plus a `WWW-Authenticate` header pointing at its Protected Resource Metadata; the metadata document names the authorization server(s); the client fetches the AS's own metadata, registers itself, and runs the OAuth 2.1 authorization-code flow with PKCE and a `resource` parameter. Every link in that chain is a normative requirement, and this chapter walks all of them, on the wire, against your own monitoring-mcp and a fake authorization server that runs entirely on localhost.

Two vocabulary warnings before we start. First, **OAuth 2.1 is a draft** — `draft-ietf-oauth-v2-1-13` — and this academy cites it with its version, never as an RFC. Second, **Dynamic Client Registration is deprecated** (2026-07-28, PR #2858): you will learn it because fleets in the wild still speak it, but the current registration path is Client ID Metadata Documents, and the migration is part of this chapter's engineering work.

**Sources used in this chapter** (local corpus, verified 2026-12-21): `mcp-auth/spec_auth_index.mdx` (Authorization overview), `mcp-auth/spec_auth_discovery.mdx` (AS discovery), `mcp-auth/spec_auth_client-reg.mdx` (Client registration), `mcp-auth/spec_auth_security.mdx` (Security considerations), `mcp-auth/rfc9728.txt` (Protected Resource Metadata), `mcp-auth/rfc7636.txt` (PKCE), `mcp-auth/rfc7519.txt` (JWT — claims used by tokens), `mcp-auth/oauth21-draft.html` (draft -13), `mcp-auth/py_run_authorization.md` (SDK server-side authorization), `mcp-spec/deprecated.mdx` (DCR deprecation registry).

## 2. Learning Objectives

By the end of this chapter you will be able to:

1. **State the MCP authorization model's protocol requirements exactly**: authorization is OPTIONAL; HTTP transports SHOULD conform; STDIO transports SHOULD NOT (credentials come from the environment).
2. **Recite the five numbered requirements** of the spec's Overview section verbatim, and map each to the component that must satisfy it (AS, client, server).
3. **Describe OAuth 2.1 (draft -13) as a delta on 2.0**: the grant-type set reduced to authorization code, client credentials, and refresh token; the Implicit and Resource Owner Credentials grants not specified; PKCE mandatory; strict redirect-URI matching.
4. **Serve and consume RFC 9728 Protected Resource Metadata**: name every field the spec defines (which are REQUIRED/OPTIONAL/RECOMMENDED), derive the well-known URI by path insertion, and validate a fetched document per §3.3.
5. **Implement the discovery chain**: 401 + `WWW-Authenticate: Bearer resource_metadata=...`, the two well-known fallback probes in order, the AS-metadata probe orders (with and without issuer path), and issuer validation per RFC 8414 §3.3.
6. **Choose and implement client registration correctly**: Client ID Metadata Documents as the current path, pre-registration for known relationships, DCR as deprecated legacy — and explain the AS-binding rules that make credentials issuer-specific.
7. **Wire the SDK's resource-server half** into monitoring-mcp: `TokenVerifier` + `AuthSettings`, the two routes the SDK publishes, and the 401/403 responses clients see — all offline against a fake AS.

## 3. Prerequisites

- **Season 04-01**: the threat model for monitoring-mcp, especially the B2 (transport) rows. This chapter implements the control for the "unauthenticated caller" family.
- **Season 03**: monitoring-mcp runnable (`make test` — 17 tests) and the fleet-client's `ServerSpec` shape from 03-08; the SDK's dual-era HTTP behavior from 03-01.
- **Software**: Python 3.12, `mcp` 2.4.0, `pydantic` v2, `httpx`, `pytest` + `anyio`, `uvicorn` (for real-socket runs). The fake AS in §9 uses only Starlette (bundled with the SDK) and the standard library — **no external identity provider, no paid APIs, everything offline**.
- **Mindset**: OAuth is three parties and four documents on the wire. Resist the urge to memorize flows; read every step below as an HTTP exchange you could capture.

## 4. Theory: Detailed Explanation

### 4.1 The MCP authorization model

The protocol's position on authorization is deliberately scoped (spec Authorization overview, 2026-07-28, § Protocol Requirements):

> Authorization is **OPTIONAL** for MCP implementations. When supported:
> - Implementations using an HTTP-based transport **SHOULD** conform to this specification.
> - Implementations using an STDIO transport **SHOULD NOT** follow this specification, and instead retrieve credentials from the environment.
> - Implementations using alternative transports **MUST** follow established security best practices for their protocol.

The roles are the standard OAuth triangle, renamed for MCP: a protected **MCP server** acts as an "OAuth 2.1 resource server"; an **MCP client** acts as an "OAuth 2.1 client"; the **authorization server** "is responsible for interacting with the user (if necessary) and issuing access tokens for use at the MCP server," and "may be hosted with the resource server or a separate entity" (ibid., § Roles). The SDK's server-side doc states the practical consequence for your code: over Streamable HTTP "your MCP server is an ordinary web service" — it "never signs anyone in and it never issues a token. It does one thing: look at the `Authorization` header on each request and decide whether the token in it is good" (`py_run_authorization.md`).

The Overview section then issues five numbered requirements (ibid., § Overview). Quoted precisely, because this chapter's exercises test you on them:

1. "Authorization servers **MUST** implement OAuth 2.1 with appropriate security measures for both confidential and public clients."
2. "Authorization servers and MCP clients **SHOULD** support OAuth Client ID Metadata Documents."
3. "Authorization servers and MCP clients **MAY** support the OAuth 2.0 Dynamic Client Registration Protocol ([RFC7591]). Note that Dynamic Client Registration is deprecated and retained for backwards compatibility with authorization servers that do not support Client ID Metadata Documents."
4. "MCP servers **MUST** implement OAuth 2.0 Protected Resource Metadata ([RFC9728]). MCP clients **MUST** use OAuth 2.0 Protected Resource Metadata for authorization server discovery."
5. "MCP authorization servers **MUST** provide at least one of the following discovery mechanisms: OAuth 2.0 Authorization Server Metadata ([RFC8414]), OpenID Connect Discovery 1.0. MCP clients **MUST** support both discovery mechanisms."

Note the asymmetry: requirement 5 forces clients to implement *both* AS-metadata formats even though a given AS needs only one. That asymmetry is why the discovery code in §9.3 probes multiple well-known URLs in a fixed order.

### 4.2 OAuth 2.1 (draft -13): the base, and its deltas

OAuth 2.1 is OAuth 2.0 with a decade of best current practice folded in. The draft's own compatibility statement is the whole story in one paragraph (draft-ietf-oauth-v2-1-13, §1.8):

> "OAuth 2.1 is compatible with OAuth 2.0 with the extensions and restrictions from known best current practices applied. Specifically, features not specified in OAuth 2.0 core, such as PKCE, are required in OAuth 2.1. Additionally, some features available in OAuth 2.0, such as the Implicit or Resource Owner Credentials grant types, are not specified in OAuth 2.1. Furthermore, some behaviors allowed in OAuth 2.0 are restricted in OAuth 2.1, such as the strict string matching of redirect URIs required by OAuth 2.1."

Concretely, the grant types the draft defines are exactly three: "authorization code", "client credentials, and", "refresh token" (§4) — plus an extension mechanism. The Implicit grant (tokens in front-channel responses) and the Resource Owner Password Credentials grant are gone. For MCP this matters directly: an AS that still offers ROPC to "simplify" automation is not an OAuth 2.1 AS, and requirement 1 above makes that a spec violation, not a style choice.

**PKCE is mandatory.** RFC 7636 defines the mechanism — a per-request `code_verifier` (43–128 characters of unreserved characters, §4.1), transformed into a `code_challenge` (`S256`: `BASE64URL-ENCODE(SHA256(ASCII(code_verifier)))`, §4.2) sent with the authorization request, and the verifier presented at the token endpoint (§4.5), so an intercepted authorization code cannot be redeemed without the verifier (§1, the interception attack). OAuth 2.1 then makes it unconditional: "Authorization servers MUST support the `code_challenge` and `code_verifier` parameters. Clients MUST use `code_challenge` and `code_verifier`" (draft -13, §4.1.1), and "An AS MUST reject requests without a `code_challenge` from public clients" (§4.1.2.1). MCP adds its own enforcement layer: "MCP clients MUST implement PKCE according to OAuth 2.1 Section 7.5.2 and MUST verify PKCE support before proceeding with authorization," and "MCP clients MUST use the `S256` code challenge method when technically capable"; if `code_challenge_methods_supported` is absent from AS metadata, the client "MUST refuse to proceed" (spec Authorization Security Considerations, § Authorization Code Protection, 2026-07-28).

### 4.3 RFC 9728: Protected Resource Metadata

The Protected Resource Metadata (PRM) document is the server's self-description: who may authorize access to it, and on what terms. RFC 9728 §2 defines the parameters; the ones that matter for MCP:

| Field | RFC 9728 status | Meaning |
|---|---|---|
| `resource` | **REQUIRED** | The protected resource's resource identifier — an https URL with no fragment (§1.2) |
| `authorization_servers` | OPTIONAL | JSON array of AS issuer identifiers (RFC 8414) usable with this resource; resources "MAY choose not to advertise some supported authorization servers" |
| `scopes_supported` | **RECOMMENDED** | Scope values usable in authorization requests; again, MAY be incomplete |
| `bearer_methods_supported` | OPTIONAL | Subset of `["header", "body", "query"]` (RFC 6750 §2.1–2.3) |
| `jwks_uri` | OPTIONAL | The resource's JWK Set (https only) |
| `resource_name` | RECOMMENDED (§2, human-readable) | Display name |
| `resource_documentation` / `resource_policy_uri` / `resource_tos_uri` | OPTIONAL | Docs / policy / ToS URLs |
| `resource_signing_alg_values_supported` | OPTIONAL | JWS algs for signed resource responses; "The value none MUST NOT be used" |
| `dpop_signing_alg_values_supported`, `dpop_bound_access_tokens_required`, `tls_client_certificate_bound_access_tokens`, `authorization_details_types_supported` | OPTIONAL | DPoP (RFC 9449), mTLS-bound tokens (RFC 8705), authorization details (RFC 9396) |

MCP tightens one point: the PRM document an MCP server serves "**MUST** include the `authorization_servers` field containing at least one authorization server" (spec AS Discovery, § Authorization Server Location, 2026-07-28) — RFC 9728 leaves the field OPTIONAL because "in some use cases, the set of authorization servers will not be enumerable"; MCP deployments are enumerable, so the field is always there.

**Where the document lives.** RFC 9728 §3: the metadata is published "at a URL formed by inserting a well-known URI string into the protected resource's resource identifier between the host component and the path and/or query components" — by default `/.well-known/oauth-protected-resource`. A server at `https://example.com/public/mcp` therefore publishes at `https://example.com/.well-known/oauth-protected-resource/public/mcp` (§3.1 shows exactly this construction, including the rule that "any terminating slash (/) following the host component MUST be removed before inserting").

**Validation.** RFC 9728 §3.3 gives two identity checks, both anti-impersonation (§7.3 spells the attack out — a malicious host publishing metadata that claims to describe someone else's resource):

- Well-known-fetched: "The `resource` value returned MUST be identical to the protected resource's resource identifier value into which the well-known URI path suffix was inserted." Mismatch ⇒ "the data contained in the response MUST NOT be used."
- Challenge-fetched: "If the protected resource metadata was retrieved from a URL returned by the protected resource via the `WWW-Authenticate` `resource_metadata` parameter, then the `resource` value returned MUST be identical to the URL that the client used to make the request to the resource server."

### 4.4 Discovery: from a bare URL to a token

The full chain, with every requirement sourced from `spec_auth_discovery.mdx` (2026-07-28):

**Step 1 — the 401.** An MCP server implementing discovery "MUST implement one of the following discovery mechanisms": the `WWW-Authenticate` header "under `resource_metadata` when returning `401 Unauthorized` responses, as described in RFC 9728 Section 5.1", or the well-known URI. RFC 9728 §5.1 defines the parameter: "`resource_metadata`: The URL of the protected resource metadata," carried in a Bearer challenge:

```http
HTTP/1.1 401 Unauthorized
WWW-Authenticate: Bearer resource_metadata=
  "https://resource.example.com/.well-known/oauth-protected-resource"
```

The MCP spec's own example adds scope guidance (spec Authorization overview, § Scope Selection Strategy):

```http
HTTP/1.1 401 Unauthorized
WWW-Authenticate: Bearer resource_metadata="https://mcp.example.com/.well-known/oauth-protected-resource",
                         scope="files:read"
```

**Step 2 — the well-known fallback.** "MCP clients MUST support both discovery mechanisms and use the resource metadata URL from the parsed `WWW-Authenticate` headers when present; otherwise, they MUST fall back to constructing and requesting the well-known URIs in the order listed above" (spec AS Discovery, § PRM Discovery Requirements). The order, verbatim from the spec:

1. "At the path of the server's MCP endpoint: `https://example.com/public/mcp` could host metadata at `https://example.com/.well-known/oauth-protected-resource/public/mcp`"
2. "At the root: `https://example.com/.well-known/oauth-protected-resource`"

**Step 3 — AS metadata.** MCP "uses the default `oauth-authorization-server` well-known URI suffix defined in RFC 8414 Section 3.1" and defines no application-specific suffix. Because issuer URLs come in two shapes, "MCP clients MUST attempt multiple well-known endpoints":

- Issuer **with** a path (`https://auth.example.com/tenant1`), in priority order:
  1. `https://auth.example.com/.well-known/oauth-authorization-server/tenant1` (RFC 8414 path insertion)
  2. `https://auth.example.com/.well-known/openid-configuration/tenant1` (OIDC path insertion)
  3. `https://auth.example.com/tenant1/.well-known/openid-configuration` (OIDC path appending)
- Issuer **without** a path (`https://auth.example.com`):
  1. `https://auth.example.com/.well-known/oauth-authorization-server`
  2. `https://auth.example.com/.well-known/openid-configuration`

**Step 4 — issuer validation.** "After retrieving a metadata document, MCP clients MUST validate it as required by RFC 8414 Section 3.3 … the `issuer` value in the document MUST be identical to the issuer identifier used to construct the well-known URL. If they differ, the client MUST NOT use the metadata. For example, a document fetched from `https://attacker.example/.well-known/oauth-authorization-server` that contains `"issuer": "https://honest.example"` MUST be rejected."

**Multiple authorization servers.** A PRM may list several; "the responsibility for selecting which authorization server to use lies with the MCP client, following the guidelines specified in RFC 9728 Section 7.6" — and each is independent: "clients MUST maintain separate registration state (client credentials, tokens) per authorization server and MUST NOT assume that credentials valid for one authorization server will be accepted by another" (spec AS Discovery, § Authorization Server Location).

### 4.5 Client registration: the current path and the deprecated one

"Before initiating the authorization flow, MCP clients MUST obtain a client ID through one of three registration mechanisms: Client ID Metadata Documents, pre-registration, or Dynamic Client Registration" (spec Authorization overview, § Client Registration). Clients supporting all options SHOULD use this priority (spec Client Registration, 2026-07-28): (1) pre-registered client information if available; (2) Client ID Metadata Documents if the AS advertises `client_id_metadata_document_supported`; (3) DCR if the AS exposes `registration_endpoint`; (4) prompt the user.

**Client ID Metadata Documents (current).** The client's `client_id` *is* an HTTPS URL pointing at a JSON document it hosts. Requirements (spec Client Registration, § Client ID Metadata Documents): the `client_id` URL "MUST use the 'https' scheme and contain a path component"; the metadata document "MUST include at least the following properties: `client_id`, `client_name`, `redirect_uris`"; and "clients MUST ensure the `client_id` value in the metadata matches the document URL exactly." On the AS side: it "SHOULD fetch metadata documents when encountering URL-formatted client_ids", "MUST validate that the fetched document's `client_id` matches the URL exactly", "MUST validate redirect URIs presented in an authorization request against those in the metadata document", and SHOULD cache respecting HTTP cache headers. The example document in the spec:

```json
{
  "client_id": "https://app.example.com/oauth/client-metadata.json",
  "client_name": "Example MCP Client",
  "client_uri": "https://app.example.com",
  "redirect_uris": ["http://127.0.0.1:3000/callback", "http://localhost:3000/callback"],
  "grant_types": ["authorization_code"],
  "response_types": ["code"],
  "token_endpoint_auth_method": "none"
}
```

Two properties are worth internalizing. Portability: "Client IDs based on Client ID Metadata Documents are portable across authorization servers, since they are self-hosted HTTPS URLs resolved by the authorization server on demand. No re-registration is needed when the authorization server changes" (ibid., § Authorization Server Binding). And the security page's warning: an AS fetching these documents "SHOULD consider Server-Side Request Forgery (SSRF) risks" — the fetch itself is a URL fetch driven by an untrusted party (spec Authorization Security Considerations, § Client ID Metadata Document Security).

**Dynamic Client Registration (deprecated).** The spec marks it plainly: "Dynamic Client Registration is deprecated as of protocol version `2026-07-28` (PR #2858). Under the feature lifecycle policy, it remains in the specification for at least twelve months after that revision's release before it becomes eligible for removal. New implementations should use Client ID Metadata Documents instead. This option remains available for backwards compatibility with authorization servers that do not support Client ID Metadata Documents" (spec Client Registration, § Dynamic Client Registration). The deprecated-features registry confirms the row: deprecated in `2026-07-28`, migration path Client ID Metadata Documents, earliest removal "First revision released on or after 2027-07-28" (`mcp-spec/deprecated.mdx`). Legacy interop notes that still matter if you must speak it: clients "MUST specify an appropriate `application_type` during Dynamic Client Registration" (`native` for desktop/CLI/localhost-hosted apps, `web` for remote browser apps), because omitting it defaults to `"web"` under OIDC and can conflict with native-style redirect URIs.

**Authorization Server Binding.** Whatever the mechanism, "clients … MUST associate those credentials with the specific authorization server that issued them, keyed by the authorization server's `issuer` identifier. When the authorization server changes … clients MUST NOT reuse client credentials from a different authorization server and MUST re-register with the new authorization server" (spec Client Registration, § Authorization Server Binding).

### 4.6 The `resource` parameter: audience binding (RFC 8707)

"MCP clients MUST implement Resource Indicators for OAuth 2.0 as defined in RFC 8707" — the parameter "MUST be included in both authorization requests and token requests", "MUST identify the MCP server that the client intends to use the token with", and "MUST use the canonical URI of the MCP server" (spec Authorization overview, § Resource Parameter Implementation). Canonical forms: `https://mcp.example.com/mcp`, `https://mcp.example.com`, `https://mcp.example.com:8443`, `https://mcp.example.com/server/mcp`. Invalid: `mcp.example.com` (missing scheme), `https://mcp.example.com#fragment`. Clients "SHOULD consistently use the form without the trailing slash" unless it is semantically significant, and "MUST send this parameter regardless of whether authorization servers support it."

Why this is load-bearing rather than ceremony: RFC 9728 §7.4 describes the attack it stops — "a malicious resource server (RS1) may be able to use the WWW-Authenticate header to get a client to request an access token with a scope used by a legitimate resource server (RS2), and after the client sends a request to RS1, then RS1 could reuse the access token at RS2." Audience-restricted tokens close that hole; the MCP security page makes the server-side duty explicit: "MCP servers MUST validate that tokens presented to them were specifically issued for their use" (spec Authorization Security Considerations, § Token Audience Binding and Validation). Chapter 04-03 implements that validation claim by claim.

### 4.7 Scopes: selection, challenges, step-up

The scope-selection priority order for the initial handshake (spec Authorization overview, § Scope Selection Strategy):

1. "Use `scope` parameter from the initial `WWW-Authenticate` header in the 401 response, if provided"
2. "If `scope` is not available, use all scopes defined in `scopes_supported` from the Protected Resource Metadata document, omitting the `scope` parameter if `scopes_supported` is undefined."

Three rules govern the challenge itself. Servers "SHOULD include a `scope` parameter in the `WWW-Authenticate` header … following the principle of least privilege and preventing clients from requesting excessive permissions." The challenged set has no assumed shape: "The scopes included in the `WWW-Authenticate` challenge MAY match `scopes_supported`, be a subset or superset of it, or an alternative collection that is neither a strict subset nor superset. Clients MUST NOT assume any particular set relationship … Clients MUST treat the scopes provided in the challenge as authoritative for the current operation." And `scopes_supported` "is intended to represent the minimal set of scopes necessary for basic functionality," with more requested incrementally via step-up.

**Step-up authorization** is the runtime half: a valid token meets an operation needing more scope; the server answers `403` with `error="insufficient_scope"` and `scope="..."` listing what the current operation needs (spec Authorization overview, § Scope Challenge Handling — servers SHOULD emit all required scopes in one challenge, not drip-feed them). The client computes "the union of the client's previously requested scope set and the scopes from the current challenge", re-authorizes, and retries "no more than a few times" (ibid., § Step-Up Authorization Flow). Servers, meanwhile, "MUST account for scope hierarchies, where a broader scope implies narrower ones, when deciding whether a token is sufficient for an operation."

Refresh tokens get one guardrail worth quoting: "MCP Servers (Protected Resources) SHOULD NOT include `offline_access` in WWW-Authenticate scope or Protected Resource Metadata `scopes_supported`, as refresh tokens are not a resource requirement" (spec Authorization overview, § Refresh Tokens).

### 4.8 Error layering: 401 / 403 / 400

The spec's error table (spec Authorization overview, § Error Handling): `401` Unauthorized — "Authorization required or token invalid"; `403` Forbidden — "Invalid scopes or insufficient permissions"; `400` Bad Request — "Malformed authorization request". The layering rule: **401 means "I don't know who you are"; 403 means "I know who you are, and that is not enough."** Invalid or expired tokens get 401; a valid token without the needed scope gets 403 plus the `insufficient_scope` challenge. This is the same transport-vs-protocol layering discipline from Season 02's error chapter, now applied to identity: the HTTP status carries the authz state; the JSON-RPC layer never sees a request that failed authz.

### 4.9 What the SDK gives you (and what it does not)

The Python SDK implements the resource-server half. `TokenVerifier` is "a protocol with one async method. `verify_token` gets the raw token from the `Authorization` header and returns an `AccessToken` if it's valid, `None` if it isn't. There is nothing else to implement." `AuthSettings` is "the public face of your resource server": `issuer_url` (the AS that issues your tokens), `resource_server_url` (the public URL of this MCP endpoint — "the SDK builds the Protected Resource Metadata URL from it"), `required_scopes` ("every token must carry all of them"), and `validate_token_resource` (refuse any token whose `AccessToken.resource` is not `resource_server_url`). "`token_verifier=` and `auth=` always travel together. Pass one without the other and `MCPServer(...)` raises a `ValueError`" (`py_run_authorization.md`).

With those set, the HTTP app gains a second route and a standard 401:

```text
/mcp
/.well-known/oauth-protected-resource/mcp
```

```http
HTTP/1.1 401 Unauthorized
WWW-Authenticate: Bearer resource_metadata="http://127.0.0.1:8000/.well-known/oauth-protected-resource/mcp"

{"error": "invalid_token", "error_description": "Authentication required"}
```

What the SDK does **not** give you: "a login page, a consent screen, or a token" — the AS is somebody else's product. And a warning that saves an afternoon: "None of this protects `stdio`. A pipe has no `Authorization` header, so `token_verifier` is never consulted there. A `stdio` server's security boundary is the process that launched it. The same goes for the in-memory `Client(mcp)` you use in tests: it connects straight to the server object and skips the HTTP layer, authorization included" (ibid.).

## 5. Fundamental Concepts

| Term | Definition |
|---|---|
| **Resource server (RS)** | OAuth role; in MCP, your server. Validates tokens; never issues them |
| **Authorization server (AS)** | OAuth role; issues tokens after user interaction. MAY be co-hosted with the RS |
| **Protected Resource Metadata (PRM)** | RFC 9728 JSON document at `/.well-known/oauth-protected-resource[/path]`; REQUIRED `resource` field; MCP adds a MUST on `authorization_servers` |
| **`resource_metadata` (WWW-Authenticate)** | RFC 9728 §5.1 challenge parameter pointing at the PRM document |
| **Resource identifier** | The RS's https URL, no fragment; the `resource` value everywhere (RFC 8707) |
| **AS metadata discovery** | RFC 8414 `/.well-known/oauth-authorization-server[/path]` (+ OIDC fallbacks); issuer must match exactly |
| **Client ID Metadata Document** | Current registration: `client_id` is an HTTPS URL to a JSON doc (`client_id`, `client_name`, `redirect_uris`) |
| **DCR (RFC 7591)** | Deprecated registration (2026-07-28); legacy interop only; migration: CIMD |
| **PKCE (RFC 7636)** | `code_verifier`/`code_challenge` pair binding the token request to the original client; S256 mandatory when capable |
| **`resource` parameter (RFC 8707)** | Audience binding in authorization + token requests; stops RS1→RS2 token replay |
| **Scope challenge** | `WWW-Authenticate` `scope=` value; authoritative for the current operation; no assumed relation to `scopes_supported` |
| **Step-up** | 403 `insufficient_scope` → re-authorize with the union of held + challenged scopes → retry (bounded) |
| **AS binding** | Client credentials are keyed by AS `issuer`; never reused across ASs |

## 6. Technical Architecture

The deployed shape this chapter produces — three parties, four documents, one localhost lab:

```
        ┌────────────────┐   1. POST /mcp (no token)        ┌──────────────────┐
        │  MCP client    │ ────────────────────────────────▶ │  monitoring-mcp  │
        │ (fleet-client) │ ◀──────────────────────────────── │  (resource server)│
        └───────┬────────┘   401 + WWW-Authenticate:         └────────┬─────────┘
                │             resource_metadata=…                    │
                │   2. GET /.well-known/oauth-protected-resource/mcp │
                │ ◀──── PRM: resource, authorization_servers, ───────┘
                │         scopes_supported, bearer_methods
                │
                │   3. GET /.well-known/oauth-authorization-server   ┌───────────────┐
                │ ─────────────────────────────────────────────────▶ │   fake AS     │
                │      (then /openid-configuration fallbacks)        │ (localhost)   │
                │ ◀──── AS metadata: issuer, authorization_endpoint, │               │
                │         token_endpoint, code_challenge_methods_    │               │
                │         supported: ["S256"], grant_types…          └───────┬───────┘
                │                                                          │
                │   4. registration: CIMD (client_id = https URL)          │
                │   5. authorize: code_challenge + resource + scope ────────┤
                │ ◀──── code (+ iss per RFC 9207)                         │
                │   6. token: code_verifier + resource ─────────────────▶ │
                │ ◀──── access_token                                       │
                │                                                          │
                │   7. POST /mcp  Authorization: Bearer <token>            │
                │ ──────────────────────────────────────────────────────▶ monitoring-mcp
                │ ◀──── JSON-RPC response (tools/call runs)                │
```

Two documents per party: the RS serves PRM; the AS serves its own metadata. The client's job is to walk from one to the other without trusting any unvalidated string — every fetched document is checked against the URL that produced it (§4.3, §4.4 step 4).

## 7. Internal Execution Details

The byte-level view of the discovery handshake, as captured between the fleet-client and monitoring-mcp with the fake AS from §9.1:

1. **Unauthenticated `POST /mcp`.** Body is a normal JSON-RPC request (`Mcp-Method: tools/list`). The SDK's auth middleware runs before the dispatcher; no `Authorization` header ⇒ it never reaches your handlers. The response is `401` with the `WWW-Authenticate` header of §4.9 — `resource_metadata` built from `AuthSettings.resource_server_url` by path insertion, plus `scope=` listing `required_scopes`.
2. **PRM fetch.** `GET /.well-known/oauth-protected-resource/mcp` returns the document the SDK builds from `AuthSettings`: `resource` (the exact `resource_server_url`), `authorization_servers: [issuer_url]`, `scopes_supported`, `bearer_methods_supported: ["header"]`. The client validates per RFC 9728 §3.3: the `resource` value must equal the URL it used to make the *original* request to the resource server (challenge-sourced rule).
3. **AS metadata probes.** The client takes the first (here only) issuer and tries the §4.4 step-3 URLs in order. Our fake AS serves the RFC 8414 form, so probe 1 hits. The client validates the document's `issuer` against the issuer used to build the URL — character for character; a trailing slash is a mismatch and a rejection.
4. **Registration.** In the lab the client is pre-registered (a static `client_id` + secret). In the wild this is where CIMD happens: the client sends `client_id=https://app.example.com/oauth/client-metadata.json`, and the AS fetches and validates the document before showing consent.
5. **Authorization request.** The client generates the PKCE pair, records the verifier with the expected issuer, and sends `response_type=code`, `client_id`, `redirect_uri`, `scope`, `resource=https://.../mcp`, `code_challenge`, `code_challenge_method=S256`, `state`. The AS authenticates the user (in the lab: instantly) and redirects back with `code`, `state`, and — per the spec's SHOULD — `iss` (RFC 9207), which the client compares to the recorded issuer before doing anything else, including with error responses ("on mismatch the client MUST NOT act on or display `error`, `error_description`, or `error_uri`", spec Authorization overview, § Authorization Response Validation).
6. **Token request.** `grant_type=authorization_code`, `code`, `redirect_uri`, `client_id` (+ client authentication), `code_verifier`, `resource`. The AS recomputes `S256(code_verifier)` and compares to the stored challenge; mismatch ⇒ `invalid_grant`. The response carries `access_token` (and optionally `refresh_token`).
7. **The retry.** The original request replays with `Authorization: Bearer <token>`. Now it reaches the dispatcher; `get_access_token()` inside handlers returns the `AccessToken` your verifier built. Every subsequent request carries the header — "authorization MUST be included in every HTTP request from client to server" (spec Authorization overview, § Token Requirements).

## 8. Diagrams

**The full flow, one page** (spec Authorization overview's sequence diagram, flattened):

```
User-Agent      Client                MCP Server (RS)           AS
    │             │  request, no token ──▶ │                      │
    │             │ ◀── 401 + resource_metadata + scope ──        │
    │             │  GET PRM ────────────▶ │                      │
    │             │ ◀── resource, authorization_servers           │
    │             │  GET AS metadata (probe order) ─────────────▶ │
    │             │ ◀── issuer, endpoints, PKCE support           │
    │             │  [registration: CIMD / pre-registered / DCR*]  │
    │  ◀──────── authorize: code_challenge + resource + scope     │
    │  user consents                                                │
    │  ──────── redirect: code + iss ──▶ │ (client validates iss)  │
    │             │  token: code + code_verifier + resource ─────▶ │
    │             │ ◀── access_token (+ refresh_token)             │
    │             │  request + Bearer ─▶ │  → dispatcher → tool   │
    (*) DCR deprecated 2026-07-28 — legacy interop only
```

**Well-known probe order (client-side, deterministic):**

```
PRM (resource server):                AS metadata (authorization server):
  1. WWW-Authenticate resource_metadata   issuer has path component?
     (authoritative when present)          yes → 1. /.well-known/oauth-authorization-server/<path>
  2. /.well-known/oauth-protected-resource/<mcp-path>    2. /.well-known/openid-configuration/<path>
  3. /.well-known/oauth-protected-resource               3. /<path>/.well-known/openid-configuration
                                          no  → 1. /.well-known/oauth-authorization-server
                                                2. /.well-known/openid-configuration
```

**Scope selection (initial handshake):**

```
401 challenge has scope=?
├── yes ──▶ request exactly those scopes          (rule 1)
└── no  ──▶ PRM has scopes_supported?
            ├── yes ──▶ request all of them       (rule 2)
            └── no  ──▶ omit the scope parameter  (rule 2, tail)
later: 403 insufficient_scope ──▶ union(held, challenged) ──▶ re-authorize ──▶ retry (bounded)
```

## 9. Code Examples

### 9.1 The fake authorization server (`fake_as.py`) — offline, PKCE-enforcing

```python
"""fake_as.py — a minimal OAuth 2.1 AS for offline labs.

Serves: RFC 8414 AS metadata, an authorization endpoint that stands in for
the user's consent, and a token endpoint that enforces PKCE (S256) and the
RFC 8707 resource parameter. No user database: consent is automatic.
"""
from __future__ import annotations

import base64
import hashlib
import secrets
import time
from typing import Any

from starlette.applications import Starlette
from starlette.requests import Request
from starlette.responses import JSONResponse, RedirectResponse
from starlette.routing import Route

ISSUER = "https://auth.lab.example.com"          # exact string; issuer comparison is exact
SCOPES_SUPPORTED = ["metrics:read", "metrics:write", "scans:read"]
CLIENTS: dict[str, dict[str, Any]] = {           # pre-registered clients (lab)
    "fleet-client": {"secret": "lab-secret", "redirect_uris": ["http://127.0.0.1:9900/callback"]}
}
LIVE_CODES: dict[str, dict[str, Any]] = {}       # code -> {challenge, client_id, redirect_uri, resource}
LIVE_TOKENS: dict[str, dict[str, Any]] = {}      # opaque token -> record


def _s256(verifier: str) -> str:
    digest = hashlib.sha256(verifier.encode("ascii")).digest()
    return base64.urlsafe_b64encode(digest).rstrip(b"=").decode("ascii")


async def as_metadata(_req: Request) -> JSONResponse:
    return JSONResponse({
        "issuer": ISSUER,
        "authorization_endpoint": f"{ISSUER}/authorize",
        "token_endpoint": f"{ISSUER}/token",
        "response_types_supported": ["code"],
        "grant_types_supported": ["authorization_code", "refresh_token"],
        "code_challenge_methods_supported": ["S256"],
        "scopes_supported": SCOPES_SUPPORTED,
        "token_endpoint_auth_methods_supported": ["client_secret_post"],
        "client_id_metadata_document_supported": True,
    })


async def authorize(req: Request) -> RedirectResponse:
    p = req.query_params
    client = CLIENTS.get(p.get("client_id", ""))
    if client is None or p.get("redirect_uri") not in client["redirect_uris"]:
        return RedirectResponse(f"{ISSUER}/error?error=invalid_client", status_code=302)
    if p.get("code_challenge_method") != "S256" or not p.get("code_challenge"):
        return RedirectResponse(  # OAuth 2.1 draft-13 §4.1.2.1: reject without PKCE
            f"{p['redirect_uri']}?error=invalid_request", status_code=302)
    code = secrets.token_urlsafe(32)
    LIVE_CODES[code] = {
        "challenge": p["code_challenge"],
        "client_id": p["client_id"],
        "redirect_uri": p["redirect_uri"],
        "resource": p.get("resource", ""),          # RFC 8707: bind the code to its audience
        "scope": p.get("scope", ""),
    }
    sep = "&" if "?" in p["redirect_uri"] else "?"
    return RedirectResponse(f"{p['redirect_uri']}{sep}code={code}&iss={ISSUER}", status_code=302)


async def token(req: Request) -> JSONResponse:
    form = await req.form()
    code = str(form.get("code", ""))
    record = LIVE_CODES.pop(code, None)             # codes are single-use
    client = CLIENTS.get(str(form.get("client_id", "")))
    if record is None or client is None or str(form.get("client_secret", "")) != client["secret"]:
        return JSONResponse({"error": "invalid_grant"}, status_code=400)
    verifier = str(form.get("code_verifier", ""))
    if not verifier or _s256(verifier) != record["challenge"]:
        return JSONResponse({"error": "invalid_grant"}, status_code=400)
    if str(form.get("resource", "")) != record["resource"]:
        return JSONResponse({"error": "invalid_target"}, status_code=400)
    access = secrets.token_urlsafe(32)
    LIVE_TOKENS[access] = {
        "client_id": record["client_id"],
        "scope": record["scope"],
        "resource": record["resource"],
        "exp": int(time.time()) + 300,
        "sub": "lab-user",
    }
    return JSONResponse({"access_token": access, "token_type": "Bearer",
                         "expires_in": 300, "scope": record["scope"]})


app = Starlette(routes=[
    Route("/.well-known/oauth-authorization-server", as_metadata),
    Route("/authorize", authorize),
    Route("/token", token, methods=["POST"]),
])
```

### 9.2 monitoring-mcp as a resource server (`server_auth.py`)

```python
"""server_auth.py — the SDK's resource-server half, wired to monitoring-mcp.

TokenVerifier is the whole integration surface: one async method, token in,
AccessToken | None out. AuthSettings makes the SDK publish RFC 9728 metadata
and answer unauthenticated requests with the discovery 401.
"""
from __future__ import annotations

from typing import Any

from mcp.server import MCPServer
from mcp.server.auth.middleware.auth_context import get_access_token
from mcp.server.auth.provider import AccessToken, TokenVerifier
from mcp.server.auth.settings import AuthSettings

from monitoring_mcp.db import connect

# The verifier the fake AS's tokens can satisfy. A production verifier checks
# a JWT signature against the AS's JWKS (chapter 04-03) or calls RFC 7662
# introspection; the shape — AccessToken | None — is identical.
TOKENS: dict[str, dict[str, Any]] = {}   # populated by the lab fixture from fake_as.LIVE_TOKENS


class TableTokenVerifier(TokenVerifier):
    async def verify_token(self, token: str) -> AccessToken | None:
        record = TOKENS.get(token)
        if record is None or record["exp"] < __import__("time").time():
            return None
        return AccessToken(
            token=token,
            client_id=record["client_id"],
            scopes=record["scope"].split() or [],
            expires_at=record["exp"],
            resource=record["resource"],          # RFC 8707 audience; checked below
            subject=record["sub"],
            claims={"iss": "https://auth.lab.example.com"},
        )


auth = AuthSettings(
    issuer_url="https://auth.lab.example.com",
    resource_server_url="http://127.0.0.1:8200/mcp",   # exact URL clients connect to
    required_scopes=["metrics:read"],
    scopes_supported=["metrics:read", "metrics:write", "scans:read"],
    validate_token_resource=True,   # refuse tokens whose resource != resource_server_url
)

mcp = MCPServer("monitoring", auth=auth, token_verifier=TableTokenVerifier())


@mcp.tool()
async def whoami() -> str:
    """Report the caller the auth middleware authenticated (lab proof)."""
    token = get_access_token()
    if token is None:                       # never None over HTTP with auth on;
        return "anonymous"                  # always None over stdio / in-memory
    return f"{token.subject} (scopes: {' '.join(token.scopes)})"


if __name__ == "__main__":
    mcp.run(transport="streamable-http", host="127.0.0.1", port=8200)
```

Run it and the app serves exactly two MCP-related routes: `/mcp` and `/.well-known/oauth-protected-resource/mcp`. `curl -i http://127.0.0.1:8200/mcp` now returns the 401 of §4.9 — the discovery chain's step 1, live.

### 9.3 The discovery walker (`discovery.py`) — the client-side chain, by hand

```python
"""discovery.py — walk 401 → PRM → AS metadata with every validation the spec demands.

Plain httpx; point `mcp_url` at any MCP server. This is the code the SDK's
OAuthClientProvider runs for you — written out so the chain has no magic.
"""
from __future__ import annotations

from urllib.parse import urlparse

import httpx


class DiscoveryError(RuntimeError):
    pass


def _well_known_prm(url: str) -> str:
    """RFC 9728 §3.1: insert /.well-known/oauth-protected-resource after the host."""
    parsed = urlparse(url)
    path = parsed.path.lstrip("/")
    suffix = "/.well-known/oauth-protected-resource" + (f"/{path}" if path else "")
    return f"{parsed.scheme}://{parsed.netloc}{suffix}"


async def discover(mcp_url: str, client: httpx.AsyncClient) -> dict[str, str]:
    # Step 1: the 401 challenge. A server may answer 200 (no auth) — then nothing to do.
    resp = await client.post(mcp_url, content=b"{}",
                             headers={"Accept": "application/json, text/event-stream"})
    challenge = resp.headers.get("www-authenticate", "")
    if resp.status_code != 401 or "resource_metadata=" not in challenge:
        raise DiscoveryError(f"no authorization challenge at {mcp_url} (status {resp.status_code})")

    # Step 2: PRM — from the header if present, else the two well-known probes in order.
    prm_url = challenge.split('resource_metadata="')[1].split('"')[0]
    prm_resp = await client.get(prm_url)
    if prm_resp.status_code != 200:
        prm_resp = await client.get(_well_known_prm(mcp_url))
    if prm_resp.status_code != 200:
        raise DiscoveryError("no protected resource metadata at header URL or well-known path")
    prm = prm_resp.json()

    # Step 3: RFC 9728 §3.3 — the resource MUST match the URL we used to call the RS.
    if prm.get("resource") != mcp_url:
        raise DiscoveryError(
            f"PRM impersonation guard: resource={prm.get('resource')!r} != {mcp_url!r}")

    # Step 4: AS metadata — RFC 8414 first, OIDC fallbacks, issuer validated exactly.
    issuer = prm["authorization_servers"][0]
    parsed = urlparse(issuer)
    probes: list[str]
    if parsed.path and parsed.path != "/":
        probes = [
            f"{parsed.scheme}://{parsed.netloc}/.well-known/oauth-authorization-server{parsed.path}",
            f"{parsed.scheme}://{parsed.netloc}/.well-known/openid-configuration{parsed.path}",
            f"{issuer.rstrip('/')}/.well-known/openid-configuration",
        ]
    else:
        probes = [
            f"{parsed.scheme}://{parsed.netloc}/.well-known/oauth-authorization-server",
            f"{parsed.scheme}://{parsed.netloc}/.well-known/openid-configuration",
        ]
    for probe in probes:
        as_resp = await client.get(probe)
        if as_resp.status_code == 200:
            break
    else:
        raise DiscoveryError(f"no AS metadata for issuer {issuer}")

    as_meta = as_resp.json()
    if as_meta.get("issuer") != issuer:      # RFC 8414 §3.3: identical or reject
        raise DiscoveryError(
            f"AS metadata issuer mismatch: {as_meta.get('issuer')!r} != {issuer!r}")

    # Step 5: refuse an AS that does not advertise PKCE (spec security page).
    if "S256" not in as_meta.get("code_challenge_methods_supported", []):
        raise DiscoveryError("authorization server does not support PKCE S256 — refusing")

    return {
        "resource": prm["resource"],
        "issuer": as_meta["issuer"],
        "authorization_endpoint": as_meta["authorization_endpoint"],
        "token_endpoint": as_meta["token_endpoint"],
        "scopes": " ".join(prm.get("scopes_supported", [])),
    }
```

### 9.4 The PKCE pair, per RFC 7636 (`pkce.py`)

```python
"""pkce.py — the two values OAuth 2.1 makes mandatory, generated per §4.1–4.2."""
from __future__ import annotations

import base64
import hashlib
import secrets


def make_pkce_pair() -> tuple[str, str]:
    """Return (code_verifier, code_challenge) using S256.

    RFC 7636 §4.1: 32 octets of CSPRNG output, base64url-encoded, yields the
    minimum-length (43-char) verifier. §4.2: S256 is
    BASE64URL-ENCODE(SHA256(ASCII(code_verifier))). A fresh pair per request.
    """
    verifier = base64.urlsafe_b64encode(secrets.token_bytes(32)).rstrip(b"=").decode("ascii")
    digest = hashlib.sha256(verifier.encode("ascii")).digest()
    challenge = base64.urlsafe_b64encode(digest).rstrip(b"=").decode("ascii")
    return verifier, challenge
```

## 10. Practical Engineering Scenarios

**Scenario A — monitoring-mcp behind a real IdP.** The lab's fake AS is replaced by Keycloak: `issuer_url` becomes the realm's issuer (copy the exact string from its `/.well-known/oauth-authorization-server` — trailing slash included, because issuer comparison is character-for-character), `resource_server_url` becomes the public `https://mcp.internal.example.com/mcp`, and the verifier swaps its table for JWKS validation (04-03). Nothing else in monitoring-mcp changes: the SDK still publishes the PRM and answers 401/403; that isolation is the point of the RS/AS split.

**Scenario B — multi-tenant authorization.** The platform team wants monitoring-mcp to accept tokens from two ASs (internal and a partner's). The PRM's `authorization_servers` array lists both; the *client* picks per RFC 9728 §7.6; your verifier must now accept two issuers and reject everything else — and your fleet-client must keep "separate registration state (client credentials, tokens) per authorization server" because credentials do not transfer.

**Scenario C — migrating a DCR fleet.** Your Season 03-era tooling auto-registered clients via RFC 7591. DCR's deprecation (2026-07-28) puts that on a clock: earliest removal at the first revision released on or after 2027-07-28. The migration is mechanical — host a Client ID Metadata Document per client at an HTTPS URL, switch `client_id` to that URL, confirm the AS advertises `client_id_metadata_document_supported` — and the payoff is portability: CIMD client IDs work across ASs without re-registration.

## 11. Common Mistakes

1. **Treating the 401 as an error to surface.** The 401-with-`resource_metadata` is the protocol working as designed — the client's job is to follow it, not to log a failure and stop.
2. **Normalizing the issuer before comparing.** Issuer validation is exact string comparison (RFC 8414 §3.3; the spec's § Authorization Response Validation even forbids case folding, default-port elision, and trailing-slash normalization for `iss`). `https://auth.example.com/` ≠ `https://auth.example.com`.
3. **Assuming the challenged scopes relate to `scopes_supported`.** "Clients MUST NOT assume any particular set relationship" — request what the challenge says, not what the metadata lists.
4. **Skipping the `resource` parameter** because the AS ignores it. Clients "MUST send this parameter regardless of whether authorization servers support it"; it is the audience binding that stops cross-RS token replay (RFC 9728 §7.4).
5. **Serving PRM at the root when the MCP endpoint has a path.** The well-known URL is derived by path insertion; a server at `/mcp` that serves metadata only at the bare root breaks the fallback probe order for clients that never saw the header.
6. **Building new integrations on DCR.** It is deprecated; the spec says new implementations should use Client ID Metadata Documents. Learn DCR to interoperate, not to build.
7. **Expecting auth on stdio or in-memory tests.** "A pipe has no `Authorization` header" — the verifier is never consulted there; tests that pass in-process prove nothing about your HTTP authz.

## 12. Security Implications

Every requirement in this chapter traces to a named attack. PKCE: authorization-code interception and injection (RFC 7636 §1; draft -13 §4.1.2). The `resource` parameter + audience validation: the RS1→RS2 replay (RFC 9728 §7.4) and the token-passthrough family the security page forbids — "MCP servers MUST only accept tokens specifically intended for themselves" (spec Authorization Security Considerations, § Access Token Privilege Restriction). Issuer validation on both metadata documents: impersonation (RFC 9728 §7.3) and mix-up attacks (RFC 9207 §1, mitigated by the `iss` check). The PKCE-support refusal rule: an AS that cannot do PKCE cannot satisfy requirement 1 (OAuth 2.1). And the SSRF note on metadata fetching — "Clients SHOULD take appropriate precautions against SSRF attacks, such as blocking requests to internal IP address ranges" (RFC 9728 §7.7) — is chapter 04-06's subject arriving early: discovery makes *your client* fetch attacker-influenceable URLs. Communication security is settled by the base: "All authorization server endpoints MUST be served over HTTPS. All redirect URIs MUST be either `localhost` or use HTTPS" (spec Authorization Security Considerations, § Communication Security).

## 13. Performance Considerations

Discovery is a cold-start cost, not a per-request cost. Budget it: one 401, one PRM fetch, one-to-three AS-metadata probes, one registration (CIMD adds an AS-side fetch of the client's document — cache it, respecting HTTP cache headers), one browser round trip, one token request. RFC 9728 §7.10 blesses HTTP caching for metadata documents (`Cache-Control` with `max-age`), and §5.2 lets a server signal changed metadata with a fresh challenge — so clients may cache aggressively and re-validate on challenge. Steady state is one header check plus your verifier's cost: a table lookup in the lab; a cached-JWKS signature verification in production (04-03 measures it). The step-up retry bound ("no more than a few times") is also a performance control: an unbounded step-up loop is a self-inflicted DoS on your AS.

## 14. Engineering Trade-offs

- **Embedded AS vs. external AS.** The SDK still accepts `auth_server_provider=` to embed a full AS in your server, but "it predates the AS/RS separation that the MCP authorization spec is built around. New servers should not reach for it" (`py_run_authorization.md`). External wins on the threat model (token theft from the RS does not leak signing keys), at the cost of one more deployed component.
- **Opaque tokens vs. JWTs.** Opaque + introspection (RFC 7662) revokes instantly and keeps crypto in one place; JWTs validate locally with zero AS load but need key rotation discipline (04-03). The verifier's shape is the same either way.
- **CIMD vs. pre-registration.** CIMD scales to unknown clients but requires the client to host an HTTPS document and the AS to fetch it (an SSRF surface to manage); pre-registration is trivially safe but does not survive fleet growth. The spec's priority order — pre-registered first if you have it — encodes exactly this.
- **Strict scope challenges vs. broad `scopes_supported`.** Broad metadata means every client asks for everything (the SDK doc warns: "clients ask for **every** scope in it"); narrow metadata plus step-up means more round trips but least privilege by default. The spec's design (minimal `scopes_supported`, incremental step-up) picks the second; your UX budget decides how far you follow.
- **Fake AS in tests vs. contract tests against a real IdP.** The fake AS keeps CI offline and deterministic but proves only what it implements. Keep both: the fake for the chain's logic, a small contract suite against a staging IdP for the real-world metadata quirks (issuer strings with paths, OIDC-only discovery).

## 15. Official References

All URLs accessed 2026-12-21. MCP spec pages are the 2026-07-28 revision; OAuth 2.1 is cited as draft -13; RFCs by number.

1. MCP Specification — Authorization (overview): https://modelcontextprotocol.io/specification/2026-07-28/basic/authorization — protocol requirements, the five numbered requirements, scope selection, step-up, resource parameter, token usage.
2. MCP Specification — Authorization Server Discovery: https://modelcontextprotocol.io/specification/2026-07-28/basic/authorization/authorization-server-discovery — PRM discovery mechanisms, well-known probe order, AS metadata probe orders, issuer validation.
3. MCP Specification — Client Registration: https://modelcontextprotocol.io/specification/2026-07-28/basic/authorization/client-registration — Client ID Metadata Documents, pre-registration, DCR (deprecated) and its constraints, AS binding.
4. MCP Specification — Authorization Security Considerations: https://modelcontextprotocol.io/specification/2026-07-28/basic/authorization/security-considerations — PKCE enforcement, audience binding, mix-up, open redirection, SSRF in metadata fetching.
5. MCP Specification — Deprecated features registry: https://modelcontextprotocol.io/specification/2026-07-28/deprecated — DCR deprecation row (2026-07-28, PR #2858, migration to CIMD).
6. RFC 9728 — OAuth 2.0 Protected Resource Metadata: https://datatracker.ietf.org/doc/html/rfc9728 — §2 fields, §3.1 well-known insertion, §3.3 validation, §5.1 WWW-Authenticate, §7.3–§7.10 security considerations.
7. RFC 8414 — OAuth 2.0 Authorization Server Metadata: https://datatracker.ietf.org/doc/html/rfc8414 — AS metadata format, §3.1 well-known URIs, §3.3 issuer validation.
8. RFC 7636 — Proof Key for Code Exchange (PKCE): https://datatracker.ietf.org/doc/html/rfc7636 — the interception attack, §4.1–4.2 verifier/challenge construction.
9. RFC 8707 — Resource Indicators for OAuth 2.0: https://datatracker.ietf.org/doc/html/rfc8707 — the `resource` parameter and audience binding.
10. RFC 9207 — Authorization Server Issuer Identification: https://datatracker.ietf.org/doc/html/rfc9207 — the `iss` response parameter and mix-up mitigation.
11. RFC 7591 — OAuth 2.0 Dynamic Client Registration (deprecated in MCP): https://datatracker.ietf.org/doc/html/rfc7591 — legacy interop only.
12. OAuth 2.1 (draft): https://datatracker.ietf.org/doc/html/draft-ietf-oauth-v2-1-13 — §1.8 compatibility, §4 grant types, §4.1.1 PKCE mandate.
13. OAuth Client ID Metadata Document (draft): https://datatracker.ietf.org/doc/html/draft-ietf-oauth-client-id-metadata-document-00 — the current registration mechanism.
14. RFC 6750 — OAuth 2.0 Bearer Token Usage: https://datatracker.ietf.org/doc/html/rfc6750 — the Bearer scheme, §3 the WWW-Authenticate challenge.
15. Python SDK — Server authorization: https://py.sdk.modelcontextprotocol.io/run/authorization/ (`py_run_authorization.md`) — `TokenVerifier`, `AuthSettings`, the two routes, the stdio warning.
16. Python SDK repository: https://github.com/modelcontextprotocol/python-sdk

## 16. Practical Exercises

Work `exercises/exercise-04-02.md`. You will stand up the fake AS and the hardened monitoring-mcp, drive the discovery walker against them, break the chain in four specified ways (bad issuer, missing PKCE, wrong `resource`, PRM impersonation) and prove the walker refuses each, migrate a DCR client to a Client ID Metadata Document, and design the scope set for the fleet with a step-up budget. One exercise is a debugging task: a client that loops forever on 401s.

## 17. Knowledge Review

1. **Q: What are the three protocol requirements for authorization, and which transport is told NOT to use the spec?**
   **A:** Authorization is OPTIONAL. When supported: HTTP-based transports SHOULD conform to the authorization spec; STDIO transports SHOULD NOT follow it and instead retrieve credentials from the environment; alternative transports MUST follow established security best practices for their protocol (spec Authorization overview, § Protocol Requirements, 2026-07-28).
2. **Q: Which two of the five numbered requirements are MUSTs that fall on the MCP server and client respectively?**
   **A:** Requirement 4: "MCP servers MUST implement OAuth 2.0 Protected Resource Metadata (RFC9728). MCP clients MUST use OAuth 2.0 Protected Resource Metadata for authorization server discovery." Requirement 5's client half: "MCP clients MUST support both discovery mechanisms" (RFC 8414 and OIDC Discovery).
3. **Q: What did OAuth 2.1 (draft -13) remove, and what did it make mandatory?**
   **A:** It does not specify the Implicit and Resource Owner Password Credentials grant types (leaving authorization code, client credentials, and refresh token), and it requires PKCE: authorization servers MUST support `code_challenge`/`code_verifier`, clients MUST use them, and an AS MUST reject requests without a `code_challenge` from public clients. It also requires strict string matching of redirect URIs.
4. **Q: A client receives a 401 with no `WWW-Authenticate` header. What MUST it do, and in what order?**
   **A:** Fall back to constructing the well-known URIs: first the path-inserted form (`/.well-known/oauth-protected-resource/<mcp-path>`), then the root form (`/.well-known/oauth-protected-resource`). If both fail, abort or use pre-configured values. (The spec: clients MUST support both mechanisms and use the header's URL when present.)
5. **Q: Why does the fake AS return `invalid_target` when the token request's `resource` differs from the authorization request's?**
   **A:** The code binds the issued authorization code to the `resource` it was requested for (RFC 8707), so the minted token's audience matches the client's stated target. A mismatch means the client is trying to redeem a code for a different audience — the RS1→RS2 replay shape — and the AS refuses. MCP clients MUST send `resource` in both requests regardless of AS support.

## 18. Chapter Examination

The graded assessment for this chapter is `assessments/season-04/quizzes/quiz-04-02.md`. It tests the numbered requirements verbatim, the discovery chain's probe orders and validation rules, OAuth 2.1's deltas, the CIMD/DCR distinction with the deprecation date, and the audience-binding rationale — under the rule that governs this season: every answer cites its source (spec page + revision, RFC number, or draft version).

Chapter 04-03 goes one layer down the same wire: the token itself. You will validate JWTs claim by claim — signature first, then `iss`, `aud`, `exp` — pin algorithms against the `alg=none` family, map scopes to tool-level authorization, and propagate the caller's identity to the database.
