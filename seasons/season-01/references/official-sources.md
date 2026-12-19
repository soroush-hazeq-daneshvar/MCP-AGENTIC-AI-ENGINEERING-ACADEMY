# Season 01 — Official Sources Register

> **Verified:** 2026-12-19 · **Scope:** primary sources used to write and fact-check Season 01 lessons, labs, and architecture documents.
> **Rule:** every normative claim in Season 01 traces to a source in this register. No tutorials, no blog posts, no secondhand summaries for normative material.

---

## Primary sources

| Source | URL | Used for | Verified (2026-12-19) | Stability notes |
|---|---|---|---|---|
| RFC 8259 — The JavaScript Object Notation (JSON) Data Interchange Syntax | https://www.rfc-editor.org/rfc/rfc8259 | 01-02: JSON grammar, number/string interoperability rules | ✅ | IETF Standards Track (2017); effectively frozen |
| JSON-RPC 2.0 Specification | https://www.jsonrpc.org/specification | 01-03, `architecture/02`: request/response/notification, `id` correlation, error taxonomy | ✅ | Unchanged since 2009; maximally stable |
| JSON Schema — specification page (current draft: 2020-12) | https://json-schema.org/specification | 01-02, 01-14: schema vocabulary; direct draft links: https://json-schema.org/draft/2020-12/json-schema-core.html and https://json-schema.org/draft/2020-12/json-schema-validation.html | ✅ | 2020-12 is the current stable draft; site reorganized occasionally, draft URLs stable |
| Model Context Protocol — specification site | https://modelcontextprotocol.io | Season 01 context: what Season 02 builds on (see verification note below) | ⚠️ via mirror | Versioned by date; latest stable **2026-07-28**, previous **2025-11-25**; JSON-RPC 2.0 wire format; STDIO + Streamable HTTP transports |
| MCP specification repository | https://github.com/modelcontextprotocol/specification | Canonical versioned spec text; changelog between revisions | ✅ | Date-versioned releases; watch the changelog between seasons |
| MCP Python SDK | https://github.com/modelcontextprotocol/python-sdk | Seasons 02–03 subject (not used in Season 01 code); cited so learners know what is coming | ✅ | Package `mcp` v2; API surface evolves with spec revisions |
| MCP TypeScript SDK | https://github.com/modelcontextprotocol/typescript-sdk | Seasons 02–03 subject (not used in Season 01 code) | ✅ | v2 split packages (`@modelcontextprotocol/server` + `@modelcontextprotocol/client` per academy baseline) |
| MCP Rust SDK | https://github.com/modelcontextprotocol/rust-sdk | Seasons 02–03 subject (not used in Season 01 code) | ✅ | Crate `rmcp`; younger than the Python/TS SDKs — expect more churn |
| MCP Inspector | https://github.com/modelcontextprotocol/inspector | Seasons 02–04: protocol debugging tooling | ✅ | Actively developed; UI and flags change frequently |
| Ollama — API reference (docs/api.md) | https://github.com/ollama/ollama/blob/main/docs/api.md | 01-13, 01-14, all Ollama labs: `/api/generate`, `/api/chat`, `/api/embed`, `/api/tags`, `/api/show`, `/api/version`, `/api/ps` at `http://localhost:11434` | ✅ | Living document on `main`; endpoint set and options evolve with releases — re-check per version |
| Ollama — documentation site | https://docs.ollama.com | Setup, model management, structured outputs (`format` with JSON schema) | ✅ | Newer official docs site; pages migrate as content reorganizes |
| Ollama — model library | https://ollama.com/library | Model cards for `llama3.2` (https://ollama.com/library/llama3.2) and `all-minilm` (https://ollama.com/library/all-minilm): sizes, tags, context length | ✅ | Pages update with new tags/quantizations; verify the tag you pull |
| Python — `asyncio` documentation | https://docs.python.org/3/library/asyncio.html | 01-05, 01-06, `architecture/01`: event loop, tasks, `TaskGroup` (3.11+), timeouts, cancellation | ✅ | Version-stable URL; feature availability tied to Python version — features are marked version-dependent in lessons |
| httpx | https://www.python-httpx.org | Async HTTP client used in Season 01 labs and the Ops Assistant | ✅ | Stable project; API follows semver |
| Pydantic | https://docs.pydantic.dev | 01-02, 01-14: validation, `model_validate_json`, structured-output types | ✅ | v2 documentation; v1 docs archived separately — do not mix them |
| jsonschema (Python) | https://python-jsonschema.readthedocs.io | 01-02: schema validation against draft 2020-12 | ✅ | Supported draft families vary by release; check the release notes |
| Node.js — Learn (official docs) | https://nodejs.org/en/learn | 01-07: async patterns, modules, runtime behavior | ✅ | Docs URL structure has changed across Node releases; this is the current entry path |
| Node.js — Event loop, timers, and `process.nextTick` | https://nodejs.org/en/learn/asynchronous-work/event-loop-timers-and-nextticks | 01-07, `architecture/01`: the Node event-loop model | ✅ | Classic guide; wording updated over time, model unchanged |
| TypeScript — official documentation | https://www.typescriptlang.org/docs/ | 01-07: type system, `Promise`, async/await typing | ✅ | Stable entry point; Handbook occasionally reorganized |
| The Rust Programming Language ("the Book") | https://doc.rust-lang.org/book/ | 01-08: ownership, borrowing, `Result`, modules | ✅ | Updated per edition; URL stable |
| Tokio | https://tokio.rs | 01-08: async runtime, tutorial (https://tokio.rs/tokio/tutorial), API docs | ✅ | API follows semver; tutorial maintained with the crate |
| serde | https://serde.rs | 01-08: serialization/deserialization in Rust | ✅ | Stable; the de facto Rust serialization framework |
| NumPy | https://numpy.org/doc/ | 01-09, 01-10, 01-12: vectors, matrices, dot products, cosine similarity | ✅ | Version-stable URL; core API stable |
| "Attention Is All You Need" — Vaswani et al., 2017 | https://arxiv.org/abs/1706.03762 | 01-10: the transformer paper (attention, positional encoding) | ✅ | Immutable paper record |
| Andrej Karpathy — site and "Neural Networks: Zero to Hero" series | https://karpathy.github.io | 01-09, 01-10: from-scratch neural network and GPT intuition | ✅ | Personal site; stable; the video series is linked from there |
| RFC 9110 — HTTP Semantics | https://www.rfc-editor.org/rfc/rfc9110 | 01-04: methods, status codes, headers, content negotiation | ✅ | Standards Track; obsoletes RFC 7231 |

