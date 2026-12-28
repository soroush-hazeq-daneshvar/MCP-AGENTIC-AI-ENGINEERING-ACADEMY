"""The substrate: the shared contracts every module uses — the digest,
the envelope, the chain, and the fixtures (the fleet simulator, the
scripted reasoner). The Season 06 designs, carried and extended with the
boundary's fields (the provenance depth, the replay flags)."""
from __future__ import annotations

import hashlib
import json
import time
from enum import Enum
from typing import Any

from pydantic import BaseModel, Field, model_validator


def digest(value: Any) -> str:
    """The 04-08 canonical digest: tamper-evidence without retention."""
    canonical = json.dumps(value, sort_keys=True, separators=(",", ":"),
                           default=str)
    return hashlib.sha256(canonical.encode()).hexdigest()[:16]


class Act(str, Enum):
    INFORM = "inform"
    REQUEST = "request"
    QUERY = "query"
    DELEGATE = "delegate"
    REPLY = "reply"
    REFUSE = "refuse"
    ACK = "ack"                 # the delivery receipt (07-03): a first-class message


class Envelope(BaseModel):
    """The wire's unit: identity resolved at the boundary (the trusted
    component), the act with its obligations, the provenance depth."""
    message_id: str
    act: Act
    sender: str = ""                     # resolved, never claimed
    recipient: str
    correlation_id: str | None = None
    in_reply_to: str | None = None
    ts: float = Field(default_factory=time.monotonic)
    deadline_ms: int | None = None
    provenance_depth: int = 0           # 07-07: the hop counter (the pricing's input)
    replayed: bool = False              # 07-03: the honesty flag
    payload: dict[str, Any] = Field(default_factory=dict)

    @model_validator(mode="after")
    def _act_rules(self) -> "Envelope":
        if self.act in (Act.REPLY, Act.REFUSE) and not self.in_reply_to:
            raise ValueError(f"{self.act.value} requires in_reply_to")
        if self.act is Act.REFUSE and not self.payload.get("reason"):
            raise ValueError("REFUSE carries a reason — silence is not refusal")
        if self.act is Act.INFORM and not self.payload.get("evidence"):
            raise ValueError("INFORM carries evidence — the laundering shape (04-05)")
        return self


class Chain:
    """The per-process audit chain (04-08): hash-linked, verifiable, the
    durable truth — and (07-03) the terminal table's own record."""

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

    def has(self, method_contains: str, decision: str | None = None) -> bool:
        return any(method_contains in r.method and (decision is None or r.decision == decision)
                   for r in self.records)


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
                                 "identity": identity, "scopes": list(scopes)})
        if tool == "service_status":
            record = self.services.get(args.get("service", ""))
            return ({"isError": True, "text": "unknown service"}
                    if record is None else {"service": args["service"], **record})
        if tool == "restart_service":
            if "fleet:write" not in scopes:
                return {"isError": True,
                        "text": "restart_service requires the fleet:write scope"}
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
    """The per-process scripted reasoner (the Seasons 01/05 pattern):
    canned responses, recorded requests — the death-on-cue directive
    (07-04) is part of the script."""

    def __init__(self, script: list[dict[str, Any]], *, role: str,
                 die_on_cue: int | None = None) -> None:
        self._script = list(script)
        self._consumed = 0
        self.role = role
        self._die_on_cue = die_on_cue
        self.requests: list[dict[str, Any]] = []
        self.died = False

    def chat(self, payload: dict[str, Any]) -> dict[str, Any]:
        self._consumed += 1
        if self._die_on_cue is not None and self._consumed > self._die_on_cue:
            self.died = True
            raise SystemExit(9)              # the scripted death (07-04's causal trigger)
        self.requests.append(json.loads(json.dumps(payload)))
        if not self._script:
            raise RuntimeError(f"{self.role}: script exhausted")
        return self._script.pop(0)


class Token(BaseModel):
    """The per-process token: the scope source. The vendor's mint is
    computed (07-08); the anti-lattice is subtracted at construction."""
    identity: str
    scopes: tuple[str, ...] = ()
    can_write: bool = False


NEVER_MINTED = frozenset({
    "fleet:write",               # the write crosses only by elevation
    "board:remediation_status",  # the owned slots are ours alone
    "escalation:direct",          # their escalations relay through us
    "memory:lessons:write",      # our stores: their data enters priced
})

SKILL_TO_SCOPES: dict[str, tuple[str, ...]] = {
    "check_fleet_health": ("fleet:read",),
    "measure_host": ("fleet:read",),
}


def mint_vendor_token(card_skills: tuple[str, ...]) -> Token:
    """07-08's computed ceiling: the skills' translation ∩ our policy,
    the anti-lattice subtracted structurally."""
    scopes: set[str] = set()
    for skill in card_skills:
        scopes.update(SKILL_TO_SCOPES.get(skill, ()))   # the unmapped row: nothing
    scopes -= NEVER_MINTED
    return Token(identity="vendor", scopes=tuple(sorted(scopes)))
