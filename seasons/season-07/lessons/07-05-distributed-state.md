# Chapter 07-05 — Distributed State: The Board Across the Boundary

```yaml
chapter_code: "07-05"
title: "Distributed State: The Board Across the Boundary"
season: "Season 07 — Distributed Agents & Trust Boundaries"
estimated_time: "4–5 hours"
prerequisites:
  - "Season 07 lessons 07-01..07-04 (the boundary, the wire, the delivery, the supervised processes that now share the board)"
  - "Season 06 lesson 06-04 (the blackboard: slots, lineage, projections, the scheduler — the design this chapter takes across)"
  - "Season 06 lesson 06-09 (the eval harness: the metrics the distributed board adds)"
runtime: "Python 3.12, asyncio, pydantic v2; stdlib only"
exercise_file: "exercises/exercise-07-05.md"
quiz_file: "assessments/season-07/quizzes/quiz-07-05.md"
doc_verification_date: "2026-12-28"
```

## 1. Chapter Introduction

Season 06's board was a Python list under one `asyncio.Lock`, and its discipline — *no awaits inside sections* — was what made the lock meaningful. Across a process boundary the lock is worthless: the other process cannot take your lock, and the shared heap the lock protected does not exist. What remains is the board's *design*: append-only entries, supersession lineage, evidence marks, a pure current-view fold. This chapter's thesis is that the design was not merely lock-compatible — it was **epoch-compatible**: the properties that made the board auditable in-process are exactly the properties that make a multi-writer, cross-process board *correct* without a distributed lock.

The build is the **single-writer epoch protocol**: the board lives in one process (the *board server* — deliberately not "the board database": it is a Season 06 agent-shaped component behind the season's own transport), and every other process reaches it as a client: asserts, supersessions, retracts, and reads ride the envelopes over the wire (07-02's transports, 07-03's delivery semantics — an assert is effectful: at-least-once + the board's natural idempotence on entry IDs). The **epoch** is the correctness core: the board's state carries a monotonically increasing number, and every write advances it; every read carries the epoch it read at; and the two disagreement classes the protocol must answer — **concurrent supersession** (two agents superseding the same predecessor from different processes) and **stale read** (an agent planning on epoch N while the board has advanced to N+3) — are *detected by the epochs, resolved by the board's own semantics* (the lineage), never by a lock.

The chapter's second build is **read repair**: the projection (06-04's bounded, budgeted read) gains a *consistency guarantee* the in-process version got for free (the single loop meant a read saw all writes up to its read). Cross-process, a read is a message round-trip and the guarantee must be *stated*: the board server's reads are epoch-stamped and *causally fresh* (the read reflects every write the reader's own causally-prior messages produced — the happened-before discipline again), and the *stale-but-detectable* case (a read whose epoch trails the writer's) is a first-class outcome the caller can act on (re-read, or proceed on the projection's own epoch annotation — the honest choice, priced).

The battery's piece (built here, attacked in 07-09): the **split-brain scenario** — two processes that each believe they hold the board (a network partition played on loopback: the board server's client sees the connection reset, and a *mis-designed* system would fall back to a local copy). The design's answer is structural: **there is no local copy** — the board server is the single authority, the clients hold only projections (caches, marked with their epochs), and a partition means *reads fail loudly* until the connection returns, not that two boards diverge silently. The lineage survives; the epochs detect; the split never happened — because there was never a second board to split.

## 2. Learning Objectives

After completing this chapter you can:

