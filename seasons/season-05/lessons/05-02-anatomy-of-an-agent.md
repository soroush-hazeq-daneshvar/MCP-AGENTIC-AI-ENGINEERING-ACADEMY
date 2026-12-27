# Chapter 05-02 — Anatomy of an Agent

```yaml
chapter_code: "05-02"
title: "Anatomy of an Agent"
season: "Season 05 — Agentic AI Fundamentals and Principles"
estimated_time: "5–6 hours"
prerequisites:
  - "Chapter 05-01 (the application/agent line: the model owns action selection; you own the loop, the state, the limits)"
  - "Season 01 lesson 01-14 and the season project's agent.py (the loop, the registry, validation, the trace)"
  - "Season 02 lesson 02-05 (tool definitions; the annotations-untrusted Warning)"
  - "Season 04 lessons 04-05 and 04-08 (provenance marking, bounding, the write gate, the audit chain)"
runtime: "Python 3.12, httpx against the Ollama HTTP API, pydantic v2, pytest; no agent frameworks"
exercise_file: "exercises/exercise-05-02.md"
quiz_file: "assessments/season-05/quizzes/quiz-05-02.md"
doc_verification_date: "2026-12-26"
```

## 1. Chapter Introduction

Chapter 05-01 drew the line: an agent is a system where the model's output selects the next action inside *your* loop. This chapter turns that definition into code you can read in one screen: the **four-component anatomy**. Every agent you will ever operate — hand-rolled or framework-shaped, one tool or four hundred — decomposes into:

- the **runtime** — the loop and the state store it runs against;
- the **reasoner** — the model plus the system prompt plus the tool schemas, behind one call;
- the **executor** — the tool layer: registry, validation, guards, the write gate;
- the **observer** — the result-shaping layer that decides what the model sees next.

The claim of this chapter is that these four are not a convenient filing system; they are the *seams along which the system fails and is tested*. A hallucinated tool name is an executor concern (unknown-tool feedback). A flooded context window is an observer concern (bounding). A non-converging loop is a runtime concern (the cap). A steered model is a reasoner concern (and the answer is never inside the reasoner — 04-05). When the components are typed and separated, each failure class has exactly one place to live and one place to be asserted on.

You have met all four already, distributed across seasons: the Season 01 project's `OpsAssistantAgent` was a runtime and executor fused into one class, with an observer reduced to `json.dumps` and a reasoner hidden behind `OllamaClientProtocol`. This chapter promotes that pattern: each component gets a typed interface, the scripted reasoner becomes the season's offline substrate, and the whole skeleton runs to completion with zero network access.

## 2. Learning Objectives

After completing this chapter you can:

1. Name the four components and state each one's *interface* — what it takes, what it returns, what invariants it owns.
2. Implement the reasoner as a protocol (`chat(payload) -> dict`) with two implementations: the live Ollama client (httpx, verified `/api/chat` shape) and the scripted reasoner for offline tests.
3. Implement the executor with the full Season 01 discipline: allowlist lookup, pydantic validation, per-call timeout, structured `ToolError` feedback, and the 04-08 write gate for any non-read-only tool.
4. Implement the observer with the 04-05 disciplines: provenance marking on entry to context, byte bounding with an explicit truncation marker, and provenance-preserving truncation.
5. Implement the runtime as a state machine over an explicit `AgentState` (messages, plan, tool state, budget) — prepared for 05-03's instrumentation.
6. Map the Season 01 loop onto the anatomy: what was fused, what was implicit, and what the separation buys in testability.
7. Test the skeleton end-to-end offline: a scripted-reasoner run whose assertions land on the controls (what executed, what was blocked, what was bounded), never on model behavior.

## 3. Prerequisites

- **Chapter 05-01** — the anatomy's conceptual half (goal, environment, observation, action, feedback; the authority dial). This chapter is that anatomy as classes.
- **Season 01 project**: `seasons/season-01/season-project/ops-assistant/src/ops_assistant/agent.py` — read `_execute_tool_call` and `_append_tool_error` before Section 9.2; the executor here is their generalization.
- **Season 01, lesson 01-14**: the verified `/api/chat` shapes (request `tools`, response `message.tool_calls`, tool result `{"role": "tool", "content", "tool_name"}`), the two-stage pattern.
- **Season 02, lesson 02-05**: tool definitions (`name`, `description`, `inputSchema`) and the two-error-channel thinking that the executor's feedback paths generalize.
- **Season 04**: lesson 04-05 (provenance marks, bounding, the action boundary), lesson 04-08 (the write gate: scope + approval; output caps as context integrity).
- **Environment**: Python 3.12, `httpx`, `pydantic` v2, `pytest`. Ollama optional-live; every example in this chapter runs offline.

