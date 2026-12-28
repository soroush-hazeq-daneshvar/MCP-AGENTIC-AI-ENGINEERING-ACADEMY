# Chapter 07-12 — The Second Manifesto: Systems That Cross Boundaries

```yaml
chapter_code: "07-12"
title: "The Second Manifesto: Systems That Cross Boundaries"
season: "Season 07 — Distributed Agents & Trust Boundaries"
estimated_time: "3–4 hours"
prerequisites:
  - "Season 07 lessons 07-01..07-11 (the whole season — this chapter is its synthesis)"
  - "Season 06 lesson 06-12 (the first manifesto: the five doctrines this season extends)"
runtime: "Python 3.12; the manifesto is the season's argument, restated as doctrine"
exercise_file: "exercises/exercise-07-12.md"
quiz_file: "assessments/season-07/quizzes/quiz-07-12.md"
doc_verification_date: "2026-12-28"
```

## 1. Chapter Introduction

The season crossed the boundary and came back with the receipts. The contracts held (the reconciliation test, field by field), the controls proved (the battery's fourteen scenarios, CI-green), the vendor's seat opened honestly (the simulated adversary, stated everywhere) — and the season's lessons now deserve the form 05-10 and 06-12 established: **the doctrine, extracted** — the principles that made the boundary survivable, stated so they survive the details, each with its proof chapter, its absent-control attack, and its decay metric. The second manifesto is the first's continuation: the five doctrines of Season 06, each *extended* by what the boundary taught, plus the two doctrines the boundary added.

The extension's pattern, in one reading of the season: **typed seams** became *the wire's contracts* (the envelopes ride bytes now — the IDs, the correlation, the digests carrying the causality across); **the evidence law** became *the priced hop* (the trust boundary's extra rung: their marks, one interpretation deeper); **bounded coordination** became *the budgets per party* (the vendor's quota: how much is authorization too); **total records** became *the merged truth* (N chains, one story, the verification's zero); **measured change** became *audited learning* (the trajectory store, the gate, the PR doctrine — the quiet fix closed). And the two *new* doctrines the boundary itself contributed: **idempotence as a design** (the at-least-once world's discipline: the window, the terminal table, the write-ahead — crash and replay as normal inputs), and **trust as a protocol** (the verified card, the computed mint, the claim-verification layers — the law's inversion, built).

The chapter closes the season as every manifesto closes it: the honest limits that remain (the geographic latency this season's loopback never paid; the true Byzantine tolerance the battery's metadata inherits; the multi-tenant fleets the single-simulator fixture models; the weights the trajectory store's shape inherits), the production checklist v2 (Season 06's twelve questions plus the boundary's questions — the artifacts that answer them), and the send-off: the machinery you now own, raw, from the framing to the merge — and the standing invitation to distrust any platform that hides the boundary behind a "handled" checkbox.

## 2. Learning Objectives

After completing this chapter you can:

1. State the seven doctrines (the five extended + the two new), each with its proof chapter, its absent-control attack, and its decay metric.
2. Answer the production checklist v2: the first twelve questions, extended, plus the boundary's questions — each with its evidence artifact.
3. Name the honest limits that remain: the four the season's fixtures model but do not pay, and the inheritance each becomes.
4. Defend the no-framework doctrine at the boundary's scale: what the platforms hide (the delivery semantics, the merge, the pricing), and what building raw bought (the battery, the eval, the doctrine itself).
5. Read any distributed-agent platform or paper on the season's map: which pattern, which seam, which controls it needs.
6. Run the season's final review: the project's three commands, the battery's scope statement, the reconciliation — the system, audited by its own doctrine.

## 3. Prerequisites

- **Season 07 lessons 07-01..07-11** — the whole season; this chapter cites every one.
- **Season 06 lesson 06-12** — the first manifesto: the five doctrines this chapter extends.
- **Environment**: the project (`seasons/season-07/season-project/fleet-team-distributed/`) — the exercises run its three commands and read its artifacts.

## 4. Theory: Detailed Explanation

### 4.1 The seven doctrines

**Doctrine 1 — Typed seams (extended: the wire's contracts).** Every boundary in the system is a typed contract: the envelope's schema (06-03), the framing's rules (07-02: the delimiter, the length cap, the fail-loud corruption), the board's message classes (07-05), the card's verified fields (07-07). *The boundary's extension*: the types are now the *only* thing that crosses — the heap is gone, the bytes are the truth's carrier, and the contract that survived the serialization is the contract that was actually designed. **Proof**: the byte-identity test (07-02) — the same envelope through three transports, identical bytes. **Attack**: the framing violation (the stdout pollutant, the never-newline flood) — the untyped wire is the corruption's open door. **Decay metric**: the codec's rejection rate (the malformed frames per window — nonzero means a peer is misbehaving; *silent* means the guard is gone).

**Doctrine 2 — The evidence law (extended: the priced hop).** No unevidenced claim crosses a seam (06-03/04/07), and across the *trust* boundary the evidence carries its depth: their marks, their toolchain, one interpretation we did not supervise — priced (07-07's ladder: 1.0/0.7/0.6/0.5). *The extension's honesty*: the pricing is arithmetic about depth, not distrust — the vendor's *attested* measurement outranks their retelling, and ours outranks both, and the arbitration reads the whole chain. **Proof**: the lying-vendor walk (07-09) — the claim priced, checked, cross-verified, ledgered. **Attack**: the fluent vendor's unpriced marks ("they measured it, it's measured") — the trust that skips the ladder is the trust a fluent liar steers. **Decay metric**: the vendor calibration's trend (the factor's drift; the pattern history's over-ask rate).

**Doctrine 3 — Bounded coordination (extended: the budgets per party).** Everything that coordinates gets a grant (06-05/06/08), and across the boundary the grants are *per-party* (07-08): the vendor's quota smaller than ours, the escalation relay's rate bounded, the elevation's authority expiring. *The extension's axis*: authorization is not just *what* but *how much* — and the "how much" is a policy number, versioned, audited. **Proof**: the quota's containment arithmetic (07-08) — the vendor's burst costs their bucket, never our availability. **Attack**: the "learned" rate-limit increase (07-10's quiet fix) — the bounds are code; the learning that touches them is the attack. **Decay metric**: the rate events' distribution (the vendor's bucket: nominal few; the spike: a probing peer or a runaway tool).

**Doctrine 4 — Total records (extended: the merged truth).** Every decision, attempt, and refusal lands in the chain (04-08/06-05), and across processes the chains *merge* — causally (the links, never the timestamps), verified (the two-level check), with the two-record doctrine's joins as the integrity (07-06). *The extension's number*: `chain_merge_disagreements = 0` — the doctrine, now a metric in CI. **Proof**: the merge's test (the citation cycle, the dangling reference, the digest disagreement — each caught). **Attack**: the two-record lie (07-09) — the vendor's action record contradicting the fleet's; the join is the alarm. **Decay metric**: the disagreements' count (nonzero: an integrity event; *unmonitored*: the doctrine's death).

**Doctrine 5 — Measured change (extended: audited learning).** No change ships without its report (06-09/06-11), and the *learned* change is a PR (07-10): the trajectory store (chain-derived), the curation (never the lucky), the gate (families + battery), the human's approval, the change's chain entry. *The extension's closing*: 06-12's most dangerous quiet fix — the un-audited training — now has its machinery: **un-audited learning is unauditable decision-making**, and the versioned-gated-recorded loop is the closed class. **Proof**: the two-quarter simulation (07-10) — the ledger's convergence, the weights' improvement, the SHIP on the learned config. **Attack**: the quiet fix (the battery leg's refusal — the controls are code, not data). **Decay metric**: the change's entries (a config whose knobs moved without entries is drifting — the audit's first question answered by its absence).

**Doctrine 6 (new) — Idempotence as a design.** The boundary's delivery is at-least-once (07-03): duplicates are the normal traffic of a reliable system, and the system that treats them as errors is wrong about its own physics. The discipline is designed, not bolted: the effect keyed on the `message_id`; the dedupe window (retries) separate from the terminal table (replays); the result replay making exactly-once *effects* provable; and the write-ahead discipline (07-04) closing the crash window — the intent record and the arbiter answering the question the crash left open. **Proof**: the double-delivery's fleet count (1, across N deliveries); the crash window's three verdicts. **Attack**: the poison replay (the dedupe's shadow — the valid old frame, re-sent past the window); the defense is the *persistent* terminal state, and the two tables' separation is the clarity. **Decay metric**: the `dedupe_hits` and `replayed_results` distributions (the spikes: a sender's mis-tuned ladder or a replaying adversary — the same metric, two diagnoses, distinguished by the audit's pattern).

**Doctrine 7 (new) — Trust as a protocol.** Across the trust boundary, the peer is a principal with incentives (07-07/08): the card is *verified* (fetched, validated, pinned — the changing card is an event), the token is *computed* (the skills' translation, the anti-lattice's never-minted rungs), the claims are *priced, checked, and cross-verified* (the three layers, the residue labeled), and the authority *travels down only* (delegations narrow; elevations expire at our gate, per call). **Proof**: the vendor's full lifecycle (07-09's crown scenario). **Attack**: the overclaiming card, the changed card, the probing over-asker, the elevation's abuse — each a scenario, each refused at its layer, each audited. **Decay metric**: the pattern history (the over-ask rate) and the calibration's trend — the trust that is measured is the trust that can be *maintained*.

### 4.2 The production checklist, v2

Season 06's twelve, extended by the boundary's questions — each with its artifact:

| # | The question | The artifact (this season's) |
|---|---|---|
| 1 | The workflow test applied? | the design document's graph (06-01) + the topology's table (07-06) |
| 2 | Every seam typed? | the envelope schemas + the codec's rules + the board's classes |
| 3 | The evidence chain — priced across trust? | the extended ladder (07-07) + the lying-vendor test |
| 4 | Scopes disjoint; the wide view empty? | the topology's invariant assertions (07-11's root) |
| 5 | Scope never flows — *and never gets minted*? | the anti-lattice's build test + the mint's derivation trace |
| 6 | Everything coordinating bounded — per party? | the quota table + the rate events' audit |
| 7 | Records total, merged, verified? | the merge's two-level test + `disagreements = 0` in CI |
| 8 | Conflicts detected structurally? | the 06-08 fold, reading the epoch-annotated view |
| 9 | **The delivery semantics per class, and the two tables?** | the message-class table (07-03) + the poison-replay test |
| 10 | **Crash a normal input? The window closed?** | the crash scenarios (07-04/09) + the write-ahead's records |
| 11 | **The vendor's contract: card, mint, pricing, expiry?** | the pin's config + the calibration's trend + the battery's peer branch |
| 12 | **Every learned change a PR?** | the change's chain entries + the gate's reports |

The checklist's discipline is the first manifesto's: the artifact column — a "yes" without a thing to open is a hope, and the spot-check keeps it honest.

### 4.3 The honest limits (and Season 08's inheritance)

What this season's fixtures model but do not pay — stated as engineering facts with their assets:

- **Geographic latency.** The loopback's ~1ms is a gift production does not give: the real boundary pays its kilometers (the 30–100ms round-trips, the retries' compounding). *The assets*: the delivery semantics (at-least-once does not care about the latency's cause), the harness's causal assertions (which never depended on the clock), the budgets' arithmetic (which prices the latency when it arrives). *The inheritance*: the geo-distributed deployment chapter — the same machinery, paying real meters.
- **True Byzantine tolerance.** The battery proves crash and malicious (the metadata says so); the peer that lies *inconsistently* to different observers needs the N-of-M consensus (⌊(N−1)/3⌋) the season names but does not build. *The assets*: the two-record doctrine, the priced provenance, the cross-checks — the mechanisms that *raise* the Byzantine cost; the store's shape (typed, versioned) — the substrate the consensus would read. *The inheritance*: the BFT chapter — the canonical lineage (1982) and the verified LLM-era application (2512.17913) as its anchors.
- **Multi-tenant fleets.** The simulator is one owner's; production fleets are shared (the vendor's tools on *our* simulator is the academy's stand-in). *The assets*: the per-party quotas (the tenant's form), the two-record joins (the shared resource's integrity), the gate's per-caller checks (the multi-tenant gate's shape). *The inheritance*: the shared-fleet chapter — the quotas become tenant SLAs, the joins become the shared truth.
- **The weights.** The trajectory store's shape is the program's (typed, versioned, provenance-linked); the policy space is the license (2512.20629); the fine-tuning lineage is the map (AgentBank, FireAct, the curation study). *The inheritance*: the weights chapter — with the doctrine *already built* (the gate, the PR form, the chain entries): the season that adds the training runs inherits the audited-learning discipline, not the drift.

### 4.4 The no-framework doctrine, at the boundary's scale

Season 06's doctrine was that the seams are the learning; the season's boundary version: **the delivery semantics are the learning, and every "managed" platform hides them.** The receipts, in the platforms' own terms: the broker that "guarantees delivery" hides the at-least-once reality (your handlers are not idempotent? that is *your* bug now, discovered in production); the "service mesh" hides the retry storms (the ladder's bounds are its policy — but the policy you cannot see is the policy you cannot tune); the "trust layer" hides the pricing (the hop is a number *somewhere*, or it is nothing); the "distributed state service" hides the epoch (the split-brain's refusal is *their* config, not your design). The doctrine's operational form is the checklist's questions, asked of any platform: *show me the delivery semantics per message class; the two tables; the crash window's discipline; the merge's verification; the hop's price; the mint's derivation.* A platform that answers is a platform that stopped hiding — then it is a library of what you built, and the decision is procurement.

### 4.5 The season's map (the patterns you now own, raw)

The inventory, as the send-off: the boundary audit (the five takings, the seam classification) · the codec (the framing rules, the corruption guards) · the three transports (pipes' lifecycle, TCP's reset, HTTP's header-mirror) · the delivery machinery (the window, the terminal table, the replay, the ladder, the receipt) · the supervised process (the bands, the probe, the ladder's rungs, the budget, the write-ahead) · the distributed board (the epochs, the visible conflict, the marked projection, the split-brain refusal, the reconstruction) · the multi-process runtime (the topology's invariants, the compositions, the merge, the harness) · the trust boundary (the verified card, the per-party token, the attested claims, the priced hop, the three verification layers) · the cross-trust authorization (the narrowing, the anti-lattice, the computed mint, the expiring elevation, the pattern history) · the battery (the three branches, fourteen scenarios, the honest scope) · the audited learning (the store, the curation, the gate, the PR doctrine) · the distributed team (the capstone, the reconciliation). Every pattern is yours in raw Python — and every pattern has its attack, its control, and its metric. *Pattern–attack–control–metric*: the definition of ownership, unchanged.

## 5. Fundamental Concepts

- **The seven doctrines** — the five extended (the wire's contracts, the priced hop, the per-party budgets, the merged truth, audited learning) + the two new (idempotence as a design, trust as a protocol) — each with proof, attack, and decay metric.
- **The checklist v2** — the twelve questions, extended, each with its artifact: the spot-check's discipline.
- **The honest limits** — geographic latency, Byzantine tolerance, multi-tenant fleets, the weights: modeled not paid, assets stated, inherited by name.
- **The no-platform doctrine** — the delivery semantics are the learning; the questions to ask of any "managed" boundary.
- **Pattern–attack–control–metric** — the ownership's definition, held to the last.

## 6. Technical Architecture

```
  THE SEASON, AS ONE DIAGRAM (the doctrine's shape, extended)

  the CONTRACTS (06) ──cross──► the WIRE (07-02): the framing, the
        │                      transports, the byte-identity
        │                              │
        ▼                              ▼
  the DELIVERY (07-03): idempotence by design; the two tables;
        │                      the replay; the write-ahead (07-04)
        ▼                              │
  the PROCESSES (07-04): the bands, the probe, the ladder, the budget
        │                              │
        ▼                              ▼
  the STATE (07-05): the epochs; the visible conflict; the split-brain
        │                      refusal; the reconstruction
        ▼                              │
  the RUNTIME (07-06): the topology's invariants; the merge; the harness
        │                              │
        ▼                              ▼
  the TRUST (07-07/08): the verified card; the computed mint; the
        │                      priced hop; the expiring elevation
        ▼                              │
  the BATTERY (07-09): three branches, fourteen scenarios, the scope
        │                              │
        ▼                              ▼
  the LEARNING (07-10): the store, the curation, the gate — a learned
        │                      change is a PR
        ▼                              │
  the TEAM (07-11): the capstone; the reconciliation — the thesis, proven
        │
        ▼
  THE DOCTRINE: seven laws, twelve-plus questions, four inherited limits
```

## 7. Internal Execution Details

No new internals — the chapter's exercises run the project's three commands and read the artifacts: the battery's green (with the scope's metadata), the demo's merged story (the capstone's nine timestamps), the eval's report (the families + the boundary's block), the reconciliation's test (the field-for-field match). The manifesto's only "implementation" is the checklist, answered against the project, in writing — the season's last exercise and its capstone.

## 8. Diagrams

### 8.1 The seven doctrines' decay map

```
  DOCTRINE                    DECAY SIGNAL (the metric that detects it)
  ─────────                   ────────────────────────────────────────
  typed seams (the wire)      the codec's rejection rate (silent = gone)
  the priced hop              the calibration's trend; the unpriced mark
  the per-party budgets       the rate events' spike (the vendor's bucket)
  the merged truth            the disagreements' count (nonzero = the alarm)
  audited learning            a knob that moved without a change's entry
  idempotence (NEW)           the dedupe/replay distributions' shape
  trust as a protocol (NEW)   the over-ask rate; the pin's events
```

### 8.2 The arc, one line per chapter

```
  07-01 the audit: the five takings; nothing needs redesign
  07-02 the wire: the framing, three transports, one interface
  07-03 the delivery: idempotence by design; the two tables
  07-04 the supervision: crash as input; the write-ahead's window closed
  07-05 the state: the epochs; the split-brain refused structurally
  07-06 the runtime: the topology; the merge; the harness; the capstone
  07-07 the trust: the law inverts — verify their claims, price their hop
  07-08 the authorization: delegations narrow; elevations expire; the join
  07-09 the battery: three branches, fourteen scenarios, the honest scope
  07-10 the learning: a learned change is a PR; the quiet fix closed
  07-11 the team: the capstone; the reconciliation — the thesis, proven
  07-12 the doctrine: seven laws, the limits inherited, the ownership held
```

## 9. Code Examples

The manifesto's single code artifact, as the first one's was: the checklist as an executable review.

```python
"""checklist.py — the twelve-plus questions, answered against the
distributed project, with artifacts."""
from __future__ import annotations


def review(project) -> dict[str, tuple[bool, str]]:
    """Each answer carries its artifact. A 'yes' without an artifact
    is a hope; the spot-check keeps the review honest."""
    answers = {}
    battery = project.run_battery()
    report = project.run_eval()
    merge = project.last_merge()

    answers["seams_typed_on_the_wire"] = (
        project.codec_rejection_rate_is_monitored(),
        "the codec's rejection metric (07-02) + the byte-identity test")
    answers["delivery_two_tables"] = (
        battery.poison_replay_refused and battery.replay_honest,
        "the message-class table + the poison-replay scenario (07-03/09)")
    answers["crash_window_closed"] = (
        battery.crash_window_verdicts_hold,
        "the write-ahead's three-verdict test + the arbiter's join (07-04)")
    answers["state_one_authority"] = (
        battery.split_brain_one_lineage,
        "the no-local-board rule + the partition scenario (07-05)")
    answers["records_merged_and_verified"] = (
        merge.disagreements == 0,
        "the merge's two-level verification, in CI (07-06)")
    answers["trust_priced_and_gated"] = (
        battery.lying_vendor_ledgered and battery.changed_card_refused,
        "the full walk + the pin's event + the calibration's trend (07-07/09)")
    answers["authorization_narrows_and_expires"] = (
        battery.elevation_expiry_enforced and battery.overasker_patterned,
        "the 403 post-expiry + the pattern history in the consent (07-08)")
    answers["learning_is_prs"] = (
        project.every_learned_knob_has_entries(),
        "the change's chain entries + the gate's reports (07-10)")
    return answers
```

## 10. Practical Engineering Scenarios

1. **The production readiness review, v2.** The team presents the distributed system; the review is the checklist, evidenced. The chapter walks a fictional review's three weak answers (the delivery semantics "handled by the broker"; the trust layer "the platform's"; the learned changes "we tune the config directly") and the evidence requests that follow: show the poison-replay test, the hop's price in the arbitration, the last five change entries. The checklist converts vibes into artifacts — twice now, the same discipline, one boundary wider.
2. **The platform evaluation, boundary edition.** The team proposes a managed event platform ("it handles delivery"). The twelve-plus questions, asked: it answers three (typed schemas, bounded queues, a metrics dashboard) and hides the nine that matter (the semantics per class, the two tables, the crash window, the merge, the pricing, the mint, the expiry, the pattern history, the PR form). The verdict: not "never" — "not without the semantics visible": the platform that answers all twelve-plus is a platform that stopped hiding — then it is a library of the season's patterns, and the decision is procurement.
3. **The decay review, quarterly, distributed.** The metrics map (8.1) read across a quarter: the codec's rejections trending (a peer's misbehaving library), the vendor's bucket spiking (their new tool's runaway), a calibration trending down (their honest regression — the cross-checks confirm), and — the finding that matters — *a knob that moved without an entry* (the discovery of the un-audited change, caught by the doctrine's own audit). The doctrines are maintenance schedules; the map is the schedule's calendar.
4. **The Season 08 hand-off.** The next team inherits the runtime with the four limits attached and the assets stated: the geo chapter gets the delivery machinery and the causal harness; the BFT chapter gets the raised-cost mechanisms and the store's shape; the tenant chapter gets the quotas and the joins; the weights chapter gets the *doctrine already built* — the gate, the PR form, the chain entries. The hand-off *is* the doctrine applied to the academy itself: the typed seam (the store's shape), the priced hop (the limits' honesty), the bounded coordination (the inherited scope), the merged truth (this manifesto, one of seven).

## 11. Common Mistakes

- **The manifesto as wall art.** (The first manifesto's warning, unchanged, one boundary up.) The doctrines without the metrics are decoration; the checklist without the spot-check is a rubber stamp; the honest limits without the inheritance plan are shame. Every doctrine has its metric; the review cadence reads them.
- **The boundary's oversell.** "We're distributed, so we're fault-tolerant" — the claim the battery's metadata exists to prevent: the season proves crash and malicious, inherits Byzantine, and the team that says "fault-tolerant" without the scope statement builds the next system on the gap. The honesty is the control; the metadata is its form.
- **The platform's abdication.** The boundary "handled" by the platform: the delivery semantics, the retry bounds, the epoch's order — decided by someone else's defaults, invisible to the checklist's questions. The doctrine is not "never use a platform"; it is *the questions*: the platform that answers them is a tool; the one that cannot is a hiding place.
- **The doctrine's dogma trap.** The seven laws quoted against every exception ("the broker really does handle it"): the laws are defaults with receipts, and the exception path is explicit, written, and battery-covered — the doctrine's flexibility is the *process* (the checklist's evidence column), not the loophole.
- **The un-inherited limits.** The limits treated as Season 07's embarrassments rather than Season 08's assignments: the geo latency, the Byzantine class, the tenants, the weights — each with its assets stated and its chapter named, or each quietly re-invented (badly) by the team that skipped the inheritance note.

## 12. Security Implications

The chapter's security statement, whole: **a system that crosses boundaries is safe to the degree its seams are typed, its deliveries idempotent, its evidence priced, its authorities expiring, its records merged and verified, and its changes PRs — and its safety is a process property, maintained by the battery's scenarios, the eval's metrics, and the review's cadence, not a state achieved once.** The attack tree grew twice this season (the delivery branch, the peer branch); the doctrines decay by their metrics; the two-record joins keep agreeing or the alarm fires. Production is the maintenance, and the season's artifacts — the battery in CI, the scope's metadata, the merge's zero, the change's entries — are the maintenance schedule, already running.

## 13. Performance Considerations

The doctrine's performance statement, extended: **the boundary's controls are cheap; the reliability is priced; the trust is metered.** The framing, the dedupe, the epochs, the pricing, the per-call authority: microseconds against the model calls and the round-trips they guard. The retries and the replays: itemized, bounded, the idempotence making them safe. The cross-checks: the trust's expensive layer, policy-filtered to the load-bearing claims. The merge: off the critical path, verified. The eval's families plus the boundary's block price it all, per incident — and the budget review that can *see* the prices is the review that funds the controls. The cheapest reliability engineering in the system remains the controls — and the second season's addition: **the cheapest trust engineering is the pricing** (the hop's arithmetic) with the cross-check as the escalation, the same economics as 06-08's ledger, one boundary up.

## 14. Engineering Trade-offs

| Decision | left | right |
|---|---|---|
| Doctrine enforcement | metrics + artifacts (mechanical) | culture (the wall art) |
| The platform stance | the twelve-plus questions | the abdication (the hidden semantics) |
| The limits | inherited, named, with assets | hidden, "fixed" quietly, or reinvented |
| The battery's scope | proven vs. inherited (the metadata) | the unqualified "fault-tolerant" |
| The learning | PRs, gated, recorded | the direct tuning (the drift) |

## 15. Official References

- **The season's verified set** (07-01..07-11's references, all in the anchor sheet): the MCP transports (T1–T6), the A2A enterprise facts (A1–A3), the trust/attestation papers (2610.39109, 2608.30387, 2509.18415), the BFT frame (2512.17913), the trajectory lineage (2410.07706, 2310.05915, 2607.17205, 2512.20629), the canonical classics (Lamport 1978; the Byzantine Generals 1982), Kleppmann (secondary).
- **Season 06 lesson 06-12** (repo): the first manifesto — the five doctrines this chapter extends.
- **Season 05 lesson 05-10** (repo): the original — the pattern's precedent.

## 16. Practical Exercises

The full set is in `exercises/exercise-07-12.md`: answer the checklist v2 against the project, in writing, with artifacts; run the three commands and read the scope's metadata; the platform evaluation (the twelve-plus questions against a real managed platform); the decay review of a scripted quarter (three seeded regressions, found by the metrics map); and the Season 08 inheritance note (the four limits, the assets, the chapters).

## 17. Knowledge Review

1. The seven doctrines: the five extended (what did the boundary add to each?) and the two new — each with proof, attack, and decay metric.
2. The checklist v2's four new questions — and the artifact each demands.
3. The honest limits: all four, each with its assets and its inherited chapter.
4. The no-platform doctrine's operational form: the questions, and what a platform that answers them becomes.
5. The decay map: which metric belongs to which doctrine, and what does the quarterly review read?
6. The reconciliation's claim — and why is the field-for-field test the thesis's proof rather than its assertion?
7. The season's honest scope (the battery's metadata): what is proven, what is inherited, and why is the statement a control?

## 18. Chapter Examination

Section A (5 points each):

1. "The broker handles delivery, so we don't need the dedupe layer." Refute with the doctrine's terms and the attack the removed layer enables.
2. A knob moved in production without a change's entry. Which doctrine decayed, which metric detects it, and what is the review's first question?

Section B (15 points):

3. The capstone: a team presents a distributed multi-agent system with one external vendor for production. Write the review — the checklist v2 answered with the artifacts you would demand, the three spot-checks you would open first, and the verdict for each weak answer.

*(The full quiz for this chapter is `assessments/season-07/quizzes/quiz-07-12.md`; the key is in `answer-keys/`.)*
