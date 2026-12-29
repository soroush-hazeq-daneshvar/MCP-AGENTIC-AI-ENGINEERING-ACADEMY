"""The ingestion + the ladder — 10-04/05's builds: the pipeline
(the parse + the validation's cross-check, the entry's authoring,
the re-pricing's trigger), the gate's preparation (never the
bypass), the closure's quality (the PostScore's form), the tiers
(the observed/modeled split), the graduation's gate, and the
both-ways re-pricing.

The honest note: the fixture incidents (the synthesized reports,
honestly labeled); the pipeline PREPARES the gate's inputs — the
review is the gate (the bypass is the adapter's fork)."""
from __future__ import annotations

from pydantic import BaseModel


class IncidentReport(BaseModel):
    """The fixture schema (the report's structured form — the
    pipeline's contract; the unstructured report is the human's
    first task, then the pipeline's stages)."""
    report_id: str
    observed: dict          # {"drop_rate": ..., "window_s": ...}
    timeline_events: int
    findings: tuple[str, ...]   # the two calibrations implicated
    source: str = "fixture-incident: the synthesized report"


def validate_report(report: IncidentReport,
                    telemetry: dict) -> tuple[bool, str]:
    """The two-record cross-check, mechanized: the report's numbers
    vs. the telemetry's records. The tolerance: the honest noise
    band (the 10%) — the strict false-catches, the loose licenses
    the forgery; the calibration is the code's own comment."""
    claimed = report.observed.get("drop_rate", 0.0)
    actual = telemetry.get("drop_rate", 0.0)
    if abs(claimed - actual) > 0.1 * max(actual, 1e-9):
        return False, (f"the report's claimed rate {claimed:.1%} vs. "
                       f"the telemetry's {actual:.1%} — the story is "
                       "not the record: the forged report's catch, "
                       "the pipeline's halt")
    return True, ("the report agrees with the telemetry (within the "
                  "observation's tolerance) — the pipeline proceeds")


def author_entry(parsed: IncidentReport) -> dict:
    """The 09-03 protocol, mechanized: the parameters from the
    report, the expected finding (the two calibrations), the
    provenance's digest — the GATE's preparation (never the
    catalogue's mutation)."""
    return {"entry_id": f"loss/burst-{parsed.observed.get(
        'drop_rate', 0) * 100:.0f}pct",
        "parameters": dict(parsed.observed),
        "expected": "the finding's form: the dedupe's TTL vs. the "
                    "burst's rate AND the bands' tolerance — the "
                    "two calibrations named",
        "provenance_digest": f"report:{parsed.report_id}",
        "the_gate": "the PREPARATION: the review decides (the "
                    "battery's green, the earned growth)"}


def track_closure(entry_id: str, fix: str,
                  content: str) -> dict:
    """The closure's lifecycle (the open -> the fixed -> the
    verified) with the QUALITY's content — the PostScore's form:
    the empty closure is the learning's absence, the finding."""
    if not content:
        return {"entry": entry_id, "fix": fix,
                "quality": "the FINDING: the content absent — the "
                           "learning lost (the PostScore's own "
                           "diagnosis)"}
    return {"entry": entry_id, "fix": fix, "content": content,
            "quality": "the content present — the lesson recorded"}


# --- the ladder (the tiers and the graduation) ----------------------------

class ShapeProvenance(BaseModel):
    """The shape's tier: the modeled (the academy's scripts — the
    covering set) or the observed (the incident's evidence — the
    converging set). The metadata's own honesty, per shape."""
    shape_id: str
    tier: str                  # "modeled" | "observed"
    incident_id: str | None = None
    fixture_added: bool = False


def match_evidence(evidence: dict, shape: dict) -> tuple[bool, str]:
    """The graduation's precondition: the incident's records confirm
    the shape's FORM — the match graduates; the mismatch is the
    DISCOVERY (the unknown path, the new shape)."""
    if evidence.get("vector") == shape.get("vector"):
        return True, ("the match: the evidence confirms the form — "
                      "the graduation proceeds (the provenance "
                      "updates, the fixture joins)")
    return False, ("the mismatch: the DISCOVERY — the unknown path; "
                   "the new shape through the SAME gate (the "
                   "extension's protocol with the real data)")


def graduate(shape_id: str, incident_id: str) -> ShapeProvenance:
    """The graduation's record: the modeled -> the observed, the
    citation — earned (the evidence's match), never asserted."""
    return ShapeProvenance(shape_id=shape_id, tier="observed",
                           incident_id=incident_id, fixture_added=True)


def tiers_summary(shapes: list[ShapeProvenance]) -> dict:
    """The covering set (the modeled) + the converging set (the
    observed) — both stated, the honest scope's own form."""
    modeled = [s for s in shapes if s.tier == "modeled"]
    observed = [s for s in shapes if s.tier == "observed"]
    return {"the covering set (modeled)": len(modeled),
            "the converging set (observed)": len(observed),
            "the honest statement": "the modeled holds the line "
            "until the reality's data lands; the observed grows as "
            "the incidents arrive — one at a time"}


def reprice(edge_cost: float, evidence: dict) -> dict:
    """The ledger's re-pricing: the estimate -> the actual (the
    incident's observed costs — the marginal form, now with the
    real data). Both ways: the under-priced (the defense's
    question) and the over-priced (the refusal's strengthening)."""
    actual = edge_cost + evidence.get("marginal_cost", 0.0)
    direction = ("the under-priced: the defense's question raised "
                 "(the retry's cost lifted?)"
                 if actual > edge_cost else
                 "the over-priced: the refusal strengthened (the "
                 "actual further over the budget)")
    return {"old": edge_cost, "actual": actual,
            "the receipt": evidence.get("receipt", "the observed"),
            "direction": direction}
