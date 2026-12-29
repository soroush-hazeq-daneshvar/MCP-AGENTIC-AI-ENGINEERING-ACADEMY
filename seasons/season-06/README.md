# Season 06 — Advanced Agent Architectures

*MCP & Agentic AI Engineering Academy — the multi-agent season*

**Status: complete** — produced, validated, reviewed, approved (2026-12-27).

Season 05 built one agent (the loop, the gates, the
budgets); Season 06 builds **systems of agents**: orchestration topologies,
inter-agent communication, shared state, memory, and — the discipline that
keeps it honest — **evaluation**. Same rule as every season: **no frameworks**
— raw Python + Ollama + pydantic, all offline and deterministic via the
ScriptedReasoner.

## The chapter arc

| Code | Chapter | Lesson file | Lab | Est. hours | Quiz |
|---|---|---|---|---|---|
| 06-01 | From One Agent to Many: Topologies and the Decision | `lessons/06-01-from-one-agent-to-many-topologies-and-the-decision.md` | — (exercises + project) | 5 | `quiz-06-01.md` |
| 06-02 | The Supervisor Pattern: Decompose, Delegate, Aggregate | `lessons/06-02-the-supervisor-pattern.md` | `labs/season-06/lab-06-02-the-supervisor-pattern.ipynb` | 6 | `quiz-06-02.md` |
| 06-03 | Inter-Agent Communication: Envelopes, Speech Acts, Mailboxes, Handoff | `lessons/06-03-inter-agent-communication.md` | `labs/season-06/lab-06-03-inter-agent-communication.ipynb` | 6 | `quiz-06-03.md` |
| 06-04 | Shared State and the Blackboard | `lessons/06-04-shared-state-and-the-blackboard.md` | `labs/season-06/lab-06-04-shared-state-and-the-blackboard.ipynb` | 5 | `quiz-06-04.md` |
| 06-05 | Multi-Agent Tool Use: Shared Servers, Scope Isolation | `lessons/06-05-multi-agent-tool-use.md` | `labs/season-06/lab-06-05-shared-servers-and-scope-isolation.ipynb` | 6 | `quiz-06-05.md` |
| 06-06 | The Planning Layer: Hierarchical Decomposition | `lessons/06-06-the-planning-layer-hierarchical-decomposition.md` | `labs/season-06/lab-06-06-hierarchical-decomposition.ipynb` | 6 | `quiz-06-06.md` |
| 06-07 | Memory Systems: Working, Episodic, Semantic | `lessons/06-07-memory-systems.md` | `labs/season-06/lab-06-07-memory-systems.ipynb` | 6 | `quiz-06-07.md` |
| 06-08 | Conflict Resolution and Consensus | `lessons/06-08-conflict-resolution-and-consensus.md` | `labs/season-06/lab-06-08-conflict-resolution-and-consensus.ipynb` | 5 | `quiz-06-08.md` |
| 06-09 | Agent Evaluation: Metrics That Mean Something | `lessons/06-09-agent-evaluation.md` | `labs/season-06/lab-06-09-agent-evaluation.ipynb` | 6 | `quiz-06-09.md` |
| 06-10 | Multi-Agent Security: The Expanded Attack Surface | `lessons/06-10-multi-agent-security.md` | `labs/season-06/lab-06-10-multi-agent-security.ipynb` | 6 | `quiz-06-10.md` |
| 06-11 | Building the Multi-Agent Runtime | `lessons/06-11-building-the-multi-agent-runtime.md` | `labs/season-06/lab-06-11-multi-agent-runtime.ipynb` | 7 | `quiz-06-11.md` |
| 06-12 | The Manifesto: Multi-Agent Systems in Production | `lessons/06-12-the-manifesto-multi-agent-systems-in-production.md` | — (exercises + project) | 4 | `quiz-06-12.md` |

Lesson files are relative to `seasons/season-06/`; labs are relative to the repository root. All quizzes live in `assessments/season-06/quizzes/`. **Chapters 06-01 and 06-12 have no notebook** — their material is exercised through the lesson exercises and the season project. Estimated hours include reading, lab work, and the quiz.

## The through-line

**One agent is a loop. A multi-agent system is a *protocol*.** The season's
thesis: multi-agent systems fail at the seams between agents, not inside them
— the coordination design (who talks to whom, in what shape, with what
authority) is the engineering. The failure taxonomy of *Why Do Multi-Agent
LLM Systems Fail?* (Cemri et al., arXiv 2503.13657) is the season's diagnostic
backbone; every chapter builds a control for a failure class, and the security
battery proves them.

The patterns are verified against: the MCP 2026-07-28 spec (tools, stateful
tools, the Tasks extension — the delegation primitive), the A2A v1.0 protocol
(Agent Cards, tasks, messages, artifacts — the inter-agent communication
study), and the paper lineage (MetaGPT, CAMEL, AutoGen, Generative Agents,
MemGPT, SWE-bench, τ-bench, GAIA). Frameworks are **cited for patterns, never
installed**.

## The season project

**The Fleet Incident Response Team** (`season-project/fleet-response-team/`)
— a multi-agent system operating the Season 03/04 fleet: a supervisor + three
specialists (diagnostics, remediation, reporting) over the shared fleet bridge,
with typed message envelopes, per-agent scopes (the remediation agent holds
`fleet:write` behind the approval gate; the rest are read-only), the shared
blackboard for incident state, the full Season 05 control stack carried over
*per agent* (loop detectors, budgets, HITL gates, audit chains), a scripted
end-to-end incident scenario, and an eval harness measuring trajectory quality,
cost, and the delegation graph. Fully offline and deterministic.

## Environment setup (summary)

Season 01's Python 3.12 environment carries over: `httpx`, `pydantic` v2,
`pytest`, and Ollama with `llama3.2` (optional — labs default to the scripted
reasoner). New in this season: **nothing to install**. The project adds **no
SDK and no framework** — the `mcp` and `a2a-sdk` packages are *not*
dependencies; protocol shapes are hand-rolled per the Season 02 method.

**Full, verified setup instructions: [`labs/season-06/README.md`](../../labs/season-06/README.md).** Set the environment up before starting 06-01.

## Season completion criteria

Season 06 is complete when **all** of the following hold:

1. **All 12 lessons read** — including the labs' prerequisite reading.
2. **All 10 labs executed** — every notebook run top-to-bottom with real outputs; chapters 06-01 and 06-12 covered through the lesson exercises and the season project.
3. **Season project built and the security battery passes** — the Fleet Incident Response Team runs its incident scenarios end-to-end, and every battery test (injection, scope escalation via delegation, inter-agent spoofing, budget, caps, audit) passes offline on the scripted reasoners.
4. **Quizzes: ≥ 80% average** across `quiz-06-01.md` … `quiz-06-12.md`.
5. **Season exam: ≥ 80%.**

Progression to Season 07 is gated on these criteria.

## Assessment policy

Assessments live in [`assessments/season-06/`](../../assessments/season-06/): per-chapter quizzes (`quizzes/quiz-06-01.md` … `quiz-06-12.md`), the season exam, practicals, and rubrics. Answer keys are instructor material in `answer-keys/` and are never shipped in student files.
