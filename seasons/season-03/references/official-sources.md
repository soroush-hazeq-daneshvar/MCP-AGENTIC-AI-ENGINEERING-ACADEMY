# Official Sources — Verified Register

> Season 03 reference · Verification date: **2026-12-21** · SDK pins: Python `mcp` **2.4.0** · TypeScript `@modelcontextprotocol/server` / `client` **2.6.0** · Rust `rmcp` **3.16.0**
> Every SDK claim in this season is traceable to an entry in this register. If a claim cannot be traced here, it does not belong in the season.

---

## Verification method (read this first)

During Season 03 authoring, the three SDKs' **documentation trees were downloaded from the official GitHub repositories** (`modelcontextprotocol/python-sdk`, `modelcontextprotocol/typescript-sdk`, `modelcontextprotocol/rust-sdk`, `main` branches) into the local SDK corpus, and every SDK claim in this season was written against those files — never from memory. The documentation **sites** below are the canonical published paths for the same content; the repositories are the durable source. If a site page has moved by the time you read this, the repository still has it.

Consequences for the reader:

- "Verified" below means: content read from the repository snapshot on 2026-12-21, or a URL printed verbatim inside a document so verified (READMEs, in-doc links).
- Version pins were verified against the package registries (PyPI, npm, crates.io) on 2026-12-21. Labs record the pins at install time; if a newer version has shipped, re-verify before trusting any API claim in this season.
- The MCP specification itself is Season 02's verified territory; its register is carried forward in Section 4 rather than duplicated.

---

## 1. The three official SDKs

### 1.1 Python SDK — `mcp` 2.4.0

| Source | URL | Used for | Verified |
|---|---|---|---|
| Repository | https://github.com/modelcontextprotocol/python-sdk | the SDK source; docs live in `docs/` in the repo | 2026-12-21 (repo) |
| Documentation site | https://py.sdk.modelcontextprotocol.io/ | the full guides: servers (tools, resources, prompts, structured output, completions, errors), handlers (context, progress, cancellation, logging, MRTR, subscriptions, lifespan, dependencies, elicitation), client, running/deploying, migration | 2026-12-21 (repo → site mapping) |
| Get started | https://py.sdk.modelcontextprotocol.io/get-started/ | installation, first steps, testing, real hosts | 2026-12-21 (README link) |
| API reference | https://py.sdk.modelcontextprotocol.io/api/mcp/ | exact signatures | 2026-12-21 (README link) |
| What's new in v2 | https://py.sdk.modelcontextprotocol.io/whats-new/ | the v1→v2 rebuild: `MCPServer`, the `Client`, the dispatcher engine, `2026-07-28` protocol changes | 2026-12-21 (README link) |
| Migration guide | https://py.sdk.modelcontextprotocol.io/migration/ | every breaking change, with before/after code | 2026-12-21 (README link) |
| v1 documentation | https://py.sdk.modelcontextprotocol.io/v1/ | the legacy line, for historical context | 2026-12-21 (whats-new link) |
| PyPI package | https://pypi.org/project/mcp/ | the `mcp` distribution (install `mcp[cli]` for the CLI) | 2026-12-21 (README badge) |

### 1.2 TypeScript SDK — `@modelcontextprotocol/server` / `client` 2.6.0

| Source | URL | Used for | Verified |
|---|---|---|---|
| Repository | https://github.com/modelcontextprotocol/typescript-sdk | the SDK source; v2 docs live in `docs/` in the repo | 2026-12-21 (repo) |
| v2 documentation site | https://ts.sdk.modelcontextprotocol.io/v2/ | the v2 guides: get-started, servers, clients (connect, calling, events, subscriptions, tasks, caching, middleware), serving, advanced (schema libraries, wire schemas, extensions, custom methods) | 2026-12-21 (repo → site mapping) |
| v2 API reference | https://ts.sdk.modelcontextprotocol.io/v2/api/ | exact signatures | 2026-12-21 (README link) |
| v1 documentation site | https://ts.sdk.modelcontextprotocol.io/ | the v1 (`@modelcontextprotocol/sdk`) line — legacy, bugfix-only until at least 2027-01-27 | 2026-12-21 (README link) |
| v1.x branch | https://github.com/modelcontextprotocol/typescript-sdk/tree/v1.x | v1 source and fixes | 2026-12-21 (README link) |
| Upgrade to v2 guide | https://ts.sdk.modelcontextprotocol.io/v2/migration/upgrade-to-v2 | the v1→v2 package migration (codemod + manual steps) | 2026-12-21 (README link) |
| Supporting `2026-07-28` | https://ts.sdk.modelcontextprotocol.io/v2/migration/support-2026-07-28 | `versionNegotiation`, `createMcpHandler`, `requestState`, per-era codecs, MRTR, `subscriptions/listen` | 2026-12-21 (repo, `docs/migration/`) |
| Codemod README | https://github.com/modelcontextprotocol/typescript-sdk/blob/main/packages/codemod/README.md | the `npx @modelcontextprotocol/codemod v1-to-v2` tool | 2026-12-21 (repo link) |
| Examples | https://github.com/modelcontextprotocol/typescript-sdk/tree/main/examples | runnable client/server example pairs | 2026-12-21 (README link) |
| npm packages | https://www.npmjs.com/package/@modelcontextprotocol/server · https://www.npmjs.com/package/@modelcontextprotocol/client | the split v2 packages | 2026-12-21 (README badges) |

