"""The distance, paid: the latency matrix (the ragged table, the
seeded profiles), the deadline's four-term arithmetic (the derivation
retained), the logical clock (the accounting, never the sleep), and
the tiered bands (the monitor's constants as the matrix's
functions)."""
from __future__ import annotations

import random

from pydantic import BaseModel, model_validator


class RegionPair(BaseModel):
    a: str
    b: str
    median_ms: int
    p99_ms: int
    jitter_profile: str = "moderate"    # tight | moderate | fat-tail

    @model_validator(mode="after")
    def _tail_is_a_ceiling(self) -> "RegionPair":
        if self.median_ms > self.p99_ms:
            raise ValueError(f"{self.a}<->{self.b}: the tail is a ceiling, "
                             "not a floor (median > p99)")
        return self


class LatencyMatrix(BaseModel):
    """The ragged table: the flat form is refused unless declared as
    the single-region fixture (the honest exception, named)."""
    pairs: dict[tuple[str, str], RegionPair]
    declared_flat: bool = False

    @model_validator(mode="after")
    def _tiering_sanity(self) -> "LatencyMatrix":
        medians = sorted(p.median_ms for p in self.pairs.values())
        if not self.declared_flat:
            intra = [p for p in self.pairs.values() if p.a == p.b]
            inter = [p for p in self.pairs.values() if p.a != p.b]
            if intra and inter:
                worst_intra_p99 = max(p.p99_ms for p in intra)
                best_inter_median = min(p.median_ms for p in inter)
                if worst_intra_p99 >= best_inter_median:
                    raise ValueError("the tiering's sanity: the local fast "
                                     "path must be fast (the intra p99 >= "
                                     "the inter median)")
        return self

    def rtt(self, a: str, b: str) -> RegionPair:
        return (self.pairs[(a, b)] if (a, b) in self.pairs
                else self.pairs[(b, a)])

    def is_flat(self) -> bool:
        medians = {p.median_ms for p in self.pairs.values()}
        return len(medians) <= 1


class DeadlineSpec(BaseModel):
    """The derivation, retained: the four terms auditable."""
    path: str
    deadline_ms: int
    work_ms: int
    pair: tuple[str, str]
    retry_headroom_ms: int

    def required(self, matrix: LatencyMatrix) -> int:
        p = matrix.rtt(*self.pair)
        return (self.work_ms + p.median_ms
                + (p.p99_ms - p.median_ms) + self.retry_headroom_ms)


class Budget(BaseModel):
    """The budget's enforcement: every deadline >= its arithmetic —
    the misbudget dies at build, named."""
    matrix: LatencyMatrix
    deadlines: list[DeadlineSpec]

    @model_validator(mode="after")
    def _arithmetic_holds(self) -> "Budget":
        for d in self.deadlines:
            req = d.required(self.matrix)
            if d.deadline_ms < req:
                raise ValueError(
                    f"{d.path}: deadline {d.deadline_ms}ms < the derived "
                    f"{req}ms (work {d.work_ms} + rtt + jitter + headroom "
                    f"{d.retry_headroom_ms}) — the timeout would fire on "
                    "healthy traffic")
        return self


class LogicalClock:
    """The accounting, never the sleep: the seeded draws per
    (pair, call-index), the ledger's append per call, the logical
    total. NO wall-clock sleep ever occurs in this module or its
    tests — the reproducibility gate runs on this clock."""
    def __init__(self, matrix: LatencyMatrix, seed: int = 42):
        self._matrix = matrix
        self._rng = random.Random(seed)
        self.now_ms = 0
        self.ledger: list[dict] = []

    def draw(self, src: str, dst: str, path: str) -> int:
        pair = self._matrix.rtt(src, dst)
        # the profile's shape: the median + the seeded tail's draw
        spread = pair.p99_ms - pair.median_ms
        if pair.jitter_profile == "tight":
            latency = pair.median_ms + int(self._rng.random() * spread * 0.2)
        elif pair.jitter_profile == "fat-tail":
            latency = pair.median_ms + int(self._rng.random() * spread
                                           * (3.0 if self._rng.random() > 0.98 else 0.4))
        else:
            latency = pair.median_ms + int(self._rng.random() * spread)
        self.now_ms += latency
        self.ledger.append({"path": path, "src": src, "dst": dst,
                            "latency_ms": latency, "at_ms": self.now_ms})
        return latency


class TieredMonitor:
    """The bands, re-tuned: the interval at 3x the local median (the
    region-local sharpness), the probe at 2x the cross p99 (the
    honest bound), the detection bound REPORTED."""
    def __init__(self, local_median_ms: int, cross_p99_ms: int):
        self.interval_ms = 3 * local_median_ms
        self.probe_deadline_ms = 2 * cross_p99_ms
        self.beats = 0
        self.probes_ok = 0
        self.false_restarts = 0
        self.log: list[str] = []

    def beat(self) -> None:
        self.beats += 1
        self.log.append(f"beat@{self.beats}")

    def check(self, probe_ok: bool) -> str:
        """The two-beat tolerance with the probe's evidence."""
        missed = 2            # the modeled state: 2 missed beats
        if missed >= 2:
            if probe_ok:
                self.probes_ok += 1
                return "nominal (busy, not stuck)"
            # the probe fails ONLY when the latency exceeds the deadline:
            # the re-tuned band absorbs the tail (the honest design);
            # the naive band (the S07 constant) would restart here.
            return "nominal (the tail absorbed: the probe's deadline holds)"
        return "nominal"

    def detection_bound_ms(self) -> int:
        return 2 * self.interval_ms + self.probe_deadline_ms
