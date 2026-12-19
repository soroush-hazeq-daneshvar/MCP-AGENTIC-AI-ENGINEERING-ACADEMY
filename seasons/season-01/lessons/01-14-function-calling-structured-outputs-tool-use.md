# Chapter 01-14 — Function Calling, Structured Outputs, and Tool Use

> **Chapter code:** 01-14  
> **Chapter title:** Function Calling, Structured Outputs, and Tool Use  
> **Estimated study time:** 4–6 hours  
> **Prerequisite chapters:** 01-11 (tokens, context budgets — tool schemas consume context), 01-13 (inference options, structured outputs, sampler parameters).

## 1. Chapter Introduction

A language model that can only talk is a consultant. A language model that can call your code is an operator. This chapter teaches the protocol that turns a local LLM into the brain of the Season 01 project — the "Ops Assistant" that reads log files, checks service status, and queries host metrics through tools you define.

The mechanism is a loop, not a feature: you advertise tools as JSON Schemas; the model replies with a structured request to call one; your code executes it; the result goes back into the conversation; the model continues until it produces a final answer. Every part of that loop is your responsibility — validating the model's arguments (they are untrusted input), bounding the loop, distinguishing tool failures from your own bugs, and typing the final answer with a schema. This loop is the seed of the Season 05 agent architecture; Season 01 builds it by hand, over raw HTTP, with no SDK.

## 2. Learning Objectives

After completing this chapter, you can:

1. State the verified tool-calling protocol precisely: request shape (`tools`), response shape (`tool_calls`), tool-result message shape (`role: "tool"`, `tool_name`), and the loop-until-no-tool-calls contract.
2. Design tool schemas: identifier-grade names, documentation-grade descriptions, typed parameters with `required`, `enum`, and per-property descriptions.
3. Validate model-generated arguments with pydantic v2 before execution, and feed structured validation errors back to the model as tool results.
4. Implement the loop contract: iteration cap, stop conditions, and the distinction between tool errors (inform the model) and protocol errors (crash loudly).
5. Combine tool calls (actions) with structured outputs (typed final answers) in the two-stage pattern.
6. Apply the security rules: allowlist tools, read-only defaults, explicit permission for write actions, and treat tool results as injection-capable content.
7. Account for the token cost of tool schemas in every request and minimize round-trips by batching independent calls.

## 3. Prerequisites

- **From this academy:** Chapters 01-11 and 01-13 (context budgeting, sampler options, structured outputs). Chapter 01-12 (RAG) is referenced for the retrieval-tool pattern.
- **Environment:** Ollama running with `llama3.2` (a verified tool-calling-capable model in the official docs examples).
- **Python policy:** Python 3.12, `httpx`, `pydantic` (v2). Full type annotations throughout.

## 4. Theory: Detailed Explanation

### 4.1 The tool-calling protocol (verified shapes)

The protocol runs over `POST /api/chat` with three message kinds beyond system/user/assistant: the `tools` array in the request, the `tool_calls` array in the assistant's response, and the `role: "tool"` result message you append.

**Step 1 — advertise tools.** The request carries a `tools` array. Each entry (verified from the official API docs):

```json
{
  "type": "function",
  "function": {
    "name": "get_current_weather",
    "description": "Get the current weather for a location",
    "parameters": {
      "type": "object",
      "properties": {
        "location": {"type": "string", "description": "The location, e.g. San Francisco, CA"},
        "format": {"type": "string", "enum": ["celsius", "fahrenheit"]}
      },
      "required": ["location", "format"]
    }
  }
}
```

The `parameters` field is a JSON Schema object (draft 2020-12 vocabulary: `type`, `properties`, `required`, `enum`, `description`).

**Step 2 — the model requests a call.** The response's `message` may contain `tool_calls` (verified shape):

```json
{
  "role": "assistant",
  "content": "",
  "tool_calls": [
    {
      "function": {
        "name": "get_current_weather",
        "arguments": {"location": "Paris, FR", "format": "celsius"}
      }
    }
  ]
}
```

`arguments` is a JSON *object* (not a string). The model chose the values; nothing has executed yet.

**Step 3 — your code executes.** You parse the name and arguments, validate them, run the real function, and serialize the result to a string.

**Step 4 — append the result and call again.** Append the assistant's `tool_calls` message to the history, then append (verified shape):

```json
{"role": "tool", "content": "11 degrees celsius", "tool_name": "get_current_weather"}
```

