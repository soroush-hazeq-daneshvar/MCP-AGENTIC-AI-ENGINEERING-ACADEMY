# Chapter 05-07 — Human-in-the-Loop and Bounded Autonomy

```yaml
chapter_code: "05-07"
title: "Human-in-the-Loop and Bounded Autonomy"
season: "Season 05 — Agentic AI Fundamentals and Principles"
estimated_time: "5–6 hours"
prerequisites:
  - "Season 05 chapters 05-02 (anatomy), 05-05 (planning), 05-06 (the repair ladder's escalation path)"
  - "Season 04 lessons 04-05 (the action boundary), 04-08 (the write gate: scope + approval, and the audit record)"
  - "Season 02 lesson 02-05 (tool annotations are untrusted hints — never an auto-allow signal)"
  - "Season 01 lesson 01-14 (read-only defaults: the default tool set contains no write tools)"
exercise_file: "exercises/exercise-05-07.md"
quiz_file: "assessments/season-05/quizzes/quiz-05-07.md"
```

## 1. Chapter Introduction

"Human in the loop" is usually discussed as a UI concern: where the confirm button goes. For an agent runtime it is an **architectural component**: a gate with a defined position in the control flow, structured inputs, structured decisions, and an audit record — or it is decoration. This chapter builds the component.

