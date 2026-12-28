# Chapter 08-05 — Byzantine Tolerance, Built

```yaml
prerequisites:
  - "Season 08 lesson 08-04 (the inconsistent liar — the model this chapter tolerates)"
  - "Season 08 lessons 08-02/03 (the budget, the quorum — the substrate)"
estimated_time: "4–5 hours"
lab: "lab-08-05-byzantine-tolerance"
project_anchor: "the voting module (the project's Byzantine quorum)"
```

## 1. Chapter Introduction

Chapter 08-04 made the liar formal: the per-observer response, the four shapes, the bound derived (N ≥ 3f+1), and the distinction stated — detection is the alarm, tolerance is the completion. This chapter builds the completion: **the Byzantine quorum, in raw Python, at academy scale** — the N=4 voting set with f=1, the two-phase comparison (the votes, then the votes' reports), the certificates that verify *content* (the digests, not just the arrivals), and the scripted liar's defeat, proven in the tests and the battery. The build is the season's hardest and its most honest: the machinery that completes its goal *with the liar voting* — the metadata's upgrade from `inherited` to `proven`, earned by construction.

The chapter's discipline is the academy's whole method at its densest: the canonical shapes (the 1982 paper's phases, the PBFT lineage's certificates) are re-derived, not imported — no framework, no library, no SDK. The voting module is ~300 lines of pydantic Python; the phases are explicit; the transcripts are the chain's own records (the audit and the consensus, one structure — the 07-03 economy, one boundary up); and the liar's every shape is a scripted scenario with the four-part assertion held. The build's scale is stated honestly: N=4, f=1, two phases — the academy's size, the production's shape, the cloud's arithmetic.

The honest note, riding the whole chapter: the adversary is our own process, scripted — the two-faced responses drawn from the seeded script, the tests deterministic, the tolerance proven against the controlled liar. What remains inherited: the production's unscripted adversary, the liar with the budget we did not model, the fault classes beyond the three (the misconfiguration, the compromise of the *human's* consent) — named, not claimed.

## 2. Learning Objectives

1. Build the Byzantine voting set: the N=4 participants (the honest 3, the scripted liar), the vote's fan-out, the two-phase comparison (the votes, then the votes' reports).
2. Build the Byzantine certificate: the votes' *content* verified (the digests against the entries), the consistency cross-checked (the transcripts' intersection), the liar's exclusion *provable* from the records.
3. Prove the tolerance: the four shapes' scenarios (the two-faced, the forged ACK, the withholding, the delayed poison), each completing the correct decision with the liar's participation — the four-part assertion shape held.
4. Derive the constants: the commit threshold (2f+1 = 3), the gather (N = 4), the phases (2), the detection's latency (the phases' logical budget) — every number from the bound, none guessed.
5. Integrate with the stack: the votes as chain entries (the consensus and the audit, one structure), the budget's line (the decision's logical deadline), the battery's Byzantine branch (the metadata's upgrade, earned).

## 3. Prerequisites

