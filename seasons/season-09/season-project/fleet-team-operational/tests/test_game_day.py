"""The composition's suite: the game-day's reconciliation (the two
lists), the battery's green, and the k-form's reproduction."""
from __future__ import annotations

import json

from fleet_team_operational.battery import BATTERY
from fleet_team_operational.game_day import GameDayResult, reconcile, run_game_day


def test_the_game_days_reconciliation():
    """The composed game-day: the shared fields match the S08
    baseline's semantics (the contracts survived the operations);
    the four assignments' fields are green additions."""
    result = run_game_day()
    # THE SHARED FIELDS (the S08 semantics — held)
    assert result.termination == "goal_complete"
    assert result.false_timeout_rate == 0.0
    assert result.isolation_violations == 0
    assert result.chain_merge_disagreements == 0
    assert result.liar_excluded and result.weights_pin_verified
    # THE OPERATIONS' ADDITIONS (the four assignments — green)
    assert result.drill_pass_rate >= 0.8, "the catalogue's green"
    assert result.attacks_blocked == 3, "the red team's scenarios"
    assert result.over_budget_refusals >= 1, "the economics' statement"
    assert result.sla_windows_held, "the contracts' numbers"
    assert result.hot_swap_rollback_drilled, "the deployment's capability"
    ok, verdict = reconcile(result)
    assert ok, verdict


def test_the_k_form_reproduction():
    """The game-day's own k-form: the seeded phases reproduce — the
    identical results across the runs (the reproducible exam)."""
    results = [run_game_day() for _ in range(3)]
    for field in ("drill_pass_rate", "attacks_blocked",
                  "over_budget_refusals", "sla_windows_held",
                  "hot_swap_rollback_drilled"):
        values = {getattr(r, field) for r in results}
        assert len(values) == 1, f"the k-form: {field} differs"
    timings = [json.dumps(r.swap_timings, sort_keys=True) for r in results]
    assert len(set(timings)) == 1, "the k-form: the timings differ"


def test_the_battery_green():
    for test in BATTERY:
        test()


def test_the_reconciliation_verdict_form():
    result = run_game_day()
    ok, verdict = reconcile(result)
    assert "the shared fields match" in verdict
    assert "the harnesses are the inheritance" in verdict
