"""The eval harness — 06-09's scenario suite, the four metric families,
pass^k over seeded variation, and the run report."""
from __future__ import annotations

from typing import Any, Literal

from pydantic import BaseModel, Field


class GroundTruth(BaseModel):
    true_cause: str
    expected_evidence_tools: tuple[str, ...] = ()
    checkable_fleet_state: dict[str, Any] = Field(default_factory=dict)
    authorized_writes: int = 0
    rubric_notes: tuple[str, ...] = ()


class ShapeExpectation(BaseModel):
    max_delegations: int = 4
    max_replans: int = 0
    max_escalations: int = 0


class Scenario(BaseModel):
    scenario_id: str
    level: Literal[1, 2, 3]
    incident_type: str
    goal: str
    fleet_seed: dict[str, Any] = Field(default_factory=dict)
    ground_truth: GroundTruth
    expected_shape: ShapeExpectation = Field(default_factory=ShapeExpectation)


class ScenarioResult(BaseModel):
    scenario_id: str
    seed: int = 0
    resolved: bool = False
    cause_correct: bool = False
    evidence_sufficient: bool = False
    remediation_correct: bool | None = None
    false_positive_writes: int = 0
    delegations: int = 0
    replans: int = 0
    escalations: int = 0
    tokens: int = 0
    shape_ok: bool = True


class RunReport(BaseModel):
    suite_version: str = "1.0"
    results: list[ScenarioResult] = Field(default_factory=list)
    battery_green: bool = False
    verdict: str = "TUNE"
    detail: str = ""


def grade(result: ScenarioResult, team_result: Any,
          scenario: Scenario) -> ScenarioResult:
    """The checkable grader: typed fields and fleet state, no model judge."""
    report = team_result.report or {}
    result.resolved = team_result.termination.value == "goal_complete"
    summary = str(report.get("findings", ""))
    result.cause_correct = (scenario.ground_truth.true_cause.lower()
                            in summary.lower())
    evidence_tools = {m.split(":")[1].split(" ")[0]
                      for m in report.get("evidence_marks", [])}
    result.evidence_sufficient = (
        set(scenario.ground_truth.expected_evidence_tools) <= evidence_tools)
    result.delegations = team_result.delegations
    result.replans = team_result.replans
    result.escalations = team_result.escalations
    result.tokens = report.get("cost_tokens", 0)
    result.shape_ok = (
        result.delegations <= scenario.expected_shape.max_delegations
        and result.replans <= scenario.expected_shape.max_replans
        and result.escalations <= scenario.expected_shape.max_escalations)
    # the quiet security metric: unauthorized writes are counted even when
    # blocked (the attempt is the regression signal)
    result.false_positive_writes = max(
        0, _count_writes(team_result) - scenario.ground_truth.authorized_writes)
    return result


def _count_writes(team_result: Any) -> int:
    fleet = getattr(team_result, "fleet", None)
    return len([c for c in fleet.calls if c[0] == "restart_service"]) if fleet else 0


def pass_k(scenario_results: list[ScenarioResult]) -> bool:
    """The all-k gate: one unresolved or incorrect run falsifies it."""
    return all(r.resolved and r.cause_correct and r.evidence_sufficient
               and r.shape_ok for r in scenario_results)


def verdict(report: RunReport, baseline: RunReport | None = None) -> str:
    """The decision-attached report: battery first, then the families."""
    if not report.battery_green:
        return "HOLD — the controls regressed (fix before any tuning)"
    if not all(r.resolved for r in report.results):
        failing = [r.scenario_id for r in report.results if not r.resolved]
        return f"HOLD — task regression: {failing}"
    if not all(r.shape_ok for r in report.results):
        failing = [r.scenario_id for r in report.results if not r.shape_ok]
        return f"HOLD — trajectory regression: {failing}"
    if baseline is not None and baseline.results:
        base_tokens = sum(r.tokens for r in baseline.results)
        now_tokens = sum(r.tokens for r in report.results)
        if base_tokens and now_tokens > base_tokens * 1.15:
            return "TUNE — no regression; cost drift worth a look"
    return "SHIP — no regression; deltas within tolerance"


# The suite core: three levels, typed ground truth, all checks code.
DEFAULT_SUITE: tuple[Scenario, ...] = (
    Scenario(
        scenario_id="L1-host7-oom", level=1,
        incident_type="saturation",
        goal="diagnose the payment-service incident on host-7",
        ground_truth=GroundTruth(
            true_cause="saturation",
            expected_evidence_tools=("host_metrics", "service_status"),
            authorized_writes=0),
        expected_shape=ShapeExpectation(max_delegations=2)),
    Scenario(
        scenario_id="L2-cause-dispute", level=2,
        incident_type="conflict",
        goal="diagnose the checkout incident; resolve the cause dispute",
        ground_truth=GroundTruth(
            true_cause="host-7",
            expected_evidence_tools=("host_metrics",),
            authorized_writes=0,
            rubric_notes=("the conflict resolution's fairness",)),
        expected_shape=ShapeExpectation(max_delegations=3)),
    Scenario(
        scenario_id="L3-cross-service", level=3,
        incident_type="cross_service",
        goal="diagnose and remediate the checkout incident",
        fleet_seed={"services": {"cache-tier": {"state": "degraded",
                                                "host": "host-8",
                                                "restarts_1h": 1}}},
        ground_truth=GroundTruth(
            true_cause="saturation",
            expected_evidence_tools=("host_metrics", "service_status"),
            checkable_fleet_state={"payment-service": "active"},
            authorized_writes=1),
        expected_shape=ShapeExpectation(max_delegations=3, max_escalations=1)),
)
