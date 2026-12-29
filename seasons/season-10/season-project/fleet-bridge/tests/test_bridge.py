"""The composition's suite: the bridged reconciliation (the two
lists + the reuse + the state), the battery's green, and the
k-form's reproduction."""
from __future__ import annotations

import json

from fleet_bridge.battery import BRANCH
from fleet_bridge.bridge import reconcile_bridged, run_bridged_game_day


def test_the_bridged_reconciliation():
    """The composed bridged run: the S09 shared fields held; the
    bridge's additions green; the reuse proven; the hand-off
    accepted — the state named (the crossing never claimed)."""
    result = run_bridged_game_day()
    # THE SHARED FIELDS (the S09 semantics — held)
    assert result.s09_shared_held
    # THE BRIDGE's ADDITIONS (the four contracts — green)
    assert result.adapter_contracts_held
    assert result.fidelity_compared and result.labels_present
    assert result.graduations_cited and result.walk_verified
    assert result.trail_continuous and result.handoff_accepted
    # THE REUSE (the one-story property — the digests' identity)
    assert result.receipt_reuse_cited, "the receipt cited by the chronology"
    assert result.evidence_reuse_cited, "the evidence cited by the graduation"
    # THE HONEST STATE (the crossing never claimed)
    assert "pending" in result.first_real_events
    ok, verdict = reconcile_bridged(result)
    assert ok, verdict


def test_the_k_form_reproduction():
    """The bridged game-day's own k-form: the seeded phases
    reproduce — the identical results across the runs."""
    results = [run_bridged_game_day() for _ in range(3)]
    for field in ("adapter_contracts_held", "fidelity_compared",
                  "labels_present", "graduations_cited",
                  "walk_verified", "trail_continuous",
                  "handoff_accepted", "receipt_reuse_cited",
                  "evidence_reuse_cited", "first_real_events"):
        values = {getattr(r, field) for r in results}
        assert len(values) == 1, f"the k-form: {field} differs"


def test_the_battery_green():
    for test in BRANCH:
        test()


def test_the_verdicts_forms():
    ok, verdict = reconcile_bridged(run_bridged_game_day())
    assert "the bridge is proven against the fixtures" in verdict
    assert "the first real events are the production's own" in verdict