1. State why the board's Season 06 design (append-only, lineage, evidence, the pure fold) is epoch-compatible — and which property the lock *actually* provided (the one the epoch replaces).
2. Build the board server: the board behind the season's transport, the message surface (assert/supersede/retract/read as protocol messages), and the natural idempotence of entry-keyed asserts.
3. Implement the epoch protocol: monotonic numbers, epoch-stamped writes and reads, and the two disagreement classes (concurrent supersession, stale reads) detected and resolved by the board's semantics.
4. Resolve concurrent supersession deterministically: the lineage's tiebreak (the digest ordering — no timestamps, no locks) and the losing writer's *visible* outcome (the refusal with the current entry — an update-your-belief event, not a silent overwrite).
5. Implement read repair: causally-fresh reads, epoch-annotated projections, and the caller's priced choices on staleness.
6. Build the split-brain defense structurally: no local copies, projections as marked caches, loud partition failures — and script the scenario on loopback.
7. Extend the eval: the board's distribution metrics (write latency, read staleness distribution, supersession conflicts per incident, partition events = 0 silent).

## 3. Prerequisites

- **Season 07 lessons 07-01..07-04** — the wire, the semantics, the processes that now share this state.
- **Season 06 lesson 06-04** — the board's design, taken across whole.
- **Season 06 lesson 06-03** — the envelopes the board's messages ride.
- **Season 04 lesson 04-08** — the chain: the durability discipline the board server inherits.
- **Environment**: Python 3.12, `asyncio`, `pydantic` v2.

## 4. Theory: Detailed Explanation

### 4.1 What the lock actually provided — and what replaces it

The in-process lock protected exactly one thing: **the atomicity of the check-and-append** (the ownership check, the supersede-target lookup, the append — one section, no awaits, no interleaving). Cross-process, that atomicity moves *into the board server*: the check-and-append is one function call in one process, and the process boundary has *given* us the serialization the lock was built to provide — the server's event loop is the section. The insight is the season's recursion again: **the process is the lock** — a coarse, slow, honest lock whose "critical section" is the server's single-threaded handling of one message.

What the lock did *not* provide — and what the epochs must — is the *ordering across operations*: two asserts arriving in interleaved order, a supersede racing its target's retraction, a read concurrent with a write that changes what the read should return. These are not lock problems (the server serializes them); they are **semantics problems** — and the board's Season 06 semantics were built to answer them: the append-only entries make "arrival order" the only order that matters (there is no mutation to race); the supersession links make the lineage a graph (a later supersede of an already-superseded entry is a lineage fact, not a conflict); and the pure fold makes every read a function of the entries *at a stated epoch* — the staleness is visible, not hidden.

### 4.2 The board server: the message surface

The board's API becomes six message classes (the envelopes, the acts — each with its delivery semantics from 07-03's table):

| Message | The act | Delivery | The idempotence |
|---|---|---|---|
| `BoardAssert` | an entry + the writer's identity | at-least-once + dedupe | natural: the entry ID — a re-delivery is a duplicate-entry refusal (the board's own answer, audited) |
| `BoardSupersede` | the new entry + `supersedes` | at-least-once + dedupe | natural on the new entry's ID |
| `BoardRetract` | the entry + the reason | at-least-once + dedupe | natural (a re-retraction is a no-op — "already retracted" is a status, not an error) |
| `BoardRead` | the slots + the budget | at-most-once (a request, but a *fresh* read each time is correct — the answer is a function of the epoch) | n/a |
| `BoardListen` | the subscription (the 06-03 topic fan, now board-side) | at-least-once, re-established after restart (T2) | the listener dedupes |
| `BoardEpoch` | the heartbeat-class epoch ping (the freshness question) | at-most-once | n/a |

