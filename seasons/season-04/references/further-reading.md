# Further Reading

> Season 04 curated secondary reading · Last updated: 2026-12-21 · Spec revision: **`2026-07-28`** · OAuth 2.1 cited as **draft -13** · SDK pin: Python `mcp` **2.4.0**
> This is the honest list — not a bibliography of everything that exists, but the things that make you better at this season's work, in the order they will help. Every URL is real; the verification method is in [`official-sources.md`](official-sources.md).

---

## 1. How to use this list

Three rules:

1. **Primary beats secondary.** The spec pages, RFCs, and SDK docs in the register are the primary sources; everything here is commentary or background. When a blog and the spec disagree, the spec wins — and when the spec and the wire disagree, the wire wins (you built one in Season 02).
2. **Version your reading.** Anything about OAuth written before RFC 9728 (2025) or about MCP authorization written before the `2026-07-28` pages describes a different world. Section 8 lists the tells.
3. **Community tier is labeled.** OWASP material is vocabulary and checklist support, useful and respected, but it is not normative for this season and never overrides the register.

---

## 2. The RFCs worth reading fully

You will consult all of them through the register; these four reward a complete, slow read:

| RFC | URL | Why read it end to end |
|---|---|---|
| **RFC 9728 — Protected Resource Metadata** *(read this one first)* | https://datatracker.ietf.org/doc/html/rfc9728 | It is short, and it is the hinge of the entire MCP authorization flow: the metadata document, the `WWW-Authenticate` `resource_metadata` parameter, and the `authorization_servers` selection rules. After one read, the 04-02 lab becomes predictable instead of magical. |
| **RFC 7636 — PKCE** | https://datatracker.ietf.org/doc/html/rfc7636 | The verifier/challenge construction, S256, and the interception attack it defeats — the security reasoning is still the clearest short treatment of "why the client proves possession of a secret it never sent." |
| **RFC 6750 — Bearer Token Usage** | https://datatracker.ietf.org/doc/html/rfc6750 | The `Authorization: Bearer` header, the three challenge error codes (`invalid_token`, `insufficient_scope`, and friends), and §3's challenge syntax — which is exactly what the MCP spec extends. |
| **RFC 7519 — JWT** | https://datatracker.ietf.org/doc/html/rfc7519 | The claim set your verifier checks (`iss`, `aud`, `sub`, `exp`) and the structure your lab fixtures forge. Read §4–§6 closely; skim the JOSE plumbing. |

Skim rather than read fully: **RFC 6749** (the vocabulary sections — §1.1 roles, §2.2 client identifiers; the rest is grant machinery OAuth 2.1 reshapes), **RFC 8414** (§3 well-known URIs, §3.3 issuer validation), **RFC 8707** (§2 the `resource` parameter), **RFC 9207** (§2 the `iss` parameter — it is four pages).

---

## 3. The OAuth 2.1 draft, as a study document

**https://datatracker.ietf.org/doc/html/draft-ietf-oauth-v2-1-13**

Read it as the *delta* against OAuth 2.0 you already know from fifteen years of infrastructure work, not as a tutorial. The load-bearing parts for this season:

- the removal of the implicit and resource-owner-password-credentials grants;
- PKCE as a **mandatory** part of the authorization-code flow;
- §5 "Resource Requests" — the token-presentation rules the MCP spec inherits verbatim;
- §7 "Security Considerations" — the baseline the MCP security-considerations page points at.

Two disciplines while reading: it is a **draft** (cite `-13`, expect `-14`), and the MCP spec *profiles* it — where MCP says something specific (client registration, discovery, scope challenges), MCP wins.

