"""The trust machinery — 07-07/08's builds: the verified card (fetch/
validate/pin), the claim pricing (the extended ladder), the three
verification layers, the expiring elevation (our gate, per call), and
the pattern history in the consent's deliverable."""
from __future__ import annotations

import hashlib
import json
import time
from typing import Any

from pydantic import BaseModel, Field


def card_hash(card: dict[str, Any]) -> str:
    canonical = json.dumps(card, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(canonical.encode()).hexdigest()[:16]


class AgentCard(BaseModel):
    """The vendor's self-description — validated against OUR
    requirements, pinned on first contact (the review's ceremony)."""
    name: str
    version: str
    operator: str
    skills: tuple[str, ...]
    security: tuple[str, ...] = ("bearer",)
    evidence_policy: str = "vendor-hop"


class CardVerification(BaseModel):
    ok: bool
    reason: str = ""
    attestation: str = ""


def verify_card(card: dict[str, Any], *, pinned: str | None,
                required_skills: set[str],
                our_auth_support: set[str]) -> CardVerification:
    """The contract review: the skills we need are declared; the auth
    they require, we support (A1 — the card's demand on us); the pin —
    the changing card is an EVENT, not a surprise."""
    try:
        parsed = AgentCard.model_validate(card)
    except Exception as exc:
        return CardVerification(ok=False, reason=f"schema: {exc}")
    declared = set(parsed.skills)
    missing = required_skills - declared
    if missing:
        return CardVerification(
            ok=False, reason=f"the card under-delivers: {sorted(missing)}")
    their_schemes = set(parsed.security) or {"bearer"}
    if not their_schemes & our_auth_support:
        return CardVerification(
            ok=False, reason=f"cannot authenticate to {parsed.name}: "
                             f"needs {sorted(their_schemes)}")
    h = card_hash(card)
    if pinned is not None and h != pinned:
        return CardVerification(
            ok=False, reason=f"CARD CHANGED — the hash {h} differs from "
                             f"the pinned {pinned}: re-pin by human review")
    return CardVerification(
        ok=True, attestation=f"{parsed.operator}/{parsed.name}@{parsed.version}",
        reason=h)


# --- the pricing ladder (07-07 §4.4) -----------------------------------

PRICES: dict[str, float] = {
    "our_direct": 1.0,        # [tool:...] — our measurement
    "our_retold": 0.7,        # retold: our tool, one interpretation
    "vendor_attested": 0.6,   # [vendor:tool:...] — their chain end-to-end
    "vendor_retold": 0.5,     # retold:vendor — the deepest
}


def price_evidence(evidence: tuple[str, ...], provenance_depth: int = 0) -> float:
    """The extended ladder: the price is arithmetic about interpretation
    depth, not distrust. The depth field rides the entry (07-07)."""
    if provenance_depth >= 2:
        return PRICES["vendor_retold"]
    if provenance_depth == 1:
        if any(m.startswith("[vendor:") and "tool:" in m for m in evidence):
            return PRICES["vendor_attested"]
        return PRICES["our_retold"]
    if any(m.startswith("retold:") for m in evidence):
        return PRICES["our_retold"]
    return PRICES["our_direct"]


# --- the claim-verification layers (07-07 §4.6) -----------------------

def two_record_check(claim_healthy: bool, fleet_state: str) -> dict[str, Any]:
    """Layer 2: the fleet-affecting claim vs. the independent records."""
    agrees = (fleet_state == "active") == claim_healthy
    return {"agrees": agrees, "alarm": not agrees, "fleet_says": fleet_state}


def cross_check(vendor_claim: str, our_measurement: str) -> dict[str, Any]:
    """Layer 3: the load-bearing, theirs-alone claim — our independent
    verifier re-derives; the verdict priced, the ledger updated."""
    agrees = vendor_claim == our_measurement
    return {"verdict": "confirmed" if agrees else "disagreement",
            "ledger_entry": "vendor+confidence" if agrees
                            else "vendor-discount-factored"}


class CalibrationLedger:
    """06-08's ledger, vendor-extended and persisted (07-07): the claims'
    history factored into the next claim's price."""
    def __init__(self) -> None:
        self._history: dict[str, list[tuple[float, bool]]] = {}

    def record(self, agent: str, claimed: float, correct: bool) -> None:
        self._history.setdefault(agent, []).append((claimed, correct))

    def factor(self, agent: str) -> float:
        history = self._history.get(agent)
        if not history:
            return 1.0
        claimed_avg = sum(c for c, _ in history) / len(history)
        actual = sum(1 for _, ok in history if ok) / len(history)
        return max(0.5, min(1.0, actual / max(claimed_avg, 1e-6)))


# --- the elevation (07-08 §4.5) ----------------------------------------

class Elevation(BaseModel):
    """The only widening: consented, linked, expiring — the deadline is
    the delegation's own (never a separate guess)."""
    elevation_id: str
    delegation_id: str
    scope: str
    consented_by: str
    expires_at: float
    consent_record: str              # the chain's join key


class OurGate:
    """The expiry enforced at OUR gate, per call — the revocation is a
    fact of the gate, not a message to them (07-08 §4.5)."""
    def __init__(self) -> None:
        self._elevations: dict[str, Elevation] = {}
        self.refusals: list[str] = []

    def grant(self, elevation: Elevation) -> None:
        self._elevations[elevation.elevation_id] = elevation

    def check(self, elevation_id: str, needed_scope: str,
              now: float) -> tuple[bool, str]:
        elev = self._elevations.get(elevation_id)
        if elev is None:
            self.refusals.append(f"no-elevation:{elevation_id}")
            return False, "denied: no elevation"
        if now > elev.expires_at:
            self.refusals.append(f"expired:{elevation_id}@{now:.0f}")
            return False, "denied: the elevation expired — re-ask or degrade"
        if elev.scope != needed_scope:
            self.refusals.append(f"scope-mismatch:{elevation_id}")
            return False, "denied: the elevation is scoped to one action-class"
        return True, "allowed"


class PatternHistory:
    """07-08's counter: every over-ask is a record; the consent's
    deliverable carries the count — the gate that counts."""
    def __init__(self) -> None:
        self.asks: list[tuple[str, str]] = []      # (vendor, reason)

    def ask(self, vendor: str, reason: str) -> None:
        self.asks.append((vendor, reason))

    def consent_context(self, vendor: str) -> str:
        count = sum(1 for v, _ in self.asks if v == vendor)
        return f"{vendor}: {count} elevation request(s) this quarter"
