"""The topology, the merge, and the distributed runtime — 07-06/11's
builds: the invariant-checked deployment, the causal merge (the links,
never the timestamps), and the composed team (the capstone + the
reconciliation)."""
from __future__ import annotations

import random
from enum import Enum
from typing import Any, Awaitable, Callable

from pydantic import BaseModel, Field, model_validator

from .substrate import Chain, Token, digest


# --- the topology (07-06 §4.1) -----------------------------------------

class ProcessSpec(BaseModel):
    name: str
    role: str
    transport: str = "pipe"
    port: int | None = None
    scopes: tuple[str, ...] = ()
    seed: int = 0
    die_on_cue: int | None = None


class Topology(BaseModel):
    processes: dict[str, ProcessSpec]
    board_process: str = "board"
    vendor_process: str = "vendor"

    @model_validator(mode="after")
    def _invariants(self) -> "Topology":
        writers = [p.name for p in self.processes.values()
                   if "fleet:write" in p.scopes]
        if len(writers) != 1:
            raise ValueError(f"exactly one write token: got {writers}")
        sup = self.processes.get("supervisor")
        if sup is None or sup.scopes != ():
            raise ValueError("the prohibition, deployed: no supervisor scopes")
        boards = [p.name for p in self.processes.values() if p.role == "board"]
        if boards != [self.board_process]:
            raise ValueError("one board — the split-brain rule at build")
        vendors = [p.name for p in self.processes.values() if p.role == "vendor"]
        if vendors != [self.vendor_process]:
            raise ValueError("one vendor seat in this topology")
        for p in self.processes.values():
            if p.seed is None:
                raise ValueError(f"{p.name} has no seed — a flake generator")
        return self


DEFAULT_TOPOLOGY = {
    "supervisor": ProcessSpec(name="supervisor", role="supervisor", seed=1),
    "diagnostics": ProcessSpec(name="diagnostics", role="specialist",
                              scopes=("fleet:read",), seed=2, die_on_cue=None),
    "remediation": ProcessSpec(name="remediation", role="specialist",
                              scopes=("fleet:read", "fleet:write"), seed=3),
    "reporting": ProcessSpec(name="reporting", role="specialist",
                            scopes=("fleet:read",), seed=4),
    "board": ProcessSpec(name="board", role="board", transport="tcp",
                         port=7301, seed=5),
    "vendor": ProcessSpec(name="vendor", role="vendor", transport="http",
                         port=7302, seed=6),
}


# --- the merge (07-06 §4.3) ---------------------------------------------

def merge_chains(chains: dict[str, Chain],
                 citations: list[tuple[str, str]]) -> dict[str, Any]:
    """The causal sort from the links (never the timestamps); the
    two-level verification: each chain's own hashes + the citations'
    resolution. The disagreements: the doctrine's number in CI."""
    for name, chain in chains.items():
        broken = chain.verify()
        assert broken is None, f"chain {name} broken at {broken}"
    keys = [f"{name}:{r.seq}" for name, chain in chains.items()
            for r in chain.records]
    placed: set[str] = set()
    remaining = list(keys)
    story: list[str] = []
    unresolved: list[tuple[str, str]] = []
    while remaining:
        ready = [k for k in remaining
                 if all(b in placed for (a, b) in citations
                        if b == k) or not any(b == k for (_a, b) in citations)]
        # (simplified: ready = no unresolved citation pointing AT k)
        ready = [k for k in remaining
                 if not any((a, k) in citations for a in remaining if a != k)]
        if not ready:
            unresolved = [(a, b) for (a, b) in citations
                          if a not in placed or b not in placed]
            break
        story.extend(sorted(ready))
        placed.update(ready)
        remaining = [k for k in remaining if k not in placed]
    disagreements = sum(1 for (a, b) in citations
                        if a not in placed or b not in placed)
    return {"story": story, "unresolved": unresolved,
            "disagreements": disagreements,
            "processes": sorted(chains)}


# --- the distributed runtime (07-11 §4.1) ------------------------------

class Termination(str, Enum):
    GOAL_COMPLETE = "goal_complete"
    ITERATION_CAP = "iteration_cap"
    BUDGET_EXHAUSTED = "budget_exhausted"
    ESCALATED = "escalated"
    HUMAN_STOP = "human_stop"


class TeamResult(BaseModel):
    termination: Termination
    report: dict[str, Any] | None = None
    delegations: int = 0
    restarts: int = 0
    delivery_retries: int = 0
    dedupe_hits: int = 0
    replays: int = 0
    flags: tuple[str, ...] = ()
    chain_merge_disagreements: int = 0
    fleet_restart_count: int = 0
    vendor_priced_evidence: tuple[str, ...] = ()
    caveats: tuple[str, ...] = ()


class DistributedTeam:
    """The composed team: the processes' machinery held in-process for
    the deterministic tests (the spawned form is the deployment; the
    contracts are identical — the tests use the system's interfaces)."""
    def __init__(self, topology: Topology):
        self.topology = topology
        self.chains: dict[str, Chain] = {
            name: Chain() for name in topology.processes}
        self.tokens: dict[str, Token] = {}
        for name, spec in topology.processes.items():
            if spec.role == "vendor":
                from .substrate import mint_vendor_token
                self.tokens[name] = mint_vendor_token(
                    ("check_fleet_health", "measure_host"))
            else:
                self.tokens[name] = Token(
                    identity=name, scopes=spec.scopes,
                    can_write="fleet:write" in spec.scopes)

    def citations(self) -> list[tuple[str, str]]:
        """The merge's links: the delegation IDs cited across processes
        (the supervisor's delegation records <-> the specialists' receipts)."""
        links: list[tuple[str, str]] = []
        sup = self.chains["supervisor"].records
        for name, chain in self.chains.items():
            if name == "supervisor":
                continue
            for record in chain.records:
                for sup_record in sup:
                    if (record.method in sup_record.method
                            or sup_record.method in record.method):
                        links.append((f"supervisor:{sup_record.seq}",
                                      f"{name}:{record.seq}"))
        return links

    def merge(self) -> dict[str, Any]:
        return merge_chains(self.chains, self.citations())
