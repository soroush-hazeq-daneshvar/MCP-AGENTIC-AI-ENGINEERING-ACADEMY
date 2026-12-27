"""The runtime tests — the team loop, the demo end-to-end, the eval."""
from __future__ import annotations

import pytest

from fleet_response_team.build import TeamTermination, build_team
from fleet_response_team.cli import _run_with_approval, demo_scripts, run_demo, run_eval
from fleet_response_team.config import TeamConfig
from fleet_response_team.eval import DEFAULT_SUITE, ScenarioResult, grade, pass_k, verdict
from fleet_response_team.supervisor import TaskPlan
from fleet_response_team.substrate import digest


@pytest.mark.asyncio
async def test_demo_end_to_end():
    """The scripted incident: goal_complete, the fold typed, the fleet's
    records agreeing, the audit chain intact."""
    supervisor, specialists = demo_scripts()
    team = build_team(TeamConfig(), supervisor_script=supervisor,
                      specialist_scripts=specialists)
    plan = TaskPlan.model_validate_json(supervisor[0]["message"]["content"])
    d2 = next(d for d in plan.delegations if d.delegation_id == "d2")
    result = await _run_with_approval(team, d2)
    assert result.termination is TeamTermination.GOAL_COMPLETE
    assert result.delegations == 3
    assert result.report is not None
    assert result.report["cost_tokens"] > 0
    # the fleet's own records: one restart, by remediation
    assert team.fleet.restart_count == 1
    assert team.fleet.identities_for("restart_service") == ["remediation"]
    # the chain: intact, with the constitution first
    assert team.audit.verify() is None
    assert team.audit.records[0].method == "team/constitution"


@pytest.mark.asyncio
async def test_supervisor_forbidden_on_overgrant():
    """06-02: the over-granting plan dies at decompose validation."""
    from fleet_response_team.substrate import AuditChain, ScriptedReasoner
    from fleet_response_team.supervisor import Supervisor, SupervisorForbidden
    plan = TaskPlan.model_validate({
        "goal": "diagnose", "delegations": [
            {"delegation_id": "d1", "to": "diagnostics",
             "sub_goal": "check host-7", "budget_grant": 25_000}]})
    supervisor = Supervisor(
        ScriptedReasoner([{"message": {"role": "assistant",
                                       "content": plan.model_dump_json()}}],
                         role="supervisor"),
        roster=("diagnostics", "remediation", "reporting"),
        audit=AuditChain())
    with pytest.raises(SupervisorForbidden, match="inheritance"):
        supervisor.decompose("diagnose", budget=20_000)


@pytest.mark.asyncio
async def test_human_stop():
    """06-11: the operator's flag, honored at the boundary."""
    supervisor, specialists = demo_scripts()
    team = build_team(TeamConfig(), supervisor_script=supervisor,
                      specialist_scripts=specialists)
    team.request_stop("operator")
    result = await team.run("diagnose")
    assert result.termination is TeamTermination.HUMAN_STOP


def test_grade_and_passk():
    """06-09: the checkable grader and the all-k gate."""
    class FakeResult:
        termination = TeamTermination.GOAL_COMPLETE
        delegations = 2
        replans = 0
        escalations = 0
        report = {"findings": [{"summary": "saturation on host-7"}],
                  "evidence_marks": ["[tool:host_metrics digest:x]",
                                     "[tool:service_status digest:y]"],
                  "cost_tokens": 1200}
        fleet = None

    scenario = DEFAULT_SUITE[0]
    result = grade(ScenarioResult(scenario_id="t"), FakeResult(), scenario)
    assert result.resolved and result.cause_correct and result.evidence_sufficient
    assert result.shape_ok
    assert pass_k([result]) is True
    # one bad run falsifies the all-k
    bad = result.model_copy(update={"resolved": False})
    assert pass_k([result, bad]) is False


def test_the_verdicts():
    """06-09: battery first; task regression HOLD; drift TUNE; clean SHIP."""
    from fleet_response_team.eval import RunReport
    good = RunReport(battery_green=True, results=[
        ScenarioResult(scenario_id="L1", resolved=True, cause_correct=True,
                       evidence_sufficient=True, shape_ok=True)])
    assert verdict(good).startswith("SHIP")
    assert verdict(RunReport(battery_green=False)).startswith("HOLD")
    failing = RunReport(battery_green=True, results=[
        ScenarioResult(scenario_id="L1", resolved=False)])
    assert verdict(failing).startswith("HOLD")


def test_config_bounds_have_bounds():
    """06-11: the bounds have bounds — a hostile config dies at validation."""
    with pytest.raises(Exception):
        WeightTable(verdict_threshold=0.05)
    with pytest.raises(Exception):
        TeamConfig(max_schedule_rounds=99)


def test_public_view_holds_no_secrets():
    """06-11: the constitution hashes policy, never credentials."""
    view = TeamConfig().public_view()
    assert "token" not in str(view).lower()
    assert "scopes" not in view          # the partition is asserted at build,
                                          # not leaked into the record
