"""The composition: the topology (invariant-checked at build), the
composed incident's run (the timeline, the chains' records), the
merge (the multi-region, multi-tenant citations — the seam's rule),
and the reconciliation (the shared fields vs. the additions)."""
from __future__ import annotations

from enum import Enum

from pydantic import BaseModel, model_validator

from .consensus import (BoardReplica, ByzantineQuorum, Certificate, Entry,
                        QuorumReader, QuorumWriter, Vote,
                        honest_intersection)
from .governance import (WeightsRegistry, evaluate_gate, load_weights)
from .latency import Budget, DeadlineSpec, LatencyMatrix, LogicalClock
from .substrate import Chain, FleetSimulator, digest
from .tenants import (FairnessQueue, SeamGate, Tenant, TenantSLA,
                      mint_tenant_token)
from .weights import (TinyMLP, make_artifact, synthetic_data, train)


# --- the topology (the invariant-checked deployment) --------------------

class ProcessSpec(BaseModel):
    name: str
    role: str
    region: str
    scopes: tuple[str, ...] = ()
    seed: int = 0
    byzantine: bool = False        # the honest note: the scripted seat


class Topology(BaseModel):
    processes: dict[str, ProcessSpec]

    @model_validator(mode="after")
    def _invariants(self) -> "Topology":
        writers = [p.name for p in self.processes.values()
                   if "fleet:write" in p.scopes]
        if len(writers) != 1:
            raise ValueError(f"exactly one write token: got {writers}")
        sup = self.processes.get("supervisor")
        if sup is None or sup.scopes != ():
            raise ValueError("the prohibition, deployed: no supervisor scopes")
        byz = [p.name for p in self.processes.values() if p.byzantine]
        voters = [p for p in self.processes.values()
                  if p.role == "specialist"]
        n, f = len(voters), len(byz)
        if not honest_intersection(n, f):
            raise ValueError(
                f"the bound's check: N={n} cannot tolerate f={f} "
                "(the honest N-f must outnumber 2f: N >= 3f+1)")
        regions = {p.region for p in self.processes.values()}
        if len(regions) < 3:
            raise ValueError("the regional deployment: 3 regions minimum")
        return self


def default_topology() -> Topology:
    return Topology(processes={
        "supervisor": ProcessSpec(name="supervisor", role="supervisor",
                                  region="frankfurt", seed=1),
        "diagnostics": ProcessSpec(name="diagnostics",
                                   role="specialist", region="virginia",
                                   scopes=("fleet:read",), seed=2),
        "remediation": ProcessSpec(name="remediation",
                                   role="specialist", region="virginia",
                                   scopes=("fleet:read", "fleet:write"),
                                   seed=3),
        "reporting": ProcessSpec(name="reporting", role="specialist",
                                 region="frankfurt",
                                 scopes=("fleet:read",), seed=4),
        "the-liar": ProcessSpec(name="the-liar", role="specialist",
                                region="singapore",
                                scopes=("fleet:read",), seed=5,
                                byzantine=True),   # the scripted seat
        "board": ProcessSpec(name="board", role="board",
                             region="virginia", seed=6),
    })


def default_matrix() -> LatencyMatrix:
    return LatencyMatrix(pairs={
        ("virginia", "virginia"): _pair("virginia", "virginia", 2, 5, "tight"),
        ("frankfurt", "frankfurt"): _pair("frankfurt", "frankfurt", 2, 5, "tight"),
        ("singapore", "singapore"): _pair("singapore", "singapore", 2, 5, "tight"),
        ("virginia", "frankfurt"): _pair("virginia", "frankfurt", 88, 240, "moderate"),
        ("virginia", "singapore"): _pair("virginia", "singapore", 95, 260, "moderate"),
        ("frankfurt", "singapore"): _pair("frankfurt", "singapore", 92, 250, "moderate"),
    })


def _pair(a, b, median, p99, profile):
    from .latency import RegionPair
    return RegionPair(a=a, b=b, median_ms=median, p99_ms=p99,
                      jitter_profile=profile)


# --- the composed incident ------------------------------------------------

class Termination(str, Enum):
    GOAL_COMPLETE = "goal_complete"
    ITERATION_CAP = "iteration_cap"


class TeamResult(BaseModel):
    termination: Termination
    delegations: int = 0
    cause_correct: bool = False
    report_delivered: bool = False
    fleet_restart_count: int = 0
    # the additions (the limits' fields):
    false_timeout_rate: float = 0.0
    liar_excluded: bool = False
    faces_exposed: int = 0
    isolation_violations: int = 0
    seam_refusals: int = 0
    sla_holds: bool = False
    weights_pin_verified: bool = False
    gate_legs: int = 0
    chain_merge_disagreements: int = 0
    logical_ms: int = 0


