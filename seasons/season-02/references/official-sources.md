# Official Sources — Verified Register

> Season 02 reference · Verification date: **2026-12-19** · Target revision: **`2026-07-28`**
> Every MCP claim in this season is traceable to an entry in this register. If a claim cannot be traced here, it does not belong in the season.

---

## Verification method (read this first)

During Season 02 authoring, `modelcontextprotocol.io` was **unreachable from the authoring environment**. The specification pages were therefore verified against the **official GitHub repository** that is the source of the site: [`modelcontextprotocol/modelcontextprotocol`](https://github.com/modelcontextprotocol/modelcontextprotocol), `main` branch (git tree `4f01812225e7f3862d9ebf19de6b8e173e253102`, fetched 2026-12-19). The site's content lives in the repository's `docs/` directory; URLs below map `docs/<path>.mdx` → `https://modelcontextprotocol.io/<path>`. The canonical TypeScript schema and its JSON Schema export live at `schema/2026-07-28/` in the same repository and were downloaded and read in full.

Consequences for the reader:

- The URLs below are the site's canonical paths; if a page has moved by the time you read this, the repository remains the durable source.
- The specification pages cross-link the schema via a legacy path on the [`modelcontextprotocol/specification`](https://github.com/modelcontextprotocol/specification) repository (`/blob/main/schema/2026-07-28/schema.ts`); the same files exist at the `modelcontextprotocol` repository path used in this register. Both refer to the same canonical schema.
- "Verified" below means: content read from the repository snapshot on 2026-12-19, or the URL printed inside a spec page that was so verified. External standards (RFCs, W3C, JSON-RPC) are cited with the exact URLs used by the specification itself.

---

## 1. The MCP specification, revision `2026-07-28`

| Source | URL | Used for | Verified | Stability |
|---|---|---|---|---|
| Specification — Overview (root) | https://modelcontextprotocol.io/specification/2026-07-28 | protocol overview; hosts/clients/servers; RFC 2119 keyword rules; security principles; extensions summary | 2026-12-19 (repo) | Normative, revision `2026-07-28` |
| Architecture | https://modelcontextprotocol.io/specification/2026-07-28/architecture | host–client–server model; design principles; capability negotiation | 2026-12-19 (repo) | Normative, revision `2026-07-28` |
| Base Protocol — Overview | https://modelcontextprotocol.io/specification/2026-07-28/basic | JSON-RPC message rules; `_meta` reserved keys; `resultType`; statelessness; error-code partition; JSON Schema usage; icons | 2026-12-19 (repo) | Normative, revision `2026-07-28` |
| Versioning and Compatibility | https://modelcontextprotocol.io/specification/2026-07-28/basic/versioning | per-request version negotiation; `-32022`; extension negotiation; modern/legacy/dual-era; compatibility matrix | 2026-12-19 (repo) | Normative, revision `2026-07-28` |
| Message Patterns — index | https://modelcontextprotocol.io/specification/2026-07-28/basic/patterns | the three core patterns (request/response, MRTR, subscribe-and-notify) | 2026-12-19 (repo) | Normative, revision `2026-07-28` |
| Multi Round-Trip Requests | https://modelcontextprotocol.io/specification/2026-07-28/basic/patterns/mrtr | MRTR core types, server/client requirements, security | 2026-12-19 (repo) | Normative, revision `2026-07-28` |
| Progress | https://modelcontextprotocol.io/specification/2026-07-28/basic/patterns/progress | `progressToken` semantics | 2026-12-19 (repo) | Normative, revision `2026-07-28` |
| Cancellation | https://modelcontextprotocol.io/specification/2026-07-28/basic/patterns/cancellation | `notifications/cancelled`; transport-specific cancellation; timeouts | 2026-12-19 (repo) | Normative, revision `2026-07-28` |
| Subscriptions | https://modelcontextprotocol.io/specification/2026-07-28/basic/patterns/subscriptions | `subscriptions/listen`, acknowledgment, `subscriptionId` correlation, graceful closure | 2026-12-19 (repo) | Normative, revision `2026-07-28` |
| Transports — Overview | https://modelcontextprotocol.io/specification/2026-07-28/basic/transports | binding invariants; custom transports | 2026-12-19 (repo) | Normative, revision `2026-07-28` |
| Transports — stdio | https://modelcontextprotocol.io/specification/2026-07-28/basic/transports/stdio | framing; process lifecycle; era probe | 2026-12-19 (repo) | Normative, revision `2026-07-28` |
| Transports — Streamable HTTP | https://modelcontextprotocol.io/specification/2026-07-28/basic/transports/streamable-http | POST/SSE rules; headers; server validation; security; removals; legacy interop | 2026-12-19 (repo) | Normative, revision `2026-07-28` |
| Server Features — Discovery | https://modelcontextprotocol.io/specification/2026-07-28/server/discover | `server/discover` request/response; when to call | 2026-12-19 (repo) | Normative, revision `2026-07-28` |
| Server Features — Tools | https://modelcontextprotocol.io/specification/2026-07-28/server/tools | tool listing/calling; `isError`; structured content; annotations; `x-mcp-header`; stateful-tool guidance | 2026-12-19 (repo) | Normative, revision `2026-07-28` |
| Server Features — Resources | https://modelcontextprotocol.io/specification/2026-07-28/server/resources | resources, templates, URI schemes, subscriptions, error handling | 2026-12-19 (repo) | Normative, revision `2026-07-28` |
| Server Features — Prompts | https://modelcontextprotocol.io/specification/2026-07-28/server/prompts | prompt listing/getting; `PromptMessage` content types | 2026-12-19 (repo) | Normative, revision `2026-07-28` |
| Server Utilities — Caching | https://modelcontextprotocol.io/specification/2026-07-28/server/utilities/caching | `ttlMs` / `cacheScope`; cache keys; interplay with notifications and pagination | 2026-12-19 (repo) | Normative, revision `2026-07-28` |
| Server Utilities — Completion | https://modelcontextprotocol.io/specification/2026-07-28/server/utilities/completion | `completion/complete`; reference types | 2026-12-19 (repo) | Normative, revision `2026-07-28` |
| Server Utilities — Logging | https://modelcontextprotocol.io/specification/2026-07-28/server/utilities/logging | per-request `logLevel` (**deprecated feature**, SEP-2577) | 2026-12-19 (repo) | Normative but **deprecated** `2026-07-28` |
| Server Utilities — Pagination | https://modelcontextprotocol.io/specification/2026-07-28/server/utilities/pagination | opaque cursors; paginated operations | 2026-12-19 (repo) | Normative, revision `2026-07-28` |
| Client Features — Elicitation | https://modelcontextprotocol.io/specification/2026-07-28/client/elicitation | form/URL modes; three-action responses; security | 2026-12-19 (repo) | Normative, revision `2026-07-28` |
| Client Features — Roots | https://modelcontextprotocol.io/specification/2026-07-28/client/roots | roots via MRTR (**deprecated feature**, SEP-2577) | 2026-12-19 (repo) | Normative but **deprecated** `2026-07-28` |
| Client Features — Sampling | https://modelcontextprotocol.io/specification/2026-07-28/client/sampling | sampling via MRTR (**deprecated feature**, SEP-2577) | 2026-12-19 (repo) | Normative but **deprecated** `2026-07-28` |
| Deprecated Features (registry) | https://modelcontextprotocol.io/specification/2026-07-28/deprecated | the deprecation registry (§2 of `05-deprecation-map.md` is verbatim from it) | 2026-12-19 (repo) | Normative registry (derived view; per-feature notices + changelog are the normative records) |
| Key Changes (changelog) | https://modelcontextprotocol.io/specification/2026-07-28/changelog | all `2025-11-25 → 2026-07-28` changes with SEP references | 2026-12-19 (repo) | Normative changelog for the revision |

### Legacy revision pages used for interop teaching

| Source | URL | Used for | Verified | Stability |
|---|---|---|---|---|
| Specification `2025-11-25` — root | https://modelcontextprotocol.io/specification/2025-11-25 | the legacy interop target revision | 2026-12-19 (repo) | Frozen revision |
| `2025-11-25` — Lifecycle | https://modelcontextprotocol.io/specification/2025-11-25/basic/lifecycle | the `initialize` handshake this season implements for dual-era interop | 2026-12-19 (repo) | Frozen revision |
| `2025-11-25` — Tasks | https://modelcontextprotocol.io/specification/2025-11-25/basic/utilities/tasks | tasks as they existed in core (now the `io.modelcontextprotocol/tasks` extension) | 2026-12-19 (repo) | Frozen revision; superseded by the extension |

### Extensions

| Source | URL | Used for | Verified | Stability |
|---|---|---|---|---|
| Extensions — overview | https://modelcontextprotocol.io/extensions/overview | the extension model and negotiation rules | 2026-12-19 (repo) | Living documentation |
| Tasks extension | https://modelcontextprotocol.io/extensions/tasks/overview | the modern tasks extension (`tasks/get`, `tasks/update`) | 2026-12-19 (repo) | Official extension, evolving |

---

## 2. The canonical schema

| Source | URL | Used for | Verified | Stability |
|---|---|---|---|---|
| TypeScript schema (source of truth) | https://github.com/modelcontextprotocol/modelcontextprotocol/blob/main/schema/2026-07-28/schema.ts | all message and type shapes; the authoritative wire definitions (3,212 lines, read in full) | 2026-12-19 (repo) | Canonical for revision `2026-07-28` |
| JSON Schema export | https://github.com/modelcontextprotocol/modelcontextprotocol/blob/main/schema/2026-07-28/schema.json | generated from `schema.ts` for automated tooling (155 definitions); used in labs for message validation | 2026-12-19 (repo) | Generated artifact, canonical |
| Spec schema page | https://modelcontextprotocol.io/specification/2026-07-28/schema | human-readable schema reference on the site | 2026-12-19 (repo) | Normative reference |

The specification states plainly: `schema.ts` "is the source of truth for all protocol messages and structures"; the JSON Schema is "automatically generated from the TypeScript source of truth."

---

## 3. Governance, process, and lifecycle

| Source | URL | Used for | Verified | Stability |
|---|---|---|---|---|
| SEP index (repository `seps/` directory) | https://github.com/modelcontextprotocol/modelcontextprotocol/tree/main/seps | the SEP catalog (PR-derived numbering, e.g. `seps/2322-MRTR.md`) | 2026-12-19 (repo) | Living |
| Feature Lifecycle and Deprecation Policy | https://modelcontextprotocol.io/community/feature-lifecycle | Active/Deprecated/Removed states; twelve-month deprecation window | 2026-12-19 (repo) | Policy document (SEP-2596) |
| SEP guidelines | https://modelcontextprotocol.io/community/sep-guidelines | how proposals are written and sponsored | 2026-12-19 (repo) | Process document |
| Release cycle | https://modelcontextprotocol.io/community/release-cycle | how revisions are cut; what to watch between releases | 2026-12-19 (repo) | Process document |
| Key SEP pull requests cited by the `2026-07-28` changelog | [SEP-2575](https://github.com/modelcontextprotocol/modelcontextprotocol/pull/2575) · [SEP-2577](https://github.com/modelcontextprotocol/modelcontextprotocol/pull/2577) · [SEP-2322](https://github.com/modelcontextprotocol/modelcontextprotocol/pull/2322) · [SEP-2596](https://github.com/modelcontextprotocol/modelcontextprotocol/pull/2596) · [SEP-2663](https://github.com/modelcontextprotocol/modelcontextprotocol/pull/2663) | design rationale for the stateless core, feature deprecations, MRTR, the lifecycle policy, and the tasks redesign | 2026-12-19 (as cited by the verified changelog) | Historical records |
| Full revision diff | https://github.com/modelcontextprotocol/specification/compare/2025-11-25...2026-07-28 | line-by-line changes between the two revisions | 2026-12-19 (as cited by the verified changelog) | Historical record |

---

## 4. External standards (cited with the URLs the specification itself uses)

| Source | URL | Used for | Verified | Stability |
|---|---|---|---|---|
| JSON-RPC 2.0 Specification | https://www.jsonrpc.org/specification | layer 0 of the stack: requests, notifications, responses, base error codes | 2026-12-19 (cited by spec) | External standard, stable |
| BCP 14 (RFC 2119 + RFC 8174) | https://datatracker.ietf.org/doc/html/bcp14 | interpretation of **MUST / SHOULD / MAY** as used throughout the spec | 2026-12-19 (cited by spec) | External standard, stable |
| RFC 2119 | https://datatracker.ietf.org/doc/html/rfc2119 | the keyword definitions | 2026-12-19 (cited by spec) | External standard, stable |
| RFC 8174 | https://datatracker.ietf.org/doc/html/rfc8174 | the "when, and only when, they appear in all capitals" clarification | 2026-12-19 (cited by spec) | External standard, stable |
| RFC 6570 — URI Templates | https://datatracker.ietf.org/doc/html/rfc6570 | resource template `uriTemplate` expansion | 2026-12-19 (cited by spec) | External standard, stable |
| RFC 3986 — URIs | https://datatracker.ietf.org/doc/html/rfc3986 | resource URIs; custom URI schemes | 2026-12-19 (cited by spec) | External standard, stable |
| RFC 9110 — HTTP Semantics | https://datatracker.ietf.org/doc/html/rfc9110 | header field-name/value rules behind `Mcp-Method`, `Mcp-Name`, `Mcp-Param-*` | 2026-12-19 (cited by spec) | External standard, stable |
| RFC 5424 — Syslog | https://datatracker.ietf.org/doc/html/rfc5424 | the Logging feature's severity levels | 2026-12-19 (cited by spec) | External standard, stable |
| RFC 3339 — Date/time | https://datatracker.ietf.org/doc/html/rfc3339 | ISO 8601 timestamps in the tasks model | 2026-12-19 (cited by spec) | External standard, stable |
| RFC 7591 — OAuth 2.0 Dynamic Client Registration | https://datatracker.ietf.org/doc/html/rfc7591 | the deprecated DCR mechanism (registry context) | 2026-12-19 (cited by changelog) | External standard; **deprecated in MCP** |
| RFC 9207 — OAuth `iss` parameter | https://datatracker.ietf.org/doc/html/rfc9207 | authorization-response validation (Season 04 context) | 2026-12-19 (cited by changelog) | External standard, stable |
| W3C Trace Context | https://www.w3.org/TR/trace-context/ | `traceparent` / `tracestate` `_meta` keys | 2026-12-19 (cited by spec) | External standard, stable |
| W3C Baggage | https://www.w3.org/TR/baggage/ | the `baggage` `_meta` key | 2026-12-19 (cited by spec) | External standard, stable |
| OpenTelemetry MCP semantic conventions | https://opentelemetry.io/docs/specs/semconv/gen-ai/mcp/ | observability conventions behind the OTel `_meta` keys | 2026-12-19 (cited by spec) | External convention, evolving |
| JSON Schema 2020-12 | https://json-schema.org/draft/2020-12/schema | default dialect for `inputSchema` / `outputSchema` / `requestedSchema` | 2026-12-19 (cited by spec) | External standard, stable |
| Server-Sent Events | https://en.wikipedia.org/wiki/Server-sent_events (the spec's own citation); normative source: WHATWG HTML Standard, § Server-sent events — https://html.spec.whatwg.org/multipage/server-sent-events.html | SSE framing for Streamable HTTP response streams | 2026-12-19 (cited by spec) | External standard, stable |
| Language Server Protocol | https://microsoft.github.io/language-server-protocol/ | architectural lineage (cited by the spec's own overview) | 2026-12-19 (cited by spec) | External project, stable |

## 5. Tooling

| Source | URL | Used for | Verified | Stability |
|---|---|---|---|---|
| MCP Inspector | https://github.com/modelcontextprotocol/inspector | the season project's smoke test against an independent implementation | 2026-12-19 (repo + spec docs references) | Open-source tool, active |

---

## 6. Maintenance

This register is a snapshot. When a new revision lands:

1. Re-read the new `/specification/{revision}/changelog` — it is the primary change record and will renumber or deprecate entries above.
2. Re-check `/specification/{revision}/deprecated` — registry rows move; earliest-removal dates advance.
3. Diff the schema (`schema/{revision}/schema.ts`) — type changes surface there first.
4. Update this register's revision column and the season's target-revision statement together; they must never drift apart.

Curated secondary reading (blogs, SDK documentation, community posts) is deliberately kept out of this register — see [`further-reading.md`](further-reading.md) for what is safe to read and why.
