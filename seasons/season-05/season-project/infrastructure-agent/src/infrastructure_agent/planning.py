"""Plan-and-Execute: decompose once, execute deterministically, replan
on failure.

The ReAct loop (``runtime.py``) interleaves reasoning and acting every
iteration — the pattern of ReAct (arXiv:2210.03629). Plan-and-Execute
(Plan-and-Solve Prompting, arXiv:2305.04091) splits the two phases:
the model plans ONCE as a typed object, then the executor runs the
steps deterministically — no model in the inner loop. The trade-offs
are the lesson:

* wins: the plan is inspectable and approvable *before* anything runs;
  execution is cheap and deterministic; a plan is a review artifact;
* costs: the plan can be wrong (the world answers to the plan);
  replanning is the compensation — one more structured call that sees
  the failures (Reflexion's verbal self-feedback, arXiv:2303.11366:
  the model gets its own failure narrative back as text, not gradients).

The three pieces:

* :class:`Plan` / :class:`PlanStep` — the structured plan, a pydantic
  model. The planner calls the reasoner with
  ``format=Plan.model_json_schema()`` and **no tools**: structured
  outputs type the plan; tool calls are not wanted here.
* :meth:`PlanExecutor.execute` — runs the steps through the SAME
  :class:`~infrastructure_agent.runtime.ActionPipeline` the ReAct loop
  uses (allowlist → repeat check → gate → validation → execution →
  shaping → audit). A plan is a *request batch*, never a privilege
  escalation: every step faces the full action boundary.
* :meth:`PlanExecutor.revise` — on failure, one replanning call whose
  user message carries the structured failure feedback; bounded by
  ``max_revisions`` so a plan that keeps failing aborts loudly.
"""

from __future__ import annotations

import json
from typing import Any

from pydantic import BaseModel, Field, ValidationError

from infrastructure_agent.audit import AuditChain, digest_text
from infrastructure_agent.observer import ObservationShaper
from infrastructure_agent.reasoner import Reasoner
from infrastructure_agent.runtime import (
    ActionPipeline,
    ActionStatus,
    LoopDetector,
    RuntimeConfig,
)
from infrastructure_agent.safety import ActionGate, StopFlag
from infrastructure_agent.tools import ToolRegistry

PLANNER_SYSTEM_PROMPT = """\
You are the Infrastructure Agent's planner. Produce a short, ordered \
plan for the operator's goal. Each step is either a reasoning step \
(tool: null) or an action step naming exactly one registered tool with \
its arguments. Keep it minimal: one step per fact you need or action \
you intend. The harness executes the plan; the gates still apply to \
every action.
"""


class PlanStep(BaseModel):
    """One step of a plan.

    Attributes:
        id: 1-based position (the audit's ``iteration`` for the step).
        description: What this step establishes or does — the human-
            reviewable surface of the plan.
        tool: The registered tool to call, or None for a reasoning step.
        arguments: The tool's arguments (validated by the pipeline's
            pydantic model before anything runs).
    """

    id: int = Field(ge=1)
    description: str
    tool: str | None = None
    arguments: dict[str, Any] = Field(default_factory=dict)


class Plan(BaseModel):
    """The structured plan the planner emits (and the executor runs)."""

    goal: str
    steps: list[PlanStep] = Field(default_factory=list)


class StepRecord(BaseModel):
    """The execution record of one step."""

    id: int
    description: str
    tool: str | None
    status: str
    message: str = ""


class PlanExecutionReport(BaseModel):
    """The outcome of a plan-and-execute run.

    ``steps`` reflects the LAST executed plan; ``revisions`` counts the
    replanning calls; ``completed`` is True only when the final pass
    had no failed step.
    """

    goal: str
    revisions: int = 0
    completed: bool = False
    steps: list[StepRecord] = Field(default_factory=list)