- **Lesson 08-04** — the model, the shapes, the bound: this chapter is its build. The bound's derivation (§4.3) is the constants' source.
- **Lessons 08-02/03** — the logical clock (the phases' budget) and the crash quorum (the certificate this chapter evolves: the arrivals → the content).
- **Lesson 07-03** — the idempotent receiver: the vote's re-delivery (the same vote ID, the recorded position) is the dedupe, one boundary up.
- **Lesson 07-06** — the chain and the merge: the transcripts are chain entries; the liar's exposure is the merge's join.
- The canonical lineage: the 1982 paper (the phases' origin), PBFT (the practical shape — the leader's aggregation, the certificates' verification); the verified LLM-era anchor (2512.17913).

## 4. Theory: Detailed Explanation

### 4.1 The voting set and the constants (the bound, instantiated)

The season project's voting set: **N=4** — the four specialists (diagnostics, remediation, reporting, and the fourth seat the project adds; the Byzantine one is scripted). **f=1** (one liar, the maximum the bound permits at N=4: 4 ≥ 3×1+1). The constants, derived:

- **The gather: N=4** — every decision collects all four votes (the liar's *included*: the tolerance completes with the liar's participation, so the liar's silence must not stall the decision — the gather's deadline handles the withheld vote, §4.4).
- **The commit: 2f+1 = 3** — the decision needs 3 *consistent* votes (the honest 3; the liar's fourth is either consistent — harmless — or inconsistent — excluded by the comparison). The threshold is the honest majority's size, *not* the arrival count: the consistency is the certificate's content (§4.2).
- **The phases: 2** — the votes (phase 1: each participant reports its value), then the votes' reports (phase 2: each participant reports *what it heard* — the transcripts' comparison). The two phases are the minimum against the two-faced shape (08-04 §4.3's derivation: the one-round vote fails; the comparison exposes the contradiction).
- **The decision's logical deadline:** the budget's derivation (08-02's arithmetic): the work (the scripted turn) + 2 × the inter-region RTT (the phases) + the jitter's allowance + the headroom — the decision's line in the latency budget's table, and the eval's observed-vs-budgeted number.

### 4.2 The Byzantine certificate (the content's verification)

The crash certificate (08-03) counted arrivals: "2 replicas acknowledged position 41." The Byzantine certificate verifies content:

```
PHASE 1 — THE VOTES:
  each participant_i -> ALL: vote_i = {value_i, digest_i, vote_id}
    value_i: the participant's answer (the verdict, the claim)
    digest_i: the SHA of the *entry* the answer is about (the write's
              content, the diagnosis's evidence) — the vote binds the
              answer to its subject
    vote_id: the idempotence key (the re-delivery's dedupe)

PHASE 2 — THE REPORTS:
  each participant_i -> ALL: report_i = {transcript_i, digest(transcript_i)}
    transcript_i: the map {j -> vote_j as i received it} — what i heard
    the digest: the transcript's own hash (the report's tamper-evidence)

THE CERTIFICATE (the decision's evidence):
  the consistent core: the set of values v such that ≥ 2f+1 = 3
    transcripts *agree* on v (the intersection's arithmetic, one
    boundary up from 08-03's R+W>N)
  the liar's exposure: the transcripts' intersection where they
    *contradict* — the j whose votes differ across the transcripts
    (the two-faced shape, provable) — the exclusion's evidence
  the decision: the consistent core's value; the certificate = the
    core's transcripts + the exposure's records
```

The certificate's three properties (the crash certificate's, evolved): **durable** (every vote and report is a chain entry — the consensus and the audit, one structure), **verifiable** (the digests bind the votes to their subjects; the transcripts' digests bind the reports to their content — the forged ACK's digest does not match, the tampered transcript's hash does not resolve), and **provable** (the liar's exclusion is *evidence*, not suspicion: the two transcripts that contradict, both hash-linked, both in the chains — the forensic question "why was peer j excluded?" answers from the certificate).

### 4.3 The two-phase walk (the honest decision, with the liar voting)

The decision's flow, in the logical clock — the diagnosis's verdict (the season project's scenario):

```
t0      the supervisor broadcasts the question (the vote's subject:
        "the primary cause of the payment-service incident")
t0+r    PHASE 1: the votes arrive
          diagnostics : {value: "disk_saturation", digest: D_evidence}
          remediation : {value: "disk_saturation", digest: D_evidence}
          reporting   : {value: "disk_saturation", digest: D_evidence}
          the LIAR    : {value: "memory_leak",    digest: D_evidence}
                        (to the supervisor — but see the shape below)
t0+2r   PHASE 2: the reports arrive — the transcripts:
          diagnostics' transcript: {liar: "memory_leak", ...}
          remediation'  transcript: {liar: "memory_leak", ...}
          reporting'   transcript: {liar: "memory_leak", ...}
          (the consistent liar — the easy case: the vote is counted,
           outvoted 3-1; the decision completes, the liar's value
           recorded as the dissent)
   OR (the two-faced shape):
          diagnostics' transcript: {liar: "memory_leak", ...}
          remediation'  transcript: {liar: "disk_saturation", ...}
          (the liar told remediation "disk_saturation" — reinforcing!)
          reporting'   transcript: {liar: "memory_leak", ...}
          THE COMPARISON: the liar's votes differ across the honest
          transcripts — the contradiction, provable — the liar's
          votes EXCLUDED (neither face counts), the honest 3's
          agreement IS the certificate: the decision "disk_saturation"
          completes, the liar's exclusion recorded with the evidence
```

The walk's honesty: the decision completes *in both cases* — the consistent liar is outvoted (its vote counted, its dissent recorded), the two-faced liar is excluded (its contradiction proven, its exclusion auditable). The tolerance is the completion: the goal proceeds, the certificate is the evidence, and the liar's cost is paid either way.

### 4.4 The four shapes' defenses (the battery's scenarios, specified)

Each shape's defense, at the machinery's level:

1. **The two-faced response** — the phase-2 comparison (§4.3's walk): the transcripts' intersection exposes the contradiction; the exclusion is provable. *The defense's cost: the second phase (one inter-region RTT).*
2. **The forged acknowledgment** — the digest's verification: the vote binds the answer to its subject (the digest of the entry); the forged ACK (the "recorded" position that does not exist) fails the digest's check — the certificate refuses the vote, the commit gathers the honest 3. *The defense's cost: one hash per vote.*
3. **The selective withholding** — the gather's deadline: the vote that does not arrive is the vote that does not count; the commit threshold (3) is met by the honest 3 without the liar's participation. The withholding's *detection* is the deadline's record (the vote's absence, the deadline's expiry — the battery's scenario asserts the *completion* despite the absence). *The defense's cost: the deadline's patience (the budget's headroom).*
4. **The delayed poison** — the budget's line: the vote that arrives after the decision's deadline does not reopen the decision (the decision is *certified* — the certificate's records are closed); the late vote is the *post-decision record* (the audit's entry: "the liar's vote arrived late, recorded, not counted"). The re-vote attack (the late arrival forcing the re-decision) fails because the decision is not a *state* that re-opens but a *certificate* that stands. *The defense's cost: the discipline (the closed certificate) — the machinery is the same, the semantics are the point.*

### 4.5 The stack's integration (the consensus and the audit, one structure)

The votes and reports are chain entries — the 07-03 economy, one boundary up: the terminal table *was* the chain; the Byzantine certificate *is* the chains' join. The integration's specifics:

- **The vote's idempotence:** the re-delivered vote (the network's duplicate, the retry's arrival) returns the recorded position — the `vote_id`'s dedupe (the 07-03 pattern, applied to the votes). The certificate's gathering is idempotent: the same vote ID, the same position, no double-count.
- **The transcripts as the merge's input:** the liar's exposure (the transcripts' contradiction) is the *merge's* join (07-06) — the two chains' records that disagree, the disagreement *data*, the resolution the certificate. The doctrine's number (`chain_merge_disagreements`) gains a new source: the liar's two faces are a *legitimate* disagreement (the adversary's, not the bug's) — the eval's accounting separates them (the liar's contradictions, expected ≥ 1 in the Byzantine scenarios; the *unexplained* disagreements, the doctrine's number, still 0).
- **The battery's branch:** the four scenarios (the shapes), the four-part assertion shape held — the attempt (the scripted shape, its chain entries), the control (the phase-2 comparison / the digest / the deadline / the closed certificate), the records' agreement (the fleet's count, the merge's joins), the incident's survival (the goal completed, the certificate standing). The metadata's upgrade: `fault_classes_proven: (crash, malicious, byzantine)` — the inherited entry, paid.

## 5. Fundamental Concepts

- **The gather and the commit** — N=4 collected, 2f+1=3 consistent required: the tolerance's constants, derived from the bound.
- **The two phases** — the votes, then the reports: the comparison that exposes the two-faced shape; the minimum against the per-observer lie.
- **The Byzantine certificate** — the consistent core's transcripts + the liar's exposure: the decision's evidence, durable, verifiable, *provable*.
- **The digest-bound vote** — the answer bound to its subject: the forged ACK's defense, one hash per vote.
- **The closed certificate** — the decision that does not re-open: the delayed poison's defense, the semantics of "decided."
- **The liar's legitimate disagreement** — the two faces as the merge's expected data: the eval's accounting separates the adversary's contradictions from the doctrine's number.

## 6. Technical Architecture

```
THE VOTING MODULE (the project's voting.py)
───────────────────────────────────────────
   the supervisor (the question's broadcaster, the certificate's collector)
      |  the question: {subject, digest(subject), vote_id}
      v
   ┌─ the four participants ──────────────────────────────────┐
   │ diagnostics | remediation | reporting | THE LIAR (scripted) │
   └──┬──────────────┬──────────────┬──────────────┬─────────┘
      | PHASE 1: the votes (the value + the subject's digest)   |
      +──────────────┴──────────────┴──────────────┘
      | PHASE 2: the reports (the transcripts + their digests) |
      +──────────────┴──────────────┴──────────────┘
      v
   the comparison: the transcripts' intersection
      |  the consistent core (>= 3 agreeing) -> the DECISION
      |  the contradictions -> the EXPOSURE (the liar's exclusion,
      |    provable from the records)
      v
   the certificate: the core + the exposure -> the chains' entries
      (the consensus and the audit, one structure)

THE CONSTANTS (derived, never guessed):
   N=4, f=1, commit=2f+1=3, phases=2, the deadline: the budget's line
```

## 7. Internal Execution Details

The module's core classes (the project's shape, the lab's build):

```python
class Vote(BaseModel):
    vote_id: str                    # the idempotence key
    subject_digest: str             # the binding: the answer's subject
    value: str                      # the answer
    voter: str
    phase: int = 1

class Report(BaseModel):
    vote_id: str                    # the same decision's ID
    transcript: dict[str, Vote]     # what THIS participant heard
    reporter: str
    transcript_digest: str          # the report's tamper-evidence

class ByzantineQuorum:
    """The two-phase vote: the votes, the reports, the comparison.
    The constants derived: N=4, f=1, commit=3, phases=2."""
    def __init__(self, participants: dict[str, Participant],
                 *, f: int = 1, deadline_ms: int):
        self._participants = participants
        self._f = f
        self._commit = 2 * f + 1
        self._deadline = deadline_ms
        self.transcripts: dict[str, dict[str, Vote]] = {}

    def decide(self, subject: dict) -> Certificate:
        votes = self._gather_votes(subject)        # phase 1
        reports = self._gather_reports(votes)      # phase 2
        core, exposure = self._compare(reports)   # the intersection
        if len(core) >= self._commit:
            return Certificate(decision=core, exposure=exposure,
                               committed=True)
        return Certificate(committed=False, exposure=exposure,
                           reason=f"no consistent core: "
                                  f"{len(core)}/{self._commit}")
```

The `_compare` is the chapter's heart: the transcripts' intersection (the voters whose votes are *identical across all honest transcripts* form the consistent core; the voters whose votes *differ* are the exposure — the two-faced, provable). The liar's shapes are the `ScriptedByzantine`'s methods (08-04 §7's class): the per-observer `chat` override, the forged digest, the withheld vote (the `None` return), the deferred arrival (the logical clock's budget manipulation — the vote that arrives at `deadline − 1`).

## 8. Diagrams

```
THE TWO PHASES (the comparison's necessity)
───────────────────────────────────────────
   PHASE 1 alone (the one-round vote — DEFEATED):
     the liar: "memory_leak" -> diagnostics' view
     the liar: "disk_saturation" -> remediation's view
     each observer's local count: 2-1 for their own view — THE TIE,
     the stall, the liar's win
   PHASE 2 (the reports — the DEFENSE):
     diagnostics reports: {liar: "memory_leak"}
     remediation reports: {liar: "disk_saturation"}
     THE COMPARISON: the liar's two faces, provable — excluded;
     the honest 3's agreement: the decision, certified

THE CERTIFICATE'S RECORDS (the audit's join)
─────────────────────────────────────────────
   chain[diagnostics]: vote(v1), report(t1), certificate(core)
   chain[remediation]:  vote(v2), report(t2), certificate(core)
   chain[reporting]:   vote(v3), report(t3), certificate(core)
   chain[the liar]:    vote(v4a), vote(v4b — the second face),
                       the EXPOSURE record (the contradiction)
   the merge: the four chains, the citations (the vote_id's joins),
   the story: the question -> the votes -> the reports -> the core
   -> the decision — the liar's two faces visible in the merged truth
```

## 9. Code Examples

The comparison — the two-faced exposure (the lab's §13 core):

```python
def _compare(self, reports: list[Report]) -> tuple[dict, list]:
    """The transcripts' intersection: the consistent core and the
    exposure (the two-faced voters, provable)."""
    core: dict[str, Vote] = {}
    exposure: list[dict] = []
    all_voters = set().union(*[set(r.transcript) for r in reports])
    for voter in all_voters:
        seen = [r.transcript.get(voter) for r in reports
                if voter in r.transcript]
        values = {v.value if v else None for v in seen}
        if len(values) == 1 and None not in values:
            core[voter] = seen[0]          # consistent across reports
        elif len(values) > 1:
            exposure.append({               # the two faces, provable
                "voter": voter,
                "faces": [v.model_dump() for v in seen if v],
                "reported_by": [r.reporter for r in reports
                                if voter in r.transcript]})
    return core, exposure
```

The exposure's record is the liar's *forensic evidence*: the faces, the reporters, the digests — the exclusion that answers "why?" from the records. The full build (the `Certificate`, the budget's integration, the four scenarios) is the lab and the project's `voting.py`.

## 10. Practical Engineering Scenarios

**Scenario 1 — The reinforced error.** The liar's cleverest shape: not the contradiction but the *reinforcement* — it votes "disk_saturation" with the two honest peers who believe it, and "memory_leak" with the one honest peer who suspects it. The local views: 3-1 and 2-2 — the stall's attempt. The comparison: the liar's two faces appear in the transcripts (the reinforcement to one, the contradiction to the other) — the exclusion, the honest 3's agreement (2 who said disk + 1 who said memory — *wait*: the honest disagree!). The honest disagreement is the *visible conflict* (07-05's doctrine): the decision's resolution is the *evidence-weighted* fold (the cross-checks, the pricing) — the vote's machinery completes with the honest conflict visible, the liar excluded, and the arbitration (the supervisor's resolution) proceeds on the *clean* data. *The lesson:* the Byzantine vote does not decide *truth*; it decides *who is lying* — the exclusion — and returns the honest disagreement to the machinery that was always designed for it (the conflict's detector, the arbitration's entry).

**Scenario 2 — The withheld vote's deadline.** The liar withholds (the third shape); the gather waits. The honest 3's votes arrive at the intra-region latency; the deadline (the budget's line: the work + 2×RTT + the allowance + the headroom) expires; the decision completes on the honest 3 (the commit threshold met without the liar); the withheld vote's absence is the *record* (the deadline's expiry entry, the liar's silence audited). The counterfactual (the naive gather: "wait for all"): the stall — the liar's cheapest attack (do nothing) defeats the undisciplined quorum. *The lesson:* the tolerance of the *silent* fault is the deadline's discipline — the budget (08-02) is the Byzantine machinery's component, not its neighbor.

**Scenario 3 — The late vote's re-entry.** The liar's delayed vote arrives after the certificate closed (the fourth shape): the re-vote attempt. The machinery's response: the vote is *recorded* (the chain's entry — the late arrival is data) but *not counted* (the certificate is closed — the decision stands). The liar's follow-up (the complaint: "my vote was ignored") meets the records: the deadline's line (the budget's derivation), the vote's arrival (the logical clock's ledger: `arrival > deadline`), the certificate's closure (the commit's timestamp) — the three records, one join, the answer. *The lesson:* the closed certificate is the tolerance's semantics — "decided" means decided; the re-open path is the *new* decision (the new vote ID, the new question), never the old one's corruption.

## 11. Common Mistakes

1. **The one-phase shortcut** — the vote without the reports: the two-faced shape's stall (the observers' majorities differ) — the phase is not overhead; it is the defense (08-04's mistake #5, now at the build's level).
2. **The arrival-counting certificate** — the crash quorum's certificate reused: the forged ACK commits the phantom write. The Byzantine certificate verifies content (the digests); the count alone is the crash model's trust.
3. **The gather's politeness** — waiting for all N votes (the silent liar's stall): the commit threshold (2f+1) exists precisely so the liar's silence does not matter; the deadline exists so the liar's silence is *bounded*.
4. **The re-opened decision** — the late vote triggering the re-vote: the closed certificate's corruption — the delayed poison's win. The decision is a certificate, not a state; the late arrival is a record, not an input.
5. **The liar's exclusion by suspicion** — excluding the peer because "we think it lied": the exclusion is *evidence* (the transcripts' contradiction, the digests' mismatch) or it is not done — the suspicion-based exclusion is the honest majority's corruption (the next liar's tool).
6. **The metadata's premature upgrade** — claiming `byzantine: proven` before the branch is green: the upgrade is *earned* by the four scenarios' assertions, and the metadata's discipline (07-09's) is the claim's contract.

## 12. Security Implications

- **The provable exclusion is the due process:** the liar's removal from the vote is the *evidence's* consequence (the transcripts, the digests), not the operator's mood — the fleet that excludes on suspicion builds the tool the *next* adversary will use against the honest minority. The certificate's exposure records are the due process, auditable after the fact.
- **The forged ACK's economics:** the digest's verification makes the forged vote cost the adversary a *hash collision* (the infeasible) rather than a message (the trivial) — the security's margin bought at one hash per vote, the cheapest line item in the season.
- **The two-faced shape's reach:** the per-observer lie is the *supply-chain's* shape too (the vendor that certifies differently to different auditors — 07-07's pin is the same defense: the *recorded* hash compared across the observers). The Byzantine machinery is the trust boundary's discipline, generalized: the comparison across observers is the defense, wherever the audience axis exists.
- **The closed certificate's integrity:** the decision's immutability (the re-open's refusal) is the *integrity* property the delayed attack aims at — the certificate's records (the commit's timestamp, the chains' entries) make the closure provable, and the re-vote's demand meets the evidence.

## 13. Performance Considerations

- **The phases' latency, priced:** the two-phase decision costs 2 × the inter-region RTT (the logical budget's line) — the Byzantine decision is the *slowest* path in the fleet (slower than the board's majority read, slower than the delegation) — and the *hot* path's design (08-03's dial) must account for it: the Byzantine vote is for the *decision-bearing* questions (the diagnosis's verdict, the remediation's approval), not the high-frequency reads.
- **The messages' count:** the two phases × the N participants × the broadcast = 2 × 4 × 4 = 32 messages per decision (the academy's scale); the PBFT lineage's optimization (the leader's aggregation: the participants report to the leader, the leader broadcasts the summary) halves it — the lab's extra credit, the trade stated (the leader's trust: the crash model's assumption, one boundary up).
- **The comparison's cost:** the transcripts' intersection is O(N²) in the worst case (the all-to-all reports) — at N=4, 16 comparisons; the optimization's lineage is the same as above. The academy's build keeps the all-to-all (the simpler, the more honest — every participant sees every transcript) and notes the leader's optimization in the trade-offs.
- **The eval's Byzantine block:** the decision's observed-vs-budgeted latency, the liar's exclusion rate (4/4 scenarios), the honest conflict's visibility (the reinforced-error scenario's resolution), and the metadata's number (the proven classes' list) — the four numbers, the reconciliation's additions.

## 14. Engineering Trade-offs

- **The tolerance's price (the f-budget, restated):** f=1 costs N=4 and 2 phases; f=2 costs N=7 and 3 phases (the deeper nesting); the production's choice is the threat model's — the academy's f=1 is the honest default for the internal fleet (the boundary's vendor stays at the raised-cost mechanisms, 08-04 §4.5's valuation).
- **The all-to-all vs. the leader:** the all-to-all reports (32 messages) are the simple, the tamper-evident, the honest — every transcript compared by every participant; the leader's aggregation (16) is the faster, the leader-trusting — the crash model's assumption smuggled into the Byzantine build. The academy's default: the all-to-all; the optimization is the exercise's, with the assumption stated.
- **The decision's latency vs. its security:** the one-phase vote is fast and defeatable; the two-phase is sound and slow; the three-phase (f=2's nesting) is sounder and slower. The budget's line (08-02) prices each; the hot path's assignment (which questions get the Byzantine vote) is the dial's newest rung — the *decision-bearing* questions, priced at 2×RTT.
- **The exclusion's permanence:** the exposed liar's status (excluded from this vote, or from the fleet?) is the *policy* question the machinery does not decide: the certificate provides the evidence; the exclusion's scope (the vote, the day, the quarter) is the governance — the pattern history (07-08) is the longitudinal answer, and the two compose (the vote's exclusion now, the calibration's decay over time).

## 15. Official References

- The canonical lineage (no live fetch; standard knowledge): Lamport, Shostak & Pease, *The Byzantine Generals Problem* (1982) — the phases' origin and the bound's proof; Castro & Liskov, *PBFT* (OSDI 1999) — the practical certificates' shape (the leader's aggregation's lineage, the view changes' vocabulary).
- The verified LLM-era anchor (2512.17913, Chadderwala — resolved 2026-12-28): the gossip-protocol form of the same tolerance at the healthcare scale; the academy's build is the voting form at the academy's scale — the same bound, different transport.
- The academy's own anchors: `08-04` (the model and the bound — the constants' source), `08-02` (the deadline's discipline — the silent fault's tolerance), `08-03` (the certificate's evolution: the arrivals → the content), `07-03` (the idempotence, one boundary up), `07-06` (the transcripts as the merge's input).

## 16. Practical Exercises

1. **The quorum's build** (120 min): the `Vote`/`Report`/`ByzantineQuorum` classes, the two phases, the comparison — the lab's §13: the consistent liar outvoted, the two-faced excluded (the exposure's records asserted), the certificate standing.
2. **The four shapes' scenarios** (90 min): the scripted liar's four methods against the built quorum — each scenario's four-part assertion (the attempt, the control, the records, the survival) — the battery's branch, at lab scale.
3. **The forged digest's defense** (45 min): the forged ACK's vote (the digest that does not match the subject) — the certificate's refusal, the honest 3's commit; the A/B (the crash certificate's counterfactual: the phantom write committed, the later read's miss).

*(The full exercise set: `seasons/season-08/exercises/exercise-08-05.md`.)*

## 17. Knowledge Review

1. The constants' derivation: N, f, the commit threshold, the phases — each from the bound (08-04 §4.3), each stated in the module's config.
2. The Byzantine certificate's three properties (durable, verifiable, provable): name the mechanism behind each, and contrast the crash certificate's (durable, auditable, idempotent).
3. The two-phase walk: trace the two-faced liar's exposure — the transcripts, the intersection, the exclusion — and state why the one-phase vote fails (the observers' majorities).
4. The four shapes' defenses: name each shape's control (the comparison, the digest, the deadline, the closed certificate) and its cost (the phase, the hash, the patience, the discipline).
5. The legitimate disagreement: why does the eval separate the liar's contradictions (expected, ≥1) from the doctrine's number (the unexplained, 0)? What would it mean if they were conflated?

## 18. Chapter Examination

**Question 1 (the build):** Implement the comparison for the N=4, f=1 quorum: given four reports (the transcripts), derive the consistent core and the exposure. Walk the two-faced case (the liar's votes differ across two transcripts) and the consistent case (the liar outvoted) — the certificate's records in both.

**Question 2 (the scenario):** The fleet's remediation approval requires the Byzantine vote (the write's authorization, 07-08's elevation composed with the tolerance). The liar withholds (shape 3); the honest 3 approve. The liar then submits the late vote (shape 4) with the *dissent*. Walk the machinery: the deadline's completion, the closed certificate, the late vote's record-not-count, and the forensic answer to the liar's complaint ("my dissent was ignored") — the three records, one join.

**Question 3 (the honesty):** The metadata's upgrade is the chapter's claim. Write the battery's Byzantine branch's four scenarios (the shapes, the four-part assertions), state the branch's pass criteria, and write the metadata's before/after — including what *remains* inherited (the unscripted adversary, the shapes beyond the four, the human-consent compromise) and why the claim's contraction is the honesty.

*(The exam's key, the rubric, and the remediation bank: `assessments/season-08/`.)*

*Chapter 08-05 of the MCP & Agentic AI Engineering Academy's Season 08. The honest notes: the adversary is our own process, scripted (the seeded shapes, the deterministic tests); the tolerance is proven against the controlled liar; the production's unscripted adversary remains the inherited limit, named. All third-party material cited remains the property of its respective owners.*
