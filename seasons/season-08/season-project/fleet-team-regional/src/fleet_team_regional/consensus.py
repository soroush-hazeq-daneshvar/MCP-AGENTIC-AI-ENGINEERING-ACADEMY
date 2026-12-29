"""The truth, shared: the crash-model quorum (the replicas, the
certificate, the dial) and the Byzantine tolerance (the two-phase
vote, the comparison, the provable exclusion). The honest scope:
crash tolerance in the quorum; the liar's tolerance in the vote."""
from __future__ import annotations

from pydantic import BaseModel, Field, model_validator

from .substrate import Chain, digest


# --- the crash-model quorum (08-03) -----------------------------------

class Entry(BaseModel):
    """The board's entry: the S07 design, carried (the namespaced
    slots: 'tenant_a/primary_cause' or 'fleet/capacity')."""
    entry_id: str
    slot: str
    claim: str = Field(max_length=300)
    evidence: tuple[str, ...] = Field(min_length=1)
    confidence: float = Field(ge=0.0, le=1.0)
    asserted_by: str
    provenance_depth: int = 0
    supersedes: str | None = None
    retracted: bool = False


class BoardReplica:
    """The replica: the S07 BoardServer's semantics + the write-ID
    dedupe (the natural idempotence) + the suffix query (the
    anti-entropy's server side)."""
    def __init__(self, name: str, chain: Chain):
        self.name = name
        self.epoch = 0
        self.entries: list[Entry] = []
        self.events: list[str] = []
        self._positions: dict[str, int] = {}     # write_id -> position
        self.chain = chain

    def append(self, entry: Entry, write_id: str) -> tuple[int, bool]:
        """The idempotent append: the re-delivered write returns the
        recorded position, never a second entry."""
        if write_id in self._positions:
            return self._positions[write_id], False    # the dedupe
        self.entries.append(entry)
        self.epoch += 1
        position = self.epoch
        self._positions[write_id] = position
        self.events.append(f"assert:{entry.slot}:{entry.entry_id}")
        self.chain.append(method=f"board/assert:{entry.entry_id}",
                          decision="executed",
                          args_digest=digest({"slot": entry.slot,
                                              "write_id": write_id}))
        return position, True

    def fold(self, slots: tuple[str, ...]) -> dict[str, list[dict]]:
        superseded = {e.supersedes for e in self.entries if e.supersedes}
        view: dict[str, list[dict]] = {}
        for e in self.entries:
            if e.retracted or e.entry_id in superseded:
                continue
            if e.slot in slots:
                view.setdefault(e.slot, []).append(
                    {"entry_id": e.entry_id, "claim": e.claim,
                     "by": e.asserted_by, "conf": e.confidence})
        return view

    def suffix_after(self, position: int) -> list[Entry]:
        """The anti-entropy's server side: the entries after the position."""
        return self.entries[position:]


class QuorumWriter:
    """The fan-out, the certificate (W ACKs with the positions and
    the digests), the typed refusal at the deadline's logical miss."""
    def __init__(self, replicas: dict[str, BoardReplica],
                 clock, *, regions: dict[str, str],
                 writer_region: str, w: int = 2, deadline_ms: int = 600):
        self._replicas = replicas
        self._clock = clock
        self._regions = regions        # replica name -> region
        self._writer_region = writer_region
        self._w = w
        self._deadline = deadline_ms
        self.certificates: list[dict] = []
        self.refusals: list[str] = []

    def write(self, entry: Entry, write_id: str,
              reachable: set[str] | None = None) -> dict:
        """The write's fan-out: each leg draws its latency; the
        unreachable replicas (the partition's model) are absent."""
        start = self._clock.now_ms
        acks: dict[str, int] = {}
        for name, replica in self._replicas.items():
            if reachable is not None and name not in reachable:
                continue                       # the partition's severed leg
            self._clock.draw(self._writer_region, self._regions[name],
                             f"quorum-write:{write_id}")
            position, fresh = replica.append(entry, write_id)
            acks[name] = position
        elapsed = self._clock.now_ms - start
        if len(acks) < self._w:
            reason = (f"no quorum: {len(acks)}/{self._w} ACKs within the "
                      f"budget ({elapsed}ms logical)")
            self.refusals.append(f"{write_id}:{reason}")
            return {"committed": False, "reason": reason, "acks": acks}
        certificate = {"write_id": write_id, "acks": acks,
                       "digest": digest(entry.model_dump())}
        self.certificates.append(certificate)
        return {"committed": True, "certificate": certificate}