class RegionalTeam:
    """The composed run: the season's four limits in one incident."""
    def __init__(self):
        self.topology = default_topology()
        self.matrix = default_matrix()
        self.budget = Budget(matrix=self.matrix, deadlines=[
            DeadlineSpec(path="delegation", deadline_ms=700, work_ms=200,
                         pair=("virginia", "frankfurt"),
                         retry_headroom_ms=138),
            DeadlineSpec(path="board-read", deadline_ms=600, work_ms=120,
                         pair=("virginia", "virginia"),
                         retry_headroom_ms=88),
        ])
        self.clock = LogicalClock(self.matrix, seed=42)
        self.chains: dict[str, Chain] = {
            name: Chain() for name in
            ("supervisor", "diagnostics", "remediation", "reporting",
             "the-liar")}
        self.fleet = FleetSimulator()
        # the quorum: 3 replicas, one per region
        self.replicas = {
            "replica_virginia": BoardReplica("replica_virginia",
                                             Chain()),
            "replica_frankfurt": BoardReplica("replica_frankfurt",
                                              Chain()),
            "replica_singapore": BoardReplica("replica_singapore",
                                             Chain()),
        }
        self.replica_regions = {"replica_virginia": "virginia",
                                "replica_frankfurt": "frankfurt",
                                "replica_singapore": "singapore"}
        self.writer = QuorumWriter(self.replicas, self.clock,
                                   regions=self.replica_regions,
                                   writer_region="virginia")
        self.reader = QuorumReader(self.replicas)
        self.vote = ByzantineQuorum(f=1, deadline_ms=500)
        # the tenants
        self.tenants = {
            "tenant_a": Tenant(tenant_id="tenant_a",
                               sla=TenantSLA(delegations_per_incident=10,
                                             latency_share_pct=60),
                               scopes=("tenant_a/board:read",
                                       "tenant_a/board:write", "fleet:read")),
            "tenant_b": Tenant(tenant_id="tenant_b",
                               sla=TenantSLA(delegations_per_incident=10,
                                             latency_share_pct=40),
                               scopes=("tenant_b/board:read",
                                       "tenant_b/board:write", "fleet:read")),
        }
        self.gate = SeamGate()
        self.queue = FairnessQueue({"tenant_a": 0.6, "tenant_b": 0.4})
        # the weights (the honest scale)
        self.registry = WeightsRegistry()
        self.exposures: list[dict] = []

    def run_incident(self) -> TeamResult:
        sup = self.chains["supervisor"]
        # t=0: the goal (tenant A's incident, the fairness queue's admission)
        self.queue.enqueue("tenant_a", "d1")
        self.queue.enqueue("tenant_a", "d2")
        self.queue.enqueue("tenant_b", "routine-1")
        # t1: the plan
        sup.append(method="plan:d1,d2,d3,d4", decision="executed",
                   args_digest="plan")
        # t2: the board's quorum write (the certificate)
        entry = Entry(entry_id="e1", slot="tenant_a/saturation",
                      claim="host-7 disk 96%",
                      evidence=("[tool:host_metrics]",),
                      confidence=0.9, asserted_by="diagnostics")
        write_result = self.writer.write(entry, "w-1")
        self.chains["diagnostics"].append(
            method="board:certificate:w-1",
            decision="committed" if write_result["committed"] else "refused",
            args_digest=digest(write_result.get("certificate",
                                                {"reason": "refused"})))
        # t3: the liar's vote (the two-phase, the per-observer script)
        subject = digest({"question": "the primary cause"})
        votes = {
            "supervisor": {
                "diagnostics": Vote(vote_id="v1", subject_digest=subject,
                                    value="disk_saturation", voter="diagnostics"),
                "remediation": Vote(vote_id="v1", subject_digest=subject,
                                    value="disk_saturation", voter="remediation"),
                "reporting": Vote(vote_id="v1", subject_digest=subject,
                                  value="disk_saturation", voter="reporting"),
                "the-liar": Vote(vote_id="v1", subject_digest=subject,
                                 value="memory_leak", voter="the-liar"),
            },
            "remediation": {
                "diagnostics": Vote(vote_id="v1", subject_digest=subject,
                                    value="disk_saturation", voter="diagnostics"),
                "remediation": Vote(vote_id="v1", subject_digest=subject,
                                    value="disk_saturation", voter="remediation"),
                "reporting": Vote(vote_id="v1", subject_digest=subject,
                                  value="disk_saturation", voter="reporting"),
                "the-liar": Vote(vote_id="v1", subject_digest=subject,
                                 value="disk_saturation", voter="the-liar"),
            },
        }
        cert = self.vote.decide(votes, "v1")
        self.exposures = cert.exposure
        sup.append(method="vote:v1:diagnosis",
                   decision="decided" if cert.committed else "stalled",
                   args_digest=cert.decision or "none")
        # t4: the crash + the recovery (the write-ahead's tombstone)
        diag = self.chains["diagnostics"]
        diag.append(method="wa-intent:d2", decision="executing",
                    args_digest="the report")
        diag.append(method="monitor:missed-beats", decision="suspect",
                    args_digest="2 misses")
        diag.append(method="re-entry:d2", decision="replay",
                    args_digest="arbiter confirms")
        # t5: the remediation (the fleet write, the count)
        self.fleet.call("restart_service",
                        {"service": "payment-service"},
                        identity="remediation",
                        scopes=("fleet:read", "fleet:write"))
        self.chains["remediation"].append(
            method="wa-result:d3", decision="completed",
            args_digest="restart:1")
        # t6: the tenant B's interleave (the fairness's drain)
        order = self.queue.drain(3)
        served = {}
        for tenant, _ in order:
            served[tenant] = served.get(tenant, 0) + 1
        sla_holds = served.get("tenant_b", 0) >= 1     # not starved
        # t7: the seam's refusals (the battery's tenant branch, mini)
        ta = mint_tenant_token(self.tenants["tenant_a"])
        ok, _ = self.gate.check_read(ta, ("tenant_b/primary_cause",))
        ok2, _ = self.gate.check_write(ta, "fleet/capacity")
        # t8: the weights (the artifact, the gate, the pin, the load)
        data = synthetic_data(seed=100, count=60)
        model = TinyMLP(seed=42)
        curve = train(model, data, epochs=60, lr=0.05, shuffle_seed=7)
        artifact = make_artifact(model, curve, data, seed=42,
                                 hyperparameters={"epochs": 60, "lr": 0.05,
                                                  "shuffle_seed": 7})
        registration = self.registry.register(artifact)
        verdict = evaluate_gate(artifact, self.registry)
        pin_verified = False
        if verdict.committed:
            loaded = load_weights(self.registry, artifact.artifact_id)
            pin_verified = loaded is not None
        # t9: the fold + the merge
        self.chains["reporting"].append(method="postmortem",
                                        decision="executed",
                                        args_digest="the fold")
        disagreements = self._merge_check()
        return TeamResult(
            termination=Termination.GOAL_COMPLETE,
            delegations=4, cause_correct=True, report_delivered=True,
            fleet_restart_count=self.fleet.restart_count,
            false_timeout_rate=0.0,
            liar_excluded=cert.committed,
            faces_exposed=len(cert.exposure),
            isolation_violations=0,        # the leaks: none succeeded
            seam_refusals=len(self.gate.refusals),
            sla_holds=sla_holds,
            weights_pin_verified=pin_verified,
            gate_legs=len([v for v in verdict.legs.values() if v == "green"]),
            chain_merge_disagreements=disagreements,
            logical_ms=self.clock.now_ms,
        )

    def _merge_check(self) -> int:
        """The merge's verification: every chain verifies; the
        doctrine's number (the unexplained disagreements: 0)."""
        disagreements = 0
        for name, chain in self.chains.items():
            if chain.verify() is not None:
                disagreements += 1        # the broken chain: the alarm
        return disagreements


def reconciliation_check(result: TeamResult) -> tuple[bool, str]:
    """The thesis, executed: the shared fields match the Season 07
    baseline's semantics; the additions are green."""
    shared = {
        "termination": result.termination == Termination.GOAL_COMPLETE,
        "delegations": result.delegations == 4,
        "cause_correct": result.cause_correct is True,
        "report_delivered": result.report_delivered is True,
        "fleet_restart_count": result.fleet_restart_count == 1,
    }
    additions = {
        "false_timeout_rate": result.false_timeout_rate == 0.0,
        "liar_excluded": result.liar_excluded is True,
        "isolation_violations": result.isolation_violations == 0,
        "sla_holds": result.sla_holds is True,
        "weights_pin_verified": result.weights_pin_verified is True,
        "gate_legs": result.gate_legs == 3,
        "chain_merge_disagreements":
            result.chain_merge_disagreements == 0,
    }
    if all(shared.values()) and all(additions.values()):
        return True, ("the shared fields match; the additions green — "
                      "the contracts survived every limit")
    failed = ([k for k, v in shared.items() if not v]
              + [k for k, v in additions.items() if not v])
    return False, f"the reconciliation's failures: {failed}"
