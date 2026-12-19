# Exercise 01-14 — Function Calling, Structured Outputs, and Tool Use

**Linked lesson:** [01-14-function-calling-structured-outputs-tool-use.md](../lessons/01-14-function-calling-structured-outputs-tool-use.md)  
**Estimated total time:** 3–4 hours  
**Prerequisites:** Lesson 01-14 (study before attempting); Ollama running locally with `llama3.2` pulled; Python 3.12 with `httpx` and `pydantic` (v2) installed.

---

## Exercise 01-14-1 — First tool loop

**Statement:** Implement a single-tool agent. Define one tool, `get_uptime`, that returns a simulated uptime string. Advertise it to the model via `/api/chat` with the verified `tools` shape, handle the `tool_calls` response, execute the tool, append the result as `{"role": "tool", "content": ..., "tool_name": "get_uptime"}`, and call `/api/chat` again with the full history. Run the loop until the model answers without `tool_calls`.

**Starter code:**

```python
import httpx
from typing import Any

BASE = "http://localhost:11434"
MODEL = "llama3.2"


def get_uptime() -> str:
    return "up 14 days, 3:22, load average: 0.42, 0.38, 0.35"


TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "get_uptime",
            "description": "Return the current system uptime and load average.",
            "parameters": {"type": "object", "properties": {}, "required": []},
        },
    }
]


def run() -> str:
    messages: list[dict[str, Any]] = [
        {"role": "user", "content": "What is the uptime and load?"},
    ]
    # Your loop here: send /api/chat, handle tool_calls, execute, append, repeat.
    ...


if __name__ == "__main__":
    print(run())
```

**Acceptance criteria:**
- The loop terminates: the model produces a final answer referencing the uptime data.
- The message history (printed at the end) shows, in order: user, assistant-with-tool_calls, tool, assistant-final.
- No more than 5 iterations occur (add a cap and raise if exceeded).

**Hints:**
- Append the assistant message from the response (`resp["message"]`) verbatim to the history before appending the tool result — this is the verified pattern.
- The empty-parameters schema (`"parameters": {"type": "object", "properties": {}, "required": []}`) is valid.

**Estimated time:** 30 minutes.

---

## Exercise 01-14-2 — Schema and model in sync

**Statement:** For each of the three Ops Assistant tools (`parse_log_file`, `service_status`, `host_metrics`), write both the JSON Schema dict and the pydantic v2 args model. Then write a `pytest` test that verifies the two stay in sync: for each tool, generate `ArgsModel.model_json_schema()` and compare its `properties`, `required`, and `enum` constraints against the hand-written schema (ignoring pydantic-added keys like `title`).

**Acceptance criteria:**
- The test passes for all three tools: the hand-written schema's property names, types, required lists, and enums match the pydantic-generated schema.
- The comparison ignores keys pydantic adds automatically (`title`, `$defs`, `description` differences in phrasing).
- A comment explains why keeping the two in sync matters (the model sees the schema; your code validates with the model — divergence means the model requests arguments your validator rejects).

**Hints:**
- `Model.model_json_schema()` returns a dict; index `["properties"]` and `["required"]`.
- Compare set-of-keys and per-property `type`/`enum`, not the full nested structure.

**Estimated time:** 35 minutes.

---

## Exercise 01-14-3 — Debugging: the crashing loop

**Statement:** The starter code below crashes with a `KeyError` whenever the model sends arguments that do not exactly match the tool's signature — for example, omitting `pattern`, or sending `max_lines` as a string. Diagnose, then fix it so the loop self-heals instead of crashing.

**Starter code:**

```python
from typing import Any
import httpx

BASE = "http://localhost:11434"


def parse_log_file(path: str, pattern: str, max_lines: int) -> str:
    return f"(stub) matched 12 lines in {path} for {pattern!r}"


def execute_tool(name: str, raw_args: dict[str, Any]) -> str:
    if name == "parse_log_file":
        return parse_log_file(
            raw_args["path"], raw_args["pattern"], raw_args["max_lines"]
        )
    return f"unknown tool {name}"


def main() -> None:
    # Simulate two problematic model outputs.
    bad_call_1 = {"function": {"name": "parse_log_file", "arguments": {"path": "/var/log/syslog"}}}
    bad_call_2 = {"function": {"name": "parse_log_file",
                               "arguments": {"path": "/x", "pattern": "err", "max_lines": "10"}}}
    for call in (bad_call_1, bad_call_2):
        try:
            print(execute_tool(call["function"]["name"], call["function"]["arguments"]))
        except KeyError as e:
            print(f"CRASH: missing argument {e}")
```