### 1.3 Rust SDK — `rmcp` 3.16.0

| Source | URL | Used for | Verified |
|---|---|---|---|
| Repository | https://github.com/modelcontextprotocol/rust-sdk | the SDK source; the repository `README.md` **is** the usage guide (tools, resources, prompts, sampling, elicitation, roots, logging, completions, notifications, subscriptions, MRTR, tasks, caching, HTTP headers, stateless HTTP, transports, pagination, negotiation, JSON Schema 2020-12) | 2026-12-21 (repo) |
| API reference (docs.rs) | https://docs.rs/rmcp | generated API documentation for the `rmcp` crate | 2026-12-21 (README badge) |
| Macros crate docs | https://docs.rs/rmcp-macros | the `#[tool]` / `#[tool_router]` / `#[prompt]` proc-macro reference | 2026-12-21 (crate README badge) |
| `rmcp` crate README | https://github.com/modelcontextprotocol/rust-sdk/tree/main/crates/rmcp | feature flags (server, client, macros, schemars, transports, auth) and the transport table | 2026-12-21 (repo) |
| `rmcp-macros` crate README | https://github.com/modelcontextprotocol/rust-sdk/tree/main/crates/rmcp-macros | the macro catalog and two-block vs `server_handler` forms | 2026-12-21 (repo) |
| 3.x migration guide | https://github.com/modelcontextprotocol/rust-sdk/discussions/969 | breaking changes and upgrade instructions for 3.x | 2026-12-21 (README link) |
| Examples | https://github.com/modelcontextprotocol/rust-sdk/tree/main/examples | runnable server/client examples (stdio, streamable HTTP, subscriptions, MRTR, tasks, elicitation) | 2026-12-21 (repo) |
| crates.io package | https://crates.io/crates/rmcp | the `rmcp` crate (`cargo add rmcp --features server`) | 2026-12-21 (README badge) |

### 1.4 Cross-SDK standards the SDKs cite

| Source | URL | Used for | Verified |
|---|---|---|---|
| Standard Schema | https://standardschema.dev/ | the schema interface the TypeScript SDK accepts (Zod v4, Valibot, ArkType) | 2026-12-21 (TS README link) |
| JSON Schema 2020-12 | https://json-schema.org/draft/2020-12/schema | the dialect all three SDKs emit for `inputSchema`/`outputSchema` | 2026-12-21 (carried from the Season 02 register; cited by the Rust README) |
| MCP specification (`2026-07-28`) | https://modelcontextprotocol.io/specification/2026-07-28 | the protocol all three SDKs implement | 2026-12-21 (cited by all three SDK READMEs) |

---

## 2. Version pins (binding for this season)

| SDK | Version (verified 2026-12-21) | Install | Notes |
|---|---|---|---|
| Python `mcp` | **2.4.0** (PyPI) | `uv add "mcp[cli]"` | requires Python ≥ 3.11; the `cli` extra adds `mcp dev` / `mcp run` / `mcp install` |
| TypeScript `@modelcontextprotocol/server` / `client` | **2.6.0** (npm) | `npm install @modelcontextprotocol/server` · `npm install @modelcontextprotocol/client` | v2 line; v1 (`@modelcontextprotocol/sdk`) is legacy, bugfix-only until at least 2027-01-27 |
| Rust `rmcp` | **3.16.0** (crates.io) | `cargo add rmcp --features server` | tokio-based; `macros` and `server` features are on by default |

These pins are recorded in the season README, every lab's Required Packages cell, and the architecture documents. **Do not teach SDK behavior from a different version without re-verifying.**

---

## 3. Tooling

