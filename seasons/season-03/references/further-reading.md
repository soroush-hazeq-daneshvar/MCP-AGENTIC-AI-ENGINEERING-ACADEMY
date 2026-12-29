# Further Reading

> Season 03 curated secondary reading · Last updated: 2026-12-21 · SDK pins: Python `mcp` **2.4.0**, TypeScript **2.6.0**, Rust `rmcp` **3.16.0**
> This is the honest list — not a bibliography of everything that exists, but the things that make you better at this season's work, in the order they will help. Every URL is real; the verification method is in [`official-sources.md`](official-sources.md).

---

## 1. How to use this list

Three rules:

1. **Primary beats secondary.** The SDK documentation pages below are the primary sources; everything else is commentary. When a blog and the docs disagree, the docs win — and when the docs and the wire disagree, the wire wins (you have the Season 02 harness to check).
2. **Pin before you read.** Anything written against `mcp` 1.x, `@modelcontextprotocol/sdk` (v1), or rmcp 2.x describes a different API surface. Section 8 lists the tells.
3. **URL note.** URLs printed verbatim in the SDKs' own READMEs are used as-is; deeper pages are given as repository doc paths with their site equivalents, derived by the documented `docs/<path>` → site mapping recorded in [`official-sources.md`](official-sources.md). If a site page has moved, the repository still has it.

---

## 2. Python SDK pages worth deep reading

Documentation site: https://py.sdk.modelcontextprotocol.io/ · Repository docs: https://github.com/modelcontextprotocol/python-sdk (`docs/`)

| Page | Why it rewards a slow read |
|---|---|
| **Tools** — https://py.sdk.modelcontextprotocol.io/servers/tools/ | The cleanest statement anywhere of "type hints are the contract": schema generation, defaults, `Field` constraints as self-correcting agents, annotations as hints-not-security. |
| **Structured Output** — https://py.sdk.modelcontextprotocol.io/servers/structured-output/ | The return-annotation-as-schema rule, the `{"result": ...}` wrapper table, and output validation as a data-integrity fence. Chapter 03-05 in miniature. |
| **The Context** — https://py.sdk.modelcontextprotocol.io/handlers/context/ | Injection-by-annotation, invisibility to the model, and the full per-request surface (`request_id`, `headers`, `session`, `lifespan_context`). |
| **Handling errors** — https://py.sdk.modelcontextprotocol.io/servers/handling-errors/ | The `ToolError`/`MCPError`/crash trichotomy and the one question that decides: *could a smarter model have avoided this?* |
| **Multi-round-trip requests** — https://py.sdk.modelcontextprotocol.io/handlers/multi-round-trip/ | The `requestState` seal — TTL, principal binding, request binding, question pinning, key rotation — is the most production-critical page in the corpus. |
| **Dependencies** — https://py.sdk.modelcontextprotocol.io/handlers/dependencies/ | `Resolve(...)` and the era-portable way to ask a question: one tool body, both eras. |
| **Subscriptions** (server) — https://py.sdk.modelcontextprotocol.io/handlers/subscriptions/ · (client) — https://py.sdk.modelcontextprotocol.io/client/subscriptions/ | The filter contract, the subscription-gate middleware, and the `SubscriptionBus` scaling story. |
| **Protocol versions** — https://py.sdk.modelcontextprotocol.io/protocol-versions/ | The four client modes (`auto`/`legacy`/pin/`prior_discover`) on two pages of prose. |
| **Serving legacy clients** — https://py.sdk.modelcontextprotocol.io/run/legacy-clients/ | Both eras on one app, the cost of a legacy session, and the one knob (`stateless_http`). |
| **Deploy & scale** — https://py.sdk.modelcontextprotocol.io/run/deploy/ | The Host allowlist (`421`), proxy headers, `requestState` keys + server name, and the subscription bus across replicas. Read before deploying anything. |
| **Testing** — https://py.sdk.modelcontextprotocol.io/get-started/testing/ | The in-process `Client(mcp)` pattern, `raise_exceptions=True`, era pinning in tests. |
| **Caching hints** — https://py.sdk.modelcontextprotocol.io/client/caching/ | The client cache's honest limits: no stale-if-error, no coalescing, notification eviction, the 24 h TTL cap. |
| **Deprecated features** — https://py.sdk.modelcontextprotocol.io/deprecated/ | What `2026-07-28` retired, what replaces it, and the pytest `filterwarnings` trick that turns a deprecated call into a test failure. |
| **What's new in v2** — https://py.sdk.modelcontextprotocol.io/whats-new/ | The v1→v2 rebuild explained: the shared dispatcher engine, `mcp-types`, snake_case attributes, `httpx2`. Historical context that is still current architecture. |

---

## 3. TypeScript SDK pages worth deep reading

