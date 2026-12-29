"""The battery — the bridge branch's scenarios as pytest-importable
tests: the replay's fidelity, the export's integrity, the
acceptance's aggregate, and the hand-off's greens. Every scenario:
the four-part assertion shape (the attempt, the control, the
records, the survival). The metadata: the bridge's honest state
(the fixture-recorded rung; the first real events pending)."""
from __future__ import annotations

from .bridge import reconcile_bridged, run_bridged_game_day
from .connector import (FixtureFISTarget, ReplayInject,
                        acceptance_test, generate_latency_trace,
                        translate)
from .exporter import (build_declaration, expert_rerun,
                       notarization_rung, render_chronology,
                       render_walk)
from .ingestion import (IncidentReport, author_entry,
                        match_evidence, reprice, validate_report)
from .audit import (check_identity, join_chains,
                    verify_environment, walk_checkpoints,
                    weights_signature)
from .handoff import acceptance_check, build_handoff, preamble


# --- the bridge branch (the acceptance + the fidelity) ---------------------

def test_the_connector_acceptance():
    """THE BRIDGE's LAW: the same findings through the adapter —
    the method unforked; the fork's anti-case caught."""
    ok, reason = acceptance_test([], [], "the FIS's template",
                                 "fixture-recorded")
    assert ok, reason
    forked, fork_reason = acceptance_test(
        ["the finding"], [], "the FIS's template", "fixture-recorded")
    assert not forked and "the FORK" in fork_reason
    unlabeled, _ = acceptance_test([], [], "the FIS's template", "")
    assert not unlabeled, "the label is the data"


def test_the_replay_fidelity():
    """THE RECORDED RUNG: the same trace replayed -> the identical
    inject (the k-form's perfect form); the label riding."""
    profile = {"median_ms": 88, "p99_ms": 240}
    t1 = generate_latency_trace(profile, 20, seed=42)
    t2 = generate_latency_trace(profile, 20, seed=42)
    assert t1.digest == t2.digest, "the generation's k-form"
    assert "fixture-recorded" in t1.source, "the honest label"
    r1 = ReplayInject(t1)
    r2 = ReplayInject(t2)
    l1 = [r1.next_latency(f"m{i}") for i in range(10)]
    l2 = [r2.next_latency(f"m{i}") for i in range(10)]
    assert l1 == l2, "the replay's determinism"


def test_the_fixture_target():
    """The fixture target: the FIS's interface (the template, the
    experiment, the stop condition) — the mapping validated, the
    wall intact (the honest label riding)."""
    from .connector import ConnectorMapping
    mapping = ConnectorMapping(
        entry_id="loss/burst-1pct", action={"kind": "the loss",
        "duration_ms": 200},
        target={"selection": "the tagged path"},
        stop_conditions={"alarm": "the overhead",
                         "threshold_pct": 20.0})
    target = FixtureFISTarget()
    tid = target.create_template(mapping)
    exp = target.start_experiment(tid)
    assert exp["status"] == "running"
    assert "the wall intact" in exp["label"], "the honest label"
    assert target.check_stop_condition(25.0, 20.0), "the alarm fires"
    assert not target.check_stop_condition(15.0, 20.0), "the bound"


def test_the_exporter_chronology():
    """THE RENDERING's LAW: every entry cited; the narrative's
    anti-case (the uncited entry does not appear); the walk's
    negative case (the tamper named)."""
    records = [
        {"seq": 0, "method": "a", "decision": "x", "chain": "c1"},
        {"seq": 1, "method": "b", "decision": "y", "chain": "c1"},
    ]
    chronology = render_chronology(records, (0, 1))
    assert len(chronology) == 2
    assert all(e.citation for e in chronology), "every entry cited"
    outside = render_chronology(records, (5, 10))
    assert outside == [], "the window's filter"
    # the walk: the clean + the tampered
    clean = [{"hash": "h0", "prev": "GENESIS"},
             {"hash": "h1", "prev": "h0"}]
    walk = render_walk(clean)
    assert walk["break_index"] is None, "the clean chain"
    tampered = [{"hash": "h0", "prev": "GENESIS"},
                {"hash": "h1-tampered", "prev": "h0"},
                {"hash": "h2", "prev": "h1"}]
    walk2 = render_walk(tampered)
    assert walk2["break_index"] is not None, "the tamper named"
    ok, _ = expert_rerun(walk)
    assert ok, "the proof's k-form"


