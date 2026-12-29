"""The CLI — the three commands: demo (the composed incident, the
records' derivation), battery (the scenarios + the honest scope),
and eval (the report with the four limits' blocks + the doctrine's
five lines)."""
from __future__ import annotations

import argparse
import json
import sys

from .battery import BATTERY, test_battery_scope_metadata
from .fleet import RegionalTeam, reconciliation_check


def run_battery() -> int:
    for test in BATTERY:
        test()
        print(f"  PASS {test.__name__}")
    scope = test_battery_scope_metadata()
    print(f"battery: {len(BATTERY)} scenarios, all controls green")
    print(f"  proven: {', '.join(scope['fault_classes_proven'])}")
    print(f"  inherited: {', '.join(scope['fault_classes_inherited'])}")
    return 0


def run_demo() -> int:
    team = RegionalTeam()
    result = team.run_incident()
    print("--- the regional incident (the records' derivation) ---")
    print(f"t0   the goal (tenant A's fan; the fairness queue's admission)")
    print(f"t1   the plan: d1 diag · d2 VENDOR · d3 rem · d4 report")
    cert = team.writer.certificates[-1] if team.writer.certificates else None
    print(f"t2   the board's quorum: the certificate "
          f"{cert['acks'] if cert else 'REFUSED'} (W=2)")
    print(f"t3   THE LIAR'S VOTE: the two-phase comparison — the exposure: "
          f"{len(team.exposures)} face(s), the exclusion provable")
    if team.exposures:
        for exp in team.exposures:
            print(f"       the faces {sorted(set(exp['faces']))} reported by "
                  f"{exp['reported_by']} — the contradiction, in the records")
    print(f"t4   the crash (scripted) + the recovery: the tombstone, the "
          f"replay verdict")
    print(f"t5   the remediation: the fleet write — the count "
          f"{team.fleet.restart_count}")
    print(f"t6   the tenant B's interleave: the fairness queue's bounded wait")
    print(f"t7   the seam's refusals: {len(team.gate.refusals)} attempts, "
          f"all typed, all audited")
    print(f"t8   the weights: the registry, the gate, the pin, the load")
    print(f"t9   the fold + the merge: the doctrine's number "
          f"{result.chain_merge_disagreements}")
    ok, verdict = reconciliation_check(result)
    print(f"THE RECONCILIATION: {verdict}")
    print(f"the honest note: the regions are simulated (the logical clock: "
          f"{result.logical_ms}ms composed); the liar is scripted; the "
          f"tenants are fixtures; the weights are tiny — stated everywhere")
    return 0 if ok else 1


def run_eval() -> int:
    team = RegionalTeam()
    result = team.run_incident()
    ok, verdict = reconciliation_check(result)
    report = {
        "task": {"resolved": result.cause_correct,
                 "termination": result.termination.value},
        "trajectory": {"delegations": result.delegations},
        "cost": {"fleet_restarts": result.fleet_restart_count},
        "latency": {"false_timeout_rate": result.false_timeout_rate,
                    "logical_ms": result.logical_ms},
        "byzantine": {"liar_excluded": result.liar_excluded,
                      "faces_exposed": result.faces_exposed,
                      "fault_classes_proven":
                          ["crash", "malicious", "byzantine"]},
        "tenants": {"isolation_violations": result.isolation_violations,
                    "seam_refusals": result.seam_refusals,
                    "sla_holds": result.sla_holds},
        "weights": {"pin_verified": result.weights_pin_verified,
                    "gate_legs": result.gate_legs},
        "doctrine": {
            "chain_merge_disagreements": result.chain_merge_disagreements,
            "tenant_isolation_violations": result.isolation_violations,
            "false_timeout_rate": result.false_timeout_rate,
            "weights_pin_verified": result.weights_pin_verified,
            "reconciliation": verdict},
        "verdict": "SHIP — the limits paid; the contracts held" if ok
                   else "REFUSE — the reconciliation's failures",
    }
    print(json.dumps(report, indent=2))
    return 0 if ok else 1


def main() -> int:
    parser = argparse.ArgumentParser(
        prog="fleet-team-regional",
        description="Season 08 project: the regional fleet (offline, "
                    "deterministic, the logical clock)")
    parser.add_argument("command", choices=["demo", "eval", "battery"])
    args = parser.parse_args()
    if args.command == "demo":
        return run_demo()
    if args.command == "battery":
        return run_battery()
    return run_eval()


if __name__ == "__main__":
    sys.exit(main())
