# Chapter 07-01 — The Process Boundary: What Actually Breaks

```yaml
chapter_code: "07-01"
title: "The Process Boundary: What Actually Breaks"
season: "Season 07 — Distributed Agents & Trust Boundaries"
estimated_time: "4–5 hours"
prerequisites:
  - "Season 06 complete (the multi-agent system this season deploys across the boundary)"
  - "Season 06 lesson 06-03 (the envelopes — message_id, correlation: the IDs this season pays out)"
  - "Season 06 lesson 06-11 (the composition root — the builder this season splits across processes)"
  - "Season 02 (the wire discipline: the framing this season builds at the process scale)"
runtime: "Python 3.12, asyncio, subprocess, pydantic v2; no frameworks, no brokers"
exercise_file: "exercises/exercise-07-01.md"
quiz_file: "assessments/season-07/quizzes/quiz-07-01.md"
doc_verification_date: "2026-12-28"
```

## 1. Chapter Introduction

Season 06 ended with a promise stated as four honest limits, and the first was **distribution**: the mailboxes, the board, and the pool are in-process, but the contracts are *protocol-shaped* — so the boundary would be a deployment change, not a redesign. This chapter is the audit that begins the payout. Before any transport is built, you will walk every Season 06 seam and answer, honestly, one question per seam: **what actually breaks when this crosses a process boundary?**

The honest answer is not "nothing" — that is the marketing answer. The honest answer is a precise failure catalog, and it is the season's map. When two agents share a heap, five things are free that a process boundary takes away: **delivery** (an `await` on a coroutine becomes a write to a pipe that can be lost, duplicated, or delayed without order); **liveness** (a blocked agent was visible as a stuck coroutine; now it is a process you cannot see into — hang, crash, or slow, indistinguishable from outside); **time** (one event loop meant one clock and one order; N processes mean N clocks, no shared order, and the causal relationships the audit chain assumed must now be *constructed*, not observed); **state** (the board was a Python list under one lock; now it is data two processes can touch, and the lock does not cross the boundary — consistency becomes a protocol); and **trust** (an in-process peer is your own code with your own heap; a process across a boundary is *opaque* — and if the boundary is a trust boundary, it is another owner's code with another owner's incentives).

The chapter's method is the audit: enumerate the seams (the mailbox, the dispatcher, the board, the pool, the delegation boundary, the audit chain, the human escalation), and for each, name (a) what the in-process design silently relied on, (b) what the boundary replaces it with — *if* it was built right — and (c) the failure you will see if it was not. The payoff of the audit is the season's thesis, stated up front: **Season 06's contracts were built right**. The `message_id` exists for dedupe; the digests exist for two-record verification; the correlation IDs exist for causal reconstruction; the receipts exist for exactly-once *effects* without exactly-once *delivery*; the envelopes are values, not heap objects. Every chapter that follows builds one boundary machinery: 07-02 the transports, 07-03 the delivery semantics, 07-04 the supervised process, 07-05 the distributed state — and 07-07/07-08 the trust boundary, where the same machinery answers a harder question.

The chapter closes with the determinism contract: how this season runs multi-process tests *offline, locally, and reproducibly* (seeded timing, fixed ports, scripted per-process reasoners, and the OS-jitter absorber) — because a distributed-systems season that cannot be tested deterministically teaches vibes, not engineering.

## 2. Learning Objectives

After completing this chapter you can:

1. Name the five things a process boundary takes away (delivery, liveness, time, state, trust) and match each to the Season 06 contract that pays it back.
2. Audit each Season 06 seam (mailbox, dispatcher, board, pool, delegation, chain, escalation) for its in-process assumptions — and classify each assumption as *already-protocol-shaped*, *needs machinery*, or *needs redesign*.
3. State the delivery-semantics trilemma honestly: at-most-once is lossy, at-least-once is duplicative, exactly-once is not a delivery guarantee but an *effect* guarantee built from at-least-once + idempotence — and name which the season chooses and why.
4. Explain partial failure as a normal input: the process lifecycle (run, hang, crash, restart) with its observable signals — and why the season's supervised-process design treats crash as a *typed event*, not an emergency.
5. State the time problem precisely: N processes, N clocks, no shared order — and why the audit chain's causality must be reconstructed from correlation IDs (Lamport's happened-before, the lineage) rather than observed from timestamps.
6. Distinguish the process boundary from the trust boundary: opacity in both, but a trust boundary adds *incentives* — and name the law that changes (from "our steered agent" to "their agent, with their goals").
7. State the season's determinism contract and how multi-process tests stay reproducible.