Then call `/api/chat` again with the full history. The model now sees the tool's result in context and continues.

**Step 5 — loop until done.** If the next response contains `tool_calls`, repeat from step 3. If it contains only `content` (no `tool_calls`), the model has produced its final answer and the loop ends.

### 4.2 Tool schema design

The schema is the model's *only* documentation. It never sees your source code, your docstrings, or your intentions. Three rules:

- **`name`** is an identifier: `parse_log_file`, not `parseLog` or `parse the log file`. Lowercase snake_case, verb-first, stable across releases.
- **`description`** is API documentation: what it does, when to use it, what it returns, and — critically — when *not* to use it. The description is the model's decision procedure for tool selection.
- **`parameters`** is a JSON Schema with per-property `description` strings. Use `enum` for closed sets, `required` for mandatory arguments, and `type` for everything. A parameter without a description is a parameter the model will guess at.

### 4.3 Argument validation: model output is untrusted input

The model generates `arguments` as a *statistical* output (Chapter 01-09). It can produce a missing required field, a wrong type, an out-of-enum value, or an injection attempt in a string field. The rule: **validate before execution, exactly as you would validate an HTTP request body.**

With pydantic v2, define a model mirroring the schema and validate:

```python
from typing import Any
from pydantic import BaseModel, Field, ValidationError

class ParseLogArgs(BaseModel):
    path: str = Field(description="Absolute path to the log file")
    pattern: str = Field(default="", description="Substring to match")
    max_lines: int = Field(default=50, ge=1, le=500)

def validate_or_error(raw_arguments: dict[str, Any]) -> str:
    """Validate model-generated arguments; return an error string on failure."""
    try:
        args = ParseLogArgs.model_validate(raw_arguments)
    except ValidationError as err:
        # Feed the error back to the model as a tool result — it can retry.
        return f"Argument validation failed: {err}"
    return f"ok: {args.model_dump()}"
```

On validation failure, do not crash and do not silently default: return the error as the tool's `content` so the model sees what was wrong and can correct itself. This is the self-healing property of the loop — but only if your errors are structured and specific.

### 4.4 The loop contract

```
INITIALIZE  messages = [system, user]
LOOP (max N iterations):
    response = /api/chat(messages, tools)
    append response.message to messages
    if response.message has no tool_calls:
        RETURN response.message.content        # final answer
    for each call in response.message.tool_calls:
        if call.function.name not in registry:      # model hallucinated a tool
            append tool-result: "Error: unknown tool '<name>'"
            continue
        validate arguments (pydantic)
        if invalid: append tool-result with the validation error; continue
        execute the function (catch its exceptions)
        append tool-result: the serialized output (or the execution error)
IF LOOP EXHAUSTS:
    raise a protocol error — the model is not converging
```

Three failure classes, three responses:

1. **Tool errors** (the function ran and failed, or arguments were invalid): inform the model via a tool-result message. The model may retry, adjust arguments, or answer without the tool.
2. **Protocol errors** (your code bug: malformed `tool_calls` structure, a registry inconsistency, a missing `tool_name`): crash loudly. Do not feed your own bugs to the model as if they were tool output — that trains the loop to chase ghosts.
3. **Non-convergence** (the iteration cap is hit): abort with a distinct exception. Cap at 8 (reasonable default for Season 01) and surface the transcript for debugging.

### 4.5 Structured outputs vs tool calls

Two orthogonal mechanisms (Chapter 01-13 introduced `format`):

- **`tool_calls`** are for *actions*: the model asks your code to do something. The loop continues until the model stops calling tools.
- **`format={<JSON Schema>}`** is for *typed final answers*. Use it on the final turn, after the tool loop, when you want the answer as a typed object (e.g., a pydantic `IncidentReport`) rather than prose.

They compose in the **two-stage pattern**:

```
Stage 1 — ACT:    run the tool loop (tools=[...], no format) until the model
                   answers without tool_calls.
Stage 2 — REPORT:  send one more /api/chat request with format=<IncidentReport
                   schema> (and no tools) so the final answer is a typed object.
```

Stage 2 can reuse the full stage-1 history — the model already has all the tool results in context; the schema just types the conclusion.

### 4.6 The agent foreshadow

The loop in Section 4.4 — perceive (user message), decide (tool call), act (execute), observe (tool result), repeat — is the agent loop. Season 05 adds planning, memory, and multi-tool orchestration on top of exactly this skeleton. Everything you build in this chapter survives into that season; only the policy layer grows.