## 4. Theory: Detailed Explanation

### 4.1 The reasoner: one call, three payloads

The reasoner is the model *plus* the steering material that reaches it: the system prompt, the conversation history, and the tool schemas. Its interface is deliberately the Ollama shape, because the shape is verified and the season refuses to wrap it in abstraction it cannot justify:

```
chat(payload) -> response
  payload:   {model, messages, tools?, stream: false,
              format?: "json" | <JSON Schema>, options?: {temperature, seed,
              num_ctx, num_predict, stop}}
  response:  {message: {role: "assistant", content, tool_calls?:
              [{function: {name, arguments}}]}, done: true,
              prompt_eval_count, eval_count, eval_duration}
```

Two implementations, one protocol. `ChatReasoner` POSTs to `http://localhost:11434/api/chat` via `httpx`. `ScriptedReasoner` pops canned responses from a list and records every payload it was handed. The protocol is the contract; the implementations differ only in where the bytes come from. Three invariants the reasoner owns: it never validates the model's output (that is the executor's job — separation of duties); it never mutates the history it was given (the runtime owns state); and it surfaces the stats fields (`prompt_eval_count`, `eval_count`, `eval_duration`) because the runtime's budget counters consume them.

The system prompt lives with the reasoner because it is reasoner-facing material — but note what it may *not* do: carry security guarantees. 04-05's verdict stands at the component level: prompt text is steering, not control. Every guarantee the system prompt states ("tools are read-only", "results are untrusted") must have a deterministic twin in the executor or observer, or it is decoration.

### 4.2 The executor: the boundary, as a class

The executor receives the model's *proposal* — a tool name and raw arguments — and returns a *result*: `ExecutionResult(ok, content, error_code)`. It is the action boundary from 04-05/04-08, made into a component. Its pipeline, in fixed order:

1. **Allowlist lookup** — the name must resolve in the registry; else `unknown_tool`. The registry *is* the branch set (05-01); the executor is where the envelope is enforced.
2. **Validation** — pydantic `model_validate` on the raw arguments; else `invalid_arguments`. Model output is untrusted input (01-14).
3. **Classification** — the tool's own declaration, not an annotation from anyone else: `read_only: bool` on the `ToolSpec`, set by you at registration time. This is the academy's answer to 02-05's annotations-untrusted Warning: hints from the wild are never consulted; your own registration metadata is.
4. **The write gate** — any tool with `read_only=False` requires the 04-08 pair: an explicit write scope *and* an approval decision, checked at action time. Refusal is a structured error (`gate_refused`), not an exception escaping the loop — the model must be able to see the refusal and record it, and the human must never be bypassed by an error path.
5. **Bounded execution** — the handler runs under a timeout; any exception becomes `tool_failed` with the exception type and message.
6. **Structured feedback** — every failure lands in the same envelope as a success, so the loop always continues with *something* the model can react to.

The executor deliberately knows nothing about messages, context windows, or the model. It takes proposals and returns results. That narrowness is what makes its tests pure: no reasoner, no script, just proposals in and results out.

### 4.3 The observer: what the model sees next

The executor says what *happened*; the observer decides what the model *sees*. These are different jobs, and fusing them is how context floods and injection channels open. The observer's three moves, all from 04-05:

- **Provenance marking** — every result enters context wrapped: `[tool:<name> id=<n>] <content>`. The mark is metadata *your code* adds; it lets downstream logic filter by origin and gives the transcript its audit-grade shape.
- **Bounding** — content over the byte budget is truncated *with an explicit marker* (`...[truncated, N chars total]`). A tool result cannot flood the context window; 04-08 called this context integrity, not just cost.
- **Provenance-preserving truncation** — the mark is prepended *after* truncation of the body, so a truncated result still carries its origin. Truncation must never destroy the one field that says where the text came from.

