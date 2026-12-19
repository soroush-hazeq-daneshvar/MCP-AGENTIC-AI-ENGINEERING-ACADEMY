# Further Reading

> Season 02 curated secondary reading · Last updated: 2026-12-19
> This is the honest list — not a bibliography of everything that exists, but the things that make you better at this season's work, in the order they will help.

---

## 1. Primary documents to have open while studying

These are listed here because you will return to them throughout the season and should bookmark them.

### The `2026-07-28` changelog as a study document

**URL:** https://modelcontextprotocol.io/specification/2026-07-28/changelog

The changelog is structured as *Major changes* / *Minor changes* / *Deprecated* / *Governance and process updates*, and every change cites the SEP (Specification Enhancement Proposal) that drove it. Reading it alongside the lessons will save you hours of "why did they do it this way?" — the answer is usually in the SEP rationale, linked from the changelog entry. It is also your pre-flight checklist: every breaking change from `2025-11-25` through `2026-07-28` is recorded there, and you will implement most of them in the season project.

### The deprecation registry

**URL:** https://modelcontextprotocol.io/specification/2026-07-28/deprecated

Six rows, four sources of truth, one binding policy. Keep the registry open while you work through 02-09 (Sampling, Roots) and 02-12 (interoperability and the SEP process). It answers the question "can I still use this?" with a date. The deprecation-map architecture document ([`../architecture/05-deprecation-map.md`](../architecture/05-deprecation-map.md)) compresses it into a decision workflow.

### The canonical TypeScript schema

**URL:** https://github.com/modelcontextprotocol/modelcontextprotocol/blob/main/schema/2026-07-28/schema.ts

3,212 lines; the source of truth for every message shape. You will be consulting it constantly during the season project whenever the prose specification is ambiguous about a field type or optionality. It is technical but readable — the type names match the spec page titles, and the JSDoc comments quote the normative rules. The JSON Schema export (`schema.json`, 155 definitions) at the same path is useful for automated validation in your labs.

---

## 2. Architectural lineage

### The Language Server Protocol (LSP)

**URL:** https://microsoft.github.io/language-server-protocol/

MCP "takes some inspiration from" LSP, per the specification's own overview. The similarities are real and the differences are instructive:

- **Similar:** the host–client–server architecture, JSON-RPC 2.0 as the wire format, a well-known specification with client ↔ server capability negotiation, and standardized transports.
- **Different:** LSP is *connection-scoped* (one server per IDE workspace); `2026-07-28` MCP is *stateless per-request*. LSP servers initiate JSON-RPC requests (e.g. `textDocument/publishDiagnostics`); `2026-07-28` MCP servers do not — MRTR replaced that.

Reading LSP is not required for this season, but a senior infra engineer who glances at its architecture page will immediately see where MCP diverged and why.

---

## 3. Season 01 lessons to re-skim

Three Season 01 chapters are direct prerequisites; re-reading them before Season 02 saves confusion:

| Season 01 lesson | What to re-skim | Why |
|---|---|---|
| **01-03 — JSON-RPC 2.0** | the request/notification/response grammar; `id` correlation rules; the error taxonomy | MCP's layer 0 is JSON-RPC 2.0, and everything above it assumes you know the base. The `id` uniqueness rule (`MUST NOT` match any in-flight request) becomes critical when MRTR retries introduce new IDs. |
| **01-04 — HTTP and Transport Fundamentals** | HTTP methods, status codes, `Content-Type` negotiation, SSE framing | Streamable HTTP in 02-11 uses POST with `Accept: application/json, text/event-stream`, SSE response streams, and `202 Accepted` for notifications — all of which 01-04 taught the fundamentals for. |
| **01-14 — Function Calling, Structured Outputs, and Tool Use** | the manually written tool-calling loop; structured-output validation with Pydantic/JSON Schema | MCP tools (`tools/list`, `tools/call`, `isError` semantics, `inputSchema`/`outputSchema`) are the protocolized version of the loop you built in 01-14. Recognizing the loop inside the protocol is the insight that connects the seasons. |

If you skipped 01-07 (TypeScript) or 01-08 (Rust) during Season 01, that is fine for this season — the protocol labs are Python, and the only Node.js requirement is for the MCP Inspector smoke test in the season project.