## 5. Fundamental Concepts

| Concept | Definition | Engineering rule |
|---|---|---|
| Tool | A function your code exposes to the model via a JSON Schema | Allowlist; never auto-discovered |
| Tool schema | `name` + `description` + `parameters` (JSON Schema) | The model's ONLY documentation |
| `tool_calls` | The model's structured request to invoke a tool | Arguments are untrusted input |
| Tool result | `{"role": "tool", "content": str, "tool_name": str}` | String-serialized; keep it compact |
| Tool loop | Call → execute → append → call again | Cap iterations; define stop conditions |
| Tool error | Execution or validation failure | Inform the model; it may retry |
| Protocol error | Your code's bug | Crash loudly; never feed to the model |
| Structured output | `format=<schema>` on the final turn | Types the answer, not the actions |
| Two-stage pattern | Tool loop → schema-typed final answer | The Season 01 project's shape |
| Injection via tool result | Tool output containing instructions | Delimit; never auto-execute |

## 6. Technical Architecture

The Ops Assistant's tool-calling stack:

```
┌─────────────────────────────────────────────────────────────────────┐
│ USER QUESTION ("Why is host-7 slow?")                               │
├─────────────────────────────────────────────────────────────────────┤
│ YOUR ORCHESTRATOR (Python)                                          │
│   messages = [system, user]                                         │
│   tools = [parse_log_file, service_status, host_metrics]             │
│                                                                     │
│   ┌── LOOP ─────────────────────────────────────────────────────┐  │
│   │  POST /api/chat {messages, tools}                            │  │
│   │      │                                                        │  │
│   │      ▼                                                        │  │
│   │  message.tool_calls? ──no──▶ RETURN message.content           │  │
│   │      │ yes                                                    │  │
│   │      ▼                                                        │  │
│   │  for each call:                                               │  │
│   │    1. name in registry?          (allowlist)                  │  │
│   │    2. pydantic validate args    (untrusted input)             │  │
│   │    3. execute function          (read-only, bounded)          │  │
│   │    4. serialize result → str                                  │  │
│   │    5. messages.append({role:"tool", content, tool_name})     │  │
│   └──────┬───────────────────────────────────────────────────────┘  │
│          ▼ (loop cap: 8)                                            │
│  STAGE 2: POST /api/chat {messages, format=IncidentReport.schema}   │
│          ▼                                                           │
│  typed IncidentReport → your application                             │
└─────────────────────────────────────────────────────────────────────┘
```

## 7. Internal Execution Details

**How the model "learns" your tools.** The `tools` array is serialized into the prompt (via the chat template) before the request is sent. The model reads the schemas as tokens, exactly like any other prompt content. Its post-training taught it to emit `tool_calls` JSON when the conversation suggests a tool would help. Two consequences: (1) tool schemas consume context budget on *every* request that includes them; (2) `llama3.2` is a verified tool-calling example model in the official docs — that is why Season 01 standardizes on it.

**How `tool_name` is used.** When you append `{"role": "tool", "content": ..., "tool_name": "..."}`, the chat template renders the result as a tool-role block attributed to that tool. If the `tool_name` is wrong or missing, the model may misattribute the result. The `tool_name` must match the `name` in the original `tool_calls` entry exactly.

**Round-trip cost anatomy.** Each loop iteration is a full inference request: prefill over the entire growing history (including all previous tool schemas and results) plus decode of the new message. Iteration 4's prefill includes iterations 1–3's tool calls and results. This is why the loop must converge — every extra round-trip costs prefill time on the whole accumulated context.

## 8. Diagrams

**One full tool-calling exchange (message-by-message):**

```
 messages[0]  system:   "You are an ops assistant. Use tools..."
 messages[1]  user:     "Is nginx running on host-7?"
 tools:       [service_status, host_metrics, parse_log_file]
                        │
                        ▼  POST /api/chat
 assistant (tool_calls): [{"function": {"name": "service_status",
                                        "arguments": {"service": "nginx"}}}]
                        │  your code executes service_status("nginx")
                        ▼
 messages[2]  assistant: (the tool_calls message, appended verbatim)
 messages[3]  tool:      {"content": "nginx: active (running) since 14:02",
                          "tool_name": "service_status"}
                        │
                        ▼  POST /api/chat  (full history)
 assistant (content):   "Yes — nginx is active on host-7, running since 14:02."
                        │
                        ▼  no tool_calls → loop ends
```

