# Chapter 05-05 — Planning: ReAct and Plan-and-Execute

```yaml
chapter_code: "05-05"
title: "Planning: ReAct and Plan-and-Execute"
season: "Season 05 — Agentic AI Fundamentals and Principles"
estimated_time: "5–6 hours"
prerequisites:
  - "Chapters 05-01..05-04 (the loop, the components, the envelope — both patterns run on this machinery)"
  - "Season 01 lesson 01-13 (structured outputs — the planner's format=<schema> call)"
  - "Season 01 lesson 01-11 (context budgets — the two patterns differ chiefly in how they spend them)"
  - "Season 04 lessons 04-05/04-08 (the gates the executor of every plan passes through)"
runtime: "Python 3.12, httpx against the Ollama HTTP API, pydantic v2, pytest; no agent frameworks"
exercise_file: "exercises/exercise-05-05.md"
quiz_file: "assessments/season-05/quizzes/quiz-05-05.md"
doc_verification_date: "2026-12-26"
```

## 1. Chapter Introduction

The loop of 05-03 reacts: observe, reason, act, repeat. Reaction is enough for short tasks and wasteful for long ones — a twenty-step investigation re-decides its whole strategy every iteration, paying a full inference call and a growing prefill for each step. **Planning** is the alternative: make the model's strategy explicit, once, as an artifact your code can inspect, gate, and revise. This chapter builds the two canonical planning patterns on the machinery you already own, and makes the trade between them honest:

- **ReAct** (Yao et al., arXiv:2210.03629) interleaves reasoning and acting: a *Thought* states what the model is looking for, an *Action* is the tool call, an *Observation* returns into context, and the next Thought is grounded in it. Adaptive by construction — every step sees everything learned so far — and expensive by the same construction: one model call per step, context growing linearly.
- **Plan-and-Execute** — the plan-then-execute decomposition of Wang et al. (arXiv:2305.04091), carried into agent practice by the LangChain lineage that named it — splits the job: a **planner** produces a step list in one structured-output call, an **executor** runs the steps, a **replanner** revises when reality disagrees with the plan. Efficient: the strategy is bought once. Brittle, honestly: a plan written before the first observation can be wrong about everything after it.

Both patterns are implemented here on the *same task* — diagnose a failing service on the fleet — both driven by the scripted reasoner so every step is deterministic, and both bounded by the same Season 04 gates. The pattern is a policy choice, not a religion; the trade-off table in §4.3 is the decision procedure.

## 2. Learning Objectives

After completing this chapter you can:

1. Implement ReAct on the Ollama tool-calling API: the Thought in the assistant's `content`, the Action in `tool_calls`, the Observation shaped by the observer — the paper's trace structure, made of verified message shapes.
2. State ReAct's strength and cost precisely: every step grounded in the latest observation; every step a full model call with linear context growth.
3. Implement Plan-and-Execute with the three roles — planner (structured output via `format=<schema>`), executor (the 05-03 loop, per step), replanner (a bounded revision pass) — as separate, testable components.
4. Design the plan representation: a pydantic schema with steps, per-step tools, and expected outcomes; plan state and step-status transitions in `AgentState.plan` (the field 05-02 reserved).
5. Apply the trade-off space as a decision procedure: task horizon, dependency structure, and drift likelihood choose the pattern — with the hybrid (plan, then ReAct within steps) as the production answer.
6. Test both patterns offline: scripted reasoners whose scripts *are* the plans and traces, with assertions on execution order, replan triggers, and budget spend.

## 3. Prerequisites

- **Chapters 05-01..05-05's predecessors**: the anatomy (05-02), the instrumented loop with its termination conditions and transcript (05-03), the envelope and repair loop (05-04). Both patterns are configurations of that machinery, not new machinery.
- **Season 01, lesson 01-13** (`seasons/season-01/lessons/01-13-llm-inference-engineering.md`): structured outputs — the planner's call is exactly the verified `format=<JSON Schema>` shape, with no tools.
- **Season 01, lesson 01-11** (`seasons/season-01/lessons/01-11-tokens-tokenization-context-windows.md`): the context accounting that makes ReAct's linear growth a number, not a vibe.
- **Season 04, lessons 04-05 and 04-08** (`seasons/season-04/lessons/04-05-prompt-injection-and-tool-poisoning.md`, `seasons/season-04/lessons/04-08-audit-trails-rate-limiting-resource-management.md`): every plan step is an action passing the same boundary; the transcript records the plan, its revisions, and the reason for each.
- **Environment**: Python 3.12, `pydantic` v2, `pytest`. Offline by construction; Ollama optional-live.

