"""The unit suite — the contracts: the substrate, the latency
machinery, the quorum, the vote, the tenants, the weights, the
governance, and the composition's reconciliation.

The honest notes (riding the suite, as everywhere): the regions are
simulated (the logical clock — the distance is accounting, never the
sleep); the liar is our own process, scripted; the tenants are
fixtures; the weights are tiny."""
from __future__ import annotations

import pytest

from fleet_team_regional.battery import BATTERY
from fleet_team_regional.consensus import (BoardReplica, ByzantineQuorum,
                                           Entry, QuorumWriter, Vote,
                                           honest_intersection)
from fleet_team_regional.fleet import (RegionalTeam, TeamResult,
                                       Termination, default_matrix,
                                       default_topology, reconciliation_check)
from fleet_team_regional.governance import (WeightsRegistry, evaluate_gate,
                                            load_weights, WeightsDrift)
from fleet_team_regional.latency import (Budget, DeadlineSpec, LatencyMatrix,
                                         LogicalClock, RegionPair, TieredMonitor)
from fleet_team_regional.substrate import Chain, FleetSimulator, digest
from fleet_team_regional.tenants import (FairnessQueue, SeamGate, Tenant,
                                         TenantSLA, mint_tenant_token)
from fleet_team_regional.weights import (TinyMLP, canonical_digest,
                                         lora_adapt, numerical_gradient,
                                         synthetic_data, train,
                                         make_artifact)


# --- the latency machinery (08-01/02) -------------------------------------

def test_matrix_tiering_invariant():
    with pytest.raises(Exception):
        LatencyMatrix(pairs={
            ("a", "a"): RegionPair(a="a", b="a", median_ms=500, p99_ms=600),
            ("a", "b"): RegionPair(a="a", b="b", median_ms=100, p99_ms=200),
        })


def test_budget_refusal_named():
    matrix = LatencyMatrix(pairs={
        ("v", "v"): RegionPair(a="v", b="v", median_ms=2, p99_ms=5),
        ("v", "f"): RegionPair(a="v", b="f", median_ms=88, p99_ms=240),
    })
    with pytest.raises(Exception, match="derived"):
        Budget(matrix=matrix, deadlines=[
            DeadlineSpec(path="read", deadline_ms=100, work_ms=120,
                         pair=("v", "v"), retry_headroom_ms=50)])


def test_deadline_derivation():
    matrix = LatencyMatrix(pairs={
        ("v", "f"): RegionPair(a="v", b="f", median_ms=95, p99_ms=260),
    })
    spec = DeadlineSpec(path="delegation", deadline_ms=680, work_ms=250,
                        pair=("v", "f"), retry_headroom_ms=170)
    required = spec.required(matrix)
    assert required == 250 + 95 + 165 + 170 == 680, "the four terms"


def test_tiered_monitor_bounds():
    monitor = TieredMonitor(local_median_ms=2, cross_p99_ms=240)
    assert monitor.interval_ms == 6            # 3x the local median
    assert monitor.probe_deadline_ms == 480     # 2x the cross p99
    assert monitor.detection_bound_ms() == 2 * 6 + 480


# --- the quorum (08-03) ----------------------------------------------------

def test_quorum_idempotence_and_certificate():
    matrix = LatencyMatrix(pairs={
        ("v", "v"): RegionPair(a="v", b="v", median_ms=2, p99_ms=5),
        ("v", "f"): RegionPair(a="v", b="f", median_ms=88, p99_ms=240),
    })
    clock = LogicalClock(matrix, seed=3)
    replica = BoardReplica("r1", Chain())
    entry = Entry(entry_id="e", slot="s", claim="c",
                  evidence=("[t]",), confidence=0.9, asserted_by="a")
    pos1, fresh1 = replica.append(entry, "w-1")
    pos2, fresh2 = replica.append(entry, "w-1")      # the re-delivery
    assert pos1 == pos2 and not fresh2, "the dedupe: the same position"
    pos3, fresh3 = replica.append(entry, "w-2")     # a different write
    assert pos3 == 2 and fresh3


# --- the Byzantine vote (08-05) ----------------------------------------------

def test_consistent_liar_outvoted():
    quorum = ByzantineQuorum(f=1)
    votes = {obs: {name: Vote(vote_id="v", subject_digest="d",
                               value="disk" if name != "liar" else "memory",
                               voter=name)
                   for name in ("a", "b", "c", "liar")}
             for obs in ("o1", "o2")}
    cert = quorum.decide(votes, "v")
    assert cert.committed and cert.decision == "disk"
    assert len(cert.core) == 4, "the consistent liar is counted (outvoted)"
    assert not cert.exposure, "no contradiction: no exclusion needed"


# --- the tenants (08-06/07) ---------------------------------------------------

def test_bounded_wait_derivation():
    slo = FairnessQueue.bounded_wait_slo(0.4)
    assert slo == 1 + 3, "the current service + the 1/share catch-up"


