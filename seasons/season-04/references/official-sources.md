# Official Sources — Verified Register

> Season 04 reference · Verification date: **2026-12-21** · Spec revision: **`2026-07-28`** · OAuth 2.1 cited as **draft -13** · SDK pin: Python `mcp` **2.4.0**
> Every protocol and SDK claim in this season is traceable to an entry in this register. If a claim cannot be traced here, it does not belong in the season.

---

## Verification method (read this first)

Season 04's security corpus was built the same way Season 02's and Season 03's were: **download first, write second.** During authoring, the MCP specification's **authorization pages** and the SDKs' **OAuth/deploy/OTel documentation** were downloaded from the official repositories into the local corpus, and every claim in this season was written against those files — never from memory. The governing RFCs were fetched from rfc-editor.org, and the OAuth 2.1 draft from IETF datatracker.

Conventions and consequences:

- **The spec-page URL convention.** The MCP specification is published at `https://modelcontextprotocol.io/specification/<revision>/<path>`; the site's content lives in the `docs/` directory of the [`modelcontextprotocol/modelcontextprotocol`](https://github.com/modelcontextprotocol/modelcontextprotocol) repository (`docs/<path>.mdx` → `https://modelcontextprotocol.io/<path>`). Season 04's authorization pages were verified against that repository on **2026-12-21** (the same method Season 02 recorded in its register). If a site page has moved by the time you read this, the repository remains the durable source.
- **"Verified" means one of two things**, and the column says which: **(corpus)** — read from the local repository snapshot on 2026-12-21; **(fetched)** — fetched live from the published site on 2026-12-21 during register construction. A third marker, **(verbatim)**, marks a URL printed inside a corpus-verified or fetched document (the RFC datatracker links printed by the spec pages themselves, and the like).
- **RFCs and drafts are versioned documents.** RFCs are immutable once published; drafts are not — the OAuth 2.1 draft is cited as `draft-ietf-oauth-v2-1-13` and any claim drawn from it is version-dependent until it publishes as an RFC.
- **Platform documentation** (Kubernetes, GitLab, Prometheus, OpenTelemetry, systemd) is used at the level of its stable, canonical pages listed below; version-specific behavior in lessons and labs always carries its own citation. Kubernetes documentation moves with each release (the site's current default at verification was v1.38).

---

## 1. The MCP authorization specification, revision `2026-07-28`

All under `https://modelcontextprotocol.io/specification/2026-07-28/basic/authorization/`:

| Source | URL | Used for | Verified | Stability |
|---|---|---|---|---|
| Authorization — Overview | https://modelcontextprotocol.io/specification/2026-07-28/basic/authorization | roles (RS/client/AS); the numbered requirements; scope selection strategy; token usage; refresh tokens; error handling; step-up authorization | 2026-12-21 (corpus) | Normative, revision `2026-07-28` |
| Authorization Server Discovery | https://modelcontextprotocol.io/specification/2026-07-28/basic/authorization/authorization-server-discovery | the 401 + `WWW-Authenticate` flow; well-known URIs and probe orders; RFC 8414/OIDC AS metadata discovery; issuer validation | 2026-12-21 (corpus) | Normative, revision `2026-07-28` |
| Client Registration | https://modelcontextprotocol.io/specification/2026-07-28/basic/authorization/client-registration | Client ID Metadata Documents (current); pre-registration; **DCR — deprecated `2026-07-28`**; registration priority order; AS binding | 2026-12-21 (corpus) | Normative, revision `2026-07-28` |
| Authorization Security Considerations | https://modelcontextprotocol.io/specification/2026-07-28/basic/authorization/security-considerations | audience binding; token theft; PKCE requirements; mix-up; open redirection; confused deputy; token-passthrough prohibition | 2026-12-21 (corpus) | Normative, revision `2026-07-28` |

### Related spec pages this season leans on

| Source | URL | Used for | Verified | Stability |
|---|---|---|---|---|
| Transports — Streamable HTTP | https://modelcontextprotocol.io/specification/2026-07-28/basic/transports/streamable-http | **Origin validation (MUST)**, localhost binding (SHOULD), DNS rebinding; header mirroring and `-32020` `HeaderMismatch`; cancellation on stream close | 2026-12-21 (corpus; carried from the Season 02 register) | Normative, revision `2026-07-28` |
| Base Protocol — Overview | https://modelcontextprotocol.io/specification/2026-07-28/basic | the error-code partition (`-32020`–`-32099` reserved; `-32021` `MissingRequiredClientCapability` with HTTP 400); statelessness | 2026-12-21 (corpus; carried from Season 02) | Normative, revision `2026-07-28` |
| Deprecated Features (registry) | https://modelcontextprotocol.io/specification/2026-07-28/deprecated | the DCR deprecation record (PR #2858, earliest removal window, CIMD migration path); logging migration guidance (stderr/OTel) | 2026-12-21 (corpus; carried from Season 02) | Normative registry (derived view) |
| Key Changes (changelog) | https://modelcontextprotocol.io/specification/2026-07-28/changelog | the error-code renumbering (`-32003` → `-32021` etc.); DCR deprecation entry | 2026-12-21 (corpus; carried from Season 02) | Normative changelog for the revision |
| Security Best Practices (tutorial) | https://modelcontextprotocol.io/docs/2026-07-28/tutorials/security/security_best_practices | scope minimization; the token-passthrough and confused-deputy discussions the authorization pages link to | 2026-12-21 (verbatim; linked from the verified authorization pages) | Tutorial tier (informative guidance, not the normative spec) |

---

## 2. RFCs and the OAuth 2.1 draft

| Source | URL | Used for | Verified | Stability |
|---|---|---|---|---|
| **RFC 9728** — OAuth 2.0 Protected Resource Metadata | https://datatracker.ietf.org/doc/html/rfc9728 · https://www.rfc-editor.org/rfc/rfc9728 | PRM documents; `WWW-Authenticate` `resource_metadata` (§5.1); `authorization_servers` (§7.6) | 2026-12-21 (corpus; datatracker URL printed verbatim in the spec) | Proposed Standard, immutable |
| **RFC 8414** — OAuth 2.0 Authorization Server Metadata | https://datatracker.ietf.org/doc/html/rfc8414 | AS metadata well-known URIs (§3.1); issuer validation (§3.3) | 2026-12-21 (verbatim in spec) | Proposed Standard, immutable |
| **RFC 7636** — PKCE | https://datatracker.ietf.org/doc/html/rfc7636 · https://www.rfc-editor.org/rfc/rfc7636 | verifier/challenge; S256 | 2026-12-21 (corpus) | Proposed Standard, immutable |
| **RFC 8707** — Resource Indicators for OAuth 2.0 | https://www.rfc-editor.org/rfc/rfc8707 | the `resource` parameter; canonical URIs; audience binding | 2026-12-21 (verbatim in spec) | Proposed Standard, immutable |
| **RFC 9207** — Authorization Server Issuer Identification | https://datatracker.ietf.org/doc/html/rfc9207 | the `iss` parameter; mix-up mitigation | 2026-12-21 (verbatim in spec) | Proposed Standard, immutable |
| **RFC 6750** — Bearer Token Usage | https://datatracker.ietf.org/doc/html/rfc6750 | the `Authorization: Bearer` header; `WWW-Authenticate` challenges (§3) | 2026-12-21 (verbatim in spec) | Proposed Standard, immutable |
| **RFC 6749** — OAuth 2.0 Framework | https://datatracker.ietf.org/doc/html/rfc6749 · https://www.rfc-editor.org/rfc/rfc6749 | base vocabulary; client-identifier uniqueness per AS (§2.2); the authorization-code flow skeleton | 2026-12-21 (corpus) | Proposed Standard, immutable |
| **RFC 7519** — JSON Web Token (JWT) | https://datatracker.ietf.org/doc/html/rfc7519 · https://www.rfc-editor.org/rfc/rfc7519 | token structure: `iss`, `aud`, `sub`, `exp`, `scope` claims; HS256 vs RS256 in the labs | 2026-12-21 (corpus) | Proposed Standard, immutable |
| RFC 7591 — Dynamic Client Registration | https://datatracker.ietf.org/doc/html/rfc7591 | the deprecated DCR mechanism, taught as legacy interop only | 2026-12-21 (verbatim in spec) | Proposed Standard; **its use in MCP is deprecated (`2026-07-28`)** |
| RFC 7523 — JWT Bearer Authentication | https://datatracker.ietf.org/doc/html/rfc7523 | the `jwt-bearer` grant used by identity assertion / machine auth | 2026-12-21 (verbatim in SDK docs) | Proposed Standard, immutable |
| RFC 8693 — Token Exchange | https://datatracker.ietf.org/doc/html/rfc8693 | the enterprise IdP token exchange behind identity assertion | 2026-12-21 (verbatim in SDK docs) | Proposed Standard, immutable |
| **OAuth 2.1 draft (‑13)** | https://datatracker.ietf.org/doc/html/draft-ietf-oauth-v2-1-13 | the framework MCP builds on: PKCE mandate, removed grants, §5 resource requests, §7 security | 2026-12-21 (corpus) | **IETF draft — version-dependent; cite the draft number** |
| Client ID Metadata Document draft (‑00) | https://datatracker.ietf.org/doc/html/draft-ietf-oauth-client-id-metadata-document-00 | CIMD: URL-form client IDs, required fields, AS validation duties, §6 security | 2026-12-21 (verbatim in spec) | IETF draft — early; expect revisions |

---

## 3. SDK documentation (security-relevant pages)

Site URLs follow the documented `docs/<path>` → site mapping recorded in the Season 03 register; the content was verified against the repository snapshots (2026-12-21).

### Python SDK — `mcp` 2.4.0

| Source | URL | Used for | Verified | Stability |
|---|---|---|---|---|
| Authorization (server side) | https://py.sdk.modelcontextprotocol.io/run/authorization/ | `TokenVerifier`, `AuthSettings`, PRM built from settings, 401/403 behavior, `get_access_token()`, required vs supported scopes, stdio exclusion | 2026-12-21 (corpus) | Current for `mcp` 2.4.0 |
| OAuth (client side) | https://py.sdk.modelcontextprotocol.io/client/oauth/ | `BrowserAuth` / `ClientCredentialsAuth` / `BearerAuth`; client-ID acquisition order; token stores; `OAuthError` taxonomy | 2026-12-21 (corpus) | Current for `mcp` 2.4.0 |
| Customising OAuth | https://py.sdk.modelcontextprotocol.io/client/oauth-customising/ | `ServerSettings`; PKCE advertisement check and `assume_pkce_support`; `OAuthSteps`; scope overrides | 2026-12-21 (corpus) | Current for `mcp` 2.4.0 |
| Identity assertion | https://py.sdk.modelcontextprotocol.io/client/identity-assertion/ | enterprise-Managed Authorization (SEP-990); ID-JAG; the two-token-request model | 2026-12-21 (corpus) | Current for `mcp` 2.4.0 |
| Deploy & scale | https://py.sdk.modelcontextprotocol.io/run/deploy/ | Host allowlist and `421`; `transport_security=`; proxy headers; workers and statelessness; `requestState` keys + server name; the `SubscriptionBus` seam | 2026-12-21 (corpus) | Current for `mcp` 2.4.0 |
| Add to an existing app (ASGI) | https://py.sdk.modelcontextprotocol.io/run/asgi/ | `streamable_http_app()`; the mounted-lifespan rule; unauthenticated custom routes; CORS for browser clients | 2026-12-21 (corpus) | Current for `mcp` 2.4.0 |
| OpenTelemetry | https://py.sdk.modelcontextprotocol.io/run/opentelemetry/ | spans on by default; span attributes and GenAI conventions; W3C trace-context propagation; exporter activation | 2026-12-21 (corpus) | Current for `mcp` 2.4.0 |

### TypeScript and Rust SDKs

| Source | URL | Used for | Verified | Stability |
|---|---|---|---|---|
| TS — Authenticate a user with OAuth | https://ts.sdk.modelcontextprotocol.io/v2/clients/oauth | `OAuthClientProvider`; issuer-keyed client credentials; `UnauthorizedError` at connect | 2026-12-21 (corpus; site path per the v2 site's clients section) | Current for `@modelcontextprotocol/client` 2.6.0 |
| TS — Authenticate without a user | https://ts.sdk.modelcontextprotocol.io/v2/clients/machine-auth | `ClientCredentialsProvider`; `PrivateKeyJwtProvider` (RS256); `expectedIssuer` mismatch protection | 2026-12-21 (corpus; site path per the v2 site's clients section) | Current for `@modelcontextprotocol/client` 2.6.0 |
| Rust — OAuth support (`docs/OAUTH_SUPPORT.md`) | https://github.com/modelcontextprotocol/rust-sdk/blob/main/docs/OAUTH_SUPPORT.md | rmcp's OAuth feature set: PKCE (S256), RFC 8707 binding, PRM/AS discovery, CIMD, scope upgrade on 403, the injectable OAuth HTTP client | 2026-12-21 (corpus) | Current for `rmcp` 3.16.0 |

---

## 4. Platform documentation

Canonical pages used by chapters 04-09 → 04-12 and the project. Kubernetes pages were fetched against the docs site's current default version (v1.38) on 2026-12-21.

| Source | URL | Used for | Verified | Stability |
|---|---|---|---|---|
| Kubernetes documentation (root) | https://kubernetes.io/docs/ | the deployment chapters' platform anchor | 2026-12-21 (fetched) | Living documentation, versioned per release |
| — Pod Security Standards | https://kubernetes.io/docs/concepts/security/pod-security-standards/ | Privileged/Baseline/Restricted profiles for the project's pod spec | 2026-12-21 (fetched) | Living; concepts stable |
| — Network Policies | https://kubernetes.io/docs/concepts/services-networking/network-policies/ | default-deny ingress/egress; the SSRF backstop at L1 | 2026-12-21 (fetched) | Living; concepts stable |
| — Configure Liveness, Readiness and Startup Probes | https://kubernetes.io/docs/tasks/configure-pod-container/configure-liveness-readiness-startup-probes/ | probes against the unauthenticated `/health` custom route | 2026-12-21 (fetched) | Living; concepts stable |
| — Horizontal Pod Autoscaling | https://kubernetes.io/docs/tasks/run-application/horizontal-pod-autoscale/ | HPA on the stateless workload; custom-metric scaling | 2026-12-21 (fetched) | Living; `autoscaling/v2` stable |
| — Secrets | https://kubernetes.io/docs/concepts/configuration/secret/ | secret delivery into pods; the etcd-at-rest caveat and mitigations | 2026-12-21 (fetched) | Living; concepts stable |
| GitLab CI/CD | https://docs.gitlab.com/ee/ci/ | pipeline concepts: stages, runners, variables | 2026-12-21 (fetched) | Living documentation |
| — `.gitlab-ci.yml` reference | https://docs.gitlab.com/ee/ci/yaml/ | the stage/job keywords the project's pipeline uses | 2026-12-21 (fetched) | Living documentation |
| Prometheus documentation (root) | https://prometheus.io/docs/ | the metrics model, exposition, alerting | 2026-12-21 (fetched) | Living documentation |
| — Prometheus configuration | https://prometheus.io/docs/prometheus/latest/configuration/configuration/ | scrape config for the `/metrics` endpoint; rule files | 2026-12-21 (fetched) | Living; `latest`-versioned |
| OpenTelemetry documentation (root) | https://opentelemetry.io/docs/ | the three signals; collector; SDK concepts | 2026-12-21 (fetched) | Living documentation |
| — OTel Python | https://opentelemetry.io/docs/languages/python/ | API/SDK/exporter packages; stability status | 2026-12-21 (fetched) | Living documentation |
| — GenAI semantic conventions | https://opentelemetry.io/docs/specs/semconv/gen-ai/ | `gen_ai.operation.name` / `gen_ai.tool.name` — how MCP spans group in tracing UIs | 2026-12-21 (verbatim in the SDK's OTel page) | Semantic conventions, evolving |
| — W3C Trace Context | https://www.w3.org/TR/trace-context/ | the propagation format the SDKs use across client→server | 2026-12-21 (verbatim in the SDK's OTel page) | W3C Recommendation |
| kind (Kubernetes in Docker) | https://kind.sigs.k8s.io/ | the local cluster for lab-04-10 and the project's smoke deployment | 2026-12-21 (fetched) | Living; CNCF project |
| systemd — `systemd.service(5)` | https://www.freedesktop.org/software/systemd/man/latest/systemd.service.html | the service-unit options in the hardened unit | 2026-12-21 (fetched; systemd 263 man page) | Versioned man pages under `/latest/` |

---

## 5. Supplementary tier (community and standards bodies)

Per the academy's source policy these are **supplementary** — useful for vocabulary and checklists, never authoritative against the spec, the RFCs, or the SDK docs.

| Source | URL | Used for | Verified | Stability |
|---|---|---|---|---|
| **OWASP Top 10 for LLM Applications** (project page) | https://owasp.org/www-project-top-10-for-large-language-model-applications/ | the community taxonomy behind prompt-injection and poisoning vocabulary (LLM01/LLM02-era naming) | 2026-12-21 (fetched) | **Community tier — supplementary** |
| — the Top 10 list itself (GenAI Security Project) | https://genai.owasp.org/llm-top-10/ | the current list the project publishes | URL printed verbatim on the fetched OWASP page; direct automated fetch declined (403) — open in a browser | **Community tier — supplementary** |
| NIST SP 800-190 — Application Container Security Guide | https://nvlpubs.nist.gov/nistpubs/SpecialPublications/NIST.SP.800-190.pdf | container hardening background for 04-09 | 2026-12-21 (fetch resolves to the published PDF) | Standards-body publication (2017) — background reading |

---

## 6. Maintenance

This register is a snapshot. When something moves:

1. **New MCP revision** → re-run the Season 02 register's maintenance procedure first (spec corpus re-download), then re-verify the authorization pages; the SDKs follow the spec, not the other way around.
2. **OAuth 2.1 publishes as an RFC** → replace every "draft -13" citation with the RFC number and re-check the removed-grants and PKCE claims against the published text.
3. **CIMD draft advances past -00** → re-check the AS-side validation duties; the spec cites the draft by number for a reason.
4. **SDK releases** → re-read the auth/deploy/OTel pages first; update the version pins here, in [`../README.md`](../README.md), and in [`../architecture/02-authorization-flow.md`](../architecture/02-authorization-flow.md) together; they must never drift apart.
5. **Platform pages move** → the Kubernetes and GitLab paths listed above are the stable canonical ones; if one 404s, find its successor from the documentation root rather than trusting a mirror.

Curated secondary reading (which RFCs reward a full read, which prior lessons to re-skim, what *not* to read) is in [`further-reading.md`](further-reading.md). Everything else — vendor blogs, AI-generated API references, security tutorials without version pins — is deliberately kept out of this register.
