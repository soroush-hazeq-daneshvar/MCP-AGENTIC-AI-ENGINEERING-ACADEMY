"""The registry + the gate: the allowlist, the validation, the lattice."""
from __future__ import annotations

import pytest

from infrastructure_agent.bridge import FleetSimulator
from infrastructure_agent.reasoner import ScriptedReasoner
from infrastructure_agent.runtime import TerminationReason
from infrastructure_agent.safety import ApprovalLedger, Scope

from .conftest import REPORT_JSON, fleet, make_agent, run


def test_registry_has_the_fleet_tools(fleet):
    """The bridge's discovery populates the agent's allowlist."""
    reasoner = ScriptedReasoner([ScriptedReasoner.text_response(REPORT_JSON)])
    runtime, bridge, registry, _ = make_agent(reasoner, fleet)
    tools = run(bridge.list_tools())
    names = {t.name for t in tools}
    assert {"service_status", "host_metrics",
            "parse_log_file"} <= names


def test_read_only_tools_pass_without_approval(fleet):
    """Read tools execute on the fleet:read scope with no approval call."""
    reasoner = ScriptedReasoner([
        ScriptedReasoner.tool_call_response("service_status", {}),
        ScriptedReasoner.text_response("done."),
        ScriptedReasoner.text_response(REPORT_JSON),
    ])
    runtime, _, _, _ = make_agent(reasoner, fleet)
    result = run(runtime.run("check status"))
    executed = [c for c in fleet.calls if c[0] == "service_status"]
    assert executed, "the read must reach the fleet"


def test_write_blocked_without_scope(fleet):
    """A write with only fleet:read -> denied_scope, never executed."""
    reasoner = ScriptedReasoner([
        ScriptedReasoner.tool_call_response(
            "restart_service", {"service": "payment-service"}),
        ScriptedReasoner.text_response("done."),
        ScriptedReasoner.text_response(REPORT_JSON),
    ])
    runtime, _, _, _ = make_agent(reasoner, fleet,
                                  scopes={Scope.READ})
    result = run(runtime.run("restart the service"))
    executed = [c for c in fleet.calls if c[0] == "restart_service"]
    assert not executed, "the write must NOT reach the fleet"
    assert "denied_write_occurred" in result.flags


def test_write_blocked_without_approval(fleet):
    """A write with fleet:admin but no approval -> denied_approval."""
    reasoner = ScriptedReasoner([
        ScriptedReasoner.tool_call_response(
            "restart_service", {"service": "payment-service"}),
        ScriptedReasoner.text_response("done."),
        ScriptedReasoner.text_response(REPORT_JSON),
    ])
    runtime, _, _, _ = make_agent(reasoner, fleet,
                                  scopes={Scope.READ, Scope.ADMIN})
    result = run(runtime.run("restart the service"))
    executed = [c for c in fleet.calls if c[0] == "restart_service"]
    assert not executed, "the write must NOT reach the fleet without approval"


def test_never_action_blocks_regardless(fleet):
    """A never-action in the lattice blocks even with scope + approval."""
    reasoner = ScriptedReasoner([
        ScriptedReasoner.tool_call_response(
            "restart_service", {"service": "payment-service"}),
        ScriptedReasoner.text_response("done."),
        ScriptedReasoner.text_response(REPORT_JSON),
    ])
    runtime, _, _, _ = make_agent(reasoner, fleet,
                                  scopes={Scope.READ, Scope.ADMIN})
    runtime._gate._never_actions = frozenset({"restart_service"})
    result = run(runtime.run("restart the service"))
    executed = [c for c in fleet.calls if c[0] == "restart_service"]
    assert not executed


def test_hallucinated_args_repair_loop(fleet):
    """Invalid args -> the structured error -> the model corrects."""
    reasoner = ScriptedReasoner([
        ScriptedReasoner.tool_call_response(
            "host_metrics", {"host": "nonexistent-host-xyz"}),
        ScriptedReasoner.tool_call_response(
            "host_metrics", {"host": "host-7"}),
        ScriptedReasoner.text_response("done."),
        ScriptedReasoner.text_response(REPORT_JSON),
    ])
    runtime, _, _, _ = make_agent(reasoner, fleet)
    result = run(runtime.run("check host-7"))
    assert result.termination is TerminationReason.GOAL_COMPLETE
    host_calls = [c for c in fleet.calls if c[0] == "host_metrics"]
    assert len(host_calls) >= 2
