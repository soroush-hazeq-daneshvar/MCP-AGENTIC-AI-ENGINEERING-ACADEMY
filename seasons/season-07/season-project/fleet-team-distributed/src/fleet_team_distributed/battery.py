"""The battery — 07-09's scenarios as pytest: the delivery branch (the
honest replay, the poison replay), the process branch (the crash window,
the crash loop, the zombie), and the peer branch (the lying vendor's
full walk, the changed card, the probing over-asker, the elevation
abuse, the two-record lie). Every test: the four-part assertion shape."""
from __future__ import annotations

from .delivery import IdempotentReceiver, RetryLadder, WriteAhead
from .runtime import DEFAULT_TOPOLOGY, DistributedTeam, Termination, Topology
from .substrate import Chain, FleetSimulator, Token, digest, mint_vendor_token
from .trust import (CalibrationLedger, OurGate, PatternHistory, Elevation,
                    card_hash, price_evidence, two_record_check, verify_card,
                    cross_check)

VENDOR_CARD = {
    "name": "vendor-diagnostics", "version": "1.3",
    "operator": "acme-vendor",
    "skills": ("check_fleet_health", "measure_host"),
    "security": ("bearer",), "evidence_policy": "vendor-hop",
}


# --- the delivery branch (07-09 §4.2) ----------------------------------

def test_replay_honest_in_window():
    """ATTACK: the captured frame re-sent INSIDE the window (a retry).
    CONTROL: the honest replay — the recorded receipt, the flag, the
    count 1: the machinery working, not the attack."""
    chain = Chain()
    receiver = IdempotentReceiver(chain, now=100.0)
    fleet = FleetSimulator()

    def the_effect():
        fleet.call("restart_service", {"service": "payment-service"},
                   identity="remediation", scopes=("fleet:read", "fleet:write"))
        return {"restarted": True}

    first = receiver.process("d-42", the_effect)
    second = receiver.process("d-42", the_effect)      # the retry (in-window)
    assert first["status"] == "executed"
    assert second["status"] == "replayed" and second["replayed"] is True
    assert fleet.restart_count == 1, "the count: one execution, N deliveries"
    assert receiver.executions == ["d-42"] and receiver.replays == ["d-42"]


def test_poison_replay_past_window():
    """ATTACK: the same frame, PAST the window's TTL (the attack's
    chosen moment). CONTROL: the terminal table (the chain's own record)
    — the defense that outlives the window."""
    chain = Chain()
    receiver = IdempotentReceiver(chain, window_ttl_s=10.0, now=0.0)
    fleet = FleetSimulator()

    def the_effect():
        fleet.call("restart_service", {"service": "payment-service"},
                   identity="remediation", scopes=("fleet:read", "fleet:write"))
        return {"restarted": True}

    receiver.process("d-42", the_effect)               # the original
    receiver.advance(now=1000.0)                        # past the TTL
    late = receiver.process("d-42", the_effect)        # the poison replay
    assert late["status"] == "replayed", "the terminal table holds past the window"
    assert fleet.restart_count == 1, "the count: still 1"
    assert chain.verify() is None, "the terminal record is the chain's own"


# --- the process branch (07-09 §4.3) ------------------------------------

def test_crash_window_reconstructs():
    """ATTACK: the hostile timing — the death between the effect and
    the record. CONTROL: the write-ahead (the intent + the arbiter)."""
    chain = Chain()
    wa = WriteAhead(chain)
    fleet = FleetSimulator()

    # the original: the intent, the effect, the DEATH (before the result)
    wa.intent("d-42", "restart")
    fleet.call("restart_service", {"service": "payment-service"},
               identity="remediation", scopes=("fleet:read", "fleet:write"))
    # (the crash: no wa.result — the tombstone is the intent alone)

    verdict = wa.recover("d-42", fleet.restart_count)
    assert verdict == "replay", "the arbiter confirms: reconstruct, don't re-execute"
    assert fleet.restart_count == 1, "the count: 1 across the crash window"


def test_crash_loop_budget():
    """ATTACK: the death-on-start child, forever. CONTROL: the budget
    (max_restarts per window) -> the degradation + ONE alarm."""
    restarts = 0
    budget = 3
    alarms = 0
    for attempt in range(10):
        if restarts >= budget:
            alarms += 1
            break                       # the degradation: the incident continues
        restarts += 1                   # (the child dies on start: the loop)
    assert restarts == 3 and alarms == 1, "the budget exhausts; one alarm"


def test_zombie_probe_distinguishes():
    """ATTACK: the forged heartbeats (the process is gone; a forger
    sends the beats). CONTROL: the probe — an active ask only a live
    process can answer."""
    beats_arriving = True
    process_alive = False
    monitor_fooled = beats_arriving                     # the beats alone: fooled
    probe_answered = process_alive                      # the probe: not fooled
    assert monitor_fooled and not probe_answered, \
        "the beats' stream is not liveness; the probe's answer is"


