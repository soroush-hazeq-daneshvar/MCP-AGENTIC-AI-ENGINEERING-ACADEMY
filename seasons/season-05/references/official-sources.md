# Official Sources — Verified Register

> Season 05 reference · Verification date: **2026-12-26** · Runtime contract: the **Ollama API** (verified Season 01, re-confirmed 2026-12-26) · Papers verified on **arXiv, 2026-12-26** · SDK pin: **none** — the agent uses no SDK and no framework
> Every conceptual and runtime claim in this season is traceable to an entry in this register. If a claim cannot be traced here, it does not belong in the season.

---

## Verification method (read this first)

Season 05's corpus was built the same way every season's was: **download first, write second** — with one structural difference. This season's *external* sources are few and old enough to be stable: three research papers, one API contract. Its *load-bearing* sources are **internal** — the repo artifacts of Seasons 01–04 that the agent is built on. Accordingly:

- **The papers were verified on arXiv on 2026-12-26** — abstract pages fetched, titles/authorships/identifiers confirmed against the table in §2. The papers are cited for their *patterns* only; see the source-tier policy (§5).
- **The Ollama API contract was verified in Season 01** (corpus fetch, 2026-12-19) and **re-confirmed against the verified facts sheet on 2026-12-26**: the `/api/chat` shapes (request `tools`, response `tool_calls`, the `role:"tool"` result message), the structured-output `format` parameter, the `options` fields this season leans on (`temperature`, `seed`, `num_ctx`, `num_predict`, `stop`), and the stats fields (`prompt_eval_count`, `eval_count`, `eval_duration`).
- **The repo artifacts were read in full before authoring** — the register lists them with what each provides (§4). They are local, versioned in this repository, and verified by existing: a claim anchored to them is checkable against a file you can open.
- **"Verified" markers**: **(arxiv)** — fetched from arxiv.org on 2026-12-26; **(corpus, S01)** — verified against the local Ollama documentation corpus in Season 01; **(re-confirmed)** — re-checked against the season's verified facts sheet on 2026-12-26; **(repo)** — a file in this repository, read in full during authoring.

---

## 1. The runtime contract — Ollama API documentation

The agent speaks raw HTTP to `http://localhost:11434`. There is no SDK between the agent and this contract — which is why the contract must be in the register.

| Source | URL | Used for | Verified | Stability |
|---|---|---|---|---|
| Ollama API reference (`docs/api.md`) | https://github.com/ollama/ollama/blob/main/docs/api.md | `POST /api/chat`: `messages` (incl. `role:"tool"` results with `tool_name`), `tools` (JSON Schema per tool), response `message.tool_calls`, `stream: false`, `format` (`"json"` or JSON Schema), `options` (`temperature`, `seed`, `num_ctx`, `num_predict`, `stop`), stats (`prompt_eval_count`, `eval_count`, `eval_duration`) | 2026-12-19 (corpus, S01); re-confirmed 2026-12-26 | Version-dependent; the documented shapes are the season's runtime contract |
| Ollama documentation portal | https://docs.ollama.com | the API docs' new home, noted by the repository docs themselves | 2026-12-19 (corpus, S01) | Living documentation |
| Ollama Modelfile docs (`docs/modelfile.mdx`) | https://github.com/ollama/ollama/blob/main/docs/modelfile.mdx | the `PARAMETER` list backing the options the agent sets (`temperature`, `seed`, `num_ctx`, `num_predict`, `stop`) | 2026-12-19 (corpus, S01); re-confirmed 2026-12-26 | Version-dependent |
| Ollama FAQ (`docs/faq.mdx`) | https://github.com/ollama/ollama/blob/main/docs/faq.mdx | concurrency (`OLLAMA_NUM_PARALLEL`), `keep_alive`, context-window behavior — relevant when an agent holds a model loaded across a long run | 2026-12-19 (corpus, S01) | Version-dependent |

The tokens/s formula used throughout the season — `eval_count / eval_duration * 1e9` — is the API docs' own, carried from Season 01's register.

---

## 2. The research papers (tier 5)

The season's conceptual anchors. Each is cited for the *pattern it names and demonstrates* — not as an implementation specification (see §5).

| Paper | arXiv | First author | Used for | Verified |
|---|---|---|---|---|
| **ReAct: Synergizing Reasoning and Acting in Language Models** | https://arxiv.org/abs/2210.03629 | Shunyu Yao | 05-05: the interleaved reasoning-and-acting pattern — the thought/action/observation trace this season's ReAct lab and the project's execution log follow | 2026-12-26 (arxiv) |
| **Reflexion: Language Agents with Verbal Reinforcement Learning** | https://arxiv.org/abs/2303.11366 | Noah Shinn | 05-06: reflection as *verbal* self-feedback stored in memory — no gradient updates; the critique-repair-retry loop over the transcript | 2026-12-26 (arxiv) |
| **Plan-and-Solve Prompting: Improving Zero-Shot Chain-of-Thought Reasoning by Large Language Models** | https://arxiv.org/abs/2305.04091 | Lei Wang | 05-05: the plan-then-execute decomposition — devise a plan first, then execute it; the season project's default planning pattern | 2026-12-26 (arxiv) |

---

## 3. Standards the season inherits (no new reading)

