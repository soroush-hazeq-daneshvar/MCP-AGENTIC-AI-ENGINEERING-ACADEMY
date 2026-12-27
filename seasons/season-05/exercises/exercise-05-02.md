# Exercise 05-02 — Anatomy of an Agent

**Linked lesson:** [05-02-anatomy-of-an-agent.md](../lessons/05-02-anatomy-of-an-agent.md)  
**Estimated total time:** 4–5 hours  
**Prerequisites:** Lesson 05-02 (study before attempting); the Season 01 project's `agent.py` read (the executor here is `_execute_tool_call` generalized); Python 3.12 with `pydantic` (v2) and `pytest`. All exercises run **offline** — Ollama is not required.

---

## Exercise 05-02-1 — The scripted reasoner, built and proven

**Statement:** Implement `ScriptedReasoner` exactly to the lesson's contract: it pops canned `/api/chat` responses from a script, records every request payload, and raises a clear `AssertionError` when the script is exhausted (the loop ran past the plan). Then prove the contract: a test that drives two iterations against a two-response script and asserts (a) the returned responses are the scripted ones in order, (b) `requests` holds the exact payloads the loop assembled — model, messages, tools — and (c) a third call raises with a message naming the failure.

**Starter code:**

```python
from typing import Any


class ScriptedReasoner:
    """The FakeOllamaClient pattern (Season 01), promoted to the agent loop."""

    def __init__(self, script: list[dict[str, Any]]) -> None:
        ...

    def chat(self, payload: dict[str, Any]) -> dict[str, Any]:
        ...
```

**Acceptance criteria:**
- Order is preserved: two pops return script[0] then script[1]; the script is not mutated on construction failure (an empty script raises in `__init__`).
- `requests` records the payload *as handed in* — a test that mutates the payload after `chat()` must not change the record (defensive copy).
- Exhaustion raises `AssertionError` with the words "script exhausted" and the number of responses consumed.

**Hints:**
- The defensive copy in `chat` is one line — `dict(payload)` is shallow; decide whether that is enough for your payloads and say so in a comment.
- This class is the substrate for every later exercise in the season; build it once, properly, and import it afterwards.

**Estimated time:** 25 minutes.

---

## Exercise 05-02-2 — The executor: six steps, four refusals

**Statement:** Implement the `Executor` from Example 2 of the lesson: `ToolSpec` (with registration-time `read_only`), `WriteGate`, and `execute(name, raw_args) -> ExecutionResult` running the six-step pipeline. Register two tools — `service_status` (read-only, returns a canned status) and `restart_service` (read-only=False, gated). Then a pytest suite hitting every exit: `unknown_tool`, `invalid_arguments`, `gate_refused` (missing scope; missing approval), `tool_failed` (handler raises; handler times out), and the success path.

**Starter code:**

```python
from dataclasses import dataclass
from typing import Any, Awaitable, Callable

from pydantic import BaseModel, Field


@dataclass(frozen=True)
class ToolSpec:
    name: str
    description: str
    parameters: dict[str, Any]
    args_model: type[BaseModel]
    handler: Callable[[BaseModel], Awaitable[Any]]
    read_only: bool = True


@dataclass(frozen=True)
class ExecutionResult:
    ok: bool
    content: str
    error_code: str | None = None


class WriteGate:
    def __init__(self, scopes: frozenset[str], approvals: set[str]) -> None:
        ...

    def authorize(self, action: str, target: str) -> None:
        ...
```

**Acceptance criteria:**
- Every refusal is a returned `ExecutionResult` with `ok=False` and a specific `error_code` — no exception escapes `execute` except for malformed *proposal structure* (demonstrate that case too: a `tool_calls` entry missing `function` is a protocol error and should raise).
- The gate refusal messages distinguish the two failures: missing scope vs missing approval — the transcript must be able to tell them apart.
- The timeout path is tested with an injected short timeout (e.g., `per_tool_timeout_s=0.01`) and a handler that sleeps — no real waiting.
- `schemas()` renders the `tools` array deterministically (registration order) — assert the order twice.

**Hints:**
- pydantic's `ValidationError` string already names the field and the constraint — wrap it, do not paraphrase it (05-04 will lean on this).
- For the timeout test, `asyncio.wait_for` raises `TimeoutError`; catch it *inside* `execute` and return `tool_failed`.

**Estimated time:** 45 minutes.

---

## Exercise 05-02-3 — Debugging: the observer that was refactored away

**Statement:** The skeleton below "works" — the loop completes, answers come out — but a 60 KB tool result silently floods the context and a second tool's result enters without provenance. Diagnose both defects, restore the `Observer` (mark, bound, truncation-preserving mark), and prove the fix: a test with a pathological 50,000-char result asserting the shaped content's size, its leading provenance mark, and the explicit truncation marker; plus a test that a *small* result passes through untruncated with its mark.

