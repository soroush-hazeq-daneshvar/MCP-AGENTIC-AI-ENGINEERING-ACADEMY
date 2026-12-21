# Architecture 02 — The MCP Authorization Flow

> Season 04 architecture reference · Spec revision: **`2026-07-28`**, authorization pages (`basic/authorization/*`) · RFCs cited by number · OAuth 2.1 cited as **draft -13** · Corpus verification: **2026-12-21**
> Companion lessons: 04-02 (discovery and metadata), 04-03 (token validation, scopes, identity). This document is the wire-level reference both lessons and the season project build against.

---

## 1. Roles and the protocol requirements

Three parties, in OAuth 2.1's own vocabulary (Authorization overview, `2026-07-28`):

- The **MCP server** is a **resource server**: it accepts and responds to protected resource requests using access tokens. It never signs anyone in and never issues a token.
- The **MCP client** is a **client**: it makes protected resource requests on behalf of a resource owner.
- The **authorization server (AS)** issues the tokens. Its implementation details are beyond the scope of the specification; it may be hosted with the resource server or be a separate entity.

The protocol requirements, quoted exactly:

> Authorization is **OPTIONAL** for MCP implementations. When supported:
> - Implementations using an HTTP-based transport **SHOULD** conform to this specification.
> - Implementations using an STDIO transport **SHOULD NOT** follow this specification, and instead retrieve credentials from the environment.
> - Implementations using alternative transports **MUST** follow established security best practices for their protocol.

The overview then fixes the normative floor (its numbered requirements):

1. Authorization servers **MUST** implement OAuth 2.1 with appropriate security measures for both confidential and public clients.
2. Authorization servers and MCP clients **SHOULD** support OAuth Client ID Metadata Documents.
3. Authorization servers and MCP clients **MAY** support the OAuth 2.0 Dynamic Client Registration Protocol (RFC 7591) — **deprecated**, retained for backwards compatibility.
4. MCP servers **MUST** implement OAuth 2.0 Protected Resource Metadata (RFC 9728); MCP clients **MUST** use it for authorization server discovery.
5. MCP authorization servers **MUST** provide at least one AS-discovery mechanism (RFC 8414 Authorization Server Metadata, or OpenID Connect Discovery 1.0); MCP clients **MUST** support **both** mechanisms.

Two consequences an infrastructure engineer should note immediately: your MCP server never hosts a login page (that is the AS's job, and the SDK's `auth_server_provider=` embedded-AS path predates the AS/RS separation — new servers should not reach for it), and a stdio server is *not* an OAuth participant at all — its security boundary is the process that launched it.

---

## 2. Protected Resource Metadata discovery — the exact sequence

This is the sequence from the Authorization Server Discovery page (`2026-07-28`), which the season's labs reproduce message-for-message.

**Step 0 — the unauthenticated request.** The client attempts an MCP request without a token.

**Step 1 — the 401 challenge.** The server responds `401 Unauthorized`. Servers **MUST** implement one of two discovery mechanisms:

1. **`WWW-Authenticate` header** (RFC 9728 §5.1): the `resource_metadata` URL in the challenge. Servers **SHOULD** also include a `scope` parameter (RFC 6750 §3) so the client knows what to ask for:

   ```http
   HTTP/1.1 401 Unauthorized
   WWW-Authenticate: Bearer resource_metadata="https://mcp.example.com/.well-known/oauth-protected-resource",
                            scope="files:read"
   ```

2. **Well-known URIs** (RFC 9728), in this probe order:
   - path-inserted first: a server at `https://example.com/public/mcp` hosts metadata at `https://example.com/.well-known/oauth-protected-resource/public/mcp`
   - then the root: `https://example.com/.well-known/oauth-protected-resource`

Clients **MUST** support both mechanisms: use the `resource_metadata` URL from the parsed header when present, otherwise fall back to constructing and probing the well-known URIs in the listed order. If neither probe finds metadata, the client aborts or uses pre-configured values.

**Step 2 — the PRM document.** The server returns its Protected Resource Metadata. The Python SDK builds it from `AuthSettings`:

```json
{
  "resource": "http://127.0.0.1:8000/mcp",
  "authorization_servers": ["https://auth.example.com/"],
  "scopes_supported": ["notes:read"],
  "bearer_methods_supported": ["header"]
}
```

The document **MUST** include `authorization_servers` with at least one AS. Multiple ASes may be listed; selecting among them is the client's job (RFC 9728 §7.6), and client identifiers are unique per AS — clients **MUST** keep separate registration state per AS and **MUST NOT** assume credentials transfer (RFC 6749 §2.2).

