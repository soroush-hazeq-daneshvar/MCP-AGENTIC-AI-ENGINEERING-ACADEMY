# Chapter 05-06 — Reflection and Self-Correction

```yaml
chapter_code: "05-06"
title: "Reflection and Self-Correction"
season: "Season 05 — Agentic AI Fundamentals and Principles"
estimated_time: "5–6 hours"
prerequisites:
  - "Season 05 chapter 05-02 (the four-component anatomy: reasoner, state, tools, limits)"
  - "Season 05 chapter 05-05 (planning: ReAct and Plan-and-Execute — a plan is what gets repaired)"
  - "Season 01 lesson 01-14 (the tool loop: validate → structured error → the model corrects)"
  - "Season 01 lesson 01-11 (token accounting — reflection memory costs context)"
  - "Season 04 lesson 04-08 (the audit chain — every repair attempt is recorded)"
exercise_file: "exercises/exercise-05-06.md"
quiz_file: "assessments/season-05/quizzes/quiz-05-06.md"
papers:
  - "Reflexion: Language Agents with Verbal Reinforcement Learning — arxiv 2303.11366 (Shinn et al.)"
  - "ReAct: Synergizing Reasoning and Acting in Language Models — arxiv 2210.03629 (Yao et al.)"
```

## 1. Chapter Introduction

An agent fails in three ways, and they are not symmetric. A tool call arrives with a wrong argument. A plan step fails outright. Or the entire approach is wrong and every individual step "succeeds" while the goal recedes. Infrastructure engineers already know this ladder: the first is a retry with corrected input, the second is a replan of the remaining steps, the third is the postmortem that changes the approach. This chapter builds that ladder into the agent loop — deliberately, with caps, convergence signals, and honest limits.

The pattern's research name is **Reflexion** (Shinn et al., arxiv 2303.11366): the agent improves by *verbal self-feedback* stored in context and carried into the next attempt — no gradient updates, no fine-tuning. The "learning" is text: a bounded note that says what failed, why, and what to do differently. That is powerful and cheap, and it is also the chapter's trap, because text that says "I verified the result" verifies nothing.

Which states the thesis this chapter defends: **self-correction is repair, not verification.** The model cannot check its own facts — the same statistical machinery that produced the error evaluates the correction. What actually checks things is external: the tool's argument validation, the JSON Schema, the test, the gate. Reflection's honest job is to make the *next attempt* better shaped so the external checks pass sooner. By the end you can implement the three-level repair loop around the Season 01 invalid-arguments pattern, bound it so it cannot oscillate forever, and say in a design review exactly what reflection does and does not buy you.

## 2. Learning Objectives

After completing this chapter you can:

1. Define the three levels of self-correction — tool-argument repair, plan-step repair, strategy repair — and map each to the infrastructure practice it mirrors (input retry, replan, postmortem).
2. Explain Reflexion as *verbal* reinforcement: self-feedback stored in context for the next attempt, contrasted with gradient-based learning — and why that distinction matters for cost and for safety.
3. Implement the three-level repair loop around the 01-14 pattern (validate → structured error → the model corrects), with failure classification driving the level.
4. State the convergence criteria — bounded reflection passes, a max-reflection cap, a failure-signature stall detector — and explain when reflection helps versus when it oscillates.
5. Articulate the honest limits: self-correction as repair, never verification; the external checks (schemas, validation, tests, gates) are the things that actually verify.
6. Wire Reflexion's memory correctly: the reflection note enters the next attempt's context, provenance-marked, length-bounded, and budgeted (01-11).

## 3. Prerequisites

- Chapter 05-02 (the four-component anatomy) and 05-05 (planning — the plan object this chapter repairs).
- Season 01 lesson 01-14 (the tool loop; the invalid-arguments feedback path; the iteration cap).
- Season 01 lesson 01-11 (context accounting — a reflection note is tokens like everything else).
- Season 04 lesson 04-08 (the audit chain — repairs are recorded, not silent).
- Python 3.12, pydantic v2, pytest. No frameworks; the scripted reasoner (below) keeps every test offline and deterministic.

## 4. Theory: Detailed Explanation

### 4.1 The three levels of self-correction

Level the failure before choosing the response. The levels differ in *scope of the redo*, and confusing them is the most common design error — treating every failure as a retry, or every failure as a reason to start over.

**Level 1 — tool-argument repair.** The tool call itself was malformed: a missing required field, an out-of-range integer, an invalid enum value. The 01-14 loop already handles this: pydantic validation runs *before* execution; on failure a structured `ToolError` (`{"code": "invalid_arguments", ...}`) goes back as the tool result; the model reads the error and corrects the arguments on the next round. This is the loop's self-healing property — and it only works because the *external* check (the schema) found the fault and the *error message* is specific. Nothing about the plan changed; nothing about the strategy changed. One call is redone.

