# Exercise 05-01 — From LLM Applications to Agents

**Linked lesson:** [05-01-from-llm-applications-to-agents.md](../lessons/05-01-from-llm-applications-to-agents.md)  
**Estimated total time:** 3–4 hours  
**Prerequisites:** Lesson 05-01 (study before attempting); the Season 01 project's `agent.py` read; Python 3.12 with `pydantic` (v2) and `pytest` installed. All exercises run **offline** against the scripted reasoner — Ollama is not required.

---

## Exercise 05-01-1 — The application shape, enumerated

**Statement:** Implement `diagnose_deploy_application` from Example 1 of the lesson: a closed dispatch over three enumerated causes (build failure, failed readiness probe, dependency outage) plus a fallback. Then write the *enumeration artifact* — a table in a comment or docstring listing every branch, its trigger, and its action — and a `pytest` test that proves the dispatch is total: every branch fires for at least one input, and the fallback fires for an input matching nothing.

**Starter code:**

```python
from dataclasses import dataclass


@dataclass(frozen=True)
class DeployDiagnosis:
    cause: str
    evidence: str
    next_action: str


def diagnose_deploy_application(
    ci_log: str, health_probe: str, dependency_status: str
) -> DeployDiagnosis:
    # Every branch authored at development time — the application shape.
    ...
```

**Acceptance criteria:**
- The dispatch covers exactly the branches in your enumeration artifact — no more, no fewer.
- The test asserts totality: 4 inputs → 4 distinct branches, including the fallback.
- A comment states the determinism-check verdict for this task: *the enumeration closes at development time, therefore application, therefore no inference round-trips on the hot path.*

