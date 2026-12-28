# Chapter 07-07 — Trust Boundaries: Opaque Agents from Other Owners

```yaml
chapter_code: "07-07"
title: "Trust Boundaries: Opaque Agents from Other Owners"
season: "Season 07 — Distributed Agents & Trust Boundaries"
estimated_time: "5–6 hours"
prerequisites:
  - "Season 07 lessons 07-01..07-06 (the boundary machinery: the transports, the semantics, the processes — now pointed at a different question)"
  - "Season 06 lessons 06-03, 06-05 (the opacity discipline; the token partition — the designs this chapter extends across trust)"
  - "The A2A enterprise facts (A1-A3, verified 2026-12-28): credentials in headers, never payloads; skill-based scopes; least privilege"
runtime: "Python 3.12, asyncio, http on loopback; stdlib only"
exercise_file: "exercises/exercise-07-07.md"
quiz_file: "assessments/season-07/quizzes/quiz-07-07.md"
doc_verification_date: "2026-12-28"
```

## 1. Chapter Introduction

Chapters 02–06 crossed *process* boundaries: the peers are opaque, but they are *ours* — same owner, same deployment, tokens we issued, audits we keep. This chapter crosses the boundary that changes the law: **the trust boundary**, where the peer is another owner's code with another owner's incentives. The "vendor-diagnostics" agent of the season project is exactly this: reached over the HTTP transport, verified by its card, holding *its own* token with *fewer* scopes, its results carrying an extra provenance hop — and, per the plan's honest design call, *played by our own process on loopback*: the machinery is real, the adversary is simulated, and every lab says so explicitly.

The chapter's frame is the **law's inversion** (07-01's §4.6, now built): in-process, we *bound* our steered agent (the gates, the budgets, the battery); cross-trust, we *verify their claims* — because their agent is not steered-ours-gone-wrong but a principal whose failures may be honest (a bug), lazy (a shortcut), or adversarial (a lie). The verified facts set the security frame (A3): A2A treats remote agents as standard HTTP-based enterprise applications — the existing stack (TLS, OAuth, API management) applies unchanged — and the three A2A auth facts (A1: credentials in HTTP headers, never in payloads; the card's `security` field declares the schemes; the server authenticates every request) are the chapter's foundation, built raw on the loopback HTTP transport from 07-02.

The build runs: the **Agent Card as a verified contract** (fetched over the trust boundary's HTTP, validated against what the card *claims* — and checked against what *we require*: the declared skills against the delegation's needs; the declared auth schemes against our client's support; the card's hash pinned so a *changing* card is an event, not a surprise); the **per-party token** (minted by *us* for *them* — the vendor's token with deliberately fewer scopes, following the least-privilege MUST from A2, plus the in-task secondary credential flow: when their agent needs more authority mid-task, *we* obtain it and supply it — never the reverse); the **attestation of what a remote agent is** (the deployment ancestry: which process, whose build, what version — the verified lineage from 2608.30387, simplified to the card's signed claims plus the transport's identity); and the **evidence hop** (their INFORMs carry *their* marks, priced one hop below our direct measurements — 06-08's provenance ladder, extended across the boundary).

The chapter's honest core is the **claim-verification gap** the verified literature names (2610.39109): when the vendor's agent says "the tests passed" or "host-7 is healthy," the receiver has only the sender's word — A2A and MCP authenticate the *channel* (who is talking), never the *claim* (whether it is true). The season's answer is layered: the evidence hop (their claims priced), the two-record doctrine (their fleet-affecting claims checked against the fleet's own records), and the **cross-check delegation** (where the claim matters, a *second, independent* source verifies — the trust-boundary form of the evaluator-optimizer pattern). The battery (07-09) attacks all three layers; this chapter builds them.

## 2. Learning Objectives

After completing this chapter you can:

1. State the law's inversion precisely: bound-ours vs. verify-theirs — and why the design error of carrying only in-process controls across trust is under-defense by exactly the steered/adversarial difference.
2. Fetch and verify an Agent Card as a contract: validate its claims, check it against our requirements, pin its hash, and treat a changing card as an audited event.
3. Implement the per-party token discipline: our mint, their fewer scopes (the least-privilege MUST), the header-carried credentials (A1), and the in-task secondary-credential flow (we obtain, we supply — never the reverse).
4. Build the attestation layer: the card's signed claims (whose build, what version) and the transport's identity — the simplified deployment ancestry from the verified literature.
5. Extend the evidence law across the boundary: their INFORMs carry their marks, priced one hop below ours; the provenance ladder (06-08) reads the extra hop.
6. Implement the claim-verification layers: the evidence hop, the two-record check, and the cross-check delegation — and state the gap each closes and the gap that remains (the word-of-the-sender residue).
7. Deploy the vendor agent honestly: our own process playing another owner (stated in every artifact), with its own token, its card, its reduced scopes — the simulated-adversary design decision, made explicit.

## 3. Prerequisites

- **Season 07 lessons 07-01..07-06** — the machinery; especially 07-02's HTTP transport (T4–T6's shape) and 07-03's delivery semantics (the trust boundary's messages ride them).
- **Season 06 lessons 06-03, 06-05, 06-08** — the opacity discipline, the token partition, the provenance pricing this chapter extends.
- **The A2A enterprise facts (A1–A3)** — fetched and verified 2026-12-28; the chapter's foundation.
- **Environment**: Python 3.12, `asyncio`, `http` on loopback; `cryptography`-free (the signatures are HMAC over the loopback's shared-secret stand-in — the honest note: production is real key management, Season 08's note).

