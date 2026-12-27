"""The channel — 06-03's envelopes, speech acts, mailboxes, dispatcher,
and the handoff brief/receipt. The season's inter-agent communication,
raw and typed."""
from __future__ import annotations

import asyncio
import time
from enum import Enum
from typing import Any

from pydantic import BaseModel, Field, model_validator

from .substrate import AuditChain, digest


class Act(str, Enum):
    INFORM = "inform"
    REQUEST = "request"
    QUERY = "query"
    DELEGATE = "delegate"
    SUBSCRIBE = "subscribe"
    ESCALATE = "escalate"
    REPLY = "reply"
    REFUSE = "refuse"


class Envelope(BaseModel):
    """The message unit: identity (resolved, never claimed), correlation,
    an act with obligations, a typed payload, and the evidence marks."""
    message_id: str
    act: Act
    sender: str = ""                     # overwritten by the dispatcher
    recipient: str
    correlation_id: str | None = None
    in_reply_to: str | None = None
    ts: float = Field(default_factory=time.monotonic)
    deadline_ms: int | None = None
    payload: dict[str, Any] = Field(default_factory=dict)

    @model_validator(mode="after")
    def _act_rules(self) -> "Envelope":
        if self.act in (Act.REPLY, Act.REFUSE) and not self.in_reply_to:
            raise ValueError(f"{self.act.value} requires in_reply_to — conversational closes are never orphans")
        if self.act is Act.REFUSE and not self.payload.get("reason"):
            raise ValueError("REFUSE carries a reason — silence is not refusal")
        if self.act is Act.INFORM and not self.payload.get("evidence"):
            raise ValueError("INFORM carries evidence — an unevidenced claim is the laundering shape (04-05)")
        if self.act is Act.REPLY and not self.correlation_id:
            raise ValueError("REPLY correlates to its QUERY")
        return self


class Undeliverable(RuntimeError):
    """The loud path: validation, unknown recipient, or backpressure."""


class Mailbox:
    """One agent's bounded inbox + the obligations table (06-03 §4.3)."""

    def __init__(self, owner: str, capacity: int = 32) -> None:
        self.owner = owner
        self._queue: asyncio.Queue[Envelope] = asyncio.Queue(maxsize=capacity)
        self.pending: dict[str, Envelope] = {}
        self.violations: list[str] = []          # unanswered obligations
        self.delivered: list[Envelope] = []      # the logs the tests assert

    async def put(self, env: Envelope, block_timeout: float = 1.0) -> None:
        try:
            self._queue.put_nowait(env)
        except asyncio.QueueFull:
            try:
                await asyncio.wait_for(self._queue.join(), timeout=block_timeout)
            except asyncio.TimeoutError as exc:
                raise Undeliverable(
                    f"{self.owner}'s inbox is full and stuck — backpressure "
                    "is the healthy alternative to unbounded buffering") from exc
            self._queue.put_nowait(env)
        self.delivered.append(env)

    async def drain(self) -> Envelope | None:
        try:
            return self._queue.get_nowait()
        except asyncio.QueueEmpty:
            return None

    def check_deadlines(self, now: float) -> list[Envelope]:
        """The obligations enforcement: an open QUERY/REQUEST past its
        deadline becomes a counted violation (a typed REFUSE by the
        dispatcher's bookkeeping — the silent peer is never a hang)."""
        expired = []
        for key, env in list(self.pending.items()):
            if env.deadline_ms and (now - env.ts) * 1000 > env.deadline_ms:
                self.violations.append(f"{key} deadline exceeded")
                expired.append(env)
                del self.pending[key]
        return expired


class Dispatcher:
    """The trusted middle: identity resolution (payload is data,
    resolution is authority), validation, routing, the audit."""

    def __init__(self, roster: dict[str, Mailbox], audit: AuditChain) -> None:
        self._roster = roster
        self._audit = audit

    async def send(self, sender: Mailbox, env: Envelope) -> None:
        env = env.model_copy(update={"sender": sender.owner})   # identity FIRST
        if env.recipient not in self._roster:
            raise Undeliverable(
                f"unknown recipient {env.recipient!r} — the roster is the allowlist")
        if env.act in (Act.QUERY, Act.REQUEST):
            self._roster[env.recipient].pending[
                env.correlation_id or env.message_id] = env
        await self._roster[env.recipient].put(env)
        self._audit.append(method=f"msg:{env.act.value}:{env.sender}->{env.recipient}",
                          decision="delivered",
                          args_digest=digest({"mid": env.message_id,
                                                              "act": env.act.value}))


class HandoffBrief(BaseModel):
    """06-03 §4.5: the typed, lossy, selected context transfer."""
    handoff_id: str
    goal: str = Field(description="Verbatim — the drift anchor.")
    established: tuple[str, ...] = Field(min_length=1,
        description="Selected marked facts — selection is where loss lives.")
    open_questions: tuple[str, ...] = Field(default=())
    budget_ledger: dict[str, int] = Field(default_factory=dict)
    artifacts: tuple[str, ...] = Field(default=())


class HandoffReceipt(BaseModel):
    handoff_id: str
    goal_as_understood: str
    facts_relied_on: tuple[str, ...]
    first_intended_action: str
    budget_ack: int


def diff_handoff(brief: HandoffBrief, receipt: HandoffReceipt) -> list[str]:
    """The misalignment detector: loss is inevitable; undetected loss
    is the failure. Runs before the successor's first action."""
    issues: list[str] = []
    if receipt.goal_as_understood.strip() != brief.goal.strip():
        issues.append(f"GOAL DRIFT: brief={brief.goal!r} "
                      f"understood={receipt.goal_as_understood!r}")
    phantom = set(receipt.facts_relied_on) - set(brief.established)
    if phantom:
        issues.append(f"PHANTOM FACTS: relied on {sorted(phantom)} the brief never established")
    if sum(brief.budget_ledger.values()) != receipt.budget_ack:
        issues.append("BUDGET MISMATCH: the successor's ledger does not add up")
    return issues
