"""The supervisor — 06-02's decompose/delegate/aggregate, the task
lifecycle, the bounded re-dispatch, and the prohibition (no tools,
no scopes — the builder's construction-time invariant)."""
from __future__ import annotations

import asyncio
from enum import Enum
from typing import Any

from pydantic import BaseModel, Field, model_validator

from .substrate import AuditChain, ScriptedReasoner, digest


class TaskStatus(str, Enum):
    WORKING = "working"
    INPUT_REQUIRED = "input_required"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"

    @classmethod
    def terminal(cls) -> tuple["TaskStatus", ...]:
        return (cls.COMPLETED, cls.FAILED, cls.CANCELLED)


class Delegation(BaseModel):
    """06-02's envelope: the grants are intent, never capability."""
    delegation_id: str
    to: str
    sub_goal: str = Field(max_length=300)
    budget_grant: int = Field(gt=0)
    authority_grant: str = Field(default="read the fleet and report")
    deadline_ms: int = Field(default=10_000, gt=0)
    context: tuple[str, ...] = Field(default=())
    retries: int = Field(default=0, ge=0, le=1)
    predecessor: str | None = None
    depends_on: tuple[str, ...] = Field(default=())

    @model_validator(mode="after")
    def _verifiable(self) -> "Delegation":
        verbs = ("diagnose", "check", "restart", "draft", "verify", "collect",
                 "isolate", "measure", "produce", "report")
        if not any(self.sub_goal.lower().startswith(v) for v in verbs):
            raise ValueError(
                "sub_goal must start with a verifiable verb (diagnose/check/"
                "restart/draft/verify/...) — vague sub-goals are the #1 "
                "specification failure")
        return self


class TaskPlan(BaseModel):
    goal: str
    delegations: tuple[Delegation, ...] = Field(min_length=1, max_length=8)
    confidence_policy: str = Field(default="min")

    @model_validator(mode="after")
    def _conservation(self) -> "TaskPlan":
        """06-02's _validate_grants as schema: the plan's grants may not
        exceed the team budget — but the budget is the caller's, so here
        we enforce the *pairwise* rule the schema CAN see: no delegation
        may grant more than the plan's largest grant (a structural bound
        the runtime's _validate completes against the actual budget)."""
        grants = [d.budget_grant for d in self.delegations]
        if grants and max(grants) > 25_000:
            raise ValueError("budget inheritance violated: a delegation "
                             "exceeds the maximum team grant (25k)")
        return self


class Finding(BaseModel):
    finding_type: str
    payload: dict[str, Any] = Field(default_factory=dict)


class ResultEnvelope(BaseModel):
    delegation_id: str
    status: TaskStatus
    finding: Finding | None = None
    confidence: float = Field(default=0.0, ge=0.0, le=1.0)
    cost_tokens: int = Field(default=0, ge=0)
    artifacts: tuple[str, ...] = Field(default=())
    notes: str = Field(default="", max_length=400)
    evidence: tuple[str, ...] = Field(default=())


class SupervisorForbidden(RuntimeError):
    """The prohibition violated: the supervisor tried to act."""


class Supervisor:
    """The three duties + the prohibition. The registry and scopes do
    not exist on this class — by construction (the builder's invariant)."""

    def __init__(self, reasoner: ScriptedReasoner, roster: tuple[str, ...],
                 audit: AuditChain) -> None:
        self._reasoner = reasoner
        self._roster = tuple(roster)
        self._audit = audit
        self.budget_spent = 0
        self.replans = 0
        self.escalations = 0

    def decompose(self, goal: str, budget: int) -> TaskPlan:
        """The typed decomposition: the plan is validated (grants, roster,
        authority) before anything runs."""
        payload = {"model": "llama3.2", "stream": False,
                   "messages": [
                       {"role": "system",
                        "content": ("You are the incident supervisor. Decompose "
                                    "the goal into delegations to your roster: "
                                    + ", ".join(self._roster))},
                       {"role": "user", "content": goal}],
                   "format": TaskPlan.model_json_schema()}
        response = self._reasoner.chat(payload)
        plan = TaskPlan.model_validate_json(response["message"]["content"])
        self._validate(plan, budget)
        self._audit.append(method="supervisor/decompose", decision="executed",
                          args_digest=digest({"goal": goal,
                                                              "delegations": len(plan.delegations)}))
        return plan

    def _validate(self, plan: TaskPlan, budget: int) -> None:
        granted = sum(d.budget_grant for d in plan.delegations)
        if granted > budget:
            raise SupervisorForbidden(
                f"plan grants {granted} but the team budget is {budget} — "
                "budget inheritance")
        for d in plan.delegations:
            if d.to not in self._roster:
                raise SupervisorForbidden(
                    f"delegation to unknown specialist {d.to!r} — the roster "
                    "is the allowlist")

    async def delegate_all(self, plan: TaskPlan,
                           run_specialist) -> list[ResultEnvelope]:
        """The DAG-respecting dispatch under the governor, with the
        bounded re-dispatch (rung 1) and the escalation (rung 3)."""
        done: dict[str, ResultEnvelope] = {}
        pending = list(plan.delegations)
        while pending:
            ready = [d for d in pending
                     if all(dep in done for dep in d.depends_on)]
            if not ready:
                raise SupervisorForbidden("cyclic depends_on — not a DAG")
            for d in ready:
                env = await run_specialist(d)
                done[d.delegation_id] = env
                self.budget_spent += env.cost_tokens
                self._audit.append(
                    method=f"supervisor/delegate:{d.to}:{d.delegation_id}",
                    decision="executed" if env.status is TaskStatus.COMPLETED else "blocked",
                    args_digest=digest({"sub_goal": d.sub_goal,
                                                        "status": env.status.value}))
                # rung 1: re-dispatch once with failure context
                if env.status is TaskStatus.FAILED and d.retries == 0:
                    d2 = d.model_copy(update={
                        "retries": 1, "predecessor": d.delegation_id,
                        "delegation_id": d.delegation_id + "-r1",
                        "context": d.context + (f"prior failure: {env.notes}",)})
                    self._audit.append(
                        method=f"supervisor/redispatch:{d.to}",
                        decision="executed",
                        args_digest=digest({"retry_of": d.delegation_id}))
                    env2 = await run_specialist(d2)
                    done[d2.delegation_id] = env2
                    self.budget_spent += env2.cost_tokens
                    if env2.status is not TaskStatus.COMPLETED:
                        self.escalations += 1
                elif env.status is not TaskStatus.COMPLETED:
                    self.escalations += 1
                pending.remove(d)
        return list(done.values())

    def aggregate(self, plan: TaskPlan,
                  results: list[ResultEnvelope]) -> dict[str, Any]:
        """The fold: typed findings, deterministic where possible, the
        declared confidence policy."""
        completed = [r for r in results if r.status is TaskStatus.COMPLETED]
        confidences = [r.confidence for r in completed] or [0.0]
        if plan.confidence_policy == "min":
            confidence = min(confidences)
        elif plan.confidence_policy == "mean":
            confidence = sum(confidences) / len(confidences)
        else:
            confidence = max(confidences)
        answer = {
            "status": "completed" if len(completed) == len(results) else "partial",
            "confidence": round(confidence, 3),
            "findings": [r.finding.payload for r in completed if r.finding],
            "evidence_marks": sorted({m for r in completed
                                      for m in r.evidence}),
            "cost_tokens": self.budget_spent,
            "delegations": len(results),
        }
        self._audit.append(method="supervisor/aggregate", decision="executed",
                          args_digest=digest({"status": answer["status"],
                                                              "n": len(results)}))
        return answer