**Level 2 — plan-step repair.** A step failed for reasons no argument tweak fixes: the file was not there, the service does not exist, the scan returned nothing. The remaining steps of the plan are now suspect, because they were conditioned on this step's output. The correct repair is to *replan the remaining steps* — keep the goal, keep the completed steps' results, ask the model for a new plan from the current state. This is 05-05's planning pattern run again over a truncated prefix. Infrastructure mirror: a deploy step failed mid-runbook; you do not rerun the whole runbook — you replan from the failed step with the state you now have.

**Level 3 — strategy repair.** The whole approach is wrong: the plan keeps succeeding step-by-step while making no progress on the goal, or the same class of failure keeps recurring across replans. The repair is a **reflection pass** in the Reflexion sense: produce a verbal diagnosis of what went wrong and why the approach failed, store it in context, and restart with a *different* strategy. Infrastructure mirror: the postmortem. You do not replan the same runbook a fourth time; you write down why the approach was wrong and start from a different one.

### 4.2 Reflexion: verbal self-feedback, not gradient updates

The Reflexion paper's contribution is precise: an agent can improve across *attempts* using linguistic feedback stored in an episodic memory buffer, with no parameter updates. The paper's shape has three parts: an **actor** (the agent that acts and produces a trajectory), an **evaluator** (something that scores the trajectory — in the paper often a test or an environment signal; in our fleet, the tool results and external checks), and a **self-reflection model** that turns the failed trajectory plus the evaluator's signal into *verbal* feedback for the next attempt.

Two properties matter for how we build:

- **The feedback is text in context.** The next attempt starts with the reflection note prepended to its memory. That is the entire learning mechanism. It costs tokens (01-11), it is visible in the transcript, and it is *model-generated content* — which makes it untrusted input by the Season 04 doctrine, however well-intentioned its origin.
- **The evaluator is external.** Reflexion's gains come from an external signal (the unit tests passed or failed; the environment succeeded or not). When there is no external signal, the "reflection" is the model grading its own homework — and the paper does not claim otherwise. Our evaluator set is exactly the academy's external-check set: argument validation, tool execution results, schema-validated outputs, the gate. This is the honest boundary of the technique, and Section 4.4 states it as policy.

### 4.3 Convergence: when reflection helps and when it oscillates

Reflection is not free and not always helpful. Three mechanisms keep it convergent:

**Bounded reflection passes.** A strategy repair costs at least two round trips (one to reflect, one to replan) plus a growing context. The policy bounds them: `max_reflection_passes` (default 1) per run. After the cap, the loop stops trying to self-improve and escalates — to the human gate of 05-07, with the transcript attached. Escalation is not failure; it is the designed exit.

**A max-repair cap per level.** Argument repairs are cheap but not free; `max_argument_repairs` (default 2) and `max_plan_repairs` (default 1) bound each level independently. A model that cannot fix an argument in two tries will not fix it in twenty — it will fill the context with attempts.

**A convergence signal.** The stall detector: hash a *failure signature* — `(level, tool_name, error_class)` — and count repeats. The same signature appearing twice means the loop is oscillating (the pathology: A → B → A → B …, each "repair" undoing the last). On the second identical signature, stop: no third attempt at that level; escalate with the signature chain in the audit record. Deterministic, cheap, and it converts "the agent spun for an hour" into "the agent stopped after two and told someone."

When does reflection *help*? When the failure has structure the model can verbalize and the next attempt can act on: the wrong tool was chosen; a precondition was skipped; the metric queried was the wrong one. When does it *oscillate*? When the failure is environmental and unchanged (the host is still down), or when the reflection itself is wrong — which no amount of reflection detects, because there is no external check on the note.

### 4.4 The honest limits: repair, not verification

State it as a design rule, because design reviews will test it: **the reflection loop repairs attempts; it never verifies results.** The model cannot check its own facts. A reflection note that says "confirmed the disk was full" is a claim about the world with no mechanism behind it; the *tool result* that said "disk 97% used" is the evidence, and it entered context through a channel we control. Three consequences:

- **Every fact in the final answer must trace to a tool result.** The 01-14 system-prompt rule ("never invent logs, statuses, metrics") is the policy expression; the transcript is the evidence trail; the audit chain (04-08) makes both tamper-evident.
- **The checks that verify are external and deterministic**: pydantic argument validation, the tool's own execution, `format=<schema>` constrained outputs, the write gate. Reflection can only rearrange the attempt so these checks pass sooner.
- **Self-verification prompts ("check your own answer") are not controls.** This is 04-05's argument about prompt-hardening, restated for reflection: a claim about model behavior that cannot fail a test is not a control. It may improve output quality; it never enters the security or correctness accounting.