**Starter code:**

```python
class BrokenRuntime:
    """'Simplified' during a refactor. Two defects live here."""

    def __init__(self) -> None:
        self.max_chars: int | None = None      # was 2048 — 'simplified away'

    def append_result(self, messages: list[dict], tool_name: str,
                      content: str) -> None:
        messages.append({"role": "tool", "content": content,
                         "tool_name": tool_name})
```

**Tasks:**
1. Name both defects in the lesson's vocabulary (which observer discipline was dropped, and what attack/failure each enables).
2. Restore `Observer.shape(tool_name, call_id, result) -> str` with the contract from the lesson's §8 diagram: bound the *body*, append the marker, then prepend the mark.
3. Write the flood test and the passthrough test.
4. Add the regression guard: a module-level constant `MAX_RESULT_CHARS` that `Observer` defaults to, so a future refactor cannot silently drop the bound (the constant is imported by the test).

**Acceptance criteria:**
- `len(shaped) <= max_chars + len(marker) + len(mark) + 2` for the pathological fixture, and `"truncated"` appears in the output with the *original* length recorded.
- The mark survives truncation: the shaped output of a truncated result still starts with `[tool:<name> id=<n>] `.
- A small result (under the bound) is *not* marked as truncated — no false markers.

**Hints:**
- Truncate first, mark second — the reverse order destroys the origin on exactly the results that most need attribution.
- The flood is not just a cost problem: name the security property it restores (04-05's channel discipline) in your diagnosis.

**Estimated time:** 40 minutes.

---

## Exercise 05-02-4 — Design: the ToolSpec review checklist

**Statement:** Design the review checklist a new `ToolSpec` must pass before joining the registry — the four component questions from the lesson's §10 scenario (Reasoner / Executor / Observer / Runtime), expanded into a concrete, checkable list. For each item: the question, the artifact the reviewer looks at (description text, args model, `read_only` bit, schema bounds), and the failure it prevents.

**Expected deliverable:** `docs/toolspec-review-checklist.md` with 10–14 checklist items grouped by component, plus a worked example: run the checklist against a proposed `fetch_runbook(url)` tool (the §10 scenario) and show two items it *fails* before revision (e.g., unbounded result size; URL not constrained to an allowlist prefix).

**Acceptance criteria:**
- Every item is checkable by a reviewer in under a minute — "the description is good" is not a checklist item; "the description states when NOT to use the tool, naming its confusable neighbor" is.
- At least two items are security items with their prevented attack named (envelope/allowlist, write gate classification, egress bounds).
- The worked example shows the before/after of the failed items — the checklist must be able to *change* a submission, not just grade it.

**Hints:**
- Pull the executor items from 05-02 §4.2's six steps — each step implies a review question.
- The Runtime item is easy to forget and important: does this tool change any termination assumption (timeout budget, iteration economics)?

**Estimated time:** 40 minutes.

---

## Exercise 05-02-5 — Advanced: the four-component skeleton, fully tested

**Statement:** Assemble the complete skeleton — `Reasoner` (both implementations), `Executor` (from 05-02-2), `Observer` (from 05-02-3), `Runtime` (from Example 3) — and write the scripted suite that proves the controls end to end, in one file:

1. **Tool error path**: script proposes an over-bound argument → refusal shaped and appended → the model corrects → success → typed final answer. Assert the history's tool messages, in order, and the final `FinalReport`.
2. **Gate refusal path**: script proposes the gated tool twice → two `gate_refused` results → the loop continues (no crash) → the transcript records both refusals.
3. **Cap path**: script of endless tool calls → the cap raises/returns with the transcript attached; assert `iterations_used == max_iterations` and the transcript length.
4. **Budget assertions**: after run 1, assert `prompt_tokens`/`output_tokens` were summed from the scripted responses' stats fields (put nonzero `prompt_eval_count`/`eval_count` in the script entries).

**Acceptance criteria:**
- All four paths run offline in under a second — no Ollama, no network.
- Every assertion targets a control (history shapes, error codes, transcript records, counters) — no assertion inspects "what the model decided" beyond what the script injected.
- The runtime exposes the transcript as data (records with iteration, tool, ok, error_code) — the 05-03 preview; you will formalize it next chapter.

**Hints:**
- If your `Runtime.run` is sync but the `Executor.execute` is async, add a thin `execute_sync` wrapper using `asyncio.run` per call — and note in a comment that the production shape (Season 01 project) runs the whole loop under asyncio; the wrapper is a test convenience.
- Put the stats fields in *every* script entry; a zero total is the cheapest possible bug detector for "the budget was never wired".

**Estimated time:** 60 minutes.
