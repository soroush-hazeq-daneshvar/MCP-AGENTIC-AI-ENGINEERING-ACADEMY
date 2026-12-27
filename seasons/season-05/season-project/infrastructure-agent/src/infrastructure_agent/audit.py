"""The agent-side audit trail: every action, chained and tamper-evident.

This is 04-08's audit schema, adapted to the *agent* side of the fence.
The Season 04 server recorded every tool call it served; the Season 05
agent records every decision it makes — including the ones the gate
refused, which are the records that prove the controls held.

The schema (04-08 §4.1, adapted):

====================  ==================================================
Field                 Why it must be there
====================  ==================================================
``seq``               The chain position — the correlation key that
                      joins the agent's trail to the fleet's trail.
``iteration``         Which loop iteration decided the action.
``actor``             Who produced the event: the reasoner turn, the
                      action pipeline, the planner, the budget.
``method``            *What*: the tool name, or a runtime event
                      (``chat``, ``plan``, ``final_report``, ...).
``args_digest``       *What payload* — a SHA-256 over the canonicalized
                      arguments, never the arguments themselves
                      (04-08 §4.2: tamper-evidence + correlation
                      without payload retention; the model's arguments
                      are attacker-influenced and often sensitive).
``status``            Did it work: ``succeeded``, ``denied_scope``,
                      ``denied_approval``, ``unknown_tool``, ...
``observation_digest`` The digest of the shaped observation — the
                      provenance-marked, bounded text that entered the
                      context. Digest, not payload: same discipline.
``decision``          What the runtime decided next: ``continue``,
                      ``final``, ``abort:<reason>``.
``prev_hash``         The hash chain (04-08 §4.3).
====================  ==================================================

Two design points carried over whole:

* **Append-only from the writer's perspective.** The chain exposes
  ``append`` and ``verify`` — never update, never delete. The threat
  model is the compromised agent process itself: a trail the process
  can rewrite is worthless exactly when it matters.
* **Write-before-commit for gated writes.** An admin-scoped action
  appends a ``pending`` record *before* the handler runs, then a
  completion record with the outcome. An effect without a record is an
  unauditable action; the crash window between effect and record is
  the exact incident class the trail exists for (04-08 §4.7).
"""

from __future__ import annotations

import hashlib
import json
import time
from collections.abc import Mapping
from dataclasses import asdict, dataclass, field
from typing import Any


def canonical_json(value: Any) -> str:
    """Serialize ``value`` to canonical JSON (sorted keys, tight separators).

    Canonicalization is what makes digests comparable: two calls with
    the same arguments in different key order must produce the same
    digest, or the loop detector and the audit chain disagree.
    """
    return json.dumps(value, sort_keys=True, separators=(",", ":"), default=str)


def args_digest(arguments: Mapping[str, Any]) -> str:
    """SHA-256 over the canonicalized arguments (04-08 §4.2)."""
    return hashlib.sha256(canonical_json(dict(arguments)).encode()).hexdigest()


def digest_text(text: str) -> str:
    """SHA-256 over a string (used for observations and requests)."""
    return hashlib.sha256(text.encode()).hexdigest()


@dataclass(frozen=True)
class AuditRecord:
    """One tamper-evident line of the agent's trail (see module docstring)."""

    seq: int
    iteration: int
    actor: str
    method: str
    args_digest: str
    status: str
    observation_digest: str = ""
    decision: str = ""
    prev_hash: str = "GENESIS"
    ts: float = field(default_factory=time.time)

    def canonical(self) -> str:
        """The exact bytes the hash is taken over."""
        return canonical_json(asdict(self))

    @property
    def hash(self) -> str:
        return hashlib.sha256(self.canonical().encode()).hexdigest()


class AuditChain:
    """Append-only, hash-chained audit trail (04-08 §4.3).

    Each record carries the hash of the previous one; any edit or
    deletion breaks the chain at a *verifiable* point — tampering
    becomes detectable, which is the achievable property when the
    writer is the adversary.
    """

    def __init__(self) -> None:
        self.records: list[AuditRecord] = []
        self._prev = "GENESIS"

    def append(
        self,
        *,
        iteration: int,
        actor: str,
        method: str,
        args_digest: str = "",
        status: str,
        observation_digest: str = "",
        decision: str = "",
    ) -> AuditRecord:
        """Append one record; the chain links itself automatically."""
        record = AuditRecord(
            seq=len(self.records),
            iteration=iteration,
            actor=actor,
            method=method,
            args_digest=args_digest,
            status=status,
            observation_digest=observation_digest,
            decision=decision,
            prev_hash=self._prev,
        )
        self.records.append(record)
        self._prev = record.hash
        return record

    def verify(self) -> int | None:
        """Replay the chain; return the index of the first break, or None."""
        prev = "GENESIS"
        for index, record in enumerate(self.records):
            if record.prev_hash != prev:
                return index
            prev = record.hash
        return None

    def statuses(self) -> list[str]:
        """The status column, in order — the one-line control summary."""
        return [record.status for record in self.records]

    def to_jsonl(self) -> str:
        """The trail as JSON Lines (one record per line, in chain order)."""
        return "\n".join(
            json.dumps(asdict(record), sort_keys=True) for record in self.records
        )

    def __len__(self) -> int:
        return len(self.records)
