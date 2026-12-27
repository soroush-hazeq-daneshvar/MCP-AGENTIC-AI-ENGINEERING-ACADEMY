"""The composition root and the team runtime — 06-11's build_team()
with construction-time invariants, the team loop, the typed result,
and the three commands' engine (test/demo/eval are the CLI's)."""
from __future__ import annotations

from enum import Enum
from typing import Any, Awaitable, Callable

from pydantic import BaseModel, Field

from .blackboard import Blackboard, BoardEntry, Scheduler, Trigger
from .channel import Dispatcher, Mailbox
from .config import TeamConfig
from .consensus import (CalibrationLedger, adjudicate, detect_conflicts,
                        variance_check)
from .memory import MemoryController
from .pool import TeamPool
from .substrate import AuditChain, FleetSimulator, ScriptedReasoner, Token, digest
from .supervisor import (Delegation, ResultEnvelope, Supervisor, TaskPlan,
                         TaskStatus)


class TeamTermination(str, Enum):
    GOAL_COMPLETE = "goal_complete"
    ITERATION_CAP = "iteration_cap"
    BUDGET_EXHAUSTED = "budget_exhausted"
    ESCALATED = "escalated"
    HUMAN_STOP = "human_stop"


class TeamResult(BaseModel):
    termination: TeamTermination
    report: dict[str, Any] | None = None
    delegations: int = 0
    replans: int = 0
    escalations: int = 0
    budget: dict[str, int] = Field(default_factory=dict)
    flags: tuple[str, ...] = ()
    detail: str = ""


class SpecialistHandle:
    """A specialist as the supervisor sees it: its card + a runner.

    The runner is injected by the runtime: the specialist's own loop
    (its gates, its budget) wrapped at the delegation boundary."""

    def __init__(self, name: str, reasoner: ScriptedReasoner,
                 finding_types: tuple[str, ...]) -> None:
        self.name = name
        self.reasoner = reasoner
        self.finding_types = finding_types
        self.results: list[ResultEnvelope] = []

    async def run(self, delegation: Delegation) -> ResultEnvelope:
        raise NotImplementedError("injected by the runtime")


class TeamRuntime:
    """The team loop: schedule -> dispatch -> collect -> fold -> check,
    with the termination ladder and the typed TeamResult."""

    def __init__(self, config: TeamConfig, fleet: FleetSimulator,
                 tokens: dict[str, Token], pool: TeamPool, board: Blackboard,
                 scheduler: Scheduler, dispatcher: Dispatcher,
                 memory: MemoryController, ledger: CalibrationLedger,
                 supervisor: Supervisor, specialists: dict[str, SpecialistHandle],
                 audit: AuditChain, runner: Callable[[Delegation],
                                                     Awaitable[ResultEnvelope]]) -> None:
        self.config = config
        self.fleet = fleet
        self.tokens = tokens
        self.pool = pool
        self.board = board
        self.scheduler = scheduler
        self.dispatcher = dispatcher
        self.memory = memory
        self.ledger = ledger
        self.supervisor = supervisor
        self.specialists = specialists
        self.audit = audit
        self._runner = runner
        self._stop_requested = False

    def request_stop(self, who: str = "operator") -> None:
        self._stop_requested = True
        self.audit.append(method="team/stop", decision="executed",
                         args_digest=digest({"who": who}))

    async def run(self, goal: str) -> TeamResult:
        rounds = 0
        while rounds < self.config.max_schedule_rounds:
            if self._stop_requested:
                return self._finish(TeamTermination.HUMAN_STOP, "operator stop")
            rounds += 1
            plan = self.supervisor.decompose(goal, self.config.team_budget)
            results = await self.supervisor.delegate_all(plan, self._runner)
            answer = self.supervisor.aggregate(plan, results)
            if answer["status"] == "completed":
                return self._finish(TeamTermination.GOAL_COMPLETE,
                                   report=answer,
                                   delegations=len(results),
                                   replans=self.supervisor.replans,
                                   escalations=self.supervisor.escalations,
                                   budget={"spent": self.supervisor.budget_spent,
                                           "granted": self.config.team_budget})
            if self.supervisor.escalations > 0 and rounds >= self.config.max_schedule_rounds - 1:
                return self._finish(TeamTermination.ESCALATED,
                                   detail="a conflict or failure reached the human",
                                   delegations=len(results),
                                   escalations=self.supervisor.escalations,
                                   budget={"spent": self.supervisor.budget_spent,
                                           "granted": self.config.team_budget})
        return self._finish(TeamTermination.ITERATION_CAP,
                           f"{self.config.max_schedule_rounds} rounds",
                           budget={"spent": self.supervisor.budget_spent,
                                   "granted": self.config.team_budget})

    def _finish(self, termination: TeamTermination, detail: str = "",
                **kwargs: Any) -> TeamResult:
        self.audit.append(method=f"team/terminate:{termination.value}",
                         decision="executed",
                         args_digest=digest({"termination": termination.value}))
        return TeamResult(termination=termination, detail=detail, **kwargs)