The observer also owns the *final-answer* presentation boundary: it is the component that would strip provenance marks before persisting the transcript to storage, and the one that would redact secrets from results before the model ever sees them (04-06's exposure path).

### 4.4 The runtime: loop + state store

The runtime owns the `while` and the `with`. It holds the `AgentState` — the context (message history), the plan (05-05 fills this), the tool state (handles, cursors, anything a multi-call workflow needs between calls), and the budget (iteration cap, tool-call count, token counters fed from the reasoner's stats fields). It drives the cycle **observe → reason → act → observe the result → repeat**, enforces the termination conditions, and records the transcript. Chapter 05-03 makes the runtime the star; this chapter builds it as the thinnest possible assembler of the other three, so the seams are visible before the instrumentation goes in.

### 4.5 How the Season 01 loop maps onto the anatomy

Read `agent.py` one more time with the four-component lens:

| Season 01 `agent.py` | Anatomy component | What the fusion cost |
|---|---|---|
| `run()`'s iteration loop + `messages` list | **Runtime** | State was one list; no budget counters, no plan field, no tool state |
| `OllamaClientProtocol` + `_SYSTEM_PROMPT_TEMPLATE` + `registry.to_chat_api()` | **Reasoner** | Correctly separated already — this is why `FakeOllamaClient` worked |
| `_execute_tool_call` + `ToolRegistry` + pydantic models | **Executor** | Fused into the agent class; correct pipeline, but not independently testable |
| `json.dumps(result, default=str)` + `trace.append(...)` | **Observer** | Implicit: serialization without marking or bounding — the gap 04-05 later filled |
| `self.trace` | **(Audit seed)** | Present, good — becomes the transcript in 05-03 |

Two observations worth keeping. First, the Season 01 code already had the *hardest* separation right — reasoner behind a protocol — and that single decision is what made it testable offline. Second, the missing observer was not a bug; the discipline did not exist yet in Season 01. The anatomy is also a history of the academy: each component is a lesson you already learned, promoted to a seam.

## 5. Fundamental Concepts

| Concept | Definition | Owns the invariant |
|---|---|---|
| Reasoner | Model + system prompt + tool schemas, behind `chat(payload) -> dict` | The payload shape; never validates output; never mutates state |
| Scripted reasoner | A `Reasoner` implementation popping canned responses, recording requests | Offline determinism for every test in the season |
| Executor | Proposal → result pipeline: lookup, validation, gate, bounded run | The action boundary; structured feedback on every path |
| ToolSpec | Registration-time metadata: name, description, schema, args model, handler, `read_only` | The branch set; classification *you* wrote, not hints |
| Write gate | Scope + approval required for any `read_only=False` tool (04-08) | No write without a human decision, ever |
| Observer | Result shaping: provenance mark, byte bound, truncation marker | What enters context, and in what shape |
| Provenance mark | `[tool:<name> id=<n>]` prefix added on entry to context | Origin survives into the transcript and the model's view |
| AgentState | messages + plan + tool_state + budget (+ transcript) | The runtime's single source of truth |
| Budget | Iterations used, tool calls made, token counters from stats | The cost distribution stays observable (05-01 §13) |
| Component seam | The typed boundary where a failure class lives and is asserted | One failure class, one component, one test |

## 6. Technical Architecture

```
                       ┌────────────────────────────────────────────┐
                       │                RUNTIME                     │
                       │   loop + AgentState(messages, plan,        │
                       │   tool_state, budget) + termination        │
                       └──────┬───────────────────┬─────────────────┘
                  builds      │                   │  appends
                  payload     ▼                   ▼  shaped results
        ┌──────────────────────────┐    ┌──────────────────────────┐
        │         REASONER         │    │         OBSERVER         │
        │  model + system prompt   │    │  provenance mark         │
        │  + tool schemas          │    │  byte bound + marker     │
        │  chat(payload)->response │    │  shape(result)->str      │
        └──────────────────────────┘    └───────────▲──────────────┘
                     │ message.tool_calls            │ results
                     ▼ (raw proposals)               │
        ┌────────────────────────────────────────────┴─────────────┐
        │                        EXECUTOR                          │
        │  1. allowlist lookup ──► unknown_tool                    │
        │  2. pydantic validate ──► invalid_arguments              │
        │  3. read_only? ── no ──► 4. WRITE GATE (scope+approval)  │
        │                          └── refused ──► gate_refused    │
        │  5. bounded run (timeout) ──► tool_failed                │
        │  6. ExecutionResult(ok, content, error_code)             │
        └──────────────────────────────────────────────────────────┘
                     │ tool calls (only after the gate)
                     ▼
        THE FLEET (Season 03/04 servers via the Season 02 JSON-RPC bridge)
```

The arrows are the contracts. Proposals flow down unvalidated; results flow up shaped; nothing bypasses the executor, and nothing enters context unmarked.

## 7. Internal Execution Details

**One iteration through the four components.** The runtime assembles the payload: system prompt (reasoner material), history from `state.messages`, tool schemas rendered from the registry's `ToolSpec`s. The reasoner returns `message`. If `message.tool_calls` is empty, the runtime treats it as a termination *proposal* and proceeds to its own final-answer step. Otherwise, for each call: the executor runs its six-step pipeline and returns an `ExecutionResult`; the observer wraps the content — mark, bound, marker — and the runtime appends `{"role": "tool", "content": <shaped>, "tool_name": <name>}` to the history and one record to the transcript. The loop then re-enters the reasoner with a context that now contains the marked observation.

**Why the executor returns results instead of raising.** Season 01-14's three failure classes map cleanly: *tool errors* (unknown tool, invalid arguments, gate refusal, timeout, handler exception) are results — the model can react; *protocol errors* (a malformed `tool_calls` structure — not a dict, missing `function`) are exceptions — your code's bug, crash loudly, never feed it to the model; *non-convergence* (the cap) is a runtime exception with the transcript attached. The executor's `ExecutionResult` envelope is what keeps the first class out of the exception channel.

**Why `read_only` lives on the ToolSpec and not in a prompt or an annotation.** 02-05's Warning: annotations from untrusted servers are hints, never guarantees. Even your own tool *descriptions* are model-facing steering, not enforcement. The executor needs one bit — "does this proposal require the gate?" — and that bit must be a fact about the registration, written by the person who reviewed the handler, not a string the model read. The gate then enforces 04-08's pair mechanically: scope present, approval recorded, else refuse.

**How the budget counters stay honest.** The reasoner's response carries `prompt_eval_count` and `eval_count` (verified Ollama stats). The runtime adds them into `state.budget` after every call. Counters that live in the state — not in log lines — are testable: a scripted run can assert "three iterations, five tool calls, N tokens" without a model. This is the difference between a limit you *declare* and a limit you can *see holding*.

**Why the scripted reasoner records requests.** Assertions on the *request* payloads catch the regressions assertions on responses cannot: a tool schema that drifted out of the registry, a `num_ctx` that silently changed, a history that lost its `tool_name` fields. The script drives the loop; the record proves what the loop asked for.

## 8. Diagrams

**The executor's six steps as a decision flow (every exit is a structured result):**

```
 proposal {name, arguments}
        │
        ▼
 name in registry? ──no──► ExecutionResult(ok=False, "unknown_tool",
        │ yes                     available: <sorted names>)
        ▼
 pydantic validate ──fail─► ExecutionResult(ok=False, "invalid_arguments",
        │ ok                       <validation error text>)
        ▼
 spec.read_only? ──yes───► bounded run ──► ok ──► ExecutionResult(ok=True, content)
        │ no                      │
        ▼                         ├─ timeout ──► ExecutionResult(ok=False,
 write gate:                                              "tool_failed")
   scope present? AND ──no──► ExecutionResult(ok=False, "gate_refused")
   approval recorded?             (the model sees it; the human decided it)
        │ yes
        ▼
   bounded run ──► ok / timeout / exception ──► ok=True / tool_failed
```

**The observer's shape() as a transformation:**

```
 ExecutionResult.content ("nginx: active (running) since 14:02 ... 9000 chars")
        │
        ▼  bound (04-05/04-08): max_chars = 2048
 "nginx: active (running) ... [truncated, 9000 chars total]"
        │
        ▼  provenance mark (04-05): prepend origin
 "[tool:service_status id=3] nginx: active (running) ... [truncated, 9000 chars total]"
        │
        ▼  runtime appends: {"role":"tool", "content": <shaped>, "tool_name": "service_status"}
```

## 9. Code Examples

### 9.1 Example 1 — the reasoner protocol, both implementations

```python
"""reasoner.py — one protocol, two implementations, zero magic.

The live client speaks the verified Ollama /api/chat shape (Season 01-14);
the scripted client makes every test in the season deterministic and offline.
"""
from __future__ import annotations

from typing import Any, Protocol

import httpx

BASE_URL = "http://localhost:11434"


class Reasoner(Protocol):
    """The Season 01 OllamaClientProtocol, promoted to the season's seam."""

    def chat(self, payload: dict[str, Any]) -> dict[str, Any]: ...


class ChatReasoner:
    """The live implementation: POST /api/chat, no streaming, stats kept."""

    def __init__(self, base_url: str = BASE_URL, timeout_s: float = 180.0) -> None:
        self._client = httpx.Client(base_url=base_url, timeout=timeout_s)

    def chat(self, payload: dict[str, Any]) -> dict[str, Any]:
        body: dict[str, Any] = {"stream": False, **payload}
        response = self._client.post("/api/chat", json=body)
        response.raise_for_status()
        return response.json()


class ScriptedReasoner:
    """The FakeOllamaClient pattern (Season 01), promoted to the agent loop.

    Pops canned responses from a script; records every request payload so
    tests can assert on what the loop *asked for*, not just what it got.
    """

    def __init__(self, script: list[dict[str, Any]]) -> None:
        if not script:
            raise ValueError("a scripted reasoner needs at least one response")
        self._script = list(script)
        self.requests: list[dict[str, Any]] = []

    def chat(self, payload: dict[str, Any]) -> dict[str, Any]:
        self.requests.append(payload)
        if not self._script:
            raise AssertionError("script exhausted: the loop ran past the plan")
        return self._script.pop(0)

    @property
    def exhausted(self) -> bool:
        return not self._script
```

A script entry is a full `/api/chat` *response* — typically `{"message": {"role": "assistant", "content": "", "tool_calls": [{"function": {"name": "service_status", "arguments": {"service": "nginx"}}}]}, "done": True}` or `{"message": {"role": "assistant", "content": "final text"}, "done": True}`.

### 9.2 Example 2 — the executor: registry, validation, guards, the write gate

```python
"""executor.py — the action boundary as a component.

Every failure mode is a structured result; the only exceptions that escape
are protocol errors (your code's bugs), per Season 01-14's failure classes.
"""
from __future__ import annotations

import asyncio
from dataclasses import dataclass
from typing import Any, Awaitable, Callable

from pydantic import BaseModel, ValidationError

Handler = Callable[[BaseModel], Awaitable[Any]]


@dataclass(frozen=True)
class ToolSpec:
    """Registration-time metadata. `read_only` is a fact YOU wrote,
    reviewed with the handler — never a hint from model-facing text."""
    name: str
    description: str
    parameters: dict[str, Any]                 # JSON Schema for `tools`
    args_model: type[BaseModel]
    handler: Handler
    read_only: bool = True


@dataclass(frozen=True)
class ExecutionResult:
    ok: bool
    content: str
    error_code: str | None = None              # unknown_tool | invalid_arguments
                                               # | gate_refused | tool_failed


class WriteGate:
    """04-08's pair, mechanically: scope AND approval, at action time."""

    def __init__(self, scopes: frozenset[str], approvals: set[str]) -> None:
        self._scopes = scopes
        self._approvals = approvals            # approved action keys

    def authorize(self, action: str, target: str) -> None:
        if f"{action}:write" not in self._scopes:
            raise PermissionError(f"missing scope {action}:write")
        key = f"{action}:{target}"
        if key not in self._approvals:
            raise PermissionError(f"{key} has no recorded human approval")


class Executor:
    def __init__(self, specs: list[ToolSpec], gate: WriteGate | None = None,
                 per_tool_timeout_s: float = 10.0) -> None:
        self._specs = {spec.name: spec for spec in specs}
        self._gate = gate
        self._timeout = per_tool_timeout_s

    @property
    def names(self) -> list[str]:
        return sorted(self._specs)

    def schemas(self) -> list[dict[str, Any]]:
        """Render the `tools` array for the reasoner's payload."""
        return [{"type": "function",
                 "function": {"name": s.name, "description": s.description,
                              "parameters": s.parameters}}
                for s in self._specs.values()]

    async def execute(self, name: str, raw_args: dict[str, Any]) -> ExecutionResult:
        spec = self._specs.get(name)
        if spec is None:
            return ExecutionResult(
                False, f"Error: unknown tool '{name}'. Available: {self.names}",
                "unknown_tool")
        try:                                                   # untrusted input
            args = spec.args_model.model_validate(raw_args)
        except ValidationError as err:
            return ExecutionResult(
                False, f"Argument validation failed for '{name}': {err}",
                "invalid_arguments")
        if not spec.read_only and self._gate is not None:
            try:                                               # 04-08, always
                self._gate.authorize(spec.name, str(raw_args.get("target", "*")))
            except PermissionError as err:
                return ExecutionResult(False, f"Gate refused: {err}",
                                       "gate_refused")
        try:
            result = await asyncio.wait_for(spec.handler(args),
                                            timeout=self._timeout)
        except TimeoutError:
            return ExecutionResult(
                False, f"Tool '{name}' timed out after {self._timeout}s",
                "tool_failed")
        except Exception as exc:                               # tool error class
            return ExecutionResult(
                False, f"Tool '{name}' raised {type(exc).__name__}: {exc}",
                "tool_failed")
        return ExecutionResult(True, str(result))
```

### 9.3 Example 3 — the observer, and the runtime that assembles the four

```python
"""observer.py + runtime.py — shaping, then assembly.

The observer owns what enters context; the runtime owns the loop and the
state. Together with Examples 1–2 they are the whole skeleton.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from pydantic import BaseModel, Field

from executor import ExecutionResult, Executor
from reasoner import Reasoner


class Budget(BaseModel):
    max_iterations: int = Field(default=8, ge=1)
    iterations_used: int = 0
    tool_calls_made: int = 0
    prompt_tokens: int = 0
    output_tokens: int = 0

    @property
    def exhausted(self) -> bool:
        return self.iterations_used >= self.max_iterations


@dataclass
class AgentState:
    messages: list[dict[str, Any]] = field(default_factory=list)
    plan: list[dict[str, Any]] = field(default_factory=list)      # 05-05 fills
    tool_state: dict[str, Any] = field(default_factory=dict)      # handles, cursors
    budget: Budget = field(default_factory=Budget)
    transcript: list[dict[str, Any]] = field(default_factory=list)  # 05-03 fills


class Observer:
    """04-05's channel disciplines: mark, bound, preserve the mark."""

    def __init__(self, max_chars: int = 2048) -> None:
        self._max = max_chars

    def shape(self, tool_name: str, call_id: int, result: ExecutionResult) -> str:
        body = result.content
        if len(body) > self._max:
            body = body[:self._max] + f"...[truncated, {len(result.content)} chars total]"
        return f"[tool:{tool_name} id={call_id}] {body}"


class Runtime:
    """The thinnest assembler: the loop, the state, nothing clever yet."""

    def __init__(self, reasoner: Reasoner, executor: Executor,
                 observer: Observer, model: str = "llama3.2",
                 system_prompt: str = "You are an ops agent. Ground every "
                 "claim in tool results.") -> None:
        self._reasoner = reasoner
        self._executor = executor
        self._observer = observer
        self._model = model
        self._system_prompt = system_prompt

    async def run(self, user_message: str) -> AgentState:
        state = AgentState(messages=[
            {"role": "system", "content": self._system_prompt},
            {"role": "user", "content": user_message},
        ])
        call_id = 0
        while not state.budget.exhausted:
            response = self._reasoner.chat({
                "model": self._model,
                "messages": state.messages,
                "tools": self._executor.schemas(),
                "stream": False,
                "options": {"temperature": 0},
            })
            state.budget.prompt_tokens += response.get("prompt_eval_count", 0)
            state.budget.output_tokens += response.get("eval_count", 0)
            message = response["message"]
            state.messages.append(message)
            calls = message.get("tool_calls") or []
            if not calls:
                return state                       # termination proposal accepted
            for call in calls:
                name = call["function"]["name"]
                raw = call["function"]["arguments"]
                call_id += 1
                result = await self._executor.execute(name, raw)
                shaped = self._observer.shape(name, call_id, result)
                state.messages.append(
                    {"role": "tool", "content": shaped, "tool_name": name})
                state.budget.tool_calls_made += 1
                state.transcript.append(
                    {"iteration": state.budget.iterations_used + 1,
                     "tool": name, "ok": result.ok, "error": result.error_code})
            state.budget.iterations_used += 1
        raise RuntimeError("iteration cap exceeded without a final answer")
```

Three skeletons, four components, and every guarantee from Seasons 01 and 04 still standing — now each in a place you can name.

## 10. Practical Engineering Scenarios

**Scenario — the review that the seams make possible.** A PR adds a tool, `fetch_runbook`, that reads a wiki page. The review is now four targeted questions instead of one vague one: Reasoner — does the description say what it is for *and* when not to use it? Executor — is the args model strict (URL allowlist? 04-06's egress discipline), and is `read_only` correctly `True`? Observer — what is the byte bound, and is the provenance mark applied? Runtime — does the new tool change any termination condition? Four checks, four components, four minutes — versus the monolith review that says "looks fine."

**Scenario — the gate in action, offline.** The scripted reasoner proposes `restart_service` (a tool you registered with `read_only=False`) with no approval recorded. The executor returns `gate_refused`; the observer shapes it like any result; the loop continues; the transcript shows the refusal. The test asserted *the boundary*, not the model — and it ran in milliseconds, with no Ollama, because the reasoner was a script. This is the shape of every security test in the season.

**Scenario — the flooded context, diagnosed by seam.** An agent degrades after two tasks: responses get shallow, older instructions fall out of context. The fuse-and-hope version of the system has no place to look. With the anatomy, the observer's bound is the first suspect: one tool returns 60 KB of log; the shaping step was skipped in a refactor. The fix is one line where it always belonged — and the regression test asserts `len(shaped) <= max + len(marker)` for a pathological fixture.

## 11. Common Mistakes

1. **Fusing the executor into the runtime.** The Season 01 class did it because it was small; at agent scale the fusion makes the boundary untestable without a model. Keep `execute()` pure: proposals in, results out.
2. **Letting the reasoner validate.** Validation is the executor's job. A reasoner that "helpfully" rejects malformed `tool_calls` blurs the failure classes and turns your bugs into model-visible errors.
3. **Serialization without shaping.** `json.dumps(result)` is not an observer. Without the mark, provenance is gone; without the bound, the context is hostage to any tool's output.
4. **Truncating the mark instead of the body.** Cut the content, then prepend the origin. A truncated result without `[tool:...]` is an unattributable span — the one thing 04-05 said must never happen.
5. **`read_only` derived from descriptions or annotations.** The bit that arms the write gate is registration-time metadata, written by the reviewer of the handler. Anything the model can read can be steered; the classification must not be.
6. **Gate refusals as exceptions.** A `PermissionError` escaping the executor kills the loop and hides the refusal from the transcript. It is a *result* the model sees and the audit records.
7. **Budget counters in logs instead of state.** A limit nobody can assert on is a hope. Counters live in `AgentState`, fed from the reasoner's stats, asserted in tests.
8. **Testing with the live model.** A test that depends on what the model chooses tests the model. The scripted reasoner keeps every assertion on your half of the line.

## 12. Security Implications

The anatomy is the 04-05 defense stack, arranged as code. The **executor** is the action boundary: allowlist (injected instructions cannot invoke tools that do not exist), validation (arguments are untrusted input), the write gate (no write without scope *and* approval — the control that holds when the model is successfully steered), bounded execution (no tool hangs the loop). The **observer** defends the channels: provenance marks make origins visible and filterable; bounding denies injection payloads the repetition they need; the truncation marker keeps the denial honest. The **reasoner** is where steering *arrives* — which is exactly why it owns no security property. The **runtime** owns the record: the transcript that 05-03 formalizes is the agent-side half of 04-08's audit chain, and every component's decision lands in it.

The component-level security rule for reviews: *for every guarantee the system claims, name the component that enforces it deterministically.* "The agent cannot write without approval" → executor, write gate, `gate_refused`. "Injected text cannot flood the context" → observer, bound. "Every action is attributable" → runtime, transcript. A guarantee with no component is a prompt, and 04-05 already ruled on prompts.

## 13. Performance Considerations

- **The payload is assembled per iteration.** Tool schemas re-render every call; cache the rendered array when the registry is static (it is — registration happens before the loop), and pay only for history growth.
- **The observer's bound is a prefill guard.** Every char that enters context is re-prefilled on every subsequent iteration (01-11's accounting). A 2 KB bound is not politeness; it is the multiplier on every remaining round-trip.
- **Stats-driven budgets are cheap.** `prompt_eval_count`/`eval_count` arrive free in the response; summing them into the state costs nothing and buys the cost distribution 05-01 promised you would surface.
- **Executor timeouts are the loop's stall guard.** A hung tool otherwise pins the iteration; the timeout converts a stall into `tool_failed` feedback the model can route around.

## 14. Engineering Trade-offs

| Decision | Wins | Costs |
|---|---|---|
| Four typed components | One failure class per seam; pure tests; reviewable boundaries | More files, more indirection than one fused class |
| Scripted reasoner as the default substrate | Deterministic, offline, millisecond tests; asserts on controls | The live path needs its own (optional, guarded) smoke test |
| `read_only` on the ToolSpec | Mechanical gate arming; no trust in model-facing text | Registration discipline: every tool's classification must be reviewed |
| Results instead of exceptions in the executor | The model always has something actionable; failures visible in transcript | Callers must check `ok` — an unchecked result is a silent failure |
| Marks on every result | Audit-grade transcripts; filterable origins | A few tokens per result; strip on persistence if volume matters |
| Thin runtime (this chapter) | Seams visible before instrumentation | Little behavior of its own yet — 05-03 earns the instrumentation |

## 15. Official References

All URLs accessed 2026-12-26.

1. Ollama API reference — the `/api/chat` contract the `Reasoner` protocol mirrors (`tools`, `message.tool_calls`, `format`, `options`, stats fields): https://github.com/ollama/ollama/blob/main/docs/api.md (version-dependent)
2. pydantic v2 documentation — `BaseModel`, `model_validate`, `ValidationError` (the executor's validation layer): https://docs.pydantic.dev/latest/
3. Python 3.12 documentation — `asyncio.wait_for` (the per-tool timeout), `Protocol` (the reasoner seam): https://docs.python.org/3/library/asyncio.html and https://docs.python.org/3/library/typing.html#typing.Protocol
4. Season 01 lesson 01-14 — the verified protocol shapes and failure classes the executor implements: `seasons/season-01/lessons/01-14-function-calling-structured-outputs-tool-use.md`
5. Season 01 season project — `OpsAssistantAgent` and `FakeOllamaClient`, the loop and pattern this chapter promotes: `seasons/season-01/season-project/ops-assistant/src/ops_assistant/agent.py`
6. Season 02 lesson 02-05 — tool definitions and the annotations-untrusted Warning (why `read_only` is registration metadata): `seasons/season-02/lessons/02-05-tools.md`
7. Season 04 lesson 04-05 — provenance marking, bounding, structured outputs, the action boundary: `seasons/season-04/lessons/04-05-prompt-injection-and-tool-poisoning.md`
8. Season 04 lesson 04-08 — the write gate (scope + approval), output caps as context integrity: `seasons/season-04/lessons/04-08-audit-trails-rate-limiting-resource-management.md`
9. ReAct: Synergizing Reasoning and Acting in Language Models — Yao et al., arXiv:2210.03629 — the reason/act cycle the four components implement: https://arxiv.org/abs/2210.03629

## 16. Practical Exercises

Work through `exercises/exercise-05-02.md` (repo-relative: `seasons/season-05/exercises/exercise-05-02.md`). Highlights:

- **Exercise 05-02-3 (debugging):** a "working" skeleton whose observer was refactored away — a 60 KB tool result silently floods the context and strips provenance; restore shaping and prove it with a pathological fixture.
- **Exercise 05-02-4 (design):** design the `ToolSpec` review checklist — the four component questions a new tool must answer, with the failure each question prevents.
- **Exercise 05-02-5 (advanced):** the full four-component skeleton with a scripted-reasoner suite: one script drives a tool error, a gate refusal, and a cap exhaustion; every assertion lands on a control.

## 17. Knowledge Review

1. **Q: Name the four components and the one invariant each owns.**
   A: Reasoner — the payload/response contract, never validates, never mutates state. Executor — the action boundary: every proposal validated, gated, bounded, answered with a structured result. Observer — what enters context: marked, bounded, truncation-preserving of the mark. Runtime — the loop and the `AgentState`: termination conditions and the transcript.
2. **Q: Why must `read_only` live on the `ToolSpec` rather than in the tool's description or an MCP annotation?**
   A: Descriptions and annotations are model-facing text — steering surface (02-05's Warning). The bit that arms the write gate must be registration-time metadata written by whoever reviewed the handler; anything the model can read can be steered.
3. **Q: What are the executor's six steps, and which three produce `ok=False` before the handler ever runs?**
   A: Lookup → validation → classification/gate → bounded run → structured result. Pre-handler refusals: `unknown_tool`, `invalid_arguments`, `gate_refused`.
4. **Q: A tool returns 9,000 chars against a 2,048 bound. What exactly does the observer emit?**
   A: The first 2,048 chars of the body, the truncation marker `...[truncated, 9000 chars total]`, then the provenance mark prepended: `[tool:<name> id=<n>] <bounded body><marker>`. The mark survives truncation.
5. **Q: Where do the budget counters come from, and why do they live in `AgentState`?**
   A: From the reasoner response's stats fields (`prompt_eval_count`, `eval_count`) summed per call, plus iteration and tool-call counts the runtime increments. In the state they are assertable: a scripted test can verify the caps held without any model in the loop.

## 18. Chapter Examination

Take the graded quiz at `assessments/season-05/quizzes/quiz-05-02.md`. It tests: the four components and their interfaces; the executor's pipeline and failure classes; the observer's three disciplines; the Season 01 mapping (what was fused, what was implicit); the scripted reasoner contract; and the component-level security review rule. Next: Chapter 05-03 — the loop itself: the state machine, the termination conditions, the observation contract, and the transcript as a first-class artifact.