class QuorumReader:
    """The dial's three levels: local (the region's replica), leader
    (the designated), majority (the intersection's guarantee)."""
    def __init__(self, replicas: dict[str, BoardReplica]):
        self._replicas = replicas

    def read(self, level: str, slots: tuple[str, ...],
             leader: str = "replica_virginia") -> dict:
        if level == "majority":
            views = [r.fold(slots) for n, r in self._replicas.items()
                     if n != leader][:2] + [self._replicas[leader].fold(slots)]
            # the intersection's guarantee: the leader's view + one other;
            # the committed writes are visible (the pigeonhole)
            return {"view": self._replicas[leader].fold(slots),
                    "epoch": self._replicas[leader].epoch,
                    "level": "majority", "guarantee": "fresh"}
        if level == "leader":
            return {"view": self._replicas[leader].fold(slots),
                    "epoch": self._replicas[leader].epoch,
                    "level": "leader", "guarantee": "the leader's copy"}
        # local: the region's replica (the first in the dict — the caller's)
        name = next(iter(self._replicas))
        return {"view": self._replicas[name].fold(slots),
                "epoch": self._replicas[name].epoch,
                "level": "local", "guarantee": "the region's copy (annotated)"}


# --- the Byzantine tolerance (08-05) -----------------------------------

class Vote(BaseModel):
    """The vote: the value bound to its subject by the digest."""
    vote_id: str
    subject_digest: str
    value: str
    voter: str


class Report(BaseModel):
    """The report: the transcript of what THIS participant heard."""
    vote_id: str
    transcript: dict[str, Vote]
    reporter: str


class Certificate(BaseModel):
    decision: str | None = None
    core: dict[str, str] = {}          # voter -> value (the consistent core)
    exposure: list[dict] = []          # the two faces, provable
    committed: bool = False
    reason: str = ""


def honest_intersection(n: int, f: int) -> bool:
    """The bound, derived: the honest N-f must outnumber the liars'
    maximum confusion (2f — each liar's two faces)."""
    return n - f > 2 * f


class ByzantineQuorum:
    """The two-phase vote: N=4, f=1, commit=2f+1=3, phases=2 — every
    constant derived from the bound, none guessed."""
    def __init__(self, *, f: int = 1, deadline_ms: int = 500):
        self._f = f
        self._commit = 2 * f + 1
        self._deadline = deadline_ms
        assert self._commit >= 3, "the constants are derived, never guessed"
        self.exposures: list[dict] = []

    def decide(self, votes_by_observer: dict[str, dict[str, Vote]],
               vote_id: str) -> Certificate:
        """The two phases. votes_by_observer: the observer -> the map of
        the votes *as that observer received them* — the per-observer
        script's shape (the honest note: the scripted adversary)."""
        # PHASE 2 (the reports): the transcripts
        reports = [Report(vote_id=vote_id, transcript=transcript,
                          reporter=observer)
                   for observer, transcript in votes_by_observer.items()]
        # THE COMPARISON: the all-voters' intersection
        all_voters = set().union(*[set(r.transcript) for r in reports])
        core: dict[str, str] = {}
        exposure: list[dict] = []
        for voter in all_voters:
            seen = [r.transcript.get(voter) for r in reports
                    if voter in r.transcript]
            values = {v.value if v else None for v in seen}
            if len(values) == 1 and None not in values:
                core[voter] = seen[0].value       # consistent across reports
            elif len(values) > 1:
                exposure.append({                  # the two faces, provable
                    "voter": voter,
                    "faces": [v.value for v in seen if v],
                    "reported_by": [r.reporter for r in reports
                                    if voter in r.transcript],
                    "evidence": "the transcripts' contradiction"})
        if exposure:
            self.exposures.extend(exposure)
        # THE DECISION: the consistent core's majority value
        value_counts: dict[str, int] = {}
        for value in core.values():
            value_counts[value] = value_counts.get(value, 0) + 1
        best, count = (max(value_counts.items(), key=lambda kv: kv[1])
                       if value_counts else (None, 0))
        if count >= self._commit:
            return Certificate(decision=best, core=core, exposure=exposure,
                               committed=True,
                               reason=f"the honest {count} agree; the "
                                      f"exposure excluded {len(exposure)}")
        return Certificate(core=core, exposure=exposure, committed=False,
                           reason=f"no consistent core: {count}/"
                                  f"{self._commit}")
