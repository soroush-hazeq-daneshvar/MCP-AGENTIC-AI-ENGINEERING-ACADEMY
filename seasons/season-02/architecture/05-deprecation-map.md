# Architecture 05 — The Deprecation Map

> Season 02 architecture reference · Registry as of revision **`2026-07-28`** (verified 2026-12-19) · Companion lesson: 02-12
> MCP now has a formal feature lifecycle. This document is the map an infrastructure engineer keeps pinned while planning migrations: what is deprecated, what was removed, when things become eligible for removal, and where to watch for changes.

---

## 1. The feature lifecycle (SEP-2596)

Revision `2026-07-28` adopted a specification **feature lifecycle and deprecation policy** defining three states and a **minimum twelve-month deprecation window**:

- **Active** — the default state; normative and fully supported.
- **Deprecated** — still part of the specification, still functional, but scheduled for removal. New implementations **SHOULD NOT** adopt deprecated features; existing implementations **SHOULD** migrate before the feature's earliest removal.
- **Removed** — no longer in the specification. The registry's "Removed" section records each removal with a link to the changelog entry.

Two subtleties worth internalizing:

1. **"Earliest removal" is eligibility, not a promise.** It marks when a feature *becomes eligible* for removal; the actual removal is a Core Maintainer decision taken during release preparation and **may happen later**.
2. **The registry is derived, not normative.** It is "a derived view kept consistent with the per-feature deprecation notices and changelog entries, which are the normative records." When in doubt, the per-feature notice and the changelog win.

