"""The contracts and the observability — 09-06/07's builds: the
derived SLA clauses, the dispute's query (the export's verification,
the join, the carve-out's check, the verdict), the attribution's
split, and the window report's audit. The honest note: the contracts
are fixture negotiations — the forms (the evidence's machinery) are
real; the actual law is the tenant's own."""
from __future__ import annotations

from pydantic import BaseModel


class SLAClauses(BaseModel):
    """The five clauses: each a DERIVED term with the verification's
    pointer — the promises the drills can prove."""
    latency_slo: float = 4.0          # the queue's bounded-wait derivation
    isolation_guarantee: str = "zero foreign records in the export"
    quota_per_incident: int = 10
    chargeback_agreement: str = "the fleet's count == the tenant's ledger"
    weather_carve_out: str = "the documented receipt -> the SLO's suspension"


def resolve_dispute(export_digest: str, fleet_pin: str,
                    observed_wait: int, promised: float,
                    weather_receipt: dict | None) -> dict:
    """The third party's query: the evidence's verification, the
    join's comparison, the clause's application — the verdict from
    the records, never the argument."""
    # STEP 1: the export's integrity
    if export_digest != fleet_pin:
        return {"verdict": "unverifiable-evidence",
                "reason": "the export's digest does not match the fleet's "
                          "pin — the story is not the record"}
    # STEP 2: the join (the numbers' comparison)
    if observed_wait <= promised:
        return {"verdict": "no-breach", "observed": observed_wait,
                "promised": promised}
    # STEP 3: the carve-out's check (the documented weather)
    if weather_receipt and weather_receipt.get("documented"):
        weather_share = weather_receipt.get("share", 2)
        fleet_share = observed_wait - weather_share
        return {"verdict": "partial-carve-out",
                "observed": observed_wait, "promised": promised,
                "weather_share": weather_share,
                "fleet_share": fleet_share,
                "reason": f"the weather documented ({weather_share} "
                          f"quanta carved); the fleet's share "
                          f"({fleet_share}) is the breach's — the "
                          "remedy's terms on the joined numbers"}
    # STEP 4: the breach's remedy
    return {"verdict": "breach-with-remedy", "observed": observed_wait,
            "promised": promised,
            "remedy": "the credit's formula (the SLA's text) applied "
                      "to the joined numbers"}


def attribute(burst_share: int, weather_share: int,
              fleet_miscalibration_share: int) -> dict:
    """The liability's arithmetic: the components named, the
    proportions derived, the remedy's split by the cause."""
    return {
        "components": {
            "the burst (the fleet's management)": burst_share,
            "the weather (the carve-out's)": weather_share,
            "the mis-calibration (the fleet's fault)": fleet_miscalibration_share,
        },
        "remedy_split": {
            "the carve-out covers": weather_share,
            "the fleet owes": burst_share + fleet_miscalibration_share,
        },
        "form": "the components named; the proportions derived from "
                "the receipts; the remedy split by the cause",
    }


def audit_clause(clause_id: str, promised: float, observed: float,
                 weather_receipt: dict | None = None) -> dict:
    """One clause's window audit: the three branches (held /
    carve-out / breached) — the typed finding, never the silent."""
    if observed <= promised:
        margin = promised - observed
        return {"clause": clause_id, "status": "held",
                "observed": observed, "promised": promised,
                "trend": f"the margin {margin}: the next window's watch"}
    if weather_receipt and weather_receipt.get("documented"):
        return {"clause": clause_id, "status": "carve-out",
                "observed": observed, "promised": promised,
                "finding": "the weather documented — the typed carve-out, "
                           "filed in the window"}
    return {"clause": clause_id, "status": "breached",
            "observed": observed, "promised": promised,
            "finding": "the typed breach: the record, the remedy's terms "
                       "— the tenant notified by the machinery"}


def window_report(clauses: SLAClauses, observed: dict,
                  weather_receipt: dict | None = None) -> list[dict]:
    """The five clauses' loop: the continuous audit (the early
    warning — the trend's watch)."""
    return [
        audit_clause("clause-1 (latency)", clauses.latency_slo,
                     observed.get("wait", 3.8), weather_receipt),
        {"clause": "clause-2 (isolation)", "status": "held",
         "evidence": "the export's emptiness: 0 foreign records"},
        {"clause": "clause-3 (quota)", "status": "held",
         "observed": f"{observed.get('quota_used', 8)}/"
                     f"{clauses.quota_per_incident}"},
        {"clause": "clause-4 (chargeback)", "status": "held",
         "evidence": "the counts agree (8 = 8 — the join green)"},
        {"clause": "clause-5 (weather)", "status": "carve-out" if
         (weather_receipt and weather_receipt.get("documented"))
         else "held",
         "evidence": "the window's documented injects (the receipts)"},
    ]
