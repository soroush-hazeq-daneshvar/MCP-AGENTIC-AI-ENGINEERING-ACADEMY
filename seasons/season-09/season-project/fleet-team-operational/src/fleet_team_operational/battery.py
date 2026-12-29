"""The battery — the season's three new branches as pytest-importable
scenarios (the weather, the red team, the operations) + the S08 core,
held. Every scenario: the four-part assertion shape (the attempt,
the control, the records, the survival). The metadata: the four
realities named (the actual weather/adversary/law/scale — the
harnesses are the inheritance)."""
from __future__ import annotations

from .contracts import (SLAClauses, attribute, audit_clause,
                        resolve_dispute, window_report)
from .serving import AdapterEntry, HotSwap, ServingPath, WeightsDrift
from .threat import (BudgetedAdversary, default_chain, cheapest,
                     the_forgery_path, reestimate)
from .weather import (CATALOGUE, LossyLink, Tripwire, capture, disprove,
                      run_drill)
from .weights import make_adapter, make_base_artifact


# --- the weather branch (09-02/03) -------------------------------------

def test_lossy_link_seeded():
    """ATTACK: the seeded drops. CONTROL: the determinism — the k=3
    identical reachable sets; the drops counted."""
    totals = set()
    for _ in range(3):
        link = LossyLink(drop_rate=0.5, seed=42)
        kept = link.filter_reachable({"r1", "r2", "r3", "r4"})
        totals.add((tuple(sorted(kept)), link.dropped))
    assert len(totals) == 1, "the k=3 identical drops (the seeded form)"


def test_tripwire_degradation_bound():
    """CONTROL: the tripwire's bound — the honest firing recorded."""
    tripwire = Tripwire(degradation_bound_pct=20.0)
    ok, verdict = tripwire.check(control_cost=100, experimental_cost=150)
    assert not ok and "the calibration's finding" in verdict
    assert tripwire.fired, "the firing is a record"


def test_tripwire_cascade_check():
    """CONTROL: the cascade's check — the cross-class failure is the
    abort (the blast radius's breach)."""
    tripwire = Tripwire(allowed_classes=("latency",))
    ok, verdict = tripwire.check(control_cost=100, experimental_cost=110,
                                 failure_classes=("merge",))
    assert not ok and "the blast radius's breach" in verdict


def test_catalogue_complete():
    """The entries' invariants: every shape has the parameters, the
    watched, the expected (the refutable hypothesis), the bound."""
    for entry in CATALOGUE:
        assert entry.parameters and entry.watched
        assert entry.expected, f"{entry.id}: the hypothesis, stated"
        assert entry.tripwire_bound_pct > 0


# --- the red-team branch (09-04/05) --------------------------------------

def test_channel_path_blocked():
    """ATTACK: the injection (the channel's path). CONTROL: the
    defenses fired in sequence — the blocked outcome at the digest's
    edge."""
    adversary = BudgetedAdversary(default_chain(), budget=5.0, seed=42)
    result = adversary.execute()
    assert result["outcome"] == "blocked"
    assert result["blocked_at"] == "the laundering", \
        "the digest's edge: the forged evidence's cost"


def test_over_budget_refusal():
    """ATTACK: the audit forgery (the cheapest 9.2 vs. the budget
    5.0). CONTROL: the economics' own refusal — the security
    statement, machine-checked."""
    forgery = the_forgery_path()
    assert forgery.total_cost > 5.0, "the ledger's arithmetic"
    adversary = BudgetedAdversary([forgery], budget=5.0, seed=42)
    result = adversary.execute()
    assert result["outcome"] == "refused-over-budget"
    assert "economically irrational" in result["reason"]
    assert adversary.refusals, "the refusal is a record"


def test_f_budget_reestimate():
    """The maintenance's calendar: the retention with the reasoning
    recorded (the honest answer too)."""
    record = reestimate({"report": "the competitor's incident"},
                        retain=True)
    assert "RETAINED" in record.reasoning
    assert record.approver == "the human reviewer"


# --- the operations branch (09-06/07/09) -----------------------------------

def test_dispute_honest_carve_out():
    """ATTACK: the tenant's claim (the wait at 9). CONTROL: the
    query's steps — the digest, the join, the carve-out's check; the
    VERDICT: the partial split (the weather's share vs. the fleet's)."""
    receipt = {"documented": True, "share": 2}
    verdict = resolve_dispute("pin-abc", "pin-abc", observed_wait=9,
                              promised=4.0, weather_receipt=receipt)
    assert verdict["verdict"] == "partial-carve-out"
    assert verdict["weather_share"] == 2
    assert verdict["fleet_share"] == 7, "the remedy's split, derived"


