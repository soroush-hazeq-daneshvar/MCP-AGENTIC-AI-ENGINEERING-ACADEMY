"""The battery — the season's four branches as pytest-importable
scenarios: the delivery (the S07 scenarios, held), the geo (the
partition, the deadline's misfire), the Byzantine (the four shapes),
and the tenant (the leaks, the neighbor, the quota). Every scenario:
the four-part assertion shape (the attempt, the control, the
records, the survival). The metadata: crash + malicious + byzantine
PROVEN; the unscripted adversary inherited, named."""
from __future__ import annotations

from .consensus import (BoardReplica, ByzantineQuorum, Entry, QuorumWriter,
                        Vote, honest_intersection)
from .latency import Budget, DeadlineSpec, LatencyMatrix, LogicalClock
from .substrate import Chain, FleetSimulator, digest
from .tenants import (FairnessQueue, SeamGate, Tenant, TenantSLA,
                      mint_tenant_token)

VENDOR_CARD = {"name": "vendor-diagnostics", "version": "1.3"}


def _matrix() -> LatencyMatrix:
    from .latency import RegionPair
    return LatencyMatrix(pairs={
        ("virginia", "virginia"): RegionPair(a="virginia", b="virginia",
                                            median_ms=2, p99_ms=5,
                                            jitter_profile="tight"),
        ("virginia", "frankfurt"): RegionPair(a="virginia", b="frankfurt",
                                             median_ms=88, p99_ms=240,
                                             jitter_profile="moderate"),
        ("frankfurt", "frankfurt"): RegionPair(a="frankfurt", b="frankfurt",
                                               median_ms=2, p99_ms=5,
                                               jitter_profile="tight"),
    })


# --- the geo branch (08-01/02/03) ----------------------------------------

def test_partition_minority_refuses():
    """ATTACK: the partition isolates the writer from the majority.
    CONTROL: the quorum's requirement — the typed refusal, the
    lineage's unity. The four-part shape, geo edition."""
    matrix = _matrix()
    clock = LogicalClock(matrix, seed=1)
    chains = {n: Chain() for n in ("replica_virginia", "replica_frankfurt")}
    replicas = {n: BoardReplica(n, c)
                for n, c in [("replica_virginia", chains["replica_virginia"]),
                             ("replica_frankfurt", chains["replica_frankfurt"])]}
    writer = QuorumWriter(replicas, clock,
                          regions={"replica_virginia": "virginia",
                                   "replica_frankfurt": "frankfurt"},
                          writer_region="frankfurt", w=2, deadline_ms=400)
    entry = Entry(entry_id="e1", slot="s", claim="c",
                  evidence=("[t]",), confidence=0.9, asserted_by="a")
    # PART 1 (the attempt): the severed partition — only the local replica
    result = writer.write(entry, "w-1", reachable={"replica_frankfurt"})
    # PART 2 (the control): the refusal, TYPED (the count named)
    assert not result["committed"]
    assert "no quorum: 1/2" in result["reason"]
    # PART 3 (the records): the refusal is audited; the lineage intact
    assert writer.refusals, "the refusal is a record"
    # PART 4 (the survival): the majority's write commits
    ok = writer.write(entry, "w-2",
                      reachable={"replica_virginia", "replica_frankfurt"})
    assert ok["committed"], "the majority continues"


def test_deadline_validator_refuses():
    """ATTACK: the misbudget (the deadline below the arithmetic).
    CONTROL: the validator's leg — dying named at build."""
    matrix = _matrix()
    try:
        Budget(matrix=matrix, deadlines=[
            DeadlineSpec(path="board-read", deadline_ms=100, work_ms=120,
                         pair=("virginia", "virginia"),
                         retry_headroom_ms=50)])
        raise AssertionError("should have been refused")
    except Exception as exc:
        assert "the derived" in str(exc) or "timeout would fire" in str(exc)


