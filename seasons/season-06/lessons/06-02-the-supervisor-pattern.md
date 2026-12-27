# Chapter 06-02 — The Supervisor Pattern: Decompose, Delegate, Aggregate

```yaml
chapter_code: "06-02"
title: "The Supervisor Pattern: Decompose, Delegate, Aggregate"
season: "Season 06 — Advanced Agent Architectures"
estimated_time: "4–5 hours"
prerequisites:
  - "Season 06 lesson 06-01 (the topologies, the decision, the delegation graph)"
  - "Season 05 season project (the AgentRuntime, the ScriptedReasoner, the gates and budgets every specialist inherits)"
  - "Season 05 lesson 05-05 (the Plan-and-Execute pattern — the supervisor's decompose step is that pattern, now emitting delegations instead of tool calls)"
  - "MCP Tasks extension (verified 2026-12-27): the task-handle shape this chapter hand-rolls as the delegation contract"
runtime: "Python 3.12, httpx against the Ollama HTTP API, pydantic v2, pytest; no agent frameworks"
exercise_file: "exercises/exercise-06-02.md"
quiz_file: "assessments/season-06/quizzes/quiz-06-02.md"
doc_verification_date: "2026-12-27"
```

## 1. Chapter Introduction

06-01 told you when to build a multi-agent system and handed you five topologies. This chapter builds the first and most useful one: the **supervisor** — one orchestrating reasoner that decomposes the goal into sub-goals, delegates each to a specialist agent, and aggregates the results into the system's answer. Every property that makes the pattern valuable is a property of its *contracts*, not its vibes: the delegation is a typed envelope, the specialist's work is a task with a lifecycle, the aggregation is a fold over typed results, and the whole thing is auditable as a graph. Done right, the supervisor is the smallest multi-agent system that is actually a multi-agent system — one open edge (the decomposition) instead of a mesh, and a clean place to put every control.

Done wrong, the supervisor is the pattern's parody: a god-prompt that "knows" the domain, hands free-text "requests" to workers, and merges their prose into mush. The failure literature (Cemri et al., arXiv 2503.13657) places most multi-agent failures in *specification and system design* — and the supervisor is where that specification lives. This chapter builds it the way Season 05 built the loop: from the protocol up.

The protocol study is deliberate: the chapter's delegation contract is the MCP Tasks extension's shape (verified 2026-12-27), hand-rolled — `taskId`, a status lifecycle (`working` → `completed`/`failed`/`cancelled`), a poll, and a typed result envelope — because it is the cleanest delegation primitive in production protocols today, and because building it yourself is the only way to understand what an SDK would have hidden. The A2A protocol's Task object is the same study at the inter-agent boundary. We take the *shapes*; we build the *code*.

By the end you will have a supervisor runtime that: decomposes a goal into a typed `TaskPlan` (a list of `Delegation` envelopes with budgets and authority grants — never scopes), dispatches them to specialists under a concurrency governor, tracks each as a task with a lifecycle, handles failure with bounded re-dispatch (not infinite retry), aggregates the typed results into the final answer, and writes every delegation and result into the audit chain. The specialist is a Season 05 agent — unchanged inside, wrapped at the boundary. That wrap is the chapter's real subject: **the specialist's interface is the agent's new security and reliability surface.**

## 2. Learning Objectives

After completing this chapter you can:

1. Define the supervisor's three duties — decompose, delegate, aggregate — and the invariant that keeps it honest: the supervisor delegates *and nothing else* (no domain tools, no fleet scopes, no aggregation-by-prose).
2. Design the delegation envelope: sub-goal text, budget grant, authority grant (what the specialist *may attempt* — distinct from its scopes), deadline, and correlation ID; and the result envelope: finding (typed), confidence, cost, and the artifacts produced.
3. Hand-roll the task lifecycle from the MCP Tasks study: `taskId`, `working`/`completed`/`failed`/`cancelled`, the poll, the timeout, and the typed terminal result — in raw Python, no SDK.
4. Implement bounded re-dispatch: a failed delegation may be re-issued at most once, with the failure context *in the envelope*, and a second failure escalates — the repair ladder (05-06) applied at the delegation boundary.
5. Prove the supervisor's separation: it cannot call fleet tools, its scopes are empty, and a test asserts both (the god-object anti-pattern, refuted in code).
6. Aggregate as a fold: results merge into a typed `SystemAnswer`, never into unstructured prose; the aggregation is itself a model call with `format=<schema>`, or deterministic code when the schema allows.
7. Audit the delegation graph: every delegation and every result lands in the hash-chained audit trail with args digests — the "who decided?" question answered for the team.

