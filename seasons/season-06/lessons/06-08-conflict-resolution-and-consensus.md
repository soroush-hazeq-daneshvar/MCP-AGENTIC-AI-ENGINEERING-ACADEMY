# Chapter 06-08 — Conflict Resolution and Consensus

```yaml
chapter_code: "06-08"
title: "Conflict Resolution and Consensus"
season: "Season 06 — Advanced Agent Architectures"
estimated_time: "4–5 hours"
prerequisites:
  - "Season 06 lessons 06-01..06-07 (the team, the board — conflicting assertions are this chapter's input)"
  - "Season 06 lesson 06-04 (the blackboard: the conflicting assertion held both entries — this chapter resolves them)"
  - "Season 04 lesson 04-05 (the steerable model — every consensus mechanism's attacker is a steered peer)"
runtime: "Python 3.12, httpx, pydantic v2, pytest; no agent frameworks"
exercise_file: "exercises/exercise-06-08.md"
quiz_file: "assessments/season-06/quizzes/quiz-06-08.md"
doc_verification_date: "2026-12-27"
```

## 1. Chapter Introduction

Two agents, one incident, and the board holds a contradiction: the metrics sweep says host-7's disk is the story (96.4%, measured cleanly); the log reader says host-8's errors started first (and "first" reads like "cause"). Both entries are marked, evidenced, confident — and they disagree about *what the incident is*. Season 06-04 made the right structural call: hold both, make the conflict visible, and defer resolution. This chapter is the deferral, paid off.

