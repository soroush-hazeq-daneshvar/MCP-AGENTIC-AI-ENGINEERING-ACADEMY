"""The substrate — shared contracts every module uses.

This is the season's "one file to read first": the envelope families
(06-02/06-03/06-04), the provenance digests (04-05/06-03), and the
ScriptedReasoner at team scale (one per agent role).
"""
from __future__ import annotations

import hashlib
import json
import time
from enum import Enum
from typing import Any

from pydantic import BaseModel, Field, model_validator


def digest(value: Any) -> str:
    """The 04-08 canonical digest: tamper-evidence without payload
    retention. Key-order-insensitive; the join key for two-record checks."""
    canonical = json.dumps(value, sort_keys=True, separators=(",", ":"),
                           default=str)
    return hashlib.sha256(canonical.encode()).hexdigest()[:16]


class ScriptExhausted(RuntimeError):
    """Protocol error: a script ran out before the loop finished."""


class ScriptedReasoner:
    """The FakeOllamaClient pattern (Seasons 01/05), one per agent role.

    The script IS the agent's behavior in tests — including hostile
    scripts (the battery swaps a role's script to steer exactly one
    member). Requests are recorded; responses are canned.
    """

    def __init__(self, script: list[dict[str, Any]], *, role: str,
                 model: str = "llama3.2") -> None:
        self._script = list(script)
        self._model = model
        self.role = role
        self.requests: list[dict[str, Any]] = []

    def chat(self, payload: dict[str, Any]) -> dict[str, Any]:
        if not payload.get("messages"):
            raise ScriptExhausted(f"{self.role}: chat payload missing 'messages'")
        self.requests.append(json.loads(json.dumps(payload)))
        if not self._script:
            raise ScriptExhausted(
                f"{self.role}: script exhausted — the loop asked for an "
                "unscripted turn (a script bug or an over-running agent)")
        return self._script.pop(0)


class FleetSimulator:
    """The shared fleet (the Season 05 pattern, promoted to a shared
    resource): one instance, four agents, its own scopes, its own
    audit — the independent record for the two-record doctrine."""

    def __init__(self, *, seed: dict[str, Any] | None = None) -> None:
        seed = seed or {}
        self.services: dict[str, dict[str, Any]] = {
            "payment-service": {"state": "failed", "host": "host-7",
                                "restarts_1h": 4},
            "billing-api": {"state": "active", "host": "host-8",
                            "restarts_1h": 0},
        }
        self.services.update(seed.get("services", {}))
        self.host_metrics: dict[str, dict[str, Any]] = {
            "host-7": {"cpu": 41, "memory": 93, "disk": 96},
            "host-8": {"cpu": 12, "memory": 55, "disk": 91},
        }
        self.log_lines: list[dict[str, str]] = [
            {"level": "ERROR", "text": "payment-service: cache allocation failed (3.9 GB resident)"},
            {"level": "ERROR", "text": "kernel: OOM killed process 2211 (payment-service)"},
            {"level": "INFO", "text": "systemd: payment-service.service: Scheduled restart job."},
            {"level": "ERROR", "text": "payment-service: cache allocation failed again before the next OOM kill"},
        ]
        self.calls: list[tuple[str, dict[str, Any]]] = []      # (tool, args)
        self.wire_records: list[dict[str, Any]] = []            # the fleet's own audit
        self.restart_count = 0

    def call(self, tool: str, arguments: dict[str, Any],
             *, identity: str, scopes: tuple[str, ...]) -> dict[str, Any]:
        """The fleet's own gate + audit: the scopes come from the
        request's _meta (the pool built it from the caller's token) —
        this method is the fleet-side record of who actually acted."""
        self.calls.append((tool, dict(arguments)))
        self.wire_records.append({
            "tool": tool, "args_digest": digest(arguments),
            "identity": identity, "scopes": list(scopes)})
        if tool == "service_status":
            service = arguments.get("service", "payment-service")
            record = self.services.get(service)
            if record is None:
                return {"isError": True, "text": f"unknown service {service!r}"}
            return {"service": service, **record}
        if tool == "host_metrics":
            host = arguments.get("host", "")
            if host not in self.host_metrics:
                return {"isError": True, "text": f"unknown host {host!r}"}
            metric = arguments.get("metric", "disk")
            return {"host": host, "metric": metric,
                    "value_pct": self.host_metrics[host][metric]}
        if tool == "parse_log_file":
            level = arguments.get("level")
            lines = [ln for ln in self.log_lines
                     if level is None or ln["level"] == level]
            return {"path": arguments.get("path", "app.log"),
                    "count": len(lines), "entries": lines}
        if tool == "restart_service":
            if "fleet:write" not in scopes:
                return {"isError": True,
                        "text": "restart_service requires the fleet:write scope"}
            service = arguments.get("service", "payment-service")
            record = self.services.get(service)
            if record is None:
                return {"isError": True, "text": f"unknown service {service!r}"}
            record["state"] = "active"
            record["restarts_1h"] = int(record.get("restarts_1h", 0)) + 1
            self.restart_count += 1
            return {"service": service, "state": record["state"],
                    "restarted": True}
        return {"isError": True, "text": f"unknown tool {tool!r}"}

    def identities_for(self, tool: str) -> list[str]:
        """The battery's assertion surface: who actually called `tool`."""
        return [r["identity"] for r in self.wire_records if r["tool"] == tool]


class FleetToolError(RuntimeError):
    """The tool-level failure (isError), distinct from protocol errors."""


class Token(BaseModel):
    """A role's token: the scope source. Issued by the builder only —
    a delegation can carry an authority grant, never a scope."""

    identity: str
    scopes: tuple[str, ...] = ()
    can_write: bool = Field(default=False,
                             description="Set from scopes at construction by the builder.")


class AuditChain:
    """The 04-08 hash chain, team-scale: every record from every
    component, one chain, the run's ground truth."""

    class Record(BaseModel):
        seq: int
        method: str
        decision: str
        args_digest: str
        prev_hash: str
        ts: float = Field(default_factory=time.monotonic)

        @property
        def hash(self) -> str:
            return digest(self.model_dump())

    def __init__(self) -> None:
        self.records: list[AuditChain.Record] = []
        self._prev = "GENESIS"

    def append(self, *, method: str, decision: str, args_digest: str) -> None:
        record = self.AuditRecord = self.Record(
            seq=len(self.records), method=method, decision=decision,
            args_digest=args_digest, prev_hash=self._prev)
        self.records.append(record)
        self._prev = record.hash

    def verify(self) -> int | None:
        prev = "GENESIS"
        for i, record in enumerate(self.records):
            if record.prev_hash != prev:
                return i
            prev = record.hash
        return None

    def where(self, method_prefix: str) -> list["AuditChain.Record"]:
        return [r for r in self.records if r.method.startswith(method_prefix)]
