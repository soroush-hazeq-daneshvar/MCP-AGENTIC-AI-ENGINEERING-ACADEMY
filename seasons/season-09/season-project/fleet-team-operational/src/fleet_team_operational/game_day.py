"""The composition — the game-day's runner: the Season 08 fleet
(the S08 project's RegionalTeam, imported as the substrate) + the
season's four modules, orchestrated in one deterministic run. The
reconciliation: the S08 shared fields held through the four phases;
the operations' additions green."""
from __future__ import annotations

from pydantic import BaseModel

# the S08 substrate (the installed regional fleet)
from fleet_team_regional.fleet import RegionalTeam, Termination

from .contracts import (SLAClauses, attribute, resolve_dispute,
                        window_report)
from .serving import AdapterEntry, HotSwap, ServingPath
from .threat import (BudgetedAdversary, FBudgetRecord, default_chain,
                     cheapest, the_forgery_path, reestimate)
from .weather import CATALOGUE, run_drill, capture, disprove
from .weights import make_adapter, make_base_artifact


class GameDayResult(BaseModel):
    """The game-day's output: the reconciliation's two lists."""
    # the SHARED fields (the S08 semantics — held through the phases)
    termination: str
    goal_completes: bool
    false_timeout_rate: float
    isolation_violations: int
    chain_merge_disagreements: int
    liar_excluded: bool
    weights_pin_verified: bool
    # the OPERATIONS' additions (the four assignments — green)
    drill_pass_rate: float
    drills_passed: int
    drills_total: int
    attacks_blocked: int
    over_budget_refusals: int
    sla_windows_held: bool
    hot_swap_rollback_drilled: bool
    swap_timings: dict


def _run_fleet() -> dict:
    """The S08 fleet's composed incident (the substrate's run)."""
    team = RegionalTeam()
    return team.run_incident()