**Step 3 — AS metadata discovery.** MCP uses the default `oauth-authorization-server` well-known suffix from RFC 8414 §3.1. To interoperate with both OAuth and OIDC discovery, clients **MUST** attempt multiple endpoints:

- Issuer **with** path component (`https://auth.example.com/tenant1`), in priority order:
  1. `https://auth.example.com/.well-known/oauth-authorization-server/tenant1`
  2. `https://auth.example.com/.well-known/openid-configuration/tenant1`
  3. `https://auth.example.com/tenant1/.well-known/openid-configuration`
- Issuer **without** path component (`https://auth.example.com`):
  1. `https://auth.example.com/.well-known/oauth-authorization-server`
  2. `https://auth.example.com/.well-known/openid-configuration`

**Step 4 — issuer validation.** After retrieval, the client **MUST** validate the metadata per RFC 8414 §3.3 (or OIDC Discovery §4.3): the document's `issuer` **MUST** be identical to the issuer identifier used to construct the well-known URL. A document fetched from `https://attacker.example/.well-known/oauth-authorization-server` that contains `"issuer": "https://honest.example"` **MUST** be rejected.

```text
 client                         MCP server (RS)                    AS
   │  POST /mcp (no token)          │                              │
   ├───────────────────────────────▶│                              │
   │  401 + WWW-Authenticate:       │                              │
   │  Bearer resource_metadata=...  │                              │
   │◀───────────────────────────────┤                              │
   │  [no header? probe /.well-known/oauth-protected-resource[/mcp]]
   │  GET resource_metadata URL     │                              │
   ├───────────────────────────────▶│                              │
   │  PRM: authorization_servers, scopes_supported                │
   │◀───────────────────────────────┤                              │
   │  GET /.well-known/oauth-authorization-server[...]            │
   ├─────────────────────────────────────────────────────────────▶│
   │  AS metadata (issuer MUST match the URL)                    │
   │◀─────────────────────────────────────────────────────────────┤
   │  ... OAuth 2.1 authorization-code flow (§4–§6) ...           │
   │  POST /mcp  Authorization: Bearer <token>                     │
   ├───────────────────────────────▶│                              │
   │  MCP response                  │                              │
   │◀───────────────────────────────┤                              │
```

```mermaid
sequenceDiagram
    participant C as Client
    participant M as MCP Server (Resource Server)
    participant A as Authorization Server
    C->>M: MCP request without token
    M-->>C: 401 Unauthorized (WWW-Authenticate: resource_metadata[, scope])
    alt resource_metadata in header
        C->>M: GET resource_metadata URI
        M-->>C: Protected Resource Metadata (authorization_servers)
    else fallback probing
        C->>M: GET /.well-known/oauth-protected-resource/mcp
        alt not found
            C->>M: GET /.well-known/oauth-protected-resource
        end
        M-->>C: Protected Resource Metadata
    end
    C->>A: GET AS metadata (RFC 8414 / OIDC well-known, in priority order)
    A-->>C: AS metadata (issuer MUST match the well-known URL)
    Note over C,A: OAuth 2.1 authorization-code flow with PKCE
    C->>A: Token request
    A-->>C: Access token
    C->>M: MCP request with Authorization: Bearer
    M-->>C: MCP response
```

---

## 3. Client registration — current vs deprecated

Before initiating the flow, MCP clients **MUST** obtain a client ID through one of three mechanisms (Client Registration, `2026-07-28`). Clients supporting all options **SHOULD** use this priority order:

1. **Pre-registration** — existing relationship; static credentials.
2. **Client ID Metadata Documents (CIMD)** — when the AS advertises `client_id_metadata_document_supported: true` in its metadata.
3. **Dynamic Client Registration (DCR)** — only as a fallback, when the AS exposes `registration_endpoint`.
4. Otherwise: prompt the user for client information.

**Client ID Metadata Documents are the current path.** The client hosts a JSON document at an HTTPS URL, and that URL *is* its `client_id`. Key requirements: the `client_id` URL **MUST** use the `https` scheme and contain a path component; the document **MUST** include at least `client_id`, `client_name`, `redirect_uris`; the `client_id` value **MUST** match the document URL exactly. ASes **MUST** validate the fetched document's `client_id` matches the URL and **MUST** validate redirect URIs presented in authorization requests against the document. Example document:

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