class PlanExecutor:
    """Plan once, execute through the action boundary, replan on failure.

    Args:
        reasoner: The model backend (scripted in tests).
        registry, gate, shaper, auditor: The shared ingredients of the
            action pipeline — the same objects the ReAct runtime uses,
            so plan-driven actions land in the same audit chain and
            face the same gate.
        config: Loop settings (the per-tool timeout is reused).
        max_revisions: How many replanning attempts a failing plan gets.
        stop_flag: The operator's stop flag, checked between steps.
    """

    def __init__(
        self,
        *,
        reasoner: Reasoner,
        registry: ToolRegistry,
        gate: ActionGate,
        shaper: ObservationShaper,
        auditor: AuditChain,
        config: RuntimeConfig = RuntimeConfig(),
        max_revisions: int = 1,
        stop_flag: StopFlag | None = None,
    ) -> None:
        self._reasoner = reasoner
        self._registry = registry
        self._gate = gate
        self._shaper = shaper
        self._auditor = auditor
        self._config = config
        self._max_revisions = max_revisions
        self._stop_flag = stop_flag if stop_flag is not None else StopFlag()

    # -- the public entry point ------------------------------------------------

    async def run(self, goal: str) -> PlanExecutionReport:
        """Plan → execute → (replan → execute) while revisions remain.

        Returns:
            A :class:`PlanExecutionReport`; ``completed`` is True when
            the last executed pass had no failed step.
        """
        plan = await self.plan(goal)
        revisions = 0
        records, failures = await self.execute(plan)
        while failures and revisions < self._max_revisions:
            revisions += 1
            plan = await self.revise(plan, failures)
            records, failures = await self.execute(plan)
        return PlanExecutionReport(
            goal=goal,
            revisions=revisions,
            completed=not failures,
            steps=records,
        )

    # -- planning ----------------------------------------------------------------

    async def plan(self, goal: str) -> Plan:
        """Ask the model for a typed plan (structured output, no tools)."""
        return await self._planning_call(goal, failures=None)

    async def revise(self, plan: Plan, failures: list[str]) -> Plan:
        """Replan, feeding the failures back as structured text.

        The failure feedback is the whole trick (Reflexion): the model
        sees *what failed and why* and revises, instead of restarting
        from scratch. The caller bounds the number of revisions.
        """
        return await self._planning_call(plan.goal, failures=failures)

    async def _planning_call(
        self, goal: str, *, failures: list[str] | None
    ) -> Plan:
        messages: list[dict[str, Any]] = [
            {"role": "system", "content": PLANNER_SYSTEM_PROMPT},
            {"role": "user", "content": goal},
        ]
        if failures:
            bullet_list = "\n".join(f"- {failure}" for failure in failures)
            messages.append(
                {
                    "role": "user",
                    "content": (
                        "Your previous plan failed at these steps:\n"
                        f"{bullet_list}\n"
                        "Produce a revised plan that avoids these failures."
                    ),
                }
            )
        payload: dict[str, Any] = {
            "model": self._config.model,
            "messages": messages,
            "stream": False,
            "format": Plan.model_json_schema(),
            "options": {"temperature": self._config.temperature},
        }
        response = await self._reasoner.chat(payload)
        content = str((response.get("message") or {}).get("content") or "")
        self._auditor.append(
            iteration=0,
            actor="planner",
            method="revised_plan" if failures else "plan",
            args_digest=digest_text(content),
            status="succeeded",
            decision="replanned" if failures else "planned",
        )
        return self._parse_plan(content)

    @staticmethod
    def _parse_plan(content: str) -> Plan:
        """Parse and validate the plan JSON (with the fence-salvage path)."""
        data = _extract_json_object(content.strip())
        try:
            return Plan.model_validate(data)
        except ValidationError as exc:
            raise PlanError(f"plan does not match the Plan schema: {exc}") from exc

    # -- execution ----------------------------------------------------------------

    async def execute(
        self, plan: Plan
    ) -> tuple[list[StepRecord], list[str]]:
        """Run the plan's steps through the action pipeline, in order.

        Returns:
            ``(records, failures)`` — the per-step records and the
            failure sentences (empty when the pass completed). The
            failures feed :meth:`revise` verbatim.
        """
        pipeline = ActionPipeline(
            self._registry,
            self._gate,
            self._shaper,
            self._auditor,
            LoopDetector(),
            per_tool_timeout_s=self._config.per_tool_timeout_s,
        )
        records: list[StepRecord] = []
        failures: list[str] = []
        for step in plan.steps:
            if self._stop_flag.requested:
                records.append(
                    StepRecord(
                        id=step.id,
                        description=step.description,
                        tool=step.tool,
                        status="skipped",
                        message=self._stop_flag.reason,
                    )
                )
                continue
            if step.tool is None:
                # A reasoning step requires no action; the executor marks
                # it done and moves on — the model is not in this loop.
                records.append(
                    StepRecord(
                        id=step.id,
                        description=step.description,
                        tool=None,
                        status="done",
                        message="reasoning step; no action required",
                    )
                )
                continue
            outcome = await pipeline.execute(
                name=step.tool,
                raw_arguments=step.arguments,
                iteration=step.id,
            )
            if outcome.status is ActionStatus.OK:
                records.append(
                    StepRecord(
                        id=step.id,
                        description=step.description,
                        tool=step.tool,
                        status="done",
                    )
                )
            else:
                message = outcome.message or f"step failed with {outcome.status.value}"
                records.append(
                    StepRecord(
                        id=step.id,
                        description=step.description,
                        tool=step.tool,
                        status="failed",
                        message=message,
                    )
                )
                failures.append(
                    f"step {step.id} ({step.tool}): {message}"
                )
        return records, failures


class PlanError(RuntimeError):
    """The plan JSON could not be parsed/validated (a protocol-level
    failure — the model output is not optional to correct here, the
    planner call is the only chance)."""


def _extract_json_object(text: str) -> Any:
    """Extract a JSON value from ``text``, tolerating fences and prose."""
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        pass
    start = text.find("{")
    end = text.rfind("}")
    if start != -1 and end > start:
        return json.loads(text[start : end + 1])
    raise PlanError("plan response contains no JSON object")
