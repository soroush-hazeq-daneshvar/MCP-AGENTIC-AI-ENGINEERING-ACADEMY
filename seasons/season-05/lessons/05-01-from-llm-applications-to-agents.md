# Chapter 05-01 — From LLM Applications to Agents

```yaml
chapter_code: "05-01"
title: "From LLM Applications to Agents"
season: "Season 05 — Agentic AI Fundamentals and Principles"
estimated_time: "4–5 hours"
prerequisites:
  - "Season 01 lesson 01-14 (the tool loop: iteration cap, allowlist, argument validation, bounded outputs, the two-stage pattern)"
  - "Season 01 season project — seasons/season-01/season-project/ops-assistant/src/ops_assistant/agent.py (the productionized loop)"
  - "Season 02 lesson 02-05 (tool definitions: descriptions as the model's only documentation)"
  - "Season 04 lessons 04-05, 04-06, 04-08 (the defense stack, the confused deputy, the write gate and the audit chain)"
runtime: "Python 3.12, httpx against the Ollama HTTP API, pydantic v2, pytest; no agent frameworks"
exercise_file: "exercises/exercise-05-01.md"
quiz_file: "assessments/season-05/quizzes/quiz-05-01.md"
doc_verification_date: "2026-12-26"
```

## 1. Chapter Introduction

You have spent four seasons building the parts. Season 01 gave you the tool loop — advertise tools, receive `tool_calls`, validate, execute, append, repeat, capped. Season 02 gave you the protocol that lets tools live in separate processes. Season 03 made the fleet real: servers that read logs, query metrics, and report service status. Season 04 made it survivable: the defense stack, the write gate, the audit chain. Season 05 assembles these parts into the thing the whole academy has been building toward, and this chapter draws the one line that makes the assembly principled rather than fashionable: **the line between an LLM application and an agent is the line that separates your control flow from the model's.**

The distinction is not marketing and it is not a spectrum of product sophistication. It is a statement about who owns the branch instruction. In an LLM application, every branch in the control flow was authored by you at development time: the model is called at points you chose, its output fills in text at points you chose, and the sequence of calls is fixed no matter what the model says. In an agent, your code provides a loop and a set of limits — and inside that loop, the model's output *selects the next action*. The control flow is discovered at runtime, from observations the model itself caused. That single property is what makes agents useful for open-ended work and dangerous for everything else, and every engineering rule in this season follows from it.

This chapter defines the anatomy every later chapter assumes (goal, environment, observation, action, feedback), places the taxonomy — tool-using assistant, planner, autonomous agent — on the two axes that actually matter (model authority, human control), states the determinism check that tells you when *not* to build an agent, and audits the Season 01 loop to show exactly what was already there and what Season 05 adds.

## 2. Learning Objectives

After completing this chapter you can:

1. State the application/agent distinction precisely: in an LLM application *your* code enumerates every branch around the model calls; in an agent the *model's* output determines the control flow inside *your* loop.
2. Name the five components of the definitional anatomy — goal, environment, observation, action, feedback — and map each to a concrete artifact you already own from Seasons 01–04.
3. Place the taxonomy (tool-using assistant → planner → autonomous agent) on the two axes of model authority and human control, and treat it as a policy dial rather than a product ladder.
4. Apply the determinism check: enumerate the control flow of a task; if the enumeration closes at development time, build an application, not an agent.
5. Audit `seasons/season-01/season-project/ops-assistant/src/ops_assistant/agent.py` and identify which agent properties it already has (iteration cap, allowlist, validation, bounded outputs) and which two it lacks (persistent reasoning state, a goal/plan layer).
6. Defend the no-framework position of this season: the loop, the state, and the limits are built from first principles over the verified Ollama API shapes, because a framework automates decisions you are here to learn to make.
7. Estimate the cost profile of an agent before building one: N round-trips of growing prefill, where N is discovered at runtime.

## 3. Prerequisites

- **Season 01, lesson 01-14** (`seasons/season-01/lessons/01-14-function-calling-structured-outputs-tool-use.md`): the verified tool-calling protocol, the loop contract, the three failure classes, the two-stage pattern. This chapter reuses every shape from that lesson without re-deriving it.
- **Season 01 season project**: `seasons/season-01/season-project/ops-assistant/src/ops_assistant/agent.py` — the productionized loop (4-phase iteration, `FakeOllamaClient` for offline tests, structured final answer via `format=<schema>`). Read it before Section 4.5.
- **Season 02, lesson 02-05** (`seasons/season-02/lessons/02-05-tools.md`): tool definitions as model-facing documentation; the annotations-untrusted Warning.
- **Season 04**: lesson 04-05 (the defense stack: provenance marking, structured outputs, the action boundary), lesson 04-06 (the model as steerable infrastructure — the confused deputy), lesson 04-08 (the write gate, the audit chain, the output caps).
- **Environment**: Python 3.12, `httpx`, `pydantic` v2, `pytest`. Ollama optional-live: every lab in this season runs offline against the scripted reasoner.

