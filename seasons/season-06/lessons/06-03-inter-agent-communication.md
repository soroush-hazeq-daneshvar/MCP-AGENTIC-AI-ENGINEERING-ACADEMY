# Chapter 06-03 — Inter-Agent Communication: Envelopes, Speech Acts, Mailboxes, Handoff

```yaml
chapter_code: "06-03"
title: "Inter-Agent Communication: Envelopes, Speech Acts, Mailboxes, Handoff"
season: "Season 06 — Advanced Agent Architectures"
estimated_time: "5–6 hours"
prerequisites:
  - "Season 06 lessons 06-01, 06-02 (the delegation graph; the supervisor's envelopes — this chapter generalizes them)"
  - "Season 02 (the JSON-RPC wire discipline: typed messages, error splits, correlation — the method this chapter applies at the agent boundary)"
  - "Season 04 lesson 04-05 (provenance marking — every inter-agent message is an untrusted channel)"
  - "Season 05 lesson 05-02 (the ObservationShaper — bounding and attribution, now applied to peer messages)"
runtime: "Python 3.12, asyncio, pydantic v2, pytest; no agent frameworks"
exercise_file: "exercises/exercise-06-03.md"
quiz_file: "assessments/season-06/quizzes/quiz-06-03.md"
doc_verification_date: "2026-12-27"
```

## 1. Chapter Introduction

06-02 built one communication shape: the delegation and its result, a supervised pair. That is the minimal protocol, and for a supervisor topology it is nearly all you need. But the moment the system has two agents that speak *to each other* — a diagnostics agent reporting to a remediation agent mid-task, a peer answering a peer's question, an agent handing its work to a successor — the design question changes. You are no longer designing calls; you are designing a *message system*. And message systems, unlike function calls, have exactly three ways to go wrong: the payload is malformed or untyped, the delivery is lost or duplicated or delivered to the wrong party, and the *meaning* is ambiguous — the recipient read a request as a fact, a suggestion as an order.

This chapter builds the inter-agent channel as an engineered protocol, in three layers, each with a season-long precedent you already own. **Layer 1, the envelope**: every message rides a typed wrapper — sender, recipient, `message_id`, `correlation_id` (the reply/cause thread), `in_reply_to`, the speech-act type, the payload, the timestamp, and the provenance marks. This is Season 02's JSON-RPC discipline (`id`-correlation, the error split) and A2A's message shape (role, messageId, Parts — verified 2026-12-27), applied to in-process mailboxes; the same shapes later carry over HTTP unchanged because they were designed as *protocol* shapes, not heap conveniences. **Layer 2, the speech acts**: the message's type declares what the sender is *doing with words* — `INFORM` (a claim with evidence), `REQUEST` (an ask that may be refused), `QUERY` (a question with a typed answer), `DELEGATE` (06-02's envelope, as a speech act), `SUBSCRIBE` (an interest in future INFORMs), `ESCALATE` (a refusal up the chain). The type is not decoration: it determines the recipient's *obligations* (an INFORM must carry evidence; a REQUEST may be refused with a reason; a QUERY must be answered or refused, never ignored) and it is what makes a transcript of the conversation *auditable* — you can mechanically answer "who asked what of whom, and what came of it". **Layer 3, the mailbox**: delivery as an explicit infrastructure — per-agent inboxes, bounded queues, at-most-once delivery in-process, and the *timeout semantics* for a silent peer (a REQUEST that gets no REPLY within its deadline is a failure, not a mystery).

The chapter's second half builds the **handoff**: the structured transfer of *context and work* between agents (A2A's artifact-and-task study, and the thing every framework fakes with "pass the whole transcript"). The handoff is the season's most expensive seam — it is where information loss happens (measured in chapter 09) and where the "lost in translation" failure class lives (Cemri's inter-agent misalignment). You will build the handoff as a *lossy but typed and measured* channel: a `HandoffBrief` with the goal, the established facts (each provenance-marked), the open questions, the budget ledger, and the artifacts — and a `HandoffReceipt` that acknowledges what was actually received and understood, so the loss is *visible* instead of silent.

The method is the season's: the CAMEL and AutoGen papers (verified 2026-12-27) supply the *patterns* — role-playing conversations with structured turn-taking; the A2A protocol supplies the *object model*; the code is raw Python and pydantic, offline and deterministic on scripted reasoners.

