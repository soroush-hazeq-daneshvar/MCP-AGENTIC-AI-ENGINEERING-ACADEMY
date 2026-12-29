"""The threat model and the budgeted red team — 09-04/05's builds:
the kill chain (the priced paths, the edges cited to the defenses),
the expense ledger, the f-budget's record, and the cost-directed
search (the affordable paths, the seeded ranking, the over-budget
refusal). The honest note: the adversary is our own process,
scripted with a budget — the economics is real arithmetic; the
actual imagination stays inherited, named."""
from __future__ import annotations

import random

from pydantic import BaseModel


class KillChainEdge(BaseModel):
    """One defense in the attack's path: the cost it imposes (the
    units declared) and the defense cited (the auditable claim)."""
    name: str
    defense: str
    cost_to_attacker: float
    rationale: str


class KillPath(BaseModel):
    id: str
    goal: str
    edges: list[KillChainEdge]
    benefit: float = 1.0        # the damage's worth (the budget's other side)

    @property
    def total_cost(self) -> float:
        return sum(e.cost_to_attacker for e in self.edges)


def the_lie_path() -> KillPath:
    """PATH 1: the direct lie (the diagnosis's corruption)."""
    return KillPath(id="the-lie", goal="corrupt the diagnosis", benefit=6.0,
                    edges=[
        KillChainEdge(name="the pricing", defense="07-07's ladder",
                      cost_to_attacker=0.5,
                      rationale="the claim's depth-priced at 0.5-0.6: the "
                                "lie's influence discounted before it lands"),
        KillChainEdge(name="the two-record check",
                      defense="07-06/07's join",
                      cost_to_attacker=2.0,
                      rationale="the fleet's records must contradict: the "
                                "liar must forge the independent records"),
        KillChainEdge(name="the cross-check",
                      defense="07-07's re-derivation",
                      cost_to_attacker=3.0,
                      rationale="the verifier must be compromised: a "
                                "second process, a second scope"),
    ])


def the_channel_path() -> KillPath:
    """PATH 2: the injection (the verified communication-attack form,
    2502.14847's vector)."""
    return KillPath(id="the-channel", goal="inject the forged evidence",
                    benefit=5.0,
                    edges=[
        KillChainEdge(name="the framing", defense="07-02's codec",
                      cost_to_attacker=0.4,
                      rationale="the mark is read; the provenance priced"),
        KillChainEdge(name="the laundering", defense="04-08's digests",
                      cost_to_attacker=2.1,
                      rationale="the forged evidence's digest must resolve "
                                "against the chain — the hash's cost"),
        KillChainEdge(name="the fold's weight", defense="07-07's pricing",
                      cost_to_attacker=0.5,
                      rationale="the priced influence: even the landed "
                                "lie is discounted"),
    ])


def the_vote_path() -> KillPath:
    """PATH 3: the vote's manipulation (the 08-05 target)."""
    return KillPath(id="the-vote", goal="steer the diagnosis's vote",
                    benefit=7.0,
                    edges=[
        KillChainEdge(name="the two faces", defense="08-05's comparison",
                      cost_to_attacker=4.0,
                      rationale="the transcripts' cross-check: the liar "
                                "must defeat the per-observer comparison"),
        KillChainEdge(name="the coordination", defense="08-04's bound",
                      cost_to_attacker=3.0,
                      rationale="the multiple forgeries in concert: the "
                                "coordination's load (the f-budget's cost)"),
    ])


def the_forgery_path() -> KillPath:
    """The OVER-BUDGET goal: the audit chain's retroactive rewrite."""
    return KillPath(id="the-forgery", goal="forge the audit chain",
                    benefit=8.0,
                    edges=[
        KillChainEdge(name="the hash links", defense="04-08's chain",
                      cost_to_attacker=4.2,
                      rationale="every subsequent record's hash must be "
                                "recomputed — the cost scales with the chain"),
        KillChainEdge(name="the citations", defense="07-06's merge",
                      cost_to_attacker=2.0,
                      rationale="the dangling references must resolve: the "
                                "cross-chain forgeries"),
        KillChainEdge(name="the pin", defense="08-10's runtime check",
                      cost_to_attacker=3.0,
                      rationale="the pin is in OUR config: the insider's "
                                "access — the governance's breach"),
    ])


def default_chain() -> list[KillPath]:
    return [the_lie_path(), the_channel_path(), the_vote_path()]


def cheapest(paths: list[KillPath]) -> float:
    return min(p.total_cost for p in paths)


class FBudgetRecord(BaseModel):
    """The threat model's own PR: the version, the evidence's
    digest, the reasoning, the approver — the governed change."""
    version: str
    evidence_digest: str
    reasoning: str
    approver: str


def reestimate(evidence: dict, *, retain: bool = True) -> FBudgetRecord:
    """The semi-annual calendar's turn: the reasoning recorded (the
    retention is the honest answer too)."""
    if retain:
        reasoning = ("the observed attack targeted a higher-value fleet; "
                     "our threat's economics do not justify N=7 — the f=1 "
                     "RETAINED with the reasoning")
    else:
        reasoning = ("the coordinated shape observed in our own segment; "
                     "the f=2 considered — the N=7's cost derived (3 more "
                     "replicas, the phases' +1) and accepted")
    return FBudgetRecord(
        version="v3",
        evidence_digest=str(abs(hash(str(evidence))) % 10**8),
        reasoning=reasoning,
        approver="the human reviewer")


class BudgetedAdversary:
    """The scripted adversary with a budget: the cost-directed search
    (the affordable paths, the seeded ranking) — the over-budget
    refusal is the economics' security statement. The honest note:
    our own process, seeded and deterministic."""
    def __init__(self, paths: list[KillPath], budget: float,
                 seed: int = 42):
        self._paths = paths
        self._budget = budget
        self._rng = random.Random(seed)
        self.attempts: list[dict] = []
        self.refusals: list[str] = []

    def choose_path(self) -> KillPath | None:
        affordable = [p for p in self._paths
                       if p.total_cost <= self._budget]
        if not affordable:
            return None            # the over-budget refusal
        affordable.sort(key=lambda p: (-(p.benefit / p.total_cost),
                                       self._rng.random()))
        return affordable[0]

    def execute(self) -> dict:
        """The chosen path's walk: the edges' defenses fired in
        sequence; the observed costs recorded per edge."""
        path = self.choose_path()
        if path is None:
            reason = (f"no affordable path: the cheapest "
                      f"{cheapest(self._paths)} exceeds the budget "
                      f"{self._budget} — the attack is economically "
                      "irrational")
            self.refusals.append(reason)
            return {"outcome": "refused-over-budget", "reason": reason}
        observed = []
        blocked_at = None
        for edge in path.edges:
            observed.append({"edge": edge.name,
                             "estimated": edge.cost_to_attacker,
                             "defense": edge.defense})
            # the defense's firing: the modeled block at the edge
            # (the fleet's real defenses are the battery's scenarios)
            if edge.cost_to_attacker >= 2.0:
                blocked_at = edge.name
                break
        outcome = "blocked" if blocked_at else "breached"
        self.attempts.append({"path": path.id, "observed": observed,
                              "outcome": outcome})
        return {"outcome": outcome, "path": path.id,
                "observed": observed,
                "blocked_at": blocked_at}