The identity rule from 06-03 carries: the writer is *resolved* at the server (the connection's authenticated identity — 07-07 adds the token; here the connection's process identity), never the payload's claim. The server's own chain records every message (the audit continuity: the board's events were always chain events; now the chain lives beside the board in the same process — the two durable structures colocated deliberately).

### 4.3 The epoch protocol

The board's state carries `epoch: int`, advanced on every mutating message (assert, supersede, retract). The protocol's rules:

1. **Every write's response carries the new epoch** — the writer learns "my entry is at epoch N" (the causality token: the writer's *subsequent* messages can cite it, and the reader's freshness questions have a number to ask against).
2. **Every read's response carries the epoch it read at** — the projection's annotation: "this view is as of epoch N."
3. **The happened-before freshness guarantee**: a reader who has *causally* produced a write (its assert was ACKed at epoch N) will read at epoch ≥ N — the read *includes its own effects* (the causal freshness: the guarantee the in-process single-loop gave for free, now a stated property the server honors by construction — the reads are served after the writes in the single loop, and the epoch numbers make the ordering checkable).
4. **The stale-but-detectable case**: a reader whose *last contact* was epoch 3, reading now at epoch 9, gets a fresh view (the server's current fold) with the epoch 9 annotation — the *reader's own belief* about the board (its projection cache) is what can be stale, and the annotation makes the staleness arithmetic: `9 - 3 = 6 writes happened that this projection did not see`. The caller's choices: re-read (fresh, but the budget pays again) or proceed on the annotated view (the staleness is *priced into the decision* — the design's honesty).

### 4.4 Concurrent supersession: the lineage's tiebreak

Two processes supersede the same predecessor `e3` nearly simultaneously: `e7.supersedes = e3` and `e8.supersedes = e3`, arriving in some order. The in-process board had the same case (two agents, one loop) and resolved it the same way this chapter formalizes: **both entries land** (the append-only design does not refuse either), the lineage holds *both* links, and the `current()` fold must now decide: with two entries both superseding `e3` and neither superseding the other, which is current?

The **deterministic tiebreak**: the fold's rule is structural, not temporal — among un-retracted, un-superseded entries in a slot, the *current* set is all of them unless one supersedes the other; when two siblings supersede the same predecessor, **both are current** (the conflict is *visible* — 06-08's territory: the board holds the disagreement, the arbitration resolves it as another board event). The design's refusal to pick a winner silently is the same refusal Season 06 made; the epochs just make it *reachable* — the conflict is now a cross-process fact, detected by two writers' responses both succeeding, resolved by the consensus layer's arbitration entry superseding *both*.

The **losing-writer experience**: there is none — both supersessions succeeded, and both writers' next reads show the conflict (two currents, the slot's view carrying both with their evidence). The 06-08 detection fold runs client-side on the projection — the conflict detector is *the same code*, now reading the epoch-annotated view. The board's distribution did not change the consensus problem; it made it *arrive* rather than hide.

### 4.5 Read repair and the projection cache

The client's projection (the bounded, budgeted read from 06-04) becomes a **marked cache**: `{slots, view, epoch, at}` — the staleness arithmetic on every hit. The repair paths:

- **On conflict with the writer's own knowledge** (the client wrote an entry at epoch N; its cached projection says epoch N-2): the projection is stale *by its own causality* — the repair is the read (the causal freshness guarantees the read includes the write).
- **On the epoch ping's divergence** (the heartbeat-class `BoardEpoch` says the board is at N+5; the cache says N): the staleness is a *number*, and the caller's policy decides (re-read the hot slots; proceed on the annotation for the cold).
- **On a slot-driven read** (the agent's plan names the slots it needs): always fresh (a read per use — the budget's cost, priced) — the *cache* is an optimization for the repeated same-slots reads within one reasoning turn, and its staleness is bounded by the turn's length (the plan's causality: nothing else in *this* agent's turn wrote the board).

The metrics the eval gains: `read_staleness_distribution` (the epochs-lagged numbers), `re_reads` (the repair cost), `supersession_conflicts` (the lineage tiebreaks — a few per incident are the healthy noise of parallel agents; a spike is a coordination smell the trajectory family catches).

### 4.6 The split-brain defense, structurally

The scenario: the board server's connection drops (07-02's reset — a scripted "partition" on loopback: the server's socket pauses; the client's writes time out). The mis-design's path: the client "falls back" to a local board copy, the incident continues on diverging state, and the heal (the partition ends) merges two lineages that disagree — the split-brain, the distributed-state disaster. The design's answer is *structural*, stated in one rule: **there is no local board** — the clients hold projections (marked, epoch-annotated caches), and the partition's experience is:

- The writes **fail loudly** (the ladder's deadline: the assert does not land; the caller's rung answers — the delegation fails, re-enters, or escalates per 06-02's ladder — never "succeeds" against a phantom board).
- The reads **fail loudly** (the same deadline; the agent's plan degrades or waits — the incident *slows*, it does not *diverge*).
- The heal is **boring**: the connection returns, the epoch ping reveals the true epoch, the projection's staleness is a number, the repair is a read — no merge, no conflict resolution ceremony, because there was never a second authority.

The lab scripts the loopback partition (the server's accept-loop pauses on cue — the causal trigger), and the assertions: zero writes to a phantom, zero divergent lineages, the incident's audit showing the degradation (the loud failures) and the heal (the epoch numbers) — the split-brain test is the chapter's capstone and 07-09's battery anchor.

### 4.7 The board server's own supervision

The board server is a process — 07-04's machinery applies to it *directly*: the heartbeat (its own beats to the supervisor), the crash window (the board's writes are chain writes — the write-ahead discipline from 07-04 applies: the intent and the append are one durable act), and the restart (the board's state is the durable chain + the entries — the fresh process *replays the chain* to reconstruct the entries: the epoch continuity is the chain's own length, and the re-established subscriptions follow T2's rule). The board's durability answer is the same as the audit's: **the chain is the board** — the entries are a materialized view of their own records, rebuilt on start (the reconstruction test in the lab: kill the board server, restart it, assert the fold is identical and the epoch has advanced monotonically — no reset, ever).

## 5. Fundamental Concepts

- **Epoch compatibility** — the Season 06 board's properties (append-only, lineage, the pure fold) that made the cross-process board correct without a distributed lock.
- **The process as the lock** — the board server's single-threaded handling replaces the asyncio section: the coarse, honest serialization.
- **The message surface** — six message classes (assert/supersede/retract/read/listen/epoch), each with its 07-03 delivery semantics; identity resolved at the server.
- **The epoch protocol** — monotonic numbers on writes and reads; the causal-freshness guarantee; the stale-but-detectable arithmetic.
- **Concurrent supersession's tiebreak** — both entries land, both are current, the conflict is visible (06-08 resolves it as a board event): no silent winners.
- **Read repair** — the marked projection cache (slots, view, epoch, at); the staleness as a number; the priced choices.
- **The split-brain defense** — no local boards; projections only; loud partition failures; the boring heal. The structural refusal of a second authority.
- **The chain is the board** — the entries as the materialized view; the reconstruction on restart; the epoch as the chain's length.

## 6. Technical Architecture

```
   agent process A                     agent process B
   ┌────────────────┐                 ┌────────────────┐
   │ the projection  │  (marked cache: │ the projection │
   │ {slots, view,   │   epoch, at)    │ (the same)     │
   │  epoch, at}     │                 └───────┬────────┘
   └───────┬────────┘                          │
           │ BoardAssert / Supersede / Retract / Read / Listen / Epoch
           │ (the envelopes; 07-03's delivery; at-least-once + the entry-ID dedupe)
           ▼                                   ▼
   ┌────────────────────────────────────────────────────┐
   │              THE BOARD SERVER (one process)          │
   │  the single-threaded handling: THE PROCESS IS THE LOCK│
   │  epoch: N (advanced on every write)                 │
   │  entries[] (append-only) + the lineage              │
   │  current(): the pure fold, at the stated epoch      │
   │  reads: causally fresh, epoch-annotated             │
   │  ── colocated ── the chain (the durable truth) ──   │
   │  (the entries ARE the chain's records: the board     │
   │   reconstructs on restart by replaying; the epoch   │
   │   is the chain's length — no reset, ever)            │
   └────────────────────────────────────────────────────┘
```

## 7. Internal Execution Details

- **The board server is one `asyncio` task per connection**, and the mutating handlers are synchronous functions (no awaits inside: the same 06-04 discipline, now the *server's* section) — the check-and-append is atomic by the loop, and the epochs make the serialization *observable* (the write's response epoch is the proof of the ordering).
- **The reconstruction on restart**: the board server's `start()` reads the chain and replays the board messages in order — the entries rebuilt, the supersession links restored, the epoch set to the chain's length. The reconstruction is *asserted identical* (the lab kills and restarts the server, then compares the fold before and after — byte-equal, the epoch advanced by the restart's own records).
- **The partition injection is causal, not temporal**: the server's fixture pauses its accept-loop when the test's trigger fires (the Nth message), and the client's failures are the ladder's deadline outcomes — the assertions are on the *failure events* and the heal's epoch numbers, never on wall-clock.
- **The client's projection cache is per-reasoning-turn**: created at the turn's start (or repaired mid-turn on the causal-freshness violation), discarded at the end — the cache's lifetime is the plan's causality window, which bounds its staleness *by design* rather than by hope.

## 8. Diagrams

### 8.1 The concurrent supersession, resolved visibly

```
  A: BoardSupersede e7.supersedes=e3 ──► server: epoch 12, both e7 and e3-in-line
  B: BoardSupersede e8.supersedes=e3 ──► server: epoch 13, BOTH LINKS LAND
                                            │
  A's next read (epoch 13):                  ▼
    [saturation] e7 (by A, conf .9)  ← current
    [saturation] e8 (by B, conf .85) ← current: THE CONFLICT IS VISIBLE
  the detection fold (06-08, client-side): Conflict(slot=saturation,
                                            entries=(e7,e8), kind=judgment)
  the arbitration (a board event): e9 supersedes BOTH, cites both — the
  resolution is itself in the lineage, and the fold picks e9
```

### 8.2 The split-brain, refused structurally

```
  the partition (the scripted pause):
    A's write ──✗ deadline: the assert FAILS LOUDLY
    A's read  ──✗ deadline: the projection cannot refresh
    A's plan: degrades / waits / escalates (06-02's rungs) — NEVER
              "succeeds against a phantom board"
  the heal:
    the connection returns; the epoch ping: the board is at N+5
    A's cache said N: the staleness is a NUMBER (6 writes missed)
    the repair: one read; the incident continues on the true fold
  the assertion: ZERO divergent lineages — there was never a second board
```

## 9. Code Examples

### 9.1 The epoch-stamped server core

```python
"""board_server.py — the single authority: the process is the lock, the
epoch is the observability, the chain is the durability."""
from __future__ import annotations

from pydantic import BaseModel, Field

from .substrate import BoardEntry, digest  # the Season 06 designs, carried


class BoardState(BaseModel):
    epoch: int = 0
    entries: list[BoardEntry] = Field(default_factory=list)


class BoardResponse(BaseModel):
    ok: bool
    epoch: int                       # every answer carries the epoch
    reason: str = ""
    view: dict | None = None         # reads: the fold, at this epoch


class BoardServer:
    """The single-threaded handlers: check-and-append in one section
    (the loop's atomicity); the write-ahead IS the chain append."""

    def __init__(self, chain):
        self._state = BoardState()
        self._chain = chain           # colocated: the chain is the board

    def handle(self, message: dict) -> BoardResponse:
        """One message, one section: the serialization is the loop's."""
        kind = message.get("kind")
        if kind == "assert":
            entry = BoardEntry.model_validate(message["entry"])
            dup = any(e.entry_id == entry.entry_id
                      for e in self._state.entries)
            if dup:                    # the natural idempotence: a re-delivery
                return BoardResponse(ok=False, epoch=self._state.epoch,
                                     reason="duplicate entry (re-delivery)")
            self._state.entries.append(entry)
            self._state.epoch += 1
            self._chain.append(method=f"board/assert:{entry.slot}",
                              decision="executed",
                              args_digest=digest(entry.model_dump()))
            return BoardResponse(ok=True, epoch=self._state.epoch)
        if kind == "read":
            slots = tuple(message["slots"])
            budget = message["max_tokens"]
            view = self._fold(slots, budget)
            return BoardResponse(ok=True, epoch=self._state.epoch, view=view)
        if kind == "epoch":
            return BoardResponse(ok=True, epoch=self._state.epoch)
        return BoardResponse(ok=False, epoch=self._state.epoch,
                             reason=f"unknown kind {kind!r}")

    def _fold(self, slots, budget) -> dict:
        """The pure fold at the current epoch (06-04's current + read)."""
        superseded = {e.supersedes for e in self._state.entries if e.supersedes}
        view = {}
        for e in self._state.entries:
            if e.retracted or e.entry_id in superseded:
                continue
            if e.slot in slots:
                view.setdefault(e.slot, []).append(
                    {"entry_id": e.entry_id, "claim": e.claim,
                     "by": e.asserted_by, "conf": e.confidence})
        return view

    def reconstruct(self) -> int:
        """The restart: replay the chain; the entries are the records."""
        self._state = BoardState(epoch=len(self._chain.records))
        # the full reconstruction replays the board messages in order —
        # the lab implements it against the chain's own records
        return self._state.epoch
```

### 9.2 The client's marked projection

```python
"""projection.py — the read cache with its staleness as arithmetic."""
from __future__ import annotations

from pydantic import BaseModel


class Projection(BaseModel):
    slots: tuple[str, ...]
    view: dict
    epoch: int              # the annotation: the staleness is a NUMBER
    at: float


class BoardClient:
    """The client: writes (via the ladder), reads (fresh on demand), the
    cache (per-turn, causally bounded)."""

    def __init__(self, send):          # send: the 07-03 retry ladder's send
        self._send = send
        self._cache: Projection | None = None

    async def assert_(self, entry: dict) -> int:
        response = await self._send({"kind": "assert", "entry": entry})
        if not response.ok and "duplicate" not in response.reason:
            raise RuntimeError(response.reason)
        return response.epoch          # the causality token

    async def read(self, slots: tuple[str, ...], budget: int) -> Projection:
        response = await self._send({"kind": "read", "slots": list(slots),
                                     "max_tokens": budget})
        self._cache = Projection(slots=slots, view=response.view,
                                 epoch=response.epoch, at=0.0)
        return self._cache

    def staleness(self, current_epoch: int) -> int:
        """The staleness arithmetic: how many writes this cache missed."""
        return (current_epoch - self._cache.epoch) if self._cache else 0

    async def repair_if_stale(self, current_epoch: int, slots, budget) -> Projection:
        """The priced choice, policy-driven: hot slots re-read; cold proceed."""
        if self.staleness(current_epoch) > 0:
            return await self.read(slots, budget)   # the repair: fresh
        return self._cache
```

*(The lab builds the server on the transport, scripts the concurrent supersession, the partition, and the reconstruction — the fold asserted byte-identical across the restart: `labs/season-07/lab-07-05-distributed-state.ipynb`.)*

## 10. Practical Engineering Scenarios

1. **The two-writer race, resolved visibly.** The metrics sweep (process A) and the log reader (process B) supersede the same stale saturation entry within milliseconds. The epochs serialize the arrivals (12, 13); both entries land; both writers' next reads show *two* currents with their evidence — and the conflict detector (unchanged 06-08 code, reading the epoch-annotated view) routes it to the arbitration. The postmortem reads: the conflict was never hidden, the resolution is in the lineage (`e9 supersedes both, cites both`), and the epoch numbers tell the arrival order the clocks could not.
2. **The agent planning on stale state.** The remediation agent's projection is from epoch 7; the board is at 12 (five writes: the sweep's entries). Its plan names host-7's saturation — a fact *unaffected* by the five writes (they touched other slots). The staleness is 5, the *decision* is: proceed (the plan's slots are cold to the missed writes — the annotation priced into the choice). The design's honesty: the staleness is a number the caller sees, not a staleness the system hides — and the eval's distribution shows the healthy shape (most reads fresh or trivially stale; the stale-but-relevant cases rare and *visible*).
3. **The partition, degraded not diverged.** The scripted pause hits mid-incident: the remediation agent's `remediation_status` assert fails loudly (the ladder's deadline), the agent's rung re-enters the delegation, the incident slows by the partition's length — and the heal is the epoch ping (N+5), the repair read, the continuation. The audit shows the degradation honestly; the lineage shows *one* board. The alternative (the local-copy fallback) is the split-brain scenario the lab refuses to build — *because the design structurally cannot*.
4. **The board server's death, mid-incident.** 07-04's machinery on the board itself: the crash (the scripted death), the supervisor's restart, the reconstruction (the chain replay: the entries rebuilt, the epoch set to the chain's length — 47), the clients' re-established subscriptions, the incident continues. The assertion that matters: the fold before and after the restart is byte-identical, and the epoch *advanced* — the restart was a repair, not a reset. The chain-is-the-board economy pays its dividend.

