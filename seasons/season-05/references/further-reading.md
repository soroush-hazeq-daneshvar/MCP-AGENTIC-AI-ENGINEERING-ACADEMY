# Further Reading

> Season 05 curated secondary reading · Last updated: 2026-12-26 · Papers verified on arXiv 2026-12-26 · Runtime contract: the Ollama API (Season 01 register)
> This is the honest list — not a bibliography of everything that exists, but the things that make you better at this season's work, in the order they will help. Every URL is real; the verification method is in [`official-sources.md`](official-sources.md).

---

## 1. How to use this list

Three rules:

1. **Patterns, not prescriptions.** The three papers are read for the *shape* of a technique — an interleaved trace, a verbal self-critique, a decompose-then-execute split. The moment a paper seems to dictate your permission model or your termination policy, you have over-read it: those are this academy's engineering decisions (§5 of the register).
2. **The repo artifacts are the implementation authority.** For how the machinery actually behaves, the Season 01–04 code and lessons outrank any prose anywhere — including this season's own architecture documents.
3. **Frameworks are Season 07 subjects, not Season 05 authorities.** Section 4 names them for orientation only: what each *is*, one line each. Nothing here is a recommendation, and no framework's documentation is cited as authority for the agent's design.

---

## 2. The three papers, and how to read each

All three are short enough to read properly; read each *before* the chapter that uses it, not after.

| Paper | URL | One line | Read it for |
|---|---|---|---|
| **ReAct** (Yao et al., 2022) | https://arxiv.org/abs/2210.03629 | Interleave free-form "thoughts" with actions and observations, and reasoning becomes grounded in what the environment actually returned. | before 05-05 — the thought/action/observation trace shape; note how far the paper's tasks are from a fleet of servers: the *pattern* transfers, the benchmarks do not |
| **Reflexion** (Shinn et al., 2023) | https://arxiv.org/abs/2303.11366 | Store linguistic self-critiques in memory and retry — "verbal" reinforcement learning with no gradient updates. | before 05-06 — the critique-repair-retry loop over your own transcript; note its reliance on evaluators, which is why this season's repair loop is bounded and audited |
| **Plan-and-Solve Prompting** (Wang et al., 2023) | https://arxiv.org/abs/2305.04091 | First devise a plan decomposing the task, then execute the steps — zero-shot chain-of-thought with a plan in front. | before 05-05 — the decompose-then-dispatch split; note it is a *prompting* result, and this season's contribution is turning it into a runtime with re-planning limits |

A reading discipline that pays: for each paper, write down (a) the pattern in one sentence, (b) what the paper assumes that your minimum-hardware, local-model setting does not give you, (c) what control the paper's setting lacks that yours must have. Those three notes are the bridge from paper to lesson.

---

## 3. Repo artifacts to re-skim

The load-bearing prior work, and when to revisit it:

| Prior artifact | Re-skim before | What to refresh |
|---|---|---|
| **01-14 — Function Calling, Structured Outputs, and Tool Use** — [`../../season-01/lessons/01-14-function-calling-structured-outputs-tool-use.md`](../../season-01/lessons/01-14-function-calling-structured-outputs-tool-use.md) | 05-02, 05-03 | the verified wire shapes (`tools`, `tool_calls`, `role:"tool"`), the four guard rails, the write rule |
| **The Ops Assistant's `agent.py`** — [`../../season-01/season-project/ops-assistant/src/ops_assistant/agent.py`](../../season-01/season-project/ops-assistant/src/ops_assistant/agent.py) | 05-02 (first!) | the loop you are promoting: read it top to bottom once more; every concern you are about to name as a component is already a code path in this file |
| **Season 01 architecture 05 — the tool-call loop** — [`../../season-01/architecture/05-tool-call-loop.md`](../../season-01/architecture/05-tool-call-loop.md) | 05-03 | the termination conditions and the "errors are data" doctrine your state machine generalizes |
| **02-04 — Connection Lifecycle and Negotiation** — [`../../season-02/lessons/02-04-connection-lifecycle-and-negotiation.md`](../../season-02/lessons/02-04-connection-lifecycle-and-negotiation.md) | 05-05 (when the bridge appears in the labs) | per-request `_meta`, `server/discover`, era detection — the bridge is hand-rolled against exactly this |
| **02-05 — Tools** — [`../../season-02/lessons/02-05-tools.md`](../../season-02/lessons/02-05-tools.md) | 05-04 | tool definitions as model-facing documentation; the annotations-untrusted Warning the lattice leans on |
| **04-05 — Prompt Injection and Tool Poisoning** — [`../../season-04/lessons/04-05-prompt-injection-and-tool-poisoning.md`](../../season-04/lessons/04-05-prompt-injection-and-tool-poisoning.md) | 05-08 | provenance marking, the action boundary, "safe even when the model is steered" — the security battery tests these claims against the agent |
| **04-08 — Audit Trails, Rate Limiting, Resource Management** — [`../../season-04/lessons/04-08-audit-trails-rate-limiting-resource-management.md`](../../season-04/lessons/04-08-audit-trails-rate-limiting-resource-management.md) | 05-07, 05-08 | the write gate (scope + approval), the append-only audit chain, the governors the executor inherits |
| **01-11 — Tokens, Tokenization, Context Windows** — [`../../season-01/lessons/01-11-tokens-tokenization-context-windows.md`](../../season-01/lessons/01-11-tokens-tokenization-context-windows.md) | 05-09 | the accounting the budget manager automates; tool schemas consume context even when unused |