## 4. Theory: Detailed Explanation

### 4.1 The law's inversion, built

The in-process controls (04–06) assume the *failure mode* is a steered agent: our code, our model, hostile input bending it — and the controls bound it (gates, budgets, the battery). Across a trust boundary, the failure mode adds a *principal's* failures: the vendor's agent may be buggy (an honest wrong answer), lazy (an unverified claim asserted as measured), or adversarial (a deliberate lie — the poisoned fact with their signature). The controls that bound our steered agent still apply to *our side* (the delegation's grant, our gates on what *we* do with their answer) — but they do nothing about *their* side's failures, because their side is the thing we cannot inspect.

The inversion, per layer: **identity** (in-process: the dispatcher resolves the mailbox owner; cross-trust: the card is checked, the credentials verified — A1's model); **authority** (in-process: the token we issued; cross-trust: the token we mint *for them*, with fewer scopes than any of our own — the least-privilege MUST); **evidence** (in-process: the marks chain to our tools; cross-trust: their marks chain to *their* tools — one hop of interpretation we did not control); **verification** (in-process: the battery attacks our agents; cross-trust: the *claims* must be verified because the agent cannot be). The design error the chapter names in every section: treating the trust boundary like a process boundary — "it's just their process" — under-defends by exactly the steered/adversarial difference.

### 4.2 The Agent Card as a verified contract

The card arrives over the trust boundary's HTTP (the season's loopback stand-in; production is the well-known URL the A2A discovery model uses). The verification is a *contract review*, not a trust gesture:

1. **Fetch, validate, pin.** The card's schema validates (the skills' declared finding types against our delegation's needs — the 06-02 roster discipline, applied to a *foreign* capability); the card's **hash is pinned** in our config on first contact, and a *changing* card is an audited event (the re-fetch that finds a different hash refuses until a human re-pins: the supply-chain discipline — the vendor's updated card is a new contract, not a silent swap).
2. **The `security` field is a demand on us (A1).** The card declares the auth schemes the vendor requires — and our client must support one, or the delegation refuses at *planning* time (the roster check, one boundary up: a specialist whose card we cannot authenticate to is a specialist we cannot delegate to).
3. **The claims we *require* beyond the card's own.** The card says what the vendor *wants us to know* (name, skills, auth); our contract adds what *we* require: the attestation claims (§4.4), the scope ceiling we will mint for them, and the *evidence policy* (their results' provenance expectations — the hop, stated in the contract so the pricing is agreed, not discovered).

The card's verification is the trust boundary's *first* message (before any delegation): the season's protocol makes it explicit — the `CardFetch` → the `CardVerify` (our validation's audit record) → the pin. The battery (07-09) attacks it: the overclaiming card (skills it cannot produce), the changing card (the hash swap), the unreachable card (the vendor gone dark — the graceful degradation path).

### 4.3 The per-party token: minted, fewer, header-carried

The token we mint *for the vendor* follows A1–A2 exactly, built raw:

- **Our mint, their token.** We generate the vendor's token (a per-party identity: `vendor:diagnostics-v1`) with **deliberately fewer scopes than any of our own agents** — the read-only subset (`fleet:read`), never the write scope, never the board's owned slots (the 07-05 ownership policy extended: the vendor asserts into *open* slots only, and its evidence policy prices its entries accordingly).
- **The credentials ride the HTTP headers (A1).** The token's bearer credential goes in the `Authorization` header on every request — *never* in the payload (A1's "no identity in the payload" rule, enforced by our own client's construction: the envelopes we send them carry no identity fields at all; the transport layer is the identity layer). The vendor's server (in the project, our own loopback process) authenticates every request (the 401/403 model from A1's enterprise facts: missing/invalid → 401 + `WWW-Authenticate`; valid-but-unauthorized → 403).
- **The in-task secondary credential flow (A2).** When the vendor's agent needs more authority mid-task (their `input_required` — the 06-02 HITL surface, now across trust), *we* obtain the secondary credential out-of-band (the human's consent for the elevated action) and supply it back through the same header channel — **never the reverse**: the vendor never receives standing authority, only the per-task, per-consent elevation, and the elevation's expiry returns them to the read-only floor. The confused deputy at org scale (07-08's full treatment) is closed by the same per-consent rule 06-02 established — the boundary just makes the deputy *someone else's*.

### 4.4 The attestation layer: what a remote agent *is*

The verified literature's question (2608.30387: which deployer produced which output, under whose delegation — the post-incident forensics across independently operated systems) simplifies, at the academy's scale, to the **attested card**: the vendor's card carries signed claims about *what it is* — the operator (whose deployment), the version (which build), the capabilities' implementation hint (their own tools, their own fleet access: the card says what they measure *with*) — and the signature is the HMAC stand-in over the shared secret (the honest note: production attestation is real key management and certificate chains; the season builds the *protocol shape* — the claims, the verification, the pinning — on the stand-in).

What the attestation buys: the **provenance of the provenance**. Their INFORMs carry their marks (`[vendor:tool:their_metrics]`) — and the attested card says *whose code* produced those marks: the postmortem's "the vendor's v1.3 measured host-7 at 96%" is a *fully attributed* claim — operator, version, tool, timestamp — where an unattested card gives "someone said 96%." The pricing (06-08's ladder) reads the whole chain: our direct measurement (1.0) > our specialist's retelling (0.7) > **the vendor's attested measurement (0.6 — the extra hop: their tool, their calibration, unknown to us)** > the vendor's *retelling* of their tool (0.5) — the ladder extended, the arbitration's weights updated, and the *cross-check delegation* triggered when the priced claim is load-bearing (§4.6).

### 4.5 The evidence hop, priced