## 3. Prerequisites

- **Season 06 complete** — especially lessons 06-03 (the envelopes), 06-04 (the board), 06-05 (the pool), 06-11 (the composition root): this chapter audits all of them.
- **Season 02** — the JSON-RPC wire discipline: 07-02's framing is Season 02's method at the process scale.
- **Season 05 lesson 05-08** — the battery discipline: the boundary's failure modes become this season's scripted attacks.
- **Environment**: Python 3.12, `asyncio`, `subprocess`, `pydantic` v2. This chapter has no lab; its exercise set (`exercises/exercise-07-01.md`) is the audit itself.

## 4. Theory: Detailed Explanation

### 4.1 The five takings

A process boundary takes five things an in-process design had for free. Each maps to a Season 06 contract that was built *in anticipation* — this is the season's running proof that the contracts were designed, not accreted:

**(1) Delivery.** In-process, `await mailbox.put(env)` is a function call: it completes, it is ordered, it cannot be lost, and it cannot silently duplicate. Across a boundary, delivery is a *write* to a channel — and channels fail in ways function calls do not: the write can be lost (the peer died mid-read), duplicated (a retry that the sender does not know succeeded), or reordered (two channels, two orders). **The payback**: the `message_id` (06-03) — unique per envelope, present from day one *for exactly this*: at-least-once delivery + receiver-side dedupe, without a protocol change.

**(2) Liveness.** In-process, a stuck agent is a stuck coroutine: visible in the event loop, debuggable with a stack dump, bounded by its own budget manager. A process is *opaque from outside*: hung, crashed, or merely slow are indistinguishable without a protocol for the difference. **The payback**: the heartbeat (07-04's build) plus the deadline (every REQUEST/QUERY already carried one — 06-03's obligations table) — liveness becomes a *question the protocol answers*, not a stack dump you cannot take.

**(3) Time.** One loop meant one clock: the audit chain's records were appended in a single total order, and "what happened first" was *observed*. N processes append to their own chains; merging them requires deciding an order across clocks you do not share. **The payback**: correlation — the `correlation_id`/`in_reply_to` pair (06-03) reconstructs *causality* (happened-before, Lamport 1978 — the canonical lineage) without a shared clock. The merged chain's order is built from links, not timestamps; wall-clock is for humans reading the report, never for the protocol's decisions.

**(4) State.** The board was a Python list under one `asyncio.Lock` — and 06-04's discipline (*no awaits inside sections*) is what made the lock meaningful. Across a boundary the lock is worthless: the other process cannot take your lock. Shared state becomes a *protocol*: who may write what, in what epoch, with what conflict rule. **The payback**: the board was already append-only with supersession lineage and evidence marks — the properties that make an epoch-based protocol (07-05) possible without redesign.

**(5) Trust.** In-process, a peer is your code: steerable (04-05) but *yours* — the same owner, the same deployment, the same audit. Across a trust boundary, the peer is another owner's code: it may be honest, buggy, or adversarial, and you cannot inspect its heap to find out. **The payback**: opacity was already the discipline (06-03: everything arrives in a message; the card is the interface) — which is precisely what makes the trust boundary's machinery (verified cards, per-party tokens, reduced scopes — 07-07/07-08) an *extension* of the design rather than a patch on it.

### 4.2 The seam audit

The exercise performs this audit against the Season 06 project's code; the theory states its shape. For each seam: the assumption, the classification, and the failure-if-ignored:

| Seam | The in-process assumption | Classification | The failure if ignored |
|---|---|---|---|
| **The mailbox** | `put` completes; FIFO order; one heap | *needs machinery* (07-02/07-03) | lost/duplicated messages; the obligations table drifts from reality |
| **The dispatcher** | identity = the mailbox owner (same process) | *needs machinery* (07-07: identity becomes a verified claim at the boundary) | spoofing across the boundary — the resolution must become a check |
| **The board** | one lock, one list, `current()` is fresh | *needs machinery* (07-05: the epoch protocol) | two writers, torn lineage, the current view disagrees across readers |
| **The pool** | the simulator is a function call away | *needs machinery* (07-02: the fleet over a transport) — but note: Season 05 already proved this seam across a process (the bridge); the new scale is *multiple agents, multiple processes* on one fleet |
| **The delegation boundary** | the runner is an `await` in the supervisor's loop | *needs machinery* (07-04: the task lifecycle becomes the supervised-process lifecycle) | a crashed specialist = a hung delegation; no deadline saves you if there is no liveness signal |
| **The audit chain** | one chain, one writer order, `verify()` is local | *needs machinery* (07-06: per-process chains, merged and verified) | the merged chain cannot answer "what happened first"; verification fails on merge |
| **The human escalation** | the queue is a local object | *already-protocol-shaped* (the batched deliverable is a message shape) | mostly survives — the boundary adds only transport |

The audit's headline finding: **nothing needs redesign.** Two seams (escalation, and the delegation's envelope contents) are already right; five need the machinery this season builds; zero require rethinking a contract. That is the payout of Season 06's discipline, and the season's chapters are the machinery in dependency order.

### 4.3 The delivery-semantics trilemma, stated honestly

The three "delivery guarantees" are not peers, and the folklore that treats them as such is where the mythology starts:

- **At-most-once** (fire and forget): no retries, no duplicates — but messages are lost on any failure. Appropriate for idempotent *notifications* where loss is cheap (a metrics tick).
- **At-least-once** (retry until acknowledged): no loss — but duplicates *will* happen (the retry that the sender did not know succeeded arrives twice). The workhorse of reliable systems — *if* the receiver is idempotent.
- **Exactly-once delivery**: **does not exist as a delivery guarantee.** The ack can always be lost after the action; the sender retries; the receiver sees the message twice. What exists is **exactly-once *effect***: at-least-once delivery + an idempotent handler + a dedupe key — the receiver detects the duplicate and re-derives (or replays) the *result* without re-executing the *effect*. Season 06's `message_id` is the dedupe key; the receipts are the result cache; the delegation's `predecessor` links make the retry visible instead of silent.

The season's choice, per message class: **at-least-once + dedupe** for everything that causes an effect (delegations, requests); **at-most-once** for lossy-tolerant notifications; and the exactly-once *effect* discipline (07-03) where effects are fleet writes — which is why the double-restart attack (06-10) remains the battery's anchor: the same control, now proven across a process boundary.

### 4.4 Partial failure as a normal input

The in-process runtime had one failure mode per agent (its own termination ladder) and one for the team (the system-level ladder). A process adds three, and the season treats them as *typed events* in the supervisor's extended lifecycle (T2's facts, verified 2026-12-28):

- **Crash** (the process exits): the transport sees EOF. The spec's own model — "the client SHOULD restart the server; in-flight requests are lost and retried against the fresh process" — is the season's: the supervised process restarts, the in-flight delegations re-enter through the ladder, and the *state that survives* (the chain, the board, the dedupe window) is what makes the restart safe rather than a roulette wheel.
- **Hang** (the process lives but stops responding): no EOF, no answer. The heartbeat (07-04) plus the deadline convert the indistinguishable into the typed: missed beats past a threshold = the same handling as crash, without waiting for an EOF that will never come.
- **Slow** (the process is fine, just behind): the pathological middle — the design must not kill the slow (that is DoS-by-impotence) nor wait forever on the dead. The answer is the *escalating probe*: heartbeat tolerance bands, then a health check, then the restart — each step auditable, each with its own timeout.

The doctrine this chapter establishes (and 07-04 builds): **crash is a normal input**. The system that treats process death as an emergency is a system that cannot be tested for it; the system that treats it as a typed event with a protocol response (restart, re-derive, re-delegate) is a system whose tests *script* the crash.

### 4.5 Time: causality without a shared clock

N processes have N clocks, and no two agree. The naive fix — synchronize them (NTP, "close enough") — is right for humans reading reports and useless for the protocol's decisions, because "close enough" plus a race is "wrong." The protocol fix is the one Season 06 already built: **correlation, not timestamps**. The `correlation_id`/`in_reply_to` links reconstruct the happened-before relation (Lamport 1978 — the canonical citation): the reply happened after its query *because it cites it*, not because a clock says so. The merged audit chain (07-06) is therefore built in dependency order from the links, with timestamps retained as *annotations for the reader*, never as ordering for the verifier. The chapter states the rule the season enforces everywhere: **the protocol's truth is the links; the clocks are for the postmortem's human.**