---

## 4. The framework landscape — a preview, not a syllabus

Season 07 evaluates these against the machine you build this season. Listed here for orientation only — one line each, **descriptive of what they automate, not evaluative of whether you should use them**, and not cited as authority for anything in Season 05:

| Framework | URL | What it is (one line) |
|---|---|---|
| **LangGraph** | https://github.com/langchain-ai/langgraph | a graph-based orchestration library for stateful agent workflows — the closest framework analogue to this season's state machine |
| **OpenAI Agents SDK** | https://github.com/openai/openai-agents-python | OpenAI's lightweight agent SDK: an agent loop with tools, handoffs, and guardrails around their model APIs |
| **Google ADK** | https://github.com/google/adk-python | Google's Agent Development Kit for building and evaluating agents, with multi-agent and workflow primitives |
| **Microsoft Agent Framework** | https://github.com/microsoft/agent-framework | Microsoft's agent framework, the successor of the AutoGen and Semantic Kernel lineages (verified in the academy's ecosystem baseline) |
| **CrewAI** | https://github.com/crewAIInc/crewAI | a role-based multi-agent orchestration library ("crews" of specialized agents) |
| **PydanticAI** | https://github.com/pydantic/pydantic-ai | a type-first agent framework from the pydantic team — typed tools and structured outputs over a model-abstraction layer |
| **LlamaIndex** | https://github.com/run-llama/llama_index | a data framework for LLM applications — indexing and retrieval first, agent workflows built on top |

Season 05's stance is neither for nor against any of them. After 05-10 you can read each one's quickstart and name, line by line, which of your four components it absorbs, which of your state transitions it hides, and which of your gates it assumes away — which is the only position Season 07's evaluation can start from.

---

## 5. What not to read (and how to stay safe)

The traps, honestly listed:

- **Framework tutorials as agent-design authority.** Any "how agents work" piece that starts from a framework's API rather than from the loop teaches you the opinion before the machine. The defense: build it first (this season), read opinions second (Season 07).
- **"Agentic AI" trend pieces and listicles.** Content that cannot name a concrete loop, a termination condition, or a failure mode is vocabulary, not engineering. This season's vocabulary is already covered — by the papers and the repo artifacts.
- **ReAct/Reflexion summaries without the papers.** Secondary descriptions routinely flatten the papers' assumptions (evaluators, benchmarks, model scale) into claims that do not transfer to a local 3B model. Read the originals; they are short.
- **Agent security checklists without a threat model.** Post-Season 04 you know why: a control list without a trust-boundary analysis cannot tell you which controls *your* agent needs. If a piece does not mention tool results as untrusted input, close the tab.
- **Benchmarks as design evidence.** Paper benchmarks (and framework benchmark posts) measure task accuracy on their settings, not the behavior of your controls on your fleet. The season's evidence is the security battery: deterministic, offline, assertable.

---

*Verification method and source-tier policy: [`official-sources.md`](official-sources.md). The season's architecture: [`../architecture/01-the-four-components.md`](../architecture/01-the-four-components.md) through [`04-the-context-budget.md`](../architecture/04-the-context-budget.md).*