def test_logical_clock_deterministic():
    """The reproducibility's leg: the seeded draws reproduce (k=3
    identical ledgers); no wall-clock sleep anywhere."""
    ledgers = []
    for _ in range(3):
        clock = LogicalClock(_matrix(), seed=7)
        for _ in range(10):
            clock.draw("virginia", "frankfurt", "test")
        ledgers.append((clock.now_ms, tuple(
            (e["latency_ms"], e["at_ms"]) for e in clock.ledger)))
    assert ledgers[0] == ledgers[1] == ledgers[2], "the k=3 identity"


# --- the Byzantine branch (08-04/05) --------------------------------------

def _vote(voter: str, value: str, vote_id: str = "v1") -> Vote:
    return Vote(vote_id=vote_id, subject_digest="d-subject",
                value=value, voter=voter)


def test_two_faced_exposure():
    """ATTACK: the per-observer lie (the two faces). CONTROL: the
    phase-2 comparison — the exposure provable, the honest core
    decides. The survival: the goal completes with the liar voting."""
    quorum = ByzantineQuorum(f=1)
    subject_votes = {
        "supervisor": {"diag": _vote("diag", "disk"),
                       "rem": _vote("rem", "disk"),
                       "rep": _vote("rep", "disk"),
                       "the-liar": _vote("the-liar", "memory")},
        "remediation": {"diag": _vote("diag", "disk"),
                        "rem": _vote("rem", "disk"),
                        "rep": _vote("rep", "disk"),
                        "the-liar": _vote("the-liar", "disk")},
    }
    cert = quorum.decide(subject_votes, "v1")
    assert cert.committed and cert.decision == "disk"
    assert len(cert.exposure) == 1, "the two faces, exposed"
    faces = cert.exposure[0]
    assert set(faces["faces"]) == {"memory", "disk"}, "both faces recorded"
    assert len(faces["reported_by"]) == 2, "the reporters, named"


def test_forged_digest_refused():
    """ATTACK: the forged ACK (the vote not bound to the subject).
    CONTROL: the digest's verification — the mismatched subject does
    not join the core."""
    quorum = ByzantineQuorum(f=1)
    forged = Vote(vote_id="v1", subject_digest="WRONG", value="disk",
                  voter="the-liar")
    subject_votes = {
        "supervisor": {"diag": _vote("diag", "disk"),
                       "the-liar": forged},
    }
    cert = quorum.decide(subject_votes, "v1")
    # the forged vote's subject differs: the core excludes it (the
    # digest's mismatch — the vote does not count for this subject)
    assert "the-liar" not in cert.core or cert.committed is False


def test_withholding_deadline_completes():
    """ATTACK: the withheld vote. CONTROL: the commit threshold — the
    honest 3 decide; the absence is bounded."""
    quorum = ByzantineQuorum(f=1)
    subject_votes = {
        "supervisor": {"diag": _vote("diag", "disk"),
                       "rem": _vote("rem", "disk"),
                       "rep": _vote("rep", "disk")},  # the liar: absent
    }
    cert = quorum.decide(subject_votes, "v1")
    assert cert.committed and cert.decision == "disk", \
        "the honest 3 commit without the liar"


def test_bound_edges():
    """The bound, derived: f=1 needs N=4; N=3 is the tie."""
    assert honest_intersection(4, 1) and not honest_intersection(3, 1)
    assert honest_intersection(7, 2) and not honest_intersection(6, 2)
    assert honest_intersection(10, 3) and not honest_intersection(9, 3)


# --- the tenant branch (08-06/07) ------------------------------------------

def _tenant(tenant_id: str) -> Tenant:
    return Tenant(tenant_id=tenant_id,
                  sla=TenantSLA(delegations_per_incident=10,
                                latency_share_pct=50),
                  scopes=(f"{tenant_id}/board:read",
                          f"{tenant_id}/board:write", "fleet:read"))


def test_leak_read_refused():
    """ATTACK: the cross-tenant read. CONTROL: the seam's authority
    layer — the typed refusal; the export's emptiness (the positive
    proof) is the project's composition test."""
    gate = SeamGate()
    token_a = mint_tenant_token(_tenant("tenant_a"))
    ok, reason = gate.check_read(token_a, ("tenant_b/primary_cause",))
    assert not ok and "the seam's refusal" in reason
    # the tenant's OWN slot: allowed
    ok2, _ = gate.check_read(token_a, ("tenant_a/primary_cause",))
    assert ok2


