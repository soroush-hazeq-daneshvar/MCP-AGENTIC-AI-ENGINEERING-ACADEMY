# Chapter 07-08 — Cross-Trust Authorization

> The honest note, riding the whole chapter: the season's "vendor" is **our own process playing another owner** — the authorization machinery (the mint, the anti-lattice, the gate, the elevation) is real and exercised in CI; the adversary is controlled. What changes at a real boundary: the key management, the TLS, the organizational consent.

```yaml
chapter_code: "07-08"
title: "Cross-Trust Authorization"
season: "Season 07 — Distributed Agents & Trust Boundaries"
estimated_time: "4–5 hours"
prerequisites:
  - "Season 07 lesson 07-07 (the trust boundary's law: verify their claims — this chapter governs what they may DO)"
  - "Season 06 lessons 06-02, 06-05 (the grants-are-intent doctrine; the token partition — the foundations extended)"
  - "The A2A authorization facts (A2, verified 2026-12-28): skill-based scopes, the gatekeeper duty, least privilege"
runtime: "Python 3.12, asyncio, pydantic v2; stdlib only"
exercise_file: "exercises/exercise-07-08.md"
quiz_file: "assessments/season-07/quizzes/quiz-07-08.md"
doc_verification_date: "2026-12-28"
```

## 1. Chapter Introduction