**Tasks:**
1. Explain why the crash is a *protocol* failure waiting to happen in the real loop (a `KeyError` in your orchestrator kills the whole request).
2. Fix `execute_tool` using a pydantic model (`ParseLogArgs` with `pattern: str = Field(default="")` and `max_lines: int = Field(default=50, ge=1, le=500)`).
3. Verify the fix handles both bad calls by returning a *string* error message (the tool-result content), not raising.
4. Add the missing `max_lines`-as-string case: pydantic v2 coerces `"10"` to `10` — note in a comment whether that coercion is acceptable for your security posture, and how to disable it if not (hint: `model_config = ConfigDict(strict=True)`).

**Acceptance criteria:**
- `execute_tool` never raises for any malformed `raw_args` dict — it returns an error string.
- The comment on strict mode is present and takes a position.
- A `pytest` test feeds three malformed inputs and asserts string (not exception) outputs.

**Estimated time:** 35 minutes.

---

## Exercise 01-14-4 — Design: the fourth tool (RAG-backed)

**Statement:** Design `search_incidents`, the fourth tool of the Ops Assistant, backed by the RAG index from Chapter 01-12. Produce:

1. The JSON Schema (name, description including when-not-to-use, parameters with types, defaults, required).
2. The pydantic args model (with bounds: `k` between 1 and 10; `query` max length 500 characters via `Field(max_length=500)`).
3. The implementation sketch (a function signature and docstring describing how it queries the sqlite-backed vector store and formats results — you do not implement the store).
4. An injection-defense note: how the tool's output (retrieved incident text) is prevented from becoming an instruction to the model (delimiters, output cap, the read-only rule).
5. The token budget: estimated schema tokens + estimated per-call result tokens at k=3, against the 8k context budget.

**Expected deliverable:** `docs/search-incidents-design.md` plus `search_incidents.py` containing the schema, the pydantic model, and the stub implementation.

**Acceptance criteria:**
- The schema's description explicitly differentiates `search_incidents` from `parse_log_file` (historical incidents vs live logs).
- The pydantic model enforces `k` bounds and `query` max length.
- The token budget is computed and stated with the arithmetic shown.
- The injection-defense note names at least two concrete mitigations.

**Estimated time:** 40 minutes.

---

## Exercise 01-14-5 — Advanced: full two-stage Ops Assistant

**Statement:** Build the complete two-stage Ops Assistant from Example 2 of the lesson, with all three tools (`parse_log_file` with a real file, `service_status` shelling out to `systemctl is-active`, `host_metrics` reading `/proc/loadavg` or a stub). Requirements:

1. The tool loop with an iteration cap of 8 and a `ProtocolError` on exhaustion.
2. Pydantic validation on every tool call, with validation errors fed back as tool results.
3. A tool-result size bound: any tool output longer than 2,000 characters is truncated with a marker `"...[truncated, N chars total]"`.
4. A transcript logger: after each run, write the full message history to `transcripts/<timestamp>.json`.
5. Stage 2 with `format=IncidentReport.model_json_schema()` and `IncidentReport` containing `severity`, `affected_host`, `summary`, `actions_taken`.
6. A `--ask` CLI flag: `python ops_assistant.py --ask "Why is host-7 slow?"`.

**Acceptance criteria:**
- A run with a question about a service produces a typed `IncidentReport` printed as formatted output.
- The transcript file exists after the run and contains the complete, ordered message history including `tool_calls` and tool results.
- Feeding the model a bad argument (test by asking for a log pattern that triggers the bound) results in a validation-error tool message, not a crash.
- The loop cap is tested: a question designed to trigger repeated tool calls (e.g., "check every metric on every host repeatedly") hits the cap and raises `ProtocolError` with a clear message.

**Estimated time:** 60 minutes.

---

## Exercise 01-14-6 — Design: approval gate for a write tool

**Statement:** The academy's capstone rule states that write actions require explicit human approval. Design (do not implement) the approval gate for a hypothetical `restart_service` tool. Produce a design document specifying:

1. The two-phase tool protocol: phase 1 returns a *proposal* (tool result: "Proposed action: restart nginx on host-7. Reply APPROVE or REJECT."); phase 2 executes only on an explicit approval message from the human operator.
2. The message-flow diagram: how the approval round-trip appears in the `messages` history (which roles, which tool_name).
3. The failure modes: what happens if the model tries to approve itself (the approval must come from a human-authored message, not a model-authored one — how do you enforce that?), what happens on timeout, what happens on rejection.
4. The audit log: what is recorded for every proposal and every decision.

**Expected deliverable:** `docs/approval-gate-design.md` with the message-flow ASCII diagram and the four failure modes addressed.

**Acceptance criteria:**
- The design prevents the model from approving its own proposal (the enforcement mechanism is stated concretely — e.g., the orchestrator only accepts approval from the outer human-input channel, never from `message.content`).
- Timeout and rejection paths are specified with distinct outcomes.
- The audit log schema is defined (timestamp, proposed action, decision, decider).

**Estimated time:** 35 minutes.