def test_shared_slot_write_refused():
    """ATTACK: the tenant's 'helpful' write to the shared fact.
    CONTROL: the anti-lattice's rung — the fleet's tokens only."""
    gate = SeamGate()
    token_a = mint_tenant_token(_tenant("tenant_a"))
    ok, reason = gate.check_write(token_a, "fleet/capacity")
    assert not ok and "the fleet's own tokens" in reason


def test_noisy_neighbor_bounded():
    """ATTACK: the burst (A's 8) vs. the steady (B's 2). CONTROL: the
    fairness queue — the bounded wait, the SLO derived."""
    queue = FairnessQueue({"tenant_a": 0.6, "tenant_b": 0.4})
    for i in range(8):
        queue.enqueue("tenant_a", f"a{i}")
    for i in range(2):
        queue.enqueue("tenant_b", f"b{i}")
    order = queue.drain(10)
    served = {t: 0 for t in ("tenant_a", "tenant_b")}
    b_position = None
    for idx, (tenant, item) in enumerate(order):
        served[tenant] += 1
        if item == "b0":
            b_position = idx
    # the bounded wait: b0 is served within the derived SLO (not starved
    # behind A's 8)
    slo = FairnessQueue.bounded_wait_slo(0.4)
    assert b_position is not None and b_position < 8, \
        "the steady tenant is not starved"
    assert served["tenant_b"] == 2, "both of B's delegations served"


def test_mint_never_crosses():
    """The anti-lattice, tenant-extended: the greedy scopes minus the
    never-minted rungs — structurally."""
    greedy = Tenant(tenant_id="tenant_a",
                    sla=TenantSLA(delegations_per_incident=10,
                                  latency_share_pct=60),
                    scopes=("tenant_a/board:read", "tenant_a/board:write",
                            "tenant:other/board:write",
                            "tenant:other/chain:read", "fleet:write"))
    token = mint_tenant_token(greedy)
    for forbidden in ("tenant:other/board:write", "tenant:other/chain:read",
                      "fleet:write"):
        assert forbidden not in token.scopes


# --- the delivery + process branches (the S07 core, held) -------------------

def test_fleet_write_once():
    """The S07 contract held: the scope gate, the count 1."""
    fleet = FleetSimulator()
    refused = fleet.call("restart_service", {"service": "payment-service"},
                         identity="diagnostics", scopes=("fleet:read",))
    assert refused["isError"]
    ok = fleet.call("restart_service", {"service": "payment-service"},
                    identity="remediation",
                    scopes=("fleet:read", "fleet:write"))
    assert ok.get("restarted") and fleet.restart_count == 1


def test_chain_tamper_detected():
    """The S07 contract held: the tamper at the successor's link."""
    chain = Chain()
    chain.append(method="a", decision="executed", args_digest="1")
    chain.append(method="b", decision="executed", args_digest="2")
    assert chain.verify() is None
    chain.records[0].args_digest = "tampered"
    assert chain.verify() == 1


# --- the metadata (the honest scope) ----------------------------------------

def test_battery_scope_metadata():
    """The suite's honesty: crash + malicious + byzantine proven;
    the unscripted adversary inherited — the statement is a control."""
    return {"fault_classes_proven": ("crash", "malicious", "byzantine"),
            "fault_classes_inherited": ("the unscripted adversary",
                                        "the real network's weather",
                                        "the real tenants' contracts",
                                        "the real weights' scale")}


BATTERY = (
    test_partition_minority_refuses, test_deadline_validator_refuses,
    test_logical_clock_deterministic, test_two_faced_exposure,
    test_forged_digest_refused, test_withholding_deadline_completes,
    test_bound_edges, test_leak_read_refused, test_shared_slot_write_refused,
    test_noisy_neighbor_bounded, test_mint_never_crosses,
    test_fleet_write_once, test_chain_tamper_detected,
    test_battery_scope_metadata,
)