## 4. Theory: Detailed Explanation

### 4.1 The precise distinction: who owns the branch

Write the distinction as a claim about control flow, because that is the form an infra engineer can test:

> **LLM application**: a program in which model calls are *statements*. The control-flow graph is authored at development time. The model's output determines *text*, never *branching*.

> **Agent**: a program in which the model's output determines *branching*. Your code owns the loop, the state, and the limits; the model owns the *selection of the next action* within them. The control-flow graph is completed at runtime.

Three clarifications that keep the boundary sharp:

- **Structured outputs do not make an application an agent.** `format=<schema>` (Season 01-13) constrains the model's output *shape*; the program still decides what happens next. The schema types the text; it does not hand over the branch.
- **A classifier-router is the boundary case, and it is an application.** One model call selects among a branch set *you enumerated* (`refund`, `escalate`, `answer`). The choice is the model's, but the branch set is closed and authored, the selection is one-shot, and no observation the model causes changes the program. Call it a one-step agent if you like; engineering-wise it is an application with a probabilistic `switch`.
- **The test is not "does it call tools."** A fixed ETL pipeline that calls a summarizer at step 3 is an application with a tool. The test is whether the *sequence* of calls is a function of what the model observes.

The distinction has a precise failure mode on each side. Get it wrong in the agent direction and you have built a state machine you cannot debug, whose behavior changes with a model update you did not review. Get it wrong in the application direction and you have written 400 lines of `if/elif` that a nine-line loop would have expressed — and that shatters the first time reality presents a branch you did not enumerate.

### 4.2 The definitional anatomy: goal, environment, observation, action, feedback

Every system worth calling an agent has the same five parts. Define them infra-style, with the artifact you already own for each:

| Component | Definition | The artifact you own |
|---|---|---|
| **Goal** | The termination condition, stated by a principal outside the loop. Not a prompt — a *checkable* condition ("produce an IncidentReport that names the failing service") plus a budget ("within 8 iterations") | The user message + the `IncidentReport` schema (Season 01 project) |
| **Environment** | Everything the agent can observe and act on, outside itself. For this academy: the fleet — the Season 03/04 MCP servers and the files they read | `linux-ops-mcp`, `monitoring-mcp`, the Season 04 `secure-monitoring-mcp` |
| **Observation** | Data the environment returns into the loop — always untrusted, always bounded, always provenance-marked (04-05) | The tool-result message: `{"role": "tool", "content": ..., "tool_name": ...}` |
| **Action** | The model's selected effect on the environment: a tool call with arguments, or the decision to stop and answer | The `tool_calls` entry: `{"function": {"name", "arguments"}}` |
| **Feedback** | The loop's response to an action: the observation itself, or a structured error the model can correct (Season 01-14's error-feedback path; MCP's `isError` channel from 02-05) | The `ToolError` JSON appended as a tool result |

Two properties of the anatomy matter more than the list. First, **the loop closes through the model**: observation and feedback are not "returned" to the caller, they re-enter the context window and change the next action. That is the mechanism by which the model owns the control flow. Second, **the goal is not in the model**. The goal, the budget, and the gates are yours; the model proposes actions toward the goal, and every proposal passes your boundary. Season 04-05's conclusion — the model cannot be the security boundary — is the security corollary of this anatomy.

### 4.3 The taxonomy: a dial, not a ladder

The common taxonomy — tool-using assistant, planner, autonomous agent — is usually drawn as a maturity ladder. Draw it instead as a **policy dial** with two readable axes:

- **Model authority**: which decisions the model makes. An assistant decides *which tool, which arguments, when to stop*. A planner additionally decides *what the steps are*. An autonomous agent additionally decides *how to reorder, retry, and re-plan when reality disagrees*.
- **Human control**: which decisions are gated. The human always owns the goal, the budget, and the tool allowlist. What varies is whether each *execution* of a plan needs approval, and whether re-planning is autonomous or gated.

| Level | Model decides | Human decides | Season artifact |
|---|---|---|---|
| Tool-using assistant | tool selection, arguments, when to answer | goal, allowlist, budget; nothing else to gate (all read-only) | Season 01 Ops Assistant |
| Planner | the step list (a plan), then per-step tool selection | approves the plan *once*, then per-write gates | Season 05-05's Plan-and-Execute |
| Autonomous agent | steps, reordering, re-planning, retries | goal + budget + the write gate + the audit chain — the *boundaries*, not the moves | Season 05-06+ (Reflexion, 2303.11366) |

Two engineering consequences of the dial framing. First, **authority is granted per-decision, not per-product**: you can ship a system that plans autonomously but executes nothing without approval — that is a planner with a hard gate, not a lesser agent. Second, **the dial has a security floor**: whatever the setting, the Season 04 stack still applies — tool results are untrusted input, writes need scope *and* approval, every action is audited. Increasing model authority increases the *rate* at which actions are proposed; it never relaxes the boundary they pass through.