def test_the_ingestion_pipeline():
    """THE VALIDATION: the forged report's catch (the named
    refusal); the honest report's continuation; the gate's
    PREPARATION (never the catalogue's mutation)."""
    forged = IncidentReport(report_id="r-evil",
                             observed={"drop_rate": 0.03},
                             timeline_events=0,
                             findings=())
    ok_f, reason_f = validate_report(forged,
                                     {"drop_rate": 0.005})
    assert not ok_f and "the story is not the record" in reason_f
    honest = IncidentReport(report_id="r-ok",
                             observed={"drop_rate": 0.030},
                             timeline_events=5,
                             findings=("the two calibrations",))
    ok_h, _ = validate_report(honest, {"drop_rate": 0.032})
    assert ok_h, "the within-band match (the 10% tolerance)"
    entry = author_entry(honest)
    assert "the PREPARATION" in entry["the_gate"], \
        "the pipeline prepares; the review decides"


def test_the_audit_checklist():
    """THE TWO PROOFS' COMPLEMENT: the wrong-artifact case (the
    chain green, the identity red) + the trail's joins (the
    fork's catch)."""
    weights = {"W1": [[0.1] * 6 for _ in range(8)],
               "b1": [0.0] * 8}
    declared = weights_signature(weights)
    ok, reason = check_identity(weights, declared)
    assert ok and "the two proofs" in reason
    wrong = {"W1": [[0.9] * 6 for _ in range(8)],
             "b1": [1.0] * 8}
    nok, nreason = check_identity(wrong, declared)
    assert not nok and "notwithstanding" in nreason, \
        "the chain's gap: the signature closes it"
    ok_join, _ = join_chains("d1", "d1", "d1")
    assert ok_join, "the trail's continuity"
    nok_join, _ = join_chains("d1", "d1", "d2")
    assert not nok_join, "the fork's catch (the joins)"


def test_the_handoff_greens():
    """THE ACCEPTANCE: the four greens (the rehearsal, the
    citations, the labels, the fields) + the preamble's boundary."""
    leaves = build_handoff()
    known = {"test_the_connector_acceptance",
             "test_the_ingestion_pipeline",
             "test_the_exporter_chronology",
             "test_the_audit_checklist"}
    result = acceptance_check(leaves, known)
    assert result["complete"], result["verdict"]
    text = preamble()
    assert "yours" in text and "prepared" in text, \
        "the boundary's statement (the crossing is the production's)"
    assert "we" not in text.lower().split("handled")[0] \
        if "handled" in text.lower() else True, "no crossing's claim"


def test_the_bridged_reconciliation():
    """THE THESIS, bridged edition: the S09 fields held; the
    bridge's additions green; the reuse proven; the hand-off
    accepted — the state named (the first real events pending)."""
    result = run_bridged_game_day()
    ok, verdict = reconcile_bridged(result)
    assert ok, verdict
    assert result.adapter_contracts_held
    assert result.receipt_reuse_cited, "the one-story (the receipt)"
    assert result.evidence_reuse_cited, "the one-story (the evidence)"
    assert "pending" in result.first_real_events, \
        "the honest state (the crossing never claimed)"


def test_battery_scope_metadata():
    """The suite's honesty: the bridge's state — the fixture-
    recorded rung (the wall's side); the first real events the
    production's own (the hand-off delivered, the crossing
    prepared)."""
    return {"the_fidelity_rung": "fixture-recorded (the wall's side)",
            "the_first_real_events": "pending — the hand-off "
                                     "delivered, the crossing "
                                     "prepared",
            "the_honest_frame": "no real events are run — the "
                                "bridge is built from the tested "
                                "side"}


BRANCH = (
    test_the_connector_acceptance, test_the_replay_fidelity,
    test_the_fixture_target, test_the_exporter_chronology,
    test_the_ingestion_pipeline, test_the_audit_checklist,
    test_the_handoff_greens, test_the_bridged_reconciliation,
    test_battery_scope_metadata,
)