## 4. Theory: Detailed Explanation

### 4.1 ReAct: interleaved reasoning and acting

ReAct's contribution (Yao et al., 2210.03629) is the *trace shape*: the model's turn is decomposed into an explicit **Thought** ("I should check whether nginx is running before looking at logs"), an **Action** (a tool call), and an **Observation** (the result, appended to context). On the Ollama API the decomposition is already native: the *Thought* is the assistant message's `content`, the *Action* is its `tool_calls` entry, the *Observation* is the `role: "tool"` message your observer shapes. The system prompt asks for the Thought explicitly — one or two sentences before each call — because the Thought is doing real work: it is the model's stated grounds for the selection, which makes selection *reviewable* in the transcript (you can audit *why* a tool was chosen, not just *that* it was).

The strength is structural: **every decision is grounded in the latest observation.** The model never acts on a stale plan, because there is no plan — only the trace. The cost is the same sentence read backwards: **every step is a full model call**, and the context grows linearly with the trace — thought, call, result, thought, call, result — so step N's prefill includes all of steps 1..N−1. For an N-step task, ReAct costs N reasoner calls and O(N²) cumulative prefill tokens. When N is three, that is nothing; when N is twenty, it is the dominant cost of the run.

### 4.2 Plan-and-Execute: planner, executor, replanner

The plan-then-execute decomposition (Wang et al., 2305.04091 — Plan-and-Solve prompting: first devise a plan, then carry it out) is the opposite bet. The *name* "Plan-and-Execute" for the agent architecture is the LangChain lineage's; the pattern's substance is the paper's and the implementation here is this academy's — no framework in sight. Three roles:

1. **Planner** — one call, no tools, `format=<Plan schema>`: given the goal, produce an ordered step list, each step naming its tool (or `null` for a pure-reasoning step) and its *expected outcome*. This is the structured-output discipline of Season 01-13 applied to strategy instead of answers — constrained generation means the plan arrives typed, bounded (a `max_length` on steps), and valid, or the call fails loudly.
2. **Executor** — the 05-03 loop, run once per step, with a per-step prompt: the goal, the current plan (with statuses), the step to execute, and the observations so far. The executor's model still chooses arguments and can still call the repair loop — planning does not replace acting, it *frames* it.
3. **Replanner** — a bounded revision pass, triggered deterministically: a step's tool failed, or the plan is exhausted while the goal check fails. One more planner call — same schema, now given the executed steps, their outcomes, and the observations — returns a *revised plan*. The revision is recorded in the transcript as a first-class event; the original plan is never silently mutated.

The efficiency claim, made precise: for an N-step task, Plan-and-Execute costs **1 planner call + N executor calls + R replan calls**, where R is small and bounded (this chapter caps it at 1). The context per executor call is *smaller* than ReAct's at the same step count when the plan replaces long deliberation — the executor sees the plan and its step, not a re-derivation of strategy. The brittleness is equally precise: the plan was written *before any observation existed*. If step 1's result invalidates step 3's premise, the executor either burns the step anyway or hands the drift to the replanner — and drift detection is only as good as its trigger.

### 4.3 The trade-off space, as a decision procedure

| Dimension | ReAct | Plan-and-Execute |
|---|---|---|
| Adaptivity | Maximum — every step sees everything | Delayed — drift waits for a replan trigger |
| Cost for N steps | N reasoner calls; O(N²) cumulative prefill | 1 + N + R calls; smaller per-call context when plans are stable |
| Failure mode | Non-convergence (wandering; the cap catches it) | Plan/reality mismatch (silent wrong-path execution; the replanner catches *detected* drift only) |
| Auditability | The trace *is* the reasoning, step by step | The plan is an inspectable artifact *before* execution — gateable |
| Best fit | Short horizon (≤ ~6 steps), high per-step uncertainty, unknown dependencies | Longer horizon, decomposable task, stable environment, cost sensitivity |
| Worst fit | Long tasks (cost explodes) | Volatile environments where every plan is stale on arrival |

The decision procedure, as three questions: **How long is the task?** (N > ~6 tips toward planning.) **Do the steps' dependencies depend on observations?** (Heavily — ReAct, or plan-with-replan.) **How likely is the environment to contradict the plan?** (Highly — ReAct, or accept the replan budget as the price.) And the production answer, used by every serious deployment including this academy's: the **hybrid** — plan once to fix the skeleton, then run ReAct *within* each step for local adaptation. The plan bounds the horizon; the traces handle the surprises.

### 4.4 Plan representation: the schema is the contract

The plan is an artifact, and like every artifact in this academy it is typed:

```python
class PlanStep(BaseModel):
    id: int                                   # execution order, 0-based
    description: str                          # what to do, stated operationally
    tool: str | None = None                   # None = a reasoning step
    expected_outcome: str                     # what evidence success looks like

class Plan(BaseModel):
    goal: str
    steps: list[PlanStep]                     # min_length=1, max_length=8
```

Design decisions, each earned: **`tool` names a registered tool or is `None`** — the planner proposes from the envelope (05-04), and the executor validates the name against the registry exactly like any other proposal; a plan naming an unregistered tool is refused at execution, not honored. **`expected_outcome` is prose, not code** — the replanner's drift check compares outcomes against observations *by asking the model*, and the field's job is to make that comparison concrete enough to matter. **Step statuses live in state, not in the schema** — the plan is the *intention*; `AgentState.plan` carries `(PlanStep, status)` pairs with `pending | done | failed | dropped`, and the transcript records every transition. **The plan is gateable** — this is 05-01's planner dial made real: a deployment may require a human to approve the plan once before the executor runs, a one-time gate that buys oversight over an entire multi-step action sequence. The plan schema, the approval, and the revision record together are what "planner-level authority" means operationally.

## 5. Fundamental Concepts

| Concept | Definition |
|---|---|
| ReAct trace | Thought (content) + Action (tool_calls) + Observation (tool message) per step |
| Grounding | Every decision made against the latest observation — ReAct's defining property |
| Linear context growth | Step N's prefill includes all of 1..N−1: ReAct's defining cost |
| Planner | One structured-output call producing the step list (`format=<Plan schema>`, no tools) |
| Executor | The 05-03 loop, run per step, framed by the plan |
| Replanner | A bounded revision pass on detected drift; the revision is a recorded event |
| Plan schema | Steps with ids, descriptions, tools (nullable), expected outcomes |
| Step status | pending → done / failed / dropped — tracked in state, recorded in transcript |
| Drift trigger | Deterministic replan conditions: tool failure, or goal check failing at plan end |
| Replan budget | Max revisions per run (default 1) — replanning is bounded like everything else |
| Hybrid | Plan the skeleton; ReAct within steps — the production default |
| Plan gate | Optional human approval of the plan before execution (the planner dial) |

## 6. Technical Architecture

```
 REACT (one loop; strategy re-decided every step)     PLAN-AND-EXECUTE
                                                      ┌──────────────┐
 goal ──► OBSERVE ──► REASON ──► ACT ──► EVALUATE     │   PLANNER    │ 1 call
   ▲                    │ content = Thought           │ format=Plan  │ no tools
   │                    │ tool_calls = Action         └──────┬───────┘
   │                    ▼                                    │ Plan (typed)
   │            ┌──────────────┐                             ▼
   └────────────│  OBSERVER    │                      ┌──────────────┐
     Observation│ mark + bound │                      │   EXECUTOR   │ per step:
                └──────────────┘                      │  (05-03 loop)│ goal+plan+
                                                      └──────┬───────┘ step prompt
 cost: N calls, O(N²) prefill                               │ outcomes
 strength: always grounded                                  ▼
                                                     ┌──────────────┐
                                                     │  REPLANNER   │ on drift:
                                                     │ format=Plan  │ tool failed
                                                     │ + revisions  │ or goal fail
                                                     └──────────────┘ R ≤ 1
```

Both boxes-on-the-right are the *same* executor and observer as 05-02/05-03 — the patterns differ in what surrounds the loop, not in what the loop is.

## 7. Internal Execution Details

**How the Thought reaches the transcript.** The assistant message's `content` field carries the Thought when the model is in tool-calling mode (verified shape: `content` and `tool_calls` coexist in one message). The runtime records the Thought verbatim in the transcript's iteration record — alongside the action's args digest and the observation size. A trace that shows *what was looked for*, *what was done*, and *what came back* is the ReAct paper's trace, upgraded into an audit artifact: the reasoning is now reviewable, which is exactly the property you want when reviewing why an agent touched a system.