### 4.6 The process boundary vs. the trust boundary

Both boundaries share opacity — you cannot see the peer's heap. They differ in one word that changes everything: **incentives**. Across a process boundary, the peer is *your* agent in another process: steerable, but its failures are your failures, its audit is your audit, its token is one you issued. Across a **trust boundary**, the peer is another owner's agent: it has its own token, its own card, its own chain — and its own interests, which may include lying to you cheaply.

The law changes accordingly. In-process (Seasons 04–06): the model is steerable infrastructure; the controls bound it. Cross-process (this season, chapters 02–06): the same law plus the boundary's machinery. Cross-trust (chapters 07–09): the peer is a *principal* with its own authority — and the controls invert from "bound our agent" to "verify their claims": the Agent Card is *checked*, not trusted (A1: the auth schemes it declares are demands on *us*, and its identity is established at the transport layer, never in the payload); scopes are *fewer*, never more (A2: least privilege is a MUST); and the evidence law gains a hop — their INFORM about their tool call carries *their* marks, which price their claim below our own direct measurements (06-08's provenance ladder, extended).

### 4.7 The determinism contract

A distributed-systems season that cannot test deterministically teaches folklore. The season's contract, stated once and enforced everywhere:

1. **Local only**: every process spawns on the same machine (subprocess pipes, loopback TCP/HTTP at fixed ports). No network beyond the loopback; the "vendor" is our own process playing another owner — stated honestly in every lab that touches it.
2. **Seeded timing**: every retry, timeout, and jitter source is seeded; the OS's real scheduling noise is absorbed by the test harness's *event-level* assertions (what happened, in what causal order), not by *wall-clock* assertions (when it happened).
3. **Scripted per process**: each process's reasoner is a ScriptedReasoner with its own script — the composition of scripts plus the coordination code is deterministic at the *causal* level even where the OS interleaves differently run to run.
4. **The reproducibility test**: the suite's flake detector — run each scenario k times; a scenario whose *causal* assertions vary is a bug in the scenario, not weather. (This is 06-09's `pass^k` discipline, applied to the boundary.)

## 5. Fundamental Concepts

- **The five takings** — delivery, liveness, time, state, trust: what the boundary removes; the Season 06 contract that pays each back.
- **The seam audit** — per-seam assumptions, classified: already-protocol-shaped / needs machinery / needs redesign (the finding: nothing needs redesign).
- **At-least-once + dedupe** — the delivery choice for effectful messages; **exactly-once effect** (idempotence + the dedupe key + result replay), not a delivery guarantee.
- **Partial failure as a normal input** — crash (EOF), hang (the heartbeat), slow (the escalating probe): typed events with protocol responses.
- **Causality without a shared clock** — correlation links over timestamps: happened-before reconstructed, not observed.
- **The process boundary vs. the trust boundary** — opacity in both; incentives only across trust; the law's inversion (bound ours → verify theirs).
- **The determinism contract** — local, seeded, scripted, causally asserted: multi-process tests that reproduce.

## 6. Technical Architecture

The chapter's artifact is the **boundary audit document** (the exercise's deliverable) — the season's design document, in the shape Season 06-01's System Design Document set:

```
The Boundary Audit (the deliverable of exercise-07-01)
├── 1. The five takings, mapped to the Season 06 contracts
│      (each: the in-process assumption → the boundary fact → the payback contract)
├── 2. The seam audit (the table: assumption, classification, failure-if-ignored)
├── 3. The delivery-semantics choices, per message class
│      (delegations: at-least-once + dedupe; notifications: at-most-once; effects: exactly-once)
├── 4. The failure taxonomy across the boundary
│      (crash / hang / slow — the signals, the responses, the state that survives)
├── 5. The time-and-causality rule (links over timestamps, stated as policy)
├── 6. The trust-boundary statement (which peers cross it; the law's inversion)
└── 7. The determinism contract (the season's testing rules)
```

## 7. Internal Execution Details

No runtime internals — the chapter's "execution" is the audit, and the audit's depth comes from the exercise's code reading. Two implementation stances are established now and bind the season:

1. **The transports are stdlib-only and byte-compatible with T1**: newline-delimited JSON-RPC over pipes, with the framing rules (no embedded newlines; nothing non-protocol on the wire) exactly as the spec states them — because 07-02 builds *the spec's* framing, not an invented one.
2. **Every process runs the same contract code.** The Season 06 substrate (the envelopes, the digests, the validators) is *copied, not imported across the season boundary* (the academy's per-season-project rule) — but *within* the season, every process imports the same `substrate.py`: the boundary is between processes, never between the contracts.

## 8. Diagrams

### 8.1 The five takings and their paybacks

```
     IN-PROCESS (Season 06)          THE BOUNDARY TAKES        SEASON 06 PAYS BACK
  ─────────────────────────         ─────────────────         ───────────────────
  await put(env)  ─ completes        delivery: lost,           message_id (06-03):
  ordered, once    ▼                  duplicated, reordered     the dedupe key
  the event loop  ─ one clock        liveness: opaque         heartbeat + deadlines
  sees everything  ▼                 (hang? crash? slow?)      (07-04 + 06-03's table)
  one chain, one  ─ observed order   time: N clocks, no        correlation_id/in_reply_to
  writer order     ▼                 shared order             (06-03): happened-before
  board under one  ─ one heap        state: the lock cannot    the lineage + evidence
  asyncio.Lock     ▼                 cross the process        marks (06-04) -> epochs
  my agent: my     ─ my failures     trust: another owner's    opacity + cards + scopes
  code, my audit    ▼                 code, their incentives   (06-03/06-05 -> 07-07/08)
```

### 8.2 The delivery-semantics choice, per message class

```
  DELEGATIONS / REQUESTS (effectful)      NOTIFICATIONS (lossy-tolerant)
  ─────────────────────────────────       ─────────────────────────────
  at-least-once delivery                  at-most-once delivery
  + receiver dedupe on message_id         (fire-and-forget: a lost metrics
  + idempotent handlers                   tick is a non-event; the next
  = exactly-once EFFECT:                  one carries the same information)
    the retry either re-derives the
    result or replays it — the
    effect (the fleet write) happens
    exactly once, provably
    (the double-restart control, now
    across the boundary)
```

### 8.3 The trust boundary's law inversion

```
  IN-PROCESS (S04-06)            CROSS-PROCESS (S07 ch.02-06)     CROSS-TRUST (S07 ch.07-09)
  ─────────────────────         ─────────────────────────────     ─────────────────────────
  the model is steerable        the peer is opaque but           the peer is a PRINCIPAL:
  infrastructure:               OURS: same owner, same           its token, its card, its
  BOUND it                       audit, our issued token          chain, its INCENTIVES
  (the gates, the budgets,       EXTEND the machinery             VERIFY ITS CLAIMS:
  the battery)                   (delivery, liveness, epochs,     - the card is checked,
                                                                  - the scopes are FEWER,
                                                                  - its evidence carries
                                                                    their marks: priced
                                                                    one hop below ours
```

## 9. Code Examples

The chapter's code is the audit's harness — the exercise runs it against the Season 06 project. Two anchors here: the classification probe and the determinism contract's core.

### 9.1 The seam classification, as data

```python
"""audit.py — the boundary audit, as data you can assert on.

The exercise extends this with the per-seam evidence (the line in the
Season 06 code that carries the assumption); the shape is the doctrine.
"""
from __future__ import annotations

from enum import Enum
from typing import Any

from pydantic import BaseModel, Field


class Classification(str, Enum):
    ALREADY_PROTOCOL_SHAPED = "already_protocol_shaped"
    NEEDS_MACHINERY = "needs_machinery"
    NEEDS_REDESIGN = "needs_redesign"


class SeamAudit(BaseModel):
    seam: str
    in_process_assumption: str
    boundary_fact: str
    payback_contract: str            # the Season 06 contract that pays it back
    classification: Classification
    failure_if_ignored: str


SEASON06_SEAMS: tuple[SeamAudit, ...] = (
    SeamAudit(
        seam="mailbox",
        in_process_assumption="put() completes; FIFO; one heap",
        boundary_fact="delivery is a channel write: lost, duplicated, reordered",
        payback_contract="message_id (06-03) — the dedupe key, present from day one",
        classification=Classification.NEEDS_MACHINERY,
        failure_if_ignored="lost delegations; duplicated effects; obligations drift"),
    SeamAudit(
        seam="dispatcher-identity",
        in_process_assumption="the sender IS the mailbox owner (same process)",
        boundary_fact="identity arrives as a CLAIM on the wire; the resolution is a check",
        payback_contract="the card + the transport-layer auth (A1: never in the payload)",
        classification=Classification.NEEDS_MACHINERY,
        failure_if_ignored="cross-boundary spoofing: the forged sender works"),
    SeamAudit(
        seam="board",
        in_process_assumption="one list, one asyncio.Lock, current() is fresh",
        boundary_fact="the lock cannot cross the process; two writers exist",
        payback_contract="append-only + supersession lineage + evidence marks (06-04)",
        classification=Classification.NEEDS_MACHINERY,
        failure_if_ignored="torn lineage; readers disagree on the current view"),
    SeamAudit(
        seam="escalation-queue",
        in_process_assumption="the human's queue is a local object",
        boundary_fact="only the transport changes; the batched deliverable is a message",
        payback_contract="the conflict-as-deliverable (06-08) — a message shape already",
        classification=Classification.ALREADY_PROTOCOL_SHAPED,
        failure_if_ignored="(nothing structural — the boundary adds only latency)"),
    # ... the exercise completes: pool, delegation, chain
)


def headline(seams: tuple[SeamAudit, ...]) -> str:
    """The audit's finding, asserted: nothing needs redesign."""
    redesigns = [s.seam for s in seams
                 if s.classification is Classification.NEEDS_REDESIGN]
    assert not redesigns, f"the audit found redesigns: {redesigns}"
    shaped = sum(1 for s in seams
                 if s.classification is Classification.ALREADY_PROTOCOL_SHAPED)
    machinery = sum(1 for s in seams
                    if s.classification is Classification.NEEDS_MACHINERY)
    return (f"the audit: {len(seams)} seams — {shaped} already protocol-shaped, "
            f"{machinery} need machinery (chapters 02-06), 0 need redesign")
```

### 9.2 The determinism contract's flake detector

```python
"""determinism.py — the boundary's pass^k: causal assertions across runs.

The contract: run the scenario k times; the CAUSAL assertions (what
happened, in what link-order) must hold every time. Wall-clock variation
is absorbed by the assertion style, not the scenario.
"""
from __future__ import annotations

import asyncio
import random
from collections.abc import Awaitable, Callable


async def run_scenario(seed: int,
                       scenario: Callable[[random.Random],
                                          Awaitable[list[str]]]) -> list[str]:
    """One run: the seed drives every timer/jitter source; the scenario
    returns its causal event log (the link-ordered assertions)."""
    rng = random.Random(seed)
    return await scenario(rng)


def causal_pass_k(scenario, *, k: int = 3) -> tuple[bool, list[list[str]]]:
    """The flake detector: k runs, the causal logs must be EQUIVALENT —
    identical in link-order, tolerant of interleavings that the links do
    not order (concurrency is real; causality is not negotiable)."""
    logs = [asyncio.run(run_scenario(seed, scenario))
            for seed in range(k)]
    first = logs[0]
    for log in logs[1:]:
        # the strict form: identical causal order (the season's default);
        # the tolerant form (an exercise): a partial-order check
        if log != first:
            return False, logs
    return True, logs
```

*(The exercise's audit runs both against the Season 06 project's code — the deliverable is the completed `SEASON06_SEAMS` table with per-seam code citations.)*

## 10. Practical Engineering Scenarios

1. **The "it worked in the demo" report.** A team ships the Season 06 team, splits it across processes "for scale", and the demo passes — single-run, low load, no failures. The audit answers *why it passed* (at low load the channel loses nothing, the processes never crash) and *what the demo did not test* (every taking: the first lost message, the first hang, the first concurrent board write, the first out-of-order merge). The scenario is the season's motivation made concrete: the boundary's failures are **low-probability per event, certain per system lifetime** — and untested boundaries fail in production on the day the probability arrives.
2. **The exactly-once meeting.** A stakeholder asks for "exactly-once delivery" on the delegation channel. The chapter's answer, roleplayed: what exists is at-least-once delivery + exactly-once *effects* (dedupe + idempotence + result replay) — and the proof is the double-restart battery test (06-10's assertion, now across a process): the fleet's write count is 1 even when the transport delivers the delegation twice. The stakeholder's requirement, met honestly; the folklore, declined.
3. **The clock-sync temptation.** A teammate proposes syncing all process clocks via NTP "so the merged chain is ordered." The chapter's response: sync the clocks for the *postmortem's humans* (fine), but the protocol's order must come from the links — because "close enough" plus a race is "wrong", and the merge verifier must never depend on a clock it does not own. The merged chain (07-06) is built from `correlation_id`/`in_reply_to`/`predecessor` links; the timestamps are annotations.
4. **The vendor question.** The team's first external agent arrives: a vendor's diagnostics agent, reached over HTTP. The chapter's frame sets up 07-07: is this a *process* boundary or a *trust* boundary? The answer decides the law — if the vendor's code is theirs and their incentives are theirs, the card is checked (not trusted), the scopes are fewer (never more), and their evidence is priced one hop below ours. The scenario is the boundary audit's last row, previewed.