**Hints:**
- Order matters: put the most specific trigger first, and note in a comment what happens when two triggers both match (the first wins — is that the runbook's order?).
- The artifact is the deliverable as much as the code: this is what you would archive with the design doc per the lesson's §10 postmortem scenario.

**Estimated time:** 25 minutes.

---

## Exercise 05-01-2 — Debugging: the "agent" that never terminates

**Statement:** A teammate's code is presented as an agent, but the scripted run below spins to the cap and raises. Diagnose what is missing, classify the bug using the lesson's vocabulary (application vs agent; whose job is the missing piece), and fix it so the script terminates with a *typed* final answer.

**Starter code:**

```python
from typing import Any


class ScriptedReasoner:
    """The FakeOllamaClient pattern: pops canned responses, records requests."""

    def __init__(self, script: list[dict[str, Any]]) -> None:
        self._script = list(script)
        self.requests: list[dict[str, Any]] = []

    def chat(self, payload: dict[str, Any]) -> dict[str, Any]:
        self.requests.append(payload)
        return self._script.pop(0)


def tool_call(name: str, args: dict[str, Any]) -> dict[str, Any]:
    return {"message": {"role": "assistant", "content": "",
                        "tool_calls": [{"function": {"name": name,
                                                     "arguments": args}}]},
            "done": True}


def run(reasoner: ScriptedReasoner, max_iterations: int = 8) -> str:
    messages: list[dict[str, Any]] = [
        {"role": "user", "content": "Why did the deploy fail?"}]
    for _ in range(max_iterations):
        response = reasoner.chat({"model": "llama3.2",
                                  "messages": messages,
                                  "stream": False})
        message = response["message"]
        messages.append(message)
        for call in message.get("tool_calls") or []:
            # pretend execution: echo a canned observation
            messages.append({"role": "tool", "content": "ok: checked",
                             "tool_name": call["function"]["name"]})
    raise RuntimeError("cap exceeded — this is the bug")


if __name__ == "__main__":
    script = [
        tool_call("read_ci_log", {}),
        tool_call("read_ci_log", {}),
        {"message": {"role": "assistant",
                     "content": "The build failed: missing test fixture."},
         "done": True},
    ]
    print(run(ScriptedReasoner(script)))   # RuntimeError — always
```

**Tasks:**
1. Explain the bug in one sentence using the lesson's distinction: which half of the contract is missing — the model's proposal or your loop's response to it?
2. Fix `run` so that a response *without* `tool_calls` ends the loop and returns the answer.
3. Add the two-stage finish: on the stop proposal, one more `chat()` with `format=<schema>` and **no `tools`**, validated by a pydantic model (`FinalAnswer` with `cause: str`, `next_action: str`). Assert the finish request carries no `tools` key.
4. State in a comment why the model's bare `content` answer is a *proposal* and not a termination.

**Acceptance criteria:**
- The scripted run terminates with `GOAL_ACHIEVED` semantics: the typed `FinalAnswer` is returned, parsed and validated.
- `reasoner.requests[-1]` contains `"format"` and does **not** contain `"tools"`.
- The pytest test feeds a script whose model never stops (all tool calls) and asserts the cap raises a distinct error — proving the cap and the stop are independent.

**Hints:**
- The loop's reaction to "no tool_calls" is the missing branch; the model was *proposing* termination all along.
- Keep the cap check *after* the stop check — the priority order from 05-03 applies here too.

**Estimated time:** 35 minutes.

---

## Exercise 05-01-3 — The anatomy as types, wired to the loop

**Statement:** Implement the anatomy module from Example 2 of the lesson: `Goal`, `Observation`, `Action`, `Feedback` as pydantic models, plus `one_iteration(...)` in which exactly three lines are the model's (stop proposal, branch selection, argument synthesis) and everything else is yours. Drive it with a `ScriptedReasoner` whose script exercises: a tool call, an unknown tool, and a stop. Assert — from the recorded requests and the returned history — that the unknown tool never executed anything and that the envelope was enforced by *your* line, not the model's.

**Starter code:**

```python
from pydantic import BaseModel, Field


class Goal(BaseModel):
    statement: str = Field(min_length=1)
    max_iterations: int = Field(ge=1, le=64)
    allowed_tools: frozenset[str]


# Observation, Action, Feedback: your turn — same shapes as the lesson.

def one_iteration(state_messages: list[dict], reasoner, goal: Goal,
                  dispatch: dict) -> str | None:
    ...
```

**Acceptance criteria:**
- `one_iteration` returns `None` when the loop must continue and the final text when the model proposed stopping.
- The unknown-tool path appends a tool message with the `unknown`-error content and the *envelope* in the message (available tools listed) — and the dispatch function for real tools is never invoked for that name.
- A test asserts the three model-owned lines by position: given the script, the recorded request count, the appended history roles, and the final return value all match the expected anatomy.

**Hints:**
- `frozenset` for `allowed_tools` — the envelope is a set, and membership is the only operation the loop needs.
- The model's lines are: `message.get("tool_calls") or []` (branch), `call["function"]["name"]` (selection), `call["function"]["arguments"]` (synthesis). Mark each with a comment — the annotation is the point of the exercise.

**Estimated time:** 40 minutes.

---

## Exercise 05-01-4 — Design: the determinism check on your own queue

**Statement:** Take five real, recurring tasks from your own on-call or operations queue (or use these stand-ins: certificate rotation, "why is checkout latency up?", "restart nginx on host-7", "summarize this incident report", "find which deploy introduced the memory leak"). For each: run the determinism check in writing — attempt the branch enumeration, state whether it closes, and give the verdict: **application**, **agent**, **hybrid** (open-ended discovery, enumerated consequence), or **neither** (a cron job / a human). For every agent verdict, state the budget (iteration cap), the envelope (tools needed), and the gates (which actions need approval).

**Expected deliverable:** `docs/determinism-check.md` — one section per task, each with: the enumeration (or the honest statement of why it does not close), the verdict, and for agents the budget/envelope/gates triple from the lesson's §4.4.

**Acceptance criteria:**
- Every verdict is *justified by the enumeration*, not by intuition — "this feels open-ended" is not a verdict; "step 3 depends on what step 2 finds, and the set of things step 2 can find is not enumerable in advance" is.
- At least one verdict is *application* and at least one is *agent* — a queue where everything is an agent means the check was not run.
- Each agent verdict names its cost profile: the cap, and the fact that the round-trip count is discovered at runtime.
- The hybrid verdicts separate *discovery* (open) from *consequence* (enumerated and gated).

**Hints:**
- The Season 01 system prompt's grounding rule ("never invent what tools did not return") is a hint about under-selection, not a substitute for the envelope design.
- If a task's enumeration keeps growing as you write it, write down *why* it keeps growing — that sentence is the open-endedness, stated.

**Estimated time:** 45 minutes.

---

## Exercise 05-01-5 — Advanced: the Season 01 seed, audited and extended

**Statement:** Read `seasons/season-01/season-project/ops-assistant/src/ops_assistant/agent.py` and produce the audit as code, then extend it. First, implement `season01_guarantees()` (Example 3) as a *tested* claim: for each guarantee (cap, allowlist, validation, timeout, structured errors, two-stage finish, trace), write one pytest assertion against the real `OpsAssistantAgent` driven by a scripted client — proving the Season 01 loop really has each property. Second, implement the two extension points: a `Budget` dataclass (iterations, tool calls, token counters) and an `AgentState` (messages, plan, tool_state, budget, transcript), and refactor `OpsAssistantAgent.run` *minimally* so it maintains the state — without changing its external behavior (same `IncidentReport` return, same trace lines).

**Acceptance criteria:**
- Seven tests, one per guarantee, all passing against the extended agent; each test's assertion targets the control (e.g., the cap test feeds a script of endless tool calls and asserts `AgentLoopError` after exactly `max_iterations`).
- The extension adds state *without* breaking any Season 01 behavior — the original tests of the season project (if available) still pass, and `trace` still records every iteration.
- A short written section (in the module docstring) answers: which of the four anatomy components (05-02 preview) did `agent.py` already separate, and which were fused — and what the fusion cost.

**Hints:**
- The scripted client from the Season 01 project (`FakeOllamaClient`) is your reasoner substitute; if it is async, adapt the tests with `asyncio.run` — the *pattern* is what transfers, not the event loop.
- Do not rewrite the loop. The exercise is *minimal* extension: two fields maintained, nothing else moved. If your diff touches the tool pipeline, you have over-reached.

**Estimated time:** 60 minutes.

---

## Exercise 05-01-6 — Design: the authority dial, set twice

**Statement:** Design two deployments of the *same* diagnosing agent for two environments: (a) a staging fleet where speed matters and nothing is production; (b) a production fleet behind the Season 04 stack. For each, set the dial from the lesson's §4.3 table: which decisions the model makes (tool selection only? planning? re-planning?), which decisions are gated (per-write approval? plan approval? none?), and which Season 04 invariants hold unchanged. Then answer the review question: *what attack does each dial setting make easier, and which control catches it?*

**Expected deliverable:** `docs/authority-dial.md` with two deployment sections, each containing: the dial setting (a filled-in copy of the §4.3 table), the gates, the invariants, and the attack/control pairs.

**Acceptance criteria:**
- Both deployments keep all four Season 04 invariants (untrusted tool results; writes need scope AND approval; every action audited; the model is steerable infrastructure) — the dial changes *rates*, never *guarantees*.
- Each deployment names at least two attack/control pairs specific to its setting (e.g., staging's autonomous re-planning makes unbounded action sequences easier → caught by the iteration cap and the failure threshold; production's plan gate makes a poisoned plan the target → caught by the plan review and the fingerprint check).
- The staging deployment is *not* simply "production minus gates" — it must justify each relaxation in terms of blast radius (read-only tools only, no production targets in the envelope).

**Hints:**
- The dial has a security floor — start every section from the floor and justify only the deltas.
- Reread 05-01 §12 before writing: the sentence "the boundary's guarantees are dial-invariant" is the memo's thesis; everything else is evidence.

**Estimated time:** 40 minutes.