---

## 4. The MCP Inspector

**Repository:** https://github.com/modelcontextprotocol/inspector

An open-source, browser-based testing tool maintained alongside the protocol. The season project uses it for one smoke test — connect your server (on stdio or Streamable HTTP) to the Inspector, walk a complete lifecycle with discovery, and verify the tool tab renders your tools correctly.

Why the Inspector, not a hand-written integration test: it is an independent implementation, which means a test your own server passes might expose a conformance bug the Inspector catches (or vice versa — both bugs are educational). The debugging page in the official documentation (`/docs/2026-07-28/tools/debugging`) points to it.

---

## 5. The SDK repositories — previews, not curriculum

The official SDKs are **Season 03** subjects, but knowing they exist and where they live helps you orient:

| SDK | Repository | Language |
|---|---|---|
| MCP Python SDK (`mcp` v2) | https://github.com/modelcontextprotocol/python-sdk | Python |
| MCP TypeScript Server SDK | https://github.com/modelcontextprotocol/typescript-sdk (split packages: `@modelcontextprotocol/server`, `@modelcontextprotocol/client`) | TypeScript/Node.js |
| MCP Rust SDK (`rmcp`) | https://github.com/modelcontextprotocol/rust-sdk | Rust |

**Do not read SDK source code during Season 02.** The point of the season is to build the protocol from the specification so that when you *do* read the SDKs in Season 03, you can see exactly what they automate and you can debug them when they misbehave. Looking ahead at SDK internals will make the raw-protocol work feel like unnecessary re-implementation — and it is, deliberately, for the diagnostic skill it builds. The SDK repositories are listed here only for orientation; treat them as off-limits until Season 03.

---

## 6. Real deployments and ecosystem

### The MCP Blog

**Repository (verified):** https://github.com/modelcontextprotocol/modelcontextprotocol/tree/main/blog/content/posts — also published on the official site's blog.

The official blog carries release announcements, roadmap updates, and technical posts that often clarify the motivation behind specification changes. Two posts in particular illuminate this season's target revision (both in the repository directory above):

- **"MCP `2026-07-28` Specification Release"** (2026-07-28) — the GA announcement for the revision, with the stateless-core rationale presented for a general audience.
- **"MCP `2026-07-28` Release Candidate"** (2026-05-21) — the RC preview that showed what was coming; often clearer about the *why* than the final changelog.

### The Roadmap

**URL:** https://modelcontextprotocol.io/development/roadmap

The public backlog for future MCP revisions. Useful for understanding which deprecated features are most likely to be removed next, and for seeing what extensions and patterns are being formalized. Not required reading — a bookmark for when 02-12's SEP material makes you curious about what's in the pipeline.

### The OpenTelemetry MCP Semantic Conventions

**URL:** https://opentelemetry.io/docs/specs/semconv/gen-ai/mcp/

MCP has first-class OpenTelemetry support through the `traceparent`, `tracestate`, and `baggage` `_meta` keys. If your shop already runs OTel, this page tells you what to instrument. The season project does not require OTel, but the architecture was designed so you can bolt it on later without changing any protocol logic.

---

## 7. What is **not** on this list — and why

1. **Blog posts and tutorials from third-party sites (Medium, Dev.to, etc.).** The specification is the source of truth; third-party tutorials written against `2025-03-26` or `2025-11-25` often describe behaviors that no longer exist (initialize handshake, server-initiated requests, sessions, ping). Reading them before mastering the current specification produces a mental model you then have to unlearn.
2. **SDK API references.** Season 03 material; reading them now short-circuits the raw-protocol learning.
3. **The MCP Registry (the official server directory).** Server discovery and distribution is a build-time concern, not a wire-protocol concern.
4. **MCP Apps and Skills extensions.** Extensions beyond `io.modelcontextprotocol/tasks` are out of scope for this season; they will appear in Season 06 (advanced MCP integration patterns).

---

*The verified source register is at [`official-sources.md`](official-sources.md). When a claim about the protocol appears in a lesson, lab, or architecture document, it must be traceable to a row in that register — not to this reading list. This list is curated enrichment for engineers who want depth beyond the specification itself.*
