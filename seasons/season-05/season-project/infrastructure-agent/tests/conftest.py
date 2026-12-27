"""Shared fixtures: the offline fleet, the scripted reasoner, the runtime."""
from __future__ import annotations

import asyncio

import pytest

from infrastructure_agent.bridge import FleetSimulator, InProcessChannel, McpBridge
from infrastructure_agent.cli import build_runtime
from infrastructure_agent.reasoner import ScriptedReasoner
from infrastructure_agent.runtime import RuntimeConfig
from infrastructure_agent.safety import Scope


def run(coro):
    """The suite's async driver (no pytest-asyncio dependency)."""
    return asyncio.run(coro)


@pytest.fixture
def fleet() -> FleetSimulator:
    """The in-process fleet server (Season 03/04's tools, Season 02's protocol)."""
    return FleetSimulator()


def make_agent(reasoner, fleet: FleetSimulator, *,
               scopes: set[Scope] | None = None,
               config: RuntimeConfig | None = None
               ):
    """A fully wired runtime via the CLI's own build_runtime."""
    channel = InProcessChannel(fleet)
    return build_runtime(
        reasoner=reasoner, transport=channel,
        config=config or RuntimeConfig(),
        scopes=scopes or {Scope.READ},
    )


REPORT_JSON = (
    '{"summary": "payment-service is failing: connection refused; '
    'host-7 disk at 96.4%.", '
    '"findings": ["payment-service state is failed", '
    '"host-7 disk usage 96.4%"], '
    '"actions_taken": ["service_status: read the fleet status", '
    '"host_metrics(host-7): read the host metrics"], '
    '"severity": "error", '
    '"confidence": 0.9}'
)