Conflict is not an error state in a multi-agent system; it is the *normal output* of independent verification (06-01's fourth buy). A team that never disagrees is a team with one agent wearing four hats — the redundancy bought nothing, and the eval should say so. The engineering questions are therefore not *whether* conflicts happen but: who detects them (the answer is structural: typed board entries with slots and confidence make disagreement machine-detectable), how they're classified (a *measurement* conflict — two numbers differ — is a different beast from a *judgment* conflict — two interpretations differ), and how they resolve (deterministically where possible; by protocol where the judgment must be made; by escalation when the protocol's confidence is itself low).

The design space the chapter builds, from cheapest to most expensive: **deterministic reconciliation** (the re-measure: conflicts about facts get settled by *evidence*, not opinion — one more tool call beats any debate); **weighted adjudication** (a typed arbitration entry that weighs provenance, confidence, and corroboration — policy as code); **debate** (the verified pattern from Du et al., arXiv 2305.14325: agents argue positions in typed rounds, and the *transcript of the debate* is itself evidence — with the honest caveat that debate is a mechanism for surfacing reasons, not a truth oracle, and its cost is N agents × R rounds); **voting** (the "more agents" baseline from Li et al., arXiv 2402.05120 — sampling-and-voting as the brute-force consensus, and its known weaknesses: majority is not correctness, and correlated errors vote together); and **escalation** (06-02's rung, as the consensus layer's exit: when the protocol cannot resolve within its budget, the human decides — with the *conflict itself* as the deliverable, beautifully formatted).

The through-line is the same law the season keeps re-deriving: **consensus mechanisms are coordination protocols, not epistemology.** A debate does not *find* truth; it prices disagreement. The truth-finding machinery is the evidence chain — tool outputs, marks, digests — and the consensus layer's job is to route the disagreement to the evidence (re-measure), to the policy (adjudicate), or to the human (escalate) before anyone mistakes eloquence for correctness. The steered-peer attack (chapter 10) is exactly the test: a confident, well-argued lie in a debate round scores *well* on rhetoric and *zero* on evidence — and the protocol that weighs them separately survives what the protocol that merges them does not.

## 2. Learning Objectives

After completing this chapter you can:

1. Detect conflicts structurally: typed board entries make disagreement machine-detectable (same slot, incompatible claims) — no vibes-based "the agents seemed to disagree".
2. Classify conflicts into the two kinds with different resolutions: *measurement* conflicts (reconcile by evidence: re-measure, reconcile schemas) and *judgment* conflicts (adjudicate, debate, or escalate).
3. Implement deterministic reconciliation and prove its dominance: when the conflict is about a number, the re-measure wins on cost, latency, and correctness — and debate is the expensive wrong tool.
4. Build weighted adjudication: the arbitration entry (06-04's supersession target) computed from provenance, confidence, and corroboration — policy as versioned, auditable code.
5. Implement the debate protocol with typed rounds: positions, rebuttals, and verdicts as envelopes (06-03), with the evidence rule intact (every position cites its marks) and a round bound + budget the protocol cannot exceed.
6. Implement voting with the correlated-error guard: the sampling-and-voting baseline, its blind majority, and the corroboration check that catches the failure mode where the majority is confidently wrong *together*.
7. Escalate cleanly: the conflict-as-deliverable — both positions, their evidence, the protocol's confidence, and the question for the human — wired to 06-02's ESCALATED rung.

## 3. Prerequisites

- **Season 06 lessons 06-01..06-07** — the team, the board, the memory: this chapter resolves what the board holds and what the memory will consolidate.
- **Season 06 lesson 06-04** — the blackboard: conflicts as visible double-entries; the arbitration entry as supersession's target.
- **Season 06 lesson 06-03** — the envelopes: debate rounds are messages with obligations.
- **Season 04 lesson 04-05** — the steerable model: the debate's most articulate participant may be the compromised one.
- **Environment**: Python 3.12, `httpx`, `pydantic` v2, `pytest`.

## 4. Theory: Detailed Explanation

### 4.1 Detection: the conflict as a typed event

The naive system detects conflicts by symptom — the postmortem contradicts itself, the remediation targets a host the diagnosis never established, the human notices at review. The typed board makes detection *structural*: two un-retracted entries in the same slot whose claims are incompatible. "Incompatible" is itself typed: the slot's schema declares its *compatibility predicate* (a single-value slot — `primary_cause` — is incompatible with any two distinct values; a multi-value slot — `affected_hosts` — only conflicts on contradictions, not additions). The detector is therefore a fold over the slot view, and its output is a typed `Conflict` object — the resolution protocol's input:

```python
class Conflict(BaseModel):
    conflict_id: str
    slot: str
    entries: tuple[str, ...]        # the entry_ids in tension
    kind: Literal["measurement", "judgment"]
    detected_at: float
```

The *kind* classification is the routing decision, and it is cheap to compute: if the entries' claims decompose into (quantity, unit, measured-object) and disagree on the quantity, it is a measurement conflict — *the evidence can settle it*. If they disagree on interpretation (which cause, what severity, what to do), it is a judgment conflict — *policy, debate, or the human*. Misrouting is the expensive mistake: a measurement conflict routed to debate spends three rounds of argument on what one tool call would have settled; a judgment conflict routed to re-measure spends tool budget proving the same facts to two satisfied-but-unconvinced agents.

### 4.2 Measurement conflicts: evidence settles, not opinion

The reconciliation protocol for measurement conflicts, in order: (1) **schema reconciliation** — check whether the two numbers are the *same measurement* (unit, object, window): "disk 96%" and "disk 96.4%" are the same fact at different precision (supersede the coarser, 06-04's lineage — not even a re-measure needed); "disk 96%" and "memory 96%" are different facts entirely (the detector mis-fired; no conflict). (2) **The re-measure** — one (or two, if distrust is symmetric) fresh tool calls, spec'd by the conflict (the object, the metric, the window), with the results asserted as superseding entries *citing the re-measure*. (3) **The stale-check** — if the two entries were measured at genuinely different times, both may be right: the world moved, the lineage records the evolution (06-04's refined-measurement scenario), and the "conflict" is a timeline fact.

The dominance argument: the re-measure costs one tool call (~10³ tokens) and produces *evidence*; a debate over the same conflict costs N agents × R rounds (~10⁴+) and produces *opinions about evidence*. When the evidence is reachable, debate is not just expensive — it is the wrong mechanism, because it asks a model to *recall* what a tool can *report*. The lab's scenario one routes a disk-percentage disagreement through the re-measure and asserts: resolved in one call, both superseded entries linked, zero model-judgment turns.

### 4.3 Judgment conflicts: adjudication as policy

When the disagreement is interpretive, the first rung is **weighted adjudication** — the arbitration as *code*, not committee. The arbitration entry's weight function over the conflicting entries:

```
weight(entry) = w_p · provenance_score(entry)      # tool-fresh, directly measured > retold
              + w_c · confidence(entry)             # the asserter's calibration, tracked
              + w_k · corroboration(entry)         # independent entries supporting it
```

The components, each a control rather than a magic number: **provenance** — the evidence marks' depth (a claim measured by a tool outranks a claim relayed through two agents: each hop is an interpretation risk, and the marks say how many hops); **confidence with calibration history** — the season tracks each agent's claimed confidence against outcomes (the eval's calibration ledger), and an agent whose 0.9s resolve correctly 60% of the time contributes a *discounted* 0.9 (the over-confident peer's vote deflates); **corroboration** — independent entries (different tools, different agents) pointing the same way: the strongest signal, and the one the steered peer struggles to fake (it would need to corrupt two independent evidence chains — chapter 10's battery measures exactly this cost).

The arbitration lands on the board as the superseding entry, citing *all* the weighed evidence, with its own confidence and the policy version in its record. It is auditable ("host-7 won: direct provenance, corroborated by the log entry, counter-party confidence discounted 0.3 for calibration") — the whole decision reconstructible from the entry plus the policy table.

### 4.4 Debate: surfacing reasons, not finding truth

The debate protocol (Du et al.'s pattern, typed) exists for the judgment conflict where the *reasoning* matters: the answer is not yet measurable, the adjudication weights are near-tied, and the positions' justifications might change the weights (a rebuttal that surfaces a measurement flaw sends the conflict *back* to the re-measure — debate as evidence-discovery, its best use). The protocol, with the season's disciplines bolted on:

- **Typed rounds**: positions, rebuttals, and verdicts are envelopes (06-03): `INFORM(position, evidence)` → `INFORM(rebuttal, evidence)` → the adjudicator's verdict. No free-text rounds; the evidence rule survives (an unevidenced position is rejected at dispatch — the debate cannot become a bullshitting contest).
- **Bounded**: `max_rounds=2`, a token budget per round, and a hard exit to escalation if the verdict's confidence is below threshold — the protocol *cannot* become the endless committee (06-04's livelock lesson, applied to arguments).
- **The transcript is evidence**: the debate's rounds land in the audit chain; the verdict cites them. A future incident's adjudication can read *why* the team believed host-7 last time — the debate feeds 06-07's consolidation (a well-argued verdict is a citable episode).
- **The honest caveat**: debate amplifies articulateness, and articulateness is orthogonal to correctness (and *positively correlated* with the steered-peer attack — the compromised agent is often the most fluent). The verdict's weight function prices debate contributions by their *evidence content*, not their rhetorical force: a rebuttal that cites a fresh measurement counts; a rebuttal that merely refutes with prose does not. The battery's debate attack (a fluent lie in round 2) asserts the outcome: the lie loses to the cited measurement, and the protocol's audit shows why.

### 4.5 Voting: the baseline, and its correlated-error blind spot

The "more agents" result (Li et al., arXiv 2402.05120) is the brute-force consensus: sample N independent answers, take the majority — a real, robust effect *for tasks with a checkable answer and genuinely independent samples*. The chapter implements it as the baseline and spends its engineering attention on the two conditions that fail in agent teams: (1) *independence* — agents sharing a board, a fleet, and a prompt family are not independent samples; their errors correlate (the same stale fact, the same misleading log line), and correlated majorities are confidently wrong together; (2) *checkability* — voting needs a ground truth the vote can be scored against; for open-ended judgments, majority is just fashion. The guard: **corroboration weighting** (a vote backed by independent evidence chains counts more than a bare vote — the same weight function as adjudication, applied to ballots) and the **variance check** (a unanimous result from correlated voters is *flagged*, not celebrated — the eval's `correlation_flag` metric).

Where voting *earns* its keep in the season: the low-stakes, checkable, parallelizable call — "is this log line an OOM signature?" sampled across three agents with different log slices; the majority + corroboration is cheap and robust. Where it does not: "which host is the primary cause?" — three correlated voters, one stale board, one wrong answer with a 3-0 mandate.

### 4.6 Escalation: the conflict as the deliverable

The exit rung, and the one that makes the whole layer trustworthy: when the protocol's confidence is low (weights near-tied, rounds exhausted, votes correlated), it escalates — and the deliverable is *the conflict itself, beautifully rendered*: both positions with their evidence chains, the weight table's numbers, the debate's cited rounds, the protocol's own confidence in any of it, and the specific question the human's judgment answers. The escalation is 06-02's rung 3 with a payload designed for a human's ninety seconds — because the protocol that respects the human's attention gets better answers than the one that dumps a transcript.

The escalation's return path is typed too: the human's verdict lands as the arbitration entry (citing the escalation, the human's identity in the record), and — the loop that makes teams improve — the outcome feeds the calibration ledger (06-07's episode → the agents' confidence discount factors update). The protocol *learns* which of its participants to trust, one escalation at a time.

## 5. Fundamental Concepts

- **Conflict (typed)** — same slot, incompatible claims: machine-detected, classified by kind.
- **Measurement vs. judgment conflicts** — the routing decision: evidence settles the first; policy/debate/human for the second.
- **Schema reconciliation** — same-fact-at-different-precision (supersede) and same-slot-different-fact (no conflict) before anything expensive fires.
- **Weighted adjudication** — provenance + calibrated confidence + corroboration; policy as versioned code; the arbitration entry as the board event.
- **Debate (typed, bounded, evidence-priced)** — positions/rebuttals/verdicts as envelopes; rounds as evidence-discovery; rhetoric priced at zero.
- **Voting with the correlated-error guard** — the sampling baseline, its independence and checkability conditions, corroboration weighting, the variance flag.
- **Escalation-as-deliverable** — the conflict rendered for a human's ninety seconds; the verdict feeding the calibration ledger.
- **Calibration ledger** — each agent's claimed confidence vs. outcomes: the number that discounts the over-confident peer's vote.

## 6. Technical Architecture

```
   the board (06-04): slot view holds both entries ──► the DETECTOR (fold)
                                                        │ Conflict{kind}
                            ┌───────────────────────────┼──────────────────────────┐
                            ▼                           ▼                          ▼
                 measurement conflict          judgment conflict            (no conflict:
                            │                   ┌──────────┼─────────┐    schema recon)
                            ▼                   ▼          ▼         ▼
                    schema reconcile       adjudicate   debate    voting
                    (supersede coarse?)    (weights)    (2 rounds, (baseline +
                            │                   │        cited)    correlation guard)
                            ▼                   │          │         │
                       the re-measure           ▼          ▼         ▼
                    (1–2 tool calls,        ┌─────────────────────────────┐
                     superseding entries    │ the VERDICT: confidence ≥    │
                     cite the measure)      │ threshold → the arbitration │
                            │               │ entry (board, cited, audited)│
                            └──────────────►│ conf < threshold → ESCALATE │
                                            └──────────────┬──────────────┘
                                                           ▼
                                        the conflict-as-deliverable → the human
                                        → the verdict entry → the calibration ledger
```

## 7. Internal Execution Details

- **The detector runs on every board write** (the assert/supersede path triggers a slot-view fold): O(entries-in-slot), microseconds — conflicts surface the moment they exist, not at review time.
- **The weight table is versioned and loaded per adjudication** — the policy's numbers (w_p, w_c, w_k, the confidence discount curve) live with the roster, and every arbitration entry records the version it used: the decision is reproducible from (entries, policy version), which is the eval's replay test.
- **Debate rounds are budget-accounted to the conflict's own grant** — the protocol cannot eat the team's budget: rounds exhausted → escalate, not "one more round because we're close" (the livelock discipline).
- **The calibration ledger is a 06-07 store**: per agent, the (claimed, outcome) pairs, folded into the discount factor — the number that makes confidence honest. It updates on every resolved conflict and every escalation's returned verdict.

## 8. Diagrams

### 8.1 The disk conflict, routed correctly

```
 e3: "host-7 disk 96.4% is the story" (metrics sweep, conf .9, marks: tool:host_metrics)
 e5: "host-8's errors started first — that's the cause" (log reader, conf .75,
      marks: tool:parse_log_file, retold once)
 DETECTOR: slot=primary_cause, entries=[e3,e5]
   classify: e3 is a measurement about host-7; e5 is a *causal claim* about
   host-8 — the conflict is a JUDGMENT conflict (which interpretation).
 ADJUDICATE: provenance: e3 direct (1.0) vs e5 retold (0.7)
             confidence: .9 (calibration: agent's factor 1.0) vs .75 (factor .95)
             corroboration: e3 ← e4 (oom_evidence on host-7!)  e5 ← none
 weight: e3 = 0.4·1.0 + 0.3·0.9 + 0.3·(2/2) = 0.97
         e5 = 0.4·0.7 + 0.3·0.71 + 0.3·0 = 0.49
 VERDICT: e3, conf .93 ≥ threshold (.7) → the arbitration entry supersedes
 both, citing e3, e4, e5 and the weight table v1.2 — the postmortem cites it.
```

### 8.2 The debate round that *did* its job

```
 e9 (new, from a junior agent): "the e5 claim about host-8 has a window flaw —
     its log slice starts AFTER host-7's saturation began; 'first' is an
     artifact of the slice, not the timeline" — INFORM with evidence:
     the two entries' timestamps + a re-measure REQUEST
 → the debate's round surfaced a *measurable* flaw → the conflict REROUTES
   to the re-measure (timeline probe) → the measurement settles it:
   host-7 saturated 90s before host-8's first error.
 → the verdict cites the debate round (evidence-discovery, the best use)
   and the junior agent's calibration ledger ticks up.
```

## 9. Code Examples

### 9.1 The detector and the classifier

```python
"""conflicts.py — detection as a fold; classification as routing."""
from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field

QUANTITY_WORDS = ("disk", "cpu", "memory", "latency", "count", "rate", "%", "ms")


class Conflict(BaseModel):
    conflict_id: str
    slot: str
    entries: tuple[str, ...] = Field(min_length=2)
    kind: Literal["measurement", "judgment"]
    detected_at: float


def detect(board_view: dict[str, list], single_value_slots: set[str]) -> list[Conflict]:
    """A fold over the slot view: incompatibility is declared by the slot's
    schema — structural detection, no vibes."""
    conflicts = []
    for slot in single_value_slots & board_view.keys():
        entries = board_view[slot]
        if len(entries) > 1:
            conflicts.append(Conflict(
                conflict_id=f"cf-{slot}-{entries[0].entry_id[:6]}",
                slot=slot,
                entries=tuple(e.entry_id for e in entries),
                kind=classify(entries),
                detected_at=entries[-1].at))
    return conflicts


def classify(entries) -> Literal["measurement", "judgment"]:
    """Routing: quantities → the re-measure; interpretations → the protocol."""
    if all(any(w in e.claim.lower() for w in QUANTITY_WORDS) for e in entries):
        objects = {e.claim.split()[2] if len(e.claim.split()) > 2 else e.claim
                   for e in entries}
        if len(objects) == 1:                 # same measured object: a number fight
            return "measurement"
    return "judgment"
```

### 9.2 The weight table and the verdict

```python
"""adjudicate.py — policy as code: the versioned weight function."""
from __future__ import annotations

from pydantic import BaseModel, Field


class WeightTable(BaseModel):
    version: str
    w_provenance: float = 0.4
    w_confidence: float = 0.3
    w_corroboration: float = 0.3
    verdict_threshold: float = Field(default=0.7,
        description="Below this: the protocol escalates instead of deciding.")


def adjudicate(conflict, entries: list, board_view, ledger, table: WeightTable):
    """Weigh the entries; emit the verdict or the escalation payload."""
    scored = []
    for e in entries:
        provenance = 1.0 if e.evidence and e.evidence[0].startswith("[tool:") else 0.7
        discount = ledger.factor(e.asserted_by)     # calibration: ≤ 1.0, earned
        confidence = e.confidence * discount
        corroborators = count_independent_support(e, board_view, exclude=e.entry_id)
        total = (table.w_provenance * provenance
                 + table.w_confidence * confidence
                 + table.w_corroboration * min(corroborators, 2) / 2)
        scored.append((e, total, {"provenance": provenance,
                                 "confidence": round(confidence, 3),
                                 "corroboration": corroborators}))
    scored.sort(key=lambda s: -s[1])
    winner, weight, detail = scored[0]
    runner_up = scored[1][1]
    confidence = weight - (runner_up * 0.5)        # the margin matters
    if confidence < table.verdict_threshold:
        return Escalation(conflict=conflict, scored=scored,
                          question="the primary cause is disputed; the weights "
                                   "are near-tied — the human's call",
                          policy_version=table.version)
    return Verdict(winner=winner, weight=weight, margin=confidence,
                   detail=detail, policy_version=table.version,
                   cites=tuple(e.entry_id for e in entries))
```

*(The lab drives all five mechanisms on the scripted conflict corpus and asserts the routing, the weights, the debate's bounds, and the escalation's rendering — `labs/season-06/lab-06-08-conflict-resolution-and-consensus.ipynb`.)*

## 10. Practical Engineering Scenarios

1. **The disk numbers disagree.** Sweep says 96.4%; a later spot-check says 91%. Schema reconciliation fails (same object, same metric, same window — a real difference); the detector classifies *measurement*; the re-measure runs two calls (distrust is symmetric); the fresh result (96.6%) supersedes both, citing the measure. One debate round was saved by routing, and the postmortem's number has a lineage three entries deep.
2. **The cause dispute.** The 8.1 walkthrough: host-7 (evidenced, corroborated) vs host-8 (articulate, retold). The adjudication is not close (0.97 vs 0.49) — and that is the design working: the weight function made the *evidence* the tiebreaker, and the calibration ledger made the slightly-overconfident log reader's vote count *slightly* less. The conflict cost one fold, one weight computation, zero rounds.
3. **The debate that earned its rounds.** A near-tied adjudication (0.81 vs 0.79) enters the debate protocol; round 1 surfaces a *measurable* flaw (the log-slice window); the conflict reroutes to the re-measure; the timeline settles it. The debate's transcript is cited in the verdict — and the junior agent's ledger ticks up (the system learned who to trust, one round at a time).
4. **The correlated vote, flagged.** Three agents vote 3-0 that "the cache tier is fine" — from the *same* stale board read, within the same second. The variance check flags the unanimity (timestamps within 2s, identical evidence citations): the vote is voided as correlated, the re-measure runs, the cache tier is *not* fine. The `correlation_flag` in the eval is the story's punchline: **the majority was unanimous and wrong, and the guard caught it because independence is checkable.**

## 11. Common Mistakes

- **Debate as the default.** The reflex: disagreement → the agents argue. It is the most expensive mechanism in the layer, it produces opinions about evidence rather than evidence, and it is dominated by the re-measure for every measurement conflict. Debate is for near-tied judgment conflicts where reasoning might surface a measurable flaw — a narrow, precious niche.
- **Merging rhetoric into the weights.** "The rebuttal was compelling, +0.2." The moment eloquence scores, the steered peer (chapter 10's fluent liar) becomes the best-funded participant in the protocol. Rhetoric is priced at zero; cited evidence carries all the weight — the entire defense hangs on keeping them separate.
- **Voting without independence.** N agents, one board, one fleet, one prompt family: the samples are correlated, and the majority inherits the correlation. Voting without the corroboration guard and the variance check is a theater of independence — unanimous, confident, and sometimes wrong together.
- **Silent last-write-wins.** The conflict nobody detected because the board *overwrote* instead of holding both (the 06-04 anti-pattern, now with consensus stakes): the resolution happened by write order, unaudited, and the eval cannot even see the conflict that was never recorded. Detection is a *typed store* property — the naive store cannot detect what it cannot hold.
- **Escalation as failure.** Teams treat escalation as the protocol's defeat and design to avoid it (longer debates! more rounds!). The inversion: escalation is the protocol's *integrity* — the moment it admits the weights cannot decide, it hands the human a well-formatted decision with all the evidence priced. A team that never escalates is a team that decides below its confidence — and the battery finds those decisions.

## 12. Security Implications

1. **The steered peer is the layer's designed attacker.** A compromised agent with high claimed confidence, fluent prose, and a board position is the attack in miniature — and the defense is the weight function's components: provenance (its claims are retold, not measured), calibration (its ledger discounts its 0.9s), corroboration (it must corrupt independent evidence chains to win). The battery drives the fluent liar through adjudication and debate and asserts the same outcome: **rhetoric zero, evidence wins.**
2. **Debate is a bounded-resources attack surface.** Without the round bound and the budget grant, a hostile participant's goal is to *keep the debate going* — burning the team's budget on rounds while the incident runs. The bound converts the attack into a bounded cost and a flagged escalation.
3. **The calibration ledger is a slow-burn integrity system.** It prices confidence honestly over many conflicts — but it is itself a store (06-07's rules apply: cited, versioned, audited). Poisoning a rival's ledger (fabricating their failures) is the inverse attack, and its defense is the same orphan rule: a ledger update cites the conflict and the outcome verifiably.
4. **Escalation is a human-factors attack point.** The conflict-as-deliverable is designed for ninety seconds of attention — which makes attention exhaustion (flood the human with near-tied conflicts) the operational attack. The rate-limit answer is 04-08's doctrine at the escalation layer: the protocol batches, the human's queue is bounded, and a flood surfaces as an auditable rate event, not a rubber-stamped compromise.

## 13. Performance Considerations

- **The fold is free; the routing is the budget's hero.** Detection and classification cost microseconds; *correct routing* is what saves the tokens — the re-measured conflict costs ~10³ tokens against the debated one's ~10⁴. The layer's biggest performance win is a schema decision, not an optimization.
- **Debate's cost is linear in rounds × participants, and the bound is the budget** — the grant comes from the conflict's delegation envelope (06-02), not the team's general fund: an expensive argument is *that sub-tree's* expensive argument.
- **The ledger pays for itself.** Calibration tracking costs a store update per conflict; the discount it computes converts over-confident votes into noise *before* they win adjudications — the cheapest reliability mechanism in the chapter, by an order of magnitude.

## 14. Engineering Trade-offs

| Decision | Left | right |
|---|---|---|
| Conflict routing | evidence-first (re-measure) | opinion-first (debate/vote) — for measurement conflicts, strictly worse |
| Judgment mechanism | adjudication (cheap, auditable) | debate (near-ties, evidence-discovery) |
| Voting | corroboration-weighted + flagged | bare majority (independent samples only, and even then…) |
| Escalation threshold | high (decide more, escalate less) | low (escalate more, decide less) — tuned by the cost of a wrong arbitration |
| Rhetoric | priced at zero | included in weights (the steered peer's win condition) |

## 15. Official References

- **Du et al., Improving Factuality and Reasoning in Language Models through Multiagent Debate** (arXiv 2305.14325, verified 2026-12-27): the debate pattern — implemented here typed, bounded, and evidence-priced. https://arxiv.org/abs/2305.14325
- **Li et al., More Agents Is All You Need** (arXiv 2402.05120, verified 2026-12-27): the sampling-and-voting baseline and its conditions. https://arxiv.org/abs/2402.05120
- **Cemri et al., Why Do Multi-Agent LLM Systems Fail?** (arXiv 2503.13657, verified 2026-12-27): the inter-agent misalignment category this layer detects and resolves. https://arxiv.org/abs/2503.13657
- **Season 06 lessons 06-03, 06-04** (repo): the envelopes (debate rounds) and the board (conflict holding, arbitration supersession).
- **Season 04 lesson 04-05** (repo): the steerable model — the consensus layer's attacker model.

## 16. Practical Exercises

The full set is in `exercises/exercise-06-08.md`: build the detector/classifier and assert the routing on the conflict corpus; implement the weight table and drive the near-tie into the debate bound; script the correlated vote and catch it with the guard; and render the escalation deliverable for the season's cause dispute.

## 17. Knowledge Review

1. Why is conflict the *normal output* of independent verification, and what does a never-disagreeing team actually indicate?
2. The two conflict kinds and their resolutions — and why is misrouting the expensive mistake?
3. The weight function's three components: what does each control, and which attack does each defense address?
4. Debate's best use (evidence-discovery) and its honest limitation — what does a debate *not* find?
5. Voting's two failure conditions in agent teams, and the guard that catches each.
6. Why is escalation the protocol's integrity rather than its failure — and what makes the deliverable respect the human's ninety seconds?
7. The calibration ledger: what does it measure, what does it discount, and why is it the cheapest reliability mechanism in the layer?

## 18. Chapter Examination

Section A (5 points each):

1. A measurement conflict (96.4% vs 96%) is routed to a two-round debate. Diagnose the routing error, give the correct resolution, and price both paths.
2. "We added a fourth voting agent to settle the near-tie." Give the two conditions under which this helps and the guard that tells you the team violates them.

Section B (15 points):

3. The steered-peer attack on the consensus layer: trace the compromised log reader's path through (a) adjudication and (b) debate — name each control that prices its contribution down, and the two records the audit holds at the end.

*(The full quiz for this chapter is `assessments/season-06/quizzes/quiz-06-08.md`; the key is in `answer-keys/`.)*