def test_fairness_ratio_convergence():
    queue = FairnessQueue({"a": 0.7, "b": 0.3})
    for i in range(70):
        queue.enqueue("a", f"a{i}")
    for i in range(30):
        queue.enqueue("b", f"b{i}")
    queue.drain(100)
    assert 60 <= queue.served["a"] <= 80, "the weights' convergence"
    assert queue.served["a"] + queue.served["b"] == 100


# --- the weights (08-09) --------------------------------------------------------

def test_numerical_gradient_agreement():
    model = TinyMLP(seed=5)
    data = synthetic_data(seed=1, count=4)
    x, t = data[0]
    checks = numerical_gradient(model, x, t, sample=6)
    for name, i, j, numerical, derived in checks:
        assert abs(numerical - derived) < 1e-4, \
            f"{name}[{i}][{j}]: numerical {numerical:.6f} vs derived {derived:.6f}"


def test_k3_identical_digests():
    digests = set()
    for _ in range(3):
        model = TinyMLP(seed=42)
        data = synthetic_data(seed=100, count=30)
        train(model, data, epochs=30, lr=0.05, shuffle_seed=7)
        digests.add(canonical_digest(model.serialize()))
    assert len(digests) == 1, "the k=3 identical artifacts"


def test_lora_frozen_base():
    base = TinyMLP(seed=9)
    base_digest = canonical_digest(base.serialize())
    data = synthetic_data(seed=2, count=8)
    B, A = lora_adapt(base, data, epochs=10)
    assert canonical_digest(base.serialize()) == base_digest, \
        "the frozen discipline: the base unchanged"


# --- the governance (08-10) ------------------------------------------------------

def test_uncarded_refusal():
    registry = WeightsRegistry()
    model = TinyMLP(seed=1)
    data = synthetic_data(seed=1, count=10)
    curve = train(model, data, epochs=10, shuffle_seed=7)
    artifact = make_artifact(model, curve, data, seed=1,
                             hyperparameters={"epochs": 10, "lr": 0.05,
                                              "shuffle_seed": 7})
    # the complete artifact: registered
    reg = registry.register(artifact)
    assert reg.ok, reg.reason
    # the uncarded: refused
    from fleet_team_regional.weights import WeightsArtifact
    uncarded = artifact.model_copy(deep=True)
    uncarded.card = {}
    registry2 = WeightsRegistry()
    refused = registry2.register(uncarded)
    assert not refused.ok and "the card is the diff's proxy" in refused.reason


def test_drift_refusal_both_digests():
    registry = WeightsRegistry()
    model = TinyMLP(seed=2)
    data = synthetic_data(seed=2, count=10)
    curve = train(model, data, epochs=10, shuffle_seed=7)
    artifact = make_artifact(model, curve, data, seed=2,
                             hyperparameters={"epochs": 10, "lr": 0.05,
                                              "shuffle_seed": 7})
    registry.register(artifact)
    # the tamper: one weight altered after the pin
    tampered = artifact.model_copy(deep=True)
    tampered.weights["W1"][0][0] += 0.5
    registry._artifacts[artifact.artifact_id] = tampered
    with pytest.raises(WeightsDrift, match="drifted"):
        load_weights(registry, artifact.artifact_id)


# --- the composition (08-11) --------------------------------------------------------

def test_topology_invariants():
    with pytest.raises(Exception, match="write token"):
        topo = default_topology()
        procs = dict(topo.processes)
        procs["reporting"] = procs["reporting"].model_copy(
            update={"scopes": ("fleet:read", "fleet:write")})
        from fleet_team_regional.fleet import Topology
        Topology(processes=procs)


def test_topology_bound_check():
    with pytest.raises(Exception, match="bound"):
        from fleet_team_regional.fleet import Topology, ProcessSpec
        Topology(processes={
            "supervisor": ProcessSpec(name="s", role="supervisor",
                                      region="f"),
            "a": ProcessSpec(name="a", role="specialist", region="v",
                             scopes=("fleet:write",)),
            "b": ProcessSpec(name="b", role="specialist", region="v",
                             byzantine=True),
        })


def test_the_composed_incident_and_reconciliation():
    team = RegionalTeam()
    result = team.run_incident()
    # THE SHARED FIELDS (the S07 baseline's semantics)
    assert result.termination == Termination.GOAL_COMPLETE
    assert result.delegations == 4
    assert result.cause_correct and result.report_delivered
    assert result.fleet_restart_count == 1
    # THE ADDITIONS (the four limits' blocks)
    assert result.false_timeout_rate == 0.0
    assert result.liar_excluded and result.faces_exposed >= 1
    assert result.isolation_violations == 0
    assert result.sla_holds
    assert result.weights_pin_verified and result.gate_legs == 3
    assert result.chain_merge_disagreements == 0
    ok, verdict = reconciliation_check(result)
    assert ok, verdict


def test_the_battery_green():
    for test in BATTERY:
        test()