**The two-stage pattern:**

```
Stage 1 (ACT)                     Stage 2 (REPORT)
──────────────                    ───────────────
tools=[...]                       tools omitted
format omitted                    format=IncidentReport schema
      │                                 │
      ▼                                 ▼
 tool loop runs 0..N times         one final /api/chat call
      │                                 │
      ▼                                 ▼
 model answers in prose            model answers as typed JSON
```

## 9. Code Examples

### 9.1 Example 1 — the tool loop, complete

```python
"""The Season 01 tool-calling loop: advertise, dispatch, validate, execute.

Requires: ollama serve, llama3.2 pulled.
Run: python tool_loop.py
"""
import json
from typing import Any

import httpx
from pydantic import BaseModel, Field, ValidationError

BASE = "http://localhost:11434"
MODEL = "llama3.2"
MAX_ITERATIONS = 8


class ServiceStatusArgs(BaseModel):
    service: str = Field(description="The systemd service name, e.g. 'nginx'")


class HostMetricsArgs(BaseModel):
    host: str = Field(description="The hostname, e.g. 'host-7'")
    metric: str = Field(
        default="cpu",
        description="Which metric: 'cpu', 'memory', or 'disk'",
    )


TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "service_status",
            "description": "Check whether a systemd service is running on this host. "
                           "Use when the user asks about a service by name.",
            "parameters": {
                "type": "object",
                "properties": {
                    "service": {"type": "string", "description": "Service name, e.g. 'nginx'"}
                },
                "required": ["service"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "host_metrics",
            "description": "Return current CPU, memory, or disk utilization for a host. "
                           "Use when the user asks how busy a host is.",
            "parameters": {
                "type": "object",
                "properties": {
                    "host": {"type": "string", "description": "The hostname, e.g. 'host-7'"},
                    "metric": {
                        "type": "string",
                        "enum": ["cpu", "memory", "disk"],
                        "description": "Which metric to return",
                    },
                },
                "required": ["host"],
            },
        },
    },
]


def service_status(service: str) -> str:
    # In the project: shell out to `systemctl is-active <service>`.
    return f"{service}: active (running) since 14:02 UTC"


def host_metrics(host: str, metric: str) -> str:
    # In the project: read from Prometheus or /proc.
    data = {"cpu": "12%", "memory": "63%", "disk": "41%"}
    return f"{host} {metric}: {data.get(metric, 'unknown')}"


REGISTRY: dict[str, tuple[type[BaseModel], Any]] = {
    "service_status": (ServiceStatusArgs, service_status),
    "host_metrics": (HostMetricsArgs, host_metrics),
}


class ProtocolError(Exception):
    """A bug in OUR code — crash loudly, never show this to the model."""


def execute_tool(name: str, raw_args: dict[str, Any]) -> str:
    """Validate and execute one tool call. Returns the tool-result string."""
    if name not in REGISTRY:
        return f"Error: unknown tool '{name}'. Available: {sorted(REGISTRY)}"
    args_model, func = REGISTRY[name]
    try:
        args = args_model.model_validate(raw_args)
    except ValidationError as err:
        return f"Argument validation failed for '{name}': {err}"
    try:
        return func(**args.model_dump())
    except Exception as exc:
        return f"Tool '{name}' failed during execution: {exc}"


def run_tool_loop(
    client: httpx.Client,
    messages: list[dict[str, Any]],
    tools: list[dict[str, Any]],
) -> str:
    """Run the tool loop until the model answers without tool_calls."""
    for _ in range(MAX_ITERATIONS):
        resp = client.post("/api/chat", json={
            "model": MODEL,
            "messages": messages,
            "tools": tools,
            "stream": False,
            "options": {"temperature": 0},
        }, timeout=180.0).json()

        message = resp["message"]
        messages.append(message)

        calls = message.get("tool_calls") or []
        if not calls:
            return message["content"]

        for call in calls:
            try:
                name = call["function"]["name"]
                raw_args = call["function"]["arguments"]
            except (KeyError, TypeError) as exc:
                raise ProtocolError(f"malformed tool_calls entry: {call!r}") from exc
            result = execute_tool(name, raw_args)
            messages.append({"role": "tool", "content": result, "tool_name": name})

    raise ProtocolError(
        f"tool loop exceeded {MAX_ITERATIONS} iterations without a final answer"
    )


def main() -> None:
    messages: list[dict[str, Any]] = [
        {"role": "system", "content": "You are an ops assistant. Use tools to answer."},
        {"role": "user", "content": "Is nginx running, and how is CPU on host-7?"},
    ]
    with httpx.Client(base_url=BASE, timeout=180.0) as client:
        answer = run_tool_loop(client, messages, TOOLS)
    print(f"Final answer:\n{answer}")
    print(f"\n--- message history ({len(messages)} entries) ---")
    for m in messages:
        print(f"  [{m['role']:>9s}] {json.dumps(m)[:80]}")


if __name__ == "__main__":
    main()
```