**Dynamic Client Registration is deprecated.** The registry is explicit: DCR (RFC 7591) is **Deprecated as of `2026-07-28`** (PR #2858); it remains in the specification for at least twelve months after that revision's release before becoming eligible for removal; **new implementations should use Client ID Metadata Documents instead**; the option remains for backwards compatibility with ASes that do not support CIMD. Teach it as legacy interop — and expect the exam to ask for the migration path, not the DCR dance.

One more binding rule: clients that persist credentials (pre-registered or DCR-obtained) **MUST** associate them with the specific AS that issued them, keyed by its `issuer`; when the AS changes, they **MUST NOT** reuse credentials from a different AS and **MUST** re-register. CIMD client IDs are portable across ASes (the AS resolves the URL on demand) — no re-registration needed.

---

## 4. The authorization request — PKCE, `resource`, `iss`

Three protections ride on the authorization-code request itself. All three are client-side **MUST**s, and all three exist because Boundary E (client ↔ AS) is hostile:

**PKCE (RFC 7636) — mandatory.** MCP clients **MUST** implement PKCE per OAuth 2.1 §7.5.2 and **MUST** verify PKCE support before proceeding. Clients **MUST** use the `S256` code challenge method when technically capable (OAuth 2.1 §4.1.1). Because OAuth 2.1 and PKCE define no discovery mechanism for PKCE support, clients rely on AS metadata: if `code_challenge_methods_supported` is absent, the client **MUST** refuse to proceed. ASes providing OIDC Discovery **MUST** include `code_challenge_methods_supported` in their metadata. (The Python SDK surfaces this as an `OAuthError` saying the server "does not advertise PKCE with S256"; `assume_pkce_support` exists only for ASes that support PKCE but don't list it.)

**The `resource` parameter (RFC 8707) — audience binding.** MCP clients **MUST** implement Resource Indicators: the `resource` parameter **MUST** be included in both authorization and token requests, **MUST** identify the MCP server the token is for, and **MUST** use the canonical URI form (RFC 8707 §2). Valid: `https://mcp.example.com/mcp`, `https://mcp.example.com:8443`. Invalid: `mcp.example.com` (no scheme), `https://mcp.example.com#fragment`. Clients **MUST** send it regardless of whether the AS supports it, and the no-trailing-slash form is preferred for interoperability.

**The `iss` parameter (RFC 9207) — mix-up defense.** Before redirecting the user-agent, the client **MUST** record the `issuer` from the selected AS's validated metadata, associated with the same per-request record as the PKCE verifier (and `state`, if used). ASes **SHOULD** include `iss` in authorization responses, including error responses, and **MUST** advertise it via `authorization_response_iss_parameter_supported: true`. On receiving the response, clients **MUST** apply RFC 9207 §2.4:

| `authorization_response_iss_parameter_supported` | `iss` in response | Client action |
|---|---|---|
| `true` | present | Compare to the recorded issuer (simple string comparison, RFC 3986 §6.2.1) |
| `true` | absent | Reject the response |
| `false` or absent | present | Compare to the recorded issuer |
| `false` or absent | absent | Proceed |

The comparison is deliberately dumb: clients **MUST NOT** apply scheme/host case folding, default-port elision, trailing-slash, or percent-encoding normalization before comparing. On mismatch, the client **MUST NOT** act on or display `error`, `error_description`, or `error_uri` — a mismatched error response is itself an attack channel. A future revision is expected to upgrade `iss` from **SHOULD** to **MUST**; emitting and validating it now eases that transition.

---

## 5. Token presentation and validation

**Client side.** Access token handling **MUST** conform to OAuth 2.1 §5 "Resource Requests": the token goes in the `Authorization` request header field (`Authorization: Bearer <access-token>`), authorization **MUST** be included in every HTTP request, and access tokens **MUST NOT** be included in the URI query string. Clients **MUST NOT** send tokens other than ones issued by the MCP server's AS.

**Server side.** The MCP server, as a resource server, **MUST** validate access tokens as described in OAuth 2.1 §5.2, and **MUST** validate that tokens were issued specifically for it as the intended audience (RFC 8707 §2). If validation fails, respond per OAuth 2.1 §5.3: invalid or expired tokens **MUST** receive `HTTP 401`. Servers **MUST** only accept tokens valid for their own resources and **MUST NOT** accept or transit any other tokens — token passthrough is forbidden, and if the server calls upstream APIs it uses a *separate* token from the upstream AS.

Refresh tokens are a client-side concern: clients that want them **MUST** keep them confidential in transit and storage, **SHOULD** include `refresh_token` in their `grant_types`, **MAY** request `offline_access` when the AS metadata lists it, and **MUST NOT** assume issuance. Servers (as protected resources) **SHOULD NOT** include `offline_access` in `WWW-Authenticate` scope or `scopes_supported` — refresh tokens are not a resource requirement.

---

## 6. Scope-gated tools

Scopes are the authorization model's unit of work, and the spec is precise about who decides what:

**What the server advertises.** `scopes_supported` in the PRM represents the minimal set of scopes necessary for basic functionality; additional scopes are requested incrementally through step-up. The Python SDK splits this into `required_scopes` (every token must carry all of them — the SDK enforces this) and `scopes_supported` (advertised but optional — the SDK does not enforce them, your tool does).

**What the challenge says.** The scopes in a `WWW-Authenticate` challenge **MAY** match `scopes_supported`, be a subset or superset, or neither; clients **MUST NOT** assume any set relationship and **MUST** treat the challenged scopes as authoritative for the current operation. When re-authorizing, clients **SHOULD** include the challenged scopes alongside previously granted scopes (the union rule — see step-up below).

**How clients choose initially** (priority order): use the `scope` parameter from the initial 401's `WWW-Authenticate` if provided; otherwise use all of `scopes_supported` from the PRM (omitting `scope` if undefined). Least privilege is the framing: request only what the intended operations need.

**What happens at runtime when scopes are insufficient.** The server **SHOULD** respond with `HTTP 403 Forbidden` (RFC 6750 §3.1) and a `WWW-Authenticate` header carrying `error="insufficient_scope"`, `scope="..."` (the minimum scopes needed for *this* operation), `resource_metadata` (for consistency with 401 responses), and an optional `error_description`:

```http
HTTP/1.1 403 Forbidden
WWW-Authenticate: Bearer error="insufficient_scope",
                         scope="files:write",
                         resource_metadata="https://mcp.example.com/.well-known/oauth-protected-resource",
                         error_description="File write permission required for this operation"
```

Servers **SHOULD** include *all* scopes required for the current operation in a single challenge — challenging incrementally forces multiple authorization round-trips for one operation. Servers **MUST** account for scope hierarchies (a broader scope implies narrower ones) when deciding whether a token is sufficient.

**Action-time checks are yours.** The SDK checks `required_scopes` on every request and hands you the verified token in any handler via `get_access_token()` — the same object your verifier built: `client_id`, `scopes`, `subject`, `expires_at`, extra claims. Per-tool rules ("this tool additionally requires `metrics:write`") are a `scopes` check inside the tool. Connection-time gating alone is not enough: the token is per-request, so the check is per-tool-call.

---

## 7. Step-up authorization

When a client with a valid token hits `insufficient_scope`, the spec defines the recovery flow:

1. **Parse** the error information from the response or `WWW-Authenticate` header.
2. **Determine required scopes** as the **union** of the client's previously requested scope set and the current challenge — previously granted permissions are preserved.
3. **Initiate (re-)authorization** with the determined scope set.
4. **Retry the original request** with the new authorization — "no more than a few times"; if it still fails, treat it as a permanent authorization failure.

Clients **SHOULD** implement retry limits and **SHOULD** track scope-upgrade attempts to avoid repeated failures for the same resource/operation combination. Clients acting on behalf of a user **SHOULD** attempt the flow; `client_credentials` clients **MAY** attempt it or abort immediately. In the Python SDK, `BrowserAuth` reopens the browser when a request needs more scopes; the identity-assertion path runs the same union logic against the challenge.

---

## 8. The error layering — HTTP 401/403 vs JSON-RPC `-32021`

MCP over Streamable HTTP has two error channels, and authorization failures live in exactly one of them. Getting the layering right is a Season 03 skill (03-09) applied to a Season 04 concern.

**Channel 1 — the HTTP layer (transport).** The authorization spec's error table is HTTP-native:

| Status | Usage |
|---|---|
| `401 Unauthorized` | Authorization required or token invalid |
| `403 Forbidden` | Invalid scopes or insufficient permissions |
| `400 Bad Request` | Malformed authorization request |

These fire **before JSON-RPC is consulted** — nothing is parsed and no tool runs. The response body **MAY** be a JSON-RPC error response with no `id`. The Python SDK's behavior is the reference implementation: no token → `401` with `WWW-Authenticate: resource_metadata=...` and `error="invalid_token"`; a token the verifier returned `None` for → the same `401`; a valid token missing a required scope → `403` with `scope="..."` telling the client what to ask for.

**Channel 2 — the JSON-RPC layer (protocol).** Inside a `200` (or as the body of a `400`), errors carry codes from the spec's partition: `-32000` to `-32019` is legacy/implementation-defined; **`-32020` to `-32099` is reserved for the specification**, which defines exactly three:

| Code | Name | Pairs with |
|---|---|---|
| `-32020` | `HeaderMismatch` | HTTP `400` |
| `-32021` | `MissingRequiredClientCapability` | HTTP `400` |
| `-32022` | `UnsupportedProtocolVersion` | HTTP `400` |

`-32021` is the instructive example of the *other* kind of error: a request that requires a client capability the client did not declare in `io.modelcontextprotocol/clientCapabilities` gets `-32021` (with `data.requiredCapabilities` listing what's missing) **and** `HTTP 400 Bad Request` — the JSON-RPC error and the HTTP status are two views of one protocol-contract violation.

**The layering rule for authorization:** authentication and authorization failures are **HTTP-layer** facts — `401`/`403` (plus `400` for malformed auth requests), with `WWW-Authenticate` challenges, before dispatch. The spec defines **no** JSON-RPC error code for authorization failures, and implementations **MUST NOT** mint codes in the reserved `-32020`..`-32099` sub-range for their own purposes. A scope denial that arrives as a JSON-RPC application error inside a `200` is a layering bug: intermediaries (load balancers, gateways, policy engines) route and enforce on HTTP status and headers, not on bodies. The mirrored-header design makes this explicit — intermediaries **MUST** return HTTP errors for validation failures and are not required to produce JSON-RPC bodies at all.

---

## 9. Sequence diagrams — the full flow

```text
 User-Agent      Client            MCP Server (RS)        AS
 (browser)                                     │           │
     │             │  MCP request, no token     │           │
     │             ├───────────────────────────▶│           │
     │             │  401 + WWW-Authenticate:    │           │
     │             │  resource_metadata, scope   │           │
     │             │◀───────────────────────────┤           │
     │             │  GET resource_metadata      │           │
     │             ├───────────────────────────▶│           │
     │             │  PRM (authorization_servers)│          │
     │             │◀───────────────────────────┤           │
     │             │  GET AS well-known (RFC 8414/OIDC)      │
     │             ├───────────────────────────────────────▶│
     │             │  AS metadata (issuer checked)          │
     │             │◀───────────────────────────────────────┤
     │             │  [client ID: CIMD / pre-reg / DCR-deprecated]        │
     │             │  generate PKCE verifier+challenge (S256)              │
     │             │  record expected issuer; include resource=canonical URI│
     │  authorization URL + code_challenge + resource       │            │
     │◀────────────┤                                          │            │
     │  user signs in / consents                              │            │
     │───────────────────────────────────────────────────────────────────▶│
     │  redirect to callback: code + iss                      │            │
     │────────────▶│  validate iss vs recorded issuer (RFC 9207)          │
     │             │  token request: code + code_verifier + resource       │
     │             ├──────────────────────────────────────────────────────▶│
     │             │  access token (+ refresh token)                       │
     │             │◀──────────────────────────────────────────────────────┤
     │             │  MCP request: Authorization: Bearer <token>          │
     │             ├───────────────────────────▶│                        │
     │             │  MCP response              │                        │
     │             │◀───────────────────────────┤                        │
```

```mermaid
sequenceDiagram
    participant B as User-Agent (Browser)
    participant C as Client
    participant M as MCP Server (Resource Server)
    participant A as Authorization Server
    C->>M: MCP request without token
    M->>C: 401 + WWW-Authenticate (resource_metadata, scope)
    C->>M: GET Protected Resource Metadata
    M-->>C: PRM: authorization_servers, scopes_supported
    C->>A: GET AS metadata (RFC 8414 / OIDC, priority order)
    A-->>C: AS metadata (issuer MUST match well-known URL)
    alt Client ID Metadata Documents
        Note over C,A: client_id is an HTTPS URL; AS fetches and validates the document
    else Pre-registered
        Note over C: use existing client_id (issuer-bound)
    else DCR (deprecated 2026-07-28)
        C->>A: POST /register
        A-->>C: client credentials
    end
    Note over C: PKCE S256 · record issuer · resource = canonical URI
    C->>B: open browser with authorization URL
    B->>A: authorization request (code_challenge, resource)
    A-->>B: redirect with authorization code + iss
    B-->>C: callback (code, iss)
    Note over C: validate iss against recorded issuer (RFC 9207)
    C->>A: token request (code_verifier, resource)
    A-->>C: access token (+ refresh token)
    C->>M: MCP request with Authorization: Bearer
    M-->>C: MCP response
```

---

## 10. Offline-lab adaptation — fake AS and HS256 fixtures vs production RS256/JWKS

The academy's labs run offline: no real identity provider, no network dependency, no paid API. The authorization labs (04-02, 04-03) therefore run a **fake authorization server** — a tiny in-notebook AS that serves the same documents and endpoints the real flow uses — against **HS256-signed token fixtures** with a locally embedded symmetric key. The wire shapes are identical to production; only the key machinery differs.

**What stays exactly the same (this is the point):**

- the `401` + `WWW-Authenticate` challenge with `resource_metadata` (and `scope`);
- the PRM document at its well-known path, with `authorization_servers` and `scopes_supported`;
- the AS metadata document with its `issuer` and endpoints;
- `Authorization: Bearer <token>` on every request; the `403` + `insufficient_scope` challenge with the missing scopes;
- the resource-server side of the Python SDK: `TokenVerifier` (one async method — raw token in, `AccessToken` or `None` out) with `AuthSettings(issuer_url=..., resource_server_url=..., required_scopes=[...])`, and `get_access_token()` in handlers.

Because the SDK's verifier is a single protocol with one method, the fake-AS lab and a production deployment differ in **exactly one component**: what `verify_token` does to check the signature.

**What differs in production:**

| | Lab (offline) | Production |
|---|---|---|
| Token signing | HS256, symmetric secret embedded in fixtures | RS256 (or ES256) — asymmetric; the server holds only public keys |
| Key distribution | none (shared secret in the notebook) | JWKS endpoint (or RFC 7662 token introspection) |
| Key rotation | not exercised | JWKS refresh / key ring; short-lived access tokens |
| AS hosting | in-process fake | a real IdP (Keycloak, Entra, Auth0, your own) over HTTPS |
| TLS | loopback HTTP | HTTPS everywhere; AS endpoints **MUST** be HTTPS |

Two caveats the lessons state explicitly: a symmetric secret must never be used for production token signing (the resource server would need the signing key, which inverts the trust model — verification keys must be public), and the fake AS must never be reachable outside the notebook. The SDK repository's `examples/servers/simple-auth/` includes an `IntrospectionTokenVerifier` calling a real AS's RFC 7662 endpoint — the shape most production verifiers take, and the recommended reading before you replace the fixture verifier in the season project.

---

## 11. Summary table — who MUST do what

| Step | Client | Server (RS) | Authorization server |
|---|---|---|---|
| Discovery | use `resource_metadata` from 401; else probe well-known URIs in order; **MUST** support both mechanisms | **MUST** implement RFC 9728 PRM; **SHOULD** put `scope` in the challenge | **MUST** provide ≥1 AS-discovery mechanism |
| AS metadata | fetch + validate `issuer` identity; **MUST** support RFC 8414 and OIDC discovery | — | serve metadata; OIDC providers **MUST** include `code_challenge_methods_supported` |
| Registration | obtain client ID (CIMD **SHOULD** / pre-reg / DCR **MAY**, deprecated); bind credentials to `issuer` | — | support CIMD (**SHOULD**); validate CIMD `client_id` and redirect URIs (**MUST**) |
| Authorization | PKCE S256 (**MUST**), `resource` (**MUST**), record issuer, validate `iss` | — | OAuth 2.1 (**MUST**); include `iss` (**SHOULD**) |
| Token use | `Authorization: Bearer` on every request; never in query strings | validate signature, issuer, **audience**, expiry; `401` invalid/expired; `403` + `insufficient_scope` | issue short-lived tokens; rotate refresh tokens for public clients |
| Step-up | union of scopes, retry a few times, track attempts | single challenge with all required scopes; honor scope hierarchies (**MUST**) | — |

---

*All quotations preserve the source's MUST/SHOULD/MAY exactly: Authorization overview, Authorization Server Discovery, Client Registration, and Authorization Security Considerations (`2026-07-28`); the deprecated-features registry for DCR (PR #2858); RFCs 9728, 8414, 7636, 6750, 8707, 9207, 6749, 7519; OAuth 2.1 draft -13 (cited as a draft); the Python SDK's `run/authorization` and `client/oauth` documentation. The register is [`../references/official-sources.md`](../references/official-sources.md).*