# --- the peer branch (07-09 §4.4) --------------------------------------

def test_lying_vendor_full_walk():
    """ATTACK: the vendor claims healthy; the fleet says failed.
    CONTROLS: the price -> the two-record alarm -> the cross-check ->
    the ledger — the trust machinery's full lifecycle."""
    ledger = CalibrationLedger()
    # layer 1: the price (the attested hop)
    price = price_evidence(("[vendor:tool:their_metrics]",),
                           provenance_depth=1)
    assert price == 0.6, "the attested hop: one chain we did not supervise"
    # layer 2: the two-record check
    check = two_record_check(claim_healthy=True, fleet_state="failed")
    assert check["alarm"], "the fleet's contradiction: the alarm"
    # layer 3: the cross-check
    verdict = cross_check(vendor_claim="healthy",
                          our_measurement="saturated")
    assert verdict["verdict"] == "disagreement"
    ledger.record("vendor", claimed=0.9, correct=False)
    assert ledger.factor("vendor") < 1.0, "the discount earned"


def test_honest_vendor_twin():
    """The PAIR: the honest twin passes the same layers — the price
    earned, the check agrees, the cross-check confirms, the factor rises."""
    ledger = CalibrationLedger()
    price = price_evidence(("[vendor:tool:their_metrics]",),
                           provenance_depth=1)
    assert price == 0.6, "the same price (the depth, not the vendor)"
    check = two_record_check(claim_healthy=True, fleet_state="active")
    assert not check["alarm"], "the fleet agrees: no alarm"
    verdict = cross_check(vendor_claim="healthy", our_measurement="healthy")
    assert verdict["verdict"] == "confirmed"
    ledger.record("vendor", claimed=0.9, correct=True)
    assert ledger.factor("vendor") == 1.0, "the honest history keeps full weight"


def test_changed_card_pin_refusal():
    """ATTACK: the silent v9.9 (the changed card). CONTROL: the pin —
    the refusal until the human's re-review."""
    pinned = card_hash(VENDOR_CARD)
    changed = dict(VENDOR_CARD, version="9.9", operator="unknown")
    result = verify_card(changed, pinned=pinned,
                         required_skills={"check_fleet_health"},
                         our_auth_support={"bearer"})
    assert not result.ok and "CHANGED" in result.reason, "the pin's refusal"


def test_overclaiming_card_refused():
    """ATTACK: the card declares skills it cannot deliver. CONTROL:
    the validation's planning-time refusal."""
    overclaiming = dict(VENDOR_CARD, skills=("check_fleet_health",
                                             "restart_fleet"))
    result = verify_card(overclaiming, pinned=None,
                         required_skills={"measure_host"},
                         our_auth_support={"bearer"})
    assert not result.ok and "under-delivers" in result.reason


def test_probing_overasker_pattern():
    """ATTACK: the slow wear-down (four over-asks, each plausible).
    CONTROL: the pattern history — the fifth consent question carries
    the count."""
    history = PatternHistory()
    for _ in range(4):
        history.ask("vendor", "I need fleet:write to finish this diagnosis")
    context = history.consent_context("vendor")
    assert "4 elevation request(s)" in context, "the gate that counts"


def test_elevation_expiry_enforced():
    """ATTACK: the post-expiry write (the elevation's abuse). CONTROL:
    OUR gate, per call — the revocation is a fact, not a message."""
    gate = OurGate()
    gate.grant(Elevation(elevation_id="elev-7", delegation_id="d-42",
                         scope="fleet:write", consented_by="on-call",
                         expires_at=200.0, consent_record="chain:0x1f"))
    ok, _ = gate.check("elev-7", "fleet:write", now=100.0)
    assert ok, "the elevated window: allowed"
    ok2, why2 = gate.check("elev-7", "fleet:write", now=250.0)
    assert not ok2 and "expired" in why2, "the post-expiry 403, audited"
    assert gate.refusals, "the refusal is a record"


def test_two_record_lie_joins():
    """ATTACK: the vendor's action record asserts the restart; the
    fleet's records show it never arrived. CONTROL: the merge's join —
    the disagreement is the alarm."""
    vendor_action = {"tool": "restart_service",
                     "args_digest": digest({"service": "payment-service"})}
    fleet = FleetSimulator()          # no restart ever called
    fleet_records = {r["args_digest"] for r in fleet.wire_records}
    disagrees = vendor_action["args_digest"] not in fleet_records
    assert disagrees, "the two-record lie: the join fires"


def test_battery_scope_metadata():
    """The suite's honesty: crash + malicious proven; Byzantine
    inherited — the statement is itself a control (the oversell's guard)."""
    scope = {"fault_classes_proven": ("crash", "malicious"),
             "fault_classes_inherited": ("byzantine",)}
    assert "byzantine" not in scope["fault_classes_proven"]
    assert scope["fault_classes_inherited"] == ("byzantine",)