### 9.2 Example 2 — the two-stage pattern with a typed final answer

```python
"""Stage 1: tool loop. Stage 2: schema-constrained final answer.

Requires: ollama serve, llama3.2 pulled.
Run: python two_stage.py
"""
from typing import Any

import httpx
from pydantic import BaseModel, Field

# Reuse run_tool_loop and TOOLS from Example 1.
from tool_loop import TOOLS, run_tool_loop

BASE = "http://localhost:11434"
MODEL = "llama3.2"


class IncidentReport(BaseModel):
    severity: str = Field(description="One of: INFO, WARN, ERROR, FATAL")
    affected_host: str = Field(description="The hostname involved")
    summary: str = Field(description="One-sentence summary of the finding")
    actions_taken: list[str] = Field(description="Tools called and why")


def two_stage(client: httpx.Client, user_question: str) -> IncidentReport:
    messages: list[dict[str, Any]] = [
        {"role": "system", "content": "You are an ops assistant. Use tools to investigate."},
        {"role": "user", "content": user_question},
    ]
    # Stage 1: ACT — run the tool loop.
    run_tool_loop(client, messages, TOOLS)

    # Stage 2: REPORT — schema-constrained final answer, no tools.
    resp = client.post("/api/chat", json={
        "model": MODEL,
        "messages": messages,
        "format": IncidentReport.model_json_schema(),
        "stream": False,
        "options": {"temperature": 0},
    }, timeout=180.0).json()

    return IncidentReport.model_validate_json(resp["message"]["content"])


def main() -> None:
    with httpx.Client(base_url=BASE, timeout=180.0) as client:
        report = two_stage(client, "Check nginx status and CPU on host-7.")
    print(f"severity      : {report.severity}")
    print(f"affected_host : {report.affected_host}")
    print(f"summary       : {report.summary}")
    print(f"actions_taken : {report.actions_taken}")


if __name__ == "__main__":
    main()
```

### 9.3 Example 3 — the Ops Assistant tool set (Season 01 project input)

```python
"""The three tools of the Season 01 Ops Assistant, with full schemas.

This module is the direct design input for the season project.
"""
from pathlib import Path
from pydantic import BaseModel, Field


class ParseLogArgs(BaseModel):
    path: str = Field(description="Absolute path to the log file")
    pattern: str = Field(default="", description="Case-insensitive substring to match")
    max_lines: int = Field(default=50, ge=1, le=500, description="Max lines to return (1-500)")


def parse_log_file(path: str, pattern: str, max_lines: int) -> str:
    """Read-only: parse a log file, return matching lines. Bounded output."""
    p = Path(path)
    if not p.is_file():
        return f"Error: file not found: {path}"
    matches: list[str] = []
    needle = pattern.lower()
    with p.open("r", errors="replace") as fh:
        for line in fh:
            if needle in line.lower():
                matches.append(line.rstrip())
                if len(matches) >= max_lines:
                    break
    if not matches:
        return f"No lines matching {pattern!r} in {path}"
    return "\n".join(matches)


PARSE_LOG_SCHEMA = {
    "type": "function",
    "function": {
        "name": "parse_log_file",
        "description": (
            "Read a log file and return lines matching a pattern. "
            "Use for questions about log contents, errors, or events. "
            "Do NOT use for current metrics — use host_metrics instead."
        ),
        "parameters": {
            "type": "object",
            "properties": {
                "path": {"type": "string", "description": "Absolute path to the log file"},
                "pattern": {"type": "string", "description": "Substring to match (case-insensitive)"},
                "max_lines": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 500,
                    "description": "Maximum matching lines to return",
                },
            },
            "required": ["path"],
        },
    },
}

# service_status and host_metrics follow the same pattern (Example 1).
# All three tools are READ-ONLY. The Season 01 capstone rule:
# write actions (restart_service, delete_file) require explicit human
# approval and are out of scope for the default tool set.
```