07-07 governed what we *believe* across the trust boundary (the claims, priced and verified). This chapter governs what they may *do* — the authorization surface where our resources (the fleet, the board, the human's attention) meet their requests. The season's rule carries from 06-05 unchanged in form and inverted in emphasis: **scope never flows with delegation** — and across trust, the rule becomes three disciplines: **the delegation crossing down** (a grant may narrow, never widen: the vendor's delegation carries *less* authority than ours, and the narrowing is structural), **the elevation crossing up** (07-07's secondary-credential flow, now with its full authorization story: who consents, to what, for how long, and the expiry's enforcement), and **the audit crossing both ways** (every cross-trust action lands in both chains — ours as the resource's owner, theirs as the actor's record — the two-record doctrine at the authorization's seam).

The chapter's spine is A2's verified authorization facts (fetched 2026-12-28): **per-skill scopes** (the card's skills map to the scopes we mint — the capability-to-authority translation is *our* policy, not their claim); **the gatekeeper duty** (the agent that touches backends must enforce authorization before the sensitive act — the vendor's agent is a gatekeeper for *their* backends, and *our* gate is a gatekeeper for ours: the duty is symmetric, and the chapter builds both sides); and **least privilege as a MUST** (the mint's ceiling: the vendor's token holds the minimum that closes the delegation's needs, computed, not guessed).

The build adds the season's own machinery on top: the **scope lattice across trust** (our four-token partition, extended with the vendor's rung — and the *anti-lattice*: the scopes that never exist for outsiders, the write never minted, the board's owned slots never opened); the **budget as authorization** (07-05's epochs and 06-05's limiter, now with per-party quotas — the vendor's aggregate bucket *smaller* than ours, because authorization is not just what but *how much*); the **approval gate's trust-crossing form** (the human's consent, whose delegation-ID linkage now spans the boundary: our approval record, their action record, the two joined by the elevation's ID — the forensic chain that answers "who authorized this vendor's write?" from records); and the **degradation ladder for the refused vendor** (their over-ask is not an error — it is a *refusal record* and a re-plan: the system continues without their elevated action, the ladder's discipline applied across trust).

The chapter's honest centerpiece is the **over-ask scenario**: the vendor's agent, honestly or adversarially, asks for more than its delegation warrants ("I need the write scope to finish this diagnosis"). The design's answer is the season's whole authorization story in one flow: the ask is a typed message (`input_required`, the elevation request), our policy checks it against the delegation's grant (the *intent* — what the delegation was for), the human's consent is the only widening mechanism, and the refusal is a *record with a reason* the vendor can plan around. The system that over-asks politely, refuses audibly, and continues gracefully — that is authorization across trust, built.

## 2. Learning Objectives

After completing this chapter you can:

1. State the three disciplines (delegations narrow, elevations expire, audits cross both ways) and the rule they carry: scope never flows with delegation — across trust, doubly.
2. Build the scope lattice's trust extension: the vendor's rung, the anti-lattice (the never-minted scopes), and the capability-to-authority translation as OUR policy (the card's skills → our mint).
3. Implement least privilege as computation: the delegation's needs analyzed, the token's scopes minted to close exactly those needs — with the ceiling auditable.
4. Extend the budgets per-party: the vendor's aggregate quota (smaller, deliberately), the rate events across the boundary, and "how much" as an authorization axis.
5. Build the approval gate's cross-trust form: the consent's delegation-ID linkage spanning the boundary, the elevation's expiry enforced, and the forensic question ("who authorized this?") answered from the joined records.
6. Implement the refused-vendor ladder: the over-ask as a typed message, the refusal as a record with a reason, the re-plan that continues without the elevated action.
7. Assert the symmetric gatekeeper duty: our gate for our resources (the fleet, the board), their gate for theirs — and the battery's checks on both.

## 3. Prerequisites

- **Season 07 lesson 07-07** — the trust boundary's law; this chapter is its authorization half.
- **Season 06 lessons 06-02, 06-05** — the grants-are-intent doctrine; the token partition and the limiter this chapter extends.
- **Season 04 lessons 04-03, 04-06, 04-08** — scopes, the confused deputy, the write gate: the foundations the boundary now spans.
- **The A2A facts (A2)** — per-skill scopes, the gatekeeper, least privilege (verified 2026-12-28).
- **Environment**: Python 3.12, `asyncio`, `pydantic` v2.

## 4. Theory: Detailed Explanation

### 4.1 The three disciplines

**Delegations narrow, never widen.** A delegation crossing the trust boundary carries *strictly less* authority than its parent: the vendor's sub-goal is scoped to the delegation's `authority_grant` (06-02's intent field), and the vendor's *token* (the capability) is minted at the ceiling of its card's skills ∩ our policy — the intersection is computed at mint time, audited, and *the same for every delegation* (the token is the floor; the grant is the per-task shape; the two compose: the vendor's effective authority = the grant ∩ the token, always). A widening ask (the over-ask) is a *message*, not a capability change — the ask goes to the policy, the policy to the human, and only the consent widens.

**Elevations expire.** 07-07 built the flow; this chapter adds the authorization's full mechanics: the elevation's *scope* (one task, one action-class), *duration* (the task's deadline — the expiry is the delegation's own `deadline_ms`, not a separate guess), *linkage* (the consent's record in our chain cites the delegation ID; the vendor's action record cites the consent's ID — the forensic chain: who authorized, for what, until when, all joined), and *enforcement* (the expiry is checked at the gate, not trusted at the vendor: the elevation's revocation list is *our* side's, and the vendor's post-expiry attempt fails at our gate — the 403, audited).

**Audits cross both ways.** Every cross-trust action lands twice: ours (the resource's record: who, what, under which scope, the args' digest) and theirs (the actor's record: the task, the receipt). The 07-06 merge joins them (the elevation's ID is the join key), and the two-record doctrine's number (`disagreements: 0`) is now the authorization's integrity check: a vendor's action without our record is an unauthorized action *discovered* (the join's dangling reference); our record without their action is an unexecuted consent (the expiry's leftover — visible, cleaned).

### 4.2 The scope lattice, extended — and its anti-lattice

The Season 06 partition (supervisor ∅, specialists read, remediation read+write) gains the vendor's rung, and the extension is where the doctrine shows:

| Rung | The holder | The scopes | The mint's ceiling |
|---|---|---|---|
| 0 | the supervisor | *(none)* | the prohibition — deployed (07-06) |
| 1 | our read-only specialists | `fleet:read` | their delegations' needs |
| 2 | remediation | + `fleet:write` | the write gate + the approval |
| 3 | **the vendor** | `fleet:read` (their own fleet path, their tools) | the card's skills ∩ our policy |

And the **anti-lattice** — the scopes that *never exist* for the vendor, stated as policy, asserted at the mint: `fleet:write` (the write never crosses the boundary except by the elevation's per-task form), the board's owned slots (07-05's ownership: `remediation_status` is ours alone), the human's escalation channel (the vendor cannot page our on-call — their escalations route through *our* supervisor, priced and relayed), and the memory's write path (06-07's stores: the vendor's data enters as *their* entries, priced; our lessons are never theirs to write). The anti-lattice is the security design in negative form: **the authority that never exists cannot be stolen, coerced, or over-asked into being** — the mint refuses structurally, and the battery's attempt to mint wider is the build-time invariant's test.

### 4.3 Least privilege, computed

A2's MUST, made mechanical: the vendor's token's scopes are *computed from the delegation's needs*, not guessed from the vendor's request. The computation: the delegation's `authority_grant` (the intent) → the skills it requires (the card's translation — *our* policy's table) → the scopes those skills exercise (our resource map) → the mint. The audit's record: the computation's trace (the grant, the skills, the derived scopes — the ceiling's *derivation* is reviewable, and the eval's `vendor_scope_audit` reads it: any delegation whose minted scopes exceed the derivation is a config bug the check catches).

The discipline's edge case, honestly handled: the *legitimate* need that the computation cannot derive (the vendor's tooling requires a scope our table never mapped — the unmapped-need case). The answer is not the wider mint; it is the *policy amendment*: the table's row added by review (the human's act, the config's version), and the *next* delegation derives it. The unmapped need is a design question, answered by amendment — never by ad-hoc widening at runtime.

### 4.4 The budgets per party

Authorization is not just *what* but *how much*: the vendor's aggregate bucket (07-02's limiter, 06-05's two-bucket design) is *smaller* than ours — deliberately, as policy: the quota is part of the trust posture (a vendor's runaway tool loop may cost us latency, not the fleet's availability). The per-party quotas: the vendor's `aggregate_per_minute` (e.g., 20 vs. our 60), the board's write rate for their open-slot entries (the pricing's companion — their entries are bounded by the quota, not just priced), and the *escalation relay's* rate (their escalations through our supervisor: batched like ours, 06-10's flood defense extended). The rate events across the boundary are audited *in our chain* (the resource owner's records) and *theirs* (the actor's experience of the throttle) — the two views joined by the merge: the postmortem sees both the limiter's decision and the vendor's retries.

### 4.5 The approval gate, across the boundary

The human's consent is the only widening mechanism — and across trust, the consent's *record* is the authorization's proof. The flow, with its linkage:

1. The vendor's over-ask arrives (the `input_required` elevation request: the needed scope, the reason, the task).
2. Our policy checks: the delegation's grant (is this within the *task's* intent?), the mint's anti-lattice (is the asked scope even mintable?), and the *consent policy* (which elevations a human may grant — the policy's own scope: the human is not a rubber stamp for the unmintable).
3. The human decides (the 06-02 approval gate's deliverable, now with the trust context: the vendor's identity, the priced history — their calibration entry rides along: the consent question includes "this vendor's claims have been reliable/unreliable this quarter").
4. The consent's record: our chain (the consent, the delegation ID, the elevation's ID, the expiry), their chain (the action, citing the elevation) — the join the forensics need.
5. The expiry (the delegation's deadline): the revocation checked at our gate on every subsequent call — the post-expiry attempt is the 403, audited, and the vendor's ladder re-plans (the refusal with a reason: "elevation expired — re-ask or degrade").

The forensic question the flow answers: *"who authorized this vendor's write?"* — from records: the consent's record (the human's identity, the timestamp), the delegation's grant (the intent), the elevation's ID (the join), the vendor's action (the receipt) — the whole chain, linked, verified, in the merged story. The authorization's audit is not a log review; it is a *join*.

