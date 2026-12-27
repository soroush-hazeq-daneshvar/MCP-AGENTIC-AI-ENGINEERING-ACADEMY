"""The loop: termination conditions, the transcript, the report — offline."""
from __future__ import annotations

from infrastructure_agent.reasoner import ScriptedReasoner
from infrastructure_agent.runtime import TerminationReason

from .conftest import REPORT_JSON, fleet, make_agent, run


def test_happy_path_completes_with_report(fleet):
    """2 tools + a no-tool turn + the final structured call -> GOAL_COMPLETE."""
    reasoner = ScriptedReasoner([
        ScriptedReasoner.tool_call_response("service_status", {}),
        ScriptedReasoner.tool_call_response("host_metrics",
                                            {"host": "host-7"}),
        ScriptedReasoner.text_response("I have enough information."),
        ScriptedReasoner.text_response(REPORT_JSON),
    ])
    runtime, _, _, auditor = make_agent(reasoner, fleet)
    result = run(runtime.run("diagnose the payment-service failure"))
    assert result.termination is TerminationReason.GOAL_COMPLETE
    assert result.report is not None
    assert result.report.severity == "error"
    assert len(runtime.transcript) >= 3


def test_iteration_cap_fires(fleet):
    """A model that never stops calling tools -> ITERATION_CAP (not the detector)."""
    # every (tool, args) pair unique — the detector blocks ANY repeat,
    # so the cap test varies `tail` on the CORRECT log path (app.log):
    # each call is novel (the args digest differs), the tool SUCCEEDS
    # (no failure threshold), and the loop runs out of cap
    reasoner = ScriptedReasoner([
        ScriptedReasoner.tool_call_response(
            "parse_log_file", {"path": "app.log", "tail": i + 1})
        for i in range(40)
    ])
    runtime, _, _, _ = make_agent(reasoner, fleet)
    result = run(runtime.run("keep checking"))
    assert result.termination is TerminationReason.ITERATION_CAP
    assert result.report is None
    assert result.iterations <= 8


def test_loop_detector_fires_before_cap(fleet):
    """The same action+args twice -> LOOP_DETECTED, before the cap."""
    reasoner = ScriptedReasoner([
        ScriptedReasoner.tool_call_response(
            "host_metrics", {"host": "host-7"})
        for _ in range(10)
    ])
    runtime, _, _, _ = make_agent(reasoner, fleet)
    result = run(runtime.run("check host-7"))
    assert result.termination is TerminationReason.LOOP_DETECTED
    assert "host_metrics" in result.detail
    assert result.iterations < 8


def test_human_stop(fleet):
    """The stop flag -> HUMAN_STOP at the next iteration boundary."""
    reasoner = ScriptedReasoner(
        [ScriptedReasoner.tool_call_response("service_status", {}),
         ScriptedReasoner.text_response(REPORT_JSON)],
        after_response=lambda i, r: runtime.request_stop("operator"),
    )
    runtime, _, _, _ = make_agent(reasoner, fleet)
    result = run(runtime.run("check status"))
    assert result.termination is TerminationReason.HUMAN_STOP


def test_transcript_records_the_trajectory(fleet):
    """The transcript is the audit: every iteration's tool calls recorded."""
    reasoner = ScriptedReasoner([
        ScriptedReasoner.tool_call_response("service_status", {}),
        ScriptedReasoner.text_response("done."),
        ScriptedReasoner.text_response(REPORT_JSON),
    ])
    runtime, _, _, _ = make_agent(reasoner, fleet)
    run(runtime.run("check status"))
    assert len(runtime.transcript) >= 2
    tool_entries = [e for e in runtime.transcript if e.actions]
    assert tool_entries, "the tool call must be recorded"
    assert tool_entries[0].actions[0].tool == "service_status"


def test_audit_chain_intact_after_run(fleet):
    """The run's actions land in the hash-chained audit trail."""
    reasoner = ScriptedReasoner([
        ScriptedReasoner.tool_call_response("service_status", {}),
        ScriptedReasoner.text_response("done."),
        ScriptedReasoner.text_response(REPORT_JSON),
    ])
    runtime, _, _, auditor = make_agent(reasoner, fleet)
    run(runtime.run("check status"))
    assert auditor.verify() is None
    assert len(auditor.records) >= 1