| Source | URL | Used for | Verified |
|---|---|---|---|
| MCP Inspector | https://github.com/modelcontextprotocol/inspector | the independent-implementation smoke test: `uv run mcp dev server.py` (Python CLI integration), `npx @modelcontextprotocol/inspector <command>` (any stdio server), `--cli` mode for scripted smoke runs | 2026-12-21 (repo; referenced by all three SDKs' docs) |

---

## 4. Season 02 spec references, carried forward

The MCP specification register (revision `2026-07-28`, verified 2026-12-19 against the `modelcontextprotocol/modelcontextprotocol` repository) lives in [`../../season-02/references/official-sources.md`](../../season-02/references/official-sources.md) and remains binding for all wire-level claims in Season 03. The pages this season touches most:

| Spec page | URL | Season 03 touchpoints |
|---|---|---|
| Specification root | https://modelcontextprotocol.io/specification/2026-07-28 | era facts, statelessness, `_meta` |
| Versioning and Compatibility | https://modelcontextprotocol.io/specification/2026-07-28/basic/versioning | era detection, `-32022`, what each SDK's negotiation compiles to |
| Transports — stdio | https://modelcontextprotocol.io/specification/2026-07-28/basic/transports/stdio | subprocess servers, the era probe |
| Transports — Streamable HTTP | https://modelcontextprotocol.io/specification/2026-07-28/basic/transports/streamable-http | headers, POST/SSE, Origin validation, removals |
| Server Features — Tools | https://modelcontextprotocol.io/specification/2026-07-28/server/tools | `inputSchema`/`outputSchema`, `isError`, MRTR |
| Server Features — Resources | https://modelcontextprotocol.io/specification/2026-07-28/server/resources | templates, subscriptions |
| Server Features — Prompts | https://modelcontextprotocol.io/specification/2026-07-28/server/prompts | argument lists, rendering |
| Server Utilities — Caching | https://modelcontextprotocol.io/specification/2026-07-28/server/utilities/caching | `ttlMs` / `cacheScope` |
| Server Utilities — Completion | https://modelcontextprotocol.io/specification/2026-07-28/server/utilities/completion | `completion/complete` |
| Server Utilities — Logging | https://modelcontextprotocol.io/specification/2026-07-28/server/utilities/logging | deprecated capability (SEP-2577) |
| Server Utilities — Pagination | https://modelcontextprotocol.io/specification/2026-07-28/server/utilities/pagination | cursors, page budgets |
| Client Features — Elicitation | https://modelcontextprotocol.io/specification/2026-07-28/client/elicitation | form/URL modes |
| Client Features — Roots / Sampling | https://modelcontextprotocol.io/specification/2026-07-28/client/roots · https://modelcontextprotocol.io/specification/2026-07-28/client/sampling | deprecated capabilities carried by MRTR |
| Subscriptions | https://modelcontextprotocol.io/specification/2026-07-28/basic/patterns/subscriptions | `subscriptions/listen`, acknowledgment, `subscriptionId` |
| Multi Round-Trip Requests | https://modelcontextprotocol.io/specification/2026-07-28/basic/patterns/mrtr | `InputRequiredResult`, `requestState` integrity |
| Deprecated features registry | https://modelcontextprotocol.io/specification/2026-07-28/deprecated | what each SDK still implements but warns about |
| Key changes (changelog) | https://modelcontextprotocol.io/specification/2026-07-28/changelog | every `2025-11-25 → 2026-07-28` change, with SEP references |
| Canonical TypeScript schema | https://github.com/modelcontextprotocol/modelcontextprotocol/blob/main/schema/2026-07-28/schema.ts | the wire shapes the SDKs compile to; used for conformance tests |
| JSON Schema export | https://github.com/modelcontextprotocol/modelcontextprotocol/blob/main/schema/2026-07-28/schema.json | automated conformance validation (Level 4 testing) |

---

## 5. Maintenance

This register is a snapshot. When an SDK releases:

1. Re-read its changelog/migration guide first (Python: *What's new* + *Migration guide*; TypeScript: `upgrade-to-v2.md` + `support-2026-07-28.md`; Rust: the 3.x migration discussion).
2. Re-verify the changed surfaces against the repository docs before teaching them.
3. Update the version pins here, in [`../README.md`](../README.md), and in [`../architecture/01-sdk-mapping-table.md`](../architecture/01-sdk-mapping-table.md) together; they must never drift apart.
4. When a new MCP revision lands, re-run the Season 02 register's maintenance procedure first — the SDKs follow the spec, not the other way around.

Curated secondary reading (which SDK pages reward deep study, and which Season 02 lessons to re-skim) is in [`further-reading.md`](further-reading.md). Everything else — blogs, tutorials, AI-generated API references — is deliberately kept out of this register.