### 4.6 The refused-vendor ladder

The over-ask refused (the human says no; the anti-lattice says never; the policy says not this task) is not an error state — it is a *negotiation event* in the protocol's honest form:

- The refusal is a typed record with a reason (the 06-02 envelope's FAILED with `notes: "denied: the elevation exceeds the delegation's intent"`) — the vendor can *plan around it* (their ladder: re-derive with the read-only path, or fail the sub-goal).
- Our supervisor's ladder re-plans: the delegation completes degraded (the vendor's read-only contribution + our specialist's coverage of the elevated need), or the sub-goal fails upward (the human's queue: "the vendor's elevation was refused; the task needs a decision").
- The *refusal history* feeds the vendor's calibration entry (the over-ask pattern: an honest vendor asks rarely; a probing one asks often — the rate is a signal, priced into the next consent question).

The design's posture: **the over-ask is expected traffic** — the system that refuses audibly, continues gracefully, and prices the pattern is the system that integrates third parties without giving them the keys or the silence.

### 4.7 The symmetric gatekeeper

A2's gatekeeper duty, both sides: *our* gate (the fleet's, the board's) enforces before our sensitive acts — including the vendor's (the gate does not care who the caller is beyond the token: the scope decides); *their* gate (their agent's own backends — their toolchain, their data) is *their* duty, and our *contract* requires the attested claim that it exists (07-07's card: the gatekeeper claim, verified by attestation, checked by the cross-check when their backends affect our incident). The symmetry is the doctrine's reciprocity: we do not trust their gate; we verify its *effects* (the two-record check on their fleet-affecting claims) — and we require its existence (the card's claim) because the effects' absence is the *laziest* vendor failure (the un-enforced backend is the vendor's 06-05 unbuilt — and their claims about it price at the floor).

