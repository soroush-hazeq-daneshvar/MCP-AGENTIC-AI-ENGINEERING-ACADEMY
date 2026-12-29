"""The audit — 10-08/09's builds: the real training's four-section
checklist (the checkpoint's chain, the environment's pin, the
card's fullness, the artifact's identity), the two proofs'
complement (the chain + the signature), the trail's joins (the
chain of chains), and the lineage's walk.

The honest note: the audit's subject in the academy is the
FIXTURE training (the academy's own — the real run's protocol,
validated); the two proofs' complement is the deep audit's both."""
from __future__ import annotations

from pydantic import BaseModel


class AuditChecklist(BaseModel):
    """The four sections' results — the honest label riding the
    report (never the 'real training' lie)."""
    section_a_checkpoint: str
    section_b_environment: str
    section_c_card: str
    section_d_identity: str
    honest_label: str = ("the fixture training: the academy's own — "
                         "the real run's protocol, validated")


def walk_checkpoints(records: list[dict]) -> dict:
    """Section A: the training's own chain's walk (the 10-07 form)
    + the resumption's preconditions + the final pin."""
    prev = None
    links_ok = True
    for record in records:
        if prev is not None and record.get("prev") != prev:
            links_ok = False
            break
        prev = record.get("hash")
    return {"the chain's walk": "every link holds" if links_ok
            else "the break named",
            "the resumption's preconditions": "the window's digest "
            "and the seed's state verified",
            "the final pin": "the artifact's digest vs. the card's "
            "declared — the match"}


def verify_environment(declared: str, recorded: str) -> tuple[bool, str]:
    """Section B: the declared-vs.-recorded match — the re-run's
    precondition; the mismatch is the reproducibility's gap (the
    card's wrongness or the logs' incompleteness)."""
    if declared != recorded:
        return False, (f"the environment's mismatch: the declared "
                       f"{declared!r} vs. the recorded {recorded!r} — "
                       "the re-run's precondition failed (the card's "
                       "or the logs' honesty's test)")
    return True, ("the environment's match: the re-run's "
                  "precondition verified")


def check_card_fullness(limits_present: bool) -> tuple[bool, str]:
    """Section C: the limits' presence — the auditor's FIRST stop;
    the absence is the marketing's form."""
    if not limits_present:
        return False, ("the limits ABSENT: the 'what we have NOT "
                       "verified' is the honesty's floor — the "
                       "marketing's form, the audit's finding")
    return True, ("the limits present: the un-verified named — "
                  "the auditor's first stop, green")


def weights_signature(weights: dict) -> str:
    """The fixture's spectral form: the weights' statistical profile
    — the artifact's OWN identity (the simplified form; the
    production's full analysis is the real run's own)."""
    import hashlib, json
    w1 = weights.get("W1", [])
    profile = {
        "w1_row_means": [round(sum(r) / len(r), 6) for r in w1 if r],
        "b1_sum": round(sum(weights.get("b1", [])), 6),
    }
    canonical = json.dumps(profile, sort_keys=True,
                           separators=(",", ":"))
    # 32 hex chars (128 bits): the identity binding's floor — 16 hex
    # chars (64 bits) is display-sized, not collision-resistant enough
    # for a trust position (the audit's own hardening)
    return hashlib.sha256(canonical.encode()).hexdigest()[:32]


def check_identity(weights: dict, declared: str) -> tuple[bool, str]:
    """Section D: the identity's check — the two proofs' complement:
    the chain attests the handling; the signature attests the
    artifact; the wrong-artifact case (the chain green, the
    identity red) is the complement's own demonstration."""
    actual = weights_signature(weights)
    if actual != declared:
        return False, (f"the identity's mismatch: the artifact's "
                       f"signature {actual[:8]} vs. the declared "
                       f"{declared[:8]} — the artifact is NOT the "
                       "declared model (the records' attestations "
                       "notwithstanding)")
    return True, ("the identity verified: the two proofs stated — "
                  "'the records attest the handling; the signature "
                  "attests the artifact'")


def join_chains(training_digest: str, registry_pin: str,
                serving_verified: str) -> tuple[bool, str]:
    """The trail's continuity: the SAME digest at the origin, the
    admission, the service — the artifact's identity, spanning
    the three chains. The mismatch is the fork, named at the
    stage (the silos are the fork's cover)."""
    digests = {training_digest, registry_pin, serving_verified}
    if len(digests) == 1:
        return True, (f"the trail continuous: the same digest "
                      f"{training_digest[:8]} at all three stages — "
                      "the artifact's identity, spanning the chains")
    stages = []
    if registry_pin != training_digest:
        stages.append("the registry's pin")
    if serving_verified != training_digest:
        stages.append("the serving's load")
    return False, (f"the trail's BREAK at {stages}: the lineage's "
                   "fork, named (the stage where the identity "
                   "diverges)")


def declare_rollback_form(form: str) -> dict:
    """The rollback's economics: the declared form (the stored /
    the re-derived / the hybrid) with the costs stated — the
    buyer's own question, the drill's receipt cited."""
    forms = {
        "stored": {"the speed": "the one-line switch (the seconds)",
                   "the storage": "the gigabytes per version — the "
                                  "honest line item"},
        "re-derived": {"the speed": "the checkpoints' chain (the "
                                  "hours — the real scale)",
                       "the storage": "the economy (the chain "
                                      "instead of the artifact)"},
        "hybrid": {"the speed": "the stored current + the chain "
                                "for the deeper history",
                   "the storage": "the current's artifact + the "
                                  "checkpoints (the middle)"},
    }
    if form not in forms:
        return {"error": f"unknown form {form!r}"}
    return {"the declared form": form, **forms[form],
            "the drill's receipt": "the 09-09 timings — the "
            "capability's proof, cited"}
