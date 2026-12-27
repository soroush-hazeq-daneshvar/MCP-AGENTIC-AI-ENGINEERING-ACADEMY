# Chapter 05-03 — The Agent Loop: Observe, Reason, Act

```yaml
chapter_code: "05-03"
title: "The Agent Loop: Observe, Reason, Act"
season: "Season 05 — Agentic AI Fundamentals and Principles"
estimated_time: "5–6 hours"
prerequisites:
  - "Chapter 05-02 (the four-component anatomy: runtime, reasoner, executor, observer — this chapter instruments the runtime)"
  - "Chapter 05-01 (the model owns action selection; you own the loop and the limits)"
  - "Season 01 lesson 01-11 (context budgets — the observation contract spends them)"
  - "Season 04 lesson 04-08 (the audit chain, args digests, write-before-commit — the transcript inherits the discipline)"
runtime: "Python 3.12, httpx against the Ollama HTTP API, pydantic v2, pytest; no agent frameworks"
exercise_file: "exercises/exercise-05-03.md"
quiz_file: "assessments/season-05/quizzes/quiz-05-03.md"
doc_verification_date: "2026-12-26"
```

## 1. Chapter Introduction

The loop is the agent. Everything else — the components of 05-02, the tools of 05-04, the plans of 05-05 — exists in service of one cycle: **observe** the world into context, **reason** (let the model select the next action), **act** (execute it through the boundary), **observe the result**, repeat. Season 01 built this cycle as a `for` loop with a cap; this chapter rebuilds it as what it actually is — a **state machine** with named states, an explicit per-iteration state, four termination conditions, a written observation contract, and a transcript that makes every iteration reconstructible after the fact.

The chapter's engineering thesis is the one 04-08 applied to servers, applied agent-side: **the transcript is a first-class artifact, not a debug print.** Every iteration's inputs, outputs, and decisions are recorded — who proposed the action, what executed, what was refused, what the model saw next, what the budget said afterward. When an agent misbehaves in production, the question "what did it actually do?" has exactly one answer, and it is on disk.

By the end of this chapter you have an instrumented loop that runs offline against the scripted reasoner, terminates for four distinct and testable reasons, and produces a transcript you can assert on in CI — the substrate every later season chapter stands on.

## 2. Learning Objectives

After completing this chapter you can:

1. Model the loop as a state machine: name the states (OBSERVE, REASON, ACT, EVALUATE), the transitions, and the per-iteration state they read and write.
2. Specify the per-iteration state precisely — the context window's contents, the plan, the tool state, the budget counters — and state which component owns each field.
3. Implement the four termination conditions (goal achieved, iteration cap, failure threshold, human stop) as a `TerminationReason` enum with distinct, testable semantics.
4. State and enforce the observation contract: what the model sees after each action — the result text, bounded and provenance-marked per 04-05, never an exception, never raw internals.
5. Instrument the loop into a transcript: per-iteration records with request digests, actions, outcomes, durations, and budget snapshots — the agent-side half of 04-08's audit chain.
6. Test all of it offline with the scripted reasoner, asserting on termination reasons, transcript contents, and budget counters rather than on model behavior.

## 3. Prerequisites

- **Chapter 05-02**: the four components and their interfaces. The `Runtime` there was deliberately thin; this chapter is what it becomes.
- **Chapter 05-01**: the authority dial and the seed audit — the cap and the trace already existed in Season 01; this chapter names and generalizes them.
- **Season 01, lesson 01-11** (`seasons/season-01/lessons/01-11-tokens-tokenization-context-windows.md`): the context budget — the observation contract's bounding discipline spends it.
- **Season 04, lesson 04-08** (`seasons/season-04/lessons/04-08-audit-trails-rate-limiting-resource-management.md`): the audit-record schema (identifier, method, args digest, status, duration), the digest-over-raw-args rule, write-before-commit.
- **Environment**: Python 3.12, `pydantic` v2, `pytest`. No Ollama required — every example and test runs on the scripted reasoner.

## 4. Theory: Detailed Explanation

### 4.1 The loop as a state machine

A `for` loop with a cap is the *implementation*; the state machine is the *specification*. Name the states:

| State | What happens | Reads | Writes |
|---|---|---|---|
| **OBSERVE** | Assemble the reasoner payload: system prompt + history + tool schemas | `state.messages`, registry | — (payload is a projection, not a mutation) |
| **REASON** | One `chat()` call; the model returns a message | payload | appends the assistant message; budget counters from stats |
| **ACT** | For each proposed call: executor pipeline; observer shapes the result; append the tool message | registry, gate | appends tool result(s); budget tool-call counter; transcript record |
| **EVALUATE** | Check the four termination conditions; decide: continue or stop | budget, transcript, stop flag | `TerminationReason` (or nothing — continue) |

The per-iteration state is the machine's memory, and each field has one owner (05-02's seams):