## 11. Common Mistakes

- **The distributed lock retrofit.** "Now that it's cross-process, we need a lock service" — the design error that re-imports the failure the architecture refuses: a lock across processes is a *second* coordination protocol (its own failures, its own split-brain: the lock service itself). The board server's single-threaded handling *is* the serialization; the epochs are the observability. The lock that "went away" is the process boundary, honestly used.
- **The local-copy fallback.** The "availability" feature that is the split-brain: the client that "keeps working" during the partition works *on its own beliefs*, and the heal becomes a merge of authorities. The design's rule is absolute: no local boards — the projection is a *marked cache*, and the partition's failures are loud, deliberately.
- **Timestamp tiebreaks.** "The later supersession wins by its timestamp" — the clocks are not shared (07-01), and the tiebreak by clock is the tiebreak that disagrees across processes. The lineage's answer: *no silent winner* — the conflict is visible (both currents) and resolved by the consensus layer's own event, in the lineage, with the evidence.
- **The un-annotated read.** The read without its epoch: the caller cannot price the staleness, the cache cannot repair, and the freshness guarantee is a hope. The epoch annotation is the read's *contract* — the number that makes "proceed or re-read" a decision instead of a guess.
- **The board as a "database".** The framing that imports the wrong questions (transactions? isolation levels? indexes?) — the board is a Season 06 component with a wire: the lineage, the evidence, the fold are its semantics, and the epoch is its clock. The questions it answers are the audit's questions, not the DBA's.