## 11. Common Mistakes

- **Treating the boundary as an implementation detail.** "It's just transport" is the season's original sin: the boundary changes the *physics* (delivery, liveness, time, state, trust), and a design that has not audited its seams has not designed for it — it has designed around it, and will meet it in production.
- **Buying exactly-once delivery.** Vendors sell it; folklore repeats it; the ack-can-always-be-lost argument refutes it. What you can buy — and build (07-03) — is exactly-once *effects*: the discipline that makes at-least-once delivery safe.
- **Testing in the happy path.** The single-run demo: the boundary's failures are rare per event and certain per lifetime, so the tests must *manufacture* them (crash injection, duplicate injection, jitter) — the season's battery and flake detector exist because waiting for weather is not a test plan (06-09's lesson, one boundary up).
- **Trusting timestamps for ordering.** The merged chain built on wall-clock order is the chain that disagrees with itself the first time two processes race. Causality from links; clocks for humans. (Lamport's 1978 paper is the canonical citation for exactly this point — 45 years of the same lesson.)
- **Confusing the two boundaries.** Treating a trust boundary like a process boundary ("it's just their process") is the security error of the season: the peer's incentives are part of the threat model, and the law inverts — verify theirs, don't just bound yours. Chapters 07–09 exist because this mistake is expensive.

## 12. Security Implications

1. **The boundary multiplies the attack surface by the seams.** Each of the five takings is a door: the duplicated message (replay), the hung process (DoS), the torn state (the lineage attack), the clock (the ordering lie), the opaque peer (the trust attack). The season's battery (07-09) scripts one attack per door — the audit above *is* the attack surface map.
2. **Dedupe is itself an attack surface.** The dedupe window that protects against duplicates must not become a replay shield *for the attacker: the poison replay* (a valid old message re-sent inside the window to re-trigger an effect) is the dedupe mechanism inverted — 07-03/07-09 build the nonce/epoch answer and its battery test.
3. **Identity across the boundary is a claim, not a resolution.** In-process, the dispatcher resolved the sender by construction (the mailbox owner). On the wire, the sender is a field — and the resolution becomes a *check* (the card, the transport-layer auth, A1's "no identity in the payload" rule). 07-07 builds the check; the audit names the seam.
4. **The trust boundary's law inversion is the season's security thesis.** In-process: bound your steered agent (04–06). Cross-trust: verify their claims — the card, the scopes, the evidence hop. The controls do not relax at the boundary; they *change kind*, and a design that carries only the in-process controls across a trust boundary is under-defended by exactly the difference between "steered" and "adversarial."

## 13. Performance Considerations

- **The boundary adds per-message costs the in-process design did not have**: serialization (the envelope becomes bytes), the channel write (syscalls, not calls), and the *round-trip* — the await that was nanoseconds becomes the await that crosses a scheduler boundary. The season's budget accounting extends: every cross-process message carries its serialization cost in the ledger; the labs measure it.
- **The heartbeat's tax is the liveness bound**: the finer the failure detection, the more traffic — the tolerance band is a latency-vs-overhead dial, and 07-04 tunes it with the numbers.
- **The retry ladder's cost is bounded by idempotence**: at-least-once is only affordable because the duplicates die at the dedupe key — without idempotence, at-least-once is a cost *multiplier* (every failure re-executes the effect); with it, a retry re-derives a cached result. The idempotence investment (07-03) is what makes reliability cheap.
- **Concurrency across the boundary is real now**: two specialists genuinely run in parallel (different processes, different interpreters) — the wall-clock wins are real, and so are the races the epochs must resolve. The season measures both.

## 14. Engineering Trade-offs

| Decision | Left | Right |
|---|---|---|
| Delivery | at-least-once + dedupe (effectful) | at-most-once (lossy-tolerant notifications) |
| Failure detection | tight heartbeat (fast, chatty) | loose (cheap, slow to detect) — a dial |
| Ordering | causality from links (correct) | wall-clock merge (simple, wrong under races) |
| Restart | kill-and-restart on missed beats (fast recovery, risks the slow) | escalating probe (patient, bounded) |
| The trust boundary's scopes | read-only vendor tokens (minimal, safe) | widened "for usefulness" — the confused deputy's door |

## 15. Official References

- **MCP 2026-07-28, stdio transport** (fetched and verified 2026-12-28): the framing rules, the EOF-shutdown escalation, the restart semantics ("in-flight requests are lost and retried against the fresh process"), the discover probe. https://modelcontextprotocol.io/specification/2026-07-28/basic/transports/stdio
- **MCP 2026-07-28, Streamable HTTP** (fetched and verified 2026-12-28): the single-endpoint POST shape, SSE-scoped responses, MRTR, the cancellation-as-stream-close rule, the header-mirror layer and `HeaderMismatch`, the DNS-rebinding defense. https://modelcontextprotocol.io/specification/2026-07-28/basic/transports/streamable-http
- **A2A v1.0, Enterprise Features** (fetched and verified 2026-12-28): TLS mandate, credentials in headers (never payloads), the Agent Card's `security` field, 401/403, per-skill scopes, least privilege, the opacity principle as the security frame. https://a2a-protocol.org/latest/topics/enterprise-ready/
- **Lamport, "Time, Clocks, and the Ordering of Events in a Distributed System" (1978, CACM)** — **(canonical)**: happened-before and logical clocks; the causality-without-shared-time lineage.
- **Lamport, Shostak & Pease, "The Byzantine Generals Problem" (1982, ACM TOPLAS)** — **(canonical)**: the faulty-general model; 07-09's lineage.
- **Season 06 lessons 06-03, 06-04, 06-05, 06-11** (repo): the contracts this chapter audits and the season pays out.

## 16. Practical Exercises

The full set is in `exercises/exercise-07-01.md`: the Boundary Audit itself (the seven-section document, run against the Season 06 project's code with per-seam citations); the exactly-once meeting (the roleplay, written); the flake detector (determinism's `pass^k` on a scripted crash scenario); and the trust-boundary classification (five proposed peers, classified process-vs-trust with the law stated).

## 17. Knowledge Review

1. Name the five takings and the Season 06 contract that pays each back.
2. The seam audit's headline finding — and why is "nothing needs redesign" the *finding*, not the assumption?
3. State the delivery trilemma honestly: why is exactly-once *delivery* a myth, and what replaces it?
4. Crash, hang, slow: the observable signal for each, and the protocol's response.
5. Why must the merged chain's order come from links, not clocks? What is the timestamp for, then?
6. The law inversion across the trust boundary — state it, and name the design error of carrying only in-process controls across it.
7. The determinism contract's four rules — and why does a distributed season that cannot test deterministically teach folklore?

## 18. Chapter Examination

Section A (5 points each):

1. A teammate says "we'll just add retries — that gives us reliable delivery." Name what retries alone give you, and the two additions that turn it into safe reliability.
2. The demo passed on the split-process deployment. What did the demo *not* test, and why is "low probability per event" the wrong comfort?

Section B (15 points):

3. Audit one seam of your choosing from the table in §4.2 *against the Season 06 project's actual code*: quote the line that carries the in-process assumption, name the boundary fact that breaks it, cite the payback contract, and classify it — then write the failure-if-ignored as a scripted test's name (the 07-09 battery's naming convention).

*(The full quiz for this chapter is `assessments/season-07/quizzes/quiz-07-01.md`; the key is in `answer-keys/`.)*
