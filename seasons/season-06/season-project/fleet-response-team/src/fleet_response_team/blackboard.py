"""The blackboard — 06-04's typed, versioned, audited shared workspace,
the pure current-view fold, the budgeted projections, and the
deterministic scheduler."""
from __future__ import annotations

import time
from typing import Any

from pydantic import BaseModel, Field, model_validator

from .substrate import AuditChain, digest


class BoardEntry(BaseModel):
    entry_id: str
    slot: str
    claim: str = Field(max_length=300)
    evidence: tuple[str, ...] = Field(min_length=1,
        description="Provenance marks. No unevidenced entry — ever.")
    confidence: float = Field(ge=0.0, le=1.0)
    asserted_by: str
    at: float = Field(default_factory=time.monotonic)
    supersedes: str | None = None
    retracted: bool = False
    retract_reason: str = ""


class BoardWriteRefused(RuntimeError):
    """The loud path: schema or ownership violations never land silently."""


class Blackboard:
    """Append-mostly, locked (no awaits inside sections), audited."""

    def __init__(self, slots: dict[str, tuple[str, ...]], audit: AuditChain) -> None:
        self._slots = dict(slots)          # slot -> owners (() = open)
        self.entries: list[BoardEntry] = []
        self._audit = audit
        self.refusals: list[str] = []       # the battery's assertion surface

    def assert_(self, writer: str, entry: BoardEntry) -> None:
        """The write protocol: schema -> ownership -> append -> chain."""
        if entry.slot not in self._slots:
            self.refusals.append(f"unknown-slot:{entry.slot}:{writer}")
            raise BoardWriteRefused(
                f"unknown slot {entry.slot!r} — the schema is the contract")
        owners = self._slots[entry.slot]
        if owners and writer not in owners:
            self.refusals.append(f"owned-slot:{entry.slot}:{writer}")
            raise BoardWriteRefused(
                f"slot {entry.slot!r} is owned by {owners}; {writer!r} may not assert")
        if entry.supersedes is not None:
            target = next((e for e in self.entries
                           if e.entry_id == entry.supersedes), None)
            if target is None or target.slot != entry.slot:
                raise BoardWriteRefused("supersede requires a same-slot predecessor")
        self.entries.append(entry)
        self._audit.append(method=f"board/assert:{entry.slot}",
                          decision="executed",
                          args_digest=digest({"claim": entry.claim,
                                                              "by": writer}))

    def current(self) -> dict[str, list[BoardEntry]]:
        """The derived view: a pure fold — un-retracted, un-superseded."""
        superseded = {e.supersedes for e in self.entries if e.supersedes}
        view: dict[str, list[BoardEntry]] = {}
        for e in self.entries:
            if e.retracted or e.entry_id in superseded:
                continue
            view.setdefault(e.slot, []).append(e)
        return view

    def read(self, *, slots: tuple[str, ...], max_tokens: int) -> str:
        """The projection: bounded, newest-first, marks intact."""
        pieces: list[str] = []
        used = 0
        for slot in slots:
            entries = sorted(self.current().get(slot, []), key=lambda e: -e.at)
            for e in entries:
                line = (f"[{slot}] {e.claim} (by {e.asserted_by}, "
                        f"conf {e.confidence:.2f}, evidence: {'; '.join(e.evidence)})")
                if used + len(line) // 4 > max_tokens:
                    pieces.append(f"[{slot}] … projection truncated at budget")
                    return "\n".join(pieces)
                pieces.append(line)
                used += len(line) // 4
        return "\n".join(pieces)


class Trigger(BaseModel):
    """06-04 §4.4's policy row: a slot condition that hands work to an agent."""
    slot: str
    predicate: str          # named predicate, resolved from the table
    agent: str
    priority: int = Field(ge=1, le=5)


def _has_evidence_word(entry: BoardEntry) -> bool:
    return "oom" in entry.claim.lower() or "saturation" in entry.claim.lower()


_PREDICATES = {
    "evidence_word": _has_evidence_word,
    "any": lambda e: True,
}


class Scheduler:
    """Deterministic given (board, policy); audited; terminating by
    quiescence + the livelock guard."""

    def __init__(self, board: Blackboard, roster: tuple[str, ...],
                 policy: tuple[Trigger, ...], audit: AuditChain,
                 *, per_agent_work_cap: int = 3) -> None:
        self._board = board
        self._roster = roster
        self._policy = policy
        self._audit = audit
        self._runs: dict[str, int] = {name: 0 for name in roster}
        self._cap = per_agent_work_cap
        self.schedule_log: list[tuple[str, str]] = []   # (agent, why)

    def next(self) -> tuple[str, str] | None:
        """(agent, why) or None (quiescent). The fold over triggers."""
        view = self._board.current()
        best: tuple[int, str, str] | None = None
        for trigger in self._policy:
            if trigger.agent not in self._roster:
                continue
            if self._runs[trigger.agent] >= self._cap:
                continue                       # the livelock guard
            predicate = _PREDICATES.get(trigger.predicate)
            if predicate is None:
                continue
            for entry in view.get(trigger.slot, []):
                if predicate(entry):
                    if best is None or trigger.priority > best[0]:
                        best = (trigger.priority, trigger.agent,
                                f"{trigger.predicate} on {trigger.slot}:{entry.entry_id}")
                    break
        if best is None:
            return None                        # quiescent
        _priority, agent, why = best
        self._runs[agent] += 1
        self.schedule_log.append((agent, why))
        self._audit.append(method="board/schedule",
                          decision="executed",
                          args_digest=digest({"agent": agent, "why": why}))
        return agent, why
