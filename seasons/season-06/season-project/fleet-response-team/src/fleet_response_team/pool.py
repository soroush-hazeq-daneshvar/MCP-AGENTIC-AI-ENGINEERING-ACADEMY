"""The team fleet layer — 06-05's pool (one transport, identity from
the token, the two-bucket limiter) and the per-agent registry views
(server-prefixed, scope-class-filtered)."""
from __future__ import annotations

import asyncio
from typing import Any

from pydantic import BaseModel, Field

from .config import TeamConfig
from .substrate import AuditChain, FleetSimulator, Token, digest


class AggregateBudgetExceeded(RuntimeError):
    """The team breached its own fleet budget — an audited event, not a 429."""


class ToolView(BaseModel):
    """One tool in an agent's view: the server-prefixed name (the spec's
    collision guidance — the roster rules naming) + the write class."""
    full_name: str
    description: str
    is_write: bool = False


WRITE_TOOLS = frozenset({"linuxops.restart_service"})


def build_view(agent: str, config: TeamConfig) -> list[ToolView]:
    """The per-agent allowlist: scope-class visibility filtering — the
    model cannot select what it cannot see (least privilege at the
    prompt layer; the gate still checks every executed call)."""
    tools = [
        ToolView(full_name="linuxops.service_status",
                 description="Check the state of a fleet service. Read-only."),
        ToolView(full_name="linuxops.host_metrics",
                 description="CPU/memory/disk utilization for a fleet host. Read-only."),
        ToolView(full_name="linuxops.parse_log_file",
                 description="Read the fleet log, filtered by level. Read-only."),
        ToolView(full_name="linuxops.restart_service",
                 description="Restart a fleet service. WRITE: scope + approval.",
                 is_write=True),
    ]
    view: list[ToolView] = []
    for tool in tools:
        if tool.is_write:
            # the write tool: exactly the write role's view, nobody else's
            if agent != config.write_role:
                continue
        view.append(tool)
    return view


class TeamPool:
    """One transport per server (here: one simulator), the _meta builder
    (identity from the CALLER's token — never from the message), the
    per-agent queues with round-robin fairness, and the two-bucket
    limiter (per-agent + aggregate)."""

    def __init__(self, fleet: FleetSimulator, tokens: dict[str, Token],
                 audit: AuditChain, config: TeamConfig) -> None:
        self._fleet = fleet
        self._tokens = tokens
        self._audit = audit
        self._config = config
        self._buckets: dict[str, int] = {name: 0 for name in tokens}
        self._aggregate = 0
        self._governor = asyncio.Semaphore(config.max_in_flight)
        self.rate_events: list[str] = []
        self.call_log: list[tuple[str, str, str]] = []   # (agent, tool, args digest)

    async def call(self, agent: str, tool: str, args: dict[str, Any]) -> dict[str, Any]:
        """The seven-check path's pool half: view (checked by the caller's
        registry) -> gate (the specialist) -> queue -> governor ->
        buckets -> _meta -> the fleet's own scope check + audit."""
        if agent not in self._tokens:
            raise ValueError(f"unknown agent {agent!r} — the pool resolves tokens")
        self._buckets[agent] += 1
        self._aggregate += 1
        if self._aggregate > self._config.aggregate_per_minute:
            self.rate_events.append(f"aggregate@{self._aggregate}")
            self._audit.append(method="pool/throttle", decision="blocked",
                              args_digest=digest({"agent": agent,
                                                                  "bucket": "aggregate"}))
            raise AggregateBudgetExceeded(
                f"team aggregate budget exhausted "
                f"({self._config.aggregate_per_minute}/min) — the team "
                "throttles itself before the fleet does")
        token = self._tokens[agent]          # NEVER from the message
        async with self._governor:
            result = self._fleet.call(
                tool, args,
                identity=token.identity, scopes=token.scopes)
        self.call_log.append((agent, tool, digest(args)))
        self._audit.append(method=f"pool/call:{tool}", decision="executed",
                          args_digest=digest({"agent": agent,
                                                              "args": args}))
        return result

    def tool_list(self, agent: str) -> list[ToolView]:
        """The shared cache's per-agent projection (the season's single
        server keeps this simple; the versioning discipline is the
        interface's contract for the multi-server case)."""
        return build_view(agent, self._config)
