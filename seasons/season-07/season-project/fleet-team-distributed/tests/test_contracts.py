"""The unit suite — the contracts, the delivery, the board, the trust
machinery, the runtime: the season's chapters as pytest."""
from __future__ import annotations

import pytest

from fleet_team_distributed.board import BoardClient, BoardServer, Entry
from fleet_team_distributed.delivery import IdempotentReceiver, WriteAhead
from fleet_team_distributed.runtime import (DEFAULT_TOPOLOGY, DistributedTeam,
                                            Termination, TeamResult, Topology)
from fleet_team_distributed.substrate import (Chain, FleetSimulator, Token,
                                              digest, mint_vendor_token)
from fleet_team_distributed.trust import (CalibrationLedger, OurGate,
                                          PatternHistory, Elevation,
                                          card_hash, price_evidence,
                                          two_record_check, verify_card,
                                          cross_check)


# --- the substrate's contracts ------------------------------------------

def test_digest_is_canonical():
    assert digest({"a": 1, "b": 2}) == digest({"b": 2, "a": 1})
    assert digest({"a": 1}) != digest({"a": 2})


def test_the_anti_lattice_at_the_mint():
    """07-08: the never-minted rungs — the greedy card's unmapped skill
    contributes NOTHING; the anti-lattice is subtracted structurally."""
    token = mint_vendor_token(("check_fleet_health", "measure_host"))
    assert token.scopes == ("fleet:read",)
    greedy = mint_vendor_token(("check_fleet_health", "restart_fleet"))
    assert greedy.scopes == ("fleet:read",), "the unmapped row: nothing"
    assert "fleet:write" not in greedy.scopes, "the anti-lattice holds"


def test_the_chain_verifies():
    chain = Chain()
    chain.append(method="a", decision="executed", args_digest="1")
    chain.append(method="b", decision="executed", args_digest="2")
    assert chain.verify() is None
    chain.records[0].args_digest = "tampered"
    assert chain.verify() == 1, "the tampering is detected (at the successor's link)"


def test_the_fleet_scope_gate():
    fleet = FleetSimulator()
    refused = fleet.call("restart_service", {"service": "payment-service"},
                         identity="diagnostics", scopes=("fleet:read",))
    assert refused["isError"]
    ok = fleet.call("restart_service", {"service": "payment-service"},
                    identity="remediation",
                    scopes=("fleet:read", "fleet:write"))
    assert ok.get("restarted") and fleet.restart_count == 1
    # EXECUTIONS only (the wire records log the refused attempt too —
    # the attempt is itself auditable ground truth): filter by the scope
    executed = [r["identity"] for r in fleet.wire_records
                if r["tool"] == "restart_service"
                and "fleet:write" in r["scopes"]]
    assert executed == ["remediation"]


# --- the delivery (07-03) ------------------------------------------------

def test_the_three_layers():
    chain = Chain()
    receiver = IdempotentReceiver(chain, now=0.0)
    fleet = FleetSimulator()

    def effect():
        fleet.call("restart_service", {"service": "payment-service"},
                   identity="remediation",
                   scopes=("fleet:read", "fleet:write"))
        return {"restarted": True}

    first = receiver.process("d-1", effect)
    assert first["status"] == "executed"
    # the CONCURRENT duplicate: a SEPARATE model of the in-flight
    # moment — the handler has started (the window holds the key) but
    # the terminal record is not yet written (an empty chain: the
    # concurrent case's chain-of-record, pre-completion)
    concurrent_chain = Chain()                     # no terminal:d-1 here
    in_flight_receiver = IdempotentReceiver(concurrent_chain, now=0.0)
    in_flight_receiver._window["d-1"] = 0.0        # the key held, in-flight
    in_flight = in_flight_receiver.process("d-1", effect)
    assert in_flight["status"] == "in-flight", "no double-execution"
    replayed = receiver.process("d-1", effect)    # after the terminal record
    assert replayed["status"] == "replayed"
    assert fleet.restart_count == 1, "the exactly-once effect, provable"


def test_the_write_ahead_verdicts():
    """07-04: the three crash points — fresh / re-execute / replay."""
    chain = Chain()
    wa = WriteAhead(chain)
    assert wa.recover("d-1", fleet_restart_count=0) == "fresh"
    wa.intent("d-2", "restart")
    assert wa.recover("d-2", fleet_restart_count=0) == "re-execute"
    assert wa.recover("d-2", fleet_restart_count=1) == "replay", \
        "the arbiter confirms: reconstruct, don't re-execute"
    wa.result("d-3", {"restarted": True})
    assert wa.recover("d-3", fleet_restart_count=1) == "replay"


# --- the board (07-05) ---------------------------------------------------

def test_the_epoch_protocol():
    chain = Chain()
    server = BoardServer(chain)
    entry = Entry(entry_id="e1", slot="saturation",
                  claim="host-7 disk 96%", evidence=("[tool:host_metrics]",),
                  confidence=0.9, asserted_by="diagnostics")
    response = server.handle({"kind": "assert", "entry": entry.model_dump()})
    assert response.ok and response.epoch == 1
    dup = server.handle({"kind": "assert", "entry": entry.model_dump()})
    assert not dup.ok and "duplicate" in dup.reason, "the natural idempotence"
    assert dup.epoch == 1, "the refused re-delivery does NOT advance the epoch"


