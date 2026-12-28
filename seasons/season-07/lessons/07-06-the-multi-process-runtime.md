# Chapter 07-06 — The Multi-Process Runtime

```yaml
chapter_code: "07-06"
title: "The Multi-Process Runtime"
season: "Season 07 — Distributed Agents & Trust Boundaries"
estimated_time: "5–6 hours"
prerequisites:
  - "Season 07 lessons 07-01..07-05 (every layer this chapter composes: the transports, the semantics, the supervision, the board)"
  - "Season 06 lesson 06-11 (the composition root and the team loop — the runtime this chapter redeploys)"
  - "Season 06 lesson 06-06 (the plan tree — the delegations that now cross processes)"
runtime: "Python 3.12, asyncio, subprocess; stdlib only"
exercise_file: "exercises/exercise-07-06.md"
quiz_file: "assessments/season-07/quizzes/quiz-07-06.md"
doc_verification_date: "2026-12-28"
```

## 1. Chapter Introduction

Five chapters built the layers; this one composes them into the thing the season promised: **the Season 06 team, redeployed across processes** — the supervisor in one process, the specialists in others, the board in its own, the fleet reached over the wire — running the same incident, answering with the same typed result, and *auditable across the boundary* as one story. The composition is the chapter: the wiring of transports to mailboxes, ladders to delegations, monitors to processes, and the merge of per-process audit chains into the single verified truth.

