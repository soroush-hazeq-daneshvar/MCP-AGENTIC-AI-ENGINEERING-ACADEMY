# Chapter 06-04 — Shared State and the Blackboard

```yaml
chapter_code: "06-04"
title: "Shared State and the Blackboard"
season: "Season 06 — Advanced Agent Architectures"
estimated_time: "4–5 hours"
prerequisites:
  - "Season 06 lessons 06-01..06-03 (the topologies; the supervisor; the message channel — this chapter is the alternative coordination substrate)"
  - "Season 05 lesson 05-09 (the context budget — the board inherits its mathematics)"
  - "Season 04 lesson 04-08 (the audit chain — the board is its most demanding writer)"
  - "Season 05 lesson 05-02 (the ObservationShaper — every board entry is a shaped, marked fact)"
runtime: "Python 3.12, asyncio, pydantic v2, pytest; no agent frameworks"
exercise_file: "exercises/exercise-06-04.md"
quiz_file: "assessments/season-06/quizzes/quiz-06-04.md"
doc_verification_date: "2026-12-27"
```

## 1. Chapter Introduction

Chapter 03 ended with the fork: *messages for coordination, the board for facts.* Messages are point-to-point — precise, auditable, and expensive per fact. But some work is not point-to-point at all. An incident investigation is a set of agents opportunistically contributing pieces of one evolving picture: the metrics sweep posts saturation numbers, the log reader posts the OOM evidence, the topology checker posts the dependency chain, and nobody needs to *address* anybody — they need a **place** where the picture lives. The architecture for that shape is the **blackboard**: a shared, structured workspace that agents read from and write to, with a control policy deciding who works next. It is the oldest architecture in this season — Hearsay-II's speech-recognition blackboard (Erman, Hayes-Roth, Lesser & Reddy, 1980) is the canonical statement, and the pattern has returned for LLM systems (arXiv 2507.01701; arXiv 2510.01285) precisely because the LLM failure it solves is the season's recurring one: context does not fit, and coordination by conversation does not scale.

The blackboard is also the most dangerous architecture in the season if built naively. Shared mutable state is where systems quietly lose their story: two agents "confirm" the same fact differently, an entry is overwritten without trace, an agent reads a half-updated picture and reasons from it, and the context each agent builds from the board grows without any budget governing it. The failure taxonomy's *inter-agent misalignment* category is, in its most common form, **disagreement about shared state**. So this chapter builds the blackboard as Season 04 would: a typed, versioned, append-only-mostly, audited workspace with an explicit scheduler — every property the naive version lacks, because the naive version is the failure mode.

The design runs: (1) **the schema is the contract** — the board is a pydantic-typed incident state, not a dict; entries are typed facts with provenance, confidence, and validity intervals; (2) **append-mostly, versioned, locked** — facts are asserted, superseded (never silently overwritten: supersession is a new entry that links the old), and the write protocol is atomic under a lock (asyncio's single-threaded discipline makes the in-process lock cheap — and chapter 11's process boundary will make us grateful the protocol never depended on sharing a heap); (3) **the scheduler is policy, not vibes** — a control component decides which agent works next, from the board's state (the classic blackboard's *control blackboard*, reborn); and (4) **the read is a projection** — no agent ever "sees the board": each reads a bounded, selected projection into its own context budget (05-09's manager, applied to the shared store — the board's reads are budget events like everything else).

By the end, the two coordination substrates of the season project exist side by side: the supervisor's delegation for *work*, and the blackboard for *facts* — the design that keeps both honest.

## 2. Learning Objectives

After completing this chapter you can:

1. State the blackboard's fit conditions (opportunistic, many-writer, one evolving picture) versus the supervisor's (goal decomposition, directed work), and diagnose which a task wants.
2. Design the board's schema as the system's shared type: typed entries with provenance, confidence, and validity intervals — and explain why a dict-shaped board is unauditable and unsafe.
3. Implement the append-mostly write protocol: assert, supersede (linked, never overwritten), retract (with reason), under a lock — and prove the sequence invariants (no lost updates, no torn reads) with a stress test.
4. Build the scheduler as explicit policy: a priority function over (entry, agent, state) that decides who works next — auditable, deterministic in tests, and swappable (the demo's weakness is the policy's, not the architecture's).
5. Bound every read: projections that select and shape entries into the reading agent's budget; the board's growth curve managed as a first-class metric.
6. Wire the board into the audit chain: every write (assert/supersede/retract) and every scheduler decision lands in the 04-08 chain — the "who concluded what, when, on what evidence" query answered from two records.
7. Diagnose the board's failure modes: the unmanaged read (context creep), the conflicting-assertion deadlock, the scheduler livelock, and the unowned entry (a fact nobody can retract).

## 3. Prerequisites

- **Season 06 lessons 06-01–06-03** — the topology choice, the supervisor, and the message channel; this chapter is the fourth substrate and constantly contrasts with all three.
- **Season 05 lesson 05-09** — the context budget: the board's reads are budget events; the board's growth is the system's context growth.
- **Season 05 lesson 05-02** — the ObservationShaper: entries are shaped facts (bounded, attributed, provenance-marked) before they enter the board.
- **Season 04 lessons 04-08** — the audit chain and resource governance: the board is the season's most demanding writer and the lock discipline's precedent.
- **Environment**: Python 3.12, `asyncio`, `pydantic` v2, `pytest`.

## 4. Theory: Detailed Explanation

### 4.1 When the board beats the messages

The supervisor pattern coordinates *work*: a decomposable goal, directed sub-goals, an aggregation. The blackboard coordinates *facts*: an evolving picture to which many writers contribute opportunistically. The fit test:

- **Choose the supervisor** when the goal decomposes into a tree of responsibilities, the specialists are distinguishable by role, and the result is an aggregation. (The incident's *work* — sweep, isolate, remediate, report — is this.)
- **Choose the blackboard** when the work is *opportunistic*: any agent may contribute the next useful fact; the pieces interleave; nobody could author the dependency graph in advance (the incident's *facts* — which host saturates first, what the log shows, what the dependency chain is, are discovered, not delegated).
- **Run both, with a seam** — and this is the production shape: the supervisor delegates the work; the board holds the facts; the specialists' INFORMs (06-03) *are* board asserts. The messages carry obligations; the board carries truth. The chapter builds the board; the project (chapter 11) joins them.

Why not messages alone for facts? Three costs: fan-out (every fact that might matter to two agents must be addressed to both — subscription lists grow into routing tables), redundancy (the same fact retold in N envelopes is N provenance chains to keep consistent), and the cache problem (each agent's memory of "the state" drifts; 06-03's opacity discipline means each agent's picture is exactly as stale as its last message). The board centralizes: one fact, one entry, one chain, every reader current — *if* the board is engineered, which is the rest of the chapter.

### 4.2 The schema is the contract

The board is a typed model — `IncidentBoard` for the season's domain — whose entries are typed facts, never free strings:

```python
class BoardEntry(BaseModel):
    entry_id: str            # the audit's join key
    slot: str                # the schema's field this entry fills ("saturation", "oom_evidence", ...)
    claim: str               # one sentence, the fact itself
    evidence: tuple[str, ...]  # the provenance marks (04-05) — tool output digests
    confidence: float        # 0..1, the asserter's calibrated claim
    asserted_by: str         # the WRITER's resolved identity (dispatcher rule, 06-03)
    at: float                # monotonic timestamp
    supersedes: str | None    # the entry this replaces (the lineage link)
    retracted: bool = False  # never delete: retract marks
    retract_reason: str = ""
```

Three schema decisions carry the weight. First, **entries fill slots** — the board's type declares the *kinds* of facts the incident picture can hold (a fixed vocabulary: `saturation`, `oom_evidence`, `dependency`, `blast_radius`, `remediation_status`...). The slot list is the domain model, and it is short by design: schemas that accept everything audit nothing. Second, **evidence is mandatory** — an entry without marks is the laundering shape again, rejected at the API (the board's `assert_` is the 06-03 dispatcher in miniature: validate, resolve identity, chain). Third, **supersession, not mutation** — the picture evolves by *new entries that link their predecessors*, so the board's history is its lineage graph: any current fact can be walked back to the tool output that first supported it. `retracted` is the same discipline for wrong facts: the retraction is an event, the entry stays, the audit can answer "what did we believe at 14:02 and why".

### 4.3 The write protocol: locked, atomic, sequenced

The board is shared mutable state, and the chapter treats it with the respect that phrase deserves:

1. **One lock, short sections.** `assert_`, `supersede`, `retract` hold the board's lock for the length of the entry append and chain update — never across a model call, never across a tool call. (In-process asyncio makes this nearly free: no preemption inside a section; the lock defends against `await` points, and the discipline of *no awaits inside sections* is the real invariant. The exercise proves it with a stress test that would tear the state under a looser discipline.)
2. **Append-only storage.** The entries list only grows; "current state" is a *derived view* (the un-retracted, un-superseded entries per slot). The derivation is pure code — `current()` is a fold, deterministic and testable.
3. **Conflicts are data, not exceptions.** Two agents assert different claims into the same slot: both entries stand, both carry evidence, and the slot's view carries *both* with their confidences — the conflict is visible to every reader and to chapter 08's arbitration, which will resolve it as another board event (an arbitration entry superseding both, with its own evidence). The board never silently picks a winner; **that is what the consensus chapter is for.**
4. **Ownership is by slot policy, not vibes.** Some slots are open (anyone may assert); some are owned (only the remediation agent may fill `remediation_status` — it holds the write authority the gate granted). The slot policy is the board's access-control list, and the battery (chapter 10) attacks it: an agent asserting into a slot it does not own is refused loudly.

### 4.4 The scheduler: control as a component

The classic blackboard's deepest insight is that *who works next* is itself a decision with state, policy, and an audit trail — the **control component**. In-process, the scheduler is a pure function over the board plus the roster:

```python
def next_agent(board, roster, policy) -> str | None:
    """Pick the next worker from the board's state. Deterministic given
    (state, policy): the tests assert exact orderings."""
```

The policy ranks (agent, trigger) pairs: a new `saturation` entry with high disk numbers triggers the log reader before the reporter; an unowned slot that a specialist's card says it can fill outranks a redundant re-check. Three properties make it engineering rather than a roulette:

- **Deterministic given state** — same board, same policy, same choice: the tests script exact orderings, and the eval (chapter 09) grades whole schedules.
- **Audited** — every scheduling decision appends to the chain ("chose log-reader: trigger=saturation@disk96, priority=3"): the "who decided?" question extends to the invisible hand.
- **Terminating** — the policy includes a quiescence condition: when no entry triggers any capable agent, the system stops. Without it, the board's demo classic is the livelock: agents re-reading and re-asserting forever. Quiescence detection is a *fold over the triggers*, and it is the difference between a system that finishes and a space heater.

### 4.5 Reads are projections: the budget discipline, applied to the shared store

No agent reads "the board". Each reads a **projection**: a slot-and-entry selection, shaped and bounded into its context budget. The projection API is the 05-09 manager turned outward:

```python
def read(self, *, slots: tuple[str, ...], max_tokens: int) -> str:
    """A bounded, shaped slice: current entries in `slots`, newest-first,
    truncated to the budget — the reading agent's view of the picture."""
```

The design force: the board grows monotonically (append-only), so *reads* must shrink what the board says into what the reader can hold. Newest-first within a slot (recency bias — the working-set heuristic from 05-09's strategies), the current view only (history is the audit's business, not the reasoner's), and marks kept intact (the reader must be able to weight a claim by its provenance). The context budget each agent pays for a board read is *metered like any other observation* — the board cannot become the unpriced context hole that the naive shared-dict version is.

### 4.6 The audit story: two records, one truth

The board + the chain reconstruct any incident perfectly: the chain holds *events* (asserted, superseded, retracted, scheduled) with digests; the board holds *state* (the derived current view). Any forensic question decomposes: "what did we believe at T?" — the board's view at T (replay the entries); "who asserted it and on what evidence?" — the entry's `asserted_by` and `evidence`; "why did the log reader act at 14:03?" — the scheduler's chain record. The naive shared-dict answers *none* of these. This is the chapter's whole argument in one sentence: **the board is not a data structure; it is an evidence chain with a current-view cache on top.**

## 5. Fundamental Concepts

- **Blackboard** — the shared, typed, versioned workspace: opportunistic many-writer coordination around one evolving picture.
- **Slot** — the schema's fact-kind vocabulary; the domain model, kept short.
- **BoardEntry** — claim + evidence + confidence + identity + lineage (`supersedes`) + retract state.
- **Supersession** — evolution by linked replacement; the lineage graph walks any fact to its origin.
- **Derived current view** — pure fold over the entries; the board's "state" is a cache of its history.
- **Scheduler / control component** — deterministic, audited, terminating policy over (board, roster): who works next, and when to stop (quiescence).
- **Projection** — the bounded, shaped read into a reader's budget; recency-biased, marks intact.
- **Slot ownership policy** — the board's ACL: open slots vs owned slots, aligned with the delegation authority and token scopes.

## 6. Technical Architecture

```
            ┌────────────────────────────────────────────────────┐
            │                  THE BOARD (typed)                 │
            │  entries[] (append-only)  ·  slot schema · policy  │
            │  lock (no awaits inside sections)                  │
            │  current() = fold(entries)      read() = projection │
            └───────▲─────────────────────────┬──────────────────┘
                    │ writes (assert/supersede/      │ reads (bounded projections)
                    │  retract: locked, audited)     ▼
   ┌────────────────┴─────────┐   ┌────────────────────┐   ┌────────────────────┐
   │  diagnostics agent       │   │ remediation agent  │   │  reporting agent  │
   │  (asserts: saturation,   │   │ (asserts owned:   │   │ (asserts:         │
   │   oom_evidence, ...)     │   │  remediation_      │   │  postmortem_draft) │
   └──────────────────────────┘   │  status)           │   └───────────────────┘
                                   └────────▲───────────┘
                                            │
        ┌───────────────────────────────────┴─────────────────────┐
        │              THE SCHEDULER (control component)          │
        │  policy(board, roster) -> next agent | quiescent         │
        │  every decision audited · terminating by fold           │
        └─────────────────────────────────────────────────────────┘
                                            │
        ┌───────────────────────────────────▼─────────────────────┐
        │   THE AUDIT CHAIN (04-08): board events + scheduling    │
        └─────────────────────────────────────────────────────────┘
```

## 7. Internal Execution Details

- **The write path is synchronous-fast.** `assert_` is a lock, a validate, an append, a chain record — microseconds; the *agents* around it are the slow parts, which is why holding the lock across anything slow is a category error the stress test demonstrates.
- **The scheduler runs between agent runs, not inside them.** The run loop: schedule → the chosen agent runs (its own Season 05 loop, tools, gates) → its INFORMs land as asserts → re-schedule. One writer at a time per iteration keeps the interleaving legible and the tests deterministic.
- **Projections are computed at read time, never cached by the board.** A reader's view is a function of (board, slots, budget) at the moment of the call; staleness is bounded by the scheduler's serialization (a reader sees all writes up to its read, none after — the read is inside the same event loop turn).
- **Quiescence is checked as a fold**: `if not any(trigger(entry) for capable agent): stop`. The eval's `schedule_length` metric is the fold's count — the healthy incident resolves in a handful of scheduling rounds, and a growing count is the livelock alarm.

## 8. Diagrams

### 8.1 The lineage graph (supersession, never overwrite)

```
 e1: saturation host-7 disk 96%      (diagnostics, tool:host_metrics)
      │
      ├─ superseded by e3: saturation host-7 disk 96.4% (measured again,
      │   higher precision; e3.supersedes=e1, evidence=digest@2)
      │        └─ (current view: e3)
      │
 e2: saturation host-8 disk 91%      (diagnostics, evidence=digest@3)
      │  CONFLICTS with e3 on "which host is the story" — both stand;
      │  the slot's view carries both; chapter 08's arbitration entry
      │  (e5, evidence=both digests) supersedes both with the verdict
      │
 e4: oom_evidence "kernel: OOM killed 2211"  (log reader, tool:parse_log_file)
```

### 8.2 One scheduling round

```
 board: e3 (saturation, disk 96.4, conf .9) · e4 (oom_evidence, conf .95)
 roster: log-reader(fills: oom_evidence, dependency) · reporter(fills: postmortem)
 policy: {saturation@disk>90 → log-reader (priority 3),
          oom_evidence present → reporter (priority 2),
          no triggering entries → QUIESCENT}
                        │
                        ▼
 scheduler: log-reader (saturation trigger, prio 3) — audited
                        │ log-reader runs: parses the log, asserts e4
                        ▼
 scheduler: reporter (oom_evidence trigger, prio 2) — audited
                        │ reporter drafts, asserts the postmortem draft
                        ▼
 scheduler: no trigger fires → QUIESCENT → the run ends with the board
```

## 9. Code Examples

### 9.1 The board (schema + write protocol + projection)

```python
"""blackboard.py — the typed, versioned, audited shared workspace."""
from __future__ import annotations

import asyncio
import hashlib
import json
import time
from typing import Any

from pydantic import BaseModel, Field, model_validator


class BoardEntry(BaseModel):
    entry_id: str
    slot: str
    claim: str = Field(max_length=300)
    evidence: tuple[str, ...] = Field(min_length=1,
        description="Provenance marks (04-05). No unevidenced entry — ever.")
    confidence: float = Field(ge=0.0, le=1.0)
    asserted_by: str
    at: float = Field(default_factory=time.monotonic)
    supersedes: str | None = None
    retracted: bool = False
    retract_reason: str = ""


class BoardWriteRefused(RuntimeError):
    """The loud path: ownership or schema violations never land silently."""


def _digest(value: Any) -> str:
    canonical = json.dumps(value, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(canonical.encode()).hexdigest()[:16]


class Blackboard:
    def __init__(self, slots: dict[str, tuple[str, ...]], audit):
        # slots: name -> owners (empty tuple = open to all roster members)
        self._slots = dict(slots)
        self._entries: list[BoardEntry] = []
        self._lock = asyncio.Lock()      # sections hold it WITHOUT awaits
        self._audit = audit

    async def assert_(self, writer: str, entry: BoardEntry) -> None:
        if entry.slot not in self._slots:
            raise BoardWriteRefused(f"unknown slot {entry.slot!r} — the schema "
                                    "is the contract; free-form facts audit nothing")
        owners = self._slots[entry.slot]
        if owners and writer not in owners:
            raise BoardWriteRefused(f"slot {entry.slot!r} is owned by {owners}; "
                                     f"{writer!r} may not assert into it")
        async with self._lock:
            if entry.supersedes is not None:
                target = next((e for e in self._entries
                               if e.entry_id == entry.supersedes), None)
                if target is None or target.slot != entry.slot:
                    raise BoardWriteRefused("supersede requires a same-slot predecessor")
            self._entries.append(entry)
            self._audit.append(tool=f"board/assert:{entry.slot}",
                               decision="executed",
                               args_digest=_digest({"claim": entry.claim,
                                                   "by": writer,
                                                   "evidence": entry.evidence}))

    def current(self) -> dict[str, list[BoardEntry]]:
        """The derived view: pure fold — un-retracted, un-superseded, per slot."""
        superseded = {e.supersedes for e in self._entries if e.supersedes}
        view: dict[str, list[BoardEntry]] = {}
        for e in self._entries:
            if e.retracted or e.entry_id in superseded:
                continue
            view.setdefault(e.slot, []).append(e)
        return view

    def read(self, *, slots: tuple[str, ...], max_tokens: int) -> str:
        """The projection: a bounded, newest-first, marked slice — the
        reading agent's view. The budget is the reader's, not the board's."""
        pieces: list[str] = []
        used = 0
        for slot in slots:
            entries = sorted(self.current().get(slot, []), key=lambda e: -e.at)
            for e in entries:
                line = (f"[{slot}] {e.claim} "
                        f"(by {e.asserted_by}, conf {e.confidence:.2f}, "
                        f"evidence: {'; '.join(e.evidence)})")
                if used + len(line) // 4 > max_tokens:
                    pieces.append(f"[{slot}] … projection truncated at budget")
                    return "\n".join(pieces)
                pieces.append(line)
                used += len(line) // 4
        return "\n".join(pieces)
```

### 9.2 The scheduler (deterministic, audited, terminating)

```python
"""scheduler.py — the control component. Policy as data; quiescence as a fold."""
from __future__ import annotations


class Trigger(BaseModel):
    slot: str
    predicate: str            # named predicate, resolved from the policy table
    agent: str
    priority: int = Field(ge=1, le=5)


class Scheduler:
    def __init__(self, board, roster: tuple[str, ...], policy: tuple[Trigger, ...],
                 audit, *, per_agent_work_cap: int = 3):
        self._board = board
        self._roster = roster
        self._policy = policy
        self._audit = audit
        self._runs: dict[str, int] = {name: 0 for name in roster}
        self._cap = per_agent_work_cap

    def next(self) -> tuple[str, str] | None:
        """(agent, why) or None (quiescent). Deterministic given (board, policy)."""
        view = self._board.current()
        best: tuple[int, str, str] | None = None
        for trigger in self._policy:
            if self._runs[trigger.agent] >= self._cap:
                continue                        # the livelock guard
            for entry in view.get(trigger.slot, []):
                if _predicates[trigger.predicate](entry):
                    rank = (-trigger.priority, entry.at)
                    if best is None or rank > (-best[0], 0):
                        best = (trigger.priority, trigger.agent,
                                f"{trigger.predicate} on {trigger.slot}")
                    break
        if best is None:
            return None                          # quiescent — the fold said stop
        priority, agent, why = best
        self._runs[agent] += 1
        self._audit.append(tool="board/schedule", decision="executed",
                           args_digest=_digest({"agent": agent, "why": why,
                                                "priority": priority}))
        return agent, why
```

*(The lab builds the full incident round — three specialists, the owned-slot policy, the projection budgets — and asserts an exact schedule plus the lineage graph: `labs/season-06/lab-06-04-shared-state-and-the-blackboard.ipynb`.)*

## 10. Practical Engineering Scenarios

1. **The parallel sweep.** Two read agents hold complementary tools (metrics, logs). A supervisor would serialize their work into delegations; the board lets both run, each asserting as it learns, the scheduler interleaving by trigger. The board wins on wall-clock: the two sweeps genuinely overlap, and the shared picture updates mid-flight (the log reader sees the saturation entry and narrows its parse — opportunism, the architecture's signature).
2. **The owned remediation slot.** The remediation agent asserts `remediation_status: restarted` — the slot is owned by it alone. The diagnostics agent (steered, chapter 10's battery) tries to assert `remediation_status: restarted` to close the incident early: `BoardWriteRefused`, audited. The board's ACL is the write-gate doctrine (04-08) applied to shared state: authority is *structural*, not polite.
3. **The evolving measurement.** Disk at 96%, measured again at 96.4% with a better query: the supersession links the entries; the projection shows the newer; the lineage shows both; the postmortem cites the newest *with its history visible* — "the measurement was refined" is an auditable fact, not a mystery.
4. **The conflicting assertion.** Two agents' evidence disagrees on the failing host. The naive board (a dict) would have one value win by write order — silent, arbitrary, unauditable. The typed board holds both; the reporter's projection shows the conflict; the scheduler triggers the arbitration policy (chapter 08) as a *board event*. The conflict went from a data race to a workflow step.

## 11. Common Mistakes

- **The shared dict.** `state["disk"] = 96` — no schema, no evidence, no lineage, no lock, no audit. Every failure in this chapter is a property this line lacks. The exercise's debugger task hands you a system built on one and asks the four forensic questions; the dict answers none.
- **Overwriting instead of superseding.** "The number changed, update the field." The history dies; the postmortem cannot answer "what did we believe when we restarted it?"; the audit has a gap. Supersession costs one link field and buys the whole lineage.
- **Unbounded reads.** The agent that reads "the board" (all entries, all slots, ever). The context fills with stale entries and retracted claims; the budget breaches in the name of completeness. The projection API exists because *completeness is the audit's job, not the reasoner's*.
- **The vibes scheduler.** "The agents decide when to contribute" — no policy, no quiescence, no termination. The system runs until the budget dies or the operator does. The scheduler-as-component exists because *who works next* is too important to be nobody's decision — and its audit records are the only answer to "why did the log reader run twice?"
- **Slot sprawl.** The schema grows a slot per fact ("host_7_disk", "host_8_disk"...). The slots are a *vocabulary*, not a table: `saturation` with the host in the claim keeps the projections composable and the policy table finite.

## 12. Security Implications

1. **The board is the system's most valuable injection target.** One steered agent asserting poisoned facts into open slots poisons every reader's picture at once — the fan-out 04-05 only dreamed of. The defense stack: evidence mandatory (unmarked claims rejected structurally), identity resolved (the `asserted_by` is the writer's resolved identity), confidence visible (readers weight claims), and chapter 08's arbitration for disputes. The battery drives the full attack and asserts the controls.
2. **Owned slots are the write gate, restated.** The remediation-status example: authority over shared state follows the same doctrine as authority over the fleet — the slot policy and the token scopes must agree, and the battery asserts their alignment (a token without slot ownership cannot launder its write through the board).
3. **Retraction is a denial-of-service vector.** An agent that retracts others' entries (or floods the board with retracted noise) degrades the picture. The retract API requires ownership of the entry *or* the slot, and the retraction is itself audited — the flood is visible in the chain's rate, and 04-08's rate limiting applies to board writes like any other resource.
4. **Projections leak.** The slot list a reader requests is an information-flow fact: the reporting agent's projection includes incident facts but excludes raw log payloads. The projection API is the taint boundary's enforcement point, and chapter 10's exfiltration test drives a "give me everything" projection into the budget wall.

## 13. Performance Considerations

- **The board is O(1) amortized per write and O(view) per read** — the expensive parts are the agents around it. The lock discipline keeps writes contention-free in practice (short sections, no awaits inside).
- **The schedule count is the health metric.** A resolving incident is a handful of rounds (the eval's `schedule_length`); a growing count with no slot progress is the livelock signature. The `per_agent_work_cap` is the cheap guard that converts an infinite demo into a terminating system.
- **Projections are where the cost concentrates.** Every read is a context-budget event; the *aggregate* read volume is the system's dominant token sink after the model turns themselves. The slot vocabulary's smallness is a performance feature: fewer slots, composable projections, smaller reads.

## 14. Engineering Trade-offs

| Decision | Left | Right |
|---|---|---|
| Coordination substrate | messages (precise, point-to-point) | board (opportunistic, one picture) |
| Entry storage | append-only + supersession (auditable, heavier) | in-place mutation (cheap, history-less) |
| Scheduler | explicit policy (deterministic, auditable) | agent-initiated (flexible, unprovable) |
| Projections | tight slots + budgets (cheap, focused) | full-board reads (complete, unauditable, budget-dead) |
| Conflicts | hold both + arbitrate (visible, one more step) | last-write-wins (fast, arbitrary) |

## 15. Official References

- **Erman, Hayes-Roth, Lesser & Reddy, "The Hearsay-II Blackboard Model of Problem Solving" (1980)** — the canonical blackboard architecture (cited for the pattern's lineage; a classic reference, not fetched today).
- **Han et al., Exploring Advanced LLM Multi-Agent Systems Based on Blackboard Architecture** (arXiv 2507.01701, verified 2026-12-27): the pattern's LLM revival. https://arxiv.org/abs/2507.01701
- **Salemi et al., LLM-Based Multi-Agent Blackboard System for Information Discovery in Data Science** (arXiv 2510.01285, verified 2026-12-27): the information-discovery use case. https://arxiv.org/abs/2510.01285
- **Season 04 lesson 04-08** (repo): the audit chain, the write gate, the resource governance the board inherits.
- **Season 05 lessons 05-02, 05-09** (repo): shaping and budgeting — the board's entry contract and read contract.

## 16. Practical Engineering Scenarios → Exercises

The full set is in `exercises/exercise-06-04.md`: build the board + scheduler and assert an exact schedule; stress the lock discipline (torn-read hunt); script the conflicting-assertion → arbitration flow; and the debugger task — the shared-dict incident system and the four forensic questions it cannot answer.

## 17. Knowledge Review

1. The fit test: when does the blackboard beat the supervisor, and what does the production "both, with a seam" shape look like?
2. Why is supersession strictly better than mutation for the audit story? Walk the lineage of a refined measurement.
3. The scheduler's three engineering properties — and why "agents decide when to contribute" fails all three?
4. Why are board reads budget events, and what does the projection trade away to fit the budget?
5. The conflicting assertion: trace the two designs (dict vs typed board) and where each puts the conflict.
6. Which two board APIs are the security boundary, and what does the battery assert about them?
7. What is quiescence, why is it a fold, and what does a growing schedule count signal?

## 18. Chapter Examination

Section A (5 points each):

1. "The board is just a database." Refute in terms of this chapter's four properties (schema, lineage, scheduler, projection) and name the forensic question a database answers worse than the board.
2. A steered agent asserts a poisoned `saturation` entry with a plausible confidence. Trace every control the assertion meets, from API to reader.

Section B (15 points):

3. Design the board for the season project: the slot vocabulary, the ownership policy, the scheduler's trigger table, and the projection budgets for each of the three specialists — then walk one full incident round (entries → triggers → schedule → quiescence).

*(The full quiz for this chapter is `assessments/season-06/quizzes/quiz-06-04.md`; the key is in `answer-keys/`.)*
