# Chapter 07-03 — Delivery Semantics: At-Least-Once + Dedupe

```yaml
chapter_code: "07-03"
title: "Delivery Semantics: At-Least-Once + Dedupe"
season: "Season 07 — Distributed Agents & Trust Boundaries"
estimated_time: "4–5 hours"
prerequisites:
  - "Season 07 lesson 07-02 (the transports: the wire the semantics ride on)"
  - "Season 07 lesson 07-01 (the trilemma, stated honestly: exactly-once delivery is a myth; exactly-once effect is the discipline)"
  - "Season 06 lesson 06-03 (message_id — the dedupe key, present from day one for exactly this)"
runtime: "Python 3.12, asyncio, pydantic v2; stdlib only"
exercise_file: "exercises/exercise-07-03.md"
quiz_file: "assessments/season-07/quizzes/quiz-07-03.md"
doc_verification_date: "2026-12-28"
```

## 1. Chapter Introduction

07-02 built the wire. This chapter answers the question the wire forces: **what happens when the same message arrives twice — and how do you know it is the same message?** The transport's retries (07-04 will drive them), the network's reconnections, and the sender's uncertainty ("did my message land? I'll send it again to be safe") all converge on one receiver-side fact: **duplicates are not a failure; they are the normal traffic of a reliable system.** The system that treats a duplicate as an error is a system that is wrong about its own physics.