The evidence law's extension, stated as protocol: **every INFORM from across the trust boundary carries the boundary hop in its marks** — the `provenance_depth` is part of the envelope's evidence structure (06-03's marks, versioned), and the receiver's shaper (06-02's ObservationShaper) prices the claim at the ladder's extended rung. The design's discipline: the *pricing is not distrust* — it is honesty about interpretation depth. Our specialist's retelling of *our* tool carries one interpretation we supervised; the vendor's measurement carries their toolchain end-to-end — the claim's weight reflects the chain's length, nothing personal.

The board's corollary (07-05): the vendor's entries into the open slots carry their priced confidence — and the *arbitration* (06-08) that follows reads the prices. The season's fixture: the vendor's saturation claim (attested, 0.6-priced) versus our diagnostics' direct measurement (1.0-priced) — the conflict resolves toward ours, and the *vendor's* claim is visible in the lineage (not deleted, not ignored: priced — the honest-pricing doctrine, 06-07's quarantine logic, applied across the boundary).

### 4.6 The claim-verification layers

The chapter's core gap (2610.39109's): the channel authenticates, the claim does not. Three layers, each closing part of the gap:

1. **The evidence hop** (§4.5): the claim's *epistemics* are priced — a priced claim is a claim whose trust the *system* accounts for (the arbitration, the planning) rather than the operator's gut.
2. **The two-record check**: their fleet-affecting claims ("the restart succeeded", "host-7 is healthy") join against the fleet's own records — the vendor's assertion is *checked against the arbiter* (the same doctrine 07-04 used for crash recovery: the effect's independent record). Their claim that disagrees with the fleet is a *visible* disagreement (the 07-06 merge's number: `chain_merge_disagreements` — the metric's trust-boundary extension).
3. **The cross-check delegation**: where a load-bearing claim is theirs alone (no independent record exists — their *diagnosis*, their *assessment*), we delegate a *second, independent* verification: our own specialist (or a second vendor — the season's fixture uses ours) re-derives or samples the claim. The cost is the verifier's run; the benefit is the steered/adversarial difference *caught in the act*: an honest vendor's claim survives the cross-check (the two agree — confidence rises); a lazy or lying one does not (the disagreement is the alarm, the ledger's calibration entry for the vendor is factored, and the *next* claim's price reflects the history — 06-08's calibration ledger, now with vendor entries).

The residue, stated honestly: **the word-of-the-sender remains** for claims we cannot independently check (their internal state, their reasoning's honesty) — and the design's response is the residue's *pricing* (the claims we cannot check are the claims with the lowest weight, and the decisions that depend on them are the decisions that escalate to the human). The trust boundary's final control is not technological: it is the *honest statement of what is uncheckable* — the doctrine 07-12 states as the season's last law.

## 5. Fundamental Concepts

- **The law's inversion** — bound-ours vs. verify-theirs; the steered/adversarial difference; the under-defense of carrying only in-process controls across trust.
- **The verified card** — fetch, validate (against our requirements), pin (the changing card is an event); the `security` field as a demand on us; the contract's added claims (attestation, the scope ceiling, the evidence policy).
- **The per-party token** — our mint, their fewer scopes (least privilege, A2); the header-carried credentials (A1: never in the payload); the in-task secondary credential (we obtain, we supply, the elevation expires — never the reverse).
- **The attested card** — the signed what-it-is claims (operator, version, toolchain): the provenance of the provenance; the simplified deployment ancestry from the verified literature.
- **The evidence hop** — their marks, the extended provenance ladder (1.0 / 0.7 / 0.6 / 0.5); the pricing as honesty about interpretation depth, not distrust.
- **The claim-verification layers** — the evidence hop, the two-record check, the cross-check delegation; the word-of-the-sender residue and its honest pricing.
- **The vendor's calibration entry** — 06-08's ledger with vendor rows: the claims' history factored into the next claim's price.
- **The simulated-adversary design** — our own process playing another owner: the machinery real, the adversary controlled, every artifact saying so.

## 6. Technical Architecture

```
  ┌── OUR SIDE (the trust we control) ─────────────────────────────────┐
  │ supervisor · our specialists · the board server · our chain       │
  │ the vendor-client: the card verifier (fetch/validate/pin) ·        │
  │ the per-party token mint (fewer scopes) · the claim-verification   │
  │ layers (the hop's pricing · the two-record check · the cross-check  │
  │ delegation) · the vendor's calibration entry                       │
  └──────┬─────────────────────────────────────────────────────────────┘
         │ loopback HTTP (07-02's transport; T4-T6's shape)
         │ Authorization: Bearer vendor-token     ← A1: the identity is
         │ (NEVER an identity field in the payload)    the HEADER's job
         ▼
  ┌── THEIR SIDE (the other owner — OUR OWN PROCESS, honestly stated) ─┐
  │ the vendor agent: its server (authenticate every request: 401/403)│
  │ its card (the attested claims: operator, version, toolchain)      │
  │ its tools (THEIR fleet access: their marks) · its chain (theirs)  │
  │ its scopes: fleet:read ONLY (our mint; the write NEVER crosses)   │
  └────────────────────────────────────────────────────────────────────┘
  the law: on our side, we VERIFY THEIR CLAIMS (the card, the token's
  use, the evidence hop, the cross-check); on their side, they
  AUTHENTICATE OUR REQUESTS (A1's model, symmetric) — the boundary's
  two directions, both honest
```

## 7. Internal Execution Details

- **The card's pinning is config, not cache**: the first contact writes the card's hash into the season's config (the human's review is the pinning act); every subsequent fetch compares — a mismatch is the refusal *plus* the audit event (the changed-card event the battery scripts). The card is a contract; contracts change by amendment, not by drift.
- **The vendor's token never enters our envelope code**: the token lives in the vendor-client's transport layer (the header injection at the HTTP send), and the payloads we construct carry no identity fields — A1's rule enforced by construction (the same "payload is data" doctrine from 06-03, now at the trust scale).
- **The cross-check delegation is a normal delegation** (06-02's envelope, our specialist as the verifier) — not a special path: the verification is the evaluator-optimizer pattern, expressed in the season's own machinery, and the cross-check's receipt joins the arbitration's evidence (the two claims, priced, in the conflict's lineage — the vendor's priced claim + our verification, the weights decide).
- **The vendor's chain merges by the same 07-06 discipline** (the citations join: their task IDs cited by our delegation records) — with the honest note: *their* chain is theirs (we receive the records they choose to share — the merge's verification checks the *shared* records' citations, and the residue — what they did not share — is the word-of-the-sender, priced in the attestation's rung).

## 8. Diagrams

### 8.1 The provenance ladder, extended across trust

```
  our direct measurement        [tool:our_metrics]         price 1.0
  our specialist's retelling    [retold:our tool]           price 0.7
  ──────────── the trust boundary ─────────────
  the vendor's ATTESTED         [vendor:tool:their_m       price 0.6
    measurement                  easured] (the attested card:
                                operator, version, toolchain)
  the vendor's retelling of      [retold:their tool]         price 0.5
    their own tool

  the arbitration reads the whole chain: our 1.0 outranks their
  0.6 on the same conflict — the RESOLUTION TENDS TOWARD OUR OWN
  EVIDENCE, and their claim stays visible in the lineage (priced,
  not deleted) — the honest-pricing doctrine across the boundary
```

### 8.2 The claim-verification layers

```
  the vendor's claim: "host-7 is healthy; saturation resolved"
       │
       ▼ LAYER 1: the evidence hop — the marks price it (0.6):
       │   the arbitration and the planning account for the trust
       ▼ LAYER 2: the two-record check — the claim is
       │   fleet-affecting: the fleet's own records answer
       │   ("healthy"? the simulator says: state=failed —
       │    the DISAGREEMENT fires: the merge's number, the alarm)
       ▼ LAYER 3: the cross-check delegation — the claim is
           load-bearing and theirs alone: our specialist re-derives
           (one measurement run); the two claims, priced, enter the
           arbitration — the vendor's ledger entry factors the loss,
           and the NEXT claim's price reflects the history
```

### 8.3 The secondary-credential flow (the confused deputy, closed)

```
  the vendor's task: input_required("I need restart authority to finish")
       │ our side: the human's consent is obtained OUT-OF-BAND
       │ (the approval gate — 06-02's, now the elevation's source)
       ▼ the supply: the secondary credential rides the HEADER channel
       │ (the per-task, per-consent elevation; the expiry stated)
       ▼ the vendor's elevated action executes — ONE task, ONE consent
       ▼ the expiry: the vendor returns to the read-only floor
  NEVER the reverse: the vendor never holds standing authority;
  the boundary's rule — elevation is borrowed, not owned
```

## 9. Code Examples

### 9.1 The card verification and the pin

```python
"""card.py — the Agent Card as a verified contract (fetch, validate,
pin) — the trust boundary's first message."""
from __future__ import annotations

import hashlib
from typing import Any

from pydantic import BaseModel, Field


class AgentCard(BaseModel):
    name: str
    version: str
    operator: str                        # the attested what-it-is claims
    skills: tuple[dict[str, Any], ...]
    security: tuple[str, ...] = Field(default_factory=tuple,
        description="The auth schemes the vendor REQUIRES of us (A1).")
    evidence_policy: str = "vendor-hop"  # our contract's required claim


def card_hash(card: dict) -> str:
    return hashlib.sha256(
        __import__("json").dumps(card, sort_keys=True).encode()).hexdigest()[:16]


def verify_card(fetched: dict, *, pinned: str | None,
                required_skills: set[str],
                our_auth_support: set[str]) -> dict:
    """The contract review: validate against OUR requirements, check
    the pin (a changed card is an EVENT, not a surprise)."""
    card = AgentCard.model_validate(fetched)
    # 1. the skills we need are declared
    declared = {s.get("name", "") for s in card.skills}
    missing = required_skills - declared
    assert not missing, f"the card overclaims/under-delivers: {missing}"
    # 2. the auth they require, we support (A1: the card's demand on us)
    their_schemes = set(card.security) or {"bearer"}
    assert their_schemes & our_auth_support, (
        f"cannot authenticate to {card.name}: needs {their_schemes}")
    # 3. the pin: the changing card is refused until re-pinned
    h = card_hash(fetched)
    if pinned is not None and h != pinned:
        return {"ok": False, "reason": "CARD CHANGED — the hash differs "
                f"from the pinned {pinned}: re-pin by human review",
                "hash": h}
    return {"ok": True, "card": card, "hash": h,
            "attestation": f"{card.operator}/{card.name}@{card.version}"}


# the vendor's honest card (the project's own process, playing the role)
VENDOR_CARD = {
    "name": "vendor-diagnostics", "version": "1.3",
    "operator": "acme-vendor",
    "skills": [{"name": "check_fleet_health"},
               {"name": "measure_host"}],
    "security": ["bearer"],
    "evidence_policy": "vendor-hop",
}

result = verify_card(VENDOR_CARD, pinned=None,
                     required_skills={"check_fleet_health"},
                     our_auth_support={"bearer"})
assert result["ok"]
print(f"the card verified: {result['attestation']} (hash {result['hash']})")

# the changing card: the battery's fixture
CHANGED = dict(VENDOR_CARD, version="9.9", operator="unknown")
outcome = verify_card(CHANGED, pinned=result["hash"],
                     required_skills={"check_fleet_health"},
                     our_auth_support={"bearer"})
assert not outcome["ok"] and "CHANGED" in outcome["reason"]
print(f"the changed card REFUSED: {outcome['reason'][:60]}...")
```

### 9.2 The claim pricing and the cross-check

```python
"""claims.py — the evidence hop's pricing + the three verification
layers (the chapter's core, as code)."""
from __future__ import annotations

from enum import Enum


class Provenance(str, Enum):
    OUR_DIRECT = "our_direct"        # price 1.0
    OUR_RETOLD = "our_retold"        # price 0.7
    VENDOR_ATTESTED = "vendor_attested"  # price 0.6 (the extra hop)
    VENDOR_RETOLD = "vendor_retold"  # price 0.5


PRICE = {Provenance.OUR_DIRECT: 1.0, Provenance.OUR_RETOLD: 0.7,
         Provenance.VENDOR_ATTESTED: 0.6, Provenance.VENDOR_RETOLD: 0.5}


def price_claim(evidence: list[str]) -> float:
    """The hop's arithmetic: the deepest provenance in the marks."""
    if any(m.startswith("[vendor:") and "tool:" in m for m in evidence):
        return PRICE[Provenance.VENDOR_ATTESTED]
    if any(m.startswith("retold:vendor") for m in evidence):
        return PRICE[Provenance.VENDOR_RETOLD]
    if any(m.startswith("retold:") for m in evidence):
        return PRICE[Provenance.OUR_RETOLD]
    return PRICE[Provenance.OUR_DIRECT]


def two_record_check(claim: str, fleet_records: list[dict]) -> dict:
    """Layer 2: the fleet-affecting claim vs. the independent record."""
    # the fixture: the vendor claims healthy; the fleet says failed
    fleet_state = next((r for r in fleet_records
                        if r.get("service") == "payment-service"), {})
    agrees = (fleet_state.get("state") == "active") == ("healthy" in claim)
    return {"agrees": agrees,
            "alarm": not agrees,      # the merge's disagreement number
            "fleet_says": fleet_state.get("state")}


def cross_check_delegation(claim: str, our_measurement: str) -> dict:
    """Layer 3: the load-bearing, theirs-alone claim — our independent
    verifier re-derives; the arbitration takes both, priced."""
    agrees = (claim.split()[2] == our_measurement.split()[2])  # the fixture
    return {"verdict": "confirmed" if agrees else "disagreement",
            "vendor_price": PRICE[Provenance.VENDOR_ATTESTED],
            "our_price": PRICE[Provenance.OUR_DIRECT],
            "ledger_entry": ("vendor+confidence" if agrees
                             else "vendor-discount-factored")}


# the fixture: the vendor's claim vs. our verification
fleet = [{"service": "payment-service", "state": "failed"}]
layer2 = two_record_check("host-7 is healthy; saturation resolved", fleet)
assert layer2["alarm"], "the two-record disagreement fires"
print(f"LAYER 2: {layer2}")
layer3 = cross_check_delegation("host-7 is healthy resolved",
                                "host-7 saturation at 96 unresolved")
print(f"LAYER 3: {layer3['verdict']} — the ledger: {layer3['ledger_entry']}")
```

*(The lab deploys the vendor (our own loopback process, honestly stated): the card flow, the token's header channel, the claim layers, and the vendor's board entries priced — `labs/season-07/lab-07-07-trust-boundaries.ipynb`.)*

## 10. Practical Engineering Scenarios

1. **The card that changed.** The vendor ships v1.4 mid-quarter: new skills, a new auth scheme. The un-pinned client absorbs it silently — and the new "measure_host_v2" skill's claims enter the arbitration at the *old* pricing, unreviewed. The pinned client refuses: the changed-card event lands in the audit, the human reviews (the new skill's evidence policy, the new scheme's support), re-pins — and the *amendment* is a record, not a drift. The scenario is the supply-chain discipline at the agent boundary: **the card is a contract; contracts change by amendment.**
2. **The honest vendor's bad day.** The vendor's agent reports host-7 healthy — an honest bug (their stale cache). The layers catch it without accusing: the two-record check fires (the fleet says failed), the cross-check confirms our measurement, and the *ledger* factors the loss into their next claim's price — the vendor's calibration entry reads "disagreement (bug-class: stale-cache)" — and three incidents later, their honest recovery *earns* the price back. The scenario is the doctrine's fairness: adversarial and buggy look identical from outside, the layers treat them identically, and the ledger tells the difference over time.
3. **The elevated task.** The vendor's remediation-adjacent skill needs write authority for one task. The flow: their `input_required` crosses, our approval gate asks the human, the secondary credential rides the header (per-task, per-consent, expiring), the action executes, the elevation expires. The postmortem reads: the write happened once (the fleet's count), the vendor's token *never* held standing authority (the mint's record), and the consent's delegation ID links the whole chain. The confused deputy, closed at org scale — the scenario is 07-08's centerpiece, previewed.
4. **The word-of-the-sender residue.** The vendor's post-incident summary asserts "our internal retry logic resolved the transient" — a claim about *their* internals we cannot check (no fleet effect, no board entry, no independent record). The design's honest answer: the claim is received, *priced at the floor* (the residue's rung), and the decision that depended on it (the incident's "transient" classification) *carries the caveat in the fold* — the `TeamResult`'s caveats field names the uncheckable, and the human sees it. The scenario is the chapter's honesty made operational: the uncheckable is not ignored — it is *labeled*.

## 11. Common Mistakes

- **Treating the trust boundary like a process boundary.** "It's just their process" — the under-defense: the peer's failures include the principal's (buggy/lazy/adversarial), and the controls that bound our steered agent do nothing about their side. The inversion is the design: verify their claims, price their evidence, check their effects — the machinery this chapter builds.
- **Trusting the card on first fetch.** The un-pinned card is the vendor's self-description, unverified: the overclaiming skills, the "helpful" auth scheme that leaks, the capabilities that change without notice. The pin makes the first contact a *review*, and the changes *events* — the supply-chain discipline applied to the agent boundary.
- **The payload-carried identity.** The token in the envelope's payload (A1's violation, done "for convenience"): the transport layer is the identity layer — the header channel is authenticated end-to-end, the payload is data anyone could have constructed. The vendor's *server* enforcing A1 (authenticate the header, ignore the payload's claims) is half the rule; *our client's* construction (no identity fields in the payloads) is the other half.
- **The standing elevation.** "We'll give them the write scope for the quarter to avoid the approval friction" — the confused deputy's open door: the vendor's steered-or-adversarial moment becomes *our* fleet write with *their* authority. The per-task, per-consent, expiring elevation is the ONLY form — and the expiry's return to the read-only floor is audited like every other transition.
- **Unpriced vendor evidence.** Their marks treated as ours ("they measured it, it's measured"): the hop is one full interpretation chain we did not supervise — their toolchain, their calibration, their bugs. The pricing is not distrust; it is arithmetic about depth — and the arbitration that ignores it is the arbitration that a fluent vendor can steer.

