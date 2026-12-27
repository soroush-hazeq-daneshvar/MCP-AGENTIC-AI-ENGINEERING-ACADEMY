# Chapter 05-04 — Tool Selection and Task Decomposition

```yaml
chapter_code: "05-04"
title: "Tool Selection and Task Decomposition"
season: "Season 05 — Agentic AI Fundamentals and Principles"
estimated_time: "5–6 hours"
prerequisites:
  - "Chapters 05-01..05-03 (the anatomy and the instrumented loop the selection happens in)"
  - "Season 02 lesson 02-05 (tool definitions: descriptions as the model's only documentation; the annotations-untrusted Warning)"
  - "Season 01 lesson 01-14 (the repair loop: validate → refuse with a structured error → the model corrects)"
  - "Season 01 lesson 01-06 (bounded concurrency — the semaphore governor)"
  - "Season 03 season project (linux-ops-mcp, monitoring-mcp) and the fleet-client bridge"
runtime: "Python 3.12, httpx against the Ollama HTTP API, pydantic v2, pytest; the fleet bridge is raw JSON-RPC (Season 02 protocol)"
exercise_file: "exercises/exercise-05-04.md"
quiz_file: "assessments/season-05/quizzes/quiz-05-04.md"
doc_verification_date: "2026-12-26"
```

## 1. Chapter Introduction

An agent is a model plus an environment, and the interface between them is the tool set. This chapter is about the two decisions that interface drives: **selection** — which tool the model calls next, with which arguments — and **decomposition** — how a goal becomes a sequence of calls. Both decisions are the model's (that is what makes the system an agent, per 05-01); both are *shaped* entirely by artifacts you own: the tool descriptions, the schemas, the allowlist, and the loop's feedback paths.

The chapter's thesis is a restatement of Season 02-05, promoted agent-side: **the description is the model's only API.** The model never sees your handler code, your docstrings, or your intentions. It sees the `description` strings and the JSON Schemas in the `tools` array — and from exactly that material it performs selection and argument synthesis. Write the descriptions like the load-bearing documentation they are, and selection quality is an engineering property you can review. Write them like comments, and selection quality is a hope.

On the decomposition side, the patterns are few and old — sequential, parallel fan-out, conditional branching — but their *ownership* is the new fact: the model decomposes by proposing calls, and your loop realizes the decomposition under the governors (01-06) and the gates (04-08). We close with the allowlist read as what it truly is: the agent's **capability envelope** — the set of branches that exist (05-01), the bound on what any steering, hostile or accidental, can reach.

## 2. Learning Objectives

After completing this chapter you can:

1. Apply the description-as-API doctrine: author tool descriptions that carry purpose, inputs, outputs, *and* when-not-to-use — and defend each clause as a selection signal.
2. Implement the three decomposition patterns agent-side — sequential, parallel fan-out under a semaphore governor, conditional branching — and state where each pattern's decisions live (model vs loop).
3. Diagnose and mitigate the three selection failure modes: over-selection (cost and disclosure), under-selection (ungrounded conclusions), and hallucinated arguments (the generalized repair loop).
4. Implement the repair loop as a control system: validate → refuse with a structured error → the model corrects — with repetition detection so a stuck repair loop trips 05-03's failure threshold.
5. Treat the allowlist as the capability envelope: per-task trimming, deterministic rendering, and the catalog-fingerprint discipline (04-05) applied to the agent's own registry.
6. Wire the agent's tools to the Season 03/04 fleet servers through the raw JSON-RPC bridge, with per-request `_meta` per the Season 02 protocol.

## 3. Prerequisites

- **Chapters 05-01..05-03**: the anatomy, the four components, the instrumented loop. Selection happens in REASON; execution in ACT; the failure streak is already watching.
- **Season 02, lesson 02-05** (`seasons/season-02/lessons/02-05-tools.md`): the tool-definition surface (`name`, `description`, `inputSchema`), the two error channels, deterministic ordering, and the annotations Warning.
- **Season 01, lesson 01-14** (`seasons/season-01/lessons/01-14-function-calling-structured-outputs-tool-use.md`): argument validation and the error-feedback path this chapter generalizes; batching independent calls.
- **Season 01, lesson 01-06** (`seasons/season-01/lessons/01-06-python-asyncio-engineering.md`): the semaphore-bounded concurrency pattern — the fan-out governor.
- **Season 03 season project**: `seasons/season-03/season-project/linux-ops-mcp/` and `monitoring-mcp/` (the fleet servers), `seasons/season-03/season-project/fleet-client/` (the routing client). The agent's tools call *these* servers.
- **Environment**: Python 3.12, `httpx`, `pydantic` v2, `pytest`. Offline by default; the bridge is raw JSON-RPC per the Season 02 protocol.