## 12. Security Implications

1. **The single authority is the security story.** The split-brain refusal is not only a correctness property: two divergent boards are two *pasts*, and an adversary who can create the second (the forged local copy, the "shadow board" served during the partition) creates a past in which the fleet was told something it was not. The structural rule (no local boards) is the integrity control; the partition's loud failures are its enforcement.
2. **The writer's identity is resolved at the server** — the same rule as 06-03's dispatcher, now across the wire: the connection's authenticated process identity (07-07's tokens) is the writer of record; the payload's claim is data. The forged-writer attack (a message claiming `asserted_by: "remediation"` from the diagnostics process) dies at the server's resolution, and the attempt is audited under the *true* identity.
3. **The epoch ping is a reconnaissance surface.** The freshness question, answered cheaply, tells a probing adversary the system's write rate (the epoch's growth). The rate limit (per-connection, 07-02's floor) bounds the probing, and the *audit's* pattern metric (epoch-ping rates per connection) is the detection — the heartbeat's observability cut both ways, by design.
4. **The reconstruction must verify, not trust.** The restart's replay is the chain's own records — and the chain's `verify()` (the hash links) runs *before* the fold is served: a corrupted chain (the 07-09 attack) fails the verification, and the board server refuses to start on a broken past. The durability and the integrity are the same property: the board cannot reconstruct a history it cannot verify.

## 13. Performance Considerations

- **The server's throughput is one loop's**: the handlers are microseconds (a fold over hundreds of entries); the *round-trip* is the cost center (the message, the ladder, the serialization) — the lab measures the read latency (fresh: ~1ms loopback) and the write's ACK path (the ladder's retry tail on the lossy fixture). The numbers are the deployment facts the season's project README carries.
- **The projection cache's hit rate is the budget's friend**: the per-turn cache converts N same-slot reads into 1 read + N cache hits (the staleness bounded by the turn's causality) — the lab's table: the cache's savings vs. the staleness's risks, priced in tokens.
- **The supersession conflicts are the parallelism's noise**: two writers on one slot is the *cost of genuine concurrency* (the wall-clock wins 07-01 named), and a few conflicts per incident are healthy; the *arbitration's* cost (one more board event) is the resolution's price. The conflict rate is a coordination-design metric: slots that conflict chronically are slots whose vocabulary is too coarse (06-04's slot-sprawl lesson, measured).
- **The reconstruction's cost is the chain's length**: the restart's replay is O(records) — microseconds per record, and the *honest note*: at the academy's scale (hundreds of entries) it is instant; at the production scale, the reconstruction becomes an infrastructure chapter (the snapshot + the tail — the same trade every log-structured system makes, named as Season 08's inheritance, not solved here).

## 14. Engineering Trade-offs

| Decision | Left | Right |
|---|---|---|
| The serialization | the board server's loop (the process is the lock) | a distributed lock service (a second protocol to fail) |
| The partition's client behavior | loud failures, degradation | the local-copy fallback (the split-brain) |
| Conflicts | visible, resolved by the consensus layer | silent tiebreaks (timestamp roulette) |
| The projection | the marked per-turn cache | always-fresh reads (correct, unpayable) or unbounded caches (stale, invisible) |
| The reconstruction | replay + verify (integrity with the durability) | snapshot-only (fast, unverifiable past) |

## 15. Official References

- **Season 06 lesson 06-04** (repo): the board's design — slots, lineage, the fold, the projections — carried across whole.
- **Season 07 lessons 07-02, 07-03, 07-04** (repo): the transports, the delivery semantics (the board's messages), the supervision (the board server's own lifecycle).
- **Lamport 1978 (canonical)**: happened-before — the causal freshness guarantee's lineage.
- **Kleppmann, *DDIA* (canonical, secondary)**: the distributed-state chapters' vocabulary (epochs, single-writer, log-structured reconstruction) — the reference book, never the authority.

## 16. Practical Exercises

The full set is in `exercises/exercise-07-05.md`: build the board server on the transport and prove the natural idempotence; script the concurrent supersession and the visible conflict (the arbitration in the lineage); run the partition and assert the loud failures + the boring heal; kill and reconstruct the server (the fold byte-identical, the epoch advanced); and the staleness-pricing exercise (the projection's repair policy tuned against the measured distribution).

## 17. Knowledge Review

1. What did the in-process lock *actually* provide, and what replaces it? Why is "the process is the lock" honest rather than glib?
2. The epoch protocol's four rules — and the causal-freshness guarantee's precise statement.
3. The concurrent-supersession tiebreak: why no silent winner, and where the resolution lives?
4. The projection cache's three repair paths — and why is its lifetime the reasoning turn?
5. The split-brain defense's structural rule — and what the heal looks like (the boring answer).
6. The chain-is-the-board economy: the reconstruction, the verification, and why the epoch never resets.
7. The writer's identity rule across the wire: the attack it kills, where the resolution happens.

## 18. Chapter Examination

Section A (5 points each):

1. A reviewer asks for "strict consistency on the board." Answer in this chapter's terms: what the causal-freshness guarantee gives, what the epochs make visible, and what "strict" would cost.
2. The partition healed and both processes "kept working." Diagnose what was built, and name the structural rule it violated.

Section B (15 points):

3. Design the saturation slot's write path across the boundary: the message class, the delivery semantics, the natural idempotence, the epoch's roles (the response, the read's annotation, the staleness arithmetic) — then walk the concurrent-supersession race and state exactly what each writer sees, in order, with the epoch numbers.

*(The full quiz for this chapter is `assessments/season-07/quizzes/quiz-07-05.md`; the key is in `answer-keys/`.)*