## 12. Security Implications

1. **The claim-verification gap is the trust boundary's central security fact.** The channel authenticates; the claim does not (the verified literature's framing) — and the three layers (price, check, cross-verify) close what closable: the epistemics, the effects, the load-bearing judgments. The residue is *labeled*, and the labeling is the last control: an uncheckable claim that silently steers a decision is an attack surface; one that carries its floor-price and its caveat into the fold is a *managed* risk.
2. **The vendor's calibration entry is a slow-burn defense.** The ledger with vendor rows converts their history into their next claim's price — and its own integrity is the 06-08 doctrine's (poisoning a vendor's entry to discount an honest competitor is the inverse attack; the citation rule catches it — the ledger's updates cite the conflicts verifiably).
3. **The pinning is a supply-chain control.** The changed card is the agent-boundary equivalent of the swapped dependency: the pin + the refusal + the human's re-review is the discipline that makes the vendor's *identity* an reviewed artifact, not an ambient assumption. The battery's changed-card test asserts the refusal; the audit's record is the amendment's trail.
4. **The simulated-adversary design is itself a security stance.** The labs' vendor is our own process — and the honesty is the point: the *machinery* is real (the card, the token, the layers), the adversary is controlled, and the student who knows the difference is the student who knows what the battery's vendor attacks *stand for*. The simulated boundary teaches the shape; the production boundary applies it to principals with real incentives — the gap between them is stated in every artifact that touches it.