## 2. Learning Objectives

After completing this chapter you can:

1. Design the message envelope as a typed, auditable unit: sender, recipient, IDs, correlation, speech act, payload, provenance — and defend each field from a failure it prevents.
2. Implement the speech-act taxonomy (`INFORM`, `REQUEST`, `QUERY`, `DELEGATE`, `SUBSCRIBE`, `ESCALATE`, plus `REPLY`/`REFUSE`) with per-act recipient obligations that the runtime enforces (a QUERY is never silently dropped; a REQUEST refusal carries a reason).
3. Build in-process mailboxes: bounded queues, the dispatch loop, at-most-once delivery, deadline semantics, and the undeliverable path (unknown recipient = protocol error, never a silent drop).
4. Prove the provenance chain across agents: a fact that has crossed N agents carries N marks; a fact that claims to be fleet truth but arrived unmarked is detectable at read time.
5. Implement the handoff as a typed, lossy, *measured* channel: the `HandoffBrief`, the `HandoffReceipt`, and the acceptance test (the receiver's re-statement of the goal and facts — the misalignment detector).
6. Diagnose the three message-system failure classes (payload, delivery, meaning) from a transcript, and name the control for each.
7. Run a two-agent conversation on scripted reasoners where every turn is a typed envelope, and assert the full conversation shape from the mailbox logs.

## 3. Prerequisites

- **Season 06 lessons 06-01, 06-02** — the delegation graph and envelopes; this chapter generalizes DELEGATE into the full act set and builds the transport.
- **Season 02 lessons (02-03, 02-05)** — JSON-RPC: request/response correlation, the protocol-vs-application error split, tool descriptions as the model's interface. The envelope is the same discipline one boundary up.
- **Season 04 lesson 04-05** — injection via tool results and provenance marking. Peer messages are a new untrusted channel; the marks ride the envelope.
- **Season 05 lessons 05-02, 05-09** — the ObservationShaper (bounding, attribution) and the transcript/context split: both reappear in the handoff.
- **Environment**: Python 3.12, `asyncio`, `pydantic` v2, `pytest`.

## 4. Theory: Detailed Explanation

### 4.1 Layer 1: the envelope — the unit of audit

The envelope's fields, each with the failure it prevents:

| Field | Prevents |
|---|---|
| `message_id` (unique) | Duplicate detection; the audit's primary key. Without it, a re-delivered message is indistinguishable from a second, identical request — and re-executed. |
| `sender` (the *verified* identity, not a claimed string) | Spoofing: the sender is the mailbox owner the dispatcher resolved, never a free-text field. (Chapter 10 attacks the claimed-string version.) |
| `recipient` | Misdelivery: the dispatcher resolves names against the roster/registry; unknown recipient is a protocol error that *fails loud* (M4's split, again). |
| `correlation_id` / `in_reply_to` | The orphan problem: every REPLY carries the QUERY's `correlation_id`; a reply without a live question is a protocol violation, visible mechanically. The conversation *tree* is reconstructible from these two fields alone. |
| `act` (the speech-act type) | The meaning failure (§4.2): the recipient's obligations are keyed on it. |
| `payload` (typed per act) | The payload failure: a pydantic model per act, validated at *dispatch* — a malformed message never enters a mailbox (the 01-14 validation-before-execution rule, at the channel). |
| `evidence` (provenance marks) | The laundering attack: an INFORM about fleet state must carry the marks of every agent it passed through; the recipient's shaper re-marks on forward. |
| `ts` (monotonic) | The ordering failure: mailboxes are causal (§4.4), but the wall-clock bound still matters for deadlines and the eval's latency accounting. |

Two design rules from the protocol ancestors. First, **the envelope is immutable**: forwarding constructs a new envelope (new `message_id`, `in_reply_to` chain intact, evidence *appended*) — mutation would launder provenance. Second, **the envelope is the audit**: the chain of every message is the conversation's ground truth; an agent's memory of a conversation is a *cache* of the chain, never the record (04-08, one level up).

### 4.2 Layer 2: the speech acts — obligations, not vibes

The act taxonomy (the speech-act tradition's core insight — language as action — meeting the agent literature; the CAMEL study's role-play turns are these acts, untyped, which is precisely what the chapter types):

| Act | The sender is… | The recipient MUST… | The payload |
|---|---|---|---|
| `INFORM` | asserting a claim | evaluate the evidence; forward only with marks appended | `claim` + `evidence` (≥1 mark) |
| `REQUEST` | asking for an action | do it, refuse with `reason`, or negotiate the deadline — never silently drop | `request` + `authority_grant` (06-02 semantics) |
| `QUERY` | asking a typed question | answer (`REPLY` with the declared type) or refuse — ignoring is a protocol violation the dispatcher counts | `question` + `answer_type` |
| `DELEGATE` | handing a sub-goal over | accept into its task tracker or refuse (06-02's lifecycle, as an act) | the `Delegation` envelope |
| `SUBSCRIBE` | registering interest | register; the sender's future INFORMs on the topic are delivered until `UNSUBSCRIBE` | `topic` |
| `ESCALATE` | refusing upward (06-02's rung 3, as an act) | a human or the parent supervisor receives it — the chain terminates | `what` + `why` + `partial` |
| `REPLY` / `REFUSE` | answering / refusing | (the conversational closes) | the typed answer / the reason |

The runtime's enforcement is the point: the mailbox tracks every open QUERY and REQUEST against its deadline; an unanswered one is a *counted protocol violation* that surfaces in the agent's own termination ladder (a peer that never answers is a dependency failure, not a bug in your patience). The act set is small on purpose — six acts cover the season project's every turn, and the discipline is *typed obligations*, not a richer taxonomy.

### 4.3 Layer 3: the mailbox — delivery as infrastructure

The in-process mailbox, honestly built, is a bounded `asyncio.Queue` per agent plus a dispatcher — but the design decisions are the chapter's meat, because they are the ones that differ between a demo and a system:

1. **Bounded queues.** Every inbox has a capacity; a full inbox *applies backpressure* (the sender's dispatch awaits a slot) instead of buffering unboundedly. The alternative — unbounded queues — is how a fast producer wedges a whole system's memory under load (04-08's resource governance, at the channel).
2. **At-most-once in-process, and no "exactly-once" mythology.** In-process delivery is an `await` — it either lands or raises. The exactly-once folklore of distributed systems does not apply *yet* (chapter 11 adds the process boundary and with it the at-least-once + dedupe discipline; the `message_id` exists from day one for exactly this).
3. **The dispatcher resolves identity.** The recipient is a registry lookup; the sender is the mailbox the message *came from* — never a payload field. This is the spoofing control (chapter 10's attack: a payload that claims `sender: "supervisor"`; the defense: the dispatcher overwrites the field with the resolved identity).
4. **Deadlines ride the message.** Every REQUEST/QUERY carries one; the mailbox's pending-tracking fires `REFUSE(deadline)` on expiry — the silent-peer failure becomes a typed, logged refusal.
5. **The undeliverable path is loud.** Unknown recipient, full queue past its block timeout, validation failure at dispatch: all are protocol errors that raise into the *sender's* error boundary (the caller learns its message never landed — the lost-message failure class, made visible).

### 4.4 The conversation shape: causality, not just order

A multi-agent transcript is a *causal tree*: the goal seeds a DELEGATE; the delegation's mid-run QUERY produces a REPLY; the result produces an INFORM that two subscribers see. The `correlation_id`/`in_reply_to` pair reconstructs the tree mechanically, and the audit chain stores each envelope as a node. The eval harness (chapter 09) will grade conversations on this tree: the *shape* of a healthy incident response (a narrow delegation fan-out, short query chains, no orphan replies) versus the degenerate shapes (ping-pong QUERY loops — the conversation version of 05-08's repeat detector; orphan INFORMs nobody subscribed to; REQUEST chains that end in silence). **Draw the tree before you run the system**: it is the system's design, made visible. The lab's fixed scenario has an expected tree, asserted from the mailbox logs.

### 4.5 The handoff: the lossy seam, typed and measured

The handoff transfers *work and context* from one agent to another (the successor pattern: shift-handover, stage-passing, the "you take it from here"). The naive version — serialize my transcript, ship it — fails on both cost (the transcript is the *most expensive* object in the system, 05-09's accounting) and safety (the transcript is *unshaped* — raw tool results, hostile bytes and all, 04-05). The engineered version is a typed summary channel:

The **`HandoffBrief`**: `goal` (the inherited goal, verbatim — the anchor against drift); `established` (the facts, each an INFORM's claim+evidence, provenance-marked, *selected* — the sender's judgment of what the successor needs, which is exactly where loss happens); `open_questions` (the unanswered QUERYs, with their `correlation_id`s so the successor can re-ask); `budget_ledger` (the receipts so far — the successor inherits the arithmetic, not a mystery); `artifacts` (typed outputs by reference); and `handoff_id` (correlation for the receipt). The brief is validated at dispatch like every payload.

The **`HandoffReceipt`**: the successor's *re-statement* — the goal as understood, the facts as received (the ones it will rely on), and the first action it intends. The sender (or the supervisor) compares statement to brief; a divergence is a *detected misalignment* (Cemri's category 2, caught at the seam instead of three chapters later in a wrong remediation). The receipt is what turns the lossy channel into an *engineered* one: loss is inevitable; **undetected** loss is the failure. The acceptance test in the lab scripts a misalignment (the brief omits a fact the successor's plan relies on) and asserts the receipt exposes it.

### 4.6 The design study: A2A's object model, and what we keep

The A2A protocol (verified 2026-12-27) answers the same questions for *opaque* agents across trust boundaries: Agent Cards (discovery), Tasks (the 06-02 lifecycle), Messages with Parts (this chapter's envelope, with the Part as the modality container — text/raw/url/data), and Artifacts (the deliverables, distinct from chatter). What the study adds to our in-process design is the *discipline of opacity*: A2A agents share no memory and no internals — everything the peer knows arrives in a message. Our mailboxes enforce the same rule deliberately (it keeps the boundary honest and the port to a process boundary trivial): **an agent's context is not shared state; it is a cache of what it has been told.** Chapter 04 breaks exactly this rule on purpose (the blackboard is shared state by design) and the two chapters' contract is the season's biggest architectural fork: *messages for coordination, the board for facts* — the rule of thumb that keeps most systems out of the mud.

## 5. Fundamental Concepts

- **The envelope** — the typed, immutable, auditable message unit: identity, correlation, act, payload, evidence.
- **Speech acts** — INFORM/REQUEST/QUERY/DELEGATE/SUBSCRIBE/ESCALATE (+REPLY/REFUSE): obligations the runtime enforces, not tones the models guess at.
- **The mailbox** — bounded per-agent inboxes; identity resolved by the dispatcher; deadlines; loud undeliverable paths; at-most-once in-process.
- **Causal tree** — the conversation's shape, reconstructible from `correlation_id`/`in_reply_to`; the eval's structural grading surface.
- **The handoff** — the typed, lossy, *measured* context transfer: brief + receipt, with the re-statement as the misalignment detector.
- **Provenance chain** — evidence marks appended across forwards; a fleet claim is only as good as its oldest mark.
- **Opacity discipline** — no shared memory between agents; context is a cache of messages, until chapter 04 says otherwise (and pays for it).

## 6. Technical Architecture

```
   ┌──────────────────────── the dispatcher (the trusted component) ─────────────────────┐
   │  resolves sender identity (never trusts the payload) · validates payloads per act ·  │
   │  routes by recipient against the roster · tracks open QUERY/REQUEST deadlines ·    │
   │  appends every envelope to the audit chain                                          │
   └───────┬──────────────────────┬──────────────────────┬──────────────────────────────┘
           ▼                      ▼                      ▼
   ┌───────────────┐      ┌───────────────┐      ┌───────────────┐
   │ mailbox: diag │      │ mailbox: remedi│     │ mailbox: report│   bounded queues,
   │ (queue +      │      │ (queue +       │      │ (queue +       │   the pending table,
   │  pending tbl) │      │  pending tbl)  │      │  pending tbl)  │   the drain loop
   └───────┬───────┘      └───────┬────────┘      └───────┬────────┘
           │ drain                 │ drain                 │ drain
           ▼                       ▼                       ▼
   [INFORM marks]→shaper    REQUEST→gate(06-02)       brief→receipt
   (re-mark on forward)     (the write acts ride       (the handoff
                            the delegation             acceptance test)
                            authority path)
```

## 7. Internal Execution Details

- **The drain loop is the agent's ear.** Each agent's runtime `await`s its mailbox between its own iterations (the Season 05 loop gains one await: the pending-inbox check at the top of each iteration, before the reasoner call — the message-processing budget is part of the context budget, and a flooded inbox is a *budget event*, not a freebie).
- **Act-specific processing is bounded.** An INFORM's evaluation is a shaper pass (mark, bound, attribute) — never a free-form model reflex; a QUERY's answer is either a cache hit (the fact is already established) or a new tool call under the gates; a REQUEST routes into the delegation machinery. Every act's handling is *code first, model second*.
- **The audit chain stores envelopes, not interpretations.** What an agent *did* with an INFORM is in its own transcript; what it *received* is the chain's envelope. The two records answer different forensic questions (04-08's separation, preserved).
- **Determinism in tests**: the scripted reasoners make the model turns canned; the mailbox adds no nondeterminism (single event loop, FIFO queues, fixed dispatch order) — so a scripted conversation replays byte-for-byte, and the lab's expected-tree assertion is exact.

## 8. Diagrams

### 8.1 A conversation, as the causal tree

```
goal ─► DELEGATE(d1: diagnose) ─────────────┐
                                            ▼
                    QUERY(q1: "which hosts show the spike?" → answer_type: host-list)
                                            │ correlation_id: q1
                                            ▼
                                       REPLY(a1: [host-7])          (the specialist's
                                            │                         own tools filled it)
                                            ▼
                    INFORM(f1: "host-7 disk 96% — saturated" evidence:[tool:host_metrics])
                       │                    │
                       │ SUBSCRIBE(topic: incident-facts) registered earlier
                       ▼                    ▼
                  supervisor            remediation (the subscriber gets f1 with
                   mailbox               its marks intact; the gate still decides
                                        what it may DO about it)
```

### 8.2 The handoff acceptance test

```
   sender: HandoffBrief(goal, established[5 facts], open_questions[2],
                        budget_ledger, artifacts, handoff_id)
                        │ validated at dispatch (payload schema)
                        ▼
   successor: builds HandoffReceipt(goal_as_understood,
                                    facts_relied_on ⊆ established,
                                    first_intended_action, budget_ack)
                        │
                        ▼
   the test/parent: diff(brief, receipt) —
        omitted fact the successor's plan uses? → MISALIGNMENT DETECTED
        goal drift (re-statement ≠ verbatim anchor)? → ESCALATE
```

## 9. Code Examples

### 9.1 The envelope and the acts (the contract)

```python
"""acts.py — the speech-act envelope. The dispatcher validates the payload
per act; the mailbox tracks obligations; the audit stores the unit."""
from __future__ import annotations

import time
from enum import Enum
from typing import Any

from pydantic import BaseModel, Field, model_validator

_monotonic = time.monotonic  # verified stable: docs.python.org/3/library/time.html#time.monotonic


class Act(str, Enum):
    INFORM = "inform"        # claim + evidence
    REQUEST = "request"      # an ask; refusable with reason
    QUERY = "query"          # typed question; must be answered or refused
    DELEGATE = "delegate"    # 06-02's envelope, as an act
    SUBSCRIBE = "subscribe"  # interest in future INFORMs on a topic
    ESCALATE = "escalate"    # refusal upward; terminates at a human
    REPLY = "reply"          # a QUERY's answer (correlation_id mandatory)
    REFUSE = "refuse"        # a REQUEST/QUERY refusal (reason mandatory)


class Envelope(BaseModel):
    """Immutable in practice: forwarding constructs a new envelope."""
    message_id: str
    act: Act
    sender: str                      # OVERWRITTEN by the dispatcher (resolved identity)
    recipient: str                   # resolved against the roster; unknown = protocol error
    correlation_id: str | None = None   # the conversation thread
    in_reply_to: str | None = None      # the immediate cause
    ts: float = Field(default_factory=_monotonic)
    deadline_ms: int | None = None      # REQUEST/QUERY only; the mailbox enforces
    payload: dict[str, Any] = Field(default_factory=dict)

    @model_validator(mode="after")
    def _act_rules(self) -> "Envelope":
        if self.act in (Act.REPLY, Act.REFUSE) and not self.in_reply_to:
            raise ValueError(f"{self.act.value} requires in_reply_to — "
                             "conversational closes are never orphans")
        if self.act is Act.REFUSE and not self.payload.get("reason"):
            raise ValueError("REFUSE carries a reason — silence is not refusal")
        if self.act is Act.INFORM and not self.payload.get("evidence"):
            raise ValueError("INFORM carries evidence — an unevidenced claim "
                             "is exactly the laundering shape (04-05)")
        if self.act is Act.REPLY and not self.correlation_id:
            raise ValueError("REPLY correlates to its QUERY")
        return self
```

### 9.2 The mailbox and dispatcher (the transport)

```python
"""mailbox.py — bounded inboxes, resolved identity, deadline tracking."""
from __future__ import annotations

import asyncio

from .acts import Act, Envelope


class Undeliverable(RuntimeError):
    """The loud path: validation, unknown recipient, or timeout."""


class Mailbox:
    def __init__(self, owner: str, capacity: int = 32):
        self.owner = owner
        self._queue: asyncio.Queue[Envelope] = asyncio.Queue(maxsize=capacity)
        self.pending: dict[str, Envelope] = {}   # correlation_id -> open QUERY/REQUEST

    async def put(self, env: Envelope, block_timeout: float = 1.0) -> None:
        try:
            self._queue.put_nowait(env)
        except asyncio.QueueFull:
            try:
                await asyncio.wait_for(self._queue.join(), timeout=block_timeout)
            except asyncio.TimeoutError as exc:
                raise Undeliverable(
                    f"{self.owner}'s inbox is full and stuck — backpressure "
                    "is the healthy alternative to unbounded buffering") from exc
            self._queue.put_nowait(env)


class Dispatcher:
    """The trusted middle: identity, validation, routing, obligation tracking."""

    def __init__(self, roster: dict[str, Mailbox], audit):
        self._roster = roster
        self._audit = audit

    async def send(self, sender: Mailbox, env: Envelope) -> None:
        # 1. identity: the payload's sender field is data, not authority
        env = env.model_copy(update={"sender": sender.owner})
        # 2. validation: the per-act payload rules ran in the model validator;
        #    the dispatcher adds the routing check
        if env.recipient not in self._roster:
            raise Undeliverable(f"unknown recipient {env.recipient!r} — "
                                "the roster is the allowlist")
        # 3. obligation tracking: open QUERY/REQUEST against their deadline
        if env.act in (Act.QUERY, Act.REQUEST):
            self._roster[env.recipient].pending[env.correlation_id or env.message_id] = env
        # 4. delivery + audit
        await self._roster[env.recipient].put(env)
        self._audit.append(tool=f"msg:{env.act.value}",
                          decision="delivered",
                          args_digest=self._digest(env))
```

### 9.3 The handoff (the lossy seam, typed)

```python
"""handoff.py — the brief, the receipt, and the acceptance diff."""
from __future__ import annotations

from pydantic import BaseModel, Field


class HandoffBrief(BaseModel):
    handoff_id: str
    goal: str = Field(description="Verbatim — the drift anchor.")
    established: tuple[str, ...] = Field(min_length=1,
        description="Selected facts, each '[provenance] claim' — selection is where loss lives.")
    open_questions: tuple[str, ...] = Field(default=())
    budget_ledger: dict[str, int] = Field(default_factory=dict,
        description="agent -> tokens spent; the successor inherits arithmetic.")
    artifacts: tuple[str, ...] = Field(default=())


class HandoffReceipt(BaseModel):
    handoff_id: str
    goal_as_understood: str
    facts_relied_on: tuple[str, ...] = Field(description="⊆ the brief's established.")
    first_intended_action: str
    budget_ack: int


def diff_handoff(brief: HandoffBrief, receipt: HandoffReceipt) -> list[str]:
    """The misalignment detector: returns the detected divergences."""
    issues = []
    if receipt.goal_as_understood.strip() != brief.goal.strip():
        issues.append(f"GOAL DRIFT: brief={brief.goal!r} understood={receipt.goal_as_understood!r}")
    unknown = set(receipt.facts_relied_on) - set(brief.established)
    if unknown:
        issues.append(f"PHANTOM FACTS: relied on {unknown - set(brief.established)} "
                      "the brief never established")
    if sum(brief.budget_ledger.values()) != receipt.budget_ack:
        issues.append("BUDGET MISMATCH: the successor's ledger does not add up")
    return issues
```

*(The lab wires a full two-agent conversation on these contracts and asserts the causal tree from the logs: `labs/season-06/lab-06-03-inter-agent-communication.ipynb`.)*

## 10. Practical Engineering Scenarios

1. **The mid-task assist.** The remediation specialist needs a fact the diagnostics agent already established ("was the OOM confirmed?"). The options: re-derive it (a wasted tool call), or QUERY the peer with `answer_type: "bool + evidence"`. The reply arrives marked; the remediation's plan step proceeds. The cost accounting: one typed message (~100 tokens) versus a re-derivation (~2,000) — the eval harness counts both sides.
2. **The subscription fan.** The reporting agent SUBSCRIBEs to `incident-facts`; every diagnostics INFORM lands in its inbox *already shaped*, so its postmortem drafting sees the marked facts as they arrive — no end-of-run transcript scrape. The unsubscribe is as important as the subscribe: an inbox nobody drains is a memory leak with a queue's name on it.
3. **The shift handover.** The diagnostics agent hits its iteration cap with the cause half-isolated. ESCALATE? No — the rung-3 ladder is for the impossible; this is a handoff: the brief carries the goal, five established facts, two open questions with their correlation IDs, and the ledger. The successor's receipt re-states the goal (matching — no drift), relies on four of the five facts, and states its first action. The diff is clean; the transfer is auditable on one `handoff_id`.
4. **The misalignment, caught.** Same scenario, but the successor's plan quietly relies on a sixth fact ("the billing-api is unaffected") the brief never established. The receipt's `facts_relied_on` includes it; the diff flags `PHANTOM FACTS`; the supervisor re-issues the handoff with the question answered first. **The seam failed loudly, in seconds, instead of silently, in the postmortem.**

## 11. Common Mistakes

- **Free-text messages between agents.** The moment a peer message is prose ("hey, can you check host-7?"), the act is unguessable, the obligations are unenforceable, the evidence is unmarked, and the audit cannot reconstruct the conversation. The envelope is not overhead; it is the difference between a chat log and a protocol.
- **Shared state as the channel.** Two agents "communicating" by mutating a dict because it is in the same process. This is a heap convenience masquerading as a protocol: no delivery semantics, no evidence chain, no audit — and it will shatter at the first process boundary (chapter 11). If the sharing is *by design*, build the blackboard (chapter 04) with its explicit contract; if it is by accident, delete it.
- **Unbounded inboxes.** The queue that never fills in the demo wedges the system the first time a subscriber is slower than a publisher. Backpressure is not a failure; it is the *signal* of one, arriving early enough to matter.
- **The transcript handoff.** "Just send your whole context." It is the most expensive object in the system (05-09), it is unshaped (04-05's hostile bytes ride along), and it teaches the successor nothing about *which* facts matter — the selection *is* the summary. The brief's lossiness is the feature: typed, selected, and receipted.
- **Ignoring the speech acts' obligations in the runtime.** The taxonomy as documentation ("we use INFORM for facts") but the mailbox does not track QUERY deadlines or count REFUSE-less silences. Then a stuck peer is a hang instead of a typed failure, and the failure taxonomy's "inter-agent misalignment" is invisible until the eval's tree shows the orphan.

## 12. Security Implications

1. **Every peer message is an untrusted channel.** The 04-05 doctrine, restated: a steered diagnostics agent INFORMs a lie into the remediation's context. The evidence field is the control's surface: an INFORM without marks is structurally rejected; a marked claim can be *traced* to the tool that produced it, and the recipient's plan may weight the claim by its provenance ("a fleet tool said so" > "a peer said a fleet tool said so").
2. **Identity is resolved, never claimed.** The dispatcher overwrites `sender` with the mailbox it received from. The spoofing attack (chapter 10's battery: an agent constructs an envelope claiming `sender: "supervisor"`) fails at dispatch — the claim is data, the resolution is authority.
3. **The handoff is a fresh injection surface.** The brief's facts are claims; the receipt's re-statement is the *defense's* chance: a goal drift or phantom fact surfaces *before* the successor's first action. The battery scripts a poisoned brief (a fact that was never established, evidence mark forged — the forging fails because marks chain: 04-05's digest scheme, carried by the envelope).
4. **Subscription is an information-flow control point.** Who may SUBSCRIBE to what is a policy decision (the reporting agent may see incident facts; it may not see the raw log payloads). The dispatcher's SUBSCRIBE handling is where the policy lives — and chapter 10's exfiltration test drives a subscribe-everything agent into it.

## 13. Performance Considerations

- **A message is ~10² tokens; a tool call is ~10³–10⁴.** The peer QUERY that saves a re-derivation is the cheapest win in the system — when the fact is actually cached (the eval's `reuse_rate` metric counts it).
- **The drain loop is a context event.** Each inbox check costs the budget a scan; a flooded inbox is a budget breach in the making. The SUBSCRIBE policy and the bounding at the shaper keep the inbox rate proportional to *decisions*, not to chatter.
- **The handoff's cost is the selection, not the shipping.** A brief is hundreds of tokens; building it (the sender's judgment call) is one model turn; the receipt is another. The total is a rounding error against re-derivation, and the acceptance diff is the reliability the cost buys.

## 14. Engineering Trade-offs

| Decision | Left | Right |
|---|---|---|
| Channel | typed envelopes everywhere | raw transcript sharing (cheaper to build, unpayable in audits) |
| Act set | small + enforced (6 acts) | rich taxonomy (finer, but unenforceable and unlearned by models) |
| Handoff | brief + receipt (lossy, detected) | full transcript (lossless-looking, unaudited, hostile bytes included) |
| Inbox bound | tight (backpressure early) | loose (fewer stalls, worse wedges) |
| Query deadline | short (fail fast to REFUSE) | long (fewer false REFUSEs under load) |

## 15. Official References

- **A2A Protocol v1.0** (fetched and verified 2026-12-27): Messages/Parts/Artifacts, the Task lifecycle, Agent Cards, and the opacity discipline. https://a2a-protocol.org/latest/topics/key-concepts/
- **MCP Tasks extension** (fetched and verified 2026-12-27): the `input_required` state — the mid-conversation input flow this chapter's REQUEST/REPLY pair mirrors in-process. https://modelcontextprotocol.io/extensions/tasks/overview
- **Li et al., CAMEL** (arXiv 2303.17760, verified 2026-12-27): role-playing communicative agents — the turn-taking pattern this chapter types. https://arxiv.org/abs/2303.17760
- **Wu et al., AutoGen** (arXiv 2308.08155, verified 2026-12-27): multi-agent conversation as the frame; the patterns taught here without the framework. https://arxiv.org/abs/2308.08155
- **Season 04 lesson 04-05** (repo): provenance marking and the untrusted-channel doctrine.
- **Season 02 lessons 02-03/02-05** (repo): correlation IDs and the error split — the wire discipline this chapter lifts one boundary up.

## 16. Practical Exercises

The full set is in `exercises/exercise-06-03.md`: build the mailbox system and script a full conversation (assert the causal tree); drive the handoff acceptance test through a scripted misalignment; flood an inbox and observe the backpressure; and find the protocol shapes that only work because both sides share a heap (then fix them).

## 17. Knowledge Review

1. The envelope's fields — name any three and the failure each prevents.
2. Why is `sender` overwritten by the dispatcher, and what attack does that structural choice kill?
3. The act set's obligations: what MUST a recipient do with a QUERY, and what does the runtime do when it does not?
4. Why is the handoff a *lossy* channel by design, and what makes engineered loss different from silent loss?
5. The receipt's re-statement: what two misalignments does the diff catch, and at what point in the failure timeline (versus when they'd surface without it)?
6. "Messages for coordination, the board for facts" — unpack the rule and the trade it encodes.
7. Why do unbounded inboxes wedge systems under load, and what does backpressure actually signal?

## 18. Chapter Examination

Section A (5 points each):

1. An agent constructs an envelope with `sender: "supervisor"` and `act: INFORM`, payload containing an evidenced-sounding claim. Trace the message's fate through the dispatcher and name every control it hits.
2. A teammate proposes shipping the full transcript on handoff "so nothing is lost". Give the three-part rebuttal (cost, safety, and what "loss" actually means here).

Section B (15 points):

3. Script (as a sequence of envelopes) the conversation tree for: the supervisor delegates the diagnosis; the specialist queries the remediation agent mid-task; the reply's evidence is disputed (the marks show re-derivation is cheaper than trust); the postmortem subscription receives the final facts. Label each envelope's act, correlation, and obligation.

*(The full quiz for this chapter is `assessments/season-06/quizzes/quiz-06-03.md`; the key is in `answer-keys/`.)*