**How the planner call differs from an executor call.** Same endpoint, different payload: the planner sends the goal (and, on replans, the executed steps with outcomes and a compact observation digest) with `format: Plan.model_json_schema()` and **no `tools`** — the planner selects *steps*, not calls, and omitting the schemas both prevents tool proposals and saves their tokens (01-14's stage-2 economics). The response validates into a `Plan` or the run fails loudly: a plan that does not parse is a protocol-class failure, not a creative interpretation.

**How drift is detected — and its honest limit.** Deterministic triggers only: (a) a step's executor call failed (`tool_failed`/`invalid_arguments` after the repair loop gave up); (b) all steps completed with status `done` but the goal check — the two-stage finish — fails. On a trigger, the replanner sees the plan, the statuses, and the failure evidence, and returns a revised plan; the executor resumes from the first `pending` step; the revision is appended to the transcript with the trigger that caused it. What the replanner *cannot* do is notice semantic drift that produced clean tool results — a step that "succeeded" while answering the wrong question passes every deterministic check. That limit is the brittleness §4.3 named, and it is why the hybrid keeps ReAct inside the steps: the per-step Thought is the cheap drift detector that runs continuously.

**How the step statuses drive the executor.** The executor processes the plan in `id` order, skipping `done`, retrying `failed` only via the replanner (a straight retry loop is the wandering ReAct would have done, minus the grounding). A `failed` step that the replanner drops is marked `dropped` — recorded, never deleted. The run ends when no `pending` steps remain and the goal check passes, or the iteration/replan budgets end it.

**How the hybrid composes.** The plan's step list bounds the *horizon*; inside each step, the executor runs the ordinary 05-03 loop — Thoughts, batched fan-outs, the repair loop — against the step's description and expected outcome. The per-step iteration budget (a `Budget` per step, smaller than the run's) keeps any single step from becoming a runaway ReAct; the replan budget keeps the whole run from becoming a plan-generation loop.

## 8. Diagrams

**The same task under both patterns (the scripted scripts of §9):**

```
 TASK: diagnose the failing service on host-7

 REACT (4 reasoner calls, trace grows linearly)
  it1  T: check the service first          A: service_status(nginx)
       O: "nginx: active (running)"
  it2  T: service fine — check resources   A: host_metrics(host-7, cpu)
       O: "cpu: 94%"
  it3  T: cpu hot — look for errors        A: parse_log_file(app.log, "error")
       O: "2 lines: OOM killer..."
  it4  T: evidence complete                A: (none) → two-stage finish

 PLAN-AND-EXECUTE (1 planner call + 3 executor steps + 1 finish)
  P    Plan: [1 check service → expect "running or failed",
              2 if running, read metrics → expect "which resource is hot",
              3 read error logs → expect "the error lines"]
  S1   executor: service_status(nginx) → done
  S2   executor: host_metrics(cpu)     → done
  S3   executor: parse_log_file        → tool_failed (bad path) → DRIFT TRIGGER
  R    replanner: same plan, step 3 path corrected → done
  F    two-stage finish → FinalReport
```

Read the diagrams as a budget: ReAct bought four calls and adapted at every step; Plan-and-Execute bought four calls too (1+3) *plus* one replan — and paid it only because drift actually happened. On a run with no drift, Plan-and-Execute's step prompts are smaller than ReAct's accumulated trace: that is the efficiency case, and it is real.

## 9. Code Examples

### 9.1 Example 1 — the plan schema and the planner

```python
"""planner.py — the plan as a typed artifact, produced in one call."""
from __future__ import annotations

from typing import Any

from pydantic import BaseModel, Field, ValidationError

from reasoner import Reasoner


class PlanStep(BaseModel):
    id: int = Field(ge=0)
    description: str = Field(min_length=1, max_length=300)
    tool: str | None = Field(
        default=None,
        description="Registered tool name, or None for a reasoning step")
    expected_outcome: str = Field(min_length=1, max_length=300)


class Plan(BaseModel):
    goal: str = Field(min_length=1)
    steps: list[PlanStep] = Field(min_length=1, max_length=8)


PLANNER_SYSTEM = (
    "You are a planner for an ops agent. Given a goal, produce a short "
    "ordered plan. Each step names the tool it will use (or null for a "
    "pure-reasoning step) and the evidence that will tell you it worked. "
    "Prefer fewer steps; never invent tool names.")


class Planner:
    def __init__(self, reasoner: Reasoner, model: str = "llama3.2",
                 allowed_tools: list[str] | None = None) -> None:
        self._reasoner = reasoner
        self._model = model
        self._allowed = allowed_tools

    def plan(self, goal: str, *,
             prior: dict[str, Any] | None = None) -> Plan:
        """One structured-output call. `prior` carries executed steps,
        their statuses, and failure evidence — the replanner's input."""
        prompt = f"Goal: {goal}\nProduce the plan."
        if prior is not None:
            import json
            prompt += ("\nExecuted so far (JSON): "
                       + json.dumps(prior, default=str))
        response = self._reasoner.chat({
            "model": self._model,
            "messages": [{"role": "system", "content": PLANNER_SYSTEM},
                         {"role": "user", "content": prompt}],
            "format": Plan.model_json_schema(),      # constrained generation
            "stream": False,
            "options": {"temperature": 0.0},          # planning wants determinism
        })
        content = (response.get("message") or {}).get("content") or ""
        try:
            plan = Plan.model_validate_json(content)
        except ValidationError as err:
            raise RuntimeError(f"planner returned an invalid plan: {err}") from err
        if self._allowed is not None:
            named = {s.tool for s in plan.steps if s.tool}
            unknown = named - set(self._allowed)
            if unknown:                               # the envelope holds, even
                raise RuntimeError(                   # for the planner itself
                    f"plan names unregistered tools: {sorted(unknown)}")
        return plan
```

Two details carry the security weight: the planner runs with **no tools** (it cannot act, only plan) and its output is **validated against the envelope** — a plan naming an unregistered tool fails at planning time, not mid-execution.

### 9.2 Example 2 — ReAct on the verified message shapes

```python
"""react.py — the trace pattern. Thought = content, Action = tool_calls,
Observation = the shaped tool message. The scripted reasoner drives it."""
from __future__ import annotations

from typing import Any

from executor import Executor
from observer import Observer
from reasoner import Reasoner

REACT_SYSTEM = (
    "You are an ops agent working step by step. Before each tool call, "
    "write one short Thought stating what you are looking for and why. "
    "Then make the call. After each result, decide the next Thought from "
    "what you actually observed. Ground every claim in a tool result.")


class ReactLoop:
    def __init__(self, reasoner: Reasoner, executor: Executor,
                 observer: Observer, model: str = "llama3.2",
                 max_steps: int = 6) -> None:
        self._reasoner = reasoner
        self._executor = executor
        self._observer = observer
        self._model = model
        self._max_steps = max_steps

    def run(self, goal: str) -> dict[str, Any]:
        messages: list[dict[str, Any]] = [
            {"role": "system", "content": REACT_SYSTEM},
            {"role": "user", "content": goal},
        ]
        trace: list[dict[str, Any]] = []
        call_id = 0
        for step in range(1, self._max_steps + 1):
            response = self._reasoner.chat({
                "model": self._model,
                "messages": messages,
                "tools": self._executor.schemas(),
                "stream": False,
                "options": {"temperature": 0},
            })
            message = response["message"]
            thought = message.get("content") or ""
            messages.append(message)                  # Thought+Action in history
            calls = message.get("tool_calls") or []
            if not calls:                             # the stop proposal
                return {"answer": thought, "steps": step, "trace": trace}
            for call in calls:
                name = call["function"]["name"]
                raw = call["function"]["arguments"]
                call_id += 1
                result = self._executor.execute_sync(name, raw)
                shaped = self._observer.shape(name, call_id, result)
                messages.append({"role": "tool", "content": shaped,
                                 "tool_name": name})
                trace.append({"step": step, "thought": thought,
                              "action": name, "args_digest": raw,
                              "observation_chars": len(shaped)})
        raise RuntimeError(f"ReAct exceeded {self._max_steps} steps")
```

Every element of the paper's trace is present and *recorded*: `thought` (the stated grounds), `action` (the selection), `observation_chars` (what came back, bounded). The loop is 05-03's, with the Thought promoted from incidental content to a first-class trace field.

### 9.3 Example 3 — Plan-and-Execute with a bounded replanner

```python
"""planexec.py — planner, executor, replanner; drift triggers are
deterministic; the revision is a recorded event. Fully offline."""
from __future__ import annotations

from enum import Enum
from typing import Any

from pydantic import BaseModel, Field

from planner import Plan, Planner
from reasoner import Reasoner


class StepStatus(Enum):
    PENDING = "pending"
    DONE = "done"
    FAILED = "failed"
    DROPPED = "dropped"


class FinalReport(BaseModel):
    summary: str = Field(min_length=1)
    root_cause: str
    affected_host: str | None = None
    confidence: str = Field(default="low", pattern="^(low|medium|high)$")


class PlanExecuteRunner:
    def __init__(self, planner: Planner, executor_loop: Any,
                 max_replans: int = 1) -> None:
        self._planner = planner
        self._executor_loop = executor_loop   # the 05-03 AgentLoop, per step
        self._max_replans = max_replans

    def run(self, goal: str) -> tuple[FinalReport, list[dict[str, Any]]]:
        plan = self._planner.plan(goal)
        statuses = {s.id: StepStatus.PENDING for s in plan.steps}
        events: list[dict[str, Any]] = [{"event": "plan", "steps": len(plan.steps)}]
        replans = 0

        while True:
            pending = [s for s in plan.steps if statuses[s.id] is StepStatus.PENDING]
            if not pending:
                break
            step = pending[0]
            # Execute one step through the ordinary loop, framed by the plan.
            step_goal = (f"Goal: {plan.goal}\nPlan so far: "
                         f"{self._render(plan, statuses)}\n"
                         f"Execute step {step.id}: {step.description}\n"
                         f"Success looks like: {step.expected_outcome}")
            report, reason, transcript = self._executor_loop.run(step_goal)
            if reason.value == "goal_achieved":
                statuses[step.id] = StepStatus.DONE
                events.append({"event": "step_done", "step": step.id})
            else:
                statuses[step.id] = StepStatus.FAILED
                events.append({"event": "step_failed", "step": step.id,
                               "reason": reason.value})
                if replans >= self._max_replans:
                    break                     # bounded: no infinite replanning
                replans += 1
                prior = self._prior(plan, statuses, transcript)
                plan = self._planner.plan(goal, prior=prior)   # the revision
                for s in plan.steps:
                    statuses.setdefault(s.id, StepStatus.PENDING)
                events.append({"event": "replan", "replan": replans,
                               "steps": len(plan.steps)})

        final = self._finish(goal, plan, statuses)
        events.append({"event": "finish", "ok": final is not None})
        if final is None:
            raise RuntimeError("plan exhausted without a valid final report")
        return final, events

    def _render(self, plan: Plan, statuses: dict[int, StepStatus]) -> str:
        lines = []
        for s in plan.steps:
            lines.append(f"  [{statuses[s.id].value}] #{s.id} {s.description}")
        return "\n".join(lines)

    def _prior(self, plan: Plan, statuses: dict[int, StepStatus],
               transcript: list[Any]) -> dict[str, Any]:
        return {"statuses": {str(i): st.value for i, st in statuses.items()},
                "last_failure": transcript[-1].model_dump()
                if transcript else None}

    def _finish(self, goal: str, plan: Plan,
                statuses: dict[int, StepStatus]) -> FinalReport | None:
        # The two-stage finish over the accumulated step transcripts;
        # implemented by the executor loop's finish path in production.
        return None  # replaced by the loop's FinalReport in the exercise
```

The runner is deliberately boring: statuses in a dict, triggers on failures, one replan maximum, every event recorded. The sophistication lives where it belongs — in the planner's schema and the executor's per-step loop — and the drift story is *visible in `events`*: `step_failed` → `replan` → `step_done` → `finish`.

## 10. Practical Engineering Scenarios

**Scenario — choosing the pattern for the on-call queue.** Three standing tasks: (1) "is nginx up?" — one tool call; planning is overhead; the plain loop *is* the answer. (2) "diagnose the slow checkout" — horizon ~4, per-step uncertainty high; ReAct, with the Thought requirement making the trace reviewable. (3) "run the monthly access review across twelve hosts" — horizon 12+, steps decomposable, environment stable within a run; Plan-and-Execute with the plan gate: a human approves the twelve-step plan once, the executor grinds through it, and the cost is bounded regardless of how chatty the per-step reasoning would have been. Three tasks, three answers — the decision procedure, applied.

**Scenario — the plan gate in a change process.** The compliance team requires human sign-off before any multi-step investigation runs against production. Planner-level authority (05-01's dial) is exactly this: the planner's output is a typed, reviewable artifact — steps, tools, expected outcomes — that a human approves before the executor makes a single call. The approval is recorded (04-08's audit chain), the executor cannot exceed the approved plan without a replan event, and a replan past the budget stops the run for a fresh approval. The gate costs one human minute per run and buys "no unreviewed action sequence," which is a sentence a change board can sign.

**Scenario — the stale plan, caught by the hybrid.** A planned investigation assumes `host-7` runs the payments service; step 2's executor discovers the service moved to `host-9`. A pure Plan-and-Execute burns steps 2–4 against the wrong host (clean tool results, useless evidence — the drift the deterministic triggers cannot see). The hybrid catches it *inside* the step: the executor's Thought reads the observation, the per-step loop re-aims at `host-9`, the step still completes `done`, and the transcript shows the adaptation without a replan. Plans fix the skeleton; ReAct handles the flesh.

## 11. Common Mistakes

1. **ReAct without the Thought requirement.** Without the stated grounds, the trace degenerates into a call log and the reviewability property is gone. The system prompt asks; the transcript records; the review reads.
2. **ReAct on long horizons.** N=20 with linear growth is a cost incident, not a pattern. Past ~6 steps, plan — or at least budget the trace explicitly.
3. **The planner with tools attached.** The planner selects steps, not calls. With `tools` in its payload it will start proposing executions outside the loop, past the gates — a boundary violation wearing a planning costume.
4. **An unvalidated plan.** A plan that parsed as prose is a wish, not an artifact. `format=<Plan schema>` plus pydantic validation plus the envelope check — or the run does not start.
5. **Unbounded replanning.** Every replan is a full planner call plus a re-render; without a budget, drift becomes a plan-generation loop. Cap it (default 1), record every revision, stop on exhaustion.
6. **Silently mutating the plan.** The original plan is the artifact that was (possibly) approved. Revisions are new recorded events; the transcript must be able to show plan-v1 and plan-v2 and the trigger between them.
7. **Counting on the replanner to catch semantic drift.** It catches *detected* drift only — tool failures and failed goal checks. A step that succeeds while answering the wrong question passes every deterministic trigger; the hybrid's per-step Thoughts are the continuous detector.
8. **Forgetting that plan steps pass the same gates.** A plan approved by a human is not a license: every step's calls still pass validation, the envelope, and the write gate. Approval covers the *sequence*; the boundary still covers each *action*.

## 12. Security Implications

Planning changes the *shape* of model authority, and each shape has its own exposure. ReAct concentrates authority in the per-step decision: a steered model produces a plausible Thought and a hostile Action in the same message — which is why the Thought's value is audit, not authorization: it makes the steering *visible in the transcript*, and the action still passes the boundary (05-02's executor, 04-08's gate). Plan-and-Execute concentrates authority *earlier*: the plan is a single, reviewable, gateable artifact — the strongest oversight property in this chapter — but the planner is also a new injection target: hostile content that reached the planner's context (a poisoned tool description in the envelope it plans against, a hostile goal) is executed *systematically* by the executor. The mitigations follow the anatomy: the planner runs tool-less and envelope-checked; the executor's per-step prompts carry only plan material you produced; every replan is recorded with its trigger; and the plan gate converts "the model decided the sequence" into "a human approved the sequence the model proposed" — 05-01's dial, locked to the position the change process requires.

## 13. Performance Considerations

- **ReAct's prefill is quadratic in steps.** Step N re-prefills the whole trace: total ≈ Σ tokens(i) for i in 1..N. At a 2 KB observation cap and 6 steps that is tens of KB — fine. At 20 steps and loose bounds it is hundreds of KB and seconds of prefill *per step*.
- **The planner call is cheap and buys budget certainty.** One structured call (~1k tokens in, ~300 out) replaces N strategy re-derivations. The plan also lets you *estimate* the run before executing: steps × per-step budget is a number you can put in a capacity plan — ReAct cannot make that promise.
- **`temperature: 0.0` for planning.** Planning wants the model's most probable decomposition, not a sample from it; seed it for reproducible plans within a build (the verified options).
- **Batch within steps.** The fan-out of 05-04 works inside both patterns: a step that gathers three independent facts costs one executor reasoner call, not three. The plan's step count and the fan-out's batch size together determine the real round-trip bill.

## 14. Engineering Trade-offs

| Decision | Wins | Costs |
|---|---|---|
| ReAct (no plan) | Maximum adaptivity; every step grounded; simple machinery | Linear context growth; cost scales with wandering; no pre-execution oversight |
| Plan-and-Execute | Cost bounded by the plan; the plan is gateable and reviewable | Brittle to undetected drift; planner + replanner machinery to maintain |
| Hybrid (plan + ReAct per step) | Bounded horizon *and* local adaptation; the production default | Two budgets to tune (per-step and replan); the most moving parts |
| Plan gate on every run | Human oversight of whole action sequences | Human latency on every run — reserve for production/write-adjacent tasks |
| Replan budget = 1 | Drift recovery without plan-generation loops | A second drift needs a fresh run (recorded, and usually the right call) |
| Thought required in traces | Reviewable reasoning; drift visible to humans | A few tokens per step; occasional filler Thoughts to prune |
| Expected outcomes as prose | Model-comparable success criteria | Not mechanically checkable — the honest limit of drift detection |

## 15. Official References

All URLs accessed 2026-12-26.

1. ReAct: Synergizing Reasoning and Acting in Language Models — Yao et al., arXiv:2210.03629 — the interleaved Thought/Action/Observation pattern of §4.1/§9.2: https://arxiv.org/abs/2210.03629
2. Plan-and-Solve Prompting: Improving Zero-Shot Chain-of-Thought Reasoning by Large Language Models — Wang et al., arXiv:2305.04091 — the plan-then-execute decomposition of §4.2/§9.3 (the "Plan-and-Execute" *name* for the agent architecture is the LangChain lineage's; cited here only as lineage, never as design authority — the implementation is this academy's): https://arxiv.org/abs/2305.04091
3. Reflexion: Language Agents with Verbal Reinforcement Learning — Shinn et al., arXiv:2303.11366 — the reflection loop that extends both patterns in 05-06: https://arxiv.org/abs/2303.11366
4. Ollama API reference — `format` as JSON Schema (the planner's constrained call), `options.temperature`/`seed`, the `tools`/`tool_calls` shapes: https://github.com/ollama/ollama/blob/main/docs/api.md (version-dependent)
5. Season 01 lesson 01-13 — structured outputs and the sampler options the planner depends on: `seasons/season-01/lessons/01-13-llm-inference-engineering.md`
6. Season 01 lesson 01-11 — the context accounting behind the O(N²) prefill claim: `seasons/season-01/lessons/01-11-tokens-tokenization-context-windows.md`
7. Chapters 05-02..05-04 of this season — the components, the loop, and the envelope both patterns configure: `seasons/season-05/lessons/05-02-anatomy-of-an-agent.md`, `seasons/season-05/lessons/05-03-the-agent-loop.md`, `seasons/season-05/lessons/05-04-tool-selection-and-task-decomposition.md`
8. Season 04 lesson 04-08 — the audit chain that records plans, revisions, and approvals: `seasons/season-04/lessons/04-08-audit-trails-rate-limiting-resource-management.md`
9. pydantic v2 documentation — `model_json_schema`, `model_validate_json`, `Field` bounds (the plan artifact's typing): https://docs.pydantic.dev/latest/

## 16. Practical Exercises

Work through `exercises/exercise-05-05.md` (repo-relative: `seasons/season-05/exercises/exercise-05-05.md`). Highlights:

- **Exercise 05-05-2 (debugging):** a Plan-and-Execute runner that replans without bound — a failing step regenerates the plan forever; add the budget and prove termination with a scripted loop.
- **Exercise 05-05-4 (design):** design the plan gate for the change process — the approval artifact, the recorded decision, and what a replan does to an approved plan.
- **Exercise 05-05-5 (advanced):** implement both patterns on the same scripted task and produce the cost comparison (reasoner calls, cumulative prefill estimate) from the transcripts — the trade-off table, measured.

## 17. Knowledge Review

1. **Q: Map ReAct's three trace elements onto the verified Ollama message shapes.**
   A: Thought = the assistant message's `content`; Action = its `tool_calls` entry (`function.name`, `function.arguments`); Observation = the appended `{"role": "tool", "content": <shaped>, "tool_name": <name>}` message. The trace is native to the protocol; the system prompt elicits the Thought explicitly.
2. **Q: State ReAct's strength and its cost as precise claims.**
   A: Strength — every decision is grounded in the latest observation (no stale plan exists). Cost — one full model call per step, with step N's prefill including steps 1..N−1: N calls and O(N²) cumulative prefill tokens.
3. **Q: What does the planner's call look like on the wire, and why no `tools`?**
   A: `POST /api/chat` with `format: Plan.model_json_schema()` (constrained generation), no `tools`, `temperature: 0`. Omitting tools prevents the planner from proposing executions outside the loop and saves the schema tokens; its output validates into `Plan` or the run fails loudly.
4. **Q: What drift does the deterministic replanner catch, and what does it miss?**
   A: It catches tool failures and a failed goal check at plan end — the deterministic triggers. It misses semantic drift: a step that succeeds while answering the wrong question passes every trigger; the hybrid's per-step ReAct Thoughts are the continuous detector.
5. **Q: A human approves a plan. What does that approval cover, and what does it not?**
   A: It covers the *sequence* — the recorded plan-v1 becomes the artifact the executor is bound to, and revisions require a recorded replan event (and, under a strict gate, fresh approval). It does not replace the per-action boundary: every call still passes validation, the envelope, and the write gate; approval of a plan is not authorization of a write.

## 18. Chapter Examination

Take the graded quiz at `assessments/season-05/quizzes/quiz-05-05.md`. It tests: the ReAct trace mapping and its cost model; the planner/executor/replanner roles and their wire shapes; the plan schema and status transitions; the drift triggers and their honest limit; the trade-off decision procedure and the hybrid; and the security properties of gateable plans versus per-step authority. This completes the Season 05 core: the next chapter (05-06) extends the loop with reflection — verbal self-feedback per Shinn et al., arXiv:2303.11366.