## 13. Performance Considerations

- **The verification layers' costs are itemized**: the card's fetch+verify (once per contact — cached by the pin), the hop's pricing (arithmetic on the marks — free), the two-record check (the join — microseconds), and the *cross-check delegation* (the expensive one: a specialist's run, priced as any delegation — and triggered *only* for load-bearing, theirs-alone claims, the policy's filter). The lab's table: the layers' invocation rates per incident (a healthy vendor: mostly layer 1; a bad week: the cross-checks spike — the metric that says "verify more this week").
- **The vendor's board entries carry the pricing's benefit**: the arbitration that reads the extended ladder resolves vendor conflicts *toward our evidence* without a cross-check (the price did the work) — the cross-check is the escalation when the price alone does not decide. The economics: the pricing is free, the checking is priced, and the ladder keeps the priced path the common one.
- **The header channel adds no per-message cost beyond the transport's** (A1's model is the HTTP's own: the header injection is the send's line item) — and it *saves* the payload validation: no identity fields to validate, no spoofing surface in the payloads at all.
- **The secondary-credential flow's latency is the human's consent** — the same approval gate as any write (06-02), now with the boundary's ceremony (the elevation's audit records). The cost is the friction the security chose; the design's answer is the *per-task* form (one consent per elevation, not per message).