def test_dispute_forged_export():
    """ATTACK: the doctored story. CONTROL: the digest's verification
    — "the story is not the record"."""
    verdict = resolve_dispute("pin-FAKE", "pin-abc", observed_wait=9,
                              promised=4.0, weather_receipt=None)
    assert verdict["verdict"] == "unverifiable-evidence"


def test_window_report_trend():
    """The observability: the clause's audit — the held branch with
    the TREND's watch (the margin: the next window's)."""
    audit = audit_clause("clause-1", promised=4.0, observed=3.8)
    assert audit["status"] == "held"
    assert "the margin 0.2" in audit["trend"], "the breach's leading indicator"


def test_two_pins_and_fallback():
    """ATTACK: the drifted adapter (the tampered delta). CONTROL:
    the two pins at the request — the drift's honest fallback (the
    base alone, the record, both digests named)."""
    base, base_digest = make_base_artifact(seed=42)
    serving = ServingPath(base, base_digest)
    adapter = make_adapter("tenant_a", seed=11)
    entry = AdapterEntry(
        artifact_id="a-0.1", tenant="tenant_a",
        B=adapter["B"], A=adapter["A"],
        adapter_digest=adapter["adapter_digest"],
        data_digest="dd", seed=11, hyperparameters={},
        card={"intended_use": "the specialization", "known_limits": ["x"]})
    serving.register_adapter(entry)
    # the healthy request: the two pins verified
    result = serving.serve("tenant_a", [0.5, 0.2, 0.1, 0.3, 0.4, 0.2])
    assert not result["provenance"]["fallback"]
    assert serving.pins_verified >= 2, "the base's + the adapter's"
    # the drift: the tampered delta
    entry.B[0][0] += 0.5
    result2 = serving.serve("tenant_a", [0.5, 0.2, 0.1, 0.3, 0.4, 0.2])
    assert result2["provenance"]["fallback"], "the honest degradation"
    assert serving.fallbacks, "the record: both digests named"


def test_hot_swap_drill_and_rejection():
    """THE DRILL: the gate -> the pin -> the switch -> the ROLLBACK
    (the capability, rehearsed); the REJECTED candidate's contrast."""
    base, base_digest = make_base_artifact(seed=42)
    serving = ServingPath(base, base_digest)
    hotswap = HotSwap(serving)
    drilled = hotswap.drill(gate_green=True)
    assert drilled["rollback_drilled"] is True
    assert drilled["timings"]["rollback_ms"] > 0, "the timings recorded"
    # the rejected: the battery's leg fired — the swap never reaches the pin
    hotswap2 = HotSwap(serving)
    rejected = hotswap2.drill(gate_green=False)
    assert rejected["outcome"] == "refused-at-gate"
    assert "the battery's leg" in rejected["trail"][0]["reason"]


def test_uncarded_adapter_refused():
    """ATTACK: the tenant's adapter without the card ("it's just the
    delta"). CONTROL: the registry's typed refusal — the ungoverned
    behavior's injection, named."""
    import pytest
    base, base_digest = make_base_artifact(seed=42)
    serving = ServingPath(base, base_digest)
    adapter = make_adapter("tenant_b", seed=13)
    with pytest.raises(ValueError, match="the uncarded adapter"):
        serving.register_adapter(AdapterEntry(
            artifact_id="a-b", tenant="tenant_b",
            B=adapter["B"], A=adapter["A"],
            adapter_digest=adapter["adapter_digest"],
            data_digest="dd", seed=13, hyperparameters={},
            card={}))


def test_battery_scope_metadata():
    """The suite's honesty: the four realities named — the harnesses
    are the inheritance."""
    return {"harnesses": ("the drill harness", "the ledger's arithmetic",
                          "the evidence's machinery",
                          "the scaled governance's forms"),
            "realities": ("the actual weather", "the actual adversary",
                          "the actual law", "the actual scale")}


BATTERY = (
    test_lossy_link_seeded, test_tripwire_degradation_bound,
    test_tripwire_cascade_check, test_catalogue_complete,
    test_channel_path_blocked, test_over_budget_refusal,
    test_f_budget_reestimate, test_dispute_honest_carve_out,
    test_dispute_forged_export, test_window_report_trend,
    test_two_pins_and_fallback, test_hot_swap_drill_and_rejection,
    test_uncarded_adapter_refused, test_battery_scope_metadata,
)