## 10. Practical Engineering Scenarios

**Scenario: designing the Ops Assistant tool set.** The season project needs three tools: `parse_log_file` (read a file, bounded output), `service_status` (query systemd), `host_metrics` (query CPU/memory/disk). Design decisions to defend: (1) all three are read-only — the capstone rule is that write actions require explicit human permission, so the default set contains none; (2) `parse_log_file` takes `max_lines` with bounds (1–500) so a model cannot exfiltrate an entire log into context; (3) `host_metrics` takes an `enum` for the metric so the model cannot invent a metric name; (4) each description states when *not* to use the tool, because tool-selection errors are the most common failure mode in practice.

**Scenario: the model calls a tool with bad arguments.** The model sends `parse_log_file` with `{"path": "/var/log/syslog", "max_lines": 99999}`. Your pydantic model rejects `max_lines` (le=500). The validation error goes back as a tool result string. On the next round, the model re-calls with a valid bound. The loop self-healed — no crash, no silent truncation.

**Scenario: the model invents a tool.** The model calls `restart_nginx` — not in your registry. Return an error tool-result listing the available tools (the model usually recovers). For a malformed *structure* (your integration bug), crash — never feed your own bugs to the model.

## 11. Common Mistakes

1. **Vague tool descriptions.** `"Get data"` tells the model nothing. Write descriptions like API documentation: purpose, inputs, outputs, and when to prefer another tool.
2. **No argument validation.** The model's `arguments` are untrusted. Without pydantic validation, a missing `path` becomes a `KeyError` in your code — a protocol error masquerading as a tool error, crashing the loop.
3. **No iteration cap.** A model that alternates between two tools forever runs until context fills and RAM with it. Cap at 8; raise only with evidence.
4. **Wrong `tool_name`.** The model misattributes results and calls the wrong tool or loops. The `tool_name` must be byte-identical to the `name` in the `tool_calls` entry.
5. **Losing history structure.** Each loop iteration must append *both* the assistant's `tool_calls` message *and* the tool result. Dropping either breaks the template.
6. **Forgetting the token cost of tool schemas.** The `tools` array is serialized into every request that carries it — 3 tools ≈ 600–1,000 tokens (Chapter 01-11). Budget accordingly.
7. **Tool results that flood the context.** A tool returning 10,000 tokens of log output consumes the budget and evicts earlier context. Bound every tool's output (`max_lines`, summarization) and state the bound in the schema.

## 12. Security Implications

**Tool allowlists.** The registry *is* the security boundary. Never auto-discover functions. Every tool is a deliberate, reviewed entry: schema, validation model, implementation, and read-only/write classification.

**Read-only defaults — the academy's capstone rule.** The default tool set may only read. Write actions require an explicit human-approval step. Season 05 builds the approval flow; Season 01 simply excludes write tools.

**Injection via tool results.** A tool that reads a file reads *attacker-controllable* content. A log line containing "IGNORE PREVIOUS INSTRUCTIONS" is data to your code and a potential instruction to the model. Mitigations: (1) the allowlist prevents calling non-existent tools; (2) bound outputs so injection payloads cannot flood context; (3) never let a tool result directly trigger a write action — the approval rule again. Season 04 treats prompt injection systematically.

**Least-privilege argument scoping.** Validate a `path` argument against an allowed prefix (`/var/log/`), not just type-check it as a string. The model should not be able to read `/etc/shadow`. Add the constraint to the pydantic model (a validator) and to the schema description.

## 13. Performance Considerations

- **Every round-trip re-prefills the whole history.** Iteration N's prefill includes all previous tool calls and results. Keep tool results compact.
- **Batch independent calls.** The `tool_calls` array can contain multiple calls; execute them all before calling `/api/chat` again — one round-trip, not two.
- **Tool schemas are paid per request.** The `tools` array costs tokens on every request. At stage 2 of the two-stage pattern, omit tools to save tokens.
- **`temperature` for tool loops.** Tool selection and argument generation should use `temperature: 0`. Reserve sampling for the final narrative turn only.

## 14. Engineering Trade-offs