## 14. Engineering Trade-offs

| Decision | Left | Right |
|---|---|---|
| The card's trust | fetch → validate → pin (the amendment's trail) | trust on first fetch (the drift) |
| The vendor's scopes | read-only floor + per-task elevation | standing authority (the deputy's door) |
| The evidence | the extended ladder (the hop priced) | unpriced marks (the fluent vendor's lever) |
| The cross-check | policy-filtered (load-bearing, theirs-alone) | every claim (unpayable) or none (the gap stays open) |
| The residue | labeled in the fold (the caveat's field) | silently steered (the attack surface) |

## 15. Official References

- **A2A v1.0, Enterprise Features** (fetched and verified 2026-12-28): A1 — credentials in HTTP headers, never payloads; the card's `security` field; 401/403; A2 — per-skill scopes, least privilege (MUST), the in-task secondary credentials; A3 — opacity as the frame; TLS mandate (the production note the loopback simulates).
- **PCM: A Proof-Carrying Message Protocol for Verifiable Multi-Agent Communication** (arXiv 2610.39109, verified 2026-12-28): the claim-verification gap — the channel authenticates, the claim does not; the proof-carrying extension (the season's three layers, built from the same insight at the academy's scale).
- **Attesting Outputs and Delegation Ancestry in Multi-Agent AI Systems** (arXiv 2608.30387, verified 2026-12-28): the post-incident forensics across independently operated deployers — the attested card's lineage (simplified to the signed claims + the transport's identity).
- **Context Lineage Assurance for Non-Human Identities in Critical Multi-Agent Settings** (arXiv 2509.18415, verified 2026-12-28): the verifiable A2A interaction frame — the per-party identity discipline's literature anchor.
- **Season 07 lessons 07-02, 07-03** (repo): the HTTP transport (the boundary's dialect), the delivery semantics (the boundary's messages).
- **Season 06 lessons 06-02, 06-03, 06-05, 06-08** (repo): the delegation and the approval gate (the elevation's source), the marks and the opacity, the token partition (the mint's precedent), the provenance ladder (the extension).

## 16. Practical Exercises

The full set is in `exercises/exercise-07-07.md`: deploy the vendor (the loopback process, the honest note), run the card flow with the changed-card battery; mint the per-party token and drive the secondary-credential flow (the elevation, the expiry); script the three claim-verification layers on the honest-vendor and lying-vendor fixtures; and the residue-labeling exercise (the uncheckable claim's path into the fold's caveats).

## 17. Knowledge Review

1. The law's inversion, stated precisely — and the under-defense of carrying only in-process controls across trust.
2. The card's contract review: the three validations, the pin's meaning, and the changed card's treatment.
3. A1's rule: where does identity live, and how does *our client's construction* enforce it?
4. The attested card: what claims, what the attestation buys (the provenance of the provenance), and the honest stand-in note.
5. The extended provenance ladder's four rungs — and why is the pricing "honesty about depth," not distrust?
6. The three verification layers: what does each close, and what remains (the residue) — and how is the residue handled?
7. The secondary-credential flow: the direction of the authority's travel, and the confused deputy's closure.

## 18. Chapter Examination

Section A (5 points each):

1. The vendor's saturation claim disagrees with our measurement. Which layer fires first, and why is the *price* usually the only mechanism needed (the cross-check reserved)?
2. "We'll trust their card — they're a reputable vendor." Name the two attacks the pinning discipline stops, in supply-chain terms.

Section B (15 points):

3. Design the vendor-diagnostics integration end to end: the card's contract (our required claims), the token's mint (the scope ceiling, the header channel), the evidence policy (the hop's price in the contract), and the three layers' policy filter (which claims cross-check, which price, which escalate) — then walk one lying-vendor incident through every control and name the ledger's final entry.

*(The full quiz for this chapter is `assessments/season-07/quizzes/quiz-07-07.md`; the key is in `answer-keys/`.)*