Documentation site: https://ts.sdk.modelcontextprotocol.io/v2/ · Repository docs: https://github.com/modelcontextprotocol/typescript-sdk (`docs/`)

| Page | Why it rewards a slow read |
|---|---|
| **Build your first server** — https://ts.sdk.modelcontextprotocol.io/v2/get-started/first-server | The `registerTool` contract in one page: one Zod schema → JSON Schema, validation, and inferred handler types. |
| **Build your first client** — https://ts.sdk.modelcontextprotocol.io/v2/get-started/first-client | The client verbs and the model handoff: `listTools()` output maps one-to-one onto any tool-calling LLM API. |
| **Connect to a server** — https://ts.sdk.modelcontextprotocol.io/v2/clients/connect | Transports, `getDiscoverResult()` as the era signal, and clean teardown (`close()` rejects in-flight). |
| **Call tools, read resources, get prompts** — https://ts.sdk.modelcontextprotocol.io/v2/clients/calling | Page aggregation and `listMaxPages`, structured output narrowing, `onprogress` with `resetTimeoutOnProgress`. |
| **Subscribe to changes** — https://ts.sdk.modelcontextprotocol.io/v2/clients/subscriptions | `listen(filter)` vs the 2025-era `subscribeResource`, `honoredFilter`, and the `closed` reason taxonomy (`local`/`graceful`/`remote`). |
| **Cache responses** — https://ts.sdk.modelcontextprotocol.io/v2/clients/caching | `cacheHints` on the server, `cacheMode` on the client, `cachePartition` discipline for shared stores. |
| **Schema libraries** — https://ts.sdk.modelcontextprotocol.io/v2/advanced/schema-libraries | Standard Schema in practice: ArkType as-is, Valibot through `to-json-schema`, `fromJsonSchema`, and the runtime-selected validator. |
| **Packages and subpath exports** — https://ts.sdk.modelcontextprotocol.io/v2/get-started/packages | The nine-package layout and the runtime-neutral root entry / `./stdio` subpath rule — read before choosing import paths. |
| **Supporting protocol revision 2026-07-28** — https://ts.sdk.modelcontextprotocol.io/v2/migration/support-2026-07-28 | The deepest single document on the modern era in any of the three SDKs: probe policy (including the stdio sibling process), `requestState` codecs, per-era wire codecs, the era behavior matrix. |
| **API reference** — https://ts.sdk.modelcontextprotocol.io/v2/api/ | Exact signatures when the guides are not enough. |

---

## 4. Rust SDK pages worth deep reading

The Rust SDK's guide **is** the repository README — there is no separate site.

| Page | Why it rewards a slow read |
|---|---|
| **Repository README (the full walkthrough)** — https://github.com/modelcontextprotocol/rust-sdk | Tools, resources, prompts, sampling, elicitation (form + URL, `elicit_safe!`), roots, logging, completions, notifications, subscriptions, MRTR, tasks, caching, standard HTTP headers, stateless HTTP, transports, pagination, negotiation, JSON Schema 2020-12 — every section with runnable code. Read it in slices, one per chapter. |
| **`rmcp` crate README** — https://github.com/modelcontextprotocol/rust-sdk/tree/main/crates/rmcp | The feature-flag table and the transport matrix — the package layout IS the feature selection. |
| **`rmcp-macros` crate README** — https://github.com/modelcontextprotocol/rust-sdk/tree/main/crates/rmcp-macros | The macro catalog: when `#[tool_router(server_handler)]` suffices vs the two-block `#[tool_router]` + `#[tool_handler]` form. |
| **API reference** — https://docs.rs/rmcp | Generated signatures for everything the README demonstrates. |
| **Examples** — https://github.com/modelcontextprotocol/rust-sdk/tree/main/examples | Runnable server/client pairs per feature (stdio, streamable HTTP, subscriptions, MRTR, tasks, elicitation). The best template source for the `logsearch-mcp` server. |

---

## 5. The MCP Inspector

**Repository:** https://github.com/modelcontextprotocol/inspector

An open-source, browser-based client maintained alongside the protocol, and the cheapest independent implementation you can point at your servers. Season 03 uses it three ways:

- `uv run mcp dev server.py` — the Python CLI integration, for Python servers.
- `npx @modelcontextprotocol/inspector <command>` — for any stdio server (TypeScript, Rust).
- `npx @modelcontextprotocol/inspector --cli <command> --method tools/list` — a non-interactive smoke, used by the Rust SDK's own examples and by the fleet checklist.

Why it matters beyond convenience: your tests and your server can agree and both be wrong; the Inspector is a second opinion from a different codebase. The fleet's smoke checklist is in [`../architecture/05-fleet-architecture.md`](../architecture/05-fleet-architecture.md) §8.

---

## 6. Season 02 lessons to re-skim

Season 03 assumes the wire is already in your head. Five Season 02 chapters are load-bearing; re-skim them before the matching Season 03 chapter:

| Season 02 lesson | Re-skim before | What to refresh |
|---|---|---|
| **02-04 — Connection Lifecycle and Negotiation** — [`../../season-02/lessons/02-04-connection-lifecycle-and-negotiation.md`](../../season-02/lessons/02-04-connection-lifecycle-and-negotiation.md) | 03-01, 03-08 | per-request `_meta` negotiation, `server/discover`, `-32022` recovery, era detection on both transports — this is exactly what the SDK `Client`s automate |
| **02-05 — Tools** — [`../../season-02/lessons/02-05-tools.md`](../../season-02/lessons/02-05-tools.md) | 03-02, 03-05 | `tools/list`/`tools/call`, `isError`, `inputSchema`/`outputSchema`, annotations — what the decorators compile to |
| **02-09 — Client Features: Sampling, Roots, Elicitation** — [`../../season-02/lessons/02-09-client-features-sampling-roots-elicitation.md`](../../season-02/lessons/02-09-client-features-sampling-roots-elicitation.md) | 03-08, 03-09 | MRTR end-to-end: `InputRequiredResult`, `inputResponses`, `requestState` — the SDK auto-loop is this lesson, industrialized |
| **02-11 — Transports: stdio and Streamable HTTP** — [`../../season-02/lessons/02-11-transports-stdio-and-streamable-http.md`](../../season-02/lessons/02-11-transports-stdio-and-streamable-http.md) | 03-06, 03-07, 03-10 | POST/SSE duality, standard headers, Origin validation, what `2026-07-28` removed — the transports the SDKs ship |
| **02-12 — Versioning, Errors, Interoperability, SEP Process** — [`../../season-02/lessons/02-12-versioning-errors-interoperability-sep-process.md`](../../season-02/lessons/02-12-versioning-errors-interoperability-sep-process.md) | 03-09, 03-12 | the error-code partition and the deprecation machinery — the taxonomy behind every SDK error surface |

---

## 7. The v1→v2 migration guides, as historical context

You are not migrating — you are learning v2 fresh — but the migration guides are the best architectural documents the SDKs publish, because a migration guide must say precisely what changed and why. Read them as design rationale:

| Guide | URL | What it explains |
|---|---|---|
| Python — *What's new in v2* | https://py.sdk.modelcontextprotocol.io/whats-new/ | the SDK rebuild (`MCPServer`, the first-class `Client`, the shared dispatcher engine) and the protocol move to `2026-07-28`, in one tour |
| Python — *Migration guide* | https://py.sdk.modelcontextprotocol.io/migration/ | every breaking change with before/after code; the `mcp-types` split; snake_case attributes |
| Python — v1 docs | https://py.sdk.modelcontextprotocol.io/v1/ | the `FastMCP` era, for recognizing old tutorials on sight |
| TypeScript — *Upgrade to v2* | https://ts.sdk.modelcontextprotocol.io/v2/migration/upgrade-to-v2 | the package split (`@modelcontextprotocol/sdk` → `server` + `client`), the codemod, and what the codemod cannot fix |
| TypeScript — codemod | https://github.com/modelcontextprotocol/typescript-sdk/blob/main/packages/codemod/README.md | `npx @modelcontextprotocol/codemod@latest v1-to-v2 .` — read to learn the import-path mapping |
| TypeScript — v1 docs | https://ts.sdk.modelcontextprotocol.io/ | the `@modelcontextprotocol/sdk` era |
| Rust — 3.x migration | https://github.com/modelcontextprotocol/rust-sdk/discussions/969 | rmcp's breaking changes and upgrade path |

---

## 8. What not to read (and how to stay safe)

An honest list includes the traps:

- **v1-era Python tutorials** — anything importing `from mcp.server.fastmcp import FastMCP` or calling `ctx.info(...)` as a normal logging path describes the pre-v2 SDK. The import path is gone, not deprecated, and protocol logging is deprecated on the wire.
- **v1-era TypeScript tutorials** — anything importing `@modelcontextprotocol/sdk/server/mcp.js` or similar deep file paths. The v2 packages declare an `exports` map; those paths do not resolve, and the API around them changed.
- **Unpinned blog posts and AI-generated API references.** The three SDKs are moving fast; an article that does not name its SDK version is unfalsifiable. The tells: no version pin, `FastMCP`, `@modelcontextprotocol/sdk`, `initialize`-only examples presented as current, no mention of the two eras.
- **The deprecated capabilities presented as the way things work.** Sampling, roots, and protocol logging are deprecated (SEP-2577); `ping` is removed at `2026-07-28`. Material that builds a curriculum on them is teaching the past.

The defense is the one this season uses everywhere: **check the claim against the pinned docs** ([`official-sources.md`](official-sources.md)), and when it matters, **check it against the wire** — you built one in Season 02.
