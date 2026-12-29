"""The connector + the recorded weather — 10-02/03's builds: the
mapping to the target's interface (the FIS's template, the fields
cited to the fetched docs), the fixture target (the test double),
the trace's forms (the synthesized, honestly labeled), the replay
(the recorded values honored), and the acceptance test (the
findings' identity — the method unforked).

The honest note: the connector maps and validates against the
fixture double (the recorded rung); the real service's execution
is the production's act (the hand-off's protocol — the target's
own warning, quoted in the mapping's citation)."""
from __future__ import annotations

import random

from pydantic import BaseModel


# --- the mapping (the cited translation) --------------------------------

class ConnectorMapping(BaseModel):
    """The entry -> the FIS's experiment template: every field's
    translation CITED to the fetched docs (2026-12-29) — the
    auditable translation, never the undocumented guess."""
    entry_id: str
    action: dict          # {"kind": ..., "duration_ms": ...}
    target: dict         # {"selection": "the tagged path"}
    stop_conditions: dict  # {"alarm": ..., "threshold_pct": ...}
    citation: str = ("the FIS user guide (fetched 2026-12-29): "
                     "the experiment template — 'it contains the "
                     "actions, targets, and stop conditions'; the "
                     "service's own warning: 'we strongly recommend "
                     "... a pre-production environment'")


def translate(entry) -> ConnectorMapping:
    """The mapping's pure function: the S09 catalogue entry -> the
    target's template shape. The METHOD is untouched (the steady
    state, the disproof); only the INJECT's surface is translated."""
    return ConnectorMapping(
        entry_id=entry.id,
        action={"kind": f"the {entry.weather_class}'s disruption",
                "duration_ms": entry.parameters.get("window_ms", 200)},
        target={"selection": "the tagged path (the reachable set)"},
        stop_conditions={"alarm": "the overhead's alarm",
                         "threshold_pct": entry.tripwire_bound_pct})


class FixtureFISTarget:
    """The adapter's test double: the FIS's *interface* (the
    template, the experiment, the stop-condition check) with the
    recorded rung's execution — the honest label riding. The real
    service's execution is the hand-off's deferral (never here)."""
    def __init__(self):
        self.templates: dict[str, dict] = {}
        self.experiments: list[dict] = []
        self.label = ("the fixture target: the FIS's interface with "
                      "the recorded rung's execution — the mapping "
                      "validated, the wall intact")

    def create_template(self, mapping: ConnectorMapping) -> str:
        tid = f"fixture-template-{mapping.entry_id}"
        self.templates[tid] = mapping.model_dump()
        return tid

    def start_experiment(self, template_id: str) -> dict:
        eid = f"fx-{template_id}"
        record = {"experiment_id": eid, "template": template_id,
                  "status": "running", "label": self.label}
        self.experiments.append(record)
        return record

    def check_stop_condition(self, overhead_pct: float,
                             threshold_pct: float) -> bool:
        """The tripwires' translation: the alarm's threshold — the
        same guardrail, two surfaces (the graceful abort = the
        guardrail: 'automatically rolling back or stopping')."""
        return overhead_pct > threshold_pct


# --- the traces (the recorded rung) --------------------------------------

class LatencyTrace(BaseModel):
    """The synthesized telemetry: the per-message sequence (the
    profile's shape, sampled) — the honest label riding the data."""
    latencies: list[tuple[str, int]]
    default_latency: int
    source: str          # "fixture-recorded: the seeded generator"
    digest: str


def _digest(value) -> str:
    import hashlib, json
    canonical = json.dumps(value, sort_keys=True,
                           separators=(",", ":"))
    # 32 hex chars (128 bits): the trace's integrity pin — the tamper
    # catch and the reuse proof both key off this digest
    return hashlib.sha256(canonical.encode()).hexdigest()[:32]


def generate_latency_trace(profile: dict, count: int,
                           seed: int = 42) -> LatencyTrace:
    """The generator: the seeded functions shaped like the telemetry
    (the profile's median + the tail's draws). The same seed -> the
    same trace (the generation's own k-form)."""
    rng = random.Random(seed)
    latencies = []
    for i in range(count):
        median = profile["median_ms"]
        spread = profile["p99_ms"] - profile["median_ms"]
        value = median + int(rng.random() * spread *
                            (3.0 if rng.random() > 0.98 else 0.4))
        latencies.append((f"msg-{i}", value))
    return LatencyTrace(
        latencies=latencies, default_latency=profile["median_ms"],
        source="fixture-recorded: the seeded generator, the "
               "08-02 profile's shape",
        digest=_digest(latencies))


class ReplayInject:
    """The trace-driven inject: the recorded values honored (the
    replay's determinism — the k-form's perfect form)."""
    def __init__(self, trace: LatencyTrace):
        self._trace = trace
        self._cursor = 0
        self.replayed = 0

    def next_latency(self, message_id: str) -> int:
        if self._cursor < len(self._trace.latencies):
            value = self._trace.latencies[self._cursor][1]
            self._cursor += 1
            self.replayed += 1
            return value
        return self._trace.default_latency   # the tail's honest form


# --- the acceptance test (the bridge's law) -------------------------------

def acceptance_test(direct_findings: list[str],
                    adapter_findings: list[str],
                    target_surface: str,
                    fidelity_rung: str) -> tuple[bool, str]:
    """The bridge's own law, machine-checked: the invariants held
    (the findings' identity), the surface named, the label riding.
    The adapter that changes the findings is the fork."""
    if direct_findings != adapter_findings:
        return False, ("the FORK: the adapter's findings differ — "
                       "the method changed under the translation's "
                       "cover; fix the adapter, not the test")
    if not target_surface:
        return False, ("the unnamed surface: the mapping's target is "
                       "part of the contract — the implicit "
                       "translation is the un-auditable bridge")
    if not fidelity_rung:
        return False, ("the missing label: the fidelity's rung rides "
                       "the data — the unlabeled output is the "
                       "rung's dishonesty")
    return True, ("the contract held: the method unchanged (the "
                  "identical findings), the surface named, the "
                  "label riding — the bridge is the translation, "
                  "never the fork")
