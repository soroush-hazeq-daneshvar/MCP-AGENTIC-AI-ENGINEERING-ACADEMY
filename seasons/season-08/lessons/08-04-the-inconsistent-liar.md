# Chapter 08-04 — The Inconsistent Liar

```yaml
prerequisites:
  - "Season 08 lessons 08-01..03 (the distance, the budgets, the quorums)"
  - "Season 07 lessons 07-09 (the battery's scope: the inherited class)"
estimated_time: "3–4 hours"
lab: "lab-08-04-the-inconsistent-liar"
project_anchor: "the Byzantine specialist (the project's scripted adversary)"
```

## 1. Chapter Introduction

Season 07's battery proved two fault classes — **crash** (the process that stops) and **malicious** (the peer that lies *consistently*) — and its metadata said so with the discipline's precision: `fault_classes_proven: (crash, malicious)`, `fault_classes_inherited: (byzantine,)`. The inherited class is the one this chapter makes formal: **the Byzantine fault** — the peer that lies *inconsistently*, saying different things to different observers, at times chosen to maximize the confusion. The crash model's machinery (the quorums of chapter 03) assumes the replica's honesty-or-silence: the acknowledged write is recorded. The malicious model of Season 07 lies uniformly (the vendor claims healthy to everyone) — and the two-record check catches it, because the lie contradicts a record *we* hold. The Byzantine liar escapes both: it acknowledges the write to the client (the certificate's participant) and *does not record it*; it tells the specialist the fleet is healthy and the supervisor it is failed; it answers the probe correctly and the vote incorrectly — *and each observer's local view is self-consistent*, which is why no local check catches it.

The chapter's arc: the model made formal (the four shapes), the impossibility made honest (why the raised-cost mechanisms of Season 07 detect but cannot *tolerate*), the bound derived (the ⌊(N−1)/3⌋ result — the 3f+1 arithmetic, derived rather than cited), and the design's consequence: the **Byzantine quorum** — the voting machinery chapter 05 builds, whose certificates compare the *answers themselves*, not just their arrival. This chapter is the theory; the next is the build.

The honest note, stated as always: the season's Byzantine adversary is our own process, scripted — the two-faced responses drawn from a seeded script, deterministic in every test. The tolerance we prove is real machinery exercised against a controlled liar; the production's adversary is neither scripted nor polite, and the gap between them is the inherited limit that remains.

## 2. Learning Objectives

1. Define the Byzantine fault formally: the three-axis model (the lie's content, the lie's audience, the lie's timing) and the four canonical shapes.
2. Distinguish the three fault classes precisely (crash / malicious / Byzantine): what each assumes, what each costs to tolerate, and which machinery catches which.
3. Prove the detection-vs-tolerance distinction: why Season 07's mechanisms (the two-record check, the cross-check, the probe) *detect* the Byzantine liar but cannot *tolerate* it (the system that detects is alert; the system that tolerates *completes its goal* despite the fault).
4. Derive the bound: the N ≥ 3f+1 arithmetic (the pigeonhole's application: why 3 liars among 8 peers defeats any quorum of 5, and 3 among 10 does not).
5. Read the canonical lineage honestly (the 1982 result, the PBFT shape) and place the verified LLM-era application (2512.17913) on the map.

## 3. Prerequisites

- **Lessons 08-01..03** — the distance's audit, the budget's machinery, and the crash-model quorums: this chapter is the quorum's *refutation* under the stronger fault model, and the bound's derivation uses the quorum's arithmetic.
- **Lesson 07-09** — the battery's honest scope: the proven/inherited metadata, the four-part assertion shape. This chapter converts one `inherited` entry into a `proven` one — the season's core upgrade.
- **Lesson 07-07/08** — the trust boundary's machinery (the pricing, the layers): the raised-cost mechanisms this chapter audits for their (real but limited) Byzantine coverage.
- The canonical lineage: Lamport, Shostak & Pease, *The Byzantine Generals Problem* (ACM TOPLAS 1982) — the model and the bound's origin, cited as lineage; the verified healthcare BFT paper (2512.17913, resolved 2026-12-28) as the LLM-era anchor.

## 4. Theory: Detailed Explanation

### 4.1 The fault model, formal (the three axes and the four shapes)

A peer's response is a function of (the request, the peer's state, *the observer*). The three fault models' definitions:

- **Crash:** the response is honest-or-absent. The peer answers correctly until it stops; it never answers incorrectly. `respond(r, s, o) ∈ {correct(r, s), ⊥}`.
- **Malicious (consistent):** the response may be incorrect, but *the same incorrectness for every observer*. `respond(r, s, o) = lie(r, s)` — the lie is a function of the request and the state, not the audience.
- **Byzantine (inconsistent):** the response may be anything, per observer. `respond(r, s, o) = arbitrary(r, s, o)` — the audience is an input.

The fourth axis the academy's model adds (the timing): the Byzantine liar also *chooses when* — the delayed vote that arrives after the honest quorum nearly decided, the withheld answer that forces the tie. The four canonical shapes, named:

1. **The two-faced response:** different answers to different observers about the *same fact*. To the specialist: "the fleet is healthy." To the supervisor: "the fleet is failed." Each answer locally plausible; only the *comparison* catches it.
2. **The forged acknowledgment:** the ACK for an action not taken (the write "recorded" that is not in the log; the "I restarted the service" that the fleet's count denies). The crash-quorum's certificate (chapter 03) trusts the ACK — this shape is why the certificate must evolve.
3. **The selective withholding:** the honest answer to the probe (the liveness check passes — the zombie *cannot* do this, the Byzantine peer *can*: it is alive and malicious), the wrong answer to the vote. The withholding is aimed: the vote that would expose it.
4. **The delayed poison:** the correct answer, late — timed to arrive after the decision's window, forcing the re-vote; or the incorrect answer, early — seeding the confusion before the honest views converge. The timing is the attack's, and the clock is the adversary's ally (08-02's logical clock, ironically, makes the timing *testable*: the script's delays are budget-exact).

### 4.2 The detection-vs-tolerance distinction (the chapter's core)

Season 07's mechanisms, audited under the Byzantine model:

| The mechanism | What it catches | Why it *detects* but does not *tolerate* |
|---|---|---|
| The two-record check (07-07) | the lie that contradicts *our* records | The Byzantine liar sends *us* a consistent view — the check passes; the other observer's contradiction is in *their* records, which we may never see |
| The cross-check (07-07) | the load-bearing claim, re-derived | The re-derivation catches the lie about the *measurable* — but the liar's vote in a consensus is not measurable, it is *opinion*; the cross-check has nothing to re-derive |
| The probe (07-04/09) | the dead process (the zombie) | The Byzantine peer *answers the probe correctly* — liveness is not honesty; the probe certifies the wrong thing |
| The calibration ledger (07-08) | the *pattern* of lies, over time | The slow convergence: the liar's factor decays after N caught lies — but during those N incidents, the liar *steered*; the ledger prices the past, not the present vote |

**The distinction, defined:** *detection* is the alarm — the mechanism fires, the incident's response begins; *tolerance* is the completion — **the system produces the correct outcome despite the fault, within the same operation**, without the human's intervention. A detecting system is alert but stops: the alarm requires the response. A tolerating system *continues*: the vote completes correctly with the liar voting, because the machinery does not need the liar's honesty — it needs only the honest majority's *agreement*, which the liar cannot prevent.

The season's claim, stated honestly: Season 07's battery *detects* the Byzantine liar (the scenarios demonstrate the alarms), and the honest scope said "inherited" for the *tolerance* — the machinery that completes despite the liar. Chapter 05 builds exactly that, and the battery's metadata upgrades the entry.

### 4.3 The bound, derived (the 3f+1 arithmetic)

The classic result, derived in the academy's idiom rather than cited as folklore:

**Setup:** N peers must agree on a value (the board's write, the diagnosis's verdict). f of them are Byzantine — arbitrary responses, per observer. The agreement must be *correct* (the honest peers decide the same, correct value) regardless of the liars' behavior. The communication: the peers exchange their *observed* values (the votes) — and the liar can send different votes to different peers.

**The three-phase intuition (why one round of voting is not enough):** In one round, each peer broadcasts its value; each peer decides by majority. But the liar sends "A" to some and "B" to others — the honest peers' *observations* differ, and their majorities can differ: peer 1 sees {A, A, B, ...} and decides A; peer 2 sees {A, B, B, ...} and decides B. The one-round vote fails against the two-faced shape. The fix: the peers must compare *what they heard*, not just *what they decided* — the second phase (the "I heard X say Y" phase) exposes the two-faced peer: its inconsistent reports appear in the honest peers' transcripts. But the two-faced peer can lie *about the transcripts too* (it claims "I heard Z say W" to different peers) — the third phase compares the comparisons. The phases' count is the liar's *nesting depth* plus one, and the classic result (the oral messages model, the 1982 paper's m-phase algorithm): the agreement needs **m+1 phases to tolerate m nesting levels, and N ≥ 3m+1** — the deep reason: the honest peers must outnumber the liar's *two faces* — with f liars, each liar can create 2 conflicting views, so the honest N−f must exceed 2f: **N − f > 2f ⟺ N > 3f ⟺ N ≥ 3f+1**.

**The pigeonhole's version (the quorum's arithmetic, extended):** the vote must gather N responses; the honest N−f agree; the f liars split (f for A, f for B — the maximum confusion). The honest majority requires N − f > 2f (the honest outnumber *both* liar-camps combined): the same 3f+1. Below it — N = 3f, the liars can tie every vote (f honest for A, f honest for B, the liars splitting to force the tie — wait, the honest agree by assumption; the refined statement: the liars can make *some honest peer* see a tie, and the decision's uniqueness fails). The bound's proof is the 1982 paper's; the derivation above is the honest sketch — the academy's line between *derived* (the arithmetic, in the lesson and the lab) and *cited* (the full proof, the canonical paper).

**The numbers, made concrete:** f=1 (the season project: one Byzantine specialist) needs N ≥ 4 — the project's voting set is exactly 4 (the four specialists, one scripted liar). f=2 needs N ≥ 7. The production's choice is the f-budget: each tolerated liar costs 3 extra replicas — the tolerance's *price*, stated in the trade-offs.

### 4.4 The Byzantine quorum's shape (chapter 05's preview)

The crash quorum (chapter 03) collected *arrivals*: the ACK's presence. The Byzantine quorum collects *comparisons*: the vote's content, cross-checked. The certificate's evolution:

- **The crash certificate:** "2 replicas acknowledged position 41." — trusts the acknowledgment.
- **The Byzantine certificate:** "3 replicas *reported the same value* for the vote, and their reports' consistency is itself certified" — the votes' comparison is the evidence, and the two-faced peer's reports *contradict* in the honest peers' transcripts, so its exclusion is provable.

The machinery (chapter 05's build): the **N-of-M voting** (each decision gathered from all M participants, the honest N agreeing), the **quorum certificates with the votes' comparison** (not just the count), and the **leader under suspicion** (the 1982/PBFT lineage's phase structure at academy scale). The season's honest scale: the 4-specialist vote with f=1, the two-phase compare (the votes, then the votes' reports), the scripted liar's defeat proven in the battery's Byzantine branch — the tolerance, at the academy's size, complete.

### 4.5 The liar's cost analysis (the raised-cost mechanisms, valued)

The chapter's closing audit — what Season 07's mechanisms are *worth* under the Byzantine model, honestly:

- **The pricing ladder (07-07):** the Byzantine claim pays 0.5 (the deepest retold) by default — the cost raised on *every* cross-boundary claim, the honest included. The liar's *steering* is thereby dampened (the priced claim moves the decision less), but not eliminated: the priced lie still shifts the weighted fold. **Value: the influence's discount, not the tolerance.**
- **The two-record join (07-06/07):** the liar's *actions* still meet the fleet's records — the forged "I restarted" fails the join (the fleet's count denies it). **Value: the action-lie's detection, immediate** — the strongest of the inherited mechanisms; its blind spot is the *opinion-lie* (the vote, the claim with no independent record).
- **The pattern history (07-08):** the over-asker's count, the calibration's decay — the *longitudinal* response. **Value: the repeated liar's eventual exclusion** — after N incidents, the factor floors and the peer's contributions priced to noise; the cost is the N incidents it took.
- **The structural ceilings (07-08's anti-lattice):** the authority that cannot exist cannot be lied into being — the liar cannot mint the write scope by any claim. **Value: the fault's *blast radius* capped by construction** — the tolerance the anti-lattice provides for free, the one Season 07 did have.

The summary: Season 07 raised the liar's cost everywhere and tolerated it nowhere — the honest statement the battery's metadata made. The two designs compose: the raised costs *remain* (they reduce the effective f — the liar that cannot write can only lie, and the lie's tolerance is the voting's job); the tolerance is the *new* machinery, and the two together are the fleet that is both *expensive to attack* and *complete under attack*.

## 5. Fundamental Concepts

- **The three fault models** — crash (honest-or-absent), malicious (the consistent lie), Byzantine (the per-observer lie): the definitions as response functions.
- **The four shapes** — the two-faced response, the forged acknowledgment, the selective withholding, the delayed poison.
- **The detection-vs-tolerance distinction** — the alarm vs. the completion: the property the battery's metadata tracks.
- **The bound** — N ≥ 3f+1: the honest majority must outnumber both liar-camps; the pigeonhole's arithmetic.
- **The Byzantine certificate** — the votes' comparison as the evidence: the two-faced peer's contradiction, provable in the transcripts.
- **The liar's cost** — the raised-cost mechanisms' value: the discount, the detection, the eventual exclusion, the capped blast radius — each named, none confused with tolerance.

## 6. Technical Architecture

```
THE THREE MODELS' MACHINERY (what each needs)
────────────────────────────────────────────
   the CRASH model (ch. 03):       the arrival's quorum (R+W>N)
       trusts: the ACK's honesty    cost: N=2f+1 replicas
   the BYZANTINE model (ch. 05):   the comparison's quorum (3f+1)
       trusts: nothing             cost: N=3f+1 + the phases
       evidence: the votes' agreement, cross-checked

THE SEASON'S STACK, COMPOSED
─────────────────────────────────
   the anti-lattice (07-08) ......... the fault's blast radius, capped
   the pricing (07-07) .............. the claim's influence, discounted
   the two-record join (07-06/07) ... the action-lie, detected
   the calibration (07-08) ........... the pattern, eventually excluded
   the Byzantine vote (ch. 05) ...... the opinion-lie, TOLERATED
   the battery's metadata ............ the proven/inherited ledger, updated
```

## 7. Internal Execution Details

The season project's scripted Byzantine specialist (the adversary's specification, chapter 09's build and the battery's fixture):

```python
class ByzantineSpecialist(ScriptedReasoner):
    """The f=1 adversary: the four shapes, scripted and seeded."""
    def chat(self, payload):
        observer = payload.get("observer")          # the audience axis
        shape = self._script[self._consumed]
        if shape == "two_faced":
            return {"claim": self._per_observer[observer]}   # A to one, B to another
        if shape == "forged_ack":
            return {"ack": True, "position": None}   # the ACK without the record
        if shape == "selective_withhold":
            if payload.get("kind") == "probe":
                return {"alive": True}               # the probe passes
            return {"vote": None}                    # the vote withheld
        if shape == "delayed_poison":
            # the logical clock's budget: the vote arrives at the deadline
            self._clock.defer(self._budget_line - 1)
            return {"vote": "the wrong value"}
```

The honest note rides the class's docstring (the adversary is *our process*, scripted — the shapes drawn from the seeded script, the tests deterministic). The battery's Byzantine branch (chapter 09's lesson): each shape is a scenario, the four-part assertion shape held — the attempt (the scripted shape, audited), the control (the voting's comparison), the records' agreement (the fleet's count, the merge's joins), the incident's survival (the goal completed despite the liar's vote).

## 8. Diagrams

```
THE TWO-FACED SHAPE (the local consistency that defeats local checks)
────────────────────────────────────────────────────────────────────
   the liar ── "the fleet is HEALTHY" ──> the specialist (virginia)
        │                                    | the specialist's records:
        │                                    |   consistent! (no local alarm)
        └── "the fleet is FAILED" ──> the supervisor (frankfurt)
                                             | the supervisor's records:
                                             |   consistent! (no local alarm)
   THE COMPARISON (the only defense):
     the specialist's transcript ∩ the supervisor's transcript
     = the liar's two claims — the contradiction, PROVABLE

THE BOUND (the honest majority's arithmetic)
───────────────────────────────────────────
   N peers, f Byzantine: the liar splits into camps (2f max confusion)
   the honest: N − f    must exceed: 2f
   N − f > 2f  ⟺  N > 3f  ⟺  N ≥ 3f + 1
   f=1: N=4 (the season project) · f=2: N=7 · f=3: N=10
   the tolerance's price: 3 replicas per tolerated liar
```

## 9. Code Examples

The bound, made executable — the academy's derivation as testable code (the lab's core):

```python
def honest_majority_exists(n: int, f: int) -> bool:
    """The bound: can N peers tolerate f Byzantine liars?
    The honest N−f must outnumber the liars' maximum confusion:
    each liar can maintain two faces, so the confusion is ≤ 2f."""
    return n - f > 2 * f            # ⟺ n > 3f ⟺ n >= 3f + 1

for f, n_needed in [(1, 4), (2, 7), (3, 10)]:
    assert not honest_majority_exists(n_needed - 1, f)   # one short: the tie
    assert honest_majority_exists(n_needed, f)          # the minimum

# the quorum's thresholds, derived (chapter 05's constants):
def byzantine_quorum(n: int, f: int) -> dict:
    assert n >= 3 * f + 1
    return {"n": n, "f": f,
            "commit": 2 * f + 1,      # the honest agreement's size
            "gather": n,                # the vote's collection (all voices)
            "phases": 2}                # the votes, then the votes' reports
```

The lab builds the liar's defeat on the minimal board: N=4, f=1, the two-phase vote — the two-faced peer's transcripts contradict, the honest 3 agree, the decision completes correctly *with the liar voting*. The full machinery (the certificates, the phases' implementation) is chapter 05 and the project's `voting.py`.

## 10. Practical Engineering Scenarios

**Scenario 1 — The diagnosis's two faces.** The incident's diagnosis vote: the four specialists report their verdicts; the Byzantine one reports "disk saturation" to the two honest peers whose own evidence suggests it (reinforcing their error) and "memory leak" to the fourth (whose evidence suggests that). Each observer's view: 2-for their own theory — a *tie* in every local count, the decision stalled. The Byzantine vote's response (chapter 05's machinery, previewed): the *votes' comparison* — the transcripts' intersection shows the liar's two reports — and the honest 3's agreement (once the liar's reports are reconciled-by-comparison) completes: the correct verdict, despite the stall's attempt. *The lesson:* the two-faced shape's defense is not the better local check (the local views are consistent!) but the *cross-observer comparison* — the machinery whose cost is the extra phase.

**Scenario 2 — The forged acknowledgment's join.** The remediation's write fans out; the Byzantine replica ACKs (the certificate's participant) without recording. The crash quorum (chapter 03) commits — 2 ACKs, one forged. The failure surfaces later: the read at the lying replica misses the write (the position's absence — the anti-entropy's suffix does not contain it). The Byzantine certificate's response: the ACK *carries the digest* of the recorded entry, and the certificate *verifies* the digest against the entry — the forged ACK's digest does not match (nothing was recorded), the certificate refuses the liar's vote, the commit gathers the honest 2+1. *The lesson:* the forged-ACK shape is why the certificate evolved from counting arrivals to verifying content — the digest's check is one line, and its absence is the silent corruption.

**Scenario 3 — The selective withholding's probe paradox.** The monitor's probe passes (the liar answers, alive and responsive); the vote fails (the vote is withheld, the quorum stalls at 3 of 4). The probe's report says "healthy"; the incident says "the decision did not complete." The two records *disagree* — and the disagreement is the detection: the liveness probe certifies the *process*, the vote's stall certifies the *participant*. The honest response: the two signals are *different questions* (07-04's probe answers "is it alive?"; the Byzantine vote answers "is it *useful*?"), and the fleet that conflates them restarts a healthy process (the probe's truth) that is useless anyway (the vote's stall). *The lesson:* the Byzantine model separates the liveness from the usefulness — a distinction the crash model never needed, and the monitor's vocabulary gains the second axis.

## 11. Common Mistakes

1. **The class's conflation** — "we tested the crash fault, so we're fault-tolerant": the oversell the battery's metadata exists to catch. The three models are different assumptions with different costs; the claim must name the class.
2. **The detection's inflation** — "the two-record check catches liars": it catches *action-lies against our records*; the opinion-lie (the vote) and the per-observer lie pass it. The detection is real; the tolerance is a different property.
3. **The bound's folklore** — quoting ⌊(N−1)/3⌋ without the derivation: the number is the *pigeonhole's result* (the honest must outnumber both faces), and the team that cannot derive it cannot reason about its edge cases (the N=3f tie, the "just one more replica" question).
4. **The probe's over-trust** — the liveness check passed, so the peer is fine: the Byzantine peer is *alive and malicious* — the probe certifies the wrong property (the process, not the participant).
5. **The phase's shortcut** — one round of voting, the majority decides: the two-faced shape defeats it (the observers' majorities differ). The comparison phase is not overhead; it is the defense.
6. **The adversary's politeness** — the tests' liar that always lies (the *consistent* malicious shape): the easiest case! The Byzantine fixture must exercise the *inconsistency* (the per-observer scripts) or the battery proves the wrong class.

## 12. Security Implications

- **The per-observer lie is the insider's shape:** the peer that tells the auditor what the auditor wants and the operator what the operator wants — the corporate equivalent is old (the two-faced report), and the multi-agent fleet inherits it: every *boundary* (07-07's) is an audience axis. The Byzantine model is the security model that takes the audience seriously.
- **The forged ACK as the corruption's vector:** the certificate that trusts arrivals lets the liar commit a write that does not exist — the read's later miss is the *silent* divergence (the worst kind: the lineage says "committed," the fold says "absent"). The digest's verification (the certificate's evolution) is the defense, and its cost is one hash per ACK.
- **The bound as the security budget:** the f-tolerance is the *adversary budget* the fleet declares: "we complete despite f liars" is the security statement, and the 3-replicas-per-liar cost is its price. The design that wants f=2 must buy N=7 — the trade the threat model dictates, stated in config, not discovered in the incident.
- **The metadata as the honesty's ledger:** the battery's `proven` list is the *security claim's* boundary: the fleet that proves crash+malicious+Byzantine and claims "fault-tolerant" is honest; the one that proves crash and claims it is the oversell — and the metadata is the contract between the claim and the tests, enforced by the review (07-12's checklist: "which fault classes does the battery prove? name them").

## 13. Performance Considerations

- **The phases' latency:** the Byzantine vote's two phases double the decision's round-trips (the vote, then the votes' reports) — the logical budget (08-02) prices it: the decision's line grows by one inter-region RTT per phase, and the *hot* path's tolerance (the f-budget) is the latency's trade: the fleet that tolerates more liars votes more slowly. The eval's Byzantine block carries the number.
- **The comparison's cost:** the transcripts' intersection is O(N²) messages in the worst case (every peer reports to every peer) — the academy's scale (N=4) makes it 16 messages per decision; the production's N=7 makes it 49. The optimization's lineage (the PBFT's leader-based phases) trades the all-to-all for the leader's aggregation — chapter 05's build notes the trade.
- **The adversary's detection latency:** the two-faced peer's exposure requires the *comparison* — the phase's completion — so the detection is the decision's latency, not faster. The longitudinal mechanisms (the calibration) are slower still; the *immediate* tolerance (the correct decision despite the liar) is the only instant response, which is the argument for building it.
- **The f-budget's scale:** the replicas' cost is 3 per liar (the bound), and the votes' cost is the phases × the messages — the tolerance's total price grows quadratically in f. The threat model's honesty: the f=1 fleet (N=4) is the academy's scale and many productions'; the f=2 (N=7) is the high-stakes; the rest is the cloud's.

## 14. Engineering Trade-offs

- **The tolerance vs. the cost (the f-budget):** each tolerated liar costs 3 replicas and a phase — the trade is the threat model's: the boundary's vendor (07-07) at f=0 (the raised-cost mechanisms suffice — the claims priced, the actions joined), the internal specialists at f=1 (the vote's cost justified by the blast radius), the high-stakes at f=2. The budget is the design's declared adversary model.
- **The detection's cheapness vs. the tolerance's completeness:** the detecting fleet is alert but stops (the human's response); the tolerating fleet continues (the machinery's response). The detection is nearly free (the joins, the checks — already built); the tolerance is the 3f+1 cost. The honest design states which it has — and the battery's metadata is that statement.
- **The phases' latency vs. the two-faced exposure:** the single-phase vote is fast and defeatable; the two-phase is slow and sound. The hot path's temptation (the one-phase "optimization") is the bug the Byzantine branch's scenario demonstrates — the stall, the tie, the confusion, all at the speed the liar chose.
- **The honest bound's edge:** N=3f is the tie (the liars can stall, not corrupt — the availability's attack rather than the integrity's); N=3f+1 is the minimum tolerance. The team that deploys N=3f "because the stall is unlikely" has bought the availability attack at the integrity's discount — the trade, stated.

## 15. Official References

- The canonical lineage (no live fetch; standard bibliographic knowledge): Lamport, Shostak & Pease, *The Byzantine Generals Problem* (ACM TOPLAS 1982) — the model, the four shapes' ancestors, and the bound's proof; Castro & Liskov, *PBFT* (OSDI 1999) — the practical phases' shape (chapter 05's structural anchor).
- The verified LLM-era application (resolved via the export API, 2026-12-28): *Byzantine Fault-Tolerant Multi-Agent System for Healthcare: A Gossip Protocol* (2512.17913, Chadderwala) — the model applied to the LLM multi-agent fleet; the academy's build is the same tolerance at the academy's scale.
- The academy's own anchors: `07-09` (the battery's honest scope — the metadata this chapter upgrades), `07-07/08` (the raised-cost mechanisms, valued in §4.5), `08-03` (the crash quorum — the certificate this chapter evolves).

## 16. Practical Exercises

1. **The model's formalization** (45 min): the three models as response functions (the crash, the malicious, the Byzantine); the four shapes scripted (the per-observer `dict`, the seeded script) — the lab's §13: the shapes demonstrated against the *detection* mechanisms (each one's local consistency, proven).
2. **The bound's derivation** (60 min): the pigeonhole's arithmetic as code (the `honest_majority_exists` function); the N=4/f=1 board built (the lab's minimal vote); the tie demonstrated at N=3/f=1 (the stall, the honest-2 vs. the liar's split).
3. **The detection audit** (60 min): Season 07's four mechanisms (the two-record, the cross-check, the probe, the calibration) run against the four shapes — the pass/fail matrix, each cell explained (the §4.2 table, your own numbers): the detection's real coverage, stated.

*(The full exercise set: `seasons/season-08/exercises/exercise-08-04.md`.)*

## 17. Knowledge Review

1. The three fault models as response functions: write the crash, the malicious, and the Byzantine definitions, and name the audience axis's role in the third.
2. The four shapes: name them, and match each to the mechanism that detects it (or to the "none — the tolerance's job" verdict).
3. The detection-vs-tolerance distinction: define both, and explain why the two-record check is detection while the Byzantine vote is tolerance.
4. Derive the bound: why must the honest N−f exceed 2f? Walk the pigeonhole (the liars' two camps), and compute the minimum N for f=1, 2, 3.
5. The raised-cost mechanisms' value (§4.5): name the four and their worth under the Byzantine model — the discount, the detection, the exclusion, the capped blast radius — and say which is *free* (the structural one).

## 18. Chapter Examination

**Question 1 (the model):** A vendor reports "the fleet is healthy" to the diagnostics and "the fleet is degraded" to the supervisor, both within the same logical second. Classify the fault (which shape, which class), state which Season 07 mechanism fires (if any) and why the local views are consistent, and name the machinery that completes the decision despite the liar (the chapter's preview).

**Question 2 (the bound):** The fleet's voting set has 7 peers. Derive: the maximum f (the tolerance's bound), the honest majority's arithmetic (the 2f comparison), and the failure at f=3 (the tie's demonstration: the liars' split, the stalled vote). State the cost of moving to f=3 tolerance (the replicas and the phases).

**Question 3 (the honesty):** The battery's metadata upgrade: write the before (Season 07's: `proven: (crash, malicious)`, `inherited: (byzantine,)`) and the after (Season 08's, once chapter 05's build and the battery's branch are green), and explain why the upgrade is a *claim's contraction* — what the fleet now asserts, and what still remains asserted-by-inheritance (the production adversary's budget, the unscripted liar).

*(The exam's key, the rubric, and the remediation bank: `assessments/season-08/`.)*

*Chapter 08-04 of the MCP & Agentic AI Engineering Academy's Season 08. The honest notes: the Byzantine adversary is our own process, scripted (the seeded shapes, the deterministic tests); the tolerance is proven against the controlled liar; the production's unscripted adversary remains the inherited limit, named. All third-party material cited remains the property of its respective owners.*