The **Client ID Metadata Document draft** (https://datatracker.ietf.org/doc/html/draft-ietf-oauth-client-id-metadata-document-00) is the companion read before 04-02's registration section: URL-form client IDs, the required fields, and §6's security considerations (SSRF-aware fetching, localhost redirect caveats) are all there.

---

## 4. Season 01–03 lessons to re-skim

Four prior chapters are load-bearing for this season. Re-skim them before the matching Season 04 chapter:

| Prior lesson | Re-skim before | What to refresh |
|---|---|---|
| **01-04 — HTTP and Transport Fundamentals** — [`../../season-01/lessons/01-04-http-and-transport-fundamentals.md`](../../season-01/lessons/01-04-http-and-transport-fundamentals.md) | 04-06 | the SSRF first meeting: allowlist schemes/hosts, deny link-local/private ranges, never follow redirects blindly — Season 04 turns that paragraph into a full defense |
| **01-05 — Concurrency and Async Models** — [`../../season-01/lessons/01-05-concurrency-and-async-models.md`](../../season-01/lessons/01-05-concurrency-and-async-models.md) | 04-07 | TOCTOU: the check-then-use window, and why check and use must be atomic or protected — the exact failure mode path containment closes |
| **02-05 — Tools** — [`../../season-02/lessons/02-05-tools.md`](../../season-02/lessons/02-05-tools.md) | 04-05 | `tools/call`, `isError`, annotations as hints-not-security — the channels that injection and poisoning abuse |
| **03-09 — Errors, Timeouts, Retries, Cancellation** — [`../../season-03/lessons/03-09-errors-timeouts-retries-cancellation.md`](../../season-03/lessons/03-09-errors-timeouts-retries-cancellation.md) | 04-03, 04-08 | the two error channels (tool vs protocol) — the layering the authorization chapter extends to HTTP 401/403 vs JSON-RPC codes |

Also load-bearing, lighter re-skims: **02-11 — Transports** (Origin validation, the `Mcp-*` header set — before 04-04) and **03-10 — Concurrency, State, Database Integration** (multi-worker `requestState` keys, the server-name audience claim — before 04-08 and 04-10).

---

## 5. The SDK security pages, read slowly

These are where the SDK's security posture actually lives; each rewards one deliberate pass:

| Page | URL | What to extract |
|---|---|---|
| Python — **Authorization** (server side) | https://py.sdk.modelcontextprotocol.io/run/authorization/ | the resource-server mental model: verify, advertise, refuse; `TokenVerifier` as the single integration point; the stdio exclusion |
| Python — **OAuth** (client side) | https://py.sdk.modelcontextprotocol.io/client/oauth/ | the client-ID acquisition order (settings → CIMD → DCR), the token-store encryption rules, the `OAuthError` taxonomy |
| Python — **Customising OAuth** | https://py.sdk.modelcontextprotocol.io/client/oauth-customising/ | the PKCE-advertisement refusal and `assume_pkce_support`; `OAuthSteps` — the seams an enterprise client actually overrides |
| Python — **Deploy & scale** | https://py.sdk.modelcontextprotocol.io/run/deploy/ | the `421` Host-allowlist gate, `validate_origin=False`'s warning, `requestState` keys + same name, the subscription bus — the four things that break real deployments |
| Python — **Identity assertion** | https://py.sdk.modelcontextprotocol.io/client/identity-assertion/ | enterprise-Managed Authorization (SEP-990): the two token requests, the pinned issuer, why the IdP holds the lever |
| Rust — **OAuth support** | https://github.com/modelcontextprotocol/rust-sdk/blob/main/docs/OAUTH_SUPPORT.md | rmcp's full feature list (PKCE S256, RFC 8707, CIMD, scope upgrade on 403) and the injectable OAuth HTTP client — the design to compare the Python client against |
| TypeScript — **Authenticate without a user** | https://ts.sdk.modelcontextprotocol.io/v2/clients/machine-auth | `expectedIssuer` and `AuthorizationServerMismatchError` — the cleanest statement of "never send a secret to an AS you didn't pin" |

---

## 6. Kubernetes security documentation

You have run Kubernetes for years; these are the pages whose *exact current wording* the season leans on (all verified 2026-12-21, listed in the register):

| Page | URL | Why here |
|---|---|---|
| **Pod Security Standards** | https://kubernetes.io/docs/concepts/security/pod-security-standards/ | the Restricted profile is the checklist the project's pod spec must satisfy — read the Baseline/Restricted tables once, carefully |
| **Network Policies** | https://kubernetes.io/docs/concepts/services-networking/network-policies/ | the default-deny patterns (§ "Default policies") are the L1 backstop for SSRF; note the DNS caveat on deny-all egress |
| **Secrets** | https://kubernetes.io/docs/concepts/configuration/secret/ | the etcd-at-rest caution and the least-privilege steps — the honest limits of `Secret` as a secrets channel |
| **Configure Liveness, Readiness and Startup Probes** | https://kubernetes.io/docs/tasks/configure-pod-container/configure-liveness-readiness-startup-probes/ | probe mechanics against the SDK's unauthenticated `/health` custom route |
| **Horizontal Pod Autoscaling** | https://kubernetes.io/docs/tasks/run-application/horizontal-pod-autoscale/ | scaling the stateless MCP workload; the stabilization window matters for a request-pinned service |

---

## 7. Supplementary, labeled: the OWASP material

Community tier — vocabulary and checklists, not normative for this season:

| Source | URL | How to use it |
|---|---|---|
| **OWASP Top 10 for LLM Applications** | https://owasp.org/www-project-top-10-for-large-language-model-applications/ (project page) → the list at https://genai.owasp.org/llm-top-10/ | read once, early in 04-05, for the community's naming of prompt injection, tool poisoning, and excessive agency — then map every item back to the season's catalog IDs (T07–T09, T18) and the spec's own security pages. When OWASP and the spec disagree, the spec wins. |
| NIST SP 800-190 — Application Container Security Guide | https://nvlpubs.nist.gov/nistpubs/SpecialPublications/NIST.SP.800-190.pdf | background for 04-09: the classic container-threat taxonomy (image, registry, host, network). Dated (2017) but the categories still hold. |

---

## 8. What not to read (and how to stay safe)

The traps, honestly listed:

- **OAuth 2.0-only tutorials presented as OAuth 2.1.** If a text teaches implicit or password grants without marking them removed, or treats PKCE as optional, it predates the draft. The register's draft -13 is the delta.
- **MCP authorization material written against pre-`2026-07-28` revisions.** The tells: discovery described without RFC 9728 Protected Resource Metadata; Dynamic Client Registration presented as *the* registration path (it is **deprecated**, with Client ID Metadata Documents as the migration); scope challenges without `insufficient_scope`; no mention of the `resource` parameter (RFC 8707).
- **Unpinned security blog posts about MCP.** The protocol's authorization surface changed substantially in 2026; an article that does not name its spec revision is unfalsifiable.
- **AI-generated API references for the SDKs.** The three SDKs' auth surfaces are new and moving; anything not traceable to the pinned docs (register §3) is a guess. The defense is the one this season uses everywhere: check the claim against the pinned corpus, and when it matters, check it against the wire.
- **"MCP security" material that skips the threat model.** Checklists without a trust-boundary analysis cannot tell you *which* controls your deployment actually needs — that is why Season 04 starts with the catalog instead of one.

---

*Verification method and stability tiers: [`official-sources.md`](official-sources.md). The season's threat catalog: [`../architecture/01-threat-model-catalog.md`](../architecture/01-threat-model-catalog.md).*