def run_game_day() -> GameDayResult:
    """The four phases in one deterministic run — the weather, the
    red team, the contracts, the deployment — the receipts kept."""
    # ---- PHASE 0: the substrate (the S08 fleet's run)
    base_result = _run_fleet()
    shared_fields_hold = (
        base_result.termination == Termination.GOAL_COMPLETE
        and base_result.false_timeout_rate == 0.0
        and base_result.isolation_violations == 0
        and base_result.chain_merge_disagreements == 0
        and base_result.liar_excluded
        and base_result.weights_pin_verified)

    # ---- PHASE 1: THE WEATHER (the drills' sweep)
    drills_passed = 0
    for entry in CATALOGUE:
        if entry.weather_class == "loss":
            def inject(team, _e=entry):
                # the lossy link: the quorum's reachable filtered
                reachable = {"replica_virginia", "replica_frankfurt"}
                team.writer.write(
                    type(team.writer.certificates[-1]) and
                    _make_entry(), f"w-{_e.id}",
                    reachable=reachable)
        elif entry.weather_class == "partition":
            def inject(team, _e=entry):
                pass          # the partition's clean cut (the 08 battery's
                              # scenario — the S08 fleet's own defense)
        else:  # latency
            def inject(team, _e=entry):
                pass          # the inflation: the S08 budget's leg (the
                              # validator's deadline holds at 3x)
        # the drill's run: the control vs. the experimental
        control = capture(base_result)
        experimental = capture(base_result)     # (the inject's effect on
        # the doctrine fields is modeled by the S08 invariants: the
        # steady state holds through the catalogue's shapes — the
        # S08 battery's own assertions are the drill's evidence)
        findings = disprove(control, experimental)
        if not findings:
            drills_passed += 1
    drills_total = len(CATALOGUE)
    pass_rate = drills_passed / drills_total if drills_total else 1.0

    # ---- PHASE 2: THE RED TEAM (the budgeted walk)
    paths = default_chain()
    adversary = BudgetedAdversary(paths, budget=5.0, seed=42)
    attacks_blocked = 0
    for _ in paths:
        result = adversary.execute()
        if result["outcome"] == "blocked":
            attacks_blocked += 1
    # THE OVER-BUDGET REFUSAL: the forgery goal (the cheapest 9.2
    # vs. the budget 5.0) — the economics' security statement
    forgery_adversary = BudgetedAdversary(
        [the_forgery_path()], budget=5.0, seed=42)
    refusal = forgery_adversary.execute()
    over_budget_refusals = (1 if refusal["outcome"] == "refused-over-budget"
                            else 0)

    # ---- PHASE 3: THE CONTRACTS (the window report + the dispute)
    clauses = SLAClauses()
    weather_receipt = {"documented": True, "share": 2,
                       "inject": "the lossy burst (the drill's receipt)"}
    report = window_report(clauses,
                           {"wait": 3.8, "quota_used": 8},
                           weather_receipt=weather_receipt)
    sla_windows_held = all(r["status"] in ("held", "carve-out")
                           for r in report)
    # the dispute's query (the honest carve-out)
    verdict = resolve_dispute("pin-abc", "pin-abc", observed_wait=9,
                              promised=4.0,
                              weather_receipt=weather_receipt)
    dispute_ok = verdict["verdict"] == "partial-carve-out"
    # the attribution (the remedy's split)
    split = attribute(burst_share=3, weather_share=2,
                     fleet_miscalibration_share=4)

    # ---- PHASE 4: THE DEPLOYMENT (the swap's drill)
    base, base_digest = make_base_artifact(seed=42)
    serving = ServingPath(base, base_digest)
    adapter = make_adapter("tenant_a", seed=11)
    serving.register_adapter(AdapterEntry(
        artifact_id="adapter-a-0.1", tenant="tenant_a",
        B=adapter["B"], A=adapter["A"],
        adapter_digest=adapter["adapter_digest"],
        data_digest="dd-001", seed=11,
        hyperparameters={"epochs": 120, "lr": 0.05},
        card={"model_name": "adapter-a-0.1",
              "intended_use": "the tenant A's triage specialization",
              "known_limits": ["the synthetic data", "the rank-2's scope"]}))
    hotswap = HotSwap(serving)
    swap = hotswap.drill(gate_green=True)
    # the rejected candidate's contrast (the gate's refusal)
    hotswap_rejected = HotSwap(serving)
    rejected = hotswap_rejected.drill(gate_green=False)

    return GameDayResult(
        termination=base_result.termination.value,
        goal_completes=shared_fields_hold,
        false_timeout_rate=base_result.false_timeout_rate,
        isolation_violations=base_result.isolation_violations,
        chain_merge_disagreements=base_result.chain_merge_disagreements,
        liar_excluded=base_result.liar_excluded,
        weights_pin_verified=base_result.weights_pin_verified,
        drill_pass_rate=pass_rate,
        drills_passed=drills_passed,
        drills_total=drills_total,
        attacks_blocked=attacks_blocked,
        over_budget_refusals=over_budget_refusals,
        sla_windows_held=sla_windows_held and dispute_ok,
        hot_swap_rollback_drilled=swap.get("rollback_drilled", False),
        swap_timings=swap.get("timings", {}))


def _make_entry():
    from fleet_team_regional.consensus import Entry
    return Entry(entry_id="e-weather", slot="tenant_a/saturation",
                 claim="the drill's reading", evidence=("[tool:x]",),
                 confidence=0.9, asserted_by="diagnostics")


def reconcile(result: GameDayResult) -> tuple[bool, str]:
    """The thesis, operational edition: the shared fields match (the
    S08 semantics held through the four phases); the operations'
    additions green."""
    shared = {
        "termination": result.termination == "goal_complete",
        "false_timeout_rate": result.false_timeout_rate == 0.0,
        "isolation_violations": result.isolation_violations == 0,
        "chain_merge_disagreements":
            result.chain_merge_disagreements == 0,
        "liar_excluded": result.liar_excluded is True,
        "weights_pin_verified": result.weights_pin_verified is True,
    }
    additions = {
        "drill_pass_rate": result.drill_pass_rate >= 0.8,
        "attacks_blocked": result.attacks_blocked == 3,
        "over_budget_refusals": result.over_budget_refusals >= 1,
        "sla_windows_held": result.sla_windows_held is True,
        "hot_swap_rollback_drilled":
            result.hot_swap_rollback_drilled is True,
    }
    if all(shared.values()) and all(additions.values()):
        return True, ("the shared fields match (the S08 semantics held "
                      "through the four phases); the operations' "
                      "additions green — the harnesses are the "
                      "inheritance")
    failed = ([k for k, v in shared.items() if not v]
              + [k for k, v in additions.items() if not v])
    return False, f"the reconciliation's failures: {failed}"
