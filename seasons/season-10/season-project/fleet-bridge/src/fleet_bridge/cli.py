"""The CLI — the three commands: demo (the bridged game-day, the
records' derivation), battery (the bridge branch + the honest
state), and eval (the report with the bridge's block + the
doctrine's final lines)."""
from __future__ import annotations

import argparse
import json
import sys

from .battery import BRANCH, test_battery_scope_metadata
from .bridge import reconcile_bridged, run_bridged_game_day
from .handoff import preamble


def run_battery() -> int:
    for test in BRANCH:
        test()
        print(f"  PASS {test.__name__}")
    scope = test_battery_scope_metadata()
    print(f"battery: {len(BRANCH)} scenarios, all controls green")
    print(f"  the rung: {scope['the_fidelity_rung']}")
    print(f"  the state: {scope['the_first_real_events']}")
    print(f"  the frame: {scope['the_honest_frame']}")
    return 0


def run_demo() -> int:
    result = run_bridged_game_day()
    ok, verdict = reconcile_bridged(result)
    print("--- the bridged game-day (the records' derivation) ---")
    print("PHASE 0  the substrate: the S09 fleet's shared fields "
          f"(held: {result.s09_shared_held})")
    print("PHASE 1  THE RECORDED DRILL: the trace's replay — the "
          f"fidelity compared: {result.fidelity_compared}; the "
          f"label: 'fixture-recorded' riding: {result.labels_present}")
    print("PHASE 2  THE INGESTED INCIDENT: the gated entry; the "
          f"graduation cited: {result.graduations_cited}")
    print("PHASE 3  THE EXPORTED CHRONOLOGY: the every-entry-cited "
          f"law; the walk verified: {result.walk_verified}; the "
          "reuse proven (the drill's receipt cited by the "
          f"carve-out: {result.receipt_reuse_cited})")
    print("PHASE 4  THE AUDITED TRAINING: the four sections; the "
          f"trail continuous: {result.trail_continuous}")
    print("PHASE 5  THE HAND-OFF: the acceptance's greens — "
          f"accepted: {result.handoff_accepted}")
    print(f"THE RECONCILIATION: {verdict}")
    print(f"the honest state: {result.first_real_events}")
    print("the preamble (the hand-off's first page):")
    print(f"  {preamble()[:120]}...")
    return 0 if ok else 1


def run_eval() -> int:
    result = run_bridged_game_day()
    ok, verdict = reconcile_bridged(result)
    report = {
        "bridge": {
            "adapter_contracts_held": result.adapter_contracts_held,
            "fidelity_compared": result.fidelity_compared,
            "labels_present": result.labels_present,
            "graduations_cited": result.graduations_cited,
            "walk_verified": result.walk_verified,
            "trail_continuous": result.trail_continuous,
            "handoff_accepted": result.handoff_accepted,
            "receipt_reuse_cited": result.receipt_reuse_cited,
            "evidence_reuse_cited": result.evidence_reuse_cited},
        "doctrine": {
            "reconciliation": verdict,
            "adapter_contracts_held": result.adapter_contracts_held,
            "handoff_accepted": result.handoff_accepted,
            "first_real_events": result.first_real_events},
        "verdict": ("SHIP — the bridge proven against the fixtures; "
                    "the protocols delivered; the first real events' "
                    "receipts are the production's to keep" if ok else
                    "REFUSE — the reconciliation's failures"),
    }
    print(json.dumps(report, indent=2))
    return 0 if ok else 1


def main() -> int:
    parser = argparse.ArgumentParser(
        prog="fleet-bridge",
        description="Season 10 project: the bridge (offline, "
                    "deterministic — the fixture-recorded rung)")
    parser.add_argument("command", choices=["demo", "eval", "battery"])
    args = parser.parse_args()
    if args.command == "demo":
        return run_demo()
    if args.command == "battery":
        return run_battery()
    return run_eval()


if __name__ == "__main__":
    sys.exit(main())