Season 05 introduces **no new protocol surface**. The MCP specification (`2026-07-28`) and the OAuth/RFC corpus are *inherited*, not re-cited: the agent's fleet bridge speaks Season 02's raw JSON-RPC protocol, and its security posture is Season 04's. The authoritative registers remain [`../../season-02/references/official-sources.md`](../../season-02/references/official-sources.md) (the protocol) and [`../../season-04/references/official-sources.md`](../../season-04/references/official-sources.md) (the security corpus). Where a season-05 document mentions a spec MUST or an RFC, it points into those registers rather than re-verifying them.

---

## 4. The repo artifacts this season builds on

Internal sources — the implementation substrate. Paths are relative to the repository root. **Read before writing** applies to the season's own authors as much as to its learners: each artifact below is read in full during authoring and cited by path, never from memory.

| Artifact | What it provides |
|---|---|
| `seasons/season-01/lessons/01-14-function-calling-structured-outputs-tool-use.md` | the tool loop this season grows into an agent: iteration caps, the allowlist, pydantic argument validation, bounded outputs, the write rule (a tool result never directly triggers a write), the error-feedback path |
| `seasons/season-01/season-project/ops-assistant/src/ops_assistant/agent.py` | the Season 01 loop, productionized: the 4-phase iteration, `FakeOllamaClient` for offline tests (the scripted reasoner's ancestor), the structured final answer via `format=<schema>` |
| `seasons/season-01/architecture/05-tool-call-loop.md` | the loop's control flow, termination conditions, and error-path table — the seed this season's state machine generalizes |
| `seasons/season-01/architecture/04-token-pipeline.md` | the budget check in the loop; "drop whole tools" — generalized in 05-04 into tool selection |
| `seasons/season-02/lessons/02-04-connection-lifecycle-and-negotiation.md` | the modern negotiation the fleet bridge speaks: per-request `_meta` (protocolVersion, clientCapabilities), `server/discover`, era detection |
| `seasons/season-02/lessons/02-11-transports-stdio-and-streamable-http.md` | the stdio transport the bridge uses to reach the fleet's servers |
| `seasons/season-02/lessons/02-05-tools.md` | tool definitions as model-facing documentation; the annotations-untrusted Warning the permission lattice leans on |
| `seasons/season-03/season-project/linux-ops-mcp/` | a fleet server the agent operates through the bridge |
| `seasons/season-03/season-project/monitoring-mcp/` | the monitoring server the agent operates — Season 04's hardened version is the operational target |
| `seasons/season-04/lessons/04-05-prompt-injection-and-tool-poisoning.md` | the defense stack the agent inherits: provenance marking, structured outputs, the action boundary ("the model cannot be the security boundary") |
| `seasons/season-04/lessons/04-06-ssrf-credential-exposure-confused-deputy.md` | the deputy analysis: the model as steerable infrastructure — the reason consent lives outside the model |
| `seasons/season-04/lessons/04-08-audit-trails-rate-limiting-resource-management.md` | the write gate (scope + approval), the append-only audit chain, output caps, the governors — inherited wholesale by the executor and observer |

---

## 5. Source-tier policy for this season

The academy's source policy, applied to Season 05:

- **Tier 5 — original research papers.** The three papers in §2 are citable for the *patterns*: what ReAct's interleaved trace is, what Reflexion's verbal self-feedback is, what Plan-and-Solve's decompose-then-execute is. They are **not** implementation specifications: none of them defines a permission lattice, a budget manager, an audit chain, or a fleet bridge, and none is cited as if it did.
- **The implementation is this academy's own.** The agent — runtime, reasoner, executor, observer, the state machine, the lattice, the budget manager, the bridge — is designed and built in this academy: raw Python 3.12, `httpx`, `pydantic` v2, the Ollama API contract, and nothing else. **No framework's documentation is cited as authority for the agent's design.** Framework names appear only descriptively (see [`further-reading.md`](further-reading.md)) and are evaluated on their own terms in Season 07.
- **Internal artifacts outrank commentary.** For any question about how the season's machinery behaves, the repo artifact (§4) and the running code outrank any prose about it, including this season's own documents.

---

## 6. Maintenance

This register is a snapshot. When something moves:

1. **The papers** — arXiv identifiers are immutable; the abs URLs above cannot rot. If a paper is revised or withdrawn, the version note goes in `further-reading.md`, not silently here.
2. **The Ollama API** — re-read `docs/api.md` for the installed version first; the request/response shapes this season depends on (`tool_calls`, `role:"tool"`, `format`, `options`) are the compatibility surface. Update this register, the season's verified facts sheet, and the Season 01 register together — they must never drift apart.
3. **The repo artifacts** — they are versioned in this repository; if one moves, update the paths here and in the documents that cite it in the same commit.
4. **A new MCP revision** — does not change this register (Season 05 adds no protocol surface), but re-verify the bridge behavior against the Season 02 register's maintenance procedure before claiming compatibility.

Curated secondary reading — how to read the three papers, which artifacts to re-skim before which chapter, and the framework landscape preview — is in [`further-reading.md`](further-reading.md). Everything else — framework tutorials, agent blog posts, AI-generated comparisons — is deliberately kept out of this register.

---

*Season 05 of the MCP & Agentic AI Engineering Academy. Papers verified on arXiv 2026-12-26; the Ollama contract verified in Season 01 and re-confirmed 2026-12-26; the repo artifacts read in full during authoring. All third-party material cited remains the property of its respective owners.*
