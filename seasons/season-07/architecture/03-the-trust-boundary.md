# Season 07 Architecture — 03: The Trust Boundary's Machinery

> Season 07 architecture reference · Companion lessons: 07-07 (the trust boundary), 07-08 (the authorization) · The A2A facts (A1–A3, verified 2026-12-28) · Season 06 anchors: the token partition (06-05), the provenance ladder (06-08)

## 1. What this document fixes

The trust boundary's shapes: the **verified card**, the **per-party token** (the mint, the header channel, the anti-lattice), the **claim-verification layers** (the priced hop, the two-record check, the cross-check), and the **expiring elevation** — the law's inversion (bound ours → verify theirs), built. The honest note rides the whole document: the season's "vendor" is our own process playing another owner; the machinery is real, the adversary is controlled.

## 2. The verified card

The card is a *contract*, not a trust gesture: fetched (over the boundary's HTTP), validated (the declared skills against our delegation's needs; the `security` schemes against our client's support; the attested what-it-is claims), and **pinned** (the hash in our config — the changing card is an *event*, the refusal until the human's re-review: the supply-chain discipline at the agent boundary). The overclaimer refuses at planning; the changer refuses at the pin; the honest card earns its seat.

## 3. The per-party token

- **The mint is computed**: the delegation's needs → the skills' translation (our table) → the derived scopes — the ceiling auditable in the derivation's trace. The unmapped need is refused with the *amendment path* named (the config's row, the review — never runtime widening).
- **The anti-lattice**: the never-minted rungs — `fleet:write`, the owned slots, the escalation channel, the memory's write path. The authority that cannot exist cannot be stolen, coerced, over-asked, or drifted into being.
- **The header channel (A1)**: the bearer credential in `Authorization`, never in the payload — and our client's construction has no identity fields at all. The vendor's server authenticates every request (401/403 per A1's model).

## 4. The claim-verification layers

The channel authenticates; the claim does not (the verified literature's gap). Three layers close the closable:

1. **The evidence hop**: their INFORMs carry their marks (`vendor:tool:...`), priced at the extended ladder's rung — ours 1.0 / our retold 0.7 / **their attested 0.6** / their retold 0.5. The pricing is arithmetic about interpretation depth, not distrust.
2. **The two-record check**: their fleet-affecting claims join against the fleet's own records — the disagreement is the alarm (the merge's metric).
3. **The cross-check delegation**: the load-bearing, theirs-alone claims re-derived by our specialist — the disagreement confirmed or refuted, the ledger updated.

**The residue** (the uncheckable: their internals) is *labeled* — floored, caveated in the fold — never silently steered.

## 5. The expiring elevation

The only widening: the consent's flow — the over-ask (a typed `input_required`), the policy checks (the grant's intent, the anti-lattice, the consent policy), the human's decision (the deliverable with the trust context: the attestation, the calibration, the pattern history), the elevation (the ID; the expiry = the delegation's own deadline), and the **enforcement at our gate, per call** (the revocation is a fact of the gate, not a message to them). The forensic chain: the consent → the elevation → the action → the effect's record — four linked records, one join, the question *"who authorized this?"* answered from the links.

## 6. The authorization's axes

**What** (the scopes: the computed mint, the anti-lattice's ceiling) and **how much** (the per-party budgets: the vendor's aggregate quota smaller than ours — the runaway costs their bucket, never our availability; the escalation relay batched). The pattern history prices the over-askers; the refused-vendor ladder degrades gracefully (the over-ask is expected traffic, refused audibly, continued honestly).

## 7. The reference shapes

```
  OUR SIDE                                  THEIR SIDE (our process,
  ─────────                                 honestly noted)
  the card verifier (fetch/validate/pin) ◄── the attested card
  the mint (the anti-lattice subtracted) ──► the per-party token
  the header channel (A1) ────────────────► Authorization: Bearer
  the claim layers:                        ◄── their INFORM (their marks)
    1. the hop's price (0.6)
    2. the two-record check (the fleet)
    3. the cross-check (our re-derivation)
  the elevation: the consent (ours) ──────► the elevated action
    └─ the expiry: OUR gate, per call ◄──── the post-expiry attempt (403)
  the join: consent → elevation → action → the fleet's record
```

## 8. What lives where (the chapter map)

The card, the mint, the layers, the elevation: 07-07/08's builds; the battery's peer branch (the lying vendor, the card attacks, the over-asker, the elevation abuse, the two-record lie): 07-09. The A2A facts (A1–A3) and the verified papers (PCM, the attestation papers) are the anchors in the reference sheet.