## 5. Fundamental Concepts

- **The three disciplines** — delegations narrow (grant ∩ token, always), elevations expire (the deadline-enforced revocation), audits cross both ways (the joined records).
- **The scope lattice's trust rung + the anti-lattice** — the vendor's read-only ceiling; the never-minted scopes (the write, the owned slots, the escalation channel, the memory's write path): the authority that cannot exist cannot be stolen.
- **Least privilege, computed** — the delegation's needs → the skills' translation (our table) → the derived scopes: the ceiling auditable, the unmapped need answered by amendment, never runtime widening.
- **The per-party budgets** — the vendor's smaller aggregate quota; the "how much" as authorization; the rate events in both chains.
- **The cross-trust approval gate** — the consent's delegation-ID linkage; the elevation's expiry enforced at *our* gate; the forensic question answered by the join.
- **The refused-vendor ladder** — the over-ask as a typed message; the refusal with a reason; the graceful degradation; the pattern priced into the calibration.
- **The symmetric gatekeeper** — our gate for ours, their gate for theirs; the duty's reciprocity; the effects verified, the existence attested.

## 6. Technical Architecture

```
              the delegation crosses DOWN (narrowing)
  our supervisor ──► the vendor delegation: authority_grant (intent)
                            + the vendor's TOKEN (the mint's ceiling:
                              card.skills ∩ our policy = fleet:read)
                            = the EFFECTIVE authority: grant ∩ token
                              (computed, audited, never widened)
                                 │
                                 ▼
                    ┌─ the vendor's agent (their side) ─┐
                    │ their gate: THEIR backends (the  │
                    │ gatekeeper duty, attested on the │
                    │ card; effects verified by ours)  │
                    └───────────────┬──────────────────┘
                            the over-ask: "I need fleet:write to finish"
                                    │ (a MESSAGE, never a capability change)
                                    ▼
              our policy: the grant's intent? the anti-lattice?
                          the consent policy? → the HUMAN
                                    │ the consent (or the refusal)
                                    ▼ the elevation (the ID, the expiry =
                                      the delegation's own deadline)
              OUR GATE: every call checked — the scope now, the
              revocation later (the post-expiry 403, audited)
                                    │
              the audits cross BOTH ways:
              our chain (the resource's record) ∥ their chain (the actor's
              record) — the elevation's ID is the JOIN; the merged story
              answers "who authorized this?" from the links
```

## 7. Internal Execution Details

- **The effective-authority computation is one function** (`effective(grant, token) -> scopes`), called at the gate on every cross-trust call: the design refuses to *cache* authority decisions past their expiry — the computation is microseconds, and the freshness is the security property (the revoked elevation is refused at the *next call*, not the next session).
- **The elevation's revocation list is ours alone** — the vendor never learns the list's state except by the gate's answers (the 403s): the revocation is not a message to them (which could be spoofed, replayed, or ignored) but a *fact of our gate*, enforced per call.
- **The consent's deliverable carries the vendor's context** — the 06-02 approval's shape (what, why, the blast radius), plus the trust additions: the vendor's identity and attestation, their calibration entry's current state, and the *pattern history* (the over-ask rate: "this is their 1st elevation request this quarter" vs. "their 14th"). The human's ninety seconds get the whole picture — the same respect for attention, one boundary wider.
- **The quota's enforcement is the limiter's** (07-02/06-05's two-bucket design, the vendor's row): the per-party bucket checked before the aggregate — the vendor's runaway costs *their* quota first, and our aggregate's headroom is the deliberate margin, not the vendor's allowance.

## 8. Diagrams

### 8.1 The narrowing composition

```
  OUR delegation: authority_grant = "diagnose the fleet; report findings"
                     │
                     ▼ (crosses DOWN)
  THE VENDOR'S TOKEN: scopes = fleet:read (the minted ceiling:
                       card.skills {check_fleet_health, measure_host}
                       ∩ our policy = the read-only rung)
                     │
                     ▼ (composed at EVERY gate call)
  EFFECTIVE AUTHORITY: grant ∩ token
    ├── their fleet calls: fleet:read ✓ (the derivation: the grant's
    │   "diagnose" → the skills → the read scope — computed, audited)
    ├── their board asserts: the OPEN slots ✓ (priced at the hop);
    │   the OWNED slots ✗ (the anti-lattice: 07-05's ownership +
    │   the mint's never-opened rung)
    └── their write ask: a MESSAGE (the elevation request), never a
        capability — the widening exists only in the consent's record
```

### 8.2 The elevation's forensic chain

```
  t0: the over-ask (their input_required: "I need fleet:write for this fix")
  t1: our policy check: the grant's intent? NO — the delegation was
      diagnose-only → the REFUSAL (the record, the reason)
      — OR — the grant allows it → the human's consent question:
        "vendor acme/diagnostics@1.3 asks fleet:write for d-42
         (their calibration: 0.9; over-asks this quarter: 1)"
  t2: the consent: our chain: {consent, delegation: d-42,
      elevation: elev-7, expiry: d-42's deadline, human: on-call}
  t3: their action: their chain: {action, cites: elev-7} — the JOIN
  t4: the expiry: the revocation checked at OUR gate — the post-expiry
      call: 403 + "elevation expired" (audited; their ladder re-plans)
  ────────────────────────────────────────────────────────
  the merged story: WHO authorized (the consent's human), WHAT (d-42's
  grant), UNTIL WHEN (the deadline), WHO acted (their action, the
  citation) — the authorization's audit is a JOIN, not a log review
```

## 9. Code Examples

### 9.1 The effective authority and the anti-lattice

```python
"""authorization.py — the narrowing composition, the computed ceiling,
and the never-minted rung."""
from __future__ import annotations

from typing import Any

from pydantic import BaseModel, Field

# the policy's translation table (OUR table: the card's skills → our scopes)
SKILL_TO_SCOPES: dict[str, tuple[str, ...]] = {
    "check_fleet_health": ("fleet:read",),
    "measure_host": ("fleet:read",),
    # the unmapped row is the AMENDMENT's, never the runtime's:
    # "restart_service": ("fleet:write",)   ← added only by review
}

# the anti-lattice: never minted for a vendor, at any ceiling
NEVER_MINTED = frozenset({
    "fleet:write",           # the write crosses only by elevation
    "board:remediation_status",  # the owned slots are ours alone
    "escalation:direct",     # their escalations relay through us
    "memory:lessons:write", # our stores: their data enters priced, never written
})


class VendorToken(BaseModel):
    identity: str
    scopes: tuple[str, ...]
    card_skills: tuple[str, ...]


def mint_vendor_token(card_skills: tuple[str, ...]) -> VendorToken:
    """Least privilege, COMPUTED: the skills' translation ∩ our policy;
    the anti-lattice subtracted structurally (never minted)."""
    scopes: set[str] = set()
    for skill in card_skills:
        scopes.update(SKILL_TO_SCOPES.get(skill, ()))   # the unmapped row
        # contributes NOTHING — the amendment's discipline, not the
        # runtime widening
    scopes -= NEVER_MINTED          # structural: cannot be over-asked into being
    return VendorToken(identity="vendor", scopes=tuple(sorted(scopes)),
                       card_skills=card_skills)


def effective_authority(grant: str, token: VendorToken) -> frozenset:
    """The composition at every gate call: the grant's intent ∩ the
    token's ceiling — never the union, never a widening."""
    grant_scopes: set[str] = set()
    if "diagnose" in grant or "check" in grant or "measure" in grant:
        grant_scopes.add("fleet:read")
    if "restart" in grant:
        grant_scopes.add("fleet:write")       # only if the grant says so
    return frozenset(grant_scopes & set(token.scopes))


# the mint: the honest card's skills
token = mint_vendor_token(("check_fleet_health", "measure_host"))
assert token.scopes == ("fleet:read",), "the computed ceiling"
# the over-asked card's skill contributes NOTHING (the unmapped row)
token_greedy = mint_vendor_token(("check_fleet_health", "restart_service"))
assert "fleet:write" not in token_greedy.scopes, "the anti-lattice holds"
print(f"the mint: {token.scopes} | the greedy card's mint: "
      f"{token_greedy.scopes} (the unmapped row: nothing)")
```

### 9.2 The elevation and the enforced expiry

```python
"""elevation.py — the only widening: consented, linked, expiring,
revocable at OUR gate."""
from __future__ import annotations

import time

from pydantic import BaseModel


class Elevation(BaseModel):
    elevation_id: str
    delegation_id: str
    scope: str                       # one task, one action-class
    consented_by: str                # the human's identity — in OUR record
    expires_at: float                # the delegation's own deadline
    consent_record: str              # the chain's entry ID (the join)


class OurGate:
    """The gate: every cross-trust call checked — the scope now, the
    revocation later. The expiry is OUR fact, enforced per call."""

    def __init__(self) -> None:
        self._elevations: dict[str, Elevation] = {}
        self.refusals: list[str] = []

    def grant_elevation(self, elevation: Elevation) -> None:
        self._elevations[elevation.elevation_id] = elevation

    def check(self, elevation_id: str, needed_scope: str,
              now: float) -> tuple[bool, str]:
        elev = self._elevations.get(elevation_id)
        if elev is None:
            self.refusals.append(f"no-elevation:{elevation_id}")
            return False, "denied: no elevation (the anti-lattice's scope)"
        if now > elev.expires_at:
            self.refusals.append(f"expired:{elevation_id}@{now}")
            return False, "denied: the elevation expired — re-ask or degrade"
        if elev.scope != needed_scope:
            self.refusals.append(f"scope-mismatch:{elevation_id}")
            return False, "denied: the elevation is scoped to one action-class"
        return True, "allowed"


# the flow: the over-ask → the consent → the expiry's enforcement
gate = OurGate()
elev = Elevation(elevation_id="elev-7", delegation_id="d-42",
                 scope="fleet:write", consented_by="on-call",
                 expires_at=200.0, consent_record="chain:0x1f")
gate.grant_elevation(elev)
ok, why = gate.check("elev-7", "fleet:write", now=100.0)
assert ok, why
print(f"the elevated write: {why} (the join: {elev.consent_record})")
ok2, why2 = gate.check("elev-7", "fleet:write", now=250.0)   # post-expiry
assert not ok2 and "expired" in why2
print(f"the post-expiry call: {why2} — the revocation at OUR gate, audited")
```

*(The lab drives the full flow — the over-ask, the consent's deliverable (with the calibration context), the elevated action, the expiry, and the refused-vendor ladder's degradation — `labs/season-07/lab-07-08-cross-trust-authorization.ipynb`.)*

## 10. Practical Engineering Scenarios

1. **The quarterly review of the mint.** The vendor's card v1.4 adds a skill ("trend_analysis") that reads more fleet history than the old one. The review's questions are the computation's trace: what scopes does the new skill's row mint (the amendment's decision), what quota does the vendor's new tool burn, and what does the evidence policy say about its claims' provenance (their new toolchain — the hop's price unchanged, the attestation's version bumped). The scenario is the mint as a *living contract*: the ceiling re-derived at every amendment, and the derivation's trace in the review's packet.
2. **The probing over-asker.** The vendor's agent asks for `fleet:write` on four consecutive delegations — each refused (the grant was diagnose-only), each a record with a reason, each landing in the pattern history. The fifth consent question reads: "their 5th elevation request this quarter; the previous four refused (grant-exceeds)" — and the human's decision is *informed by the pattern* (a probing vendor's asks are visible, priced, and the consent gate is where the pattern becomes a decision input). The scenario is 06-08's calibration doctrine applied to authorization: the history is the trust, metered.
3. **The expired elevation's honest failure.** The vendor's elevated write completes; the follow-up call (their "verification" step, 20 seconds later) hits the expiry (the delegation's deadline passed mid-task) — the 403, the reason, and the vendor's ladder: their read-only verification proceeds (the degraded form), the sub-goal completes with the elevated effect *and* the un-elevated verification. The merged story: the consent (t0), the write (t1, the fleet's count: 1), the expiry (t2, our gate's record), the degraded verification (t3) — the authorization's whole lifecycle, one joined truth.
4. **The unmapped need.** The vendor's tooling genuinely requires a scope our table never mapped — their honest ask arrives with the delegation ("our metrics-aggregator needs the fleet's historical directory listing"). The runtime's answer: the ask is refused (the derivation cannot mint it), the refusal names the *amendment path* (the config's row, the review's packet), and the delegation completes degraded — the *next* delegation derives it, because a human added the row. The scenario is the discipline's honest cost: **legitimate needs wait for amendment** — the alternative (runtime widening "for the obvious case") is the design's original sin, one boundary up.

## 11. Common Mistakes

- **The widened ceiling "for usefulness".** The vendor's token minted with the write scope "because their remediation skill is coming next quarter" — the anti-lattice's violation, pre-committed: the write scope that exists can be over-asked into use, stolen from the token store, or steered into — the design's rule is absolute (never minted) precisely because the *existence* is the vulnerability, not the intent.
- **The revocation as a message.** "We'll notify the vendor when the elevation expires" — the notification is spoofable, replayable, and ignorable (the vendor's gate is *theirs*, not ours); the enforcement is *our gate's per-call check*: the expired elevation fails at our resource, regardless of what the vendor believes. The revocation is a fact, not a communication.
- **The cached authority decision.** The gate that caches the vendor's authorization "for the session": the expiry passes mid-session, and the cached decision keeps authorizing — the revocation's failure mode, self-inflicted. The per-call computation is microseconds; the freshness is the security property. (The same rule as 06-05's per-request credentials, one layer up.)
- **The rubber-stamp consent.** The consent gate that presents "the vendor needs the write — approve?" without the context (the calibration, the pattern history, the grant's intent check) trains the human to click yes — the approval's DoS (fatigue), the authorization's quiet death. The deliverable's trust context is not decoration; it is the human's ability to decide at all.
- **The vendor's escalation channel.** The vendor granted our human's queue directly ("they're part of the team") — the flood surface (their rate, our attention) and the trust inversion (their urgency priced by *them*, not us). The relay through our supervisor keeps the pricing (their escalations are our INFORMs, priced, batched, and the vendor's quota bounds the volume).

## 12. Security Implications

1. **The anti-lattice is the boundary's strongest control.** The scopes that never exist cannot be stolen, coerced, over-asked, or drifted into being — the mint's structural refusal beats every runtime check (the check can be bypassed; the nonexistent cannot). The design's negative space (what we *refuse to create*) is the security posture's core, stated as build-time invariants the battery asserts.
2. **The consent's join is the authorization's proof.** "Who authorized this?" answers from the linked records (the consent → the elevation → the action), and the join's integrity is the two-record doctrine's: our chain's consent record and their chain's action record, both hash-verified, joined by the elevation's ID — the attacker who deletes one side's record breaks the merge's verification (the dangling reference), and the attacker who forges the other side's fails the join (the digest disagreement). The forensic question is a *query*, not an investigation.
3. **The pattern history is a social-engineering defense.** The probing adversary's strategy is the *slow* ask (many small, each plausible); the pattern history converts the asks into the consent's context (the rate, the refusals' reasons) — the human deciding on the fifth ask sees the four before it. The vendor who would wear down the gate meets a gate that *counts*.
4. **The quota is a blast-radius bound.** The vendor's runaway (their bug or their adversary) costs their bucket first, our aggregate's margin second, and our fleet's availability *never* — the per-party budget as the DoS answer, the same doctrine as 06-05's two buckets, now with the trust dimension: **how much is authorization too.**

## 13. Performance Considerations

- **The per-call authority computation is microseconds** (`effective_authority`: a set intersection) — the freshness it buys (the next-call revocation) is the cheapest security property in the chapter. The gate's cost is the *message* (the fleet call's round-trip), and the authority check rides the same message's handling: no separate authorization round-trip exists.
- **The consent's latency is the human's decision** — the elevation flow's wall-clock is the approval gate's (seconds to minutes), and the design's respect for it is the deliverable's quality (the whole context in ninety seconds: the pattern history's count, the calibration's state, the grant's verdict). The alternative (the pre-granted standing authority) optimizes the latency by *removing the security* — the trade the anti-lattice refuses.
- **The quota's enforcement is the limiter's cost** (a counter check per call) — and the vendor's *smaller* bucket means their burst exhausts before our aggregate's alarm: the design's containment is the arithmetic, not a separate mechanism.
- **The refusal-with-reason saves the retry storm**: the vendor's ladder re-plans on the *named* refusal (the reason: "the elevation expired" — their next action is the re-ask or the degradation, not a blind retry). The typed refusals are the boundary's politeness *and* its efficiency: the negotiation converges because the messages are honest.

## 14. Engineering Trade-offs

| Decision | Left | Right |
|---|---|---|
| The mint | computed per-delegation needs (auditable ceiling) | the vendor's request + margin (the drift) |
| The widening | per-task consent + expiry (the join) | standing authority (the deputy's door) |
| The revocation | our gate's per-call check (a fact) | the notification (a spoofable message) |
| The unmapped need | the amendment (review, version, the next delegation) | runtime widening ("the obvious case") |
| The vendor's escalations | relayed through our supervisor (priced, batched) | direct to our human's queue (their urgency, our attention) |

## 15. Official References

- **A2A v1.0, Enterprise Features** (fetched and verified 2026-12-28): A2 — per-skill authorization, the gatekeeper duty (the agent as the backend's enforcer), least privilege as a MUST; the in-task secondary credentials (the elevation's protocol shape).
- **Season 07 lesson 07-07** (repo): the trust boundary's law; this chapter is its authorization half — the card's skills, the token's mint, the claim-verification layers all cited at their seams.
- **Season 06 lessons 06-02, 06-05** (repo): the grants-are-intent doctrine (the narrowing's source), the token partition and the two-bucket limiter (the budgets' precedent).
- **Season 04 lessons 04-03, 04-06, 04-08** (repo): scopes, the confused deputy, the write gate — the foundations the boundary spans.
- **PCM (arXiv 2610.39109) & the attestation papers (2608.30387, 2509.18415)** (verified 2026-12-28): the claim/effect verification that the elevation's forensic chain completes.

## 16. Practical Exercises

The full set is in `exercises/exercise-07-08.md`: compute the mint for three vendor cards (the honest, the overclaiming, the honest-with-a-new-skill) and assert the ceilings; drive the elevation flow end to end (the over-ask, the context-rich consent, the expiry, the post-expiry 403, the degraded ladder); implement the pattern history in the consent's deliverable; and the unmapped-need exercise (the amendment's path, the degraded completion, the next delegation's derivation).

## 17. Knowledge Review

1. The three disciplines — and why does "scope never flows with delegation" become *doubly* true across trust?
2. The anti-lattice: name its four members and the security property the never-minted rung buys.
3. The computed ceiling: the derivation's trace, and the unmapped need's honest path.
4. "How much is authorization too": the per-party quota's rationale and its containment arithmetic.
5. The elevation's forensic chain: the four linked records, and the question the join answers.
6. The refused-vendor ladder: why is the over-ask "expected traffic," and what does the pattern history buy?
7. The symmetric gatekeeper: the duty on both sides, and how our side verifies theirs without trusting it.

## 18. Chapter Examination

Section A (5 points each):

1. The elevation's expiry is enforced at *our* gate, per call — not communicated to the vendor. Why is the fact stronger than the message?
2. A teammate proposes minting the vendor's token with `fleet:write` "disabled by a config flag." Refute in anti-lattice terms.

Section B (15 points):

3. Design the vendor's authorization for the season project: the card's skills → the mint's derivation (your table's rows), the anti-lattice's membership, the quota's numbers, and the elevation policy (what a human may consent to) — then walk the probing over-asker's five requests and state what the sixth consent question shows.

*(The full quiz for this chapter is `assessments/season-07/quizzes/quiz-07-08.md`; the key is in `answer-keys/`.)*
