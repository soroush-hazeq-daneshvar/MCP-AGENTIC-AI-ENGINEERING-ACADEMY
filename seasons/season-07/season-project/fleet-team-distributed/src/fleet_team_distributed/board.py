"""The distributed board — 07-05's epoch protocol: the single authority
(the process is the lock), the visible conflict, the causal freshness,
the marked projection, and the reconstruction (the chain is the board)."""
from __future__ import annotations

from typing import Any

from pydantic import BaseModel, Field

from .substrate import Chain


class Entry(BaseModel):
    """The board's entry: the Season 06 design, carried (the evidence
    mandatory, the supersession linked, the confidence priced)."""
    entry_id: str
    slot: str
    claim: str = Field(max_length=300)
    evidence: tuple[str, ...] = Field(min_length=1)
    confidence: float = Field(ge=0.0, le=1.0)
    asserted_by: str
    provenance_depth: int = 0          # 07-07: the hop (the pricing's input)
    supersedes: str | None = None
    retracted: bool = False


class BoardResponse(BaseModel):
    ok: bool
    epoch: int = 0                     # every answer carries the epoch
    reason: str = ""
    view: dict[str, list[dict]] | None = None


class BoardServer:
    """The single authority: the epoch-stamped handlers (the loop is the
    lock), the natural idempotence on entry IDs, the chain colocated."""
    def __init__(self, chain: Chain):
        self._chain = chain
        self.epoch = 0
        self.entries: list[Entry] = []
        self.refusals: list[str] = []

    def handle(self, message: dict[str, Any]) -> BoardResponse:
        kind = message.get("kind")
        if kind == "assert":
            entry = Entry.model_validate(message["entry"])
            if any(e.entry_id == entry.entry_id for e in self.entries):
                self.refusals.append(f"duplicate:{entry.entry_id}")
                return BoardResponse(ok=False, epoch=self.epoch,
                                     reason="duplicate entry (re-delivery)")
            if entry.supersedes is not None:
                target = next((e for e in self.entries
                              if e.entry_id == entry.supersedes), None)
                if target is None or target.slot != entry.slot:
                    self.refusals.append(f"bad-supersede:{entry.entry_id}")
                    return BoardResponse(ok=False, epoch=self.epoch,
                                         reason="supersede requires a same-slot predecessor")
            self.entries.append(entry)
            self.epoch += 1
            self._chain.append(method=f"board/assert:{entry.slot}:{entry.entry_id}",
                              decision="executed",
                              args_digest=f"{entry.entry_id}:{entry.claim[:40]}")
            return BoardResponse(ok=True, epoch=self.epoch)
        if kind == "read":
            slots = tuple(message.get("slots", ()))
            view = self._fold(slots)
            return BoardResponse(ok=True, epoch=self.epoch, view=view)
        if kind == "epoch":
            return BoardResponse(ok=True, epoch=self.epoch)
        return BoardResponse(ok=False, epoch=self.epoch,
                             reason=f"unknown kind {kind!r}")

    def _fold(self, slots: tuple[str, ...]) -> dict[str, list[dict]]:
        """The pure fold at the current epoch: un-retracted,
        un-superseded — both currents visible on the concurrent
        supersession (the conflict is data, 07-05 §4.4)."""
        superseded = {e.supersedes for e in self.entries if e.supersedes}
        view: dict[str, list[dict]] = {}
        for e in self.entries:
            if e.retracted or e.entry_id in superseded:
                continue
            if e.slot in slots:
                view.setdefault(e.slot, []).append(
                    {"entry_id": e.entry_id, "claim": e.claim,
                     "by": e.asserted_by, "conf": e.confidence,
                     "depth": e.provenance_depth})
        return view

    def reconstruct(self) -> int:
        """The restart: the entries are the chain's records — the fold
        rebuilt, the epoch = the chain's length (never reset)."""
        self.epoch = len(self._chain.records)
        return self.epoch


class Projection(BaseModel):
    """The marked cache: the staleness is a NUMBER (07-05 §4.5)."""
    slots: tuple[str, ...]
    view: dict[str, list[dict]]
    epoch: int
    staleness: int = 0                 # set by the client from the ping


class BoardClient:
    """The client: writes (via the ladder), reads (fresh on demand),
    the staleness arithmetic, the priced repair."""
    def __init__(self, send):
        self._send = send
        self._cache: Projection | None = None

    async def assert_(self, entry: dict) -> BoardResponse:
        response = await self._send({"kind": "assert", "entry": entry})
        return BoardResponse.model_validate(response)

    async def read(self, slots: tuple[str, ...]) -> Projection:
        response = await self._send({"kind": "read", "slots": list(slots)})
        parsed = BoardResponse.model_validate(response)
        self._cache = Projection(slots=slots, view=parsed.view or {},
                                 epoch=parsed.epoch)
        return self._cache

    async def ping(self) -> int:
        response = await self._send({"kind": "epoch"})
        return BoardResponse.model_validate(response).epoch

    async def staleness(self) -> int:
        """The staleness arithmetic: the ping's epoch minus the cache's."""
        if self._cache is None:
            return 0
        current = await self.ping()
        self._cache.staleness = current - self._cache.epoch
        return self._cache.staleness

    async def repair_if_stale(self, slots: tuple[str, ...]) -> Projection:
        """The priced choice: hot slots re-read; the policy's encoding."""
        if self._cache is None or await self.staleness() > 0:
            return await self.read(slots)
        return self._cache
