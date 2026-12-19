# Research References — Verified Source Register

**Verification date:** 2026-12-19. Every source below was checked against the primary location on this date. Per-season reference files (`seasons/<season>/references/`) hold chapter-specific citations with the same discipline.

**Verification method note:** `modelcontextprotocol.io` pages could not be fetched from the authoring environment on 2026-12-19 (transport errors); the MCP specification, SDKs, and documentation were verified via the official GitHub mirrors, which carry the same authoritative content. Links are re-verified at point of use in each season.

---

## 1. MCP — specification and official SDKs

| Source | URL | Status at verification | Used for |
|---|---|---|---|
| MCP specification (site) | https://modelcontextprotocol.io/specification/2026-07-28 | Latest stable revision `2026-07-28`; `2025-11-25` fully supported | S02, S03, S04 |
| MCP spec + schema repo | https://github.com/modelcontextprotocol/modelcontextprotocol | Schema authored in TypeScript, published as JSON Schema (`schema/2026-07-28/`) | S02 |
| SEP process | https://modelcontextprotocol.io/community/sep-guidelines | Specification Enhancement Proposals govern spec evolution | S02 (SEP-2577 deprecations, SEP-2106 structured output) |
| Python SDK | https://github.com/modelcontextprotocol/python-sdk | v2 (`mcp` package: `MCPServer`, `Client`); Python 3.11+; docs: https://py.sdk.modelcontextprotocol.io | S03 |
| TypeScript SDK | https://github.com/modelcontextprotocol/typescript-sdk | v2 split packages `@modelcontextprotocol/server` + `/client`; Standard Schema (Zod v4/Valibot/ArkType); docs: https://ts.sdk.modelcontextprotocol.io/v2/ ; v1 (`@modelcontextprotocol/sdk`) on `v1.x` branch, bugfix-only until ≥ 2027-01-27 | S03 |
| Rust SDK | https://github.com/modelcontextprotocol/rust-sdk | Official `rmcp` crate; tokio-based; implements `2026-07-28`; docs: https://docs.rs/rmcp | S03 |
| MCP Inspector | https://github.com/modelcontextprotocol/inspector | Official protocol debugger | S03 |

**Deprecation flags (SEP-2577, verified 2026-12-19):** Sampling, Roots, and Logging are deprecated (functional, removal planned). The academy teaches them with explicit deprecation flags.

## 2. Agent frameworks (deep-dives happen in Season 07; status verified 2026-12-19)

| Framework | Official source | Status at verification |
|---|---|---|
| LangGraph | https://github.com/langchain-ai/langgraph · https://docs.langchain.com/oss/python/langgraph/overview | Low-level orchestration; durable execution, HITL interrupts, memory; Deep Agents package on top |
| OpenAI Agents SDK | https://openai.github.io/openai-agents-python/ | Agents, handoffs, guardrails, sessions, built-in MCP support, tracing |
| Google ADK | https://github.com/google/adk-python · https://adk.dev/ | ADK 2.0: Workflow graph runtime, Task API, tool-confirmation HITL, A2A support, evals |
| Microsoft Agent Framework | https://learn.microsoft.com/en-us/agent-framework/ · https://github.com/microsoft/agent-framework | Successor to AutoGen and Semantic Kernel (official migration guides for both) |
| CrewAI | https://github.com/crewAIInc/crewAI · https://docs.crewai.com | Crews + Flows; JSON-first config; MCP/A2A support |
| PydanticAI | https://github.com/pydantic/pydantic-ai · https://pydantic.dev/docs/ai/ | Agent + capability model; Harness; Evals; Graph; durable execution integrations; OTel-native |
| LlamaIndex | https://docs.llamaindex.ai/ | Agent/workflow capabilities (covered in S07) |
| AutoGen lineage | Microsoft migration guide (above) + AG2 community fork — **AG2 status to be re-verified at Season 07 production** | Historical context in S07 |

## 3. A2A protocol

| Source | URL | Status at verification |
|---|---|---|
| A2A protocol | https://github.com/a2aproject/A2A · https://a2a-protocol.org/ | Linux Foundation / Agentic AI Foundation project; JSON-RPC 2.0 over HTTPS; Agent Cards; SSE + push notifications |
| A2A SDKs | Python `a2a-sdk`, JS `@a2a-js/sdk`, Go, Java, .NET, Rust `a2a-lf` (per official repo README) | Used in S08/S09 |