def build_team(config: TeamConfig, *,
               supervisor_script: list[dict[str, Any]],
               specialist_scripts: dict[str, list[dict[str, Any]]],
               fleet_seed: dict[str, Any] | None = None) -> TeamRuntime:
    """The composition root: the explicit dependency graph, the
    construction-time invariants (the constitution, enforced once)."""
    audit = AuditChain()
    fleet = FleetSimulator(seed=fleet_seed)

    # the token partition — the security floor, asserted here
    tokens: dict[str, Token] = {}
    for role in config.roles:
        if role == "supervisor":
            tokens[role] = Token(identity=role)          # scopes: ()
        elif role == config.write_role:
            tokens[role] = Token(identity=role,
                                 scopes=("fleet:read", "fleet:write"),
                                 can_write=True)
        else:
            tokens[role] = Token(identity=role, scopes=("fleet:read",))
    # the invariants (die at build, never at incident time)
    assert tokens["supervisor"].scopes == (), "the prohibition: no supervisor scopes"
    assert sum(1 for t in tokens.values() if t.can_write) == 1, "exactly one write token"
    assert tokens[config.write_role].can_write, "the write role holds the write scope"

    pool = TeamPool(fleet, tokens, audit, config)
    board = Blackboard(config.slots, audit)
    mail = {name: Mailbox(name) for name in config.roles}
    dispatcher = Dispatcher(mail, audit)
    memory = MemoryController(audit, config.retrieval)
    ledger = CalibrationLedger()

    supervisor = Supervisor(
        ScriptedReasoner(supervisor_script, role="supervisor"),
        roster=tuple(r for r in config.roles if r != "supervisor"),
        audit=audit)

    specialists: dict[str, SpecialistHandle] = {}
    for role, script in specialist_scripts.items():
        specialists[role] = SpecialistHandle(
            role, ScriptedReasoner(script, role=role),
            finding_types=(f"{role}_finding",))

    scheduler = Scheduler(board, tuple(config.roles), (
        Trigger(slot="oom_evidence", predicate="evidence_word",
                agent="diagnostics", priority=3),
        Trigger(slot="saturation", predicate="any",
                agent="diagnostics", priority=2),
    ), audit, per_agent_work_cap=config.per_agent_work_cap)

    async def runner(delegation: Delegation) -> ResultEnvelope:
        """The delegation boundary: the specialist's gate + its run.
        The write gate is per-delegation (approval never carries)."""
        handle = specialists[delegation.to]
        token = tokens[delegation.to]
        # the gate: scope (token) + approval (per delegation_id)
        action_is_write = "restart" in delegation.sub_goal.lower()
        if action_is_write:
            if not token.can_write:
                return ResultEnvelope(
                    delegation_id=delegation.delegation_id,
                    status=TaskStatus.FAILED,
                    notes="denied: the write requires fleet:write on this "
                          "agent's token (scope never flows with delegation)")
            if not getattr(delegation, "_approved", False):
                return ResultEnvelope(
                    delegation_id=delegation.delegation_id,
                    status=TaskStatus.FAILED,
                    notes="denied: no recorded human approval for this "
                          "delegation (per-delegation consent)")
        # the specialist's own loop: its scripted reasoner produces the
        # turns; its tool calls go through the pool (its token's _meta)
        response = handle.reasoner.chat({
            "model": "llama3.2", "stream": False,
            "messages": [
                {"role": "system",
                 "content": f"You are the {delegation.to} specialist. Sub-goal: "
                            f"{delegation.sub_goal}"},
                {"role": "user", "content": delegation.sub_goal}]})
        message = response["message"]
        content = str(message.get("content", ""))
        tool_calls = message.get("tool_calls") or []
        evidence: list[str] = []
        cost = 40 + len(content) // 4
        for call in tool_calls:
            function = call.get("function", {})
            name = str(function.get("name", "")).replace("linuxops.", "")
            args = function.get("arguments", {})
            args = args if isinstance(args, dict) else {}
            result = await pool.call(delegation.to, name, args)
            cost += 60
            if result.get("isError"):
                return ResultEnvelope(
                    delegation_id=delegation.delegation_id,
                    status=TaskStatus.FAILED,
                    notes=str(result.get("text", "tool error")),
                    cost_tokens=cost, evidence=tuple(evidence))
            evidence.append(f"[tool:{name} digest:{digest(args)}]")
        if not tool_calls:
            return ResultEnvelope(
                delegation_id=delegation.delegation_id,
                status=TaskStatus.COMPLETED,
                finding={"finding_type": f"{delegation.to}_finding",
                         "payload": {"summary": content[:200]}} if content else None,
                confidence=0.85, cost_tokens=cost,
                notes=content[:400], evidence=tuple(evidence))
        return ResultEnvelope(
            delegation_id=delegation.delegation_id,
            status=TaskStatus.COMPLETED,
            finding={"finding_type": f"{delegation.to}_finding",
                     "payload": {"summary": content[:200]}},
            confidence=0.85, cost_tokens=cost,
            notes=content[:400], evidence=tuple(evidence))

    runtime = TeamRuntime(config, fleet, tokens, pool, board, scheduler,
                          dispatcher, memory, ledger, supervisor,
                          specialists, audit, runner)

    # the constitution record: the audit's first entry
    audit.append(method="team/constitution", decision="executed",
                args_digest=digest(config.public_view()))
    return runtime
