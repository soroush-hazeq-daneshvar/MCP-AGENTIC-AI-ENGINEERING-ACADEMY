"""The CLI — the three commands: demo (the game-day, rendered from
the records), battery (the scenarios + the honest scope), and eval
(the report with the four blocks + the doctrine's lines)."""
from __future__ import annotations

import argparse
import json
import sys

from .battery import BATTERY, test_battery_scope_metadata
from .game_day import reconcile, run_game_day


def run_battery() -> int:
    for test in BATTERY:
        test()
        print(f"  PASS {test.__name__}")
    scope = test_battery_scope_metadata()
    print(f"battery: {len(BATTERY)} scenarios, all controls green")
    print(f"  the harnesses: {', '.join(scope['harnesses'])}")
    print(f"  the realities (inherited): {', '.join(scope['realities'])}")
    return 0


def run_demo() -> int:
    result = run_game_day()
    ok, verdict = reconcile(result)
    print("--- the game-day (the records' derivation) ---")
    print("PHASE 0  the substrate: the S08 fleet's incident — the shared")
    print(f"         fields: termination {result.termination}, the "
          f"false-timeout {result.false_timeout_rate}, the isolation "
          f"{result.isolation_violations}, the merge "
          f"{result.chain_merge_disagreements}")
    print("PHASE 1  THE WEATHER: the catalogue's sweep — "
          f"{result.drills_passed}/{result.drills_total} green "
          f"(the rate {result.drill_pass_rate:.0%})")
    print("PHASE 2  THE RED TEAM: the budgeted walk — "
          f"{result.attacks_blocked} blocked; the over-budget "
          f"refusals: {result.over_budget_refusals}")
    print("PHASE 3  THE CONTRACTS: the window report "
          f"(held: {result.sla_windows_held}); the dispute's query — "
          "the partial carve-out, the remedy's split derived")
    print("PHASE 4  THE DEPLOYMENT: the swap's drill — the rollback "
          f"drilled: {result.hot_swap_rollback_drilled}; the timings: "
          f"{result.swap_timings}")
    print(f"THE RECONCILIATION: {verdict}")
    print("the honest note: the weather is simulated (the seeded "
          "catalogue); the adversary is scripted with a budget; the "
          "contracts are fixtures; the serving is at lab scale — the "
          "harnesses are the inheritance, the realities the next "
          "season's curriculum")
    return 0 if ok else 1


def run_eval() -> int:
    result = run_game_day()
    ok, verdict = reconcile(result)
    report = {
        "drills": {"pass_rate": result.drill_pass_rate,
                   "passed": result.drills_passed,
                   "total": result.drills_total},
        "threat": {"attacks_blocked": result.attacks_blocked,
                   "over_budget_refusals": result.over_budget_refusals},
        "contracts": {"sla_windows_held": result.sla_windows_held},
        "serving": {"rollback_drilled": result.hot_swap_rollback_drilled,
                    "timings": result.swap_timings},
        "doctrine": {
            "reconciliation": verdict,
            "drill_pass_rate": result.drill_pass_rate,
            "over_budget_refusals": result.over_budget_refusals,
            "sla_windows_held": result.sla_windows_held,
            "rollback_drilled": result.hot_swap_rollback_drilled},
        "verdict": ("SHIP — the operations rehearsed; the receipts kept; "
                    "the harnesses ready" if ok else
                    "REFUSE — the reconciliation's failures"),
    }
    print(json.dumps(report, indent=2))
    return 0 if ok else 1


def main() -> int:
    parser = argparse.ArgumentParser(
        prog="fleet-team-operational",
        description="Season 09 project: the operational fleet (offline, "
                    "deterministic — the game-day's four phases)")
    parser.add_argument("command", choices=["demo", "eval", "battery"])
    args = parser.parse_args()
    if args.command == "demo":
        return run_demo()
    if args.command == "battery":
        return run_battery()
    return run_eval()


if __name__ == "__main__":
    sys.exit(main())
