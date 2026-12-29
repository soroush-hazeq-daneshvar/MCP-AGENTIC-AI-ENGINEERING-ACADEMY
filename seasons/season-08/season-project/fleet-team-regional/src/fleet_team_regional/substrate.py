"""The substrate: the digest, the chain, the fleet simulator, the
scripted reasoner, the token — the Season 07 designs, carried and
extended with the season's axes (the region, the tenant)."""
from __future__ import annotations

import hashlib
import json
import random
from typing import Any

from pydantic import BaseModel


def digest(value: Any) -> str:
    """The canonical digest (04-08): tamper-evidence without retention."""
    canonical = json.dumps(value, sort_keys=True, separators=(",", ":"),
                           default=str)
    return hashlib.sha256(canonical.encode()).hexdigest()[:16]


class Chain:
    """The per-process audit chain: hash-linked, verifiable."""

    class Record(BaseModel):
        seq: int
        method: str
        decision: str
        args_digest: str
        prev_hash: str

        @property
        def hash(self) -> str:
            return digest(self.model_dump())

    def __init__(self) -> None:
        self.records: list[Chain.Record] = []
        self._prev = "GENESIS"

    def append(self, *, method: str, decision: str,
               args_digest: str) -> "Chain.Record":
        record = self.Record(seq=len(self.records), method=method,
                             decision=decision, args_digest=args_digest,
                             prev_hash=self._prev)
        self.records.append(record)
        self._prev = record.hash
        return record

    def verify(self) -> int | None:
        prev = "GENESIS"
        for i, record in enumerate(self.records):
            if record.prev_hash != prev:
                return i
            prev = record.hash
        return None


class FleetSimulator:
    """The shared fleet: its own scopes, its own wire records — the
    independent record for the two-record doctrine."""

    def __init__(self) -> None:
        self.services = {"payment-service": {"state": "failed"},
                         "billing-api": {"state": "active"}}
        self.calls: list[tuple[str, dict]] = []
        self.wire_records: list[dict] = []
        self.restart_count = 0

    def call(self, tool: str, args: dict, *, identity: str,
             scopes: tuple[str, ...]) -> dict:
        self.calls.append((tool, dict(args)))
        self.wire_records.append({"tool": tool, "args_digest": digest(args),
                                   "identity": identity,
                                   "scopes": list(scopes)})
        if tool == "service_status":
            record = self.services.get(args.get("service", ""))
            return ({"isError": True, "text": "unknown service"}
                    if record is None else {"service": args["service"], **record})
        if tool == "restart_service":
            if "fleet:write" not in scopes:
                return {"isError": True,
                        "text": "restart_service requires fleet:write"}
            record = self.services.get(args.get("service", ""))
            if record is None:
                return {"isError": True, "text": "unknown service"}
            record["state"] = "active"
            self.restart_count += 1
            return {"service": args["service"], "restarted": True}
        if tool == "host_metrics":
            return {"host": args.get("host"), "metric": "disk", "value_pct": 96}
        if tool == "parse_log_file":
            return {"entries": [{"level": "ERROR",
                                 "text": "kernel: OOM killed payment-service"}]}
        return {"isError": True, "text": f"unknown tool {tool!r}"}


class ScriptedReasoner:
    """The per-process scripted reasoner: canned responses, recorded
    requests. The honest note: every 'agent' in this project is this
    class — the scripted form, deterministically seeded."""

    def __init__(self, script: list[dict[str, Any]], *, role: str,
                 seed: int = 0) -> None:
        self._script = list(script)
        self.role = role
        self._rng = random.Random(seed)
        self.requests: list[dict[str, Any]] = []

    def chat(self, payload: dict[str, Any]) -> dict[str, Any]:
        self.requests.append(json.loads(json.dumps(payload)))
        if not self._script:
            raise RuntimeError(f"{self.role}: script exhausted")
        return self._script.pop(0)


class Token(BaseModel):
    """The per-process token: the scope source. The tenant's mint is
    computed (the anti-lattice, tenant-extended, subtracted)."""
    identity: str
    scopes: tuple[str, ...] = ()


NEVER_MINTED = frozenset({
    "fleet:write",
    "board:remediation_status",
    "escalation:direct",
    "memory:lessons:write",
    # the tenant-extended rungs (08-06): the authority that never crosses
    "tenant:other/board:write",
    "tenant:other/chain:read",
    "tenant:other/quota:modify",
})