## 4. Ollama (all core labs)

| Source | URL | Status at verification |
|---|---|---|
| API reference | https://github.com/ollama/ollama/blob/main/docs/api.md (moving to https://docs.ollama.com/api) | Verified endpoints: `/api/generate`, `/api/chat`, `/api/embed`, `/api/tags`, `/api/show`, `/api/version`, `/api/ps`; tools + structured-output shapes; options (`temperature`, `top_k`, `top_p`, `min_p`, `seed`, `num_predict`, `stop`, `num_ctx`, `repeat_penalty`); stats fields (`prompt_eval_count`, `eval_count`, `eval_duration`, `load_duration`) |
| Model library | https://ollama.com/library | Model names re-verified at point of use; `llama3.2` and `all-minilm` verified in official docs examples (2026-12-19) |

## 5. Standards and foundational references

| Source | URL | Used in |
|---|---|---|
| RFC 8259 (JSON) | https://www.rfc-editor.org/rfc/rfc8259 | S01 |
| JSON-RPC 2.0 specification | https://www.jsonrpc.org/specification | S01, S02 |
| JSON Schema draft 2020-12 | https://json-schema.org/draft/2020-12/schema and https://json-schema.org/specification-links.html | S01+ |
| RFC 9110 (HTTP semantics) | https://www.rfc-editor.org/rfc/rfc9110 | S01 |
| RFC 6570 (URI templates) | https://www.rfc-editor.org/rfc/rfc6570 | S02 (resource templates) |
| OAuth 2.1 (draft) + Protected Resource Metadata | https://datatracker.ietf.org/doc/html/draft-ietf-oauth-v2-1 | S04 |

## 6. Languages and core libraries

| Source | URL |
|---|---|
| Python asyncio | https://docs.python.org/3/library/asyncio.html |
| httpx | https://www.python-httpx.org |
| pydantic | https://docs.pydantic.dev |
| jsonschema | https://python-jsonschema.readthedocs.io |
| numpy | https://numpy.org/doc/ |
| pytest | https://docs.pytest.org |
| Node.js learning (event loop, timers) | https://nodejs.org/en/learn |
| TypeScript documentation | https://www.typescriptlang.org/docs/ |
| MDN Promises | https://developer.mozilla.org/en-US/docs/Web/JavaScript/Guide/Using_promises |
| The Rust Programming Language | https://doc.rust-lang.org/book/ |
| Rust std | https://doc.rust-lang.org/std/ |
| Tokio | https://tokio.rs |
| Serde | https://serde.rs |

## 7. Research papers and educational material

| Source | URL | Used in |
|---|---|---|
| Attention Is All You Need (Vaswani et al., 2017) | https://arxiv.org/abs/1706.03762 | S01-10 |
| Neural Networks: Zero to Hero (Karpathy) | https://karpathy.github.io/2021/03/27/zero-to-hero.html | S01 supplementary |
| The Illustrated Transformer (Alammar) | https://jalammar.github.io/illustrated-transformer/ | S01 supplementary |
| Pregel (inspiration cited by LangGraph) | https://research.google/pubs/pub37252/ | S06/S07 context |

## 8. Production and operations (Seasons 04/10)

| Source | URL |
|---|---|
| OpenTelemetry | https://opentelemetry.io/docs/ |
| Langfuse | https://langfuse.com/docs |
| LangSmith | https://docs.smith.langchain.com/ |
| Arize Phoenix | https://arize.com/docs/phoenix |
| PostgreSQL | https://www.postgresql.org/docs/ |
| Kubernetes | https://kubernetes.io/docs/ |

---

## Source-validation rules (binding for all academy material)

1. Priority: official specs → official docs → official SDK repos → RFCs → papers → reputable publications → community (supplementary only).
2. Every important technical claim names its source, URL, and version/date where available.
3. Specification requirements are distinguished from recommendations.
4. Stable vs experimental features are labeled; version-dependent behavior is explained.
5. Unverifiable claims are omitted or explicitly flagged — never presented as fact.
6. Current documentation is re-verified before code is generated against it.