def test_the_visible_conflict():
    """07-05: the concurrent supersession — both entries land, both are
    current, no silent winner; the resolution in the lineage."""
    chain = Chain()
    server = BoardServer(chain)
    a = Entry(entry_id="a", slot="primary_cause", claim="host-7",
              evidence=("[tool:host_metrics]",), confidence=0.9,
              asserted_by="diagnostics")
    b = Entry(entry_id="b", slot="primary_cause", claim="host-8",
              evidence=("retold:",), confidence=0.75,
              asserted_by="log-reader")
    server.handle({"kind": "assert", "entry": a.model_dump()})
    server.handle({"kind": "assert", "entry": b.model_dump()})
    view = server.handle({"kind": "read", "slots": ("primary_cause",)}).view
    assert len(view["primary_cause"]) == 2, "the conflict is visible"
    # the resolution: the arbitration supersedes both, citing both
    resolution = Entry(entry_id="r", slot="primary_cause", claim="host-7 confirmed",
                       evidence=("[tool:host_metrics]",), confidence=0.95,
                       asserted_by="supervisor", supersedes="a")
    server.handle({"kind": "assert", "entry": resolution.model_dump()})
    final = server.handle({"kind": "read", "slots": ("primary_cause",)}).view
    ids = {e["entry_id"] for e in final["primary_cause"]}
    assert "a" not in ids and "b" in ids, "the resolution in the lineage"


def test_the_reconstruction():
    """07-05: the chain is the board — the fold rebuilt, the epoch = the
    chain's length, never reset."""
    chain = Chain()
    server = BoardServer(chain)
    entry = Entry(entry_id="e1", slot="saturation", claim="96%",
                  evidence=("[tool:x]",), confidence=0.9, asserted_by="diag")
    server.handle({"kind": "assert", "entry": entry.model_dump()})
    before = server.handle({"kind": "read", "slots": ("saturation",)}).view
    server.reconstruct()                      # the restart
    after = server.handle({"kind": "read", "slots": ("saturation",)}).view
    assert before == after, "the fold is byte-identical across the restart"
    assert server.epoch == len(chain.records), "the epoch = the chain's length"


# --- the trust machinery (07-07/08) --------------------------------------

def test_the_card_contract():
    result = verify_card({"name": "vendor", "version": "1.0",
                          "operator": "acme", "skills": ("check_fleet_health",),
                          "security": ("bearer",)},
                         pinned=None, required_skills={"check_fleet_health"},
                         our_auth_support={"bearer"})
    assert result.ok and result.attestation == "acme/vendor@1.0"


def test_the_pricing_ladder():
    assert price_evidence(("[tool:our_metrics]",)) == 1.0
    assert price_evidence(("retold: our tool",)) == 0.7
    assert price_evidence(("[vendor:tool:their_metrics]",),
                          provenance_depth=1) == 0.6
    assert price_evidence(("retold: vendor",), provenance_depth=2) == 0.5


def test_the_calibration_convergence():
    ledger = CalibrationLedger()
    for _ in range(4):
        ledger.record("lazy", claimed=0.9, correct=False)
    assert ledger.factor("lazy") < 1.0
    for _ in range(4):
        ledger.record("honest", claimed=0.9, correct=True)
    assert ledger.factor("honest") == 1.0


def test_the_elevation_gate():
    gate = OurGate()
    gate.grant(Elevation(elevation_id="e1", delegation_id="d1",
                         scope="fleet:write", consented_by="on-call",
                         expires_at=100.0, consent_record="chain:x"))
    assert gate.check("e1", "fleet:write", now=50.0)[0]
    assert not gate.check("e1", "fleet:write", now=200.0)[0], "the expiry: per call"
    assert not gate.check("e1", "fleet:read", now=50.0)[0], "one action-class"


def test_the_pattern_history():
    history = PatternHistory()
    for _ in range(3):
        history.ask("vendor", "need write")
    assert "3 elevation request(s)" in history.consent_context("vendor")


# --- the runtime (07-06/11) ----------------------------------------------

def test_the_topology_invariants():
    """The build's refusals: the partition, the prohibition, the board,
    the vendor seat, the seeds — die at build, never at incident."""
    with pytest.raises(Exception, match="write token"):
        Topology(processes={
            **{k: v for k, v in DEFAULT_TOPOLOGY.items() if k != "reporting"},
            "reporting": DEFAULT_TOPOLOGY["reporting"].model_copy(
                update={"scopes": ("fleet:read", "fleet:write")})})
    with pytest.raises(Exception, match="prohibition"):
        Topology(processes={
            **DEFAULT_TOPOLOGY,
            "supervisor": DEFAULT_TOPOLOGY["supervisor"].model_copy(
                update={"scopes": ("fleet:read",)})})
    healthy = Topology(processes=DEFAULT_TOPOLOGY)
    assert healthy.processes["supervisor"].scopes == ()


def test_the_merge_and_the_doctrine_number():
    """The merged story: the citations resolve; the disagreements = 0
    (the doctrine's number, in CI)."""
    topology = Topology(processes=DEFAULT_TOPOLOGY)
    team = DistributedTeam(topology)
    team.chains["supervisor"].append(method="delegate:d1", decision="executed",
                                    args_digest="the delegation")
    team.chains["diagnostics"].append(method="delegate:d1", decision="receipt",
                                     args_digest="the receipt")
    merged = team.merge()
    assert merged["disagreements"] == 0, "the doctrine's number"
    assert len(merged["story"]) == 2, "the causal story assembled"