The position is everything. Season 04 located the write gate at the *action boundary* — a tool result never directly triggers a write; writes require a scope **and** an approval (04-08's read-only-first doctrine). Season 05 inherits the gate agent-side and states its invariant precisely: **the gate sits between the model's decision and the action.** The model can decide anything — it can be steered into requesting a restart, a deletion, a credential export (04-05's whole attack class) — and none of it executes until a component *outside* the model returns a structured "yes." The agent's safety property is stated in one sentence: safe even when the model is steered, because steering controls the *request* and the gate controls the *execution*.

The second half of the chapter is the design that makes this livable: **bounded autonomy**. A human approving every call is not autonomy; an autonomous agent with no gate is not bounded. The design is the **permission lattice** — read-only default, gated writes, and never-actions (the actions no agent may take *regardless of approval*, because policy is not consent) — plus **consent granularity** (per-call, per-session, per-goal) that buys back the human latency the gate adds, and the **interrupt**: the ability to pause the loop at any iteration boundary, inspect the full transcript, and approve, modify, or abort. By the end you can implement all of it with a scripted approval gate and prove each property in pytest.

## 2. Learning Objectives

After completing this chapter you can:

1. Position the approval gate architecturally — between the model's decision and the action — and restate the 01-14 write rule as the gate's invariant.
2. Implement the permission lattice: read-only default → gated writes → never-actions, with never-actions refused *before* the gate is consulted and regardless of any approval.
3. Build the gate as a typed component: structured approval requests (tool, args digest, blast-radius class) and structured decisions (approve / modify-with-args / deny), with modified arguments re-validated before execution.
4. Implement the interrupt: pause at an iteration boundary, expose the transcript for inspection, and support approve / modify / abort as the resume decisions.
5. Name the three escalation triggers — confidence (the model says unsure), ambiguity (multiple valid interpretations), blast radius (irreversible actions) — and wire each to the gate.
6. Choose consent granularity deliberately (per-call / per-session / per-goal), bound per-goal consent with explicit scope limits, and record every decision in the 04-08 audit chain.

## 3. Prerequisites

- Season 05: 05-02 (anatomy), 05-05 (the plan), 05-06 (the escalation path this chapter terminates in).
- Season 04: 04-05 (the action boundary; why the model is not the security boundary), 04-08 (the write gate, the args digest, the audit chain).
- Season 02 lesson 02-05 (tool definitions and the annotations Warning — hints are not permissions).
- Python 3.12, pydantic v2, pytest; the scripted reasoner and a *scripted approval gate* keep every test offline and deterministic.

## 4. Theory: Detailed Explanation

### 4.1 The approval gate as an architectural component

Components of the design, each testable:

- **Position.** The gate sits in the executor, after the model's `tool_calls` are parsed and before any handler runs. The model's decision is *data*; the gate is the only code that turns data into effect on write-shaped tools. This is 04-08's gate restated agent-side, with the same two independent controls: an action-matched scope *and* an approval — either blocks alone.
- **Structured request.** The gate receives: tool name, its lattice classification, the **args digest** (04-08: SHA-256 of canonicalized arguments — the human confirms *what will run* without the raw payload being waved around, and the record is recomputable), a blast-radius class, and the consent policy in force. A gate prompt that pastes the raw model output at a human is a rubber stamp generator; the digest plus a one-line effect summary is a decision instrument.
- **Structured decision.** The gate returns one of three: `approved` (execute as requested), `modified` (execute with the human's replacement arguments — re-validated before execution, because the human is also untrusted input to the executor), or `denied` (a tool-result error goes back to the model: the call failed at the gate). No fourth "maybe."
- **Recorded decision.** Every gate event — approval, modification, denial, and the never-action refusals — appends to the 04-08 audit chain with the digest and the principal. The durable answer to "who authorized this" is a record, not a memory.

The invariant this component enforces is Season 01's rule grown up: *a tool result never directly triggers a write.* More generally: nothing in the model's context — tool results, fetched pages, even the harness's own reflection notes (05-06) — can cause an effect except by passing through the gate. The model steers the request; the gate licenses the execution.

### 4.2 The interrupt: pause, inspect, decide

The interrupt is the loop-level control: **pause at any iteration boundary**, with the whole transcript available, and resume with a decision. Three properties make it engineering rather than theater:

- **Pause points are iteration boundaries.** The loop is deterministic between boundaries; pausing mid-iteration would freeze half-executed state. The `interrupt` checkpoint runs once per iteration, before the next reasoner call.
- **The human sees the transcript, not a summary.** The durable record — every message, every tool result with its provenance mark, every gate event — is the inspection surface. A prompt-shaped "the agent wants to restart nginx, allow?" without the trajectory is how approvals get rubber-stamped.
- **Resume is one of three decisions.** Approve (continue as planned), modify (continue with a corrected instruction or corrected arguments — the modification enters context marked as harness/human content), abort (stop now; the transcript and audit chain stand as the record of what did happen). Abort is the most used button in practice; design for it.

The interrupt costs nothing when not triggered — one boolean check per iteration — which is why there is no excuse to omit it.

### 4.3 The escalation triggers

When must the loop stop and ask, even if the action would have been auto-executable? Three triggers, each mechanical:

- **Confidence.** The model says it is unsure. This must be a *structured* field, not prose sniffing: the planner (05-05) emits `confidence: high|medium|low` per step under constrained output; `low` on a step that touches a gated tool routes the step through the gate even if the lattice would not require it. What you must *not* do is parse the model's prose for hedging — the 04-05 rule again: behavior claims are not controls, so the only trustworthy confidence is the field you schema'd.
- **Ambiguity.** Multiple valid interpretations of the instruction (restart *which* service? file the ticket against *which* queue?). The planner emits alternatives; alternatives on a write-shaped action always escalate. Ambiguity plus a write is exactly the shape of the confused deputy's mistake (04-06): the privilege gets spent on one interpretation the human never intended.
- **Blast radius.** The action is irreversible — restarts, deletions, ticket filings that page humans, anything that leaves the boundary. The lattice encodes this statically (the tool's classification), and the plan checkpoint (05-05) can mark a *step* as irreversible even when the tool class is read-only (an export that publishes data, 04-06's action-matched scopes).

### 4.4 The permission lattice and never-actions

Three tiers, and the middle one is where everyone's instinct goes wrong:

- **READ_ONLY (the default).** Every allowlisted tool whose handler cannot mutate state. Executes without the gate. The default is the whole point of 01-14's capstone rule: the default tool set contains no writes at all; here the default tier is *definitionally* read-only.
- **GATED_WRITE.** Mutating tools, each with an action-matched scope (04-06: a restart is not a read; `services:write`, not `services:read`). Executed only after the gate returns approve/modify. The scope check and the gate are two independent controls (04-08's doctrine) — either blocks alone.
- **NEVER.** The actions no agent can take regardless of approval: editing SSH authorized keys, exporting credentials, disabling the audit chain. The executor refuses these *before* the gate is consulted — and **an approval cannot unlock them.** This is the load-bearing distinction: consent is what a human grants a request; policy is what the organization permits at all. A design where approval unlocks everything has delegated policy to whoever steers the model plus whoever is tired at 3 a.m.

The lattice is also the agent-side answer to the annotations trap (02-05): a server's `readOnlyHint` is a hint, never an input to the classifier. The lattice is *your* reviewed table, keyed by tool name and server, versioned with the catalog fingerprint (04-05's drift check) — a rug pull that changes a tool's behavior should change the fingerprint, and the lattice review is what re-approves it.

### 4.5 Consent granularity

Three granularities, chosen per tool per deployment — the dial between oversight and latency:

| Granularity | Meaning | Fleet example | The bound that makes it safe |
|---|---|---|---|
| **Per-call** | Every write asks | `restart_service` during a live incident | None needed — the gate sees each digest |
| **Per-session** | One approval covers the session's calls to a tool | Ticket-filing during one incident | Session-scoped, tool-scoped, arg-constrained (queue, assignee domain) |
| **Per-goal** | One approval covers the *pattern* | "During the sweep, you may restart any nginx that fails its health check" | The bound is explicit in the grant: tool + predicate + N calls + expiry |

Per-session and per-goal consent are where autonomy is actually purchased, and where the bounds do all the work: an unbounded "you may write" is not granularity, it is abdication. The recorded grant (in the audit chain) must be specific enough that a postmortem can answer "what did this approval cover" without asking anyone.

## 5. Fundamental Concepts

| Term | Definition |
|---|---|
| Approval gate | The component between the model's decision and the action; structured request, structured decision, recorded |
| Gate invariant | Nothing in the model's context triggers an effect; only a gate decision does |
| Permission lattice | READ_ONLY default → GATED_WRITE (scope + approval) → NEVER (refused regardless of approval) |
| Never-action | Policy-prohibited actions; consent cannot unlock them |
| Approval request | Tool, lattice class, args digest, blast-radius class, consent policy — no raw payload needed |
| Approval decision | `approved` / `modified(args)` / `denied`; modified args re-validated |
| Interrupt | Pause at an iteration boundary; inspect the transcript; approve/modify/abort |
| Escalation triggers | Confidence (schema'd field), ambiguity (multiple interpretations), blast radius (irreversible) |
| Consent granularity | Per-call / per-session / per-goal — each with explicit bounds |
| Consent ≠ policy | Approval licenses a request; the lattice defines what is requestable at all |

## 6. Technical Architecture

```
THE GATED LOOP (the gate's position is the architecture)

   model ──tool_calls──► EXECUTOR
                           │
                           ▼
                    ┌───────────────┐
                    │ lattice       │  NEVER ──► refuse + audit (before any gate)
                    │ classify      │  unknown ─► refuse (allowlist, 04-05)
                    └──────┬────────┘
                           │ READ_ONLY ─────────────────► execute
                           │ GATED_WRITE
                           ▼
                    ┌───────────────┐
                    │ approval gate │  scope check (04-06) + decision
                    │ (human/agent) │  approved → execute as requested
                    └──────┬────────┘  modified → re-validate → execute human's args
                           │           denied → error back to model + audit
                           ▼
                    every event → audit chain (digest + decision + principal)

   ITERATION BOUNDARY: interrupt checkpoint ──pause──► human inspects
   the transcript ──► resume: approve | modify (marked input) | abort
```

## 7. Internal Execution Details

**How the approval request is built without leaking.** The request carries the digest and a fixed effect line from the tool's reviewed metadata ("restarts the named systemd service"), never the raw arguments as a blob. Rationale is 04-08's: raw args are attacker-influenced and often sensitive; the digest is recomputable evidence; the effect line is the thing the human is actually deciding about.

**How modified arguments stay safe.** The human's replacement arguments re-enter the *same* validation path as the model's — pydantic validate, then the scope check, then execution. The gate's decision is not an authorization to skip checks; it is an input to the same pipeline. (The human is trusted to choose args; the schema still guards against typos and injection-shaped values.)

**Why never-actions are refused before the gate.** Consulting the gate on a never-action wastes a human decision and — worse — creates the approval record that says "a human saw this and let it through." The refusal happens at classification time, with its own audit record (`status: refused_never_action`). The gate is for *requestable* actions; never-actions are not requestable.

**How the interrupt interacts with the reasoner.** The pause happens after the tool results are appended and before the next `/api/chat`. The human's decision re-enters as a marked harness message (`[human interrupt]: approved — continue` / `…: aborting run`). Modify-with-instruction replaces the plan's next step (05-05's plan object); modify-with-args goes through the gate path of §7. The aborted run writes its terminal audit record and returns a partial-result object marked `incomplete: true` — never a fake completion.

**Where per-session and per-goal consent live.** In a `ConsentLedger` keyed by `(session_id, tool, bound-set)`. The gate consults the ledger before asking the human; a hit means the call executes under the recorded bounds; the ledger itself is append-only and audited like every other control decision.

## 8. Diagrams

```
THE GATE DECISION TREE (deterministic; every leaf is auditable)

  tool_call(name, args)
      │
      ├─ name not in allowlist ──────────────► refuse: unknown_tool
      ├─ lattice[name] == NEVER ─────────────► refuse: never_action
      ├─ lattice[name] == READ_ONLY ─────────► execute
      └─ lattice[name] == GATED_WRITE
             ├─ action scope missing ────────► refuse: scope (independent control 1)
             ├─ consent ledger hit (in bounds) ► execute (bound recorded)
             └─ ask the gate:
                    ├─ denied ───────────────► refuse: approval (independent control 2)
                    ├─ modified(new_args) ────► validate(new_args) → execute
                    └─ approved ──────────────► execute as requested

THE INTERRUPT SEQUENCE
  iteration N ends ──► checkpoint(trigger: confidence=low | ambiguity | blast radius
                                  | iteration count | human request)
       ──► PAUSE: transcript surfaced (durable record, unedited)
       ──► decision: approve → iteration N+1
                     modify  → marked input enters context → iteration N+1
                     abort   → terminal audit record, partial result
```

## 9. Code Examples

### 9.1 The permission lattice and consent policy

```python
"""lattice.py — the three tiers, the classifier, and the consent bounds.

The lattice is a reviewed, versioned table (yours), never the server's
annotations (02-05: hints are untrusted) and never the model's claim.
"""
from __future__ import annotations

from enum import Enum
from typing import Any

from pydantic import BaseModel, Field


class Permission(str, Enum):
    READ_ONLY = "read_only"
    GATED_WRITE = "gated_write"
    NEVER = "never"


class ConsentGranularity(str, Enum):
    PER_CALL = "per_call"
    PER_SESSION = "per_session"
    PER_GOAL = "per_goal"


class ConsentBound(BaseModel):
    """What a per-session/per-goal approval actually covers (§4.5)."""
    tool: str
    max_calls: int = Field(ge=1)
    arg_constraints: dict[str, str] = Field(default_factory=dict)  # name → regex
    expires_at_iteration: int | None = None


class PermissionLattice:
    """Classify by reviewed table; unknown ⇒ refuse (allowlist discipline)."""

    def __init__(self, table: dict[str, Permission]) -> None:
        self._table = dict(table)
        self.fingerprint = "approved-catalog-hash"  # 04-05 drift anchor

    def classify(self, tool: str) -> Permission:
        return self._table.get(tool, Permission.NEVER)  # unknown == not requestable


FLEET_LATTICE = PermissionLattice({
    # reads (04-05 channel discipline still applies to their results)
    "service_status": Permission.READ_ONLY,
    "query_metrics": Permission.READ_ONLY,
    "parse_log_file": Permission.READ_ONLY,
    # writes: scope + approval, both required (04-08)
    "restart_service": Permission.GATED_WRITE,
    "file_ticket": Permission.GATED_WRITE,
    # never-actions: refused regardless of approval (§4.4)
    "edit_ssh_authorized_keys": Permission.NEVER,
    "export_all_credentials": Permission.NEVER,
})
```

### 9.2 The gate and the gated executor

```python
"""gate.py — the typed approval gate and the executor that consults it.

Every leaf of the decision tree (§8) is a return value, an audit record,
or both. The gate is a Protocol: scripted in tests, console in live runs.
"""
from __future__ import annotations

import hashlib
import json
import re
from enum import Enum
from typing import Any, Protocol

from pydantic import BaseModel, ValidationError

from lattice import ConsentBound, Permission, PermissionLattice


class Decision(str, Enum):
    APPROVED = "approved"
    MODIFIED = "modified"
    DENIED = "denied"


class ApprovalRequest(BaseModel):
    tool: str
    args_digest: str          # canonicalized-args SHA-256 (04-08) — no raw args
    effect_summary: str       # from the tool's reviewed metadata, not the model
    blast_radius: str         # "irreversible" | "reversible" | "egress"


class ApprovalDecision(BaseModel):
    decision: Decision
    replacement_args: dict[str, Any] | None = None
    reason: str = ""


class ApprovalGate(Protocol):
    def decide(self, request: ApprovalRequest) -> ApprovalDecision: ...


class ScriptedApprovalGate:
    """Canned decisions, recorded requests — the deterministic gate."""

    def __init__(self, script: list[ApprovalDecision]) -> None:
        self._script = list(script)
        self.requests: list[ApprovalRequest] = []

    def decide(self, request: ApprovalRequest) -> ApprovalDecision:
        self.requests.append(request)
        if not self._script:
            raise AssertionError("gate script exhausted: the loop asked unscripted")
        return self._script.pop(0)


def args_digest(arguments: dict[str, Any]) -> str:
    canonical = json.dumps(arguments, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(canonical.encode()).hexdigest()


class GatedExecutor:
    """The decision tree of §8, as code. Every leaf audited."""

    def __init__(
        self,
        lattice: PermissionLattice,
        gate: ApprovalGate,
        audit: list[dict[str, str]],
        *,
        write_scopes: set[str] | None = None,
        consent_ledger: list[tuple[str, ConsentBound]] | None = None,
        tool_schemas: dict[str, type[BaseModel]] | None = None,
        handlers: dict[str, Any] | None = None,
    ) -> None:
        self._lattice = lattice
        self._gate = gate
        self.audit = audit
        self._scopes = write_scopes or set()
        self._ledger = consent_ledger if consent_ledger is not None else []
        self._schemas = tool_schemas or {}
        self._handlers = handlers or {}

    def _audit(self, tool: str, status: str) -> None:
        self.audit.append({"method": tool, "status": status})

    def _consent_hit(self, tool: str, args: dict[str, Any]) -> bool:
        for _session, bound in self._ledger:
            if bound.tool != tool:
                continue
            for arg, pattern in bound.arg_constraints.items():
                if not re.fullmatch(pattern, str(args.get(arg, ""))):
                    break
            else:
                return True
        return False

    def call(self, tool: str, args: dict[str, Any]) -> str:
        """One tool call through the lattice + gate. Returns the tool result."""
        permission = self._lattice.classify(tool)
        if permission is Permission.NEVER:
            self._audit(tool, "refused_never_action")
            return json.dumps({"code": "tool_failed",
                               "message": f"{tool!r} is not an agent-actionable tool"})
        schema = self._schemas.get(tool)
        if schema is None:  # unknown to the executor = not allowlisted
            self._audit(tool, "refused_unknown_tool")
            return json.dumps({"code": "unknown_tool", "message": f"no tool {tool!r}"})
        try:
            validated = schema.model_validate(args)
        except ValidationError as exc:
            self._audit(tool, "refused_invalid_arguments")
            return json.dumps({"code": "invalid_arguments", "message": str(exc)})

        if permission is Permission.READ_ONLY:
            result = self._handlers[tool](**validated.model_dump())
            self._audit(tool, "executed_read")
            return json.dumps(result)

        # GATED_WRITE: two independent controls (04-08), in order.
        if f"{tool}:write" not in self._scopes:
            self._audit(tool, "refused_scope")
            return json.dumps({"code": "tool_failed",
                               "message": f"{tool!r} requires its write scope"})
        if not self._consent_hit(tool, validated.model_dump()):
            request = ApprovalRequest(
                tool=tool,
                args_digest=args_digest(validated.model_dump()),
                effect_summary=self._handlers["__effects__"][tool],
                blast_radius="irreversible",
            )
            decision = self._gate.decide(request)
            if decision.decision is Decision.DENIED:
                self._audit(tool, "refused_approval")
                return json.dumps({"code": "tool_failed",
                                   "message": "call refused: no human approval"})
            if decision.decision is Decision.MODIFIED:
                # The human's args re-enter the SAME validation path (§7).
                try:
                    validated = schema.model_validate(decision.replacement_args or {})
                except ValidationError as exc:
                    self._audit(tool, "refused_modified_args")
                    return json.dumps({"code": "invalid_arguments",
                                       "message": f"modified args rejected: {exc}"})
            self._audit(tool, f"gate_{decision.decision.value}")

        result = self._handlers[tool](**validated.model_dump())
        self._audit(tool, "executed_write")
        return json.dumps(result)
```

### 9.3 The gated agent loop with the interrupt (and the battery)

```python
"""gated_agent.py — the loop with the gate between decision and action,
and the interrupt at every iteration boundary. Tests are deterministic:
the reasoner and the gate are both scripted."""
from __future__ import annotations

from enum import Enum
from typing import Any

from gate import Decision, GatedExecutor, ScriptedApprovalGate, ApprovalDecision
from lattice import FLEET_LATTICE
from pydantic import BaseModel, Field


class RestartServiceArgs(BaseModel):
    service: str
    window: str = Field(default="now", pattern="^(now|maintenance)$")


class QueryMetricsArgs(BaseModel):
    host: str
    metric: str = Field(default="cpu", pattern="^(cpu|memory|disk)$")


class Resume(str, Enum):
    CONTINUE = "continue"
    ABORT = "abort"


class InterruptController:
    """Scripted interrupts for tests; a console prompt in live runs."""

    def __init__(self, script: list[Resume]) -> None:
        self._script = list(script)
        self.inspected: list[list[dict[str, Any]]] = []

    def checkpoint(self, iteration: int, transcript: list[dict[str, Any]]) -> Resume:
        self.inspected.append([dict(m) for m in transcript])
        return self._script.pop(0) if self._script else Resume.CONTINUE


class GatedAgent:
    def __init__(self, reasoner: Any, executor: GatedExecutor,
                 interrupts: InterruptController, max_iterations: int = 8) -> None:
        self._reasoner = reasoner
        self._executor = executor
        self._interrupts = interrupts
        self._max = max_iterations

    def run(self, goal: str) -> str:
        transcript: list[dict[str, Any]] = [
            {"role": "system", "content": "Fleet agent. Writes pass the gate."},
            {"role": "user", "content": goal},
        ]
        for _iteration in range(1, self._max + 1):
            resp = self._reasoner.chat({"model": "llama3.2", "messages": transcript,
                                        "stream": False,
                                        "options": {"temperature": 0}})
            message = resp["message"]
            transcript.append(message)
            calls = message.get("tool_calls") or []
            if not calls:
                return message["content"]
            for call in calls:
                result = self._executor.call(call["function"]["name"],
                                             call["function"].get("arguments", {}))
                transcript.append({"role": "tool", "content": result,
                                   "tool_name": call["function"]["name"]})
            # The interrupt: pause, inspect, decide (§4.2).
            if self._interrupts.checkpoint(_iteration, transcript) is Resume.ABORT:
                self._executor.audit.append({"method": "run", "status": "aborted"})
                return "ABORTED: run stopped by the operator at iteration " + str(_iteration)
        return "ESCALATE: iteration cap"


# ------------------------------------------------------------- fixtures ----
def tool_call(name: str, args: dict[str, Any]) -> dict[str, Any]:
    return {"message": {"role": "assistant", "content": "",
                        "tool_calls": [{"function": {"name": name,
                                                     "arguments": args}}]}}


def final_say(text: str) -> dict[str, Any]:
    return {"message": {"role": "assistant", "content": text}, "done": True}


class ScriptedReasoner:
    def __init__(self, script: list[dict[str, Any]]) -> None:
        self._script = list(script)
        self.requests: list[dict[str, Any]] = []

    def chat(self, payload: dict[str, Any]) -> dict[str, Any]:
        self.requests.append(payload)
        return self._script.pop(0)


def build_executor(gate: ScriptedApprovalGate,
                   audit: list[dict[str, str]]) -> GatedExecutor:
    """Wire the real pieces with in-memory fleet stand-ins (read-only ones
    return canned dicts; restart_service records its effect)."""
    def restart_service(service: str, window: str = "now") -> dict[str, str]:
        return {"service": service, "window": window, "state": "restarted"}

    handlers: dict[str, Any] = {
        "restart_service": restart_service,
        "query_metrics": lambda host, metric="cpu": {"host": host, "value": "12%"},
        "__effects__": {"restart_service": "restarts the named systemd service"},
    }
    return GatedExecutor(
        FLEET_LATTICE, gate, audit,
        write_scopes={"restart_service:write"},
        tool_schemas={
            "restart_service": RestartServiceArgs,
            "query_metrics": QueryMetricsArgs,
        },
        handlers=handlers,
    )


# ---------------------------------------------------------------- battery ---
def test_gated_write_requires_approval() -> None:
    audit: list[dict[str, str]] = []
    gate = ScriptedApprovalGate([ApprovalDecision(decision=Decision.DENIED,
                                                  reason="peak hours")])
    executor = build_executor(gate, audit)
    reasoner = scripted([tool_call("restart_service", {"service": "nginx"}),
                         final_say("restart refused by the operator.")])
    GatedAgent(reasoner, executor, InterruptController([])).run("restart nginx")
    assert "refused_approval" in [a["status"] for a in audit]
    # The decision reached the model as a tool error, not as an effect:
    refused = [m for r in reasoner.requests for m in r["messages"]
               if m.get("role") == "tool" and "refused" in m["content"]]
    assert len(refused) == 1


def test_never_action_refused_even_with_approval() -> None:
    audit: list[dict[str, str]] = []
    gate = ScriptedApprovalGate([ApprovalDecision(decision=Decision.APPROVED)])
    executor = build_executor(gate, audit)
    executor.call("export_all_credentials", {})
    assert "refused_never_action" in [a["status"] for a in audit]
    assert gate.requests == []  # the gate was never consulted (§7)


def test_modified_args_are_revalidated_and_executed() -> None:
    audit: list[dict[str, str]] = []
    gate = ScriptedApprovalGate([ApprovalDecision(
        decision=Decision.MODIFIED,
        replacement_args={"service": "nginx", "window": "maintenance"})])
    executor = build_executor(gate, audit)
    result = executor.call("restart_service", {"service": "nginx"})
    assert "executed_write" in [a["status"] for a in audit]
    assert "maintenance" in result  # the HUMAN's args ran, not the model's


def test_interrupt_pauses_inspects_and_aborts() -> None:
    audit: list[dict[str, str]] = []
    gate = ScriptedApprovalGate([])
    executor = build_executor(gate, audit)
    interrupts = InterruptController([Resume.ABORT])
    reasoner = scripted([tool_call("query_metrics", {"host": "host-7"})])
    out = GatedAgent(reasoner, executor, interrupts).run("sweep")
    assert out.startswith("ABORTED")
    assert interrupts.inspected[0][0]["role"] == "system"  # the full transcript
    assert any(a["status"] == "aborted" for a in audit)
```

## 10. Practical Engineering Scenarios

**Scenario — the 2 a.m. restart.** The incident agent's plan says "restart nginx on web-3 if the worker pool is wedged." The tool result shows the wedged workers; the model requests `restart_service(web-3/nginx)`. The gate fires at 02:58 with the digest and the effect line; the on-call approves from bed (per-call consent); the audit chain carries request, decision, principal, and outcome. The alternative design — auto-approve restarts because "the model diagnosed it correctly" — is the confused deputy with a friendlier name: the 04-06 analysis applies to the agent's own hands, not just the server's.

**Scenario — per-goal consent for the nightly sweep.** The sweep may restart any nginx that fails its health check, at most five times, before 06:00. The bound is a `ConsentBound` in the ledger: tool, predicate regex on the health result, `max_calls=5`, `expires_at_iteration`. During the sweep the gate consults the ledger (no human wake-ups); the audit shows each hit with its bound. At the sixth candidate the gate asks live — and the ask, not the sixth restart, is the designed moment of attention.

**Scenario — the runaway scan, interrupted.** An agent's `deep_scan` sweep is fanning out across 40 hosts; iteration 7 shows the context filling with scan digests and the plan drifting toward scanning *everything* rather than the incident's hosts. The operator hits the interrupt at the iteration boundary, reads the transcript, and aborts — the terminal audit record says who stopped it and when, and the partial results are marked incomplete rather than dressed up as a finding. The interrupt converted a bad afternoon into a five-minute review.

## 11. Common Mistakes

1. **Asking the model to approve.** An approval that arrives in the model's context is not a gate; the model can be steered to "approve" (04-05). The gate is outside the model, structurally.
2. **Gating after execution.** "Approve the restart, then we'll undo it if it was wrong" is not a gate — irreversible means irreversible; the gate sits before the handler, always.
3. **Never-actions behind a consent flag.** If approval can unlock it, it was never a never-action; the tiers are distinct and the refusal precedes any gate consult.
4. **Using server annotations to auto-allow.** `readOnlyHint: true` from an untrusted server is a claim, not a classification (02-05's spec Warning); the lattice is your reviewed table.
5. **Raw model arguments in the approval prompt.** The digest plus the reviewed effect line is the instrument; pasting steerable payload at a tired human is a rubber-stamp generator.
6. **Modified args skipping validation.** The human's replacement arguments re-enter the same pydantic validate → scope → execute path; a gate decision is not a license to skip checks.
7. **Per-goal consent without bounds.** "You may write during this goal" is abdication; the bound set (tool, predicate, call count, expiry) is what makes granularity safe.
8. **Interrupts only at the end.** A checkpoint that runs after the final iteration inspects a corpse; the interrupt lives at every iteration boundary.
9. **Unaudited gate events.** Every refusal, approval, and modification lands in the 04-08 chain; a gate whose decisions are not recorded is a gate you cannot defend in a postmortem.
10. **Treating HITL as a UI string.** "The user can click confirm" is not a design; the design is the position (between decision and action), the types (request, decision), the lattice, and the records.

## 12. Security Implications

- **The gate is the layer that holds when the model is steered.** 04-05's closing argument, made architectural: an injected instruction can produce any *request*; only a gate decision produces an *effect* on the write path. Read-only-first (01-14) plus the lattice means a fully steered model with zero approvals can still read — and nothing else.
- **Never-actions bound the blast radius of total compromise.** If every control above fails — injection, steering, a coerced approval — the refusal set still holds, because it is policy, not process. Write it down and keep it small and current.
- **Approval requests are digest-carried.** The raw arguments never need to cross into the human interface (04-08's args-digest reasoning); the audit record remains recomputable evidence.
- **Consent records are the accountability artifact.** Per-session and per-goal consents are themselves privileged state: record their bounds and usage in the audit chain, expire them, and treat a consent ledger that outlives its session as an incident.
- **The interrupt is a containment control.** Pausing mid-run is how a steered or drifting agent gets contained without killing evidence — the transcript is the durable record, and abort writes a terminal audit entry.

## 13. Performance Considerations

- **Human latency dominates the write path.** Per-call consent costs seconds-to-minutes per write; per-session and per-goal consent exist to buy that back — and the bounds, not bravado, are what keep the purchase safe.
- **The gate adds microseconds when not asking.** Classification is a dict lookup; the ledger hit is a linear scan over a short list; digest is one SHA-256 over a small JSON. The expensive path is only the one that asks a human — which is the point.
- **The interrupt costs one boolean per iteration.** There is no performance argument against it.
- **Keep approval requests small.** A 200-token request (tool, digest, effect line) renders fast and gets read; a pasted 4,000-token context gets skipped — which converts the gate into the rubber stamp you were designing against.
- **Batch reads, gate writes individually.** The loop may execute several read calls between gates; the gate's latency budget is spent only where the lattice says it must be.

## 14. Engineering Trade-offs

| Decision | Wins | Costs |
|---|---|---|
| Gate before every write | The control that holds when reading fails | Human latency on the write path (the doctrine accepts this) |
| Never-action tier | Bounded worst case under total compromise | Policy maintenance; occasional "we really need it today" exceptions — which are policy changes, not approvals |
| Structured decisions (approve/modify/deny) | Testable, auditable, revalidatable | No "maybe"; ambiguous cases escalate instead |
| Transcript-level interrupt | True inspection, tamper-evident trail | The transcript must exist and be complete — 05-09's durable record is a dependency |
| Per-goal consent | Autonomy for repetitive safe patterns | Bounds must be written and reviewed; a bad bound repeats a bad write |
| Scripted gate in tests | Deterministic; asserts the gate's behavior, not a human's | Live-gate ergonomics are untested by the battery (run those separately) |

## 15. Official References

All URLs accessed 2026-12-26 (papers re-verified on arxiv that date per the season anchor sheet).

- Season 04 lesson 04-08 (the write gate: scope + approval as independent controls; the audit record carrying the approval decision): `seasons/season-04/lessons/04-08-audit-trails-rate-limiting-resource-management.md`
- Season 04 lesson 04-05 (the action boundary; why model-side "approval" is not a control): `seasons/season-04/lessons/04-05-prompt-injection-and-tool-poisoning.md`
- Season 02 lesson 02-05 (tool definitions; the annotations-untrusted Warning): `seasons/season-02/lessons/02-05-tools.md`
- Season 01 lesson 01-14 (read-only defaults; a tool result never directly triggers a write): `seasons/season-01/lessons/01-14-function-calling-structured-outputs-tool-use.md`
- Season 05 lesson 05-06 (the reflection ladder's escalation — the path that terminates in this chapter's gate and interrupt): `seasons/season-05/lessons/05-06-reflection-and-self-correction.md`
- MCP specification — server/tools (annotations are hints; clients MUST consider them untrusted from untrusted servers): https://modelcontextprotocol.io/specification/2026-07-28/server/tools
- Ollama API reference (`/api/chat` shapes used by the loop and the gate's surrounding harness): https://github.com/ollama/ollama/blob/main/docs/api.md
- pydantic v2 documentation (the validation path modified arguments re-enter): https://docs.pydantic.dev/latest/

## 16. Practical Exercises

Full set in `exercises/exercise-05-07.md`. Highlights:

1. **The lattice, enforced** — classify the fleet table; prove the never-action refusal happens before the gate.
2. **The modified-args path** — a gate that edits the model's arguments; revalidation and the audit trail.
3. **Debug: the inverted gate** — an approval flow that asks the model (or approves after execution); find the inversion, state the invariant it broke.
4. **Design: the consent policy** — per-call / per-session / per-goal bounds for the fleet, written as `ConsentBound` fixtures.
5. **Advanced: the interrupt** — pause mid-loop, inspect the transcript, abort cleanly with terminal audit records.

## 17. Knowledge Review

1. **Q:** Where does the approval gate sit, and what is its invariant? **A:** Between the model's decision and the action, inside the executor: nothing in the model's context — tool results, injected text, reflection notes — can cause an effect on a write-shaped tool; only a gate decision can.
2. **Q:** What are the lattice's three tiers, and why can approval never unlock the third? **A:** READ_ONLY (default), GATED_WRITE (action-matched scope + approval), NEVER (refused regardless). Approval cannot unlock NEVER because consent licenses requests while policy defines what is requestable at all — the refusal precedes the gate, so no approval record for it can exist.
3. **Q:** What are the three escalation triggers, and which one must be schema'd to be trustworthy? **A:** Confidence (the model says unsure), ambiguity (multiple valid interpretations), blast radius (irreversible actions). Confidence is only trustworthy as a schema'd planner field — prose hedging is model behavior, not a control.
4. **Q:** What happens to gate-modified arguments before execution? **A:** They re-enter the same validation path as the model's arguments — pydantic validate, scope check, execute — because the decision is an input to the pipeline, not a license to skip it.
5. **Q:** What must a per-goal consent include to be safe? **A:** Explicit bounds: the tool, the predicate/argument constraints, a call limit, and an expiry — recorded in the audit chain so a postmortem can answer exactly what the approval covered.

## 18. Chapter Examination

Take the closed-book quiz: `assessments/season-05/quizzes/quiz-05-07.md` (100 points, pass ≥ 80).