### 4.5 Reflexion's memory: the reflection in context

The reflection note is a first-class context citizen with rules:

- **Marked provenance.** It enters as a harness-generated message, wrapped like any tool result: `[reflection attempt=2 strategy]: ...` (04-05's marking discipline — everything in context carries its origin).
- **Bounded length.** A hard cap (e.g., 120 tokens of text) with truncation marker. The note's job is to change the next attempt's shape; a page of prose is budget waste and a wider injection surface.
- **Structured shape.** `what_failed`, `why`, `next_strategy` — three fields, produced under `format=<schema>` so the note is typed, not free prose (04-05's structured-outputs control applied to the reflection itself).
- **Budgeted.** The note is charged to the context budget (05-09's manager); if the budget cannot afford it, the run is already past saving — escalate instead.

## 5. Fundamental Concepts

| Term | Definition |
|---|---|
| Tool-argument repair (L1) | Validate → structured error → the model corrects the call; scope: one call |
| Plan-step repair (L2) | A step failed → replan the remaining steps from current state; scope: the plan tail |
| Strategy repair (L3) | The approach is wrong → reflect, store the note, restart with a new strategy |
| Reflexion | Verbal self-feedback stored in context across attempts — no gradient updates (arxiv 2303.11366) |
| Reflection note | The bounded, marked, structured self-feedback text carried into the next attempt |
| Evaluator (external) | The signal that judges a trajectory: validation, tool results, schemas, tests, gates |
| Failure signature | `(level, tool_name, error_class)` — the hashable key of the stall detector |
| Stall detector | Same signature twice → stop repairing that level; escalate |
| Max-reflection cap | Bound on strategy-level passes per run (default 1) |
| Repair ≠ verification | Reflection rearranges attempts; only external checks verify facts |
| Repair ladder | Escalate L1 → L2 → L3 only as the lower level's cap exhausts |

## 6. Technical Architecture

```
THE THREE-LEVEL REPAIR LADDER around the 01-14 tool loop

                       goal
                        │
                 ┌──────▼──────┐
                 │ plan (05-05)│
                 └──────┬──────┘
                        ▼
        ┌──────── tool loop (01-14) ────────┐
        │  call → validate → execute →      │
        │  result/error into context        │
        └──────┬─────────────────▲──────────┘
               │ structured      │ corrected args
               ▼ ToolError       │ (L1: ≤ max_argument_repairs)
        ┌─────────────┐          │
        │ classify    │──L1──────┘
        │ failure     │
        │ level       │──L2──► replan REMAINING steps (≤ max_plan_repairs)
        │             │              │ same signature ×2? ──► stop
        └──────┬──────┘              ▼
               │ same signature ×2  ┌───────────────────────────┐
               │ or L2 exhausted    │ L3: REFLECT (format=schema)│
               └───────────────────►│ note = {what_failed, why,  │
                                     │        next_strategy}      │
                                     │ mark + bound + budget it   │
                                     └──────────┬────────────────┘
                                                ▼
                                    restart with note in context
                                    (≤ max_reflection_passes, else ESCALATE → 05-07)
```

## 7. Internal Execution Details

**How failure classification works.** The classifier reads the structured `ToolError` the executor already produced (Season 01's codes): `invalid_arguments` → L1; `unknown_tool` → L1 (the model can pick a real tool); `tool_failed` → L2 (the step failed with valid arguments — the plan must adapt). The *strategy* level is not classified from a single error at all: it is reached by exhaustion — L1 and L2 caps spent, or the stall detector firing twice on any signature. This keeps the ladder deterministic: the level is a function of the error structure and the repair history, never of the model's mood.

**Where the reflection note enters context.** As a harness message after the restart decision, before the new plan request: `{"role": "user", "content": "[reflection attempt=2 strategy]: ..."}`. It is generated by one extra `/api/chat` call with `format=<ReflectionNote schema>` and `temperature: 0` — constrained generation, so the note is typed JSON rendered to a marked string. The note is *not* stored as a tool result (no tool ran) and *not* as an assistant message (the model did not say it in-trajectory); it is harness-authored steering content, which is exactly why it must carry the harness mark.

**Why the strategy restart keeps completed-step results.** A failed strategy does not erase the facts gathered. The restart re-plans from the current state: the old plan is discarded, the reflection note is prepended, the transcript keeps everything (the durable record, 05-09's distinction), and the new plan request sees the marked history. The model may reuse good facts; the note tells it what *not* to redo.

**How repairs are audited.** Every repair event appends to the 04-08 audit chain: `method="repair", args_digest=signature_hash, status=level`. A postmortem can replay the chain and see: L1 repair at iteration 3, L2 replan at iteration 5, L3 reflection at iteration 7, escalate at iteration 8. The repair history is evidence, not narrative.

**Why the scripted reasoner is the test substrate.** The controls under test — classification, caps, the stall detector, the note's shape — are all *harness* logic. A scripted reasoner (the Season 01 `FakeOllamaClient` pattern, promoted) pops canned responses and records every request, so each test asserts what the harness *did*: which level fired, how many passes ran, what entered context. The model's actual behavior is irrelevant to the test's outcome.

## 8. Diagrams

```
OSCILLATION → DETECTION → ESCALATION (the timeline the stall detector owns)

 attempt 1: plan(metrics-first) → step fails → L2 replan
 attempt 2: plan(metrics-first′) → same signature (tool_failed, query_metrics)
            ── signature count = 2 ──► STALL: L2 closed for this signature
 attempt 3: L3 reflect → note: "metrics-first cannot see config drift;
            switch to log-first" → restart WITH the note
 attempt 4: plan(logs-first) → steps succeed → final answer
            (a second stall would end the run: escalate, not reflect again)

 THE COUNTERS (all deterministic, all audited)
   argument_repairs ≤ 2     plan_repairs ≤ 1     reflection_passes ≤ 1
   signature_repeats ≤ 2    → else: escalate with transcript
```

## 9. Code Examples

### 9.1 The substrate: scripted reasoner and the 01-14 error pattern

```python
"""reflection_substrate.py — the scripted reasoner and the structured-error path.

The ScriptedReasoner is the FakeOllamaClient pattern (Season 01 season
project), promoted to the Season 05 loop: canned responses, recorded
requests, deterministic tests. The tool-error shapes are Season 01's
ToolError codes, unchanged.
"""
from __future__ import annotations

from typing import Any

from pydantic import BaseModel, Field, ValidationError


class ToolError(BaseModel):
    """The structured tool-result failure payload (Season 01 codes)."""
    code: str = Field(pattern="^(invalid_arguments|unknown_tool|tool_failed)$")
    message: str


class ServiceStatusArgs(BaseModel):
    service: str
    metric: str = Field(default="state", pattern="^(state|restarts)$")


class QueryMetricsArgs(BaseModel):
    host: str
    metric: str = Field(default="cpu", pattern="^(cpu|memory|disk)$")


def service_status(service: str, metric: str = "state") -> dict[str, str]:
    """The fleet tool (read-only). The real one shells out to systemctl."""
    return {"service": service, "metric": metric, "value": "active"}


def query_metrics(host: str, metric: str = "cpu") -> dict[str, str]:
    """Second fleet tool; raises for a dead collector (drives L2/L3 tests)."""
    if host == "broken-host":
        raise RuntimeError("collector unreachable")
    return {"host": host, "metric": metric, "value": "12%"}


REGISTRY: dict[str, tuple[type[BaseModel], Any]] = {
    "service_status": (ServiceStatusArgs, service_status),
    "query_metrics": (QueryMetricsArgs, query_metrics),
}


def execute_call(name: str, raw_args: dict[str, Any]) -> str:
    """The 01-14 pattern, verbatim in shape: validate → structured error."""
    entry = REGISTRY.get(name)
    if entry is None:
        return ToolError(
            code="unknown_tool",
            message=f"no tool named {name!r}; available: {sorted(REGISTRY)}",
        ).model_dump_json()
    args_model, func = entry
    try:
        args = args_model.model_validate(raw_args)
    except ValidationError as exc:
        return ToolError(
            code="invalid_arguments",
            message=f"arguments rejected by the schema of {name!r}: {exc}",
        ).model_dump_json()
    try:
        import json
        return json.dumps(func(**args.model_dump()))
    except Exception as exc:  # noqa: BLE001 — the tool failed; report it
        return ToolError(
            code="tool_failed", message=f"{name!r} raised {type(exc).__name__}"
        ).model_dump_json()


class ScriptedReasoner:
    """Canned /api/chat responses; every request recorded for assertions."""

    def __init__(self, script: list[dict[str, Any]]) -> None:
        self._script = list(script)
        self.requests: list[dict[str, Any]] = []

    def chat(self, payload: dict[str, Any]) -> dict[str, Any]:
        self.requests.append(payload)
        if not self._script:
            raise AssertionError("script exhausted: the loop made an unscripted call")
        return self._script.pop(0)

    @property
    def exhausted(self) -> bool:
        return not self._script
```

### 9.2 The classifier, the reflection note, and the repair loop

```python
"""repair_loop.py — the three-level ladder, bounded and audited.

Failure levels are a function of the error structure and repair history
(§7), never of the model. Reflection notes are constrained-output,
provenance-marked, length-bounded, and charged to the context budget.
"""
from __future__ import annotations

import hashlib
import json
from enum import Enum
from typing import Any

from pydantic import BaseModel, Field

from reflection_substrate import ScriptedReasoner, execute_call


class Level(str, Enum):
    ARGUMENT = "argument"
    PLAN = "plan"
    STRATEGY = "strategy"


class ReflectionNote(BaseModel):
    """The Reflexion memory object — typed, not prose (§4.5)."""
    what_failed: str = Field(max_length=60)
    why: str = Field(max_length=60)
    next_strategy: str = Field(max_length=60)


def _render_note(note: ReflectionNote, attempt: int) -> str:
    text = note.model_dump_json()
    if len(text) > 400:  # bounded: 400 chars ≈ ~100 tokens (01-11)
        text = text[:397] + "…[truncated]"
    return f"[reflection attempt={attempt} strategy]: {text}"


class RepairPolicy(BaseModel):
    max_argument_repairs: int = 2
    max_plan_repairs: int = 1
    max_reflection_passes: int = 1
    stall_limit: int = 2  # identical signature count that closes a level


class RepairLoop:
    """The 01-14 tool loop with the three-level repair ladder."""

    def __init__(
        self,
        reasoner: ScriptedReasoner,
        *,
        policy: RepairPolicy | None = None,
        audit: list[dict[str, str]] | None = None,
    ) -> None:
        self._reasoner = reasoner
        self.policy = policy or RepairPolicy()
        self.audit = audit if audit is not None else []
        self.counters: dict[str, int] = {
            "argument_repairs": 0,
            "plan_repairs": 0,
            "reflection_passes": 0,
        }
        self.signatures: list[str] = []
        self.note: ReflectionNote | None = None
        self.attempt = 1

    def _signature(self, level: Level, tool: str, error_code: str) -> str:
        raw = f"{level.value}|{tool}|{error_code}"
        return hashlib.sha256(raw.encode()).hexdigest()[:12]

    def _stalled(self, signature: str) -> bool:
        return self.signatures.count(signature) >= self.policy.stall_limit

    def classify(self, tool: str, result: str) -> tuple[Level, str]:
        """L1 for malformed calls; L2 for failed steps (§7)."""
        payload = json.loads(result)
        code = payload.get("code", "")
        if code in {"invalid_arguments", "unknown_tool"}:
            return Level.ARGUMENT, code
        return Level.PLAN, code or "ok"

    def _chat(self, messages: list[dict[str, Any]]) -> dict[str, Any]:
        return self._reasoner.chat(
            {
                "model": "llama3.2",
                "messages": messages,
                "stream": False,
                "options": {"temperature": 0, "num_ctx": 4096, "num_predict": 512},
            }
        )

    def _reflect(self, messages: list[dict[str, Any]]) -> ReflectionNote:
        """One constrained call; the note is typed, marked, bounded (§4.5)."""
        self.counters["reflection_passes"] += 1
        resp = self._chat(
            messages
            + [{
                "role": "user",
                "content": "Reflect on the failed strategy. Answer in JSON: "
                           '{"what_failed": "...", "why": "...", "next_strategy": "..."}',
            }]
        )
        # (In production: request this call with format=ReflectionNote schema.)
        note = ReflectionNote.model_validate_json(resp["message"]["content"])
        self.audit.append({"method": "repair", "status": f"L3:{note.next_strategy[:20]}"})
        return note

    def run(self, goal: str) -> str:
        """One attempt of the loop; L3 recurses with the note in context."""
        messages: list[dict[str, Any]] = [
            {"role": "system", "content": "You are a fleet ops agent. Use tools."},
            {"role": "user", "content": goal},
        ]
        if self.note is not None:  # Reflexion memory, carried into attempt N
            messages.append({
                "role": "user",
                "content": _render_note(self.note, self.attempt),
            })
        plan_repairs = 0
        while True:
            resp = self._chat(messages)
            message = resp["message"]
            messages.append(message)
            calls = message.get("tool_calls") or []
            if not calls:
                return message["content"]  # the model is done

            for call in calls:
                name = call["function"]["name"]
                result = execute_call(name, call["function"].get("arguments", {}))
                messages.append({"role": "tool", "content": result, "tool_name": name})
                level, code = self.classify(name, result)
                if code == "ok":
                    continue
                signature = self._signature(level, name, code)
                if self._stalled(signature):
                    signature = signature + "/stall-escalate"
                self.signatures.append(signature)
                self.audit.append({"method": "repair", "status": f"{level.value}:{code}"})

                if level is Level.ARGUMENT:
                    if self.counters["argument_repairs"] >= self.policy.max_argument_repairs:
                        return self._escalate("argument-repair cap")
                    self.counters["argument_repairs"] += 1  # loop continues: L1
                elif level is Level.PLAN:
                    if plan_repairs >= self.policy.max_plan_repairs or self._stalled(
                        signature
                    ):
                        if self.counters["reflection_passes"] >= (
                            self.policy.max_reflection_passes
                        ):
                            return self._escalate("reflection cap")
                        self.note = self._reflect(messages)
                        self.attempt += 1
                        return self.run(goal)  # L3 restart: new attempt, same state
                    plan_repairs += 1
                    messages.append({
                        "role": "user",
                        "content": "[harness]: that step failed; replan the "
                                   "remaining steps from the current state.",
                    })

    def _escalate(self, reason: str) -> str:
        self.audit.append({"method": "escalate", "status": reason})
        return f"ESCALATE: {reason} (transcript attached)"
```

### 9.3 The convergence tests (scripted reasoner, four deterministic assertions)

```python
"""test_repair_loop.py — what the harness did, asserted; not what the model felt."""
from __future__ import annotations

import json

import pytest

from repair_loop import RepairLoop, RepairPolicy
from reflection_substrate import ScriptedReasoner


def _call(name: str, args: dict) -> dict:
    return {"message": {"role": "assistant", "content": "",
                        "tool_calls": [{"function": {"name": name, "arguments": args}}]}}


def _say(text: str) -> dict:
    return {"message": {"role": "assistant", "content": text}, "done": True}


def _note(what: str, why: str, strategy: str) -> dict:
    return {"message": {"role": "assistant", "content": json.dumps(
        {"what_failed": what, "why": why, "next_strategy": strategy})}}


def test_argument_repair_self_heals() -> None:
    """L1: bad enum → structured error → corrected call → answer."""
    reasoner = ScriptedReasoner([
        _call("service_status", {"service": "nginx", "metric": "bandwidth"}),  # invalid
        _call("service_status", {"service": "nginx", "metric": "state"}),      # corrected
        _say("nginx is active."),
    ])
    loop = RepairLoop(reasoner)
    assert loop.run("check nginx") == "nginx is active."
    assert loop.counters["argument_repairs"] == 1
    assert reasoner.exhausted


def test_plan_repair_replans_remaining_steps() -> None:
    """L2: valid args, failed step → the replan message enters context."""
    reasoner = ScriptedReasoner([
        _call("query_metrics", {"host": "broken-host"}),  # validates, tool fails
        _call("service_status", {"service": "nginx"}),    # the replanned step
        _say("collector down; nginx active."),
    ])
    loop = RepairLoop(reasoner)
    loop.run("check the collector then nginx")
    replan_prompts = [r for r in reasoner.requests
                      for m in r["messages"]
                      if m["role"] == "user" and "replan" in m["content"]]
    assert len(replan_prompts) == 1 and loop.counters["plan_repairs"] == 1


def test_strategy_reflection_restarts_with_memory() -> None:
    """L3: plan-repair cap spent → one reflection → restart carries the note."""
    reasoner = ScriptedReasoner([
        _call("query_metrics", {"host": "broken-host"}),
        _call("query_metrics", {"host": "broken-host"}),     # 2nd L2 failure → L3
        _note("metrics-first failed", "collector down, not the host",
              "switch to log-first"),
        _call("service_status", {"service": "nginx"}),
        _say("done via logs-first."),
    ])
    loop = RepairLoop(reasoner)
    assert loop.run("diagnose host-7") == "done via logs-first."
    assert loop.counters["reflection_passes"] == 1
    marked = [m for r in reasoner.requests for m in r["messages"]
              if m["role"] == "user" and m["content"].startswith("[reflection")]
    assert len(marked) == 1 and "next_strategy" in marked[0]["content"]


def test_reflection_cap_escalates_instead_of_looping() -> None:
    """The cap: after one reflection pass, the next stall escalates."""
    reasoner = ScriptedReasoner([
        _call("query_metrics", {"host": "broken-host"}),
        _call("query_metrics", {"host": "broken-host"}),     # stall #1 → reflect
        _note("failed", "unknown", "try harder"),
        _call("query_metrics", {"host": "broken-host"}),     # stall #2 → cap
    ])
    loop = RepairLoop(reasoner, policy=RepairPolicy(max_reflection_passes=1))
    assert loop.run("diagnose").startswith("ESCALATE")
    assert loop.counters["reflection_passes"] == 1  # never a second pass
```

## 10. Practical Engineering Scenarios

**Scenario — the fleet investigation, all three levels in one run.** The Season 05 project agent investigates "why is host-7 slow?" Level 1 fires twice: `parse_log_file` gets `max_lines: 99999` (rejected by schema; corrected to 200), then `host_metrics` gets `metric: "load"` (invalid enum; corrected to `"cpu"`). Level 2 fires once: the plan's "correlate with last deploy" step fails because the deploy-log path does not exist on this host — the loop replans the remaining steps and substitutes the config-drift check. Level 3 never fires; the run converges with `argument_repairs=2, plan_repairs=1, reflection_passes=0` — all three in the audit chain, which is the run's reliability receipt.

**Scenario — the strategy that keeps "succeeding."** The agent's plan checks CPU, then memory, then disk — each tool call returns cleanly, four runs in a row, and the goal ("find the cause") is no closer. No structured error ever fires, so no ladder rung triggers on error *shape*. The stall detector is what catches it: the failure signature is defined not only on errors but on *no-progress* — the plan checkpoint (05-05) marks the goal unadvanced two iterations running, which feeds the same L2→L3 path. Reflection then names the real strategy: "the symptom is I/O wait, not CPU — check the disk metrics first."

**Scenario — the cap in production.** A nightly sweep agent hits its `max_reflection_passes` on a host whose agent is broken. Instead of burning the night's token budget oscillating, it escalates at 03:14 with the transcript and the signature chain. The on-call reads one audit line — `escalate: reflection cap` — and knows exactly where to look. The cap converted an unbounded cost into a bounded one plus a human notification.

## 11. Common Mistakes

1. **Reflecting on every failure.** L1 exists because most failures are argument-shaped; jumping to L3 for a bad enum wastes two calls and pollutes memory.
2. **Unbounded reflection passes.** Without `max_reflection_passes`, the loop can reflect–restart–reflect forever; the cap plus escalation is the design.
3. **Trusting self-verification.** A reflection note that claims "verified" verifies nothing — §4.4; the external checks are the verifiers.
4. **Unmarked reflection notes.** Model-generated steering text entering context without the `[reflection …]` mark is indistinguishable from operator instruction — the 04-05 provenance rule applies to harness-authored content too.
5. **Unbounded note length.** A 2,000-token reflection is budget waste and a wider surface for the *next* attempt to over-read; cap and truncate.
6. **Free-prose notes.** Without `format=<schema>`, the note is prose the harness must parse by hope; type it.
7. **Classifying strategy from a single error.** L3 is reached by exhaustion or stall, never by one bad result; otherwise every tool hiccup restarts the whole plan.
8. **Erasing completed work on restart.** The strategy restart keeps gathered facts; discarding them re-pays their token cost and can re-run their tools.
9. **Silent repairs.** Every repair event belongs in the audit chain (04-08); a run whose repairs vanished is unauditable.
10. **Conflating retry with reflection.** A retry is L1's single redone call; reflection is L3's strategy change. Naming them the same thing is how loops get built without caps.

## 12. Security Implications

- **The reflection loop amplifies injected instructions if unmarked.** A hostile tool result (04-05) can steer the model; an unmarked, unbounded reflection note is one more steering channel — and it is *harness-generated*, so it inherits the trust other components place in the harness. Mark it, bound it, type it.
- **The note is untrusted content in context.** It is model output. Treat it exactly as 04-05 treats tool results: it may not grant permissions, upgrade levels, or trigger writes — and it cannot, because the gate (05-07) sits between the model's decisions and every action regardless of what any context text says.
- **Repairs are audited.** The 04-08 chain records every repair event with its signature digest; a postmortem distinguishes "the model self-healed" from "the model oscillated until the cap" — operationally different health signals.
- **The escalation path is the security story.** Bounded reflection means the loop's worst case is a *stop and a human*, never an unbounded autonomous attempt to fix itself. The cap is a safety control, not a tuning knob.
- **Self-correction must never become self-authorization.** No level of the ladder may widen permissions, extend caps, or approve its own writes — the lattice (05-07) is outside the loop's reach by construction.

## 13. Performance Considerations

- **Every repair is a round trip, and every round trip re-prefills the whole context** (01-14's cost anatomy). Two L1 repairs on a 3k-token context cost two full prefills plus decodes — budget them like tool calls, because they are ones.
- **Reflection is the expensive rung**: one extra constrained call (the note) plus the restart's re-prefill of the note-bearing context. The `max_reflection_passes=1` default is also a cost bound.
- **The stall detector is O(1) per failure** (hash + list count on a list bounded by the caps — effectively constant) and costs no model calls; put it before the ladder, not after.
- **Note size is per-request cost for the rest of the run**: a bounded 400-character note costs ~100 tokens on every subsequent prefill; that is the honest price of Reflexion's memory, and why the cap on length matters as much as the cap on passes.
- **`temperature: 0` and `seed` on repair and reflection calls** keep the ladder reproducible within a build; exploration temperature belongs to strategy generation, if anywhere.

## 14. Engineering Trade-offs

| Decision | Wins | Costs |
|---|---|---|
| Three explicit levels vs one retry-everything | Scoped redos; deterministic caps; auditable ladder | Classifier + policy code to maintain |
| Reflexion memory (notes in context) | Cross-attempt improvement with zero training; visible in transcript | Token cost every prefill; untrusted-content handling |
| Typed notes (`format=<schema>`) | Parseable, bounded, testable | One constrained call; occasional rigid diagnoses |
| Stall detector (signature hashing) | Deterministic oscillation stop; cheap | False stops on legitimately repeated probes (tune `stall_limit`) |
| Cap-and-escalate vs infinite self-repair | Bounded worst case; human in the loop | Some runs end "unfinished" that more attempts might have saved |
| Scripted-reasoner tests | Deterministic, offline, assert the harness | They do not test model behavior — by design; live runs are separate and guarded |

## 15. Official References

All URLs accessed 2026-12-26 (papers re-verified on arxiv that date per the season anchor sheet).

- Reflexion: Language Agents with Verbal Reinforcement Learning — Shinn et al.; the reflection loop, verbal self-feedback, episodic memory across attempts (arxiv 2303.11366): https://arxiv.org/abs/2303.11366
- ReAct: Synergizing Reasoning and Acting in Language Models — Yao et al.; the interleaved reasoning+acting trajectory the ladder repairs (arxiv 2210.03629): https://arxiv.org/abs/2210.03629
- Season 01 lesson 01-14 (the tool loop: validate → structured error → correct; the iteration cap): `seasons/season-01/lessons/01-14-function-calling-structured-outputs-tool-use.md`
- Season 01 season project — `agent.py` (the productionized loop, the `FakeOllamaClient` pattern this chapter's `ScriptedReasoner` promotes): `seasons/season-01/season-project/ops-assistant/src/ops_assistant/agent.py`
- Season 04 lesson 04-08 (the audit chain: every repair event recorded, digest-carried): `seasons/season-04/lessons/04-08-audit-trails-rate-limiting-resource-management.md`
- Season 05 lesson 05-05 (the plan object L2 repairs; the plan checkpoint feeding L3): `seasons/season-05/lessons/05-05-planning-react-and-plan-and-execute.md`
- Ollama API reference (`/api/chat` shapes; `format` for constrained generation; `prompt_eval_count`/`eval_count`): https://github.com/ollama/ollama/blob/main/docs/api.md
- pydantic v2 documentation (`model_validate`, `ValidationError`, `model_json_schema`): https://docs.pydantic.dev/latest/

## 16. Practical Exercises

Full set in `exercises/exercise-05-06.md`. Highlights:

1. **The ladder, wired** — make the four §9.3 tests pass, then extend the classifier to `unknown_tool`.
2. **Debug: the oscillator** — a loop without the stall detector; find the missing counter, watch it spin, fix it.
3. **Design: the note format** — the bounded, marked, budget-charged reflection note and its schema.
4. **Advanced: Reflexion memory measured** — attempt counts before and after the note, on the same scripted task.

## 17. Knowledge Review

1. **Q:** What are the three levels of self-correction and what is the scope of each redo? **A:** L1 tool-argument repair (one call: validate → structured error → corrected arguments); L2 plan-step repair (the remaining steps replanned from current state); L3 strategy repair (reflect, store the note, restart with a different approach).
2. **Q:** What does Reflexion add to the loop, and what does it explicitly *not* use? **A:** Verbal self-feedback stored in context and carried into the next attempt — no gradient updates, no fine-tuning; the "learning" is the marked, bounded reflection note.
3. **Q:** When does the ladder stop repairing and escalate? **A:** When a level's cap is exhausted (`max_argument_repairs`, `max_plan_repairs`) or the stall detector sees the same failure signature twice, or the reflection cap is spent — the loop returns an `ESCALATE` result with the transcript, never a fourth attempt at a closed level.
4. **Q:** Why is self-correction repair and not verification? **A:** The model cannot check its own facts — the same statistical machinery that erred judges the correction; only external checks (pydantic validation, tool execution, constrained outputs, the gate, tests) verify. Reflection only rearranges attempts so those checks pass sooner.
5. **Q:** Where does the reflection note enter context, and with which three properties? **A:** As a harness-authored, provenance-marked user message (`[reflection attempt=N strategy]: …`) before the restart's plan request; it is typed (constrained output), length-bounded, and charged to the context budget.

## 18. Chapter Examination

Take the closed-book quiz: `assessments/season-05/quizzes/quiz-05-06.md` (100 points, pass ≥ 80).
