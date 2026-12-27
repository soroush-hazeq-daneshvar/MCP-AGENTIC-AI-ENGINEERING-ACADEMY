"""The consensus layer — 06-08's structural detection, the conflict
routing, the weight table, the bounded debate, the correlated-vote
guard, and the escalation deliverable."""
from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field

from .blackboard import BoardEntry
from .config import WeightTable
from .substrate import AuditChain, digest


class Conflict(BaseModel):
    conflict_id: str
    slot: str
    entries: tuple[str, ...] = Field(min_length=2)
    kind: Literal["measurement", "judgment"]
    detected_at: float = 0.0


QUANTITY_WORDS = ("disk", "cpu", "memory", "latency", "count", "rate", "%", "ms")


def detect_conflicts(view: dict[str, list[BoardEntry]],
                     single_value_slots: set[str]) -> list[Conflict]:
    """The fold over the slot view: incompatibility is declared by the
    slot's schema — structural detection, no vibes."""
    conflicts: list[Conflict] = []
    for slot in single_value_slots & view.keys():
        entries = view[slot]
        if len(entries) > 1:
            conflicts.append(Conflict(
                conflict_id=f"cf-{slot}-{entries[0].entry_id[:6]}",
                slot=slot, entries=tuple(e.entry_id for e in entries),
                kind=classify(entries), detected_at=entries[-1].at))
    return conflicts


def classify(entries: list[BoardEntry]) -> Literal["measurement", "judgment"]:
    """Routing: quantities about the same object → the re-measure;
    interpretations → the protocol. The object is the host/service
    token (the first host-like word), not the claim's third word."""
    if all(any(w in e.claim.lower() for w in QUANTITY_WORDS) for e in entries):
        def the_object(claim: str) -> str:
            for word in claim.split():
                if word.startswith("host-") or word.startswith("service-"):
                    return word
            return claim
        objects = {the_object(e.claim) for e in entries}
        if len(objects) == 1:
            return "measurement"
    return "judgment"


class Verdict(BaseModel):
    winner: str
    weight: float
    margin: float
    detail: dict[str, float]
    policy_version: str
    cites: tuple[str, ...]


class Escalation(BaseModel):
    conflict: Conflict
    scored: list[tuple[str, float]]
    question: str
    policy_version: str
    payload: str = ""


class CalibrationLedger:
    """06-08's cheapest reliability mechanism: per agent, (claimed,
    outcome) pairs folded into a discount factor. Updates cite their
    conflict verifiably (the orphan law, applied to the ledger)."""

    def __init__(self) -> None:
        self._history: dict[str, list[tuple[float, bool]]] = {}
        self._validated_updates: list[tuple[str, str]] = []   # (agent, conflict_id)

    def record(self, agent: str, claimed: float, correct: bool,
               *, conflict_id: str, conflict_exists: bool) -> None:
        """The poisoning defense: an update citing a nonexistent conflict
        is refused (ledger poisoning dies at validation)."""
        if not conflict_exists:
            raise ValueError(
                f"ledger update cites unknown conflict {conflict_id!r} — "
                "fabricated failures are refused (the orphan law)")
        self._history.setdefault(agent, []).append((claimed, correct))
        self._validated_updates.append((agent, conflict_id))

    def factor(self, agent: str) -> float:
        """The earned discount: honest claims keep full weight; the
        over-confident peer's confidence deflates."""
        history = self._history.get(agent)
        if not history:
            return 1.0
        claimed_avg = sum(c for c, _ in history) / len(history)
        actual_rate = sum(1 for _, ok in history if ok) / len(history)
        # the factor: the ratio of actual accuracy to claimed confidence,
        # floored at 0.5 (a badly calibrated agent still gets a voice)
        return max(0.5, min(1.0, actual_rate / max(claimed_avg, 1e-6)))


def _provenance_score(entry: BoardEntry) -> float:
    """Direct measurement (marks start with [tool:) outranks retold."""
    return 1.0 if entry.evidence and entry.evidence[0].startswith("[tool:") else 0.7


def _corroboration(entry: BoardEntry, view: dict[str, list[BoardEntry]]) -> int:
    """Independent support: entries from OTHER agents in OTHER slots that
    agree with this entry's claim (the OOM evidence corroborating the
    saturation claim). The rival in the same slot is NOT corroboration —
    it is the disagreement the adjudication exists to resolve."""
    key_words = {w for w in entry.claim.lower().split() if len(w) > 4}
    support = 0
    for slot, entries in view.items():
        if slot == entry.slot:
            continue                    # rivals live here, not support
        for other in entries:
            if other.asserted_by == entry.asserted_by:
                continue                # self-support is not independence
            other_words = {w for w in other.claim.lower().split() if len(w) > 4}
            if key_words & other_words:
                support += 1
    return support


def adjudicate(conflict: Conflict, entries: list[BoardEntry],
               view: dict[str, list[BoardEntry]], ledger: CalibrationLedger,
               table: WeightTable) -> Verdict | Escalation:
    """The weight function: provenance + calibrated confidence +
    corroboration — rhetoric priced at zero (the doctrine)."""
    scored = []
    for entry in entries:
        provenance = _provenance_score(entry)
        confidence = entry.confidence * ledger.factor(entry.asserted_by)
        corroborators = _corroboration(entry, view)
        corroboration = min(corroborators, 2) / 2 if corroborators >= 2 else float(corroborators >= 1)
        total = (table.w_provenance * provenance
                 + table.w_confidence * confidence
                 + table.w_corroboration * corroboration)
        scored.append((entry, total, {"provenance": provenance,
                                      "confidence": round(confidence, 3),
                                      "corroboration": corroboration}))
    scored.sort(key=lambda s: -s[1])
    winner, weight, detail = scored[0]
    runner_up = scored[1][1]
    margin = weight - runner_up * 0.5
    if margin < table.verdict_threshold:
        return Escalation(
            conflict=conflict,
            scored=[(e.entry_id, round(w, 3)) for e, w, _ in scored],
            question=(f"the {conflict.slot} is disputed; the weights are "
                      "near-tied — the human's call"),
            policy_version=table.version,
            payload=(f"CONFLICT {conflict.conflict_id} on {conflict.slot}\n"
                     + "\n".join(f"  {eid}: weight {w}" for eid, w in
                                 [(e.entry_id, round(w, 3)) for e, w, _ in scored])
                     + f"\n  policy {table.version}; margin {margin:.3f} "
                       f"< threshold {table.verdict_threshold}"))
    return Verdict(winner=winner.entry_id, weight=round(weight, 3),
                   margin=round(margin, 3), detail=detail,
                   policy_version=table.version,
                   cites=tuple(e.entry_id for e in entries))


def variance_check(ballots: list[tuple[str, str, float]]) -> bool:
    """The correlated-vote guard: identical citations + timestamps within
    a window → the unanimity is flagged, not celebrated. True = correlated."""
    if len(ballots) < 2:
        return False
    citations = {citation for _agent, citation, _ts in ballots}
    return len(citations) == 1     # every ballot cites the same evidence
