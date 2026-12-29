"""The hand-off — 10-10's build: the four protocols as the
runbook's leaves (the context, the checklist with the FILLABLE
fields, the pointer to the TESTED action, the honest label), the
acceptance's four greens, and the preamble (the delivery's
boundary statement).

The honest note: the hand-off is the product (the protocols, the
fillable fields); the crossing is the production's act — the first
receipts theirs to keep."""
from __future__ import annotations

from pydantic import BaseModel


class ProtocolLeaf(BaseModel):
    """The hand-off's leaf: the runbook's final structure (the
    09-10 form), with the fillable fields (the production's own
    filling — never the academy's guesses)."""
    protocol_id: str
    context: str
    checklist: list[dict]   # [{"step": ..., "field": "your ___"}]
    pointer_test: str       # the CI's test's name (the rehearsed
                            # action's target)
    honest_label: str


def build_handoff() -> list[ProtocolLeaf]:
    """The four leaves: the first drill, the intake, the export,
    the audit — each with the fillable fields, the tested pointer,
    the honest label."""
    return [
        ProtocolLeaf(
            protocol_id="the-first-real-drill",
            context="the first weather event on the production's "
                    "network — the drill's opportunity",
            checklist=[
                {"step": "the steady state's fields mapped to YOUR "
                         "dashboard", "field": "your dashboard: ___"},
                {"step": "the tripwires' thresholds as YOUR alarms",
                 "field": "your alarm's name: ___"},
                {"step": "the template created from the connector's "
                         "mapping", "field": "your FIS account: ___"},
                {"step": "the gentlest entry chosen (the baseline "
                         "drop — never the flap on day one)",
                 "field": "your chosen entry: ___"},
                {"step": "the pre-production environment confirmed "
                         "(the target's own warning, followed)",
                 "field": "your pre-prod environment: ___"},
                {"step": "the receipt kept (the experiment's log — "
                         "the bridge's first real record)",
                 "field": "your receipt's location: ___"},
            ],
            pointer_test="test_the_connector_acceptance",
            honest_label="the protocol validated against the "
                         "fixtures; the first real event's receipt "
                         "is yours to keep"),
        ProtocolLeaf(
            protocol_id="the-first-incident-intake",
            context="the first real incident's postmortem — the "
                    "ingestion's opportunity",
            checklist=[
                {"step": "the report's schema filled (the "
                         "human's first task, then the pipeline)",
                 "field": "your postmortem's template: ___"},
                {"step": "the telemetry slotted (the rung-2's form, "
                         "the 'production-recorded' label)",
                 "field": "your telemetry's source: ___"},
                {"step": "the pipeline's run (the validation -> the "
                         "entry -> the gate's PREPARATION)",
                 "field": "your pipeline's instance: ___"},
                {"step": "the REVIEW (the gate — the human's "
                         "decision, the battery's green)",
                 "field": "your reviewer: ___"},
            ],
            pointer_test="test_the_ingestion_pipeline",
            honest_label="the pipeline prepares; the review decides "
                         "— the bypass is the fork"),
        ProtocolLeaf(
            protocol_id="the-first-dispute-export",
            context="the first real dispute's discovery request — "
                    "the exporter's opportunity",
            checklist=[
                {"step": "the order's scope parsed (the ordered "
                         "window, the tenant — the export's config)",
                 "field": "your counsel's form: ___"},
                {"step": "the records collected (the digests "
                         "verified — the integrity's precondition)",
                 "field": "your records' window: ___"},
                {"step": "the chronology rendered (the every-entry-"
                         "cited law; the gaps named)",
                 "field": "your chronology's renderer: ___"},
                {"step": "the counsel's REVIEW (the professional's "
                         "own judgment — the exporter's support)",
                 "field": "your counsel: ___"},
            ],
            pointer_test="test_the_exporter_chronology",
            honest_label="the technical preconditions built; the "
                         "counsel's judgment is the professional's "
                         "own — the boundary stated"),
        ProtocolLeaf(
            protocol_id="the-first-trainings-audit",
            context="the first real training run's artifacts — the "
                    "audit's opportunity",
            checklist=[
                {"step": "the four sections walked (the checkpoint, "
                         "the environment, the card, the identity)",
                 "field": "your training's artifacts: ___"},
                {"step": "the trail's joins verified (the same "
                         "digest at the three boundaries)",
                 "field": "your registry's account: ___"},
                {"step": "the rollback's form declared (the stored / "
                         "the re-derived / the hybrid)",
                 "field": "your declared form: ___"},
            ],
            pointer_test="test_the_audit_checklist",
            honest_label="the fixture training's protocol, "
                         "validated; the real run's audit is your "
                         "own walk of the same checklist"),
    ]


def acceptance_check(leaves: list[ProtocolLeaf],
                    known_tests: set[str]) -> dict:
    """The hand-off's acceptance: the four greens — the rehearsal
    (the pointers resolve to the tests), the citations (the steps
    carry), the labels (the honest forms), the fields (the
    placeholders present). The bridge's own runbook test."""
    greens = {}
    greens["the_leaves_rehearsed"] = all(
        leaf.pointer_test in known_tests for leaf in leaves)
    greens["the_citations_resolved"] = all(
        all("field" in item for item in leaf.checklist)
        for leaf in leaves)
    greens["the_labels_present"] = all(
        leaf.honest_label for leaf in leaves)
    greens["the_fields_ready"] = all(
        any("your" in item.get("field", "")
            for item in leaf.checklist) for leaf in leaves)
    complete = all(greens.values())
    return {"the_four_greens": greens, "complete": complete,
            "verdict": ("the hand-off complete: the protocols "
                        "delivered, the crossing prepared — the "
                        "first real events' receipts are the "
                        "production's to keep" if complete else
                        "the hand-off's gaps: "
                        f"{[k for k, v in greens.items() if not v]}")}


def preamble() -> str:
    """The delivery's boundary statement — the hand-off's first
    page: the protocols delivered; the crossing the production's
    act; the first receipts theirs to keep."""
    return ("This runbook delivers the academy's protocols — the "
            "drills, the ingestion, the export, the audit — each "
            "validated against the highest-fidelity fixtures the "
            "academy could build, each carrying the honest labels "
            "of its validation. The first real events — the first "
            "BGP burst, the first attack, the first discovery "
            "request, the first GPU-day — are yours: the protocols "
            "are in your hands, the filling is your first "
            "walkthrough, and the receipts you keep will be the "
            "bridge's first real proofs. The wall between the "
            "academy and your production is a feature: the "
            "protocols arrive tested; the crossing is your own "
            "act, prepared.")