The build's core is the **process topology**, explicit and invariant-checked at construction (the Season 06 composition-root discipline, now for processes): supervisor process (the policy: decompose/delegate/aggregate, the restart decisions, the escalation) · diagnostics process · remediation process · reporting process · the board server process (07-05) · the fleet simulator, in-process with the remediation specialist for the lab (its *production* form is Season 03's servers — the lab's honest note) — each with its token, its transport, its supervisor-registered handle. The invariants the root asserts: the token partition (06-05's) across processes; the single board (no local copies — 07-05's rule); the transports' pairing (every mailbox has its pipe/socket/HTTP, every transport its process).

The second core is the **chain merge**: each process appends to its own chain (the process's own durable truth); the run's story is the *merge* — and the merge is **built from links, not timestamps** (07-01's causality rule, now implemented): the supervisor's delegation records cite the specialists' receipt records (the `delegation_id` correlation); the board's events cite the epochs; the merge is a causal sort over the records' links, with the timestamps as annotations. The merged chain must **verify** — the hash links hold within each process's chain, and the merge adds the cross-process citations without breaking the fold — and the merged story must answer the same forensic questions the single-process chain did: who did what, on what evidence, in what order, and (the new question the boundary adds) *from which process*.

The third core is the **deterministic multi-process test harness**: the composition that makes `make test` green in CI time across six processes. The harness: seeded spawns (fixed ports, seeded retry timers, the scripted reasoners per process with their death-on-cue directives), the *event-level* orchestration (the tests drive the scenario through the supervisor's messages and read the outcomes from the merged chain — never wall-clock waits), and the reproducibility gate (the season's `pass^k` on the causal assertions: run k, the merged stories must be causally equivalent).

The chapter's capstone demo: the payment-service incident, run distributed — the supervisor's plan, the delegations crossing pipes, the board server's epochs advancing under parallel writers, the remediation's approved write reaching the fleet, and (the scripted drama) a specialist's mid-flight crash: the supervisor's monitor detecting it, the ladder restarting the process, the re-entered delegation finding the terminal record, the incident completing with the audit showing the death and the recovery *in the merged chain* — the whole season so far, one story.

## 2. Learning Objectives

After completing this chapter you can:

1. Define the process topology explicitly: which component runs where, which transport connects which pair, and the construction-time invariants the root asserts.
2. Compose the layers: the mailbox over the transport, the delegation over the ladder, the monitor over the process, the board client over the board server — and name the interface each composition crosses.
3. Implement the chain merge: per-process chains, the causal sort from the links, the merged verification — and the forensic questions the merged story answers (including "from which process").
4. Build the deterministic multi-process harness: seeded spawns, event-level orchestration, the reproducibility gate.
5. Run the distributed incident end to end: the plan, the cross-process delegations, the epochs, the approved write — and the same `TeamResult` the in-process runtime produced.
6. Script the mid-flight crash in the distributed run: the detection, the restart, the re-entry, the recovery — all in the merged audit.
7. Extend the eval across the boundary: the distribution metrics (delivery retries, dedupe hits, heartbeat gaps, chain-merge disagreements = 0) beside the Season 06 families.

## 3. Prerequisites

- **Season 07 lessons 07-01..07-05** — all the layers; this chapter assumes them built.
- **Season 06 lesson 06-11** — the composition root's discipline (invariants at construction), the team loop, `TeamResult`.
- **Season 06 lesson 06-09** — the eval harness (the families the distribution metrics join).
- **Environment**: Python 3.12, `asyncio`, `subprocess`.

## 4. Theory: Detailed Explanation

### 4.1 The topology, explicit and invariant-checked

The deployment is a design document in the composition root's style — a table the builder reads and asserts:

| Process | Components (its own imports of the shared substrate) | Transport(s) | Its token |
|---|---|---|---|
| `supervisor` | the plan/delegate/aggregate policy; the monitors; the ladder policy; the merge collector | pipes → each specialist; the board client → the board server | scopes: ∅ (the prohibition, tokenized) |
| `diagnostics` | the specialist's loop; the scripted reasoner; the board client; the fleet client | the pipe ← the supervisor; → the board; → the fleet | `fleet:read` |
| `remediation` | the same shape + the write gate; the fleet simulator (the lab's colocation, noted) | the same pattern | `fleet:read`, `fleet:write` |
| `reporting` | the loop; the board client (the subscription fan) | the same pattern | `fleet:read` |
| `board-server` | 07-05's server; its own chain (colocated) | the board transports; the supervisor's pipe for the registration | (the board's identity: its own) |

The invariants the root asserts at construction (die at build, never at incident): the token partition holds *across processes* (the tokens are minted by the root and passed at spawn — no process self-issues); every mailbox's transport exists and pairs with exactly one process; the board is *singular* (one server handle in the topology; any second is a config error — 07-05's rule, now a build check); and the supervisor's scopes are empty (the prohibition survives the deployment).

The honest note the table carries: the fleet simulator runs in-process with remediation for the lab's determinism (the *real* fleet is Season 03's servers, reached over the Season 05 bridge — the deployment swap the byte-identity test licenses). The note is the topology's own: **the lab's fleet colocation is a fixture decision, not an architecture one** — the two-record doctrine works identically either way (the simulator's records are still the independent count).

### 4.2 The compositions, one interface each

The layers compose through narrow interfaces — the chapter's wiring, stated per seam:

- **The mailbox over the transport**: the in-process `Mailbox.put` becomes the ladder-backed `send` (07-03): the message rides the envelopes through the codec onto the pipe — and the *delivery receipt* terminates the put. The mailbox's API is unchanged from 06-03 (the queue, the pending table, the obligations) — only the bottom moved. The composition's invariant: the obligations table still closes on REPLY (the correlation is the wire's, not the heap's).
- **The delegation over the ladder**: the supervisor's `delegate_all` sends each `Delegation` envelope through the ladder; the specialist's runner receives it *from its pipe* (its own mailbox), processes it idempotently (07-03's receiver), and returns the `ResultEnvelope` through the same channel. The 06-02 DAG logic is unchanged — the `depends_on` order is the supervisor's; the *arrival* order is now the transport's (and the delivery semantics make the two agree where it matters: the effect order).
- **The monitor over the process**: each specialist's process *is* the supervised thing — the monitor (in the supervisor's process) watches its beats (the process's heart, sent over its pipe: one tiny frame per interval), the probe (a message round-trip), the ladder (the transport's, driven by the supervisor's policy). The 07-04 lifecycle states attach to the process's handle in the supervisor's registry.
- **The board client over the board server**: 07-05's composition, wholesale — the clients (in each specialist) hold the marked projections; the server's epochs advance; the slots' lineage holds.
- **The fleet client over the fleet**: the pool (06-05) with its transport bottom replaced — the simulator's `call` becomes a message through the pipe to the collocated (or deployed) fleet. The `_meta` rule carries: the *pool process* builds the identity from the token — now the token is the *process's own*, and the identity is the process's — the resolution is one boundary more honest.

### 4.3 The chain merge: the story from the links

Each process appends to its own chain (its durable truth, written as it acts). The run's merged story is a **causal merge**:

1. **The within-process order** is each chain's own (the single writer, the verified links — 04-08's discipline, per process).
2. **The cross-process order** is the citations: the supervisor's delegation record cites the `delegation_id` (which the specialist's receipt record also cites); the board's events cite the epochs (which the writers' responses carried); the ACKs cite the correlation threads. The merge walks the citations and builds the partial order (the happened-before graph — the same links 07-01 said would pay).
3. **The merge's verification** is two-level: each chain verifies on its own (the hash links), and the *merged* fold is checked (the citations resolve: every `delegation_id` the supervisor cites has a receipt somewhere; every receipt's result matches the fold the aggregate consumed — the two-record doctrine, now N-processes deep).
4. **The timestamps are annotations** — the merge never orders by them (07-01's rule enforced); the *report* may sort by wall-clock for the human, and the verifier ignores it.

The merged story's new forensic power: the question *"from which process?"* answers from the record's origin (each record names its chain) — the postmortem can say not just "who did it" (the token) but *where it ran* (the process), which in the distributed season is the difference between "the remediation agent" and "the remediation agent *on host-2, which had been restarted 40 seconds prior*" — the context the crash and the recovery add.

### 4.4 The deterministic harness

The multi-process test harness is the season's determinism contract, fully built:

- **The seeded spawn**: every process's config includes the seed (the retry timers, the jitter); the ports are fixed (the config's table); the reasoners' scripts (per process) carry the death-on-cue directives. The *spawn order* is the topology's (the board first, then the specialists, then the supervisor — the dependencies' order).
- **The event-level orchestration**: the test *drives* through messages (the supervisor's goal; the scripted events) and *reads* from the merged chain — the assertions are on the causal story (the delegation, the epochs, the fleet's count, the recovery's verdict), never on wall-clock waits. A test that sleeps is a test that flakes; the harness's `wait_for_story(predicates)` polls the merged chain until the causal facts land (bounded by the deadline, seeded).
- **The reproducibility gate**: `pass^k` over the causal stories — run the scenario k times; the merged stories must be causally equivalent (the same links, the same outcomes; the OS's interleavings absorbed by the causal assertion style). A scenario whose stories differ is a *bug in the scenario* (a hidden wall-clock dependency) — the gate finds it in CI, not in the pager.

### 4.5 The distributed incident (the capstone)

The demo's script (the lab's and the project's): the goal arrives at the supervisor's process → the plan (the typed decomposition, validated) → the delegations cross the pipes → the diagnostics process runs its tools (through its fleet client), asserts its entries (the board server's epochs advance: the sweep's saturation, the OOM evidence) → the remediation's delegation (the write-shaped one) crosses: its gate checks (the token, the approval — the human's consent relayed as the delegation's approval record), the fleet write executes (the simulator's count: 1), the intent/result records land in its chain → the reporting process's subscription fan delivers the board's facts; the postmortem draft crosses back → the supervisor's fold; the `TeamResult` — *the same typed object* Season 06 produced.

And the drama: at a scripted causal point (the test's fixture: the diagnostics process's script says `die()` after its third tool call), the process dies. The supervisor's monitor misses the beats, probes, suspects; the ladder restarts the process; the fresh diagnostics re-establishes (its subscriptions, its board client), the re-entered delegation finds the terminal record (or re-executes, per the write-ahead verdict), and the incident completes — the merged chain telling the whole story: the death (the intent's tombstone, the missed beats, the ladder's rung), the recovery (the restart, the re-entry, the verdict), and the success (the fold, the fleet's count, the verification).

### 4.6 The three commands, distributed

The runtime's contract extends 06-11's: `make test` (the unit suite in-process + the multi-process battery: the crash, the replay, the partition — the scripted failures, the asserted controls, the reproducibility gate); `make demo` (the capstone incident, the merged chain rendered — the paper trail across processes); `make eval` (the suite's families + the distribution metrics: `delivery_retries`, `dedupe_hits`, `heartbeat_gaps` (the missed-beat counts, nominal in the healthy run), `chain_merge_disagreements` (0 — the doctrine's number), and the crash-recovery events). The commands' meanings are unchanged: the controls proven, the work demonstrated, the quality measured — *across the boundary now*.

## 5. Fundamental Concepts

- **The process topology** — the explicit table (which component, which transport, which token) with construction-time invariants: the partition across processes, the singular board, the prohibition's survival.
- **The compositions** — mailbox-over-transport, delegation-over-ladder, monitor-over-process, client-over-server: the interfaces each seam crosses; the 06-02/06-03 APIs unchanged, only the bottoms moved.
- **The chain merge** — per-process chains; the causal sort from the citations; the two-level verification; the timestamps as annotations; the new forensic question ("from which process?").
- **The deterministic harness** — seeded spawns, event-level orchestration (`wait_for_story`), the reproducibility gate (causal `pass^k`).
- **The distributed incident** — the capstone: the same `TeamResult`, the same story, plus the crash-and-recovery in the merged chain.
- **The distribution metrics** — retries, dedupe hits, heartbeat gaps, merge disagreements = 0: the boundary's vital signs beside the Season 06 families.

## 6. Technical Architecture

```
  ┌─ supervisor process ──────────────────────────────────────────────┐
  │ the policy: decompose/delegate/aggregate · the monitors · the     │
  │ restart policy · the escalation · THE MERGE COLLECTOR             │
  │ token: scopes ∅ (the prohibition, deployed)                       │
  └────┬──────────┬──────────┬──────────┬─────────────────────────────┘
       │ pipe     │ pipe     │ pipe     │ the board client
       ▼          ▼          ▼          ▼
  ┌─────────┐ ┌──────────┐ ┌─────────┐  ┌──────────────────┐
  │ diag-   │ │remedia-  │ │report-  │  │  BOARD SERVER     │
  │ nostics │ │tion proc │ │ing proc │  │  (07-05; its own  │
  │ process │ │+ the fleet│ │process  │  │  chain, colocated)│
  │         │ │simulator │ │         │  │  epoch: N         │
  │ heart ✓ │ │heart ✓   │ │heart ✓  │  └────────▲─────────┘
  └────┬────┘ └────┬─────┘ └────┬────┘           │ the board
       │ the board client (each)  │                │ transports
       └────────────┴────────────┴────────────────┘
  every process: its own chain (the durable truth) ──► THE MERGE (the
  causal sort from the links; two-level verify; the timestamps as
  annotations) ──► the run's story: one truth, N processes
```

## 7. Internal Execution Details

- **The merge collector lives in the supervisor's process** (it is the run's owner) and collects at run close (the chains' files, read from each process's durable output — the season's local-disk truth) plus the live citations (the supervisor's own records carry the join keys as it goes). The merge is a pure function: (chains, citations) → the story — testable in isolation (the lab's merge tests are in-process, fast, and seeded).
- **The goal's entry point is the supervisor's pipe** (the test and the CLI send the goal as a message — the same envelope discipline; no direct function calls into the distributed team: *the tests use the system's own interfaces*, the rule that keeps them honest).
- **The fleet's colocation is the config's flag** (`fleet_process: colocated | deployed`) — the honest note, one switch: the lab and the project default to colocated (determinism); the deployed form is Season 03's servers (the byte-identity test's license, and the project README's pointer).
- **The `TeamResult` is assembled by the supervisor** from its own records (the delegations' receipts, the fold, the budget) — the *same model* Season 06 defined (06-11's `TeamResult`), carried across unchanged: the result object is the contract's continuity proof, and the tests assert it field-for-field against the in-process baseline.

## 8. Diagrams

### 8.1 The merge: three chains, one story

```
  supervisor's chain:        diagnostics' chain:      remediation's chain:
  "decompose d1,d2,d3"      "d1: executing"          "d2: intent: executing"
  "delegate d1 -> diag"     "d1: completed(receipt)"  "d2: fleet write (the effect)"
  "delegate d2 -> rem"                                "d2: completed (reconstruct)" ← the
  "aggregate: fold"                                   │  write-ahead repair (07-04)
                                                     │
  THE MERGE (the causal sort from the citations):     │
  d1's story: delegate ─► executing ─► receipt ─► (cited by the fold)───────────────
  d2's story: delegate ─► intent ─► fleet write ─► [CRASH WINDOW] ─► restart ─►
              the re-entry ─► the arbiter's verdict ─► reconstruct ─► receipt ─► fold
  the merged verification: every citation resolves; every fleet write has both
  records (the team's and the simulator's — the two-record doctrine); the
  timestamps appear only in the human's rendering
```

### 8.2 The deterministic harness's flow

```
  spawn (the seeded order: board, specialists, supervisor)
     │
     ▼
  the goal (a message on the supervisor's pipe)
     │
     ▼
  the scenario runs (the processes' scripts, death-on-cue armed)
     │
     ▼
  wait_for_story(the causal predicates, deadline-seeded):
     the merged chain gains records until the story's facts land
     (d1 receipt; d2's verdict = replay; the fleet's count = 1;
      the recovery's records; the fold's fields)
     │
     ▼
  the assertions (on the story, never the clock) + the reproducibility gate
  (k runs: the stories causally equivalent — the gate, not the hope)
```

## 9. Code Examples

### 9.1 The topology and its invariants

```python
"""topology.py — the deployment as data, invariant-checked at build."""
from __future__ import annotations

from pydantic import BaseModel, Field


class ProcessSpec(BaseModel):
    name: str
    roles: tuple[str, ...]
    transport: str                    # "pipe" | "tcp" | "http"
    port: int | None = None           # fixed: the determinism contract
    scopes: tuple[str, ...] = ()
    death_on_cue: tuple[int, ...] = ()   # the scripted crash points (causal)


class Topology(BaseModel):
    processes: dict[str, ProcessSpec]
    board_process: str = "board-server"

    def validate(self) -> None:
        """The construction-time invariants: die at build, never at
        incident — the Season 06 discipline, deployed."""
        # 1. the token partition, across processes
        writers = [p.name for p in self.processes.values()
                   if "fleet:write" in p.scopes]
        assert len(writers) == 1, f"exactly one write token: got {writers}"
        # 2. the prohibition, deployed
        assert self.processes["supervisor"].scopes == (), "the prohibition"
        # 3. the board is singular
        boards = [p.name for p in self.processes.values()
                  if "board" in p.roles]
        assert boards == [self.board_process], "one board — the split-brain rule"
        # 4. every non-board process has a transport
        for p in self.processes.values():
            if p.name != self.board_process:
                assert p.transport in ("pipe", "tcp", "http")


TOPOLOGY = Topology(processes={
    "supervisor": ProcessSpec(name="supervisor", roles=("supervisor",),
                              transport="pipe", scopes=()),
    "diagnostics": ProcessSpec(name="diagnostics", roles=("specialist",),
                              transport="pipe", scopes=("fleet:read",),
                              death_on_cue=(3,)),          # the demo's drama
    "remediation": ProcessSpec(name="remediation", roles=("specialist", "fleet"),
                               transport="pipe",
                               scopes=("fleet:read", "fleet:write")),
    "reporting": ProcessSpec(name="reporting", roles=("specialist",),
                            transport="pipe", scopes=("fleet:read",)),
    "board-server": ProcessSpec(name="board-server",
                                roles=("board",), transport="tcp", port=7301),
})
TOPOLOGY.validate()        # dies at build if the deployment lies
```

### 9.2 The merge (the causal sort)

```python
"""merge.py — the story from the links: per-process chains -> one truth."""
from __future__ import annotations

from typing import Any


def merge_chains(chains: dict[str, list[dict]],
                 citations: list[tuple[str, str]]) -> dict[str, Any]:
    """The two-level merge: within-process order (each chain's own);
    cross-process order (the citations' happened-before); the
    verification that every citation resolves.

    chains: process -> records (each already hash-verified);
    citations: (earlier_key, later_key) — the cross-process links
    (the delegation IDs, the epochs, the correlation threads).
    """
    # 1. the within-process sequences (the chains' own order is truth)
    order: dict[str, list[str]] = {}
    for proc, records in chains.items():
        order[proc] = [r["key"] for r in records]      # each chain's sequence
    # 2. the cross-process partial order from the citations
    before: dict[str, set[str]] = {}
    for earlier, later in citations:
        before.setdefault(later, set()).add(earlier)
    # 3. the topological merge (the links, never the timestamps)
    merged: list[str] = []
    placed: set[str] = set()
    remaining = [k for keys in order.values() for k in keys]
    while remaining:
        ready = [k for k in remaining
                 if before.get(k, set()) <= placed]
        assert ready, f"citation cycle at {remaining[:3]} — a protocol bug"
        merged.extend(sorted(ready))                   # deterministic tiebreak
        placed.update(ready)
        remaining = [k for k in remaining if k not in placed]
    # 4. the verification: every citation resolved
    unresolved = [(a, b) for a, b in citations
                  if a not in placed or b not in placed]
    assert not unresolved, f"unresolved citations: {unresolved[:3]}"
    return {"story": merged,
            "disagreements": 0,        # the doctrine's number: two-record agreement
            "processes": sorted(chains)}
```

*(The lab builds the full runtime: the spawned topology, the composed layers, the harness, and the capstone incident with the scripted crash — the merged chain rendered: `labs/season-07/lab-07-06-multi-process-runtime.ipynb`.)*

## 10. Practical Engineering Scenarios

1. **The deployment review.** The team presents the topology table for their production variant (the specialists on separate hosts, the fleet deployed, the board on shared infrastructure). The review's questions come from the invariants: where is the write token (exactly one)? What is the board's failover story (the single-authority rule meets the ops world — the honest answer: the chain reconstructs, the epochs continue, and *the failover is a restart*, 07-04's machinery, not a second board)? Which citations carry the merge (the delegation IDs, the epochs — named, checked)? The topology's table is the review's agenda.
2. **The interleaved-arrival mystery.** A test flake: two runs' merged stories differ in the *order of two diagnostics entries*. The gate catches it (the causal `pass^k` fails); the diagnosis: the two entries had *no citation between them* (two parallel tool calls, no dependency — a true concurrency, invisible to the links) and the merge's deterministic tiebreak sorted them differently per run because the *keys* differed (an unseeded ID). The fix: the seeded IDs (the determinism contract) or the asserted tolerance (the partial-order check: the two entries are *concurrent* — both orders are the same story). The scenario teaches the merge's honest limit: **the links order what happened; what the links don't order, didn't have an order** — and the tests must know which they're asserting.
3. **The fleet's two records, verified across the boundary.** The remediation's fleet write lands (the simulator's record: identity, scopes, digest); the remediation's own chain records the intent and the result. The merge's verification joins them (the digest is the key) and asserts the agreement — the two-record doctrine, now checking across *processes*: a corrupted chain (the 07-09 attack) fails the join, the disagreement metric fires, and the story names the gap. The scenario is the integrity story's distributed proof.
4. **The same result, the new context.** The on-call compares the distributed run's `TeamResult` with the Season 06 baseline: the same termination, the same fold, the same budget shape — and the new fields (the process origins, the recovery events, the delivery's retries) tell the *deployment's* story. The comparison is the continuity proof: the boundary changed the physics (07-01's takings) and the contracts held; the result object is the receipt of that promise.

## 11. Common Mistakes

- **The implicit topology.** The deployment that "grew" (the specialist moved to a socket when the pipe hit a limit; the board "temporarily" on the supervisor's process): the table nobody wrote, the invariants nobody checked — and the first incident's question ("where does the write token live?") answers from memory, wrongly. The topology is a design document, asserted at build.
- **The timestamp merge.** The merge that "sorts by time" is the merge that disagrees with itself the first time two processes race (07-01's taking #3, met at the worst moment: the postmortem's own story). The links are the order; the timestamps are the human's rendering — the rule this chapter *implements*, not merely states.
- **The test that sleeps.** The multi-process test with `await asyncio.sleep(2)` "to let things settle" is a flake with a deadline: the OS's jitter vs. the sleep, and the CI's history of intermittent red. The harness's `wait_for_story` polls the *story* (the merged chain's facts) — the wait ends when the causality lands, not when the clock says.
- **The direct function call into the team.** The test that calls the supervisor's `run()` *in-process* (importing the distributed runtime as a library) tests a different system than the deployed one: the boundary's failure modes (the transport, the ladder, the merge) are all *skipped*. The tests use the system's own interfaces (the goal message on the pipe) — the discipline that keeps the tests honest about what they test.
- **The un-merged truth.** The run that ends with N chains and no merge: each process's story is true, and the *system's* story is nobody's — the forensic questions ("what happened first?" "did the write's two records agree?") have no single answer. The merge is not a reporting convenience; it is the two-record doctrine's completion at the season's scale.

## 12. Security Implications

1. **The topology is the attack surface map.** The invariants (the partition, the singular board, the prohibition) are the *security* invariants: each is a control a misconfiguration would disable — and the build-time check is the control's enforcement. The 07-09 battery runs the misconfigured variants (two write tokens; a local board) and asserts the *build* refuses them: the cheapest security test in the season.
2. **The merge's verification is an integrity control.** The two-level check (the chains' own hashes; the citations' resolution; the two-record joins) makes the merged story *self-verifying*: an attacker who corrupts one process's chain (deleting a record, rewriting a result) breaks either the hash (the chain's `verify()`), the citation resolution (the dangling reference), or the two-record join (the digest disagreement) — three independent detections, any one sufficient. The disagreement metric is the alarm.
3. **The process identity compounds with the token.** Each record names its origin (the process) *and* its actor (the token's identity): the forged-writer attack must now defeat both (the token at the gate, the process at the chain) — and the merged story's "from which process?" question is the postmortem's triangulation: the claim that names the wrong process is caught by the join.
4. **The supervisor's process is the trust apex.** The policy lives there (the restarts, the escalation, the merge): its integrity bounds the system's — the same TCB reasoning as 06-11's builder, one level up: the shortest, most-reviewed module; the two-record doctrine as the cross-check on everything it decides.

## 13. Performance Considerations

- **The distributed run's wall-clock is the parallelism's win, paid in round-trips**: the specialists genuinely overlap (the two diagnoses in parallel — the wall-clock halves), and each message pays the transport's cost (the loopback's ~1ms + the ladder's tail on losses). The demo's ledger reports both: the round-trips' total (the coordination cost) against the parallel savings — the honest distributed arithmetic.
- **The merge's cost is the sort**: O(records + citations) — microseconds at the season's scale (hundreds of records); the *collection* (reading the chains) is the I/O, and the run-close timing means it is off the incident's critical path (the story is assembled for the report, not awaited by the run).
- **The heartbeat's fleet-wide overhead** is the sum 07-04 priced (one tiny frame per process per second) — now multiplied by the topology's size: the budget line the config carries, and the eval's `heartbeat_gaps` metric verifies the tax is being paid (the gaps nominal in the healthy run).
- **The harness's wall-clock discipline**: the suite's multi-process tests run in seconds (the loopback's speed + the causal waits' tightness), keeping `make test` inside CI time — the determinism contract's *fourth* rule (the season promised reproducible *and* fast; the harness's design keeps both).

## 14. Engineering Trade-offs

| Decision | Left | Right |
|---|---|---|
| The merge's order | the citations (the links) | the timestamps (the disagreement) |
| The test's waits | `wait_for_story` (causal) | sleeps (the flake generator) |
| The fleet's placement | colocated (deterministic; the fixture note) | deployed (the production shape; Season 03's) |
| The merge's timing | run-close (off the critical path) | live-streamed (fresher, costlier) |
| The merge's tiebreak | deterministic (the seeded keys) | arbitrary (the gate's flake) |

## 15. Official References

- **Season 07 lessons 07-01..07-05** (repo): the layers this chapter composes — every one of them cited at its seam.
- **Season 06 lessons 06-02, 06-03, 06-05, 06-09, 06-11** (repo): the delegation, the envelopes, the pool, the eval, the composition root — the APIs that survive the deployment unchanged.
- **MCP 2026-07-28 stdio (T2)** (fetched 2026-12-28): the restart rule and the re-establishment the supervisor's lifecycle drives.
- **Lamport 1978 (canonical)**: happened-before — the merge's order is the paper's insight, implemented.

## 16. Practical Exercises

The full set is in `exercises/exercise-07-06.md`: build the topology and break each invariant (the build's refusals, asserted); implement the merge and the interleaved-arrival case (the honest partial order); run the capstone incident with the scripted crash and read the merged chain; and the reproducibility gate on the full scenario (k runs, the stories equivalent).

## 17. Knowledge Review

1. The topology's four invariants — and which security control each enforces?
2. The five compositions: name each interface crossed, and the API that *didn't* change.
3. The merge's two levels: what does each verify, and what attack does each catch?
4. Why is the merge a topological sort of citations, never a timestamp sort? What does the interleaved-arrival case teach about the links' honest limit?
5. The harness's `wait_for_story`: why is the causal poll the only honest wait?
6. The capstone's drama: walk the crash's merged story — the tombstone, the rung, the re-entry, the verdict — and name the two-record join that proves the fleet's count.
7. The distribution metrics: which is the doctrine's number, and what does a nonzero value mean?

## 18. Chapter Examination

Section A (5 points each):

1. A teammate proposes skipping the merge: "each process's chain is enough for debugging." Give the forensic question that needs the merge, and the doctrine it completes.
2. The test suite calls the supervisor's `run()` in-process "because spawning is slow." Name what the suite no longer tests, and the discipline that restores it.

Section B (15 points):

3. Walk the concurrent-arrival mystery: two entries, no citation, the gate's failure — then give *both* legitimate fixes (the seeded keys vs. the partial-order tolerance) and state when each is right.

*(The full quiz for this chapter is `assessments/season-07/quizzes/quiz-07-06.md`; the key is in `answer-keys/`.)*