### 4.4 When NOT to build an agent: the determinism check

The most valuable line in this chapter is the one that says "don't." The check:

> **Enumerate the control flow.** Sit down and write out every branch the task can take. If the enumeration *closes* — you can write the full dispatch, and reality will not present a branch you missed — build an application. If the enumeration does not close — the next step depends on what you find, which depends on the step before — the task is open-ended, and an agent is the honest shape.

Worked infra examples, both directions:

- **Certificate rotation**: enumerated. Check expiry → if < N days, generate key, CSR, renew, reload, verify, alert on any failure. Every branch is knowable at development time (failure modes included: renewal fails → alert + retain old cert). This is a cron job plus a script. An agent here is *worse*: slower (inference round-trips), costlier, non-deterministic where determinism is the point, and unauditable in the way you audit a script.
- **"Why did the deploy of `payments-api` to `prod-eu` fail?"**: open-ended. The first step depends on what you find: is it in the CI logs? A failed health check? A config drift? A dependency outage? The *sequence of things to look at* is discovered at runtime from observations. Enumerating it means writing the on-call runbook — and the runbook's own first line is "inspect the relevant failure," which is not a branch, it is a policy for generating branches. Agent-shaped.
- **The mixed case — bounded open-endedness**: "triage the alert, then either file a report (read-only) or propose a remediation for approval." Open-ended in *discovery*, enumerated in *consequence*: the terminal actions are known and gated. This is the common production shape, and the dial from §4.3 is how you set it: autonomous discovery, gated effect.

The check has a cost corollary: an agent's latency and token spend are **runtime-discovered** — you cannot know the round-trip count in advance, only bound it (the iteration cap). A pipeline's cost is a constant you can put in a capacity plan. Budget accordingly, and prefer the application whenever the check closes.

### 4.5 The seed: what the Season 01 loop already was

Open `seasons/season-01/season-project/ops-assistant/src/ops_assistant/agent.py` and read `OpsAssistantAgent.run` against the anatomy. It already had most of an agent's *limits*:

| Season 01 agent property | Where it lives in `agent.py` |
|---|---|
| The loop | `run()`: `for iteration in range(1, max_iterations + 1)` — observe (chat), reason (the model's message), act (`_execute_tool_call`), repeat |
| The iteration cap | `config.max_iterations`; exhaustion raises `AgentLoopError` — a *limit*, not a hope |
| The allowlist | `self._registry.get(name)` returns `None` for anything not registered → `unknown_tool` error result; injected instructions cannot invoke tools that do not exist |
| Argument validation | `tool.model.model_validate(arguments)` — pydantic before execution; model output is untrusted input |
| Bounded execution | `asyncio.wait_for(..., timeout=per_tool_timeout_s)` — a tool cannot hang the loop |
| Structured errors as feedback | `ToolError(code=..., message=...)` appended with the same shape as a success — the model can correct itself |
| The observation discipline | Results are JSON-serialized strings; the system prompt forbids inventing what tools did not return |
| The audit seed | `self.trace` — a human-readable record of every iteration's decisions, printed to stderr |

What it lacked was exactly two things, and they are the two things this season adds:

1. **Reasoning state beyond the message list.** The Season 01 model reacts turn by turn. It has no place to record "I have already checked the service, next I should look at the logs" other than the growing transcript — no plan, no goal restatement, no working memory that survives context pressure. Season 05 gives the loop an explicit state store: context, plan, tool state, budget counters (05-02, 05-03).
2. **A goal/plan layer.** The Season 01 "goal" was implicit in the user message. A planner makes the goal an explicit, inspectable artifact — a step list the model produced, your code can gate, and a replanner can revise (05-05).

Everything else — the cap, the allowlist, the validation, the bounds, the audit — carries forward *unchanged*. That is the season's construction thesis: an agent is a loop, a state, and a set of limits, and you already own the limits.

## 5. Fundamental Concepts

| Concept | Definition | Engineering rule |
|---|---|---|
| LLM application | Model calls as statements; control flow authored at development time | Enumerate every branch; the model fills in text |
| Agent | The model's output selects the next action inside your loop | Control flow completed at runtime, within your limits |
| Goal | The checkable termination condition + budget, owned by the principal | Never trust the model's self-assessment of "done" |
| Environment | What the agent can observe and act on — the fleet, the filesystem | Bound it: the tool allowlist *is* the environment's edge |
| Observation | Environment data entering the loop | Untrusted, bounded, provenance-marked (04-05) |
| Action | The model's selected effect: a tool call or a stop | Always passes validation and the gates before execution |
| Feedback | The loop's response to an action, re-entering context | Structured errors the model can correct (01-14, 02-05) |
| Model authority | Which decisions the model makes (tool, arguments, plan, re-plan) | A dial set per deployment — granted per-decision |
| Human control | The goal, the budget, the allowlist, the gates | Never delegated to the model, at any dial setting |
| Determinism check | Enumerate the control flow; does the enumeration close? | Closed → application. Open → agent |

## 6. Technical Architecture

The two control-flow shapes, side by side — the picture that the rest of the season implements on the right:

```
LLM APPLICATION                          AGENT
control flow: authored                   control flow: discovered at runtime

 ingest ──► prompt ──► model ──► parse    ┌─────────────── YOUR LOOP ───────────────┐
    │                        │            │                                          │
    ▼                        ▼            │   goal + budget (yours, fixed)           │
 branch A? ──► tool X                     │        │                                 │
 branch B? ──► tool Y                     │        ▼                                 │
 branch C? ──► answer                     │  ┌─ observe ◄──────────────────────┐     │
    ▲                                     │  │      │                          │     │
 every branch enumerated                  │  │      ▼                          │     │
 at development time                      │  │   reason (model: picks action   │     │
                                          │  │      or "stop")                 │     │
                                          │  │      │                          │     │
                                          │  │      ▼                          │     │
                                          │  │   act ──► [validate, gate,      │     │
                                          │  │              execute, bound]    │     │
                                          │  │      │                          │     │
                                          │  └──────┴── feedback/observation ┘     │
                                          │       until: goal │ cap │ human stop   │
                                          └──────────────────────────────────────────┘
```

The agent side is deliberately drawn as *your* container: the model operates inside machinery you wrote. The loop, the state, the caps, the gates, the audit — those are Season 01/04 artifacts in a new arrangement. The only new tenant is the model's authority to pick the next move.

## 7. Internal Execution Details

**How the model's output becomes a branch, mechanically.** There is no magic: the branch instruction is the `tool_calls` array in the `/api/chat` response (verified shape, Season 01-14). Your dispatcher reads `message["tool_calls"][i]["function"]["name"]` and indexes your registry with it. That dictionary lookup *is* the dynamic branch. Three consequences worth internalizing: (1) the branch set is exactly your registry's keys — the allowlist is not a security add-on, it is the definition of which branches exist; (2) an unknown name is not a crash, it is the `unknown_tool` feedback path — the model proposed a branch your program does not have, and the loop continues; (3) the model also proposes *termination* — a response with no `tool_calls` ends the loop — but termination is subject to your goal check (the two-stage pattern forces the typed final answer regardless).

**What the model owns vs what you own, precisely.** The model owns: action selection (which tool), argument synthesis (the values), and the termination proposal. You own: the loop bound, the branch set (registry), validity (pydantic), effect (the write gate), visibility (bounding and provenance marking), and the record (the audit chain). Any property you can name in a review — "the agent cannot read `/etc/shadow`," "no write without approval," "every action is attributable" — is a property of *your* half. That is why 04-05's conclusion holds at any authority setting.

**Why the tools array is in every request.** The `tools` array is serialized into the prompt by the chat template; the model reads the schemas as tokens (01-14 §7). The agent's "knowledge of its environment" is literally its context: tool descriptions are the selection signal (02-05), and the observation history is the evidence base. This is why context budgeting (01-11) is agent engineering: the state store's largest component is the transcript, and every round-trip re-prefills it.

**Why the scripted reasoner is the season's substrate.** If the model owns the branching, a test that depends on the model's actual choices tests the model, not your machine. Every Season 05 lab therefore runs the loop against a scripted reasoner (the `FakeOllamaClient` pattern from the Season 01 project, promoted): canned responses popped from a script, every request recorded for assertions. The assertions then land on the *controls* — what executed, what was blocked, what was audited — which is what you are engineering.

## 8. Diagrams

**The authority dial, with the Season 04 gates invariant:**

```
 authority  ▲
 (model     │  autonomous agent          planner            tool-using assistant
  decides   │  steps + re-plan +         plan once,         tool + args + stop
  more)     │  retries                   then per-step      (Season 01 = here)
            │                            tool selection
            │
            ├──────────────────────────────────────────────────────────────────────►
                 LESS human control on moves — MORE on consequences
            │
            │  INVARIANT ACROSS THE DIAL (Season 04, carried wholesale):
            │   • tool results = untrusted input (04-05)
            │   • writes need scope AND approval (04-08)
            │   • every action audited (04-08)   • model = steerable deputy (04-06)
```

**The Season 01 seed → Season 05 agent, as a parts list:**

```
 Season 01 loop (agent.py)              Season 05 agent (this season)
 ─────────────────────────              ─────────────────────────────
 loop .................... owned        loop .................. instrumented (05-03)
 iteration cap ........... owned        budget counters ....... in the state (05-03)
 tool allowlist .......... owned        capability envelope ... unchanged (05-04)
 pydantic validation ..... owned        repair loop ........... generalized (05-04)
 bounded outputs ......... owned        observation contract .. provenance marks (05-03)
 trace (stderr) .......... owned        transcript ............ first-class artifact (05-03)
 messages list ........... owned        state store ........... context+plan+tool
                                        ...
                                        MISSING THEN: reasoning state, plan layer
                                        ADDED NOW: 05-02 (anatomy), 05-05 (planning)
```

## 9. Code Examples

### 9.1 Example 1 — the determinism check, as two programs

The same goal ("tell me why the deploy failed") written both ways. First as an application — every branch enumerated:

```python
"""The application shape: every branch authored at development time."""
from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class DeployDiagnosis:
    cause: str          # enumerated: the causes YOU decided can exist
    evidence: str
    next_action: str    # enumerated: from YOUR runbook


def diagnose_deploy_application(
    ci_log: str, health_probe: str, dependency_status: str
) -> DeployDiagnosis:
    """A closed dispatch: every cause has a authored branch, in a fixed order."""
    if "BUILD FAILED" in ci_log:
        return DeployDiagnosis("build", ci_log[-500:], "re-run with verbose logs")
    if "readiness probe failed" in health_probe:
        return DeployDiagnosis("healthcheck", health_probe, "roll back the release")
    if dependency_status != "ok":
        return DeployDiagnosis("dependency", dependency_status, "page the dependency owner")
    return DeployDiagnosis("unknown", "no enumerated cause matched", "escalate to on-call")
```

The enumeration closes: three causes, one fallback, a fixed order. Now the same goal as an agent — the sequence is discovered from observations:

```python
"""The agent shape: the loop is fixed; the SEQUENCE of lookups is not.

Offline-only demo: the reasoner is scripted (the FakeOllamaClient pattern),
so the run is deterministic and needs no Ollama. The point is the shape:
which lookup happens next is decided by the model from what it has seen.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

MAX_ITERATIONS = 8


@dataclass(frozen=True)
class FakeTool:
    """A tool as the model sees it: a schema plus a run() that answers."""
    schema: dict[str, Any]
    run: Any  # Callable[[dict[str, Any]], str] — kept Any for the demo


def diagnose_deploy_agent(reasoner: Any, env: dict[str, FakeTool]) -> str:
    messages: list[dict[str, Any]] = [
        {"role": "system", "content": "Diagnose the deploy failure. Ground every "
                                      "claim in a tool result. Stop when you can."},
        {"role": "user", "content": "Why did the deploy of payments-api fail?"},
    ]
    for _ in range(MAX_ITERATIONS):
        response = reasoner.chat({
            "model": "llama3.2",
            "messages": messages,
            "tools": [tool.schema for tool in env.values()],
            "stream": False,
            "options": {"temperature": 0},
        })
        message = response["message"]
        messages.append(message)
        calls = message.get("tool_calls") or []
        if not calls:
            return message["content"]            # the model proposes termination
        for call in calls:
            name = call["function"]["name"]
            result = env[name].run(call["function"]["arguments"])
            messages.append({"role": "tool", "content": result, "tool_name": name})
    raise RuntimeError("iteration cap exceeded: the sequence never converged")
```

The application is 25 lines and complete. The agent's `for` loop is also short — but its *behavior space* is the product of the tool set and the model's policy, which is precisely what you are buying (open-endedness) and precisely what you must bound (the cap, the allowlist, the gates).

### 9.2 Example 2 — the anatomy as typed data

The five anatomy components as pydantic models, plus the minimal loop that closes through the model:

```python
"""The definitional anatomy as types. Every Season 05 lesson refines these."""
from __future__ import annotations

from enum import Enum
from typing import Any, Literal

from pydantic import BaseModel, Field


class Goal(BaseModel):
    """Yours, not the model's: a checkable condition plus a budget."""
    statement: str = Field(min_length=1)
    success_schema: dict[str, Any]          # what "done" looks like (JSON Schema)
    max_iterations: int = Field(ge=1, le=64)
    allowed_tools: frozenset[str]           # the capability envelope


class Observation(BaseModel):
    """Environment data entering the loop. Born untrusted."""
    source: Literal["tool", "user", "system"]
    tool_name: str | None
    content: str = Field(max_length=8_192)  # bounded at the door (04-05)
    call_id: int | None = None              # provenance (04-05)


class Action(BaseModel):
    """The model's proposal. Nothing here has executed yet."""
    kind: Literal["tool_call", "stop"]
    tool_name: str | None = None
    arguments: dict[str, Any] = Field(default_factory=dict)


class Feedback(BaseModel):
    """The loop's response to an action; re-enters context as a tool result."""
    call_id: int
    ok: bool
    content: str = Field(max_length=8_192)
    error_code: str | None = None           # ToolError codes from Season 01
```

The loop that uses them — note which line is the model's and which are yours:

```python
def render_tool_schemas(allowed: frozenset[str]) -> list[dict[str, Any]]:
    """Yours: the envelope, rendered from the registry — trimmed per task."""
    return [t.schema for t in REGISTRY if t.name in allowed]


def one_iteration(state_messages: list[dict[str, Any]], reasoner: Any,
                  goal: Goal, dispatch: dict[str, Any]) -> str | None:
    """Returns the final answer, or None when the loop must continue.

    The model's line is marked. Every other line is machinery you authored.
    """
    response = reasoner.chat({                          # YOUR call shape
        "model": "llama3.2",
        "messages": state_messages,
        "tools": render_tool_schemas(goal.allowed_tools),   # YOUR envelope
        "stream": False,
        "options": {"temperature": 0},
    })
    message = response["message"]
    state_messages.append(message)
    calls = message.get("tool_calls") or []
    if not calls:
        return message["content"]                       # MODEL: proposes stop
    for call in calls:
        name = call["function"]["name"]                 # MODEL: picks the branch
        args = call["function"]["arguments"]            # MODEL: synthesizes values
        if name not in dispatch:                        # YOURS: the envelope holds
            result = f"Error: unknown tool '{name}'"
        else:
            result = dispatch[name](args)               # YOURS: validate+execute
        state_messages.append(
            {"role": "tool", "content": result, "tool_name": name})
    return None                                         # YOURS: the loop continues
```

### 9.3 Example 3 — auditing the Season 01 seed: the two extension points

The audit from §4.5 as a checkable artifact — a subclass that names what exists and attaches the two missing pieces where they will land in 05-02/05-03:

```python
"""The Season 01 -> Season 05 delta, expressed as code.

Read agent.py's OpsAssistantAgent first (Season 01 project); this module
states, in its type surface, what that loop already guaranteed and where
this season's additions attach.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from pydantic import BaseModel, Field


@dataclass
class Budget:
    """The iteration cap, generalized into counters the state can report."""
    iterations_used: int = 0
    tool_calls_made: int = 0
    max_iterations: int = 8

    @property
    def exhausted(self) -> bool:
        return self.iterations_used >= self.max_iterations


class PlanStep(BaseModel):
    """The plan layer the Season 01 loop lacked (fully built in 05-05)."""
    index: int = Field(ge=0)
    description: str = Field(min_length=1)
    status: str = Field(default="pending")   # pending | done | failed | dropped


@dataclass
class AgentState:
    """The reasoning state the Season 01 loop lacked (built in 05-02/05-03).

    Season 01 had exactly one of these five fields: `messages`.
    """
    messages: list[dict[str, Any]] = field(default_factory=list)
    plan: list[PlanStep] = field(default_factory=list)      # NEW: the goal layer
    tool_state: dict[str, Any] = field(default_factory=dict)  # NEW: handles, cursors
    budget: Budget = field(default_factory=Budget)           # CAP, now inspectable
    transcript: list[dict[str, Any]] = field(default_factory=list)  # NEW: 05-03


def season01_guarantees() -> list[str]:
    """What agent.py already enforced — carried into Season 05 unchanged."""
    return [
        "iteration cap (config.max_iterations) -> AgentLoopError on exhaustion",
        "allowlist: registry.get(name) is None -> unknown_tool feedback",
        "pydantic validation before execution -> invalid_arguments feedback",
        "per-tool timeout (asyncio.wait_for) -> tool_failed feedback",
        "ToolError as structured, schema-validated feedback",
        "two-stage finish: format=IncidentReport schema, no tools",
        "trace: every iteration's decisions recorded (the audit seed)",
    ]
```

The audit's output is the season's bill of materials: the limits were Season 01's contribution; the state and the plan are Season 05's; the reasoner's authority was always there, waiting for a container that could instrument it.

## 10. Practical Engineering Scenarios

**Scenario — triage the on-call queue.** Four requests arrive: (1) "rotate the staging TLS cert if it expires within 14 days"; (2) "why is checkout latency up 30% since 14:00?"; (3) "restart nginx on host-7"; (4) "summarize this incident report." Apply the determinism check: (1) closes — cron plus a script; an agent adds latency and non-determinism to a task whose value is reliability. (2) does not close — the lookup sequence is discovered from observations; agent-shaped, read-only. (3) closes *and* is a write — it is neither an application problem for an agent nor an autonomous action; it is a runbook step behind the 04-08 write gate. (4) closes — a single summarization call with `format=<schema>`; calling it an agent is the misuse the taxonomy exists to prevent. Two agents out of four requests is a healthy ratio, not a failure of ambition.

**Scenario — the framework temptation.** A teammate prototypes the checkout-latency investigation with an agent framework and presents the ten-line demo. The restatement, in this academy's terms: the framework contributed a loop, a state convention, and a prompt template — the parts you can write and *own* in an afternoon — while hiding the parts that matter: where the branch instruction is parsed, where validation happens, what the termination contract is, and where the audit hooks go. Season 05 builds the machine first; Season 07 compares frameworks against it. The demo proves the *model* can do the task; it says nothing about whether the *system* can.

**Scenario — the cost postmortem.** An agent answered a question `crong` could have answered with a cron job: 14 round-trips, growing prefill each time, 40 seconds of inference for a lookup a script does in 2. The postmortem fix is not a better prompt — it is rerunning the determinism check. The enumeration closed ("check the cron's last-run status, compare with the data freshness SLA") and nobody had written it down. Add to the review checklist: *for every agent, the check was run and the enumeration is archived with the design doc.*

## 11. Common Mistakes

1. **Calling any tool-using LLM feature an agent.** A fixed pipeline with one summarizer call is an application. The test is whether the sequence of calls depends on observations.
2. **Building an agent because the task is vague.** Vagueness in the *requirements* is a scoping failure, not an open-endedness in the *control flow*. Run the enumeration; if it closes, the requirements were never the problem.
3. **Letting the model own termination unconditionally.** A response without `tool_calls` is a *proposal* to stop; the typed final answer (the two-stage pattern) and the goal check are yours. The Season 01 loop got this right — keep it.
4. **Treating the taxonomy as a maturity ladder.** Higher on the dial is not better; it is *more authority granted*, which must be justified by the task's open-endedness and paid for in gates and audit.
5. **Forgetting that the branch set is the registry.** Every tool you register is a branch the model may take. "We just added a tool" is a control-flow change, and it belongs in review like any code change.
6. **Rebuilding Season 01's controls inside a new abstraction.** The cap, the allowlist, the validation, the bounds are *the* agent. A new framework-shaped rewrite that drops any of them is a regression, whatever its API looks like.
7. **Announcing "agent" in the architecture doc and shipping an application.** Harmless in itself — but the review, the threat model, and the audit expectations you inherit are the agent's, and you have paid their cost for none of their capability.
8. **Skipping the cost profile.** An agent's round-trip count is discovered at runtime. Without the cap and budget counters surfaced in design, the first production bill is a surprise.

## 12. Security Implications

The application/agent line is a security line, and it moves the attack surface. In an application, the model's output is *data* flowing through branches you authored; injection can mislead, but the sequence of operations is fixed. In an agent, the model's output *is* the sequence — so anything that can steer the model can steer the control flow. That is 04-06's confused deputy, restated in structural terms: the deputy is dangerous exactly because it holds the branch instruction.

The mitigations are the ones you already own, and their placement is dictated by the anatomy: the **goal and budget** are outside the model (it cannot grant itself more iterations); the **branch set** is the allowlist (injected instructions cannot invoke tools that do not exist — 01-14's rule, now seen as the envelope of the dynamic dispatch); the **action boundary** is downstream of every proposal (validation, the write gate's scope + approval, the destination allowlist — 04-05, 04-08); and the **record** is the audit chain, which attributes every model-proposed branch to a run, an iteration, and a decision. The dial from §4.3 changes the *rate* of proposals; the boundary's *guarantees* are dial-invariant. State that sentence in your next architecture review; it is the whole posture.

## 13. Performance Considerations

- **Cost is a distribution, not a number.** The application's cost is a constant; the agent's is a random variable you bound with the cap. Quote the bound and the observed mean, never the best case.
- **Every iteration re-prefills the transcript.** Iteration N's prompt includes iterations 1..N−1's calls and results (01-14 §7). The marginal cost of an iteration grows with the history — the practical argument for convergence and for tight tool results.
- **Tool schemas are paid per request.** The envelope rides along on every reasoning call. Trim the envelope per task when it grows (05-04 covers selection budgets); at the final structured-answer call, omit `tools` entirely (the two-stage pattern).
- **The dial is a cost dial.** Planning adds a structured-output call; autonomy adds re-planning calls. Each increment of authority is purchasable only in round-trips — budget it like anything else that spends inference.

## 14. Engineering Trade-offs

| Decision | Wins | Costs |
|---|---|---|
| Application where the check closes | Determinism, auditability, constant cost, testable branches | Shatters when reality presents an unenumerated branch |
| Agent where the check fails | Handles open-ended discovery; the sequence adapts to evidence | Runtime cost distribution; non-determinism; larger audit surface |
| Assistant-level authority | Minimal model authority; trivial gating | Cannot handle multi-step discovery without a human in every step |
| Planner-level authority | Inspectable step list; one approval covers many steps | Brittle when the plan and reality diverge (05-05's replanner) |
| Autonomous authority | Adapts mid-task; no human latency on reordering | Maximum steering surface; everything rests on the boundary + audit |
| Framework adoption | The loop and state conventions for free | The decisions this season teaches are made for you, invisibly |
| Hand-rolled (this season) | Every control is yours to name, test, and audit | You own the plumbing — which is the point, and the price |

## 15. Official References

All URLs accessed 2026-12-26.

1. ReAct: Synergizing Reasoning and Acting in Language Models — Yao et al., arXiv:2210.03629 — the archetypal statement of the model-owned action loop this chapter defines (used throughout the season, fully built out in 05-05): https://arxiv.org/abs/2210.03629
2. Ollama API reference — `/api/chat` request/response shapes (`tools`, `tool_calls`, `role: "tool"` + `tool_name`, `format` as JSON Schema, `options`): https://github.com/ollama/ollama/blob/main/docs/api.md (version-dependent; verified against Season 01's reading, re-confirmed 2026-12-26)
3. Season 01 lesson 01-14 — the tool loop this season builds on: `seasons/season-01/lessons/01-14-function-calling-structured-outputs-tool-use.md`
4. Season 01 season project — the productionized loop audited in §4.5: `seasons/season-01/season-project/ops-assistant/src/ops_assistant/agent.py`
5. Season 02 lesson 02-05 — tool definitions: descriptions as the model's only documentation; the annotations-untrusted Warning: `seasons/season-02/lessons/02-05-tools.md`
6. Season 04 lesson 04-05 — the defense stack (provenance marking, structured outputs, the action boundary; prompt-hardening is not a control): `seasons/season-04/lessons/04-05-prompt-injection-and-tool-poisoning.md`
7. Season 04 lesson 04-06 — the confused deputy: the model as steerable infrastructure: `seasons/season-04/lessons/04-06-ssrf-credential-exposure-confused-deputy.md`
8. Season 04 lesson 04-08 — the write gate (scope + approval), the audit chain, output caps: `seasons/season-04/lessons/04-08-audit-trails-rate-limiting-resource-management.md`
9. pydantic v2 documentation — `BaseModel`, `Field`, `model_validate`, `model_json_schema` (the typing layer of every example): https://docs.pydantic.dev/latest/

## 16. Practical Exercises

Work through `exercises/exercise-05-01.md` (repo-relative: `seasons/season-05/exercises/exercise-05-01.md`). Highlights:

- **Exercise 05-01-2 (debugging):** a teammate's "agent" that is actually an application with the termination check missing — diagnose why it runs forever on the scripted reasoner, and restore the two-stage stop.
- **Exercise 05-01-4 (design):** run the determinism check on five real tasks from your own on-call queue; produce the build/buy-neither/hybrid verdicts with the enumerated control flows attached.
- **Exercise 05-01-5 (advanced):** implement the anatomy-as-types module and a scripted-reasoner run that proves the branch instruction is the `tool_calls` entry — assert on the dispatch, not the prose.

## 17. Knowledge Review

1. **Q: State the application/agent distinction as a testable claim.**
   A: In an LLM application, the control-flow graph is authored at development time and the model's output determines only text; in an agent, the model's output — the `tool_calls` entry (or its absence) — selects the next action, so the control flow is completed at runtime inside your loop. Test: enumerate the branches; if the enumeration closes at development time, it is an application.
2. **Q: Name the five anatomy components and one owned artifact for each.**
   A: Goal (the IncidentReport schema + budget), environment (the Season 03/04 fleet servers), observation (the bounded, provenance-marked tool-result message), action (the `tool_calls` entry), feedback (the `ToolError` JSON re-entering context).
3. **Q: What did the Season 01 loop already guarantee, and what two things were missing?**
   A: It guaranteed the limits — iteration cap, allowlist, validation, per-tool timeout, structured error feedback, bounded results, a trace. It lacked (1) reasoning state beyond the message list (plan, working memory, budget counters) and (2) an explicit goal/plan layer.
4. **Q: Why is a classifier-router an application, not an agent?**
   A: The model makes a one-shot choice among branches you enumerated; the branch set is closed, no observation the model causes changes the program, and there is no loop. It is an application with a probabilistic `switch`.
5. **Q: A security reviewer asks what stops the agent from doing something harmful. Using the dial framing, what is the correct answer?**
   A: The dial changes how *often* the model proposes actions, not what happens when it does: every proposal passes the same boundary — the allowlist (branch set), pydantic validation, the write gate (scope + approval), bounding and provenance on results, and the audit chain. The boundary's guarantees are dial-invariant; the model is steerable infrastructure (04-06) and is never the control.

## 18. Chapter Examination

Take the graded quiz at `assessments/season-05/quizzes/quiz-05-01.md`. It tests: the control-flow ownership distinction and its testable form; the five anatomy components and their artifacts; the taxonomy as an authority/control dial with the Season 04 invariants; the determinism check and its cost corollary; and the Season 01 seed audit (what carried forward, what was added). Next: Chapter 05-02 — the anatomy as four code components: runtime, reasoner, executor, observer.
