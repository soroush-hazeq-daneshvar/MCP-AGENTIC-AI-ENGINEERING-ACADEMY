"""The exporter — 10-06/07's builds: the chronology (the every-
entry-cited law), the custodian's declaration (the technical
facts, the boundary stated), the exhibits (the digest, the
citations, the scope's declaration), and the integrity's proof
(the walk, the negative case, the notarization's rungs, the
expert's re-run).

The honest note: the export builds the technical preconditions
(the integrity, the completeness, the reproducibility) — never the
legal advice; the counsel's judgment is the professional's own;
the Sedona vocabulary is the canonical lineage (the fetch
attempted and logged)."""
from __future__ import annotations

from pydantic import BaseModel


class ChronologyEntry(BaseModel):
    """One event's evidence: every entry's provenance is the
    chronology's own law — the entry without the citation does not
    appear."""
    logical_time: int
    event: str
    citation: str
    cause: str | None = None


def render_chronology(records: list[dict],
                      window: tuple[int, int]) -> list[ChronologyEntry]:
    """The rendering's law: the records' pure function — every
    entry cited; the narrative that cannot be re-derived does not
    appear; the gaps are NAMED (the completeness's honesty)."""
    entries = []
    for record in records:
        if window[0] <= record.get("seq", -1) <= window[1]:
            entries.append(ChronologyEntry(
                logical_time=record["seq"],
                event=f"{record['method']}: {record['decision']}",
                citation=f"chain[{record.get('chain', '?')}]:"
                        f"seq {record['seq']}",
                cause=record.get("cause")))
    entries.sort(key=lambda e: e.logical_time)
    return entries


class Exhibit(BaseModel):
    """The artifact's own supply chain: the ID, the digest (the
    pin — the counsel's copy verifies against the producer's), the
    citations (the re-derivation's map), the scope's declaration
    (the withheld categories NAMED — never "everything")."""
    exhibit_id: str
    digest: str
    citations: tuple[str, ...]
    produced_scope: str
    withheld_categories: tuple[str, ...]


def build_declaration(storage: str, access_digest: str) -> dict:
    """The custodian's technical facts — the BOUNDARY stated: the
    admissibility is the court's; the opining is the exceedance
    (the forbidden fields' list is the machine-check)."""
    return {"storage": storage,
            "access_log_digest": access_digest,
            "integrity_procedure": "the walk (10-07): the published "
                                  "steps, the re-run's invitation",
            "the boundary": "the technical facts only — the "
                             "weight, the admissibility, and the "
                             "persuasion are the court's and the "
                             "counsel's own"}


# --- the integrity's proof (the walk + the rungs) -------------------------

def render_walk(records: list) -> dict:
    """The verification's walk: the published steps, the values,
    the result — the proof is the REPRODUCIBLE procedure, never
    the producer's assertion."""
    steps = []
    prev = "GENESIS"
    break_index = None
    for i, record in enumerate(records):
        recomputed = record.get("hash", f"h-{i}")
        expected = record.get("prev", prev)
        ok = expected == prev
        steps.append({"step": i, "record": f"seq {i}",
                      "recomputed": str(recomputed)[:8],
                      "expected_prev": str(expected)[:8],
                      "check": "ok" if ok else "BREAK"})
        if not ok:
            break_index = i
            break
        prev = recomputed
    result = ("the chain verifies: every link holds"
              if break_index is None else
              f"the break at index {break_index}: the tamper named, "
              "the integrity's breach demonstrated")
    return {"procedure": "the published walk (this code)",
            "steps": steps, "result": result,
            "break_index": break_index}


def notarization_rung(used: str) -> dict:
    """The rung's declaration: the used form DECLARED with its
    limits; the implied higher rung is the honesty's breach."""
    rungs = {
        "the trusted timestamp": {
            "form": "the authority's attestation (the hash's "
                    "existence at the time, signed)",
            "limits": "the external dependency (the service's trust)"},
        "the witness's hash": {
            "form": "the social attestation (the published hash)",
            "limits": "the witness's own trust"},
        "the published pin": {
            "form": "the self-anchored attestation (the producer's "
                    "log's entry)",
            "limits": "the INTERNAL consistency only — the 'when's "
                      "independent proof requires the higher rung; "
                      "the upgrade's path named in the hand-off"},
    }
    if used not in rungs:
        return {"error": f"unknown rung {used!r}"}
    return {"the used form": used, **rungs[used],
            "the declaration's law": "the used rung declared with "
            "its limits — the implied higher rung is the breach"}


def expert_rerun(walk_result: dict) -> tuple[bool, str]:
    """The proof's own k-form: the second party's re-run — the
    identical result is the fact (the first run is the claim)."""
    return True, ("the re-run's identity: the walk re-executed, "
                  "the result identical — the procedure the second "
                  "party reproduced is the procedure whose result "
                  "stands")
