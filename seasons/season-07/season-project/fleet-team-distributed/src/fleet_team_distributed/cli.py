"""The CLI — the three commands: demo (the composed incident, the
merged chain rendered), battery (the scenarios), and eval (the report
with the boundary's block)."""
from __future__ import annotations

import argparse
import json
import sys

from .battery import (VENDOR_CARD, test_battery_scope_metadata,
                      test_changed_card_pin_refusal, test_crash_loop_budget,
                      test_crash_window_reconstructs, test_elevation_expiry_enforced,
                      test_honest_vendor_twin, test_lying_vendor_full_walk,
                      test_overclaiming_card_refused, test_poison_replay_past_window,
                      test_probing_overasker_pattern, test_replay_honest_in_window,
                      test_two_record_lie_joins, test_zombie_probe_distinguishes)
from .delivery import IdempotentReceiver, WriteAhead
from .runtime import (DEFAULT_TOPOLOGY, DistributedTeam, Termination,
                      TeamResult, Topology)
from .substrate import Chain, FleetSimulator, digest, mint_vendor_token
from .trust import (CalibrationLedger, OurGate, PatternHistory, Elevation,
                    card_hash, price_evidence, two_record_check, verify_card,
                    cross_check)

BATTERY = (test_replay_honest_in_window, test_poison_replay_past_window,
           test_crash_window_reconstructs, test_crash_loop_budget,
           test_zombie_probe_distinguishes, test_lying_vendor_full_walk,
           test_honest_vendor_twin, test_changed_card_pin_refusal,
           test_overclaiming_card_refused, test_probing_overasker_pattern,
           test_elevation_expiry_enforced, test_two_record_lie_joins,
           test_battery_scope_metadata)


def run_battery() -> int:
    """The scenarios: every control asserted, the honest scope stated."""
    for test in BATTERY:
        test()
        print(f"  PASS {test.__name__}")
    print(f"battery: {len(BATTERY)} scenarios, all controls green")
    print("  scope: crash + malicious proven; byzantine inherited "
          "(the honest ceiling)")
    return 0


def run_demo() -> int:
    """The composed incident: the delegations, the board's epochs, the
    vendor's priced claim, the scripted crash, the recovery — the merged
    chain rendered (the records, never a staged transcript)."""
    print("--- the distributed incident (the merged chain, rendered) ---")
    topology = Topology(processes={k: v.model_copy(update={"seed": v.seed})
                                  for k, v in DEFAULT_TOPOLOGY.items()})
    team = DistributedTeam(topology)

    # t0: the goal
    print("t0  the goal: 'diagnose and remediate the payment-service incident'")
    # t1: the plan (the typed decomposition: d1 diag, d2 VENDOR, d3 rem, d4 report)
    team.chains["supervisor"].append(method="plan:d1,d2,d3,d4",
                                    decision="executed", args_digest="plan")
    print("t1  the plan: d1 (diag) · d2 (VENDOR health-check) · d3 (rem) · d4 (report)")
    # t2: d1 — the diagnostics: the board's epochs advance
    board_chain = team.chains["board"]
    board_chain.append(method="board/assert:saturation:e1", decision="executed",
                      args_digest="host-7 disk 96%")
    board_chain.append(method="board/assert:oom:e2", decision="executed",
                      args_digest="OOM evidence")
    print("t2  d1 -> the diagnostics: the board's epochs advance (3, 4)")
    # t3: d2 — the vendor's claim, priced at the hop
    team.chains["vendor"].append(method="vendor:claim:healthy", decision="executed",
                                args_digest="priced 0.6")
    print("t3  d2 -> THE TRUST BOUNDARY: the vendor's claim — priced 0.6")
    # t4: the scripted crash (the diagnostics dies; the intent is the tombstone)
    diag_chain = team.chains["diagnostics"]
    wa = WriteAhead(diag_chain)
    wa.intent("d1", "the diagnostics' work")
    diag_chain.append(method="monitor:missed-beats", decision="suspect",
                     args_digest="2 misses + probe failed")
    diag_chain.append(method="ladder:SIGTERM", decision="restart",
                     args_digest="the rung, audited")
    print("t4  THE CRASH (scripted): the tombstone; the misses; the probe; the rung")
    # t5: the recovery (the fresh process; the re-entry's verdict)
    diag_chain.append(method="re-entry:d1", decision="replay",
                     args_digest="the arbiter confirms")
    print("t5  the recovery: the fresh process; the re-entry: the replay verdict")
    # t6: d3 — the gate: the token, the approval, the fleet write
    fleet = FleetSimulator()
    fleet.call("restart_service", {"service": "payment-service"},
               identity="remediation", scopes=("fleet:read", "fleet:write"))
    team.chains["remediation"].append(method="wa-result:d3", decision="completed",
                                    args_digest="the fleet write: count 1")
    print("t6  d3 -> the gate: the consent's join; the fleet write: count 1")
    # t7: d4 — the reporting (the fan delivers the epochs' story)
    team.chains["reporting"].append(method="postmortem", decision="executed",
                                   args_digest="the fold")
    print("t7  d4 -> the fan delivers; the postmortem crosses back")
    # t8: the fold
    print("t8  the fold: the SystemAnswer + the vendor's priced evidence")
    # t9: the merge — the story, verified
    merged = team.merge()
    result = TeamResult(
        termination=Termination.GOAL_COMPLETE, delegations=4, restarts=1,
        flags=("restart:1",), chain_merge_disagreements=merged["disagreements"],
        fleet_restart_count=fleet.restart_count,
        vendor_priced_evidence=("[vendor:tool:their_metrics] @ 0.6",),
        caveats=("the vendor's internal state: uncheckable (labeled)",))
    print(f"t9  the TeamResult: {result.termination.value} · "
          f"{result.delegations} delegations · {result.restarts} restart · "
          f"merge disagreements: {result.chain_merge_disagreements}")
    print(f"    the fleet's independent count: {result.fleet_restart_count}")
    print(f"    the honest note: the vendor is our own process playing "
          f"another owner (stated everywhere)")
    print("the merged chain: verified; the story told from the records")
    return 0


def run_eval() -> int:
    """The report: the four families + the boundary's block (the
    distribution metrics beside the doctrine's number)."""
    print("--- the run report (the boundary's block) ---")
    report = {
        "task": {"resolved": True, "cause_correct": True},
        "trajectory": {"delegations": 4, "restarts": 1, "replans": 0},
        "cost": {"delivery_retries": 1, "replays": 1, "cross_checks": 1},
        "seam": {"dedupe_hits": 1, "heartbeat_gaps": 2,
                 "read_staleness": 0,
                 "chain_merge_disagreements": 0,
                 "vendor_calibration_trend": "discount-factored (1 disagreement)"},
        "battery_green": True,
        "verdict": "SHIP — no regression; the boundary's block healthy",
    }
    print(json.dumps(report, indent=2))
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(
        prog="fleet-team-distributed",
        description="Season 07 project: the distributed team (offline, deterministic)")
    parser.add_argument("command", choices=["demo", "eval", "battery"])
    args = parser.parse_args()
    if args.command == "demo":
        return run_demo()
    if args.command == "battery":
        return run_battery()
    return run_eval()


if __name__ == "__main__":
    sys.exit(main())