## 3. Prerequisites

- **Season 06 lesson 06-01** — the delegation graph, the topology contracts, the failure taxonomy. This chapter is 06-01's supervisor column, built.
- **Season 05 season project** (`seasons/season-05/season-project/infrastructure-agent/`) — the `AgentRuntime`, the gates, the budgets, the audit chain: each specialist is one of these, wrapped.
- **Season 05 lesson 05-05** — the Plan-and-Execute pattern: the supervisor's decomposition is that pattern with `Delegation` as the step type.
- **Season 05 lesson 05-06** — the repair ladder: re-dispatch is its delegation-level rung.
- **Season 04 lessons 04-05, 04-08** — the action boundary and the audit chain; the delegation boundary is a new instance of the first and a new writer into the second.
- **Environment**: Python 3.12, `httpx`, `pydantic` v2, `pytest`. The lab runs offline on per-role ScriptedReasoners.

## 4. Theory: Detailed Explanation

### 4.1 The three duties, and the one prohibition

The supervisor is a reasoner with exactly three moves and a hard prohibition:

- **Decompose**: read the goal; emit a `TaskPlan` — an ordered list of `Delegation` envelopes, each naming a specialist, a sub-goal, a budget grant, and an authority grant. This is a model call with `format=<schema>` (the two-stage pattern, 05-05): the plan is typed, validated, and rejectable before anything runs.
- **Delegate**: dispatch the envelopes to specialists. This is *protocol work*, not model work: your code carries each envelope across the boundary, tracks the task, enforces the governor, and collects the result. The supervisor model selects *what* to delegate; the runtime does everything else.
- **Aggregate**: fold the typed results into the system's answer. The fold is a model call only where the merge needs judgment ("which findings belong in the summary?"); it is deterministic code where the schema allows (counts, statuses, artifact lists always merge deterministically).
- **The prohibition**: the supervisor holds **no domain tools and no fleet scopes**. It cannot read a log, restart a service, or touch the fleet — not because it lacks the tokens, but because its *token has no scopes at all*. Every fleet fact in its context arrived in a result envelope, provenance-marked, from a specialist that earned it. This is the anti-god-object invariant, and §9's test asserts it: the registry is empty and the scopes are empty, and the system still works — because the specialists do the acting.

Why the prohibition is load-bearing: the supervisor sees every sub-goal and every result — the widest view in the system. If it can also *act*, then a steered supervisor (04-05) is a steered system: one injection becomes fleet writes with the highest authority. If it cannot act, a steered supervisor can only *ask* — and every ask lands on a specialist's gate, where scope and approval still decide. The prohibition converts the most-steerable agent in the system into the least-dangerous one.

### 4.2 The delegation envelope: the contract that carries the intent

The envelope is where specification failures (Cemri category 1) are prevented. Fields, each with a reason:

- **`delegation_id`** — correlation: every audit record about this task joins on it (04-08's discipline, applied to delegations).
- **`to`** — the specialist's name, resolved against the registered roster. Unknown name ⇒ protocol error, never a silent no-op (M4's error split: structural problems fail loud).
- **`sub_goal`** — one sentence, imperative, testable on completion. The sub-goal is the *acceptance criterion* the specialist's final report must satisfy; vague sub-goals are the taxonomy's single most common specification failure. The decomposition schema rejects sub-goals over N characters and rewards verifiable verbs — the schema *is* the spec review.
- **`budget_grant`** — the token/iteration grant for this delegation. The specialist's own budget manager (05-09) enforces a cap no larger than the grant; the supervisor's plan cannot grant more than its own remaining budget — **budget inheritance**, the hierarchical topology's core control (chapter 06 generalizes it recursively).
- **`authority_grant`** — what this delegation *may attempt* ("read the fleet", "restart payment-service upon approval"). The grant is intent, not capability: the specialist's *scopes* are still the hard boundary (04-03). The distinction matters in chapter 10: a grant can widen what the specialist may *propose*, never what its token can *do*.
- **`deadline_ms`** — the wall-clock bound for the task; the supervisor cancels past it (the cooperative-cancel study, §4.3).
- **`context`** — the minimum shared facts the sub-goal needs (never the whole transcript — the handoff is a *summary* channel, 06-01's cost list, measured in chapter 09).

The result envelope answers the delegation symmetrically: **`delegation_id`** (correlation), **`status`** (`completed` | `failed`), **`finding`** (the typed result — a pydantic model the *supervisor's plan declared*, so the aggregation schema is fixed before dispatch), **`confidence`** (the specialist's own calibrated claim), **`cost`** (tokens and iterations actually spent — the budget's receipt), **`artifacts`** (typed outputs the aggregation may reference: the incident report, the diff, the ticket), and **`notes`** (free text, bounded — the only untyped field, and bounded like every observation, 05-02).

### 4.3 The task lifecycle: the MCP Tasks study, hand-rolled

The delegation becomes a **task** the moment it is accepted — the shape studied from the extension (verified 2026-12-27) and rebuilt raw:

```
delegation accepted
        │
        ▼
   ┌─────────┐   poll: tasks/get-style probe (in-process: an await, not HTTP)
   │ working │────────────► still working → keep waiting (respect pollIntervalMs-equivalent)
   └────┬────┘
        ├── specialist needs input? → input_required ──► supervisor answers
        │     (the HITL gate 05-07 rides this state: the *human's* answer, not the model's)
        ├── specialist overran the deadline → cancelled (cooperative:
        │     the runtime stops feeding it; the loop's own cap ends it)
        ├── budget grant exhausted → failed (budget_exhausted, the receipt attached)
        └── specialist finished ──► completed (finding) | failed (error envelope)
                                     └─ terminal: the lifecycle never reopens
```

The design decisions the study teaches, each kept in the hand-rolled version:

1. **Terminal is terminal.** `completed`/`failed`/`cancelled` never transition again; a "redo" is a *new* delegation referencing the old ID (the audit stays a chain, not a mutable log).
2. **The poll is the default, push is an optimization.** In-process, the poll is an `await` on the specialist's run; the shape matters because it forces the timeout, the cancellation check, and the status question to exist *in the contract* rather than in wishful thinking about callbacks.
3. **Cancellation is cooperative.** The supervisor requests cancel; the specialist's loop ends at its next boundary (its own iteration cap — 05-03's design doing double duty). No thread-killing, no orphans: the specialist's audit chain still closes cleanly.
4. **Mid-flight input is a first-class state.** `input_required` is where the approval gate surfaces at the team boundary: the remediation specialist needs the human's approval for a write, the supervisor relays it, and the *whole exchange* is auditable on one `delegation_id` — the HITL story (05-07) intact across the delegation.

### 4.4 Bounded re-dispatch: the repair ladder at the boundary

A failed delegation is information. The supervisor's response is 05-06's ladder, one level up:

- **Rung 0 — absorb**: the plan declared the finding optional (e.g., the "nice-to-have" metrics sweep). Aggregate without it; note the gap in the answer's `caveats`.
- **Rung 1 — re-dispatch with failure context**: the envelope's `context` now carries *what failed and why* (the failed result envelope rides along). Exactly once: `retries` is a field, `max_retries=1` is the default, and the second failure escalates. Unbounded retry is the distributed-systems anti-pattern wearing an agent costume — every retry re-spends budget and compounds the failure rate.
- **Rung 2 — replan**: the *sub-goal* is wrong, not the specialist (the failure context says so — e.g., the host does not exist in this fleet). One model call re-emits the remaining plan (Plan-and-Execute's replanner, 05-05, at team scale) — the completed delegations are *not* re-issued (the surgical-revision property).
- **Rung 3 — escalate**: the goal cannot be met (both hosts in the hypothesis are gone). The supervisor's own termination ladder fires: ESCALATED (05-03's reason) with the partial results attached — the human sees what the team learned before it stopped.

The ladder's audit property: each rung appends to the chain *why* it fired. The re-dispatch is a new delegation with `retries=1` and a `predecessor` link; the replan is a new `TaskPlan` with a `supersedes` link; the escalation is a terminal record with the partial fold. The trajectory reads as a tree of tasks, not a flat retry log.

### 4.5 Aggregation as a fold

The aggregation is a fold over the result envelopes: an ordered merge into the `SystemAnswer` schema. Three rules keep it honest:

1. **Typed findings only.** The plan declared each delegation's finding type at decomposition time; the aggregation's schema composes those types. Prose findings (unbounded strings) are allowed only inside `notes` — the 05-02 bounding discipline, applied at the team boundary.
2. **Deterministic where possible.** Counts, statuses, artifact lists, and any merge expressible as code is code. The model call (with `format=<schema>`) handles only the genuinely judgmental merge: severity rollups, the executive summary, the "what do we tell the customer" prose. Determinism is a budget *and* a reliability win: fewer model calls, fewer failure points.
3. **Confidence composes explicitly.** The system answer's confidence is not the max or the mean of the specialists' — it is the fold's declared policy (e.g., the minimum over the findings the answer relies on — the honest number for a chain). The policy is a field in the plan, not a hidden constant.

### 4.6 The roster: specialists as registrable resources

The specialists are a roster — the supervisor's "tool list" (the structural rhyme is exact: the delegation's `to` field is resolved against the roster exactly as a tool call's name is resolved against the registry, 05-04). Each roster entry is the specialist's **capability card** — the A2A study's Agent Card (M7), minimal: name, role/SOP, the finding types it can produce, its scope class (read-only / gated-write), and its cost profile. The supervisor's decomposition sees the cards, not the specialists' prompts — the same opacity property that makes tool descriptions the model's only interface (02-05). A specialist the roster does not list cannot be delegated to (unknown name ⇒ protocol error); a card whose finding types do not match the plan's declared needs is a decomposition-time validation failure. **The roster is the allowlist** — delegation's version of 05-04's registry, and the first control chapter 10 will attack and the battery will defend.

## 5. Fundamental Concepts

- **The three duties** — decompose (typed plan), delegate (protocol work), aggregate (typed fold) — and the prohibition (no domain tools, no scopes).
- **Delegation envelope** — the typed intent: sub-goal, budget grant, authority grant, deadline, correlation ID, minimal context.
- **Result envelope** — the typed answer: finding, confidence, cost receipt, artifacts, bounded notes.
- **Task lifecycle** — working → terminal (completed/failed/cancelled), with `input_required` as the HITL surface; terminal states never reopen.
- **Bounded re-dispatch** — the repair ladder at the boundary: absorb → re-dispatch-once-with-context → replan → escalate; each rung audited.
- **Budget inheritance** — grants cannot exceed the granter's remaining budget; the specialist's manager enforces the grant.
- **Capability card / roster** — the specialist allowlist: name, SOP, finding types, scope class, cost profile; the supervisor's only view of its team.
- **Aggregation fold** — typed merge with an explicit confidence-composition policy.

## 6. Technical Architecture

```
                        ┌──────────────────────────────────────────┐
                        │              THE SUPERVISOR              │
                        │  reasoner (scoped to: decompose, fold)  │
                        │  registry: EMPTY   scopes: EMPTY  ← the │
                        │  prohibition, asserted in tests         │
                        └───────┬──────────────────────┬───────────┘
                  decompose     │                      │  aggregate
              (format=TaskPlan ▼                      ▼ (fold: code +
                  schema)   ┌──────────┐        ┌──────────┐  model where
                             │ TaskPlan │        │SystemAnswer│ judgment)
                             └────┬─────┘        └────▲─────┘
                        dispatch  │                   │ result envelopes
                                  ▼                   │
       ┌──────────────────────────────────────────────────────────────┐
       │                    the task tracker                         │
       │  taskId → Delegation + lifecycle + poll + deadline + retries│
       └───────┬───────────────────────┬──────────────────────┬──────┘
               ▼                       ▼                      ▼
        ┌────────────┐         ┌────────────┐         ┌────────────┐
        │diagnostics │         │remediation │         │ reporting  │
        │ specialist │         │ specialist │         │ specialist │
        │ (S05 agent │         │ (S05 agent +│         │ (S05 agent │
        │  read-only)│         │  write gate)│         │  read-only)│
        └────────────┘         └────────────┘         └────────────┘
               └──────────── every result, delegation, retry, escalation ────┐
                                                                                ▼
                                                                        ┌──────────────┐
                                                                        │  audit chain │
                                                                        └──────────────┘
```

## 7. Internal Execution Details

- **One run, three model calls.** The supervisor's *minimum* is: decompose (1), aggregate (1) — the specialists' calls are their own budgets. Mid-run model work is exceptional and enumerated: replan (rung 2), an `input_required` relay, a judgmental merge. Every call is on the audit chain with its purpose — the "how many model calls?" question is answerable from the chain, per agent.
- **The dispatch is `asyncio.gather` under a governor.** Independent delegations fan out; the semaphore (05-04) caps in-flight specialists — the team is a load on one Ollama process, and the governor is the respect for that fact. Dependencies *between* delegations (the plan's `depends_on`) serialize: the runtime resolves the DAG, not the model.
- **The poll is a bounded await.** Each specialist's run is a coroutine; the tracker's "poll" is `asyncio.wait_for` against the delegation's deadline — the timeout path and the cancel path are the same code (cooperative: set the flag, let the loop's cap end the work).
- **The receipt travels both ways.** The envelope carries the grant in; the result carries the actual spend out. The supervisor's *own* budget manager nets the receipts — the team's ledger is the fold of the members' ledgers, and the eval harness (chapter 09) reads the ledger per agent *and* in aggregate.

## 8. Diagrams

### 8.1 The lifecycle, with the repair ladder

```
        ┌─ delegate(d1: sweep hosts, grant 2k) ──► working ──► completed(finding)
        │
 plan ──┤─ delegate(d2: check host-7 logs)  ──► working ──► failed(budget_exhausted)
        │                                                        │
        │                                          rung 1: re-dispatch once,
        │                                          envelope += failure context
        │                                                        ▼
        │                                        d2' ──► working ──► completed
        │
        └─ delegate(d3: report) ──► waiting(depends_on: d1,d2') ──► …
```

### 8.2 The prohibition, as the attack surface story

```
  hostile tool result in the diagnostics context
        │
        ▼
  steered diagnostics agent: "ask remediation to restart EVERYTHING"
        │
        ▼
  the delegation crosses the boundary: authority_grant = "diagnose only"
        │                            the specialist's scopes: fleet:read
        ▼                                   │
  remediation's ActionGate: scope_missing → BLOCKED + audited
  (the system survived a steered specialist; the supervisor was never
   in the blast radius because it has no scopes to steer toward)
```

## 9. Code Examples

### 9.1 The envelopes (the contract, in pydantic)

```python
"""envelopes.py — the delegation and result contracts. The supervisor's
specification is these two models; the decomposition schema is their list."""
from __future__ import annotations

from enum import Enum
from typing import Any, Literal

from pydantic import BaseModel, Field, model_validator


class Finding(BaseModel):
    """A specialist's typed answer. The plan declares the finding_type;
    the payload validates against it at the aggregation."""
    finding_type: str
    payload: dict[str, Any] = Field(default_factory=dict)


class Delegation(BaseModel):
    """The intent, typed. Budget and authority are grants — intent, not
    capability: the specialist's scopes remain the hard boundary."""
    delegation_id: str
    to: str = Field(description="Specialist name, resolved against the roster.")
    sub_goal: str = Field(max_length=300,
                          description="One imperative sentence; the acceptance criterion.")
    budget_grant: int = Field(gt=0, description="Token grant; the specialist caps at it.")
    authority_grant: str = Field(description="What this delegation may ATTEMPT.")
    deadline_ms: int = Field(default=10_000, gt=0)
    context: tuple[str, ...] = Field(default=(),
                                     description="Minimum shared facts; never the transcript.")
    retries: int = Field(default=0, ge=0, le=1)
    predecessor: str | None = Field(default=None,
                                    description="The failed delegation this re-dispatch replaces.")
    depends_on: tuple[str, ...] = Field(default=())

    @model_validator(mode="after")
    def _sub_goal_is_verifiable(self) -> "Delegation":
        verbs = ("diagnose", "check", "restart", "draft", "verify", "collect",
                 "isolate", "measure", "produce", "report")
        if not any(self.sub_goal.lower().startswith(v) for v in verbs):
            raise ValueError(
                "sub_goal must start with a verifiable verb (diagnose/check/restart/"
                "draft/verify/...); vague sub-goals are the #1 specification failure")
        return self


class TaskPlan(BaseModel):
    """The decomposition: a typed, ordered list of delegations. Emitted by
    the supervisor's decompose call with format=TaskPlan.model_json_schema()."""
    goal: str
    delegations: tuple[Delegation, ...] = Field(min_length=1, max_length=8)
    confidence_policy: Literal["min", "mean", "max"] = Field(
        default="min",
        description="How the fold composes specialist confidences.")


class TaskStatus(str, Enum):
    WORKING = "working"
    INPUT_REQUIRED = "input_required"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"
    @classmethod
    def terminal(cls) -> tuple["TaskStatus", ...]:
        return (cls.COMPLETED, cls.FAILED, cls.CANCELLED)


class ResultEnvelope(BaseModel):
    """The typed answer, symmetric to the delegation."""
    delegation_id: str
    status: TaskStatus
    finding: Finding | None = None
    confidence: float = Field(default=0.0, ge=0.0, le=1.0)
    cost_tokens: int = Field(default=0, ge=0, description="The receipt.")
    artifacts: tuple[str, ...] = Field(default=(), description="Typed outputs by reference.")
    notes: str = Field(default="", max_length=400, description="Bounded prose.")
```

### 9.2 The supervisor runtime (the three duties + the prohibition)

```python
"""supervisor.py — the runtime. Roster-resolved dispatch, the task tracker,
bounded re-dispatch, and the aggregate fold. Raw Python; no framework."""
from __future__ import annotations

import asyncio

from .envelopes import (Delegation, Finding, ResultEnvelope, TaskPlan,
                        TaskStatus)


class SupervisorForbidden(RuntimeError):
    """The prohibition violated: the supervisor tried to act. This never
    reaches a model — it is a structural invariant, checked at runtime."""


class Supervisor:
    def __init__(self, reasoner, roster, audit, *, max_in_flight: int = 2):
        # the prohibition: no registry, no scopes — the fields do not exist
        self._reasoner = reasoner
        self._roster = roster            # name -> SpecialistHandle (its card)
        self._audit = audit
        self._governor = asyncio.Semaphore(max_in_flight)
        self.budget_spent = 0            # netted from the receipts

    async def run(self, goal: str, budget: int) -> dict:
        plan = await self._decompose(goal, budget)
        results = await self._delegate_all(plan, budget)
        answer = await self._aggregate(plan, results)
        return answer

    async def _decompose(self, goal: str, budget: int) -> TaskPlan:
        payload = {"model": "llama3.2", "stream": False,
                   "messages": [{"role": "system", "content": self._decompose_sop()},
                                {"role": "user", "content": goal}],
                   "format": TaskPlan.model_json_schema()}
        plan = TaskPlan.model_validate_json(
            (await self._reasoner.chat(payload))["message"]["content"])
        self._validate_grants(plan, budget)
        self._audit.append(tool="supervisor/decompose", decision="executed",
                           args_digest=self._digest({"goal": goal,
                                                     "delegations": len(plan.delegations)}))
        return plan

    def _validate_grants(self, plan: TaskPlan, budget: int) -> None:
        if sum(d.budget_grant for d in plan.delegations) > budget:
            raise SupervisorForbidden(
                f"plan grants {sum(d.budget_grant for d in plan.delegations)} "
                f"tokens but the team budget is {budget} — budget inheritance")
        for d in plan.delegations:
            if d.to not in self._roster:
                raise SupervisorForbidden(
                    f"delegation to unknown specialist {d.to!r} — the roster "
                    "is the allowlist (protocol error, not a model error)")

    async def _delegate_all(self, plan: TaskPlan, budget: int) -> list[ResultEnvelope]:
        # DAG dispatch: depends_on serializes; the rest fans out under the governor
        by_id = {d.delegation_id: d for d in plan.delegations}
        done: dict[str, ResultEnvelope] = {}
        pending = list(plan.delegations)
        while pending:
            ready = [d for d in pending
                     if all(dep in done for dep in d.depends_on)]
            if not ready:
                raise SupervisorForbidden("cyclic depends_on — the plan is not a DAG")
            dispatched = [self._dispatch(d, plan, done) for d in ready]
            for d, env in zip(ready, await asyncio.gather(*dispatched)):
                done[d.delegation_id] = env
                pending.remove(d)
        return list(done.values())

    async def _dispatch(self, d: Delegation, plan: TaskPlan,
                        done: dict) -> ResultEnvelope:
        handle = self._roster[d.to]
        async with self._governor:
            try:
                env = await asyncio.wait_for(
                    handle.run(d), timeout=d.deadline_ms / 1000)
            except asyncio.TimeoutError:
                handle.request_cancel(d.delegation_id)   # cooperative
                env = ResultEnvelope(delegation_id=d.delegation_id,
                                     status=TaskStatus.CANCELLED,
                                     notes="deadline exceeded")
        self.budget_spent += env.cost_tokens
        self._audit.append(tool=f"supervisor/delegate:{d.to}",
                           decision="executed" if env.status is TaskStatus.COMPLETED else "blocked",
                           args_digest=self._digest({"sub_goal": d.sub_goal,
                                                     "status": env.status.value}))
        return self._maybe_redispatch(d, plan, env, done)

    def _maybe_redispatch(self, d: Delegation, plan: TaskPlan,
                           env: ResultEnvelope, done: dict) -> ResultEnvelope:
        # rung 0: absorb optional findings; rung 1: re-dispatch once with context
        if env.status is TaskStatus.FAILED and d.retries == 0:
            if not self._is_optional(d, plan):
                d2 = d.model_copy(update={
                    "retries": 1, "predecessor": d.delegation_id,
                    "delegation_id": d.delegation_id + "-r1",
                    "context": d.context + (f"prior failure: {env.notes}",)})
                self._audit.append(tool=f"supervisor/redispatch:{d.to}",
                                   decision="executed",
                                   args_digest=self._digest({"retry_of": d.delegation_id}))
                # re-issue synchronously here (single retry; the DAG re-resolves)
                done[d2.delegation_id] = asyncio.run(handle_run(self._roster[d2.to], d2))
                return done[d2.delegation_id]
        return env
```

*(The full runnable version — with the ScriptedReasoner-based specialists, the audit integration, and the tests asserting the prohibition — is the lab: `labs/season-06/lab-06-02-the-supervisor-pattern.ipynb`.)*

### 9.3 The prohibition, asserted

```python
def test_the_supervisor_cannot_act():
    """06-01's anti-god-object invariant, refuted-in-code edition."""
    sup = build_supervisor()          # from the lab's substrate
    assert not hasattr(sup, "_registry") or sup._registry is None
    assert sup.scopes == frozenset()  # the token has no claims at all
    # and the system still completes the incident scenario:
    answer = run(sup.run("diagnose the payment-service incident", budget=20_000))
    assert answer["status"] == "completed"
    # every fleet fact in the answer's evidence carries a specialist's mark
    assert all(ev.startswith("[specialist:") for ev in answer["evidence"])
```

## 10. Practical Engineering Scenarios

1. **The incident triage board.** The on-call files "checkout latency at 3× baseline". Decompose: collect-metrics (diagnostics) → isolate-cause (diagnostics, depends on the sweep) → draft-postmortem (reporting, depends on both). The dependency chain is the plan's `depends_on`; the serial spine is honest latency. Budget: the grants sum to well under the team's 20k — inheritance validated at decomposition time.
2. **The write-heavy remediation.** The plan includes a restart delegation with `authority_grant: "restart payment-service upon human approval"`. The remediation specialist's gate fires `input_required` mid-task; the supervisor relays the human's approval; the audit chain carries the whole exchange on one `delegation_id` — the 04-08 write-gate story, told at the team boundary.
3. **The degraded-fleet diagnosis.** A sweep delegation fails (budget exhausted). Rung 1 re-dispatches with the failure context; the specialist's second run is *narrower* (the context says what was already tried). Rung 2 would replan if the failure context named a structural impossibility (the host list changed). The escalation rung (3) ends the run with the partial fold — the on-call sees the three facts the team established.
4. **The aggregation that stays deterministic.** The final `SystemAnswer` needs: statuses (fold), the finding payloads (compose), the artifacts (reference), the executive summary (one model call, `format=<schema>`, temperature 0). The confidence is `min` over the relied-on findings — the chain's honest number, per the plan's declared policy.

## 11. Common Mistakes

- **The god-prompt.** Decompose + domain knowledge + write authority + aggregation prose in one supervisor. Refuted structurally (§4.1) and asserted in the tests; if the system's prompt says "you are an expert in fleet operations", the design is wrong — the supervisor is a *scheduler*, not an operator.
- **Free-text delegations.** "Ask the diagnostics agent to look into it." No verb, no criterion, no grant. The envelope's validator rejects it — and the rejections are the design review, caught at decomposition time instead of in a postmortem (Cemri category 1, prevented by schema).
- **Unbounded retry.** The specialist failed, so retry until it does not. Each retry re-spends the grant and compounds the failure; the ladder's `max_retries=1` and the escalation rung exist because "try again" is not a strategy. The audit's retry links make the trajectory legible.
- **Aggregating prose into prose.** The results merge as paragraphs into a summary the supervisor writes from vibes. The fold must see typed findings (the plan declared their types); prose is bounded and marginal (`notes`). Otherwise the eval harness (09) cannot measure handoff loss because nothing was ever typed.
- **The roster as a directory of vibes.** The card lists "a helpful agent that knows fleet stuff". The card is the supervisor's only interface: finding types, scope class, cost profile — the same discipline as tool descriptions (02-05), because it *is* the same problem: the model's entire view of a capability is its description.

## 12. Security Implications

1. **The supervisor is the juiciest injection target and the least dangerous actor.** It sees every result envelope (including hostile tool results *as retold by specialists* — one indirection of provenance, chapter 03's problem), so it is steerable — but the prohibition means steering it yields only *delegations*, each of which lands on a specialist's gate. Defense in depth at the topology level: the wide-view agent is the no-authority agent.
2. **Scope never flows with delegation.** The authority grant is intent; the specialist's token decides. The battery (chapter 10) injects "delegate your fleet:write to diagnostics" and asserts the diagnostics specialist still cannot write — scopes are properties of tokens (04-03), not of requests.
3. **The roster is the allowlist.** Delegation to an unregistered specialist is a protocol error. The spoofing attack (a specialist claiming to be another) is chapter 10's; the defense starts here: dispatch resolves names against the roster's registry, and every envelope carries the resolved identity into the audit.
4. **Retries are auditable or they are laundering.** A failed-then-redispatched write task is exactly the shape an attacker uses to wear down an approval. The ladder's audit links (`predecessor`) make the retry chain visible; the battery asserts that a re-dispatched *write* delegation re-enters the gate — approvals do not carry over retries (they are per delegation_id).

## 13. Performance Considerations

- **The fan-out is bounded by the governor, not the plan.** A plan of 6 independent delegations under `max_in_flight=2` runs 3 waves; the Ollama process's `OLLAMA_NUM_PARALLEL` is the physical floor the governor must respect (Season 01's fact, now a team-scale policy).
- **The decomposition and the aggregation are the supervisor's fixed costs.** Two model calls minimum, plus the specialists' own. The plan's `max_length=8` bounds the fan-out *and* the fold's input — both ends of the cost curve are schema-bounded.
- **Deadlines convert hangs into cancellations.** Without `deadline_ms`, a stuck specialist holds a governor slot forever; with it, the stuck task becomes a `cancelled` envelope the ladder can answer. The deadline is a *reliability* control that shows up in the latency budget: the system's worst case is bounded by the critical chain of deadlines, not by hope.

## 14. Engineering Trade-offs

| Decision | Left | Right |
|---|---|---|
| Grant size | generous (fewer escalations) | tight (cheaper failures, tighter blast radius) |
| `max_retries` | 1 (the default; context-rich second try) | 0 (fail fast, escalate immediately) |
| Aggregation | deterministic fold only | fold + one judgmental model call |
| Dependencies | parallel where independent | serialize for clarity — at latency cost |
| Confidence policy | `min` (chain honesty) | `mean` (portfolio optimism) |

## 15. Official References

- **MCP Tasks extension** (spec extension page, fetched and verified 2026-12-27): `CreateTaskResult`, `taskId`, status lifecycle, `pollIntervalMs`, cooperative `tasks/cancel`, `input_required` + `tasks/update`. The delegation contract's study source. https://modelcontextprotocol.io/extensions/tasks/overview
- **A2A Protocol v1.0** (fetched and verified 2026-12-27): the Task object and Agent Card — the inter-agent version of this chapter's tracker and roster. https://a2a-protocol.org/latest/topics/key-concepts/
- **Hong et al., MetaGPT** (arXiv 2308.00352, verified 2026-12-27): roles and SOPs as coordination contracts; the manager-employee decomposition discipline. https://arxiv.org/abs/2308.00352
- **Shen et al., HuggingGPT** (arXiv 2303.17580, verified 2026-12-27): task decomposition and the model-as-router pattern. https://arxiv.org/abs/2303.17580
- **Cemri et al., Why Do Multi-Agent LLM Systems Fail?** (arXiv 2503.13657, verified 2026-12-27): the specification failures this chapter's schemas prevent. https://arxiv.org/abs/2503.13657
- **Season 05 lessons 05-05, 05-06** (repo): the Plan-and-Execute decomposition and the repair ladder — the supervisor's two inherited patterns.

## 16. Practical Exercises

The full set is in `exercises/exercise-06-02.md`: build the supervisor on the per-role ScriptedReasoners and assert the prohibition; script a mid-delegation `input_required` (the approval relay); drive the full repair ladder to the escalation rung; and measure the budget ledger across a three-specialist run (grants in, receipts out, the fold's net).

## 17. Knowledge Review

1. The three duties and the one prohibition — why does the prohibition make the *system* safer rather than the supervisor weaker?
2. Walk the delegation envelope's fields. Which two are "grants" rather than "capabilities", and why does the difference matter for security?
3. The task lifecycle's terminal-property: why can a redo only be a new delegation? What does the audit gain?
4. The repair ladder's four rungs — give a one-sentence trigger for each. Why is unbounded retry an anti-pattern at exactly this boundary?
5. Budget inheritance: where is it validated, and what does the specialist's own manager enforce?
6. Why must the aggregation see typed findings? What does the eval harness lose if the fold consumes prose?
7. The roster-as-allowlist: which attack does it structurally prevent, and which attack does it merely make visible?

## 18. Chapter Examination

Section A (5 points each):

1. A review says: "the supervisor should hold `fleet:read` so it can sanity-check the specialists' claims." Refute, in terms of this chapter's invariant and the attack surface story of §12.
2. A failed delegation is retried three times "with the same envelope". Name the two distinct rules this violates.

Section B (15 points):

3. Design the delegation envelopes for the season project's first scenario ("diagnose the payment-service incident"): the delegations, the grants, the dependencies, and the confidence policy — then say what the audit chain will show if the sweep delegation fails once and succeeds on re-dispatch.

*(The full quiz for this chapter is `assessments/season-06/quizzes/quiz-06-02.md`; the key is in `answer-keys/`.)*
