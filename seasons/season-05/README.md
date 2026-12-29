# Season 05 — Agentic AI Fundamentals and Principles

> **Status:** complete — produced, validated, reviewed, approved (2026-12-26) · **Chapters:** 10 · **Estimated effort:** ≈ 48 h of chapters + 10–14 h project + 2–4 h exam · **Primary language:** Python 3.12 — raw `httpx` + `pydantic` v2. **No framework. No `mcp` SDK inside the agent.**
> **Prerequisites:** Season 04 complete — the security posture of this season is Season 04's, inherited wholesale. Load-bearing specifically: **01-14** (the hand-rolled tool loop, this season's seed), the **Ops Assistant** project (`seasons/season-01/season-project/ops-assistant/`), **02-04/02-11** (the protocol the fleet bridge speaks), **02-05** (tool definitions, annotations as hints), **03's fleet servers** (`linux-ops-mcp`, `monitoring-mcp`), and **04-05/04-06/04-08** (injection defenses, the deputy analysis, the write gate and audit chain).
> **Verified corpora (2026-12-26):** the three original agent papers — ReAct ([arXiv 2210.03629](https://arxiv.org/abs/2210.03629)), Reflexion ([arXiv 2303.11366](https://arxiv.org/abs/2303.11366)), Plan-and-Solve ([arXiv 2305.04091](https://arxiv.org/abs/2305.04091)) — verified on arXiv; the Ollama API documentation (verified in Season 01, re-confirmed 2026-12-26); and the repo artifacts indexed in [`references/official-sources.md`](references/official-sources.md).
> **Hardware policy:** unchanged — an 8–16 GB laptop, CPU-only, local Ollama models (`llama3.2`-class). No paid APIs. Every lab is **deterministic and offline** by default: the model is a *scripted reasoner*, and live Ollama sections are optional and clearly guarded.

---

## Mission

Season 01 ended with a hand-rolled loop: advertise tools → receive `tool_calls` → validate → execute → append results → repeat → force a structured answer. Season 04 ended with a fleet worth operating: authenticated, audited, injection-resistant servers. Season 05 puts those two together and builds the thing the industry buys frameworks for:

> **Build an agent from first principles — runtime, reasoner, executor, observer — on top of the Season 01 loop, operating the Season 04 fleet, with no framework.**

The point is not that frameworks are bad. The point is that **every framework is an opinion about your machine** — about how the loop should terminate, where consent is asked, what enters the context window, what gets recorded. If you have never owned the machine, every opinion sounds like a law. If you have built the machine, every framework becomes legible as a set of design decisions you can accept, override, or reject — which is exactly the position Season 07 will put you in when it evaluates them against the primitives you built by hand.

Three commitments define the season:

1. **No framework, and no `mcp` SDK in the agent.** The agent is raw Python: the Ollama `/api/chat` contract for the reasoner, pydantic for every boundary, and a hand-rolled **raw JSON-RPC fleet bridge** (Season 02's protocol: per-request `_meta`, `server/discover`, `tools/list`, `tools/call`) connecting the agent to the Season 03/04 servers. Season 07 compares frameworks; Season 05 builds the machine they automate.
2. **Bounded autonomy is the design, not a feature flag.** The permission lattice — read-only default → gated writes → never-actions — is a data structure the executor consults, not prose in a system prompt. Writes require the Season 04 pair of independent controls: an explicit scope **and** a human approval gate. The model cannot be the security boundary; it never was.
3. **Every lab and test is deterministic.** The **scripted reasoner** — the `FakeOllamaClient` pattern from Season 01, promoted to the agent loop — returns canned responses and records every request. Assertions are on the *controls* (what executed, what was blocked, what was audited, what the budget did), never on model behavior. Ollama is optional, live, and guarded.

**Why this order matters:** an agent is a loop plus limits. Chapters 01–03 build the loop and its anatomy; 04–06 add the patterns that make it effective (tool selection, planning, reflection); 07–08 add the limits that make it operable (consent, safety); 09 adds the constraint that bounds all of it (context); 10 integrates everything into the season project.

---

## Learning outcomes

By the end of this season you can:

1. Distinguish an LLM application from an agent — goal-directed, multi-step, tool-executing, terminating under its own policy — and state why the distinction is architectural, not marketing (05-01).
2. Name the four components of the agent anatomy — **runtime, reasoner, executor, observer** — implement each as a typed interface, and map the Season 01 tool loop onto them (05-02).
3. Implement the agent loop as a state machine — `running/paused/interrupted/done/failed` — with explicit termination conditions (goal, cap, failure, human stop) and a transcript that is a first-class artifact (05-03).
4. Design tool selection and task decomposition: schema-as-decision-procedure, dynamic tool advertisement under a budget, fan-out of independent calls under bounded concurrency (05-04).
5. Implement the two planning patterns — **ReAct** (interleaved reasoning and acting, arXiv 2210.03629) and **plan-and-execute** (decompose-then-dispatch, arXiv 2305.04091) — and choose between them per task shape (05-05).
6. Implement reflection and self-correction as a *verbal* feedback loop over the transcript (arXiv 2303.11366) — critique, repair, retry — without gradient updates and without unbounded retries (05-06).
7. Place human-in-the-loop checkpoints on the permission lattice: consent granularity (per-call, per-session, per-goal), checkpoint placement, and the paused state that makes consent a designed event (05-07).
8. Apply the safety and reliability stack to the agent itself: untrusted tool results, injection at the action boundary, output caps, iteration caps, the audit chain, and the failure taxonomy (05-08).
9. Engineer the context budget: what fills the window, the transcript-vs-context distinction, and the four strategies — truncation, summarization, compression, selective retention — with a budget manager that fails loudly (05-09).
10. Integrate all of it into a controlled agent loop built from scratch — the season project — and defend every design decision against the framework alternatives (05-10).

---

## The 10 chapters

Lesson files are relative to `seasons/season-05/`; labs are relative to the repository root. All quizzes live in `assessments/season-05/quizzes/`. **Chapters 05-01 and 05-10 have no notebook** — 05-01 is conceptual; 05-10 *is* the season project, walked through as a chapter. Estimated hours include reading, lab work, and the quiz.

| Code | Chapter | Lesson file | Lab | Est. hours | Quiz |
|---|---|---|---|---|---|
| 05-01 | From LLM Applications to Agents | `lessons/05-01-from-llm-applications-to-agents.md` | — (conceptual chapter) | 4 | `quiz-05-01.md` |
| 05-02 | Anatomy of an Agent | `lessons/05-02-anatomy-of-an-agent.md` | `labs/season-05/lab-05-02-anatomy-of-an-agent.ipynb` | 5 | `quiz-05-02.md` |
| 05-03 | The Agent Loop: Observe, Reason, Act | `lessons/05-03-the-agent-loop.md` | `labs/season-05/lab-05-03-the-agent-loop.ipynb` | 5 | `quiz-05-03.md` |
| 05-04 | Tool Selection and Task Decomposition | `lessons/05-04-tool-selection-and-task-decomposition.md` | `labs/season-05/lab-05-04-tool-selection-and-fan-out.ipynb` | 5 | `quiz-05-04.md` |
| 05-05 | Planning: ReAct and Plan-and-Execute | `lessons/05-05-planning-react-and-plan-and-execute.md` | `labs/season-05/lab-05-05-planning-react-and-plan-execute.ipynb` | 6 | `quiz-05-05.md` |
| 05-06 | Reflection and Self-Correction | `lessons/05-06-reflection-and-self-correction.md` | `labs/season-05/lab-05-06-reflection-and-repair.ipynb` | 5 | `quiz-05-06.md` |
| 05-07 | Human-in-the-Loop and Bounded Autonomy | `lessons/05-07-human-in-the-loop-and-bounded-autonomy.md` | `labs/season-05/lab-05-07-hitl-and-bounded-autonomy.ipynb` | 5 | `quiz-05-07.md` |
| 05-08 | Agent Safety and Reliability | `lessons/05-08-agent-safety-and-reliability.md` | `labs/season-05/lab-05-08-agent-safety-and-reliability.ipynb` | 5 | `quiz-05-08.md` |
| 05-09 | Context Engineering Fundamentals | `lessons/05-09-context-engineering-fundamentals.md` | `labs/season-05/lab-05-09-context-engineering.ipynb` | 5 | `quiz-05-09.md` |
| 05-10 | Building a Controlled Agent Loop (No Framework) | `lessons/05-10-building-a-controlled-agent-loop.md` | — (the chapter *is* the season project) | 3 | `quiz-05-10.md` |

Lab solutions are provided in `labs/season-05/solutions/` — consult them only after a serious attempt.

The chapters sum to ≈ 48 hours. With the season project (10–14 h) and the season exam (2–4 h), the season lands at ≈ 60–66 hours — the roadmap's 50–65 h band, plus the project's honest cost. There are no fast chapters here by design: the season's difficulty is in the *decisions*, not the code volume, and every lab is deliberately short because the scripted reasoner removes wall-clock model time, not thinking time.

---

## Study order

Read the chapters **linearly on a first pass (05-01 → 05-10)**. The phases below exist for review, pacing, and dependency management.

### Phase I — Anatomy and the loop (05-01 → 05-03)

What an agent *is*, what it is *made of*, and how it *runs*. Nothing later makes sense without these three: the definition (01), the four components (02), the state machine (03).

- **Prerequisites:** Season 01 complete — non-negotiable: 01-14 and the Ops Assistant's `agent.py`, which this season promotes from loop to agent.
- **Output:** the four typed interfaces implemented and unit-tested against the scripted reasoner; a state machine with four explicit termination conditions and a transcript you can replay.
- **Feeds:** every later phase; the season project's skeleton.

### Phase II — Patterns (05-04 → 05-06)

What makes the loop *effective*: choosing and decomposing tools (04), planning before or during acting (05), and correcting itself from its own transcript (06). The three papers anchor this phase — Plan-and-Solve and ReAct for 05-05, Reflexion for 05-06.

- **Prerequisites:** Phase I. The patterns are policy layers on the loop; they change what the reasoner is asked, not how the machine runs.
- **Output:** dynamic tool advertisement under a budget, bounded fan-out, a ReAct trace and a plan-execute trace over the same task, and a repair loop with a bounded retry policy.
- **Feeds:** the season project's planning pattern; Season 06's planning engines and memory.

### Phase III — Limits (05-07 → 05-08)

What makes the loop *operable*: consent (07) and safety (08). This is Season 04's doctrine applied to a system that acts autonomously — the permission lattice, the HITL gate, the failure taxonomy, the audit chain.

- **Prerequisites:** Phases I–II. The lattice needs the executor (02) and the paused state (03) to exist.
- **Output:** a permission lattice as a pydantic policy object; per-call/per-session/per-goal consent flows; a safety battery that proves injection and scope-bypass attempts fail closed.
- **Feeds:** the season project's HITL gate and security battery; Season 08's tool permissions and consent.

### Phase IV — The budget (05-09)

The constraint that bounds everything else: the context window. What fills it, what the transcript keeps versus what the window sees, and the four strategies for fitting work inside it.

- **Prerequisites:** 01-11 (token accounting) and Phase I. The budget manager is a runtime component, not an afterthought.
- **Output:** a budget manager with a typed interface — account, fit, fail-loudly — and measured `prompt_eval_count` evidence that it works.
- **Feeds:** the season project's budget manager; Season 06's advanced context engineering.

### Phase V — Integration (05-10)

The season project, walked through as a chapter: assemble the four components, the planning pattern, the HITL gate, the budget manager, the fleet bridge, and the security battery into one controlled agent loop — and defend every decision.

- **Prerequisites:** the whole season.
- **Output:** the Infrastructure Agent (below), passing its security battery.
- **Feeds:** Season 06 (runtime, memory, durable execution), Season 07 (frameworks, evaluated against this machine), Season 08 (MCP-native agent integration).

**Minimum viable order if time-constrained:** 05-02 → 05-03 → 05-05 → 05-07 → 05-09, then the project, then backfill 05-01, 05-04, 05-06, 05-08, 05-10. This is a compromise, not a recommendation: 05-08 is what makes the project's security battery meaningful, and skipping it produces an agent that works until it doesn't.

---

## The season project — "The Infrastructure Agent"

**Project:** `seasons/season-05/season-project/infrastructure-agent/`

> The Infrastructure Agent is the Season 01 Ops Assistant grown up: an agent — not a script — that investigates infrastructure incidents across the Season 03/04 fleet over the raw JSON-RPC bridge, plans before it acts, asks before it writes, and stops when it should.

The project assembles the season's six building blocks:

- **The four-component anatomy** — `Runtime`, `Reasoner`, `Executor`, `Observer` as typed interfaces; the runtime owns the state machine, the caps, and the gates; the reasoner is the only component that speaks to Ollama; the executor owns the registry, validation, the permission lattice, and the fleet bridge; the observer owns the transcript and the audit chain.
- **The planning pattern** — plan-and-execute as the default (decompose the goal, dispatch the steps, re-plan on failure), with the ReAct trace as the execution log; re-planning is bounded and audited.
- **The HITL gate** — the permission lattice as configuration: reads execute, writes pause the run at a checkpoint, never-actions do not exist in the registry; consent granularity configurable per goal.
- **The budget manager** — context accounting before every reasoner call; truncation, compression, and selective retention strategies; hard termination when the floor is breached, never silent truncation.
- **The fleet bridge** — hand-rolled JSON-RPC over stdio (Season 02's protocol: per-request `_meta`, `server/discover`, `tools/list`, `tools/call`) to the Season 03 `linux-ops-mcp` and `monitoring-mcp` servers as hardened in Season 04.
- **The security battery** — the deterministic test suite that proves the controls: scripted injection attempts blocked at the action boundary, scope-bypass attempts refused, write attempts without consent paused and audited, budget exhaustion and iteration caps terminating cleanly, the audit chain recording every action and every refusal. The battery runs entirely offline on the scripted reasoner.

**Validation:** the security battery passes (offline, deterministic); the agent completes the project's incident scenarios end-to-end against the scripted fleet; a live-Ollama acceptance run is optional and guarded. Full acceptance criteria live in the project's own README.

---

## Environment setup (summary)

Season 01's Python 3.12 environment carries over: `httpx`, `pydantic` v2, `pytest`, and Ollama with a tool-calling-capable local model (`llama3.2`-class). New in this season: nothing you must install. The agent adds **no SDK and no framework** — the `mcp` package is *not* a dependency of the agent (the fleet bridge is raw JSON-RPC per Season 02), and no LangChain, LangGraph, CrewAI, or OpenAI SDK appears anywhere. Labs default to the scripted reasoner; every notebook degrades gracefully when Ollama is not running.

**Full, verified setup instructions: [`labs/season-05/README.md`](../../labs/season-05/README.md).** Set the environment up before starting 05-01.

---

## Season completion criteria

Season 05 is complete when **all** of the following hold:

1. **All 10 lessons read** — including the labs' prerequisite reading.
2. **All labs executed** — every notebook run top-to-bottom with real outputs; chapters 05-01 and 05-10 covered through the lesson exercises and the season project.
3. **Season project built and the security battery passes** — the Infrastructure Agent runs its incident scenarios end-to-end, and every battery test (injection, scope-bypass, consent, budget, caps, audit) passes offline on the scripted reasoner.
4. **Quizzes: ≥ 80% average** across `quiz-05-01.md` … `quiz-05-10.md`.
5. **Season exam: ≥ 80%.**

Progression to Season 06 is gated on these criteria.

---

## Assessment policy

Assessments live in [`assessments/season-05/`](../../assessments/season-05/): per-chapter quizzes (`quizzes/quiz-05-01.md` … `quiz-05-10.md`), the season exam, practicals, and rubrics.

- **Pass mark:** **80%** for the season (component weights in the master course document and the assessment pack).
- **Answer keys are separate** — instructor material; do not open them until you have passed.

---

## Season reference shelf

Reference material produced for this season:

- [`architecture/01-the-four-components.md`](architecture/01-the-four-components.md) — the agent anatomy: runtime, reasoner, executor, observer as typed interfaces; the Season 01 loop mapped onto them; the data flow; what frameworks automate
- [`architecture/02-the-loop-state-machine.md`](architecture/02-the-loop-state-machine.md) — the agent loop as a state machine: states, transitions, the four termination conditions, the transcript as a first-class artifact
- [`architecture/03-the-permission-lattice.md`](architecture/03-the-permission-lattice.md) — bounded autonomy as a design: the read-only/gated/never lattice, consent granularity, HITL checkpoint placement
- [`architecture/04-the-context-budget.md`](architecture/04-the-context-budget.md) — the context window as working memory: what fills it, the four strategies, transcript vs context, the budget manager's interface
- [`references/official-sources.md`](references/official-sources.md) — verified register: the three papers (arXiv, 2026-12-26), the Ollama API docs, and the repo artifacts the season builds on, with the source-tier policy
- [`references/further-reading.md`](references/further-reading.md) — curated honest list: the papers as reading, the artifacts to re-skim, and a descriptive preview of the framework landscape Season 07 will evaluate

---

*Season 05 of the MCP & Agentic AI Engineering Academy. All conceptual claims are traceable to the verified papers (arXiv, checked 2026-12-26) and the repo artifacts indexed in `references/official-sources.md`; the agent's implementation is this academy's own — raw Python, the Ollama API contract, and no framework. Framework names appear only descriptively, never as design authority.*
