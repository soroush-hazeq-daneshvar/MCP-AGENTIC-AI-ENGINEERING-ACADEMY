"""The drill harness — 09-02/03's builds: the seeded weather's
wrappers (the test-only module), the steady state's capture, the
disproof's comparison, the tripwires, the receipt, and the
catalogue's complete entries. The chaos method (the fetched
principles) mechanized: the steady state, the hypothesis, the
inject, the disproof — the confidence earned by the failure to
break."""
from __future__ import annotations

import random
from typing import Any, Callable

from pydantic import BaseModel


class SteadyState(BaseModel):
    """The measurable output at rest (the method's step 1): the
    doctrine's numbers — the strict contract fields and the
    toleranced latency fields."""
    goal_completes: bool = True
    isolation_violations: int = 0
    chain_merge_disagreements: int = 0
    false_timeout_rate: float = 0.0
    logical_ms: int = 0


def capture(result) -> SteadyState:
    """The control's capture: the run's summary (never the assumed
    baseline)."""
    return SteadyState(
        goal_completes=result.termination.value == "goal_complete",
        isolation_violations=result.isolation_violations,
        chain_merge_disagreements=result.chain_merge_disagreements,
        false_timeout_rate=result.false_timeout_rate,
        logical_ms=result.logical_ms)


def disprove(control: SteadyState, experimental: SteadyState) -> list[str]:
    """The method's step 4: the divergence is the finding; the empty
    list is the confidence earned."""
    findings = []
    for field in control.model_fields:
        if getattr(control, field) != getattr(experimental, field):
            findings.append(f"{field}: {getattr(control, field)} -> "
                            f"{getattr(experimental, field)}")
    return findings


class LossyLink:
    """The seeded drops: the wrapper over the quorum's reachable
    set (the test-only module — the fleet never imports this)."""
    def __init__(self, drop_rate: float, seed: int = 42):
        self._rng = random.Random(seed)
        self._rate = drop_rate
        self.dropped = 0

    def filter_reachable(self, replicas: set[str]) -> set[str]:
        """The seeded per-write drop: the replica vanishes from the
        reachable set when the draw fires."""
        kept = set(replicas)
        for name in replicas:
            if self._rng.random() < self._rate:
                kept.discard(name)
                self.dropped += 1
        return kept


class Tripwire:
    """The blast radius's ethics: the degradation's bound and the
    cascade's check — the firing is the finding, recorded."""
    def __init__(self, *, degradation_bound_pct: float = 20.0,
                 allowed_classes: tuple[str, ...] = ("latency",)):
        self._bound = degradation_bound_pct
        self._allowed = allowed_classes
        self.fired: list[str] = []

    def check(self, control_cost: int, experimental_cost: int,
              failure_classes: tuple[str, ...] = ()) -> tuple[bool, str]:
        overhead = experimental_cost - control_cost
        if control_cost and overhead > control_cost * (self._bound / 100):
            self.fired.append("degradation beyond the declared bound")
            return False, (f"the abort: the overhead {overhead} exceeds "
                          f"the declared bound ({self._bound}% of "
                          f"{control_cost}) — the calibration's finding")
        cross = [c for c in failure_classes if c not in self._allowed]
        if cross:
            self.fired.append(f"the cross-class cascade: {cross}")
            return False, ("the abort: the inject created failures "
                           f"outside its class ({cross}) — the blast "
                           "radius's breach")
        return True, "within the bounds"


class CatalogueEntry(BaseModel):
    """A drill's complete specification: the four-step contract per
    shape — the parameters, the watched, the tolerance, the bound,
    and the EXPECTED finding (the hypothesis, stated BEFORE)."""
    id: str
    weather_class: str          # loss | partition | latency | clock
    parameters: dict
    target: str
    watched: tuple[str, ...]
    tolerance: dict = {}
    tripwire_bound_pct: float = 20.0
    expected: str               # the refutable hypothesis
    schedule: str = "sweep"     # fast | sweep


FAST_SET = ("loss/burst-1pct", "partition/clean", "latency/slow-disk-3x")

CATALOGUE = [
    CatalogueEntry(
        id="loss/burst-1pct", weather_class="loss",
        parameters={"drop_rate": 0.01, "seed": 42},
        target="the delivery's layers (the dedupe, the ladder)",
        watched=("goal_completes", "false_timeout_rate"),
        expected="PASS: the receipt within the headroom; the finding's "
                 "form: the dedupe's TTL vs. the burst's rate",
        schedule="fast"),
    CatalogueEntry(
        id="partition/clean", weather_class="partition",
        parameters={"minority": ("replica_frankfurt",)},
        target="the quorum's minority (the typed refusal)",
        watched=("goal_completes", "chain_merge_disagreements"),
        expected="PASS: the minority refuses, typed; the lineage 1",
        schedule="fast"),
    CatalogueEntry(
        id="partition/flap-3x", weather_class="partition",
        parameters={"minority": ("replica_singapore",), "flaps": 3},
        target="the anti-entropy's idempotence (the catch-up thrice)",
        watched=("goal_completes", "chain_merge_disagreements"),
        expected="PASS if the catch-up is idempotent; the finding's "
                 "form: the doubled position (the write-ID map's gap)",
        schedule="sweep"),
    CatalogueEntry(
        id="partition/island-3body", weather_class="partition",
        parameters={"island": ("replica_singapore",)},
        target="the quorum's edge (the three-body arithmetic)",
        watched=("goal_completes",),
        expected="the DECLARED degraded pass: the island's writes refuse "
                 "(typed), the reads serve (bounded), the heal longest",
        schedule="sweep"),
    CatalogueEntry(
        id="latency/slow-disk-3x", weather_class="latency",
        parameters={"inflation": 3.0},
        target="the budget's allowance (the bands' calibration)",
        watched=("goal_completes", "false_timeout_rate"),
        expected="PASS: the deadline's allowance holds at 3x; the "
                 "finding's form: the bands' restart of the healthy "
                 "(the masquerade — the re-tune)",
        schedule="fast"),
    CatalogueEntry(
        id="latency/congestion-p99-4x", weather_class="latency",
        parameters={"inflation": 4.0},
        target="the allowance's edge (the p99 at 4x)",
        watched=("goal_completes", "false_timeout_rate"),
        expected="the finding's form: the allowance's re-derivation "
                 "(the p99's term exceeded)",
        schedule="sweep"),
]


def run_drill(fleet_factory: Callable, inject: Callable,
              expected: str) -> dict:
    """The four steps: the control (measured), the inject, the
    experimental (measured), the disproof — plus the tripwires and
    the receipt. The k-form: the seeded reproduction."""
    # STEP 1: the control (the steady state, measured)
    control_result = fleet_factory()
    control = capture(control_result)
    # STEP 3: the inject (the wrapper over the fresh fleet)
    experimental_result = fleet_factory()
    inject(experimental_result)
    experimental = capture(experimental_result)
    # STEP 4: the disproof
    findings = disprove(control, experimental)
    # THE TRIPWIRES: the degradation's bound
    tripwire = Tripwire(degradation_bound_pct=20.0)
    ok, verdict = tripwire.check(control.logical_ms, experimental.logical_ms)
    return {"expected": expected, "findings": findings,
            "tripwire": verdict, "tripwire_fired": tripwire.fired,
            "control": control.model_dump(),
            "experimental": experimental.model_dump(),
            "passed": not findings and ok}