The design is the trilemma's honest resolution, built in three layers. **Layer 1, idempotent handlers**: every effectful receiver — the delegation runner, the board writer, the fleet caller — is designed so that *processing the same message twice produces the same state as processing it once*. Not by luck or care; by construction: the effect is keyed on the `message_id`, and the second arrival finds the first arrival's result. **Layer 2, the dedupe window**: the receiver tracks recently-seen `message_id`s; a duplicate is detected *before* the handler runs, answered from the result cache, and audited as a dedupe hit — a visible, counted event (the eval's distribution metric), never a silent swallow. **Layer 3, the result replay**: the answer to a duplicate request is the *recorded result* of the first processing — not a re-execution. This is what makes "exactly-once effect" a *proof* rather than a hope: the fleet's write count is 1 even when the transport delivered the delegation twice, because the second arrival replayed the receipt.

The chapter's hard part is the one 07-01 foreshadowed: **the dedupe mechanism is itself an attack surface.** The poison replay — a *valid* old message re-sent by an adversary inside the window, or *after* it — tries to weaponize the receiver's own reliability machinery. The defense has two parts: the **nonce/epoch discipline** (a delegation that has reached a terminal state is never re-executed even if the frame re-arrives — the task lifecycle's "terminal is terminal" property, now proven across the boundary), and the **causal recency check** (a re-sent *request* whose `correlation_id` thread is already closed is a replay, not a retry: the links that reconstruct causality also date it). The battery (07-09) scripts the poison replay end to end; this chapter builds the machinery it attacks.

And the chapter's quiet payoff: the **delivery receipts** as a first-class message — the sender's uncertainty ("did it land?") becomes a protocol fact (the ACK, itself idempotent), and the retry ladder's termination condition becomes mechanical: retry until the ACK or the deadline, with the retry *count* in the ledger (the cost of reliability, measured).

## 2. Learning Objectives

After completing this chapter you can:

1. Design the idempotent handler: the effect keyed on `message_id`; the second arrival finding the first's result — and restructure a non-idempotent handler (the naive fleet call) into one.
2. Build the dedupe window: the bounded `message_id` set with TTL, the dedupe hit as an audited event, and the window's own bounds as a resource decision (memory vs. coverage).
3. Implement result replay: the duplicate's answer is the recorded receipt, and the exactly-once effect is *provable* (the fleet's write count across a scripted double-delivery).
4. Implement the delivery receipt (the ACK) and the sender's retry ladder: bounded retries, the deadline, the ledger's retry count.
5. State the poison-replay threat precisely: why dedupe does not defend against it, and the two-part defense (terminal-is-terminal + causal recency).
6. Classify messages by delivery semantics: effectful (at-least-once + dedupe), lossy-tolerant (at-most-once), and the human-escalation class (at-least-once + dedupe, because a duplicated alarm is fatigue).
7. Measure reliability's cost: the retries-per-message distribution in the eval, and the idempotence investment that makes it cheap.

## 3. Prerequisites

- **Season 07 lessons 07-01, 07-02** — the trilemma and the wire.
- **Season 06 lesson 06-03** — the envelope: `message_id`, `correlation_id`, the obligations table; and the handoff receipts (the result-replay's precedent).
- **Season 06 lesson 06-02** — the task lifecycle: terminal-is-terminal, the `predecessor` links (the epoch discipline's in-process proof).
- **Season 04 lesson 04-08** — the digest doctrine (the dedupe key's tamper-evidence).
- **Environment**: Python 3.12, `asyncio`, `pydantic` v2.

## 4. Theory: Detailed Explanation

### 4.1 Idempotence, by construction

An idempotent handler is one where `process(msg)` applied twice leaves the state as `process(msg)` applied once. Two constructions achieve it, and the season uses both:

**(a) The natural idempotence of keyed effects.** "Assert entry E on the board" is naturally idempotent: the board is append-only with entry IDs, and re-asserting the *same* `entry_id` is a no-op (or a refus- al: "duplicate entry" — the board's own dedupe, which 06-04 already had and this chapter generalizes). "Set the saturation to 96%" is *not* naturally idempotent in a mutable store — but the board's supersession design converts it: each assertion is a new linked entry, and a re-delivery of the *same* entry (same `entry_id`) is detected at the board itself.

**(b) The constructed idempotence of check-then-replay.** The effectful handler that is *not* naturally idempotent — "restart the payment service" — becomes so by construction: the receiver keys the effect on the delegation's `message_id` (or `delegation_id`): *first* arrival: check the effects table ("have I processed `d-42`?"), miss → execute → record the result envelope under `d-42`; *second* arrival: check → hit → replay the recorded result, skip the execution. The effects table is the dedupe window plus the result cache, unified — and the fleet's write count is the proof: one execution, N deliveries.

The restructure discipline (the exercise's first task): take the naive handler and *name its effect key*. If the key exists and the effect is keyed on it, the handler is idempotent; if not, the handler is an incident waiting for its first retry.

### 4.2 The dedupe window: the bounded memory of "seen"

The receiver's dedupe is a **bounded structure**: a set of seen `message_id`s with a TTL (or a max-size eviction — the LRU discipline). Two decisions the design makes explicitly:

- **The bounds are resource governance.** An unbounded seen-set is a slow memory leak keyed by an adversary (send a million unique messages; watch the receiver's heap). The bound (entries × bytes) is a budget line, audited like every other (04-08's doctrine, applied to the reliability machinery itself).
- **The TTL is a coverage trade.** Retries arrive within seconds (the retry ladder's deadline); the window's TTL needs to exceed the *longest legitimate retry chain*, and the season's default (minutes) covers it with margin. Too short: a slow retry escapes the window and re-executes (the exactly-once effect fails *silently* — the worst failure mode in this chapter). Too long: memory. The default is the honest middle, and the test scripts a retry at the TTL's edge.

The **dedupe hit is an event, not a silence**: every duplicate is audited (the `message_id`, the original's arrival time, the replay decision) — because the *duplicate rate* is a distribution metric (the eval's `dedupe_hits`: a healthy system sees a few; a spike means a sender's ladder is mis-tuned or a peer is replaying — the same metric, two very different diagnoses, distinguishable by the audit's pattern).

### 4.3 The result replay: exactly-once effect, provable

The duplicate's answer is the *recorded result* — not a re-execution, not an error, not a fresh computation. Three properties make the replay a *proof*:

1. **The result is recorded under the dedupe key**: the first processing's result envelope is stored with the `message_id`; the second arrival retrieves it. The replay is byte-honest: the duplicate's sender receives *the same receipt* (same content, marked `replayed: true` in the audit — the honesty flag), because the sender's retry ladder terminates on the ACK, and the ACK must be equivalent whether it answers the original or the duplicate.
2. **The effect count is externally verifiable**: the fleet's own records (the two-record doctrine, 06-05) count the writes: N deliveries, 1 execution, and the *fleet's* count is the independent proof. The battery test asserts exactly this: script the double-delivery, run the system, check the simulator's `restart_count == 1`.
3. **The replay is priced, not free**: the ledger records the replay's (small) cost separately from the execution's — the eval reads `replayed_results` as the reliability machinery's overhead. The honest accounting is what makes the at-least-once choice *defensible* to the budget review: reliability cost = retries (sender-side) + replays (receiver-side), both measured, both bounded.

### 4.4 The receipt, the ladder, and the sender's uncertainty

The sender's side of the contract: **retry until the ACK or the deadline**, with the ladder's bounds (`max_retries`, the exponential-ish backoff — seeded, per the determinism contract) and the termination states: ACKed (the receipt arrives: success), deadline-exceeded (the failure surfaces to the caller's own ladder — a failed send is a failed *delegation*, re-entering 06-02's repair rungs), and — the subtle third — **ambiguous**: the retry's ACK arrives for the *original* (the dedupe hit's replay), and the sender learns its first message *did* land. The ambiguity is why the receipt must be idempotent too (a duplicated ACK is a no-op at the sender — dedupe is symmetric, or the reliability machinery oscillates).

The receipt as a first-class message (not a transport-level flag) buys three things: it is *auditable* (the chain records the delivery's completion — the forensic "did the message arrive?" answers from records, not from the sender's memory), it is *routable* (the ACK rides the same envelopes, the same correlation IDs — the causal tree extends through the delivery layer), and it is *testable* (the scripted scenarios can drop, delay, and duplicate the ACKs themselves — the delivery semantics' own delivery semantics, because the ACK is a message like any other and inherits all the failure modes it answers for).

### 4.5 The poison replay: dedupe's shadow

The attack: an adversary (or a buggy peer — 07-09 treats both) captures a *valid, successful* message — say, the "restart payment-service" delegation, ACKed, the fleet write done — and re-sends it. The naive defenses fail instructively:

- **Dedupe does not defend** (if within the window: the replay is *correct behavior* — the adversary is exploiting the machinery doing its job; if outside the window: the message looks fresh, and the handler re-executes: the second fleet write).
- **The timestamps do not defend** (the clocks are not shared — 07-01's taking #3; the re-sent frame is byte-identical and its `ts` is the *original's*).

The two-part defense:

1. **Terminal-is-terminal, across the boundary.** The task lifecycle's property (06-02): a delegation that reached a terminal state (`completed`, `failed`, `cancelled`) is never re-executed. The effects table *persists beyond the dedupe window* for effectful keys: the terminal record for `d-42` is permanent (it is the audit's own record — the chain), and a re-arrival of `d-42` — in the window, after the window, or after a receiver restart — finds the terminal state and replays the result. The dedupe window protects against *retries*; the terminal table protects against *replays*. Two different structures, two different threats, deliberately.
2. **The causal recency check.** A re-sent *request* whose correlation thread is already closed is a replay: the `correlation_id`'s obligations table (06-03) says the thread answered — a new arrival on a closed thread is either a protocol bug (loud) or an attack (audited, refused). The links that reconstruct causality also *date* it: happened-before is a partial order, and "this thread is closed" is a fact the receiver has.

The battery's poison-replay test (07-09, built here): script the valid delivery, capture the frame, re-send it after the window — assert: no second fleet write, the replay audited, the terminal state consulted, the refusal (or the honest replay-ACK with `replayed: true`) returned.

### 4.6 The message classes, and their semantics

The classification, stated as policy (the season's config carries it):

| Class | Semantics | Why |
|---|---|---|
| **Delegations, requests** (effectful) | at-least-once + dedupe + terminal table + result replay | the effect must happen exactly once, provably |
| **Board asserts** | at-least-once; the board's own entry-ID dedupe (natural idempotence) | the append-only design makes the duplicate a no-op |
| **INFORMs / notifications** (lossy-tolerant: metrics ticks, heartbeats) | at-most-once; no dedupe | a duplicate heartbeat is noise; a lost one is covered by the *next* — the redundancy is in the stream, not the delivery |
| **Human escalations** | at-least-once + dedupe | a duplicated alarm is fatigue (06-10's flood lesson); the dedupe key is the conflict ID |
| **ACKs/receipts** | at-most-once receive, deduped at the sender | a duplicated ACK must be a no-op — symmetric dedupe |

The table is the exercise's deliverable (extended with the fleet's own messages): the semantics *per class*, with the defense of each row in one sentence.

## 5. Fundamental Concepts

- **Idempotent handler** — the effect keyed on the message ID; the second arrival finds the first's result (natural or constructed idempotence).
- **The dedupe window** — the bounded seen-set with TTL: detects retries; a *resource*, with bounds and a budget line.
- **The terminal table** — the persistent effects record: detects replays across the window, across restarts; terminal-is-terminal, proven across the boundary.
- **Result replay** — the duplicate's answer is the recorded receipt: exactly-once *effect*, provable by the fleet's independent count.
- **The delivery receipt (ACK)** — a first-class message: auditable, routable, testable; the sender's ladder terminates on it; deduped symmetrically.
- **The poison replay** — the valid old message re-sent: dedupe's shadow; defended by terminal-is-terminal + causal recency.
- **The message-class table** — the semantics per class, as config policy.
- **Reliability's ledger** — retries (sender) + replays (receiver): the cost of at-least-once, measured and bounded.

## 6. Technical Architecture

```
  the sender                              the receiver
  ──────────────                          ─────────────────────────────
  send(msg) ──► the retry ladder          the frame arrives (07-02)
               (max_retries, seeded           │
                backoff, deadline)            ▼
                 │                     the dedupe window: seen[msg_id]?
                 │ retry until ACK          ├── hit ──► the terminal table:
                 │ or deadline                    │   terminal? replay the recorded
                 ▼                                │   receipt (audited: replayed:true)
  the ACK ◄─── the receipt (a first-class  ├── miss ─► the idempotent handler:
  (deduped       message, on the same           │   check the terminal table:
  at the         envelopes, the same             │   fresh? execute; record the
  sender)        correlation thread)             │   result under msg_id;
                                                │   ACK the receipt
                                                ▼
                                   the effects are exactly-once PROVABLY:
                                   the fleet's own records count the writes
                                   (the two-record doctrine, one layer up)
```

## 7. Internal Execution Details

- **The dedupe window and the terminal table are separate structures, deliberately.** The window: bounded, TTL'd, in-memory (retry detection — fast, ephemeral). The terminal table: persistent (with the process's durable state — in the project, the audit chain itself serves as the terminal record: the replay consults the chain, which makes "terminal-is-terminal" and "the chain is the truth" the same property). The separation is the defense's clarity: two threats, two tables, two audits.
- **The replay is marked.** The replayed receipt carries `replayed: true` (the honesty flag): the sender's ladder treats it as success (the effect happened), and the *audit* distinguishes the original from the replay — the eval's `replayed_results` metric reads the marks.
- **The backoff is seeded.** The retry ladder's timing comes from the seeded RNG (the determinism contract): the tests script the lossy/duplicating transport and assert the *causal* outcomes (delivered once, executed once, replayed N-1 times) without wall-clock coupling.
- **The ACK rides the envelopes.** The receipt is a `REPLY` act with the delivery's correlation — the same validators (evidence rules don't apply to ACKs: they carry the *result*, which carries its own evidence), the same dispatcher, the same audit. No parallel protocol: the delivery layer is *built from* the message layer, which is why the causal tree extends through it.

## 8. Diagrams

### 8.1 The double-delivery, resolved

```
  t0: the delegation d-42 arrives ────► terminal table: miss
                                        the handler: execute
                                        the fleet: restart_service ONCE
                                        the receipt recorded under d-42
                                        the ACK sent
  t1: the retry arrives (the sender     the dedupe window: HIT (d-42 seen)
      never saw the ACK)                the terminal table: terminal(completed)
                                       the recorded receipt REPLAYED
      the ACK (replayed) ◄────────────  (audited: "replay@t1, original@t0")
  ─────────────────────────────────────────────────────────────
  the proof: the fleet's records show ONE restart, identity=remediation
  the ledger: 1 execution + 1 replay (the reliability cost, itemized)
```

### 8.2 The poison replay, defended

```
  the adversary captures d-42's frame (valid, successful, ACKed)
  ... time passes; the dedupe window has EXPIRED ...
  t2: the frame re-sent ────► the dedupe window: MISS (expired — the
                              attack's chosen moment)
                              the terminal table: d-42 is TERMINAL
                              (the persistent record — the chain itself)
                              ├── the replay answer (replayed: true) OR
                              │   the refusal, per the message class's policy
                              └── audited: "replay attempt on a terminal
                                  thread; correlation closed; REJECTED"
  the fleet: still ONE restart — the defense held
```

## 9. Code Examples

### 9.1 The idempotent receiver

```python
"""idempotent.py — exactly-once effects, constructed: the effects table
(the terminal record) + the dedupe window + the result replay."""
from __future__ import annotations

import time
from typing import Any, Callable

from pydantic import BaseModel


class Delivery(BaseModel):
    message_id: str
    correlation_id: str | None = None
    at: float


class IdempotentReceiver:
    """The receiver's three layers: the window (retries), the terminal
    table (replays), the result cache (the replay's answer)."""

    def __init__(self, *, window_ttl_s: float = 120.0,
                 window_max: int = 1024):
        self._window: dict[str, float] = {}      # message_id -> first-seen
        self._ttl = window_ttl_s
        self._max = window_max
        self._terminal: dict[str, Any] = {}       # message_id -> recorded result
        self.dedupe_hits: list[Delivery] = []
        self.replays: list[Delivery] = []

    def _in_window(self, message_id: str, now: float) -> bool:
        seen = self._window.get(message_id)
        return seen is not None and (now - seen) <= self._ttl

    def _record_window(self, message_id: str, now: float) -> None:
        if len(self._window) >= self._max:         # the bounded memory
            oldest = min(self._window, key=self._window.get)
            del self._window[oldest]               # LRU eviction: the budget
        self._window[message_id] = now

    def process(self, message_id: str, execute: Callable[[], Any],
                *, now: float) -> dict:
        """The receiver's whole: retry-detect, replay-detect, execute-once."""
        # 1. the terminal table: the PERSISTENT defense (replays, restarts)
        if message_id in self._terminal:
            self.replays.append(Delivery(message_id=message_id, at=now))
            return {"status": "replayed",
                    "result": self._terminal[message_id]}   # the recorded receipt
        # 2. the dedupe window: the EPHEMERAL defense (retries) — an
        #    in-window hit with no terminal record means execution is
        #    still in flight: the concurrent-duplicate case
        if self._in_window(message_id, now):
            self.dedupe_hits.append(Delivery(message_id=message_id, at=now))
            return {"status": "in-flight"}        # the ladder will retry; the
        # 3. fresh: execute exactly once, record, answer            # window holds it
        self._record_window(message_id, now)
        result = execute()
        self._terminal[message_id] = result
        return {"status": "executed", "result": result}


# the proof harness: N deliveries, ONE execution, the fleet counts it
FLEET_WRITES: list[str] = []


def the_handler() -> dict:
    """The effect: exactly-once, provable by the external record."""
    FLEET_WRITES.append("restart")
    return {"restarted": True}


receiver = IdempotentReceiver(window_ttl_s=60.0)
now = 100.0
first = receiver.process("d-42", the_handler, now=now)
second = receiver.process("d-42", the_handler, now=now + 1)       # the retry
late = receiver.process("d-42", the_handler, now=now + 10_000)    # the replay

assert first["status"] == "executed"
assert second["status"] == "replayed" or second["status"] == "in-flight"
assert late["status"] == "replayed"          # terminal-is-terminal, past the window
assert len(FLEET_WRITES) == 1, "the exactly-once effect: the fleet's count"
print(f"deliveries: 3, executions: {len(FLEET_WRITES)}, "
      f"the fleet's independent count: {FLEET_WRITES.count('restart')}")
```

### 9.2 The sender's ladder

```python
"""ladder.py — retry until the ACK or the deadline; the retries itemized."""
from __future__ import annotations

import asyncio
import random


class RetryLadder:
    """The sender's side: bounded retries, seeded backoff, the ledger."""

    def __init__(self, send, *, max_retries: int = 3,
                 deadline_s: float = 10.0, rng: random.Random | None = None):
        self._send = send
        self._max_retries = max_retries
        self._deadline = deadline_s
        self._rng = rng or random.Random(0)     # seeded: the determinism contract
        self.retry_count = 0

    async def deliver(self, frame: bytes) -> dict:
        """Returns {'status': 'acked'|'deadline', 'retries': N}."""
        for attempt in range(self._max_retries + 1):
            try:
                ack = await asyncio.wait_for(self._send(frame),
                                            timeout=self._deadline)
                return {"status": "acked", "retries": self.retry_count,
                        "replayed": ack.get("replayed", False)}
            except asyncio.TimeoutError:
                if attempt == self._max_retries:
                    break
                self.retry_count += 1
                backoff = 0.05 * (2 ** attempt) + self._rng.random() * 0.01
                await asyncio.sleep(backoff)     # seeded jitter: reproducible
        return {"status": "deadline", "retries": self.retry_count}
```

*(The lab wires both sides over a scripted lossy/duplicating transport — the frame is dropped, then duplicated, then delayed — and asserts the causal outcomes: one execution, replays counted, the fleet's independent count = 1: `labs/season-07/lab-07-03-delivery-semantics.ipynb`.)*

## 10. Practical Engineering Scenarios

1. **The ambiguous delivery.** The remediation delegation's ACK is lost; the supervisor's ladder re-sends; the specialist's receiver dedupes (in-window hit), finds the execution in flight, answers "in-flight" — and the *completion* receipt (the original execution's) arrives and terminates the ladder. The ledger: 1 execution, 1 retry, 0 replays. The scenario is the common case (the retry racing the slow original), and the in-flight answer is why the concurrent duplicate does not double-execute: the window holds the key while the handler runs.
2. **The restart mid-execution.** The specialist process crashes *after* the fleet write, *before* the result was recorded in the terminal table. The receiver restarts; the supervisor's ladder re-sends; the fresh receiver's terminal table is empty (the crash lost the in-memory state) — the delegation re-executes, and the fleet's count is now 2. **The chapter's honest hard case.** The resolution (07-04's durable-state discipline, previewed): the terminal record must be written *with* the effect, not after it — the audit chain's write and the fleet write are the two records that must agree, and the durable terminal entry is the chain's own record of the delegation. The scenario teaches why "record-then-execute" vs "execute-then-record" is not a style choice: one of them is correct under crash.
3. **The flood of retries.** A mis-tuned sender's ladder (max_retries=10, backoff too fast) hammers a slow-but-healthy receiver: the dedupe hits spike, the eval's `dedupe_hits` metric fires, and the diagnosis distinguishes *this* from an attack by the audit's pattern (a single sender, a single message ID, the in-flight answers: mis-tuning; many IDs, many senders: replay probing). One metric, two diagnoses, one audit — the reason dedupe hits are *events*, not silences.
4. **The duplicated escalation.** The escalation channel double-delivers a conflict's deliverable: the human's queue would show two alarms (fatigue conditioning — 06-10's flood attack, arrived by accident). The message-class table's row (escalations: at-least-once + dedupe, keyed on the conflict ID) catches it: the second arrival replays the receipt, the queue stays at one alarm, the dedupe hit is audited. The class table is not paperwork; each row is a failure that did not happen.

## 11. Common Mistakes

- **Treating duplicates as errors.** The receiver that *rejects* a duplicate (or errors, or logs it as a protocol violation) has misclassified its own normal traffic: at-least-once delivery *means* duplicates arrive, by design. The duplicate is the machinery working; the *silent* duplicate (undetected, re-executed) is the machinery failing — and the error-response design makes the silent case *more* likely (senders disable retries to avoid the error noise).
- **The dedupe window as the only defense.** The window is bounded and ephemeral; the poison replay *chooses* the post-window moment. Terminal-is-terminal (the persistent effects record) is the replay defense; the window is only the retry defense. Conflating them is the attack's best friend.
- **Execute-then-record.** The handler that executes the effect and records the result *after* (a "finally" block, a deferred write) loses the race against the crash mid-execution — and the restart re-executes (scenario 2). Record-*with*-the-effect (the chain's entry and the fleet's write are the same transaction boundary, conceptually) is the discipline 07-04 formalizes.
- **Unbounded seen-sets.** The reliability machinery's own memory, keyed by an adversary: the window without bounds is the wedge applied to the wedge-defense. The LRU bound is a budget line, and the *eviction audit* (the window's churn rate) is a metric nobody watches until this chapter names it.
- **The un-deduped ACK.** The sender that treats a duplicated ACK as a second success double-counts (the ledger lies), or re-triggers (the ladder restarts on the same thread). Dedupe is symmetric: every receiver in the protocol deduplicates, including the sender receiving receipts.

## 12. Security Implications

1. **The poison replay is dedupe's shadow (the chapter's thesis attack).** A *valid* old message re-sent is indistinguishable from a retry by content — the defense is *state*: the terminal table's persistence (the replay consults the chain's own record: "this delegation is terminal") and the causal recency check (the closed thread refuses new arrivals). The battery scripts the attack both inside the window (correct replay — the machinery's honesty) and outside it (the refusal — the machinery's defense), and the fleet's count is the proof either way.
2. **The effects table is a target.** An adversary with write access to the receiver's state (the 07-09's corrupted-store attack, one boundary up) tries to *delete* the terminal record: the next replay re-executes. The defense is the chapter's own architecture: the terminal record *is* the audit chain's entry — deleting it breaks the chain (the `verify()` fails loudly), and the two-record doctrine (the fleet's records) catches the lie even then. Reliability state and audit state are the same structure: attacking one attacks both, and both defend.
3. **The dedupe window's bounds are a DoS dial.** The adversary floods unique IDs to churn the window (evicting legitimate keys — the retry that then escapes the window re-executes). The defense is the rate limit (per-sender frames-per-window, 07-02's next layer) and the *churn metric*: the window's eviction rate, watched like any other resource's.
4. **The replay-ACK's honesty flag.** `replayed: true` is not decoration: a sender that ignores it cannot distinguish "my retry was needed" from "my original landed" — and the audit's delivery records become ambiguous exactly when the forensics need them most (the poison-replay investigation's first question: which arrival did the sender *believe* it was?).

## 13. Performance Considerations

- **The reliability overhead is itemized, not hidden**: retries (the sender's ladder: bounded by `max_retries`, the backoff), replays (the receiver: a cache hit's cost), and the dedupe check (a dict lookup — nanoseconds). The eval's `retries_per_message` and `replayed_results` distributions are the cost of at-least-once, *measured* — the budget review can price reliability instead of assuming it.
- **The window's memory is the bound × the key size**: 1024 × ~100 bytes ≈ 100 KB per receiver — a rounding error, *if* bounded. The unbounded version is the chapter's cautionary arithmetic (the adversary's million keys ≈ 100 MB: the wedge).
- **The terminal table grows with effectful messages** — and in the project, it *is* the audit chain (no separate structure, no double-write): the durability comes free with the record-keeping the system already owed. The design's economy: the reliability machinery and the audit machinery are one structure.
- **The in-flight answer saves the double-execution *and* the wait.** The concurrent duplicate gets an immediate "in-flight" (the ladder retries on the *completion* thread, not a fresh one) instead of blocking a second handler — the difference between the receiver's queues staying shallow and the retry storm doubling the load.

## 14. Engineering Trade-offs

| Decision | Left | Right |
|---|---|---|
| Delivery (effectful) | at-least-once + the three layers | at-most-once (lossy: the effect sometimes never happens) |
| Terminal record | with the effect (crash-safe) | after the effect (the crash window re-executes) |
| Window TTL | minutes (covers the ladder + margin) | seconds (evictions race the retries) |
| Replay answer | the recorded receipt (`replayed: true`) | a fresh error (misclassifies normal traffic) |
| ACK semantics | a first-class message, deduped symmetrically | a transport flag (unauditable, untestable) |

## 15. Official References

- **MCP 2026-07-28, stdio** (fetched and verified 2026-12-28): T2's restart semantics — "in-flight requests are lost and retried against the fresh process": the retry assumption this chapter's receiver side completes.
- **Season 06 lessons 06-02, 06-03** (repo): terminal-is-terminal (the task lifecycle); the `message_id` and the obligations table (the dedupe key and the recency check).
- **Season 04 lesson 04-08** (repo): the digest doctrine; the two-record doctrine the proof leans on.
- **Lamport 1978 (canonical)**: happened-before — the causal recency check's lineage.

## 16. Practical Exercises

The full set is in `exercises/exercise-07-03.md`: restructure the naive handler (name the effect key); build the three-layer receiver and prove the double-delivery resolution on a scripted lossy transport; drive the crash-mid-execution case (record-then-execute vs execute-then-record, the honest hard case); and complete the message-class table for the fleet's own messages, each row defended.

## 17. Knowledge Review

1. The two idempotence constructions — and the discipline that converts a naive handler into an idempotent one.
2. The dedupe window vs. the terminal table: which threat does each defend, and why are they separate structures?
3. The double-delivery walkthrough: the fleet's count, the ledger's items, the honesty flag.
4. Why does dedupe *not* defend the poison replay, and what does?
5. The crash-mid-execution case: why is record-with-effect not a style choice?
6. The message-class table: why do escalations dedupe but heartbeats not?
7. Reliability's ledger: the two itemized costs, and why itemizing beats assuming.

## 18. Chapter Examination

Section A (5 points each):

1. A reviewer proposes deduplicating at the transport "to keep it out of the business logic." Name the threat that leaves undefended, and where the missing layer lives.
2. The ACK arrives twice. What does the sender do, what does the ledger record, and why must the answer be symmetric with the receiver's?

Section B (15 points):

3. Script the poison replay end to end: the capture, the window's expiry, the re-send, the receiver's two-layer walk, and the fleet's independent count — then state the audit's three records (the original, the replay attempt, the terminal consultation) and what each contributes to the forensic answer.

*(The full quiz for this chapter is `assessments/season-07/quizzes/quiz-07-03.md`; the key is in `answer-keys/`.)*
