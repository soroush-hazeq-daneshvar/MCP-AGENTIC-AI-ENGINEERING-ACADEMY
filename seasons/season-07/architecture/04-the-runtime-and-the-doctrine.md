# Season 07 Architecture — 04: The Runtime, the Battery, and the Learning Loop

> Season 07 architecture reference · Companion lessons: 07-06 (the runtime), 07-09 (the battery), 07-10 (the learning), 07-11 (the team) · Season 06 anchors: the composition root (06-11), the battery discipline (06-10), the eval (06-09)

## 1. What this document fixes

The season's top layers: the **multi-process runtime** (the topology, the merge, the harness), the **battery** (the honest scope), and the **learning loop** (the audited change) — and their composition as the distributed team, the season's deliverable. The doctrine's extraction (the seven laws) is 07-12's manifesto; this document is the machinery it summarizes.

## 2. The multi-process runtime

### 2.1 The topology, invariant-checked

The deployment as a table: the processes (supervisor, specialists, board-server, vendor), their transports (pipes/TCP/HTTP on fixed ports), their tokens, their seeds. The construction-time invariants: the partition across processes (one write token; the supervisor's empty), the singular board, the pinned card, the computed mint, the seeds' presence. The root dies at build, never at incident.

### 2.2 The merge

Per-process chains (each its own durable truth) → the causal sort from the citations (the delegation IDs, the epochs, the correlation threads — the links, never the timestamps) → the two-level verification (the chains' hashes + the citations' resolution + the two-record joins). The merged story's new forensic power: *"from which process?"* — and the doctrine's number in CI: `chain_merge_disagreements = 0`.

### 2.3 The harness

Seeded spawns, event-level orchestration (`wait_for_story`: the causal poll, never the sleep), the reproducibility gate (k=3, the stories causally equivalent — the interleaved pair honestly unordered: the seeded keys or the partial-order tolerance). The tests use the system's own interfaces (the goal message on the pipe), or they test a different system.

## 3. The battery

Three branches, fourteen scenarios, the four-part assertion shape (the attempt audited, the control at its layer, the records agree, the incident survived):

- **Delivery**: the in-window replay (the *honest* answer), the poison replay (the terminal defense), the never-newline flood (the cap), the ACK games (the symmetric dedupe).
- **Process**: the hostile crash window (the write-ahead's verdict), the crash loop (the budget, the one alarm), the zombie (the probe), the split brain (the one lineage).
- **Peer**: the lying vendor's full walk (the pair), the overclaimer, the changed card, the probing over-asker, the elevation abuse, the two-record lie.

**The honest scope** (the metadata): crash and malicious proven; Byzantine inherited (the raised cost vs. the tolerance, stated). The battery runs before the eval in CI — a broken control invalidates the quality's meaning.

## 4. The learning loop

Measure → curate (the verifiable/resolved/reproducible; **never the lucky** — the shape check) → propose (the config's candidate, versioned) → gate (the 06-09 harness + **the battery leg**: the controls are code, the learning that touches them is the attack) → record (the change's chain entry: the version, the knob, the evidence's links, the report, the approver, the rollback). **A learned change is a PR.** The limits: the weights (out of scope, the shape inherited), the goals (never), the controls (code, not data).

## 5. The distributed team (the composition)

The wiring order: board → specialists → vendor → supervisor → harness. The capstone: the incident with the vendor's priced contribution, the scripted crash, the recovery, the consent's join — the merged chain telling the whole story. The reconciliation: the distributed `TeamResult` against the Season 06 baseline, field by field (the shared fields match; the boundary's fields added; the doctrine's number 0) — **the thesis, executed in CI**. The three commands: test (the battery + the suite, in CI time), demo (the merged chain rendered — never staged), eval (the families + the boundary's block).

## 6. The reference shapes

```
  the layers, composed:
  ─────────────────────────────────────────────────────
  the LEARNING LOOP (07-10): the trajectory store (chain-derived)
    → the curation → the gated candidate → the change's entry
  ─────────────────────────────────────────────────────
  the BATTERY (07-09): the three branches; the honest scope's
    metadata; the reproducibility gate — BEFORE the eval, always
  ─────────────────────────────────────────────────────
  the RUNTIME (07-06/11): the topology (invariant-checked) · the
    merge (the links, the two levels) · the harness (the story) ·
    the team (the capstone + the reconciliation)
  ─────────────────────────────────────────────────────
  the trusted layers (arch. 03): the card, the mint, the claims,
    the elevation — the vendor's seat, honestly noted
  ─────────────────────────────────────────────────────
  the middle layers (arch. 02): the supervised processes, the
    distributed board (the epochs, the single authority)
  ─────────────────────────────────────────────────────
  the wire (arch. 01): the framing, the transports, the delivery
    (the two tables, the write-ahead)
  ─────────────────────────────────────────────────────
  the doctrine (07-12): the seven laws, the checklist v2, the
    honest limits as Season 08's inheritance — the maintenance
    schedule (the decay map) that keeps every layer honest
```

## 7. What lives where (the chapter map)

The topology, the merge, the harness: 07-06. The battery's scenarios and the scope: 07-09 (the exercise set and the project's suite). The learning loop and its limits: 07-10. The composition and the reconciliation: 07-11. The doctrine's extraction: 07-12. The decay map's metrics: the eval's boundary block + the learning's change entries + the battery's green.