Policy source: *Feature Lifecycle and Deprecation Policy* (`/community/feature-lifecycle`), adopted via [SEP-2596](https://github.com/modelcontextprotocol/modelcontextprotocol/pull/2596).

---

## 2. The deprecation registry (verbatim from `deprecated.mdx`, revision `2026-07-28`)

| Feature | Deprecation SEP | Deprecated in | Migration path | Earliest removal |
|---|---|---|---|---|
| [Roots](https://modelcontextprotocol.io/specification/2026-07-28/client/roots) | [SEP-2577](https://github.com/modelcontextprotocol/modelcontextprotocol/pull/2577) | `2026-07-28` | Pass directories or files via tool parameters, resource URIs, or server configuration | First revision released on or after 2027-07-28 |
| [Sampling](https://modelcontextprotocol.io/specification/2026-07-28/client/sampling) | [SEP-2577](https://github.com/modelcontextprotocol/modelcontextprotocol/pull/2577) | `2026-07-28` | Integrate directly with LLM provider APIs | First revision released on or after 2027-07-28 |
| [Logging](https://modelcontextprotocol.io/specification/2026-07-28/server/utilities/logging) | [SEP-2577](https://github.com/modelcontextprotocol/modelcontextprotocol/pull/2577) | `2026-07-28` | Log to `stderr` for stdio transports; use [OpenTelemetry](https://opentelemetry.io/) for observability | First revision released on or after 2027-07-28 |
| [Dynamic Client Registration](https://modelcontextprotocol.io/specification/2026-07-28/basic/authorization/client-registration#dynamic-client-registration) | [PR #2858](https://github.com/modelcontextprotocol/modelcontextprotocol/pull/2858) | `2026-07-28` | [Client ID Metadata Documents](https://modelcontextprotocol.io/specification/2026-07-28/basic/authorization/client-registration#client-id-metadata-documents) | First revision released on or after 2027-07-28 |
| `includeContext: "thisServer"` / `"allServers"` ([Sampling](https://modelcontextprotocol.io/specification/2026-07-28/client/sampling#capabilities)) | [SEP-2596](https://github.com/modelcontextprotocol/modelcontextprotocol/pull/2596) | `2025-11-25` | Omit the field or use `"none"` | Follows Sampling ([SEP-2577](https://github.com/modelcontextprotocol/modelcontextprotocol/pull/2577)) |
| [HTTP+SSE transport](https://modelcontextprotocol.io/specification/2024-11-05/basic/transports#http-with-sse) | [SEP-2596](https://github.com/modelcontextprotocol/modelcontextprotocol/pull/2596) | `2025-03-26` | [Streamable HTTP](https://modelcontextprotocol.io/specification/2026-07-28/basic/transports/streamable-http) | Three months after SEP-2596 reaches Final |

The HTTP+SSE transport and the `includeContext` values were already described as deprecated before the lifecycle policy existed; SEP-2596 reclassified them as Deprecated under its transition provisions. As of this registry, **no features have been removed under the policy yet** — removals listed in §4 came through ordinary breaking revisions, not the lifecycle's "Removed" section.

---

## 3. Feature-by-feature: what we teach and what you build instead

The season teaches each deprecated feature **with** the deprecation flag, the migration path, and the modern replacement — the same triage you would run on a live fleet.

### 3.1 Roots — deprecated `2026-07-28` (SEP-2577)

Still on the wire: a server needing the client's workspace roots returns an `InputRequiredResult` containing a `roots/list` input request; the client answers with `roots` (a list of `file://` URIs) in `inputResponses`. Roots are informational guidance, not an access-control mechanism — the protocol does not enforce that servers stay within them.

- **Migration:** pass directories or files via **tool parameters, resource URIs, or server configuration**.
- **Modern replacement in this season:** explicit tool arguments (`project_root`), resource URIs, or server-side configuration — all of which are per-request inputs, so they survive the stateless model.

### 3.2 Sampling — deprecated `2026-07-28` (SEP-2577)

Still on the wire: an `InputRequiredResult` carrying a `sampling/createMessage` request (messages, model preferences, `maxTokens`, optional tools); the client returns a completion in `inputResponses`. The mechanics are taught because a legacy-era fleet still speaks them, and because MRTR's design is a direct response to them.

- **Migration:** **integrate directly with LLM provider APIs.**
- **Modern replacement in this season:** the server calls the LLM provider itself (in the season project, a local Ollama call — no paid APIs), or the host's own tool loop does the model work.

### 3.3 Logging — deprecated `2026-07-28` (SEP-2577)

Still on the wire: per-request verbosity via `io.modelcontextprotocol/logLevel` in `_meta`; the server **MUST NOT** emit `notifications/message` for requests lacking the field, and messages are request-scoped (never on `subscriptions/listen` streams). `logging/setLevel` was removed outright in `2026-07-28`.

- **Migration:** log to **`stderr`** (stdio transports) and use **OpenTelemetry** for structured observability.
- **Modern replacement in this season:** `stderr` logging for the stdio server; OTel trace context is already first-class — `traceparent`/`tracestate`/`baggage` are reserved `_meta` keys.

### 3.4 `includeContext` values — deprecated `2025-11-25` (SEP-2596)

The Sampling request's `"thisServer"` / `"allServers"` values (include MCP-server context in the prompt) are deprecated; omit the field or use `"none"`. Removal follows Sampling itself — no later than first revision on or after 2027-07-28.

### 3.5 HTTP+SSE transport — deprecated `2025-03-26` (SEP-2596)

The `2024-11-05` transport (GET an SSE stream, receive an `endpoint` event, POST messages to that endpoint) is Deprecated; new implementations **SHOULD NOT** adopt it, existing ones **SHOULD** migrate to **Streamable HTTP**. Earliest removal: three months after SEP-2596 reaches Final. Season 02 teaches it only as the last fallback rung of HTTP era detection.

### 3.6 Dynamic Client Registration — deprecated `2026-07-28` (PR #2858)

OAuth 2.0 Dynamic Client Registration (RFC 7591) as a *client registration mechanism* is deprecated in favor of **Client ID Metadata Documents**; it remains available for backward compatibility with authorization servers that do not support them. (Authorization details belong to Season 04; flagged here for completeness of the registry.)

---

## 4. Removed in `2026-07-28` — not deprecated, *gone*

These features were removed by breaking revisions; clients and servers from earlier revisions still send them, so a dual-era implementation must *recognize* them even though it must not *emit* them.

| Removed | Was | Replacement |
|---|---|---|
| `initialize` / `notifications/initialized` handshake (SEP-2575) | session-scoped version + capability negotiation | per-request `_meta` + `server/discover` |
| `ping` (SEP-2575) | liveness check | transport-level mechanisms; request timeouts |
| `logging/setLevel` (SEP-2575) | session-scoped log level | `io.modelcontextprotocol/logLevel` per request |
| `notifications/roots/list_changed` (SEP-2575) | roots change push | roots deprecated entirely (SEP-2577) |
| HTTP GET stream endpoint (SEP-2575) | standalone server→client SSE stream | `subscriptions/listen` response streams |
| `resources/subscribe` / `resources/unsubscribe` (SEP-2575) | resource-scoped subscriptions | `subscriptions/listen` with the `resourceSubscriptions` filter |
| `Mcp-Session-Id` sessions + HTTP `DELETE` (SEP-2567) | protocol-level sessions | stateless requests; explicit server-minted handles as tool arguments |
| SSE resumability / `Last-Event-ID` / event IDs (SEP-2575) | redelivery after reconnect | re-issue the request with a **new** request ID |
| Server-initiated JSON-RPC requests (SEP-2322) | `roots/list`, `sampling/createMessage`, `elicitation/create` as server→client requests | MRTR `InputRequiredResult` → `inputResponses` |
| `tasks/result`, `tasks/list` in core (SEP-2663) | blocking result retrieval, task listing | the `io.modelcontextprotocol/tasks` extension: polling via `tasks/get`, input via `tasks/update`; servers may return task handles unsolicited |
| `notifications/elicitation/complete` + `elicitationId` (from `2025-11-25`) | URL-elicitation completion signal | client retries the original request; server correlates via its own identifier in `requestState` |
| Error code `-32002` (resource not found) | resource-not-found error | `-32602` (Invalid params); clients **SHOULD** still *accept* `-32002` from older servers |

Earlier breaking removals worth knowing from the revision timeline: `2025-03-26` replaced HTTP+SSE with Streamable HTTP; `2025-06-18` removed request batching, added elicitation, structured tool output, and OAuth protected-resource metadata.

---

## 5. The revision timeline

| Revision | Date | What it means |
|---|---|---|
| `2024-11-05` | 2024-11-05 | first public revision; HTTP+SSE transport |
| `2025-03-26` | 2025-03-26 | Streamable HTTP introduced; HTTP+SSE deprecated |
| `2025-06-18` | 2025-06-18 | elicitation, structured tool output, OAuth protected-resource metadata; batching removed |
| `2025-11-25` | 2025-11-25 | the last initialize-based revision; tasks (experimental) in core; the legacy interop target of this season |
| `2026-07-28` | 2026-07-28 | **current stable**; stateless per-request model, MRTR, `server/discover`, tasks moved to an extension; the season's primary target |

---

## 6. How an engineer tracks this

The protocol is on a published release cadence with a formal change process. The tracking workflow this season models:

1. **On each revision release, read the changelog first** — `/specification/{revision}/changelog`, structured as *Major changes / Minor changes / Deprecated / Governance and process updates*. Major changes are your breaking-change review queue; the "Deprecated" section is your migration backlog. The full diff between revisions is published (for `2026-07-28`: the GitHub comparison `2025-11-25...2026-07-28`).
2. **Check the deprecation registry** — `/specification/2026-07-28/deprecated`. Map every feature you emit or consume against its *Deprecated-in* and *Earliest-removal* columns; anything you use that appears in the table gets a migration ticket with a deadline before the earliest removal date, plus slack for "removal may happen later" in the other direction — do not plan to ride a deprecated feature to its eligibility date.
3. **Follow the SEP process** — substantive changes land as *Specification Enhancement Proposals*: PR-derived numbering, markdown files in the repo's `seps/` directory, sponsor responsibilities, and status managed via PR labels (SEP-1850). The changelog cites the SEP behind every change (SEP-2575, SEP-2577, SEP-2322, SEP-2663, SEP-2596 in `2026-07-28`), so a SEP number is one click from the design rationale. Guidelines: `/community/sep-guidelines`; SEP index: the `seps/` directory in the official repository.
4. **Watch release-process signals** — the release-cycle page (`/community/release-cycle`) documents how revisions are cut; blog posts and roadmap updates from the maintainers announce upcoming breaking revisions and RCs before they land.
5. **Version-pin your protocol support** — a dual-era implementation should *declare* which revisions it serves (`supportedVersions` in `server/discover`) and *cite* the registry state in its own changelog. The season project does exactly this: its README lists supported revisions and the deprecation flags of everything it emits.

---

## 7. Sources

- Specification — *Deprecated Features* (`/specification/2026-07-28/deprecated`) — the registry table (§2 is verbatim)
- Specification — *Key Changes* (`/specification/2026-07-28/changelog`) — removals and deprecations with SEP references
- Specification — *Client Features: Roots / Sampling* and *Server Utilities: Logging* (`/specification/2026-07-28/...`) — per-feature deprecation notices with migration paths
- *Feature Lifecycle and Deprecation Policy* (`/community/feature-lifecycle`) — the Active/Deprecated/Removed states and the twelve-month window
- Specification — *Versioning and Compatibility* (`/specification/2026-07-28/basic/versioning`) — revision-era terminology
- SEPs: [SEP-2596](https://github.com/modelcontextprotocol/modelcontextprotocol/pull/2596) (lifecycle), [SEP-2577](https://github.com/modelcontextprotocol/modelcontextprotocol/pull/2577) (feature deprecations), [SEP-2575](https://github.com/modelcontextprotocol/modelcontextprotocol/pull/2575) (stateless core), [SEP-2322](https://github.com/modelcontextprotocol/modelcontextprotocol/pull/2322) (MRTR), [SEP-2663](https://github.com/modelcontextprotocol/modelcontextprotocol/pull/2663) (tasks extension)

Full register: [`../references/official-sources.md`](../references/official-sources.md).