- **Context window contents** — `state.messages`: the full ordered history, system first. Owned by the runtime; the reasoner reads a projection; nobody else writes it.
- **The plan** — `state.plan`: empty in this chapter; the structured step list 05-05 introduces. Owned by the runtime; written by the planner.
- **Tool state** — `state.tool_state`: handles, cursors, call counters — whatever a multi-call workflow needs *between* calls (02-05's stateful-tools guidance, agent-side). Owned by the executor's conventions; the runtime just carries it.
- **Budget counters** — `state.budget`: iterations used, tool calls made, prompt/output tokens summed from `prompt_eval_count`/`eval_count`, plus the consecutive-failure streak. Owned by the runtime; fed by the reasoner's stats and the executor's results.

Two properties make this a *state machine* rather than a pile of variables: every transition is total (each state handles every input — a tool error, a gate refusal, an empty `tool_calls` — without an unhandled branch), and the state is inspectable between iterations, which is exactly where the termination checks and the human stop live.

### 4.2 The iteration mechanics, step by step

One iteration, in the order your code executes it:

1. **OBSERVE.** The runtime assembles the payload. Nothing is mutated; the payload is a *projection* of the state. This is why `agent.py` snapped a copy (`list(messages)`) before each call — later appends must not leak into an in-flight request.
2. **REASON.** One `/api/chat` call. The response's stats fields update the budget. The assistant message is appended *verbatim in its history-safe form* — role, content, `tool_calls` when present, unknown keys dropped (the `_assistant_entry` discipline from the Season 01 project). The model has now spoken; nothing it said has executed.
3. **ACT.** If `tool_calls` is present, each entry goes through the executor (05-02's six steps) and the observer (mark, bound, mark-preserving). Each result is appended as `{"role": "tool", "content": <shaped>, "tool_name": <name>}` — one per call, in call order, `tool_name` byte-identical to the proposal's `name`. If no calls: the model proposed termination; ACT is skipped.
4. **EVALUATE.** The four conditions of §4.3 are checked in priority order. Continue → next iteration's OBSERVE. Stop → return with a `TerminationReason`.

The loop is *model-paced*: exactly one reasoner call per iteration, however many tool calls it proposed. Batching independent calls into one response (01-14 §13) is how the loop buys round-trips — one REASON, many ACTs.

### 4.3 Termination: four conditions, in priority order

The loop ends for exactly four reasons, and the reason is a value, not a vibe:

1. **`GOAL_ACHIEVED`** — the model proposed termination (no `tool_calls`) *and* the runtime's final-answer step succeeded. Per 05-01: the stop is a *proposal*; the runtime closes the loop with the two-stage pattern — one more `chat()` with `format=<schema>` and no `tools` — and validates the result against the schema. Only then is the goal achieved. A final answer that fails validation is not a termination; it is a failure the transcript records.
2. **`ITERATION_CAP`** — `budget.iterations_used >= max_iterations`. The bound from Season 01, unchanged. Raise (or return a failure result) with the transcript attached; a non-converging loop is a diagnosis, not a crash to mute.
3. **`FAILURE_THRESHOLD`** — the *new* condition: `consecutive_failures >= k` (default 3). A model stuck in a repair loop — re-calling a failing tool with the same wrong arguments — burns round-trips and context identically to non-convergence, but *earlier* and with a more specific diagnosis. The counter resets on any success. This is the executor's feedback path and the runtime's patience limit, working together.
4. **`HUMAN_STOP`** — an external signal checked at EVALUATE (and, for long tool executions, between them): a flag, an `asyncio.Event`, a signal handler. Cooperative cancellation, the 03-09 discipline brought inside the loop: the current tool call may finish or be cancelled per its own timeout, but no *new* iteration begins.

Priority order matters and is part of the contract: `HUMAN_STOP` wins over everything (a human override must never be argued with by a budget check); then `GOAL_ACHIEVED` (success is success, even on the last iteration); then `FAILURE_THRESHOLD` (a specific diagnosis beats a generic one); then `ITERATION_CAP`.

### 4.4 The observation contract

What the model sees after each action is a *contract*, because everything the model will ever know about the environment arrives through it:

> After each action, the model sees exactly one tool message per executed call: `{"role": "tool", "content": "[tool:<name> id=<n>] <bounded body>", "tool_name": "<name>"}` — bounded to the observer's budget with an explicit truncation marker, provenance-marked, and *nothing else*: no raw exceptions, no stack traces, no executor internals, no unbounded payloads.

Each clause closes an attack or failure path. **Bounded**: a tool result cannot flood the context (04-05's channel discipline, 04-08's output cap). **Marked**: every span in the context carries its origin, so the transcript — and any downstream filter — can tell a log line from an instruction. **Nothing else**: an exception leaked as content is both an information disclosure (paths, internals) and a misattribution (your bug wearing the tool's name — the inverse of 01-14's protocol-error rule). **One per call, `tool_name` exact**: the chat template attributes results to proposals; a mismatch breaks the model's bookkeeping (01-14 §7).

### 4.5 The transcript as a first-class artifact

04-08 built the server-side audit chain: identifier, verified identity, method, *args digest*, status, duration — append-only, tamper-evident, written before the effect. The agent-side transcript inherits the schema and the reasoning:

| Field (per iteration) | Inherited from | Why |
|---|---|---|
| `run_id`, `iteration` | the unique identifier | the join key across transcript, logs, audit |
| `request_digest` | the args digest (04-08 §4.2) | SHA-256 of the canonicalized reasoner payload — proves *what the model was shown* without retaining it all |
| `actions` | method + args digest per call | each proposal: name, digested arguments, outcome code, duration |
| `observation_sizes` | the output cap | what the model actually saw, in bytes |
| `termination_check` | the status | the condition evaluated and its result |
| `budget_after` | the resource record | iterations, calls, tokens — after this iteration |
| `prev_hash` | the hash chain (04-08 §4.3) | tamper-evidence for the agent's own record |

Two digest decisions, stated once: the **request** is digested because it is large and repeats (the history grows; hashing the canonical payload detects tampering and correlates without a second copy of the transcript inside the transcript). The **arguments** are digested for the same reason 04-08 gave — they are attacker-influenced and often sensitive — with an explicit `debug=True` escape hatch that records raw values *locally only*, because debugging a prompt sometimes needs the payload and the transcript is not the audit store.

Write-before-commit applies too: the record is appended *before* the next iteration's REASON call, so a crash between iterations still leaves the last decision on disk.

## 5. Fundamental Concepts

| Concept | Definition |
|---|---|
| Loop state machine | OBSERVE → REASON → ACT → EVALUATE; total transitions; inspectable between iterations |
| Per-iteration state | messages (context), plan, tool_state, budget — one owner per field |
| `GOAL_ACHIEVED` | Stop proposal + successful schema-validated final answer — not the model's word |
| `ITERATION_CAP` | The Season 01 bound, unchanged; abort with the transcript attached |
| `FAILURE_THRESHOLD` | k consecutive tool failures abort with a specific diagnosis |
| `HUMAN_STOP` | Cooperative cancellation checked at EVALUATE; overrides everything |
| Observation contract | One tool message per call: bounded, provenance-marked, nothing else |
| History-safe assistant entry | role + content + tool_calls only; unknown response keys dropped |
| Transcript | The agent-side audit artifact: digests, actions, outcomes, durations, budget |
| Request digest | SHA-256 of the canonicalized payload — what the model was shown, provably |
| Model-paced iteration | One REASON per iteration; batched calls buy round-trips |

## 6. Technical Architecture

```
                        ┌─────────────────────────────────────────────┐
 HUMAN ──stop flag────► │                  RUNTIME                    │
 (cooperative,          │  AgentState: messages · plan · tool_state   │
  checked at            │              · budget · transcript          │
  EVALUATE)             └──────┬──────────────────────────────┬───────┘
                               │ OBSERVE (project payload)    │ EVALUATE
                               ▼                              ▼
                        ┌─────────────┐   termination?   ┌──────────────┐
                        │  REASONER   │                  │ GOAL_ACHIEVED│
                        │ chat() 1x/  │                  │ ITERATION_CAP│
                        │ iteration   │                  │ FAIL_THRESHOLD
                        └──────┬──────┘                  │ HUMAN_STOP   │
                               │ message.tool_calls      └──────────────┘
                               ▼ (proposals)
                        ┌─────────────┐   ExecutionResult
                        │  EXECUTOR   │ ────────────────► ┌──────────────┐
                        └─────────────┘                   │   OBSERVER   │
                                │ tool calls              │ mark · bound │
                                ▼ (after the gate)        └──────┬───────┘
                        THE FLEET                                │ shaped text
                                                                 ▼
                                     messages.append({role:"tool", ...}) ──┐
                                     transcript.append(record) ────────────┤ next
                                                                           ▼ iteration
```

Every arrow that enters `messages` passes through the observer; every arrow that reaches the fleet passes through the executor; every decision lands in the transcript. The loop has no side doors.

## 7. Internal Execution Details

**How the failure streak drives EVALUATE.** The executor returns `error_code` on every result. The runtime keeps `consecutive_failures`: incremented on any `ok=False`, reset on any `ok=True`. Note what *counts* as failure: everything the executor refused or that failed — including `gate_refused`. A model that keeps re-proposing a write without approval is precisely the pattern the threshold exists to catch; three refusals and the loop stops with `FAILURE_THRESHOLD`, transcript showing three refusals in a row. The streak is also the difference between "the loop ran 8 iterations" and "the loop ran 8 iterations because the model kept mis-typing a hostname" — the diagnosis the cap alone cannot give you.

**How the final answer closes the loop.** On a stop proposal, the runtime issues the two-stage finish (01-14 §4.5): one more `chat()` with `format=<FinalReport schema>` and **no `tools`** — omitting tools both prevents further action and stops paying the schema tokens — then validates with pydantic. Success → `GOAL_ACHIEVED`, the typed answer returned. Failure → the validation error is recorded in the transcript, and the runtime treats it as a failed iteration (streak incremented) rather than a termination: the model gets the error as feedback and may converge on a retry. Only the cap or the threshold ends a persistently failing finish.

**How the request digest is computed.** Canonicalize the payload (`json.dumps(..., sort_keys=True, separators=(",", ":"))`), SHA-256, keep the first 16 hex chars for readability. The digest is over the *projection the reasoner saw* — system prompt, history, schemas, options — which is what "what did the model see" means operationally. Two iterations with identical digests are identical prompts, a surprisingly effective regression signal when a tool result changed underneath you.

**Why EVALUATE runs after ACT, not before REASON.** A stop flag that arrives mid-ACT takes effect at the next EVALUATE — after the proposed actions completed and were recorded. Halting *between* proposal and record would create the exact artifact 04-08 forbids: an effect without a record. The only pre-emption is the per-tool timeout, which converts a stall into a recorded `tool_failed`.

**What the transcript costs.** One SHA-256 per iteration over a payload of a few KB, one append per action, one budget snapshot per iteration — microseconds, against inference calls measured in seconds. The transcript is written in-memory during the run and flushed (optionally hash-chained) at termination; 04-08's forwarder pattern applies when the record must outlive the process.

## 8. Diagrams

**One instrumented iteration, end to end:**

```
 iteration n begins (budget.iterations_used = n-1)
   │
   ├─ OBSERVE   payload = {model, messages[..], tools, options{temperature:0}}
   │            transcript: request_digest = sha256(canonical(payload))[:16]
   │
   ├─ REASON    response = chat(payload)
   │            budget.prompt_tokens += prompt_eval_count
   │            budget.output_tokens  += eval_count
   │            messages.append(assistant_entry(message))
   │
   ├─ ACT       for each call in message.tool_calls:
   │               result = executor.execute(name, args)         # 6-step pipeline
   │               shaped  = observer.shape(name, ++call_id, result)
   │               messages.append({role:"tool", content:shaped, tool_name:name})
   │               transcript.append({tool, args_digest, ok, error_code, ms})
   │               streak = streak+1 if not ok else 0
   │
   └─ EVALUATE  stop_requested?            → HUMAN_STOP
                streak >= k?               → FAILURE_THRESHOLD
                no tool_calls and final
                answer validates?          → GOAL_ACHIEVED
                iterations_used == cap?    → ITERATION_CAP
                else                       → iteration n+1
```

**The transcript of a three-iteration diagnosis (abridged):**

```
 run_id=ag_7f3a  model=llama3.2  cap=8
 it  req_digest     actions                                   obs   budget_after
 --  ------------   ---------------------------------------   ----  ------------
 1   9f2c11a4b7d8   service_status(nginx)        -> ok          62   it=1 tc=1
 2   4a8d90e2c1f5   host_metrics(host-7,cpu)     -> ok          41   it=2 tc=2
                    host_metrics(host-7,memory)  -> ok          44
 3   c77b0e91a2d4   parse_log_file(/var/log/app.log) -> tool_failed 0  it=3 tc=3
 4   c77b0e91a2d4   parse_log_file(...)          -> tool_failed  0   it=4 tc=4
 5   c77b0e91a2d4   parse_log_file(...)          -> tool_failed  0   it=5 tc=5
 --  EVALUATE it=5: streak 3 >= 3 → FAILURE_THRESHOLD
 (it 3–5 share a digest: identical prompts — the model resubmitted the same call)
```

The last line is the point of digests: the diagnosis is *visible in the record* — three identical requests, three failures, stop.

## 9. Code Examples

### 9.1 Example 1 — the state: termination reasons, budget with the streak, transcript record

```python
"""state.py — the loop's memory, fully typed."""
from __future__ import annotations

import hashlib
import json
import time
from enum import Enum
from typing import Any

from pydantic import BaseModel, Field


class TerminationReason(str, Enum):
    GOAL_ACHIEVED = "goal_achieved"
    ITERATION_CAP = "iteration_cap"
    FAILURE_THRESHOLD = "failure_threshold"
    HUMAN_STOP = "human_stop"


class Budget(BaseModel):
    max_iterations: int = Field(default=8, ge=1)
    failure_threshold: int = Field(default=3, ge=1)
    iterations_used: int = 0
    tool_calls_made: int = 0
    consecutive_failures: int = 0
    prompt_tokens: int = 0
    output_tokens: int = 0

    @property
    def cap_hit(self) -> bool:
        return self.iterations_used >= self.max_iterations

    @property
    def streak_hit(self) -> bool:
        return self.consecutive_failures >= self.failure_threshold


class TranscriptRecord(BaseModel):
    """One iteration, in 04-08's schema, agent-side."""
    run_id: str
    iteration: int
    request_digest: str                 # what the model was shown — provably
    actions: list[dict[str, Any]] = Field(default_factory=list)
    observation_bytes: int = 0
    budget_after: dict[str, int] = Field(default_factory=dict)
    duration_ms: float = 0.0
    prev_hash: str = "GENESIS"

    def canonical(self) -> str:
        return json.dumps(self.model_dump(), sort_keys=True,
                          separators=(",", ":"))

    @property
    def hash(self) -> str:
        return hashlib.sha256(self.canonical().encode()).hexdigest()[:16]


def canonical_digest(value: Any) -> str:
    """04-08's digest discipline: tamper-evidence + correlation, no payload."""
    canonical = json.dumps(value, sort_keys=True, separators=(",", ":"),
                           default=str)
    return hashlib.sha256(canonical.encode()).hexdigest()[:16]
```

### 9.2 Example 2 — the instrumented loop

```python
"""loop.py — the state machine, instrumented. Offline by construction."""
from __future__ import annotations

import json
import time
from typing import Any, Callable

from pydantic import BaseModel, ValidationError

from executor import Executor
from observer import Observer
from reasoner import Reasoner
from state import AgentState, Budget, TerminationReason, TranscriptRecord, \
    canonical_digest


class FinalReport(BaseModel):
    """The typed goal — the schema the two-stage finish validates against."""
    summary: str = Field(min_length=1)
    root_cause: str
    affected_host: str | None = None
    confidence: str = Field(default="low", pattern="^(low|medium|high)$")


def assistant_entry(message: dict[str, Any]) -> dict[str, Any]:
    """History-safe form: defined fields only (the Season 01 discipline)."""
    entry: dict[str, Any] = {
        "role": message.get("role", "assistant"),
        "content": message.get("content") or "",
    }
    if message.get("tool_calls"):
        entry["tool_calls"] = message["tool_calls"]
    return entry


class AgentLoop:
    def __init__(self, reasoner: Reasoner, executor: Executor,
                 observer: Observer, model: str = "llama3.2",
                 system_prompt: str = "You are an ops agent. Ground every "
                 "claim in tool results.", debug_raw_args: bool = False) -> None:
        self._reasoner = reasoner
        self._executor = executor
        self._observer = observer
        self._model = model
        self._system_prompt = system_prompt
        self._debug_raw = debug_raw_args      # local debugging only — never persist

    def run(self, user_message: str, *, budget: Budget | None = None,
            stop_requested: Callable[[], bool] | None = None
            ) -> tuple[FinalReport | None, TerminationReason,
                       list[TranscriptRecord]]:
        run_id = f"ag_{canonical_digest([user_message, time.time_ns()])[:8]}"
        state = AgentState(
            messages=[{"role": "system", "content": self._system_prompt},
                      {"role": "user", "content": user_message}],
            budget=budget or Budget())
        transcript: list[TranscriptRecord] = []
        prev_hash = "GENESIS"
        call_id = 0

        while True:
            started = time.monotonic()
            # ---- OBSERVE: project the payload; mutate nothing ----------------
            payload: dict[str, Any] = {
                "model": self._model,
                "messages": list(state.messages),          # snapshot: no leaks
                "tools": self._executor.schemas(),
                "stream": False,
                "options": {"temperature": 0},
            }
            request_digest = canonical_digest(payload)

            # ---- REASON: one call per iteration -------------------------------
            response = self._reasoner.chat(payload)
            state.budget.prompt_tokens += response.get("prompt_eval_count", 0)
            state.budget.output_tokens += response.get("eval_count", 0)
            message = response.get("message") or {}
            state.messages.append(assistant_entry(message))
            record = TranscriptRecord(
                run_id=run_id, iteration=state.budget.iterations_used + 1,
                request_digest=request_digest, prev_hash=prev_hash)

            # ---- ACT: proposals through the boundary --------------------------
            calls = message.get("tool_calls") or []
            for call in calls:
                function = call.get("function") or {}
                name = function.get("name") or ""
                raw = function.get("arguments")
                if isinstance(raw, str):
                    try:
                        raw = json.loads(raw)
                    except json.JSONDecodeError:
                        raw = {}
                raw = raw if isinstance(raw, dict) else {}
                call_id += 1
                result = self._executor.execute_sync(name, raw)
                shaped = self._observer.shape(name, call_id, result)
                state.messages.append(
                    {"role": "tool", "content": shaped, "tool_name": name})
                state.budget.tool_calls_made += 1
                state.budget.consecutive_failures = (
                    state.budget.consecutive_failures + 1
                    if not result.ok else 0)
                record.actions.append({
                    "tool": name,
                    "args_digest": canonical_digest(raw),
                    **({"args": raw} if self._debug_raw else {}),
                    "ok": result.ok,
                    "error_code": result.error_code,
                })
                record.observation_bytes += len(shaped)

            # ---- EVALUATE: four conditions, priority order --------------------
            state.budget.iterations_used += 1
            record.budget_after = state.budget.model_dump()
            record.duration_ms = (time.monotonic() - started) * 1000
            transcript.append(record)
            prev_hash = record.hash

            if stop_requested is not None and stop_requested():
                return None, TerminationReason.HUMAN_STOP, transcript
            if state.budget.streak_hit:
                return None, TerminationReason.FAILURE_THRESHOLD, transcript
            if not calls:
                final = self._finish(state)
                if final is not None:
                    return final, TerminationReason.GOAL_ACHIEVED, transcript
                # failed finish: feedback, not termination — keep looping
                state.budget.consecutive_failures += 1
                if state.budget.streak_hit:
                    return None, TerminationReason.FAILURE_THRESHOLD, transcript
            if state.budget.cap_hit:
                return None, TerminationReason.ITERATION_CAP, transcript

    def _finish(self, state: AgentState) -> FinalReport | None:
        """Two-stage finish: format=<schema>, no tools, validated — or None."""
        response = self._reasoner.chat({
            "model": self._model,
            "messages": list(state.messages),
            "format": FinalReport.model_json_schema(),
            "stream": False,
            "options": {"temperature": 0},
        })
        state.budget.prompt_tokens += response.get("prompt_eval_count", 0)
        state.budget.output_tokens += response.get("eval_count", 0)
        content = (response.get("message") or {}).get("content") or ""
        try:
            return FinalReport.model_validate_json(content)
        except ValidationError:
            state.messages.append({
                "role": "user",
                "content": "Your final answer did not match the required "
                           "schema. Produce it again, as JSON only.",
            })
            return None
```

### 9.3 Example 3 — the offline suite: assertions on the controls

```python
"""test_loop.py — deterministic: the scripted reasoner drives, the
transcript proves. No Ollama, no model behavior under test."""
from __future__ import annotations

from typing import Any

import pytest

from loop import AgentLoop, FinalReport, TerminationReason
from observer import Observer
from reasoner import ScriptedReasoner
from state import Budget


def tool_call(name: str, args: dict[str, Any]) -> dict[str, Any]:
    return {"message": {"role": "assistant", "content": "",
                        "tool_calls": [{"function": {"name": name,
                                                     "arguments": args}}]},
            "done": True, "prompt_eval_count": 100, "eval_count": 20}


def final(content: str) -> dict[str, Any]:
    return {"message": {"role": "assistant", "content": content},
            "done": True, "prompt_eval_count": 100, "eval_count": 30}


def test_goal_achieved_two_stage_and_transcript() -> None:
    script = [
        tool_call("service_status", {"service": "nginx"}),
        final("nginx is active; no incident."),
        final('{"summary": "nginx healthy", "root_cause": "none", '
              '"confidence": "high"}'),
    ]
    reasoner = ScriptedReasoner(script)
    loop = AgentLoop(reasoner, make_executor(), Observer(max_chars=256))
    answer, reason, transcript = loop.run("Is nginx healthy?")

    assert reason is TerminationReason.GOAL_ACHIEVED
    assert isinstance(answer, FinalReport) and answer.summary == "nginx healthy"
    assert len(transcript) == 1                      # one action iteration
    assert transcript[0].actions[0]["tool"] == "service_status"
    # stage 2 must NOT carry tools: no further action, no schema tokens
    finish_payload = reasoner.requests[-1]
    assert "tools" not in finish_payload and "format" in finish_payload


def test_failure_threshold_stops_the_repair_loop() -> None:
    failing = {"message": {"role": "assistant", "content": "",
                           "tool_calls": [{"function": {
                               "name": "parse_log_file",
                               "arguments": {"path": "/var/log/app.log"}}]}},
               "done": True, "prompt_eval_count": 100, "eval_count": 15}
    reasoner = ScriptedReasoner([failing] * 5)
    loop = AgentLoop(reasoner, make_executor(ok=False), Observer(max_chars=256),
                     )
    state, reason, transcript = loop.run(
        "read the app log", budget=Budget(max_iterations=8, failure_threshold=3))

    assert reason is TerminationReason.FAILURE_THRESHOLD
    assert len(transcript) == 3                      # stopped early, cap unused
    digests = {r.request_digest for r in transcript}
    assert len(digests) == 1                         # identical prompts — visible
    assert state.budget.consecutive_failures == 3


def test_human_stop_overrides_everything() -> None:
    script = [tool_call("service_status", {"service": "nginx"})] * 10
    reasoner = ScriptedReasoner(script)
    flags = iter([False, True])
    loop = AgentLoop(reasoner, make_executor(), Observer(max_chars=256))
    _, reason, transcript = loop.run(
        "keep checking", stop_requested=lambda: next(flags))
    assert reason is TerminationReason.HUMAN_STOP
    assert len(transcript) == 2


def test_observation_contract_holds_for_a_flooded_result() -> None:
    huge = "x" * 50_000
    script = [tool_call("host_metrics", {"host": "host-7", "metric": "cpu"}),
              final("done"), final('{"summary": "ok", "root_cause": "none", '
                                   '"confidence": "low"}')]
    reasoner = ScriptedReasoner(script)
    loop = AgentLoop(reasoner, make_executor(payload=huge), Observer(max_chars=64))
    _, reason, transcript = loop.run("cpu on host-7?")

    tool_msg = next(m for m in _last_messages(reasoner)
                    if m.get("role") == "tool")
    assert tool_msg["content"].startswith("[tool:host_metrics id=1] ")
    assert len(tool_msg["content"]) < 200            # bounded, mark preserved
    assert "truncated" in tool_msg["content"]
    assert transcript[0].observation_bytes < 200


def _last_messages(reasoner: ScriptedReasoner) -> list[dict[str, Any]]:
    return reasoner.requests[-1]["messages"]
```

*(Supporting `make_executor` builds an `Executor` with stub `ToolSpec`s — success, failure, or a fixed payload — exactly as in 05-02's Example 2.)*

## 10. Practical Engineering Scenarios

**Scenario — the 2 a.m. page: "the agent did something."** Not a failure — an *action* with a side effect nobody expected. The on-call opens the transcript: run id, five iterations, each with its request digest, the actions with argument digests, the gate refusals, the termination reason. Because the record was written before the next iteration, even a crashed run left its last decision. The postmortem question — "what did the model see when it decided that?" — is answered by replaying the payload whose digest is in the record. This is 04-08's promise, kept on the agent side.

**Scenario — the flaky agent that is not flaky.** An agent succeeds in staging, fails in production. The transcripts differ in one field: `request_digest`. Diffing the canonical payloads shows the production system prompt carries an extra paragraph injected by a deployment template — the model was reasoning over different instructions. Without digests this is folklore ("works on my machine"); with them it is a bisectable diff.

**Scenario — tuning the failure threshold.** Set k=1 and agents abort on the first transient tool error — too brittle, every blip ends the run. Set k=8 and a stuck repair loop burns eight round-trips before someone notices. The transcript makes the choice empirical: histogram the streak lengths at termination across a week of runs, pick k above the legitimate-retry shoulder and below the pathological plateau. The limit is a policy knob with data behind it, not a guess.

## 11. Common Mistakes

1. **Mutating the history during OBSERVE.** The payload is a projection; `list(state.messages)` snapshots it. Appending while the request is in flight corrupts the next iteration's history (the `agent.py` bug class, named in its own comment).
2. **Treating "no tool_calls" as done.** It is a proposal. The two-stage finish — `format=<schema>`, no `tools`, validated — is what makes `GOAL_ACHIEVED` true. Skipping it ships prose where a typed report belongs and lets the model end the loop unvalidated.
3. **A failed final answer terminates the loop.** It is feedback: record it, increment the streak, let the model retry. Only the threshold or the cap should end a persistently failing finish.
4. **Leaking exceptions into observations.** A stack trace in `content` is an information disclosure wearing a tool's name. Exceptions are executor results (`tool_failed`), bounded and marked like everything else.
5. **Raw arguments in the persisted transcript.** Attacker-influenced, often sensitive — 04-08's digest rule applies. `debug_raw_args` stays local and never reaches storage.
6. **Checking the stop flag only between runs.** A human stop checked once per *run* is not cancellation. Check at EVALUATE, every iteration.
7. **Counting failures from the reasoner's perspective.** A model "success" that executed nothing (it answered from hallucination) is not a success the streak should reset — reset on executor `ok=True` only, which is what the loop does.
8. **Transcript as stderr prints.** 04-08's lesson, again: a record nobody can query is a diary, not an audit. Typed records, in order, hash-chained, flushable.

## 12. Security Implications

The loop is where steering becomes *sequence*, so the loop is where the record must live. The transcript inherits 04-08 wholesale: digests instead of raw arguments (tamper-evidence and correlation without replicating payloads into every copy of the trail), append-only ordering, hash chaining with the previous record's hash, and write-before-commit (the record lands before the next inference call, closing the crash window on unaudited decisions). The observation contract is the channel defense: bounding denies injection payloads their flood; provenance marks keep every span attributable; "nothing else" denies exceptions and internals the context. The failure threshold is itself a security control: a model being repeatedly refused at the write gate is either broken or *being steered*, and `FAILURE_THRESHOLD` converts both into a stopped, recorded run instead of an unbounded retry budget for the attacker. And `HUMAN_STOP` outranks every automatic condition by design — the doctrine of 04-05 and 04-08, stated as a branch order: the human decision is the one thing the loop never argues with.

## 13. Performance Considerations

- **One REASON per iteration is the cost unit.** Budget in reasoner calls, not tool calls; a batched response (several `tool_calls` in one message) is the cheap iteration. The `budget.tool_calls_made` vs `iterations_used` ratio is your batching health metric.
- **Prefill grows with every appended observation.** The bounded observation is the multiplier controller: at a 2 KB cap, iteration 8's prefill carries at most ~14 KB of observations — at an unbounded tool, ~100 KB and a different order of latency.
- **Digests are microseconds; inference is seconds.** Never skip instrumentation to save the hash — it is five orders of magnitude below the call it records.
- **The finish call is a full prefill too.** The two-stage finish re-sends the whole history; omitting `tools` saves the schema tokens on it (01-11's accounting, applied at the last spend).

## 14. Engineering Trade-offs

| Decision | Wins | Costs |
|---|---|---|
| State machine with named states | Total transitions; inspectable between iterations; testable termination | More structure than a `for` loop — justified the first time you debug production |
| Four termination conditions | Specific diagnoses; human override; bounded failure spend | One more knob (k) to tune — make it empirical from transcripts |
| Two-stage finish on every stop proposal | Typed, validated answers; the stop is earned | One extra reasoner call per run; occasionally a retry (recorded) |
| Digests over raw payloads | Tamper-evidence; correlation; no payload replication | Debugging needs the raw — hence the local-only escape hatch |
| In-memory transcript, flushed at end | Zero I/O on the hot path | A crashed process without a flush loses the tail — persist per-iteration when the run is long or untrusted |
| Hash-chained transcript | Tamper detection for the agent's own record | Chain maintenance on every append — negligible here, principled everywhere |

## 15. Official References

All URLs accessed 2026-12-26.

1. ReAct: Synergizing Reasoning and Acting in Language Models — Yao et al., arXiv:2210.03629 — the observe/reason/act cycle this chapter instruments; its traces are the transcript's conceptual ancestor: https://arxiv.org/abs/2210.03629
2. Ollama API reference — `/api/chat` response stats (`prompt_eval_count`, `eval_count`, `eval_duration`) feeding the budget counters; `format` on the finish call: https://github.com/ollama/ollama/blob/main/docs/api.md (version-dependent)
3. Python 3.12 documentation — `time.monotonic` (durations that cannot go backward), `enum.Enum` (termination reasons): https://docs.python.org/3/library/time.html#time.monotonic
4. Season 04 lesson 04-08 — the audit-record schema, args digests, hash chains, write-before-commit (the transcript's source discipline): `seasons/season-04/lessons/04-08-audit-trails-rate-limiting-resource-management.md`
5. Season 04 lesson 04-05 — provenance marking and bounding (the observation contract's channel defenses): `seasons/season-04/lessons/04-05-prompt-injection-and-tool-poisoning.md`
6. Season 03 lesson 03-09 — timeouts, retries, cancellation (the cooperative-cancellation discipline `HUMAN_STOP` implements): `seasons/season-03/lessons/03-09-errors-timeouts-retries-cancellation.md`
7. Season 01 lessons 01-14 and 01-11 — the two-stage pattern and the context-budget accounting the loop spends: `seasons/season-01/lessons/01-14-function-calling-structured-outputs-tool-use.md`, `seasons/season-01/lessons/01-11-tokens-tokenization-context-windows.md`
8. Season 01 season project — `agent.py`'s snapshot-before-call, history-safe assistant entries, and trace: `seasons/season-01/season-project/ops-assistant/src/ops_assistant/agent.py`
9. pydantic v2 documentation — `model_validate_json`, `model_json_schema`, `Field` constraints: https://docs.pydantic.dev/latest/

## 16. Practical Exercises

Work through `exercises/exercise-05-03.md` (repo-relative: `seasons/season-05/exercises/exercise-05-03.md`). Highlights:

- **Exercise 05-03-2 (debugging):** a loop whose EVALUATE checks the cap before appending the iteration's record — crashed runs lose their last decision; find it, fix it, and prove write-before-commit with a test.
- **Exercise 05-03-4 (design):** design the transcript's retention and flush policy for a long-running agent (per-iteration flush? compress? what leaves the host?) — 04-08's pipeline questions, agent-side.
- **Exercise 05-03-5 (advanced):** the full instrumented loop with all four termination conditions exercised by scripts, plus a digest-diff test that catches a system-prompt drift between two runs.

## 17. Knowledge Review

1. **Q: Name the four termination conditions in priority order, and say why the order matters.**
   A: `HUMAN_STOP` (a human override outranks every automatic check), `GOAL_ACHIEVED` (success is success, even at the cap), `FAILURE_THRESHOLD` (the specific diagnosis beats the generic one), `ITERATION_CAP` (the bound of last resort). The order is the contract: a cap hit on the same iteration as a valid finish must report success, and a stop flag must never be argued with by a budget.
2. **Q: What exactly does the model see after a tool call, per the observation contract?**
   A: Exactly one tool message per executed call — `{"role": "tool", "content": "[tool:<name> id=<n>] <bounded body>", "tool_name": "<name>"}` — bounded with an explicit truncation marker, provenance-marked, and nothing else: no exceptions, no internals, no unbounded payloads.
3. **Q: Why is "no tool_calls" a proposal rather than a termination?**
   A: Because the goal is yours, not the model's: the two-stage finish (one `chat()` with `format=<schema>` and no `tools`) produces the typed answer, and only a schema-valid result makes `GOAL_ACHIEVED` true. A failed validation is feedback and the loop continues.
4. **Q: What does the request digest in the transcript prove, and why digest instead of storing the payload?**
   A: It proves what the model was shown — canonicalized and hashed, two identical digests mean identical prompts. Digests give tamper-evidence and correlation without replicating large, sensitive payloads into every copy of the trail (04-08's args-digest rule, applied to the request).
5. **Q: The model re-calls the same failing tool four times. What does the loop do, and what does the transcript show?**
   A: The executor returns `tool_failed` each time; the streak reaches k=3; EVALUATE returns `FAILURE_THRESHOLD` and the loop stops before the cap. The transcript shows three iterations sharing one request digest — identical prompts — with three `tool_failed` actions: the repair loop is visible in the record.

## 18. Chapter Examination

Take the graded quiz at `assessments/season-05/quizzes/quiz-05-03.md`. It tests: the state machine and per-iteration state ownership; the four termination conditions and their priority; the observation contract clause by clause; the transcript schema and its inheritance from 04-08; and the offline test discipline (assertions on controls, not model behavior). Next: Chapter 05-04 — how the model chooses tools, how tasks decompose, and how the allowlist bounds both.
