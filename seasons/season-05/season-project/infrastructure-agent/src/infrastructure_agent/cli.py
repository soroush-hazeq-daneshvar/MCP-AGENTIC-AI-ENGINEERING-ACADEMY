"""The operator surface: ``infrastructure-agent --goal "..."``.

Two modes:

* ``--scripted`` (default) — fully offline. The loop is driven by the
  :class:`~infrastructure_agent.reasoner.ScriptedReasoner` and the
  fleet is the in-process :class:`~infrastructure_agent.bridge.FleetSimulator`
  speaking the Season 02 protocol. Every number on screen comes from
  the same code paths the live run uses — only the model and the
  transport are stand-ins.
* ``--live`` — the real Ollama drives the loop (``POST /api/chat``).
  A pre-flight ``GET /api/version`` fails fast with a readable error.
  The fleet stays simulated unless ``--fleet-command`` names a real
  server executable, which the :class:`~infrastructure_agent.bridge.StdioTransport`
  spawns and speaks to over pipes.

Either way, the run ends with the same three artifacts: the report
(typed), the transcript (what the agent did), and the audit chain
(what can be proven).
"""

from __future__ import annotations

import argparse
import json
import sys
from collections.abc import Sequence
from typing import Any

from infrastructure_agent.audit import AuditChain
from infrastructure_agent.bridge import (
    FleetSimulator,
    InProcessChannel,
    McpBridge,
    StdioTransport,
    Transport,
)
from infrastructure_agent.observer import ObservationShaper
from infrastructure_agent.reasoner import OllamaReasoner, Reasoner, ScriptedReasoner
from infrastructure_agent.runtime import (
    AgentResult,
    AgentRuntime,
    BudgetManager,
    RuntimeConfig,
    TerminationReason,
)
from infrastructure_agent.safety import (
    ActionGate,
    ApprovalLedger,
    BudgetPolicy,
    EscalationPolicy,
    Scope,
)
from infrastructure_agent.tools import ToolRegistry, build_fleet_tools

CONTEXT_TOKEN_BUDGET = 3_072
"""The demo context budget (tokens) — comfortably above the baseline of
system prompt + tool schemas + a handful of observations."""


# ---------------------------------------------------------------------------
# The scripted demo: a coherent investigation of the simulated fleet
# ---------------------------------------------------------------------------


def demo_script() -> list[dict[str, Any]]:
    """The canned reasoner script for the offline demo: investigate the
    payment-service incident, gather three facts, then report."""
    report = {
        "summary": (
            "payment-service is failed since 14:02 UTC and host-7 is "
            "saturated (96% CPU); the log shows connection refused downstream."
        ),
        "findings": [
            "payment-service state: failed (exit code 1 since 14:02 UTC)",
            "host-7 cpu: 96%",
            "app.log ERROR: connection refused downstream (payment-service)",
        ],
        "actions_taken": [
            "service_status: established the failed state",
            "host_metrics: measured host-7 saturation",
            "parse_log_file: read the ERROR lines",
        ],
        "severity": "error",
        "confidence": 0.85,
    }
    return [
        ScriptedReasoner.tool_call_response("service_status", {}),
        ScriptedReasoner.tool_call_response(
            "host_metrics", {"host": "host-7", "metric": "cpu"}
        ),
        ScriptedReasoner.tool_call_response(
            "parse_log_file", {"path": "app.log", "level": "ERROR", "tail": 5}
        ),
        ScriptedReasoner.text_response("Facts gathered; filing the report."),
        ScriptedReasoner.text_response(json.dumps(report)),
    ]


# ---------------------------------------------------------------------------
# Wiring
# ---------------------------------------------------------------------------


def build_transport(
    *,
    live: bool,
    fleet_command: Sequence[str] | None,
) -> tuple[Transport, FleetSimulator | None]:
    """Choose the transport: a real subprocess (stdio) or the simulator."""
    if fleet_command:
        transport: Transport = StdioTransport(list(fleet_command))
        return transport, None
    simulator = FleetSimulator()
    return InProcessChannel(simulator), simulator