---

## Verification note — modelcontextprotocol.io

The `modelcontextprotocol.io` pages **could not be fetched from the authoring environment on 2026-12-19**. The MCP facts used in Season 01 (latest stable revision **2026-07-28**, previous **2025-11-25**, JSON-RPC 2.0 wire format, STDIO + Streamable HTTP transports, official SDK landscape) were verified via the **official GitHub mirrors** (`github.com/modelcontextprotocol/specification` and the SDK repositories listed above). **Re-check `modelcontextprotocol.io` links at use time**; treat the GitHub specification repository as the canonical fallback.

---

## Local service baseline (verified 2026-12-19)

Season 01 runs against a local Ollama server at `http://localhost:11434`:

- **Generation:** `llama3.2` (3B) — https://ollama.com/library/llama3.2
- **Embeddings:** `all-minilm` (384-dimensional) — https://ollama.com/library/all-minilm
- **Endpoints used:** `/api/generate`, `/api/chat`, `/api/embed`, `/api/tags`, `/api/show`, `/api/version`, `/api/ps`
- **No paid APIs** are used anywhere in Season 01; external LLM providers appear only as optional extensions in later seasons.

Model tags, default options (including the context window default), and endpoint behavior are **version-dependent**: pin your installed version, and re-verify against the API reference when you upgrade.

---

## How this register is used

1. **Lessons** cite these sources for normative claims; anything version-dependent is marked in the text.
2. **Labs** verify environment facts (`/api/version`, `/api/tags`) against this baseline before running.
3. **Later seasons** inherit this register and extend it; the academy-wide register lives in `curriculum/research-references.md`.
4. **Link hygiene:** all URLs above were checked on 2026-12-19. If a link rots, prefer the primary domain's own index over third-party mirrors, and record the new URL in this register.

*Optional reading beyond these primary sources: `references/further-reading.md` — curated, explicitly optional, never normative.*