## 4. Theory: Detailed Explanation

### 4.1 The description is the selection signal

When the model decides "next I should call `service_status`", what did it actually read? The serialized `tools` array: names, descriptions, parameter schemas. Nothing else. Three clauses make a description do its job:

1. **Purpose, stated operationally.** "Check whether a systemd service is running on this host" — a sentence the model can match against its current need.
2. **The boundary against neighbors.** The most valuable clause is *when not to use it*: "Do NOT use for current metrics — use host_metrics instead." Selection errors are usually *confusions between similar tools*; the disambiguation belongs in the descriptions, stated from both sides.
3. **Argument contracts inline.** Per-property descriptions with formats, examples, and bounds ("absolute path under /var/log"; "one of cpu|memory|disk"). The schema constrains the *type*; the description constrains the *value* — and both are what the model reads before synthesizing arguments.

The doctrine has a security corollary from 02-05: descriptions are also *injection surface* — a poisoned catalog steers without invocation. The agent-side discipline (04-05's fingerprint control, applied to your own registry in §4.4) covers drift; the deeper point stands: the description is trusted only as far as the registry review that approved it.

### 4.2 Decomposition: three patterns, two owners

A goal becomes calls through exactly three patterns, and each pattern splits its decisions between the model and your loop:

**Sequential.** Each call's arguments depend on a prior observation: `parse_log_file` reveals a failing service name, which becomes `service_status`'s argument. The *dependency* is discovered by the model from observations — that is the open-endedness agents exist for. The *order of execution* is trivially the proposal order; your loop already guarantees it.

**Parallel fan-out.** Independent reads batch into one response — the model proposes several `tool_calls` at once (verified shape, 01-14 §13) — and your loop executes them concurrently under a governor: a semaphore capping in-flight tool executions (the 01-06 pattern, applied to the agent's own tool calls), plus the per-call timeout from 05-02. One REASON round-trip, N bounded ACTs: this is the cheapest iteration shape the loop has. The governor matters even with three tools: a fleet sweep the model decides to fan out over twenty hosts must not open twenty simultaneous bridge connections.

**Conditional branching.** Observe, then choose a branch from the evidence: metrics healthy → read logs; metrics hot → check the specific service. The *branch decision* is the model's (this is the agent property); the *branch set* is your envelope. Conditional decomposition is where agents earn their keep over pipelines — and where over-selection risk concentrates (the model exploring branches it does not need).

The patterns compose: a real diagnosis is usually fan-out (gather the independent facts) → sequential (follow the dependent lead) → branch (conclude). Your loop does not need to know which pattern is in play — it needs to execute *any* proposal sequence safely, which is exactly what the boundary guarantees.

### 4.3 The selection failure modes

**Over-selection** — the model calls tools it does not need. Cost: round-trips, schema tokens, prefill growth. Risk: every call is a disclosure event — a read pulls data into context (04-05's channel), and the audit chain grows. Mitigations: the when-not-to-use clauses; per-task envelope trimming (a task about logs does not need `top_hosts` in the array); and the loop's own instrumentation — over-selection shows up in the transcript as a calls-per-run rate you can review.

**Under-selection** — the model *concludes without the evidence*. It answers "nginx is probably fine" having called nothing. This is the more dangerous mode, because it produces confident, ungrounded output — the failure the Season 01 system prompt targets with its first rule: *ground every statement in tool output; if you did not read it in a tool result, say so.* Structural mitigation: make the needed tool *available and findable* (envelope design), and keep the grounding rule in the reasoner's steering — while remembering it is steering, not control (04-05); the deterministic half is the report schema's evidence fields, which force citations of tool results.

**Hallucinated arguments** — wrong types, missing required fields, invented values, `max_lines: 99999`. The Season 01-14 repair loop, generalized as a control cycle:

```
validate (pydantic) → refuse (structured ToolError: code + message)
                    → the model reads the refusal and corrects
                    → repeat, bounded by the failure threshold (05-03)
```

Three properties make the repair loop a *control* rather than a courtesy: the refusal is *specific* (pydantic's message names the field and the violated constraint); the refusal arrives in the same envelope as any result (the model always sees it); and the repetition is *bounded* (three consecutive failures trip `FAILURE_THRESHOLD` — a stuck repair loop is a stopped, recorded run, not an infinite one). A fourth failure mode rides along: **hallucinated tool names** — the `unknown_tool` feedback path, which doubles as an envelope probe detector (a model proposing tools that do not exist deserves a transcript flag, not just a retry).

### 4.4 The allowlist as the capability envelope

Read the registry with 05-01's lens: the registry's keys are the branch set; the model's authority ends at the envelope's edge. Three properties turn that observation into engineering:

1. **Injected instructions cannot invoke tools that do not exist** (01-14/04-05). The allowlist is the reason prompt injection has a *bounded* blast radius: steering can propose, but the dispatcher only resolves registered names. Every tool you decline to register is an attack surface that cannot be reached by any prompt, ever.
2. **Per-task trimming is envelope engineering.** The `tools` array is a per-request choice, not a constant. A diagnosis task needs three tools; the same agent asked to summarize an incident needs one. Trimming shrinks the selection space (fewer confusions), the token bill (schemas are paid per request), and the disclosure surface (a description in context is itself information).
3. **The registry is a reviewed artifact with drift detection.** 04-05's catalog-fingerprint control applies to your own registry: hash the definitions (name + description + schema per tool), persist the approved hash, re-verify at run start, alert on change. Your own tooling is not exempt from the rug pull — a CI step that rewrites descriptions silently changes the model's selection policy.

When the tools live on the fleet servers (Season 03/04), the envelope is *composed*: your registry's handlers wrap bridge calls (`tools/call` over the Season 02 JSON-RPC protocol, per-request `_meta`), and the envelope you render is the union you *chose* to expose — not whatever `tools/list` returned. The bridge reports; your registry decides. A tool that vanished from a server surfaces as an `unknown_tool`-class feedback at call time, and the fingerprint check catches it at start.

## 5. Fundamental Concepts

| Concept | Definition | Engineering rule |
|---|---|---|
| Selection signal | The `description` + schema — everything the model reads to choose | Review descriptions like API contracts, not comments |
| When-not-to-use clause | The disambiguation line in a description | Present from both sides of every confusable pair |
| Sequential decomposition | Args depend on prior observations | Model owns the dependency; loop owns the order |
| Parallel fan-out | Independent calls batched in one response, executed concurrently | One REASON, N governed ACTs — the cheapest iteration |
| Governor | Semaphore cap on in-flight tool executions (01-06) | A fan-out must not open an unbounded bridge |
| Over-selection | Calls that are not needed | Trim the envelope; watch calls-per-run in the transcript |
| Under-selection | Conclusions without evidence | Grounding rule (steering) + evidence fields (schema) |
| Repair loop | validate → refuse (structured) → correct → bound | Specific refusals; the threshold bounds the cycle |
| Capability envelope | The registry's keys — the branch set that exists | Declined tools are unreachable, by any steering |
| Envelope trimming | Per-task `tools` arrays | Fewer confusions, fewer tokens, less disclosure |
| Registry fingerprint | 04-05's hash-of-definitions, applied to your own registry | Silent description edits are selection-policy changes |

## 6. Technical Architecture

```
              THE SELECTION/EXECUTION SURFACE OF THE AGENT

  YOUR REGISTRY (the envelope)               THE MODEL (in REASON)
  ┌────────────────────────────┐             ┌─────────────────────────┐
  │ service_status  read_only  │   schemas   │  reads: names,          │
  │ host_metrics    read_only  │ ──────────► │  descriptions,          │
  │ parse_log_file  read_only  │  rendered   │  parameter schemas      │
  │ top_hosts       read_only  │  per task   │                         │
  │ restart_service  WRITED ──►│── gate ───► │  proposes tool_calls    │
  └──────────┬─────────────────┘  (04-08)    │  (0..N per iteration)   │
             │ handlers                      └───────────┬─────────────┘
             ▼                                           │ proposals
  ┌─────────────────────────┐   validate → refuse → fix   │
  │ EXECUTOR (05-02)        │ ◄───────────────────────────┘
  │  governor: sem(N)       │
  │  timeout per call       │
  └──────────┬──────────────┘
             │ tools/call (raw JSON-RPC, per-request _meta — Season 02)
             ▼
  THE FLEET: linux-ops-mcp · monitoring-mcp · secure-monitoring-mcp
```

The two arrows out of the model are the whole story: schemas flow in (the envelope rendered per task), proposals flow out (bounded by the registry, realized by the executor, observed by the loop).

## 7. Internal Execution Details

**How a batched response becomes a governed fan-out.** The model's message carries three `tool_calls`. The runtime iterates them in proposal order, wraps each in `executor.execute(name, args)`, and gathers the coroutines under a semaphore. Results are appended **in proposal order** regardless of completion order — the chat template's result attribution is positional-by-`tool_name`, and a history that reads "call 3's result before call 2's" is a bookkeeping hazard the model does not need. Each result is shaped by the observer before appending; the call ids are assigned at *append* time, so provenance marks match the order the model will read.

**How the repair loop's refusals are worded.** The difference between a correction and a loop is specificity. `invalid_arguments: parse_log_file: max_lines: Input should be less than or equal to 500` tells the model the field, the constraint, and the fix. Compare `error: bad request`, which the model can only retry blind. The pydantic error text is the payload; the executor wraps it with the tool name and the error code — structured, schema-validated (the Season 01 `ToolError` pattern), and cheap.

**How envelope trimming interacts with the two-stage finish.** The final-answer call omits `tools` entirely (01-14). Trimming generalizes that: the array is a per-iteration choice, and the *selection array* can differ from the *execution registry*. A trimmed array that omits a tool makes that tool unproposable — which is exactly the point: the branch set the model sees is a projection you control, of the envelope you registered.

**How the bridge errors map into the repair loop.** A fleet `tools/call` can fail in both Season 02 channels: a JSON-RPC error (unknown tool on the *server* side, `_meta` rejected) or an `isError: true` result (the server's business logic refused). The handler normalizes both into executor-shaped failures — `tool_failed` with the server's actionable text preserved — so the model's correction path is identical whether the refusal was yours or the fleet's. Actionable text stays actionable: "fail over first with promote_replica, then retry drain_node" (02-05's example) is precisely the self-correction payload the repair loop feeds on.

## 8. Diagrams

**The repair loop as a bounded control cycle:**

```
   model proposes {name, arguments}
        │
        ▼
   ┌──────────────┐   unknown name      ┌────────────────────────────┐
   │  registry    │───────────────────► │ ToolError(unknown_tool,    │
   │  lookup      │                     │ "available: …") as result  │
   └──────┬───────┘                     └────────────────────────────┘
          │ known
          ▼
   ┌──────────────┐   schema violation  ┌────────────────────────────┐
   │  pydantic    │───────────────────► │ ToolError(invalid_arguments│
   │  validate    │                     │ <field>: <constraint>)     │
   └──────┬───────┘                     └────────────────────────────┘
          │ valid
          ▼
   ┌──────────────┐   write, unapproved ┌────────────────────────────┐
   │  write gate  │───────────────────► │ ToolError(gate_refused)    │
   │  (04-08)     │                     └────────────────────────────┘
   └──────┬───────┘
          │ approved / read-only
          ▼
   execute (governed, timed) ──► result ──► observer ──► context
                                 │
                 every refusal increments the streak (05-03):
                 3 consecutive ──► FAILURE_THRESHOLD ──► stopped + recorded
```

**A decomposition, traced (the diagnosis task of §9.3):**

```
 goal: "why is host-7 slow?"
   │
   ├─ FAN-OUT (1 REASON, 3 governed ACTs)
   │    ├─ service_status(nginx)          ──► "active"
   │    ├─ host_metrics(host-7, cpu)      ──► "94%"
   │    └─ host_metrics(host-7, memory)   ──► "63%"
   │
   ├─ SEQUENTIAL (cpu hot → follow the lead)
   │    └─ parse_log_file(/var/log/app.log, pattern="error") ──► 2 lines
   │
   └─ BRANCH (evidence → conclude)
        └─ no tool_calls ──► two-stage finish ──► FinalReport
```

## 9. Code Examples

### 9.1 Example 1 — descriptions that select: the fleet envelope as data

```python
"""envelope.py — the Season 03/04 fleet tools, described as the model
will read them. The description IS the API; every clause is load-bearing.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from pydantic import BaseModel, Field


class ServiceStatusArgs(BaseModel):
    service: str = Field(description="The systemd service name, e.g. 'nginx'")


class HostMetricsArgs(BaseModel):
    host: str = Field(description="The hostname, e.g. 'host-7'")
    metric: str = Field(default="cpu",
                        description="Which metric: 'cpu', 'memory', or 'disk'")


class ParseLogArgs(BaseModel):
    path: str = Field(
        description="Absolute path to the log file, under /var/log/")
    pattern: str = Field(default="",
                         description="Case-insensitive substring to match")
    max_lines: int = Field(default=50, ge=1, le=500,
                           description="Max matching lines to return (1-500)")


@dataclass(frozen=True)
class ToolDecl:
    name: str
    description: str
    parameters: dict[str, Any]
    args_model: type[BaseModel]


FLEET_TOOLS: list[ToolDecl] = [
    ToolDecl(
        name="service_status",
        description=(
            "Check whether a systemd service is running on a fleet host. "
            "Use when the question names a service (nginx, postgres). "
            "Do NOT use for resource questions (CPU/memory) — use "
            "host_metrics instead."
        ),
        parameters={
            "type": "object",
            "properties": {"service": {"type": "string",
                                       "description": "Service name"}},
            "required": ["service"],
        },
        args_model=ServiceStatusArgs,
    ),
    ToolDecl(
        name="host_metrics",
        description=(
            "Return current CPU, memory, or disk utilization for one host. "
            "Use for 'how busy is host-X' questions. Do NOT use to find "
            "the cause of an error — use parse_log_file instead."
        ),
        parameters={
            "type": "object",
            "properties": {
                "host": {"type": "string", "description": "Hostname"},
                "metric": {"type": "string", "enum": ["cpu", "memory", "disk"],
                           "description": "Which metric to return"},
            },
            "required": ["host"],
        },
        args_model=HostMetricsArgs,
    ),
    ToolDecl(
        name="parse_log_file",
        description=(
            "Read a log file and return lines matching a pattern (bounded "
            "to max_lines). Use for questions about errors or events over "
            "time. Do NOT use for current resource levels — use "
            "host_metrics instead."
        ),
        parameters={
            "type": "object",
            "properties": {
                "path": {"type": "string",
                         "description": "Absolute path, under /var/log/"},
                "pattern": {"type": "string",
                            "description": "Substring to match"},
                "max_lines": {"type": "integer", "minimum": 1, "maximum": 500,
                              "description": "Max lines to return"},
            },
            "required": ["path"],
        },
        args_model=ParseLogArgs,
    ),
]


def render_tools(decls: list[ToolDecl]) -> list[dict[str, Any]]:
    """The per-task `tools` array: deterministic order, trimmed on demand."""
    return [{"type": "function",
             "function": {"name": d.name, "description": d.description,
                          "parameters": d.parameters}}
            for d in decls]


def trim(decls: list[ToolDecl], names: set[str]) -> list[ToolDecl]:
    """Envelope trimming: a task about logs does not carry metric schemas."""
    missing = names - {d.name for d in decls}
    if missing:
        raise KeyError(f"cannot trim to unknown tools: {sorted(missing)}")
    return [d for d in decls if d.name in names]
```

The confusable pairs disambiguate *from both sides*: `host_metrics` says "do not use to find the cause of an error", `parse_log_file` says "do not use for current resource levels". Each clause is a selection signal aimed at one known confusion.

### 9.2 Example 2 — the generalized repair loop, driven offline

```python
"""test_repair_loop.py — validate → refuse with a structured error →
the model corrects; the streak bounds the cycle. Fully offline."""
from __future__ import annotations

from typing import Any

from pydantic import BaseModel, Field

from executor import ExecutionResult, Executor, ToolSpec
from observer import Observer
from reasoner import ScriptedReasoner


class ParseLogArgs(BaseModel):
    path: str = Field(description="Absolute path under /var/log/")
    max_lines: int = Field(default=50, ge=1, le=500)


async def fake_parse_log(args: ParseLogArgs) -> str:
    return f"matched 3 lines in {args.path}"


def make_executor() -> Executor:
    spec = ToolSpec(name="parse_log_file",
                    description="Read a log file, bounded.",
                    parameters={"type": "object", "properties": {
                        "path": {"type": "string"},
                        "max_lines": {"type": "integer", "minimum": 1,
                                      "maximum": 500}}},
                    args_model=ParseLogArgs,
                    handler=fake_parse_log)
    return Executor([spec])


def call(name: str, args: dict[str, Any]) -> dict[str, Any]:
    return {"message": {"role": "assistant", "content": "",
                        "tool_calls": [{"function": {"name": name,
                                                     "arguments": args}}]},
            "done": True}


def test_hallucinated_argument_is_refused_then_corrected() -> None:
    reasoner = ScriptedReasoner([
        call("parse_log_file", {"path": "/var/log/app.log",
                                "max_lines": 99999}),        # hallucinated bound
        call("parse_log_file", {"path": "/var/log/app.log",
                                "max_lines": 50}),           # the correction
        {"message": {"role": "assistant", "content": "done"},
         "done": True},
    ])
    executor = make_executor()

    first = await_result(executor, "parse_log_file",
                         {"path": "/var/log/app.log", "max_lines": 99999})
    assert not first.ok and first.error_code == "invalid_arguments"
    assert "less than or equal to 500" in first.content      # specific refusal

    second = await_result(executor, "parse_log_file",
                          {"path": "/var/log/app.log", "max_lines": 50})
    assert second.ok and "matched 3 lines" in second.content


def test_unknown_tool_is_enforced_and_actionable() -> None:
    executor = make_executor()
    result = await_result(executor, "restart_nginx", {})
    assert result.error_code == "unknown_tool"
    assert "parse_log_file" in result.content                # the envelope, named


def await_result(executor: Executor, name: str,
                 args: dict[str, Any]) -> ExecutionResult:
    import asyncio
    return asyncio.run(executor.execute(name, args))
```

The refusals carry the field, the constraint, and (for unknown tools) the envelope itself — everything the correction needs, nothing that leaks internals.

### 9.3 Example 3 — the governed fan-out over the fleet

```python
"""fanout.py — one batched response, N governed executions, proposal order.

The handlers wrap the Season 03/04 fleet servers through the raw JSON-RPC
bridge (Season 02 protocol: per-request _meta, tools/call). Offline tests
inject a fake bridge; the live bridge is the fleet-client.
"""
from __future__ import annotations

import asyncio
from typing import Any, Awaitable, Callable

from pydantic import BaseModel

from envelope import FLEET_TOOLS
from executor import ExecutionResult, Executor, ToolSpec

BridgeCall = Callable[[str, str, dict[str, Any]], Awaitable[Any]]


def _bridge_handler(bridge: BridgeCall, server: str, tool: str
                    ) -> Callable[[BaseModel], Awaitable[str]]:
    """One tool's handler: a Season 02 tools/call round trip.

    Both error channels are honored: a fleet-side refusal arrives as an
    isError:true result — its actionable text is preserved for the repair
    loop (05-04 §4.4), raised as a tool error, never swallowed.
    """
    async def handler(args: BaseModel) -> str:
        result = await bridge(server, "tools/call", {
            "name": tool,
            "arguments": args.model_dump(),
            "_meta": {"protocolVersion": "2026-07-28",
                      "clientCapabilities": {},
                      "clientInfo": {"name": "season05-agent",
                                     "version": "1.0.0"}},
        })
        if result.get("isError"):
            text = result["content"][0]["text"]       # actionable, preserved
            raise RuntimeError(f"fleet refused: {text}")
        return result["content"][0]["text"]
    return handler


def make_fleet_executor(bridge: BridgeCall,
                        per_tool_timeout_s: float = 10.0) -> Executor:
    """The envelope, wired to the fleet. `read_only=True` throughout:
    these three tools only read; writes would need the 04-08 gate."""
    routing = {"service_status": "linux-ops-mcp",
               "host_metrics": "linux-ops-mcp",
               "parse_log_file": "linux-ops-mcp"}
    specs = [ToolSpec(name=decl.name,
                      description=decl.description,
                      parameters=decl.parameters,
                      args_model=decl.args_model,
                      handler=_bridge_handler(bridge, routing[decl.name],
                                              decl.name),
                      read_only=True)
             for decl in FLEET_TOOLS]
    return Executor(specs, per_tool_timeout_s=per_tool_timeout_s)


class GovernedBatch:
    """01-06's governor, applied to the agent's own tool calls."""

    def __init__(self, executor: Executor, max_inflight: int = 4) -> None:
        self._executor = executor
        self._sem = asyncio.Semaphore(max_inflight)

    async def run_batch(self, calls: list[tuple[str, dict[str, Any]]]
                        ) -> list[ExecutionResult]:
        async def one(name: str, args: dict[str, Any]) -> ExecutionResult:
            async with self._sem:                 # cap in-flight executions
                return await self._executor.execute(name, args)

        results = await asyncio.gather(*(one(n, a) for n, a in calls))
        return list(results)                      # proposal order preserved


async def fake_bridge(server: str, method: str,
                      params: dict[str, Any]) -> dict[str, Any]:
    """Offline stand-in for the fleet: the verified result shape."""
    if params["name"] == "service_status":
        return {"content": [{"type": "text",
                             "text": "nginx: active (running) since 14:02"}],
                "isError": False}
    return {"content": [{"type": "text", "text": "cpu: 94%"}],
            "isError": False}


async def demo() -> None:
    executor = make_fleet_executor(fake_bridge)
    batch = GovernedBatch(executor, max_inflight=4)
    results = await batch.run_batch([
        ("service_status", {"service": "nginx"}),
        ("host_metrics", {"host": "host-7", "metric": "cpu"}),
        ("host_metrics", {"host": "host-7", "metric": "memory"}),
    ])
    assert [r.ok for r in results] == [True, True, True]   # order kept
```

One REASON round-trip proposed three independent reads; the governor executed them concurrently, bounded; the history receives three shaped results in proposal order. That is the fan-out pattern entire — and with `isError: True` from a fleet server, the refusal text flows into the same repair loop as a local validation failure.

## 10. Practical Engineering Scenarios

**Scenario — the envelope review for a new task.** The on-call lead asks the agent to "summarize last night's incidents". The envelope review: the task needs `parse_log_file` and the Season 01-style `search_incidents`; it does *not* need `host_metrics` or `top_hosts`. Trim to two tools. Effects, in order of importance: the model cannot probe resources irrelevant to the task; two descriptions cannot confuse each other; the schema token bill drops by two-thirds. The review takes four minutes because the envelope is data, not code.

**Scenario — the fan-out that met the governor.** A model decides to check all twelve hosts and proposes twelve `host_metrics` calls in one response. Without the governor, twelve concurrent bridge connections hit the monitoring server — the agent is now the noisy tenant 04-08's governors exist to stop. With `max_inflight=4`, the batch completes in three waves, the monitoring server sees a polite client, and the transcript shows one iteration, twelve tool calls, 3× the wall clock of one call. The governor is the difference between an agent and a self-inflicted incident.

**Scenario — the stuck repair loop, caught early.** The model calls `parse_log_file` with `path: "var/log/app.log"` (relative). Validation refuses — the pydantic field description says absolute path, and the executor's path-prefix validator (Season 01-14's least-privilege scoping) rejects it. The model retries with the same relative path twice more. The streak hits three; `FAILURE_THRESHOLD` stops the run; the transcript shows one digest repeated three times with `invalid_arguments` — and the fix is obvious from the record: the description must carry an example path. Description defects are *diagnosable* because the refusal path is structured.

## 11. Common Mistakes

1. **Descriptions as afterthoughts.** "Returns data" selects nothing. Purpose, boundary against neighbors, argument contracts — or selection quality is a coin flip you pay for in round-trips.
2. **One-sided disambiguation.** `parse_log_file` says "not for metrics" but `host_metrics` doesn't say "not for causes". Confusions need both signs posted.
3. **Unbounded fan-out.** Executing every proposed call concurrently is a denial-of-service against your own fleet. The governor is not optional at any tool count.
4. **Out-of-order results in the history.** Completing a fan-out in completion order misattributes results to proposals. Append in proposal order; the call id is assigned at append time.
5. **Vague refusals.** `error: bad request` cannot be corrected. The pydantic message — field, constraint — is the payload; wrap it, don't replace it.
6. **The envelope as a constant.** Rendering every registered tool into every request wastes tokens, invites over-selection, and widens the disclosure surface. The array is per-task state.
7. **Letting `tools/list` define the envelope.** The fleet reports its inventory; your registry decides what the agent can reach. A server's new tool is a *review event*, not an automatic capability.
8. **Ignoring the unknown-tool signal.** A model proposing unregistered names is either confused or being steered. Both deserve the transcript flag and the fingerprint check, not just the retry.

## 12. Security Implications

The envelope is the season's most important security sentence: **injected instructions cannot invoke tools that do not exist.** Every mitigation downstream of the model — provenance marks, bounding, the write gate — assumes the steering cannot expand the branch set; the allowlist is what makes that assumption true. Its corollaries are equally binding: trimming is threat reduction (a description in context is information; fewer tools, smaller surface); the registry is a reviewed artifact whose *descriptions* are attack surface (04-05's poisoned catalog, applied to your own registry — hence the fingerprint and drift alert); and the write path is classified at registration (`read_only` on the `ToolSpec`, 05-02), never inferred from model-facing text. On the fleet side, the bridge inherits Season 02's protocol duties: per-request `_meta`, both error channels honored, and the server's `isError` text treated as *untrusted input* in its own right — actionable text is still attacker-influenced text when the server reads hostile data, so it enters context bounded and marked like any other observation.

## 13. Performance Considerations

- **The fan-out is the round-trip win.** One REASON with k batched calls costs one prefill plus k executions; k sequential iterations cost k prefills over a growing history. Teach batching in the system prompt ("batch independent reads"), and let the governor make it safe.
- **Envelope size is a per-request tax.** Each tool's name + description + schema rides in every reasoning call. Trimming from five tools to two removes hundreds of tokens from *every* iteration of the run — multiplied by the iteration count, that is real prefill time.
- **Refusal specificity is cheaper than retries.** A precise pydantic refusal costs one round-trip to fix; a vague one costs three to five and often trips the threshold. Write the refusal once, well.
- **Order preservation is free; sorting after gather is one list copy.** Never trade history correctness for a micro-optimization.

## 14. Engineering Trade-offs

| Decision | Wins | Costs |
|---|---|---|
| Rich descriptions with when-not-to-use clauses | Higher selection precision; fewer confusions | Token cost per request; maintenance as tools evolve |
| Minimal descriptions | Cheap schemas | Selection errors, repair loops, ungrounded conclusions |
| Per-task envelope trimming | Focus, tokens, disclosure surface | A trimming policy to maintain; wrong trims cause under-selection |
| Governed fan-out | Fleet-safe concurrency; one prefill for many reads | Latency waves under the semaphore; a knob to size |
| Strict validation (bounded ints, path prefixes) | Fewer hallucinated-argument escapes; least privilege | More refusal round-trips on marginal calls |
| Lenient validation (type coercion on) | Fewer refusals | Silent coercion accepts model guesses — wrong for anything touching disk or network (01-14's rule) |
| Registry fingerprinting | Detects silent description drift (the rug pull, self-applied) | An approval step per description edit |

## 15. Official References

All URLs accessed 2026-12-26.

1. Plan-and-Solve Prompting — Wang et al., arXiv:2305.04091 — the decomposition framing (plan the steps, then execute) whose agent-side selection mechanics this chapter implements: https://arxiv.org/abs/2305.04091
2. Ollama API reference — the `tools` array and `message.tool_calls` shapes (batched proposals, argument objects): https://github.com/ollama/ollama/blob/main/docs/api.md (version-dependent)
3. MCP specification — Server Features / Tools (definitions, the two error channels, deterministic ordering): https://modelcontextprotocol.io/specification/2026-07-28/server/tools
4. Season 02 lesson 02-05 — the description-as-documentation doctrine and the annotations Warning this chapter operationalizes: `seasons/season-02/lessons/02-05-tools.md`
5. Season 01 lessons 01-14 and 01-06 — the repair loop's origin and the semaphore governor: `seasons/season-01/lessons/01-14-function-calling-structured-outputs-tool-use.md`, `seasons/season-01/lessons/01-06-python-asyncio-engineering.md`
6. Season 03 season project — the fleet servers and the bridge client the handlers wrap: `seasons/season-03/season-project/linux-ops-mcp/`, `seasons/season-03/season-project/monitoring-mcp/`, `seasons/season-03/season-project/fleet-client/src/fleet_client/client.py`
7. Season 04 lesson 04-05 — the poisoned-catalog threat and the fingerprint control applied to your own registry: `seasons/season-04/lessons/04-05-prompt-injection-and-tool-poisoning.md`
8. Season 04 lesson 04-08 — the governors and output caps the fan-out inherits: `seasons/season-04/lessons/04-08-audit-trails-rate-limiting-resource-management.md`
9. pydantic v2 documentation — `Field` constraints and `ValidationError` (the refusal payload's source): https://docs.pydantic.dev/latest/

## 16. Practical Exercises

Work through `exercises/exercise-05-04.md` (repo-relative: `seasons/season-05/exercises/exercise-05-04.md`). Highlights:

- **Exercise 05-04-2 (debugging):** a fan-out whose results land in completion order — the model misattributes two hosts' metrics and concludes wrongly; restore proposal order and assert the history.
- **Exercise 05-04-3 (design):** design the envelope-trimming policy: per-task tool sets for three standing tasks, with the token arithmetic and the under-selection risks stated.
- **Exercise 05-04-5 (advanced):** assemble the full fleet executor — bridge handlers, governor, fingerprint check at startup — and drive a fan-out plus a repair loop against the scripted bridge.

## 17. Knowledge Review

1. **Q: What exactly does the model read when it selects a tool, and what does that make the description?**
   A: The serialized `tools` array — names, descriptions, parameter schemas. Nothing else. The description is therefore the model's only API documentation and the selection signal itself: purpose, neighbor boundaries, and argument contracts are load-bearing text, reviewed like an API contract.
2. **Q: Name the three decomposition patterns and say which decisions are the model's vs the loop's in each.**
   A: Sequential (model discovers the dependency from observations; loop preserves proposal order), parallel fan-out (model batches independent calls; the loop executes them under the governor and appends in proposal order), conditional branching (the model chooses the branch from evidence; the loop owns the branch *set* — the envelope).
3. **Q: Distinguish over-selection and under-selection, and give one mitigation for each.**
   A: Over-selection: calls that are not needed — cost, tokens, and disclosure; mitigate with when-not-to-use clauses and per-task envelope trimming. Under-selection: conclusions without evidence — ungrounded output; mitigate with the grounding rule (steering) and evidence fields in the report schema (structure), plus an envelope that actually contains the needed tool.
4. **Q: Walk the repair loop for `max_lines: 99999`. What does the model receive, and what bounds the cycle?**
   A: Pydantic rejects the value; the executor returns `invalid_arguments` with the specific message ("less than or equal to 500"); the model re-calls with a valid bound. The cycle is bounded by 05-03's failure threshold — three consecutive failures stop the run and the transcript shows the repeated digest.
5. **Q: Why is per-task envelope trimming a security control and not just a token optimization?**
   A: The rendered array is the branch set the model can propose against. Trimming removes tools from the model's *reach* for that task — an instruction (benign or injected) cannot select what is not in the array — and removes the descriptions themselves from the context, which are information disclosure as well as steering surface.

## 18. Chapter Examination

Take the graded quiz at `assessments/season-05/quizzes/quiz-05-04.md`. It tests: the description-as-API doctrine; the three decomposition patterns and their ownership split; the three selection failure modes and the generalized repair loop; the envelope as branch set (trimming, fingerprinting, the fleet-bridge composition); and the governor mechanics. Next: Chapter 05-05 — planning: ReAct's interleaved traces and Plan-and-Execute's planner/executor split, both implemented on the same task.