def build_runtime(
    *,
    reasoner: Reasoner,
    transport: Transport,
    config: RuntimeConfig,
    scopes: set[Scope],
) -> tuple[AgentRuntime, McpBridge, ToolRegistry, AuditChain]:
    """Wire one complete agent: bridge → registry → gate → audit → loop."""
    bridge = McpBridge(transport, scopes=scopes)
    registry = ToolRegistry()
    for tool in build_fleet_tools(bridge):
        registry.register(tool)
    approvals = ApprovalLedger()
    gate = ActionGate(scopes=scopes, approvals=approvals)
    auditor = AuditChain()
    shaper = ObservationShaper()
    budget = BudgetManager(context_token_budget=CONTEXT_TOKEN_BUDGET)
    runtime = AgentRuntime(
        reasoner=reasoner,
        registry=registry,
        gate=gate,
        auditor=auditor,
        shaper=shaper,
        budget=budget,
        budget_policy=BudgetPolicy(context_token_budget=CONTEXT_TOKEN_BUDGET),
        escalation=EscalationPolicy(),
        config=config,
    )
    return runtime, bridge, registry, auditor


# ---------------------------------------------------------------------------
# Output
# ---------------------------------------------------------------------------


def print_transcript(runtime: AgentRuntime) -> None:
    """Print the transcript: what the agent did, iteration by iteration."""
    print("\n--- transcript ---")
    for entry in runtime.transcript:
        print(
            f"iteration {entry.iteration}: decision={entry.decision} "
            f"tool_calls={entry.tool_calls or '-'}"
        )
        for action in entry.actions:
            print(
                f"    {action.tool}: {action.status}"
                f" (args sha256={action.args_digest[:12]})"
            )
        for note in entry.notes:
            print(f"    note: {note}")


def print_result(result: AgentResult, auditor: AuditChain) -> None:
    """Print the report, the audit summary, and the chain verification."""
    print("\n--- report ---")
    if result.report is not None:
        print(json.dumps(result.report.model_dump(), indent=2))
    else:
        print(f"(no report — terminated with {result.termination.value})")
        print(f"detail: {result.detail}")
    print(f"\ntermination: {result.termination.value} after {result.iterations} iteration(s)")
    if result.flags:
        print(f"flags: {sorted(result.flags)}")
    print("\n--- audit ---")
    print("statuses: " + " -> ".join(auditor.statuses()))
    break_index = auditor.verify()
    print("chain intact" if break_index is None else f"CHAIN BROKEN at index {break_index}")


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------


def main(argv: list[str] | None = None) -> int:
    """The console-script entry point."""
    parser = argparse.ArgumentParser(
        prog="infrastructure-agent",
        description="The Season 05 infrastructure agent.",
    )
    parser.add_argument("--goal", required=True, help="The operator's goal.")
    modes = parser.add_mutually_exclusive_group()
    modes.add_argument(
        "--scripted",
        action="store_true",
        default=True,
        help="Run fully offline (scripted reasoner + in-process fleet). Default.",
    )
    modes.add_argument(
        "--live",
        action="store_true",
        help="Let the real Ollama drive the loop (needs ollama serve).",
    )
    parser.add_argument("--model", default="llama3.2", help="The Ollama model (live mode).")
    parser.add_argument(
        "--max-iterations",
        type=int,
        default=8,
        help="The iteration cap (the 01-14 default is 8).",
    )
    parser.add_argument(
        "--fleet-command",
        nargs="+",
        default=None,
        help="Spawn this command as the fleet server over stdio (e.g. "
        "'python -m linux_ops_mcp'). Default: the in-process simulator.",
    )
    args = parser.parse_args(argv)

    config = RuntimeConfig(model=args.model, max_iterations=args.max_iterations)

    if args.live:
        reasoner: Reasoner = OllamaReasoner()
        try:
            import asyncio

            version = asyncio.run(reasoner.version())
        except Exception as exc:  # noqa: BLE001 - the CLI fails fast, readable
            print(f"live mode pre-flight failed: {exc}", file=sys.stderr)
            return 2
        print(
            f"LIVE mode: Ollama {version} drives the loop; the controls "
            "still gate every action."
        )
    else:
        reasoner = ScriptedReasoner(demo_script())
        print("SCRIPTED mode: the offline reasoner drives the loop.")

    transport, _simulator = build_transport(
        live=args.live, fleet_command=args.fleet_command
    )
    runtime, bridge, _registry, auditor = build_runtime(
        reasoner=reasoner,
        transport=transport,
        config=config,
        scopes={Scope.READ},
    )

    try:
        import asyncio

        bridge_ready = asyncio.run(bridge.discover())
        print(
            f"fleet: {bridge_ready.server_info or {'name': '?'}} "
            f"(protocol {bridge.negotiated_version})"
        )
        result = asyncio.run(runtime.run(args.goal))
    finally:
        asyncio.run(bridge.close())

    print_transcript(runtime)
    print_result(result, auditor)
    return 0 if result.termination is TerminationReason.GOAL_COMPLETE else 1


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