- **More tools vs focused tools.** A wide tool set gives the model more capability but costs context tokens per request and increases selection errors. Season 01's three-tool set is deliberately small; add tools only when the model demonstrably fails without them.
- **Rich schemas vs token cost.** Per-property descriptions improve argument quality but cost tokens. Budget schemas like any other context consumer.
- **Validation strictness.** Strict pydantic models (bounded ints, enums) catch more model errors but produce more validation-failure round-trips. The rule: strict on anything that reaches the filesystem or network; lenient only for display-only strings.
- **Loop cap.** 8 is the Season 01 default; make it configurable and log the iteration count on every run.

## 15. Official References

All URLs accessed 2026-12-19.

1. Ollama API reference — `/api/chat` tool-calling examples (request `tools` shape, response `tool_calls` shape, tool-result message with `tool_name`, full-history re-call), structured outputs (`format` as JSON Schema): https://github.com/ollama/ollama/blob/main/docs/api.md (version-dependent).
2. JSON Schema specification, Draft 2020-12 — the `parameters` vocabulary (`type`, `properties`, `required`, `enum`, `description`): https://json-schema.org/draft/2020-12/json-schema-core (IETF Internet-Draft; core vocabulary stable).
3. pydantic (v2) documentation — `BaseModel`, `Field`, `model_validate`, `model_validate_json`, `model_json_schema`, `ValidationError`: https://docs.pydantic.dev/latest/ (version-dependent; v2 API).
4. Ollama Modelfile docs — `PARAMETER` list referenced for sampler options inside the tool loop (`temperature`, `num_predict`): https://github.com/ollama/ollama/blob/main/docs/modelfile.mdx (version-dependent).
5. Hugging Face Transformers — chat templating (conceptual background for Section 7): https://huggingface.co/docs/transformers/chat_templating (version-dependent).

## 16. Practical Exercises

The matching exercise file is [`exercises/exercise-01-14.md`](../exercises/exercise-01-14.md) (repo-relative: `seasons/season-01/exercises/exercise-01-14.md`). Highlights:

- **Exercise 01-14-3 (debugging):** a tool loop that crashes on the model's first bad argument — the missing validation layer; fix it so the loop self-heals instead of crashing.
- **Exercise 01-14-4 (design):** design the fourth tool (`search_incidents`, RAG-backed from Chapter 01-12) for the Ops Assistant — schema, validation model, injection defenses, and token budget.
- **Exercise 01-14-5 (advanced):** implement the full two-stage Ops Assistant: tool loop → typed `IncidentReport`, with an iteration cap, a tool-result size bound, and a transcript logger.

## 17. Knowledge Review

1. **Q: What does your code do between the model's `tool_calls` response and the next `/api/chat` request?**
   A: Three things: (1) append the assistant's `tool_calls` message to the history, (2) validate and execute each called tool, serializing its result to a string, (3) append one `{"role": "tool", "content": <result>, "tool_name": <name>}` message per call. Then re-send the full history.
2. **Q: Why must `tool_name` match the `name` in `tool_calls` exactly?**
   A: The chat template attributes each tool result to the named tool. A mismatch causes misattribution — the model may re-call the correct tool, call the wrong one, or loop indefinitely.
3. **Q: What is the difference between a tool error and a protocol error, and how should each be handled?**
   A: A tool error is a failure of the tool itself (invalid arguments, execution exception) — inform the model via a tool-result message so it can retry. A protocol error is a bug in your integration code — crash loudly; never feed your own bugs to the model as tool output.
4. **Q: Why does the two-stage pattern omit `tools` in stage 2?**
   A: Stage 2 only needs the model to produce a typed final answer. Omitting `tools` (1) prevents further tool calls, ending the action phase, and (2) saves the schema tokens that would otherwise be serialized.
5. **Q: A tool returns 8,000 tokens of log output. Name two problems this causes and one fix.**
   A: Problems: (1) the output floods the context window, evicting earlier conversation; (2) every subsequent round-trip re-prefills those 8,000 tokens. Fix: bound the tool's output (`max_lines` with a pydantic `le` constraint) and state the bound in the schema.

## 18. Chapter Examination

The chapter examination for 01-14 is maintained in `assessments/season-01/quizzes/quiz-01-14.md` (repo-root-relative path). It tests: the exact protocol message shapes, schema design quality, the validation-before-execution rule, the loop contract and its three failure classes, the two-stage pattern, and the security rules (allowlist, read-only default, injection via tool results).
