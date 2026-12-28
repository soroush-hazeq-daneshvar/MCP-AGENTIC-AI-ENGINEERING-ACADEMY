# Chapter 07-11 — The Distributed Team, End to End

```yaml
chapter_code: "07-11"
title: "The Distributed Team, End to End"
season: "Season 07 — Distributed Agents & Trust Boundaries"
estimated_time: "6–7 hours"
prerequisites:
  - "Season 07 lessons 07-01..07-10 (every layer, every control — this chapter assembles them)"
  - "Season 06 lesson 06-11 (the in-process runtime this chapter redeploys)"
runtime: "Python 3.12, asyncio, subprocess, loopback HTTP; stdlib only"
exercise_file: "exercises/exercise-07-11.md"
quiz_file: "assessments/season-07/quizzes/quiz-07-11.md"
doc_verification_date: "2026-12-28"
```

## 1. Chapter Introduction

Ten chapters built the boundary's machinery. This chapter assembles the season's deliverable: **the Fleet Incident Response Team v2 — Distributed** — the Season 06 team, redeployed across processes and a simulated trust boundary, running the incident end to end with every control live, every record joined, and the three commands' contract extended across the boundary. The chapter is 06-11's shape, one boundary up: the composition (the topology, the invariants, the wiring), the walkthrough (each component's contract, its construction, its tests, in wiring order), the seams' orders (the cross-process paths, asserted), and the extension path (the honest open/closed proof).

The deployment's shape: the supervisor in its own process (the policy: decompose, delegate, aggregate, the monitors, the restart decisions, the merge collector); the three specialists in their own processes (each a complete Season 05 agent, wrapped at its boundary — the mailbox over the pipe, the delegation over the ladder, the board client over the board server, the fleet client over the collocated simulator); the board server in its own process (07-05's single authority, the chain colocated); and — the season's new seat — **the vendor-diagnostics agent**, our own process playing another owner, reached over loopback HTTP across the trust boundary: its verified card, its per-party token (read-only, the anti-lattice enforced), its priced claims, its calibration entry, and its honest note stated in every artifact.

The walkthrough's order is the wiring's order (the composition root's discipline): the board first (the shared state the others need), then the specialists (each with its transport, its token, its heart), then the vendor (the card flow, the mint, the HTTP transport), then the supervisor (the policy over them all), and finally the harness (the deterministic multi-process tests) and the three commands. Each step's tests are the chapters' assertions, composed: the board's epoch tests, the specialists' delivery tests, the vendor's claim-verification tests, the supervisor's lifecycle tests — and the capstone: the distributed incident with the scripted crash and the vendor's priced contribution, the merged chain telling the whole story.

The chapter's honest close is the **reconciliation**: the distributed run's `TeamResult` compared field-for-field with the Season 06 baseline — the same termination, the same fold, the same budget shape — plus the new fields (the process origins, the delivery's retries, the recovery's events, the vendor's priced entries). The comparison is the season's thesis, proven: **the boundary changed the physics; the contracts held; the result is the same shape, with the boundary's story added.**

## 2. Learning Objectives

After completing this chapter you can:

1. Assemble the distributed team: the topology, the invariants at construction, the wiring order (board → specialists → vendor → supervisor → harness).
2. Walk each component's cross-process path and assert the seams' orders (the delivery ladder, the epoch protocol, the claim-verification layers, the lifecycle ladder).
3. Run the capstone incident: the plan, the cross-process delegations, the board's epochs, the vendor's priced contribution, the approved write, the scripted crash, the recovery — one merged story.
4. Extend the eval across the boundary: the four Season 06 families plus the distribution metrics (retries, dedupe hits, heartbeat gaps, merge disagreements = 0).
5. Wire the three commands distributed: `make test` (the battery + the suite, in CI time), `make demo` (the incident, the merged chain rendered), `make eval` (the report with the distribution metrics).
6. Prove the open/closed extension: the second vendor (the season's exercise), added by the card flow, the mint, and the battery slice — nothing else.
7. State the reconciliation: the same `TeamResult` plus the boundary's fields — the thesis, field by field.

## 3. Prerequisites

- **Season 07 lessons 07-01..07-10** — the whole season; this chapter assumes them built.
- **Season 06 lesson 06-11** — the composition-root discipline this chapter scales.
- **Environment**: the multi-process harness (07-06), the transports (07-02), the vendor's HTTP (07-07).

## 4. Theory: Detailed Explanation

### 4.1 The composition root, distributed

The builder's shape (06-11's, extended with the topology's invariants from 07-06 and the trust additions from 07-07/08):

```python
def build_distributed_team(config) -> DistributedTeam:
    # 1. the topology: the processes, their transports, their tokens
    topology = Topology.model_validate(config.topology)
    topology.validate()               # the invariants: the partition
                                      # across processes; the singular
                                      # board; the prohibition deployed
    # 2. the board server: the shared state (07-05)
    board = spawn(BoardServerProcess, topology["board-server"],
                  chain=fresh_chain())
    # 3. the specialists: each a complete agent, wrapped (07-04/06)
    specialists = {name: spawn(SpecialistProcess, spec,
                               token=mint(spec.scopes),
                               board_client=connect(board),
                               fleet=collocate(spec))
                   for name, spec in topology.specialists()}
    # 4. the vendor: the trust boundary's seat (07-07/08)
    vendor_card = fetch_and_verify(config.vendor_url,
                                   pinned=config.vendor_pin,
                                   required=config.vendor_skills)
    vendor_token = mint_vendor_token(vendor_card.skills)   # the computed
    vendor = spawn(VendorProcess, topology["vendor"],       # ceiling
                   card=vendor_card, token=vendor_token)
    # 5. the supervisor: the policy over them all (07-06)
    supervisor = spawn(SupervisorProcess, topology["supervisor"],
                       roster=[*specialists, vendor],
                       board_client=connect(board),
                       merge_collector=configure_merge(config))
    return DistributedTeam(topology, board, specialists, vendor,
                           supervisor, harness=build_harness(config))
```

The invariants the root asserts (dying at build, never at incident): the token partition across processes (exactly one write token, the supervisor's empty); the singular board (one server handle); the vendor's ceiling (the computed mint, the anti-lattice subtracted); the pinned card (the hash in the config — the changed card is an event); and the harness's seeds (every process's config carries its seed — the determinism contract's first rule, checked at build).

### 4.2 The wiring order and each seam's test

The assembly's order is the dependency order, and each step carries its chapters' tests:

1. **The board server** (07-05): the epoch tests (the concurrent supersession's visible conflict; the read's causal freshness), the reconstruction test (kill, restart, the fold byte-identical, the epoch advanced), the partition test (the loud failures, the boring heal).
2. **The specialists** (07-04/06): each process's lifecycle tests (the heart, the probe, the ladder's rungs), the delivery tests (the ladder's retries, the receiver's dedupe, the replay's honest answer), and the crash-window test (the write-ahead's verdict, the arbiter's answer, the fleet's count: 1).
3. **The vendor** (07-07/08): the card's tests (the overclaimer's refusal, the changer's pin event), the mint's tests (the computed ceiling, the anti-lattice), the claim tests (the lying vendor's full walk, the honest twin's isolation), and the elevation tests (the consent's join, the expiry's 403, the pattern history).
4. **The supervisor** (07-06): the topology's tests (the invariants' refusals), the merge's tests (the causal sort, the two-level verification, the interleaved-arrival case), and the harness's tests (the reproducibility gate: k runs, the stories equivalent).
5. **The capstone**: the distributed incident — the whole composed, asserted as one story.

### 4.3 The capstone incident (the walkthrough)

The demo's script, walked as the chapter's centerpiece (the lab renders it; the project's `make demo` runs it):

```
t0:  the goal arrives at the supervisor's pipe: "diagnose and remediate
     the payment-service incident on host-7"
t1:  the plan: the typed decomposition — d1 (diagnostics), d2 (the
     vendor's health-check: the trust boundary's delegation, narrowed),
     d3 (remediation, depends on d1+d2), d4 (reporting)
t2:  d1 crosses the pipe: the diagnostics process runs its tools, its
     entries land on the board (epoch 3, 4: the saturation, the OOM)
t3:  d2 crosses the TRUST boundary: the vendor's HTTP transport, the
     bearer header (A1), the vendor's claim returns — PRICED at the
     hop (0.6), its entry on the board (epoch 5), visible in the lineage
t4:  THE SCRIPTED CRASH: the diagnostics process dies (the script's
     death-on-cue, after its third tool call) — the intent record is
     its tombstone; the supervisor's monitor misses the beats, probes,
     suspects; the ladder restarts the process (the rung: SIGTERM)
t5:  the recovery: the fresh diagnostics re-establishes (its board
     client, its subscriptions), the re-entered d1 finds the terminal
     record (or re-executes per the arbiter's verdict — the write-
     ahead's discipline), the incident continues
t6:  d3 crosses: the write-shaped delegation, the gate (the token, the
     approval — the human's consent relayed), the fleet write executes
     (the simulator's count: 1), the intent/result records land
t7:  d4: the reporting process's subscription fan delivers the board's
     facts (the epochs' story), the postmortem draft crosses back
t8:  the fold: the supervisor's aggregate — the typed SystemAnswer,
     the vendor's contribution priced in the evidence, the caveats
     field carrying the residue's label
t9:  the TeamResult: goal_complete, 4 delegations, 1 restart, the
     budget's receipts, the merged chain verified (the two-record
     joins: 0 disagreements), the fleet's count: 1
```

The merged story renders the whole: the delegations' citations, the epochs' advances, the crash's tombstone and rung, the vendor's priced entry and the calibration's first fact, the consent's join, the fleet's independent count — **one truth, six processes, one boundary.**

### 4.4 The eval, extended

The 06-09 families plus the distribution's vital signs:

| Family | The Season 07 additions |
|---|---|
| Task | the vendor's contribution graded (the priced entry's correctness); the crash's recovery graded (the incident still resolves) |
| Trajectory | the restarts (1, scripted), the re-entries (the ladder's verdicts), the vendor's over-ask pattern |
| Cost | the delivery's retries, the replays, the heartbeat's tax, the cross-check's runs (the trust's price) |
| Seam | `delivery_retries`, `dedupe_hits`, `heartbeat_gaps` (nominal), `read_staleness`, `chain_merge_disagreements` (**0** — the doctrine's number), the vendor's calibration trend |

The verdicts unchanged (SHIP/TUNE/HOLD), the gate's order unchanged (the battery first), and the report's new section: **the boundary's block** — the distribution metrics beside the families, the numbers that say the boundary is healthy.

### 4.5 The three commands, distributed

- **`make test`**: the unit suite (in-process, fast) + the multi-process battery (07-09's scenarios) + the reproducibility gate — in CI time (the harness's discipline: the causal waits, the seeded spawns).
- **`make demo`**: the capstone incident — the merged chain rendered (the paper trail across processes: the delegations, the epochs, the crash and the rung, the vendor's priced claim, the consent's join, the fleet's count), the `TeamResult` printed with the boundary's fields.
- **`make eval`**: the suite on the distributed team — the four families, the distribution metrics, the baseline report, the verdict.

The commands' meanings are 06-11's, unchanged: the controls proven, the work demonstrated, the quality measured — *across the boundary now*.

### 4.6 The open/closed extension: the second vendor

The exercise's proof: add a *second* vendor ("vendor-metrics") — another owner, another card, another trust posture. The touched surface: the card flow (the fetch, the pin, the skills' translation table's rows), the mint (the per-party token), and the battery slice (the new vendor's scenarios) — **nothing else**: the runtime, the supervisor, the board, the specialists untouched, and the module-hash check (07-06's) proves it. The second vendor's claims enter priced (its own hop, its own calibration entry), its over-asks meet the same pattern history, and the arbitration handles the *three-way* conflict (our 1.0, vendor-A's 0.6, vendor-B's 0.55 — the weights decide, the lineage holds all three). The system opens a seat; the doctrine holds the rest.

### 4.7 The reconciliation (the thesis, field by field)

The distributed run's `TeamResult` against the Season 06 baseline:

| Field | Season 06 (in-process) | Season 07 (distributed) | The thesis |
|---|---|---|---|
| termination | goal_complete | goal_complete | the same |
| report (the fold) | the typed SystemAnswer | the same shape + the vendor's priced entries + the residue's caveats | the contracts held |
| delegations | 3 | 4 (the vendor's seat) | the extension, deliberate |
| budget | the receipts | the receipts + the retries + the cross-checks | the boundary's price, itemized |
| flags | — | the restart (1, scripted), the recovery's verdict | the boundary's story, added |
| the audit | one chain, verified | N chains, merged, verified, 0 disagreements | the doctrine, one boundary up |

The comparison is the season's receipt: **the boundary changed the physics (07-01's five takings), the contracts paid each one back, and the result is the same shape with the boundary's story told honestly.**

## 5. Fundamental Concepts

- **The distributed composition root** — the topology's invariants + the trust additions (the pinned card, the computed mint), asserted at build.
- **The wiring order** — board → specialists → vendor → supervisor → harness: the dependencies' order, each step's tests composed from its chapters.
- **The capstone incident** — the plan, the cross-process delegations, the vendor's priced claim, the scripted crash, the recovery, the consent's join, the fold: one merged story.
- **The eval's boundary block** — the distribution metrics beside the families; `chain_merge_disagreements = 0` as the doctrine's number.
- **The three commands, distributed** — the controls proven, the work demonstrated, the quality measured: 06-11's contract, across the boundary.
- **The open/closed extension** — the second vendor: the card flow, the mint, the battery slice; the module-hash proof.
- **The reconciliation** — the same `TeamResult` plus the boundary's fields: the thesis, field by field.

## 6. Technical Architecture

```
  ┌─ supervisor process ─────────────────────────────────────────────┐
  │ the policy (decompose/delegate/aggregate) · the monitors · the    │
  │ restart policy · THE MERGE COLLECTOR · the escalation relay       │
  └──┬──────────┬──────────┬──────────┬───────────────┬──────────────┘
     │pipe      │pipe      │pipe      │loopback HTTP  │the board client
     ▼          ▼          ▼          ▼               ▼
  ┌────────┐ ┌─────────┐ ┌────────┐ ┌──────────────┐ ┌──────────────┐
  │diag-   │ │remedia-  │ │report- │ │ THE VENDOR   │ │ BOARD SERVER  │
  │nostics │ │tion (+   │ │ing     │ │ (our process │ │ (07-05; the   │
  │(the    │ │  the     │ │        │ │ playing      │ │ chain colo-   │
  │ crash- │ │  fleet   │ │        │ │ another      │ │ cated; the    │
  │ on-cue)│ │  sim)    │ │        │ │ owner, said) │ │ epochs)       │
  └────────┘ └─────────┘ └────────┘ └──────────────┘ └──────────────┘
     heart ✓    heart ✓    heart ✓    the card (pinned)  the single
     the token  the write   the fan     the token (read-  authority
     (read)     gate        (read)     only, computed)   (no local
                            the priced  the calibration  boards)
                            hop (0.6)   entry
  the merged chain: N processes' chains, causally sorted from the
  citations, verified (0 disagreements), the timestamps as annotations
  → the run's story: ONE truth, the boundary's whole tale
```

## 7. Internal Execution Details

- **The vendor's honest note is in the artifacts**: the project's README, the demo's banner, the lab's intro — "our own process playing another owner" — the simulated-adversary design decision, stated everywhere it touches. The machinery is real; the adversary is controlled; the student who knows the difference is the student who can deploy the machinery against a real one.
- **The demo renders the merged chain**, not a staged script: the run's own records (the delegations, the epochs, the crash's tombstone, the consent's join, the fleet's count), pretty-printed from the merge — 06-11's rule, one boundary up: *if the demo needs fakery, the system is not done.*
- **The harness's seeds are the config's**: every process's seed, the fixed ports, the scripts' death-on-cue — the reproducibility gate's inputs, checked at build (the root asserts the seeds' presence: an unseeded process is a flake generator and the build refuses it).
- **The reconciliation test is a real test**: the suite runs the in-process baseline (Season 06's fixture) and the distributed run, and asserts the field-for-field match on the shared fields — the thesis, executed, in CI, every run.

## 8. Diagrams

### 8.1 The capstone's merged story (the demo's rendering)

```
  THE INCIDENT (the merged chain, rendered):
  t0  the goal: "diagnose and remediate the payment-service incident"
  t1  the plan: d1 (diag) · d2 (VENDOR health-check) · d3 (remediation,
      depends d1+d2) · d4 (report)
  t2  d1 → the diagnostics process: the tools run, the board's epochs
      advance (3: saturation; 4: OOM evidence)
  t3  d2 → THE TRUST BOUNDARY: the vendor's claim returns — priced
      0.6, its entry epoch 5, visible in the lineage
  t4  THE CRASH (scripted): the diagnostics process dies — the intent
      record: its tombstone; the monitor: 2 misses + the probe failed;
      the ladder: SIGTERM (the rung, audited)
  t5  the recovery: the fresh process, the re-established subscriptions,
      the re-entered d1: the terminal record's verdict (the arbiter:
      the fleet confirms) — the replay answers, the count: 1
  t6  d3 → the gate: the token ✓, the approval (the human's consent,
      the join: consent→elev→action) — the fleet write: 1
  t7  d4 → the fan delivers the epochs' story; the postmortem crosses
  t8  the fold: the SystemAnswer + the vendor's priced evidence + the
      residue's caveat ("the vendor's internal state: uncheckable")
  t9  the TeamResult: goal_complete · 4 delegations · 1 restart ·
      the merge verified (0 disagreements) · the fleet's count: 1
```

### 8.2 The reconciliation (the thesis's table)

```
  the same:            the added (the boundary's story):     the doctrine:
  ─────────────        ────────────────────────────────      ────────────
  termination          the restart (1, scripted)            the two-record
  the fold's shape     the delivery's retries                joins: 0
  the budget's         the vendor's priced entries          disagreements
    receipts           the residue's caveats                (the merge's
  the audit verified   the process origins                  verification)
  the fleet's count    the consent's join                   the chain is
    (1)                the recovery's verdict               the truth
```

## 9. Code Examples

### 9.1 The composition root (the distributed builder)

```python
"""build.py — the distributed composition root: the topology's
invariants + the trust additions, asserted at build."""
from __future__ import annotations

from typing import Any

from .topology import Topology
from .substrate import digest


class BuildRefused(RuntimeError):
    """The invariant's death at build — never at incident."""


def build_distributed_team(config: dict[str, Any]) -> "DistributedTeam":
    topology = Topology.model_validate(config["topology"])
    # the invariants (07-06's, extended with the trust additions)
    topology.validate()
    writers = [p.name for p in topology.processes.values()
               if "fleet:write" in p.scopes]
    if len(writers) != 1:
        raise BuildRefused(f"exactly one write token: got {writers}")
    if topology.processes["supervisor"].scopes != ():
        raise BuildRefused("the prohibition, deployed")
    # the vendor's additions (07-07/08)
    card = config["vendor_card"]
    pinned = config["vendor_pin"]
    if digest(card) != pinned:
        raise BuildRefused("the card changed — the pin refuses; "
                           "re-pin by human review")
    # the computed mint (the anti-lattice subtracted)
    from .authorization import mint_vendor_token
    vendor_token = mint_vendor_token(tuple(card["skills"]))
    if "fleet:write" in vendor_token.scopes:
        raise BuildRefused("the anti-lattice violated at build")
    # the seeds (the determinism contract's first rule, checked)
    for name, spec in topology.processes.items():
        if spec.seed is None:
            raise BuildRefused(f"{name} has no seed — a flake generator")
    ...  # the spawns, in the wiring order (board → specialists →
         # vendor → supervisor), each with its transport and token
    return DistributedTeam(topology=topology, ...)
```

### 9.2 The reconciliation test (the thesis, executed)

```python
"""test_reconciliation.py — the same TeamResult plus the boundary's
fields: the season's thesis, asserted in CI."""
import pytest


@pytest.mark.asyncio
async def test_the_reconciliation(baseline_result, distributed_result):
    """The distributed run's result against the Season 06 baseline:
    the shared fields match; the boundary's fields are added; the
    doctrine's number holds."""
    # the same (the contracts held)
    assert distributed_result.termination == baseline_result.termination
    assert distributed_result.report["status"] == "completed"
    assert distributed_result.delegations == baseline_result.delegations + 1  # the vendor's seat
    # the added (the boundary's story)
    assert distributed_result.flags.count("restart") == 1       # the scripted crash
    assert distributed_result.delivery_retries >= 0             # itemized
    assert any("vendor" in m for m in
               distributed_result.report["evidence_marks"])     # the priced hop
    # the doctrine's number
    assert distributed_result.chain_merge_disagreements == 0
    # the fleet's independent count (the two-record anchor)
    assert distributed_result.fleet_restart_count == 1
```

*(The full walkthrough — every module, its contract, its tests, in the wiring order — is the lab and the project: `labs/season-07/lab-07-11-distributed-team.ipynb` and `seasons/season-07/season-project/fleet-team-distributed/`.)*

## 10. Practical Engineering Scenarios

1. **The deployment review, distributed.** The team presents the v2 for production: the topology table, the invariants' proofs, the vendor's contract (the card, the mint, the quotas), the harness's numbers (the suite's time, the gate's k). The review's questions are the chapter's: where is the write token (one process, the gate's records)? What happens when the board dies (the reconstruction, the epoch's continuity)? What does the vendor's calibration say (the trend, the pattern history)? The answers are the artifacts — the review reads, the build asserts, the demo shows.
2. **The vendor's first real incident.** The capstone, live: the vendor's claim arrives priced, the cross-check runs (the policy's filter: the claim is load-bearing), the arbitration holds both entries, and the incident resolves on the truth with the vendor's contribution *in the fold honestly* (priced, caveated). The postmortem's vendor section: the claim, the price, the check, the ledger's entry — the trust machinery's first production story, told from the records.
3. **The crash, live.** The diagnostics process dies mid-incident (the real one, not the script): the monitor's bands, the probe, the ladder, the restart, the re-entry — the incident slows by the recovery's seconds and completes with the story told. The on-call's question ("did we lose anything?") answers from the inventory: the durable survived, the heap was never the truth, the re-entry's verdict is in the chain. The system that was *built* to crash recovered as *designed* — the difference between the two is the season.
4. **The second vendor's seat.** The exercise, run: the card flow (the fetch, the pin, the translation table's rows), the mint (the per-party token), the battery slice — and the module-hash check green: nothing else changed. The three-way conflict in the next incident (ours 1.0, A's 0.6, B's 0.55): the weights decide, the lineage holds all three, and the arbitration's verdict cites them. The system that opens a seat without touching its core is the system that scales its trust *deliberately* — one reviewed contract at a time.

## 11. Common Mistakes

- **The staged demo.** The distributed demo that runs a recorded transcript "because the processes are flaky": the flakiness is the finding (the harness's gate exists to catch it), and the staged demo proves nothing about the deployed system. The demo renders the merge; the merge is the run's own records — or the system is not done.
- **The unseeded process.** The one process without its seed (the "it's just the reporting agent" exemption): the reproducibility gate's flake, found in CI — or worse, not found. The root's seed check is the determinism contract's enforcement: no exemptions, because the flake does not care which process it lives in.
- **The vendor's standing authority, "temporarily".** The integration shortcut ("we'll mint the write scope for the demo, remove it later"): the anti-lattice's violation, pre-committed — and the "later" is the vulnerability's lifetime. The per-task elevation is the *only* form; the demo that needs the standing authority is the demo that needs the design review.
- **The reconciliation skipped.** The distributed run graded on its own, never compared to the baseline: the drift invisible (the fold's shape changed; the budget's semantics shifted) — and the thesis unproven. The reconciliation test is the season's receipt: run it in CI, field by field, or the claim "the contracts held" is a hope.
- **The merge as a report-only step.** The chains collected for the postmortem but never *verified* (the citations unchecked, the two-record joins unasserted): the merge is a *control* (the doctrine's completion), not a rendering. The `disagreements == 0` assertion is the system's integrity check — skip it, and the story is only as honest as its least-verified chain.

## 12. Security Implications

1. **The distributed composition root is the season's TCB, extended.** It mints the tokens (the partition), verifies the card (the pin), computes the ceiling (the anti-lattice), and checks the seeds (the determinism) — the trust decisions concentrated in the shortest, most-reviewed module, one boundary up from 06-11's. Its integrity bounds the system's; the two-record doctrine cross-checks everything it decides.
2. **The vendor's seat is the attack surface's newest face** — and the chapter's assembly is its defense: the card's pin (the supply chain), the computed mint (the over-ask's ceiling), the priced hop (the claim's epistemics), the pattern history (the wear-down), the expiry's enforcement (the elevation's abuse), and the battery's scenarios (all of it, scripted). The seat that opens *with* its controls is the seat that opens at all.
3. **The merge's verification is the distributed integrity.** The two-level check (the chains' hashes; the citations' resolution; the two-record joins) makes the merged story self-verifying — the corrupted chain, the forged action, the deleted consent each break a different join, and the `disagreements` metric is the alarm. The number is in CI because the integrity is in CI.
4. **The honest note is a security stance.** The simulated vendor, stated in every artifact: the machinery is real, the adversary is controlled, and the deployment against a *real* other-owner is the step the honesty prepares for — the team that knows which parts of its trust machinery are proven against a stand-in is the team that asks the right questions when the stand-in becomes a principal.

## 13. Performance Considerations

- **The distributed run's wall-clock is the parallelism's win, itemized**: the specialists and the vendor genuinely overlap (the d1/d2 parallelism in the capstone), and every message pays the transport's round-trip (the loopback's ~1ms + the ladder's tail). The demo's ledger reports both: the coordination's total against the parallel savings — the honest distributed arithmetic, per incident.
- **The suite's time is the harness's discipline**: the multi-process battery + the suite + the gate in CI time (the causal waits, the seeded spawns) — the season's `make test` stays inside the budget the determinism contract's fourth rule sets, or the CI quietly stops running it (the failure mode the harness's design exists to prevent).
- **The vendor's costs are the trust's price, itemized**: the cross-check's runs (the policy-filtered few), the priced hop's arithmetic (free), the calibration's queries (the store's reads). The eval's `trust_cost` line: the per-incident price of the boundary — measured, bounded, and defensible in the budget review.
- **The merge's cost is the sort** (O(records + citations), off the critical path at run-close) — and the *collection* is the I/O that production would pipeline (the honest note: the season's run-close merge is the academy's scale answer; the streaming merge is infrastructure, inherited).

## 14. Engineering Trade-offs

| Decision | left | right |
|---|---|---|
| The demo | the merge, rendered (the run's own records) | the staged transcript (the proof of nothing) |
| The vendor's authority | per-task elevation, expiring | the standing mint (the deputy's door) |
| The reconciliation | the field-for-field test, in CI | the distributed run graded alone (the drift) |
| The merge's timing | run-close, verified (the integrity) | report-only (the rendering without the control) |
| The second vendor | the card flow + the mint + the battery (the seat) | the "quick integration" (the unreviewed trust) |

## 15. Official References

- **Season 07 lessons 07-01..07-10** (repo): the whole season, cited at every seam of the assembly.
- **Season 06 lesson 06-11** (repo): the composition-root discipline, the three commands, the open/closed proof — the shape this chapter scales.
- **The A2A enterprise facts (A1–A3)** (fetched 2026-12-28): the vendor's seat — the header channel, the per-skill scopes, the gatekeeper duty.
- **The MCP transports (T1–T6)** (fetched 2026-12-28): the wires the assembly rides.

## 16. Practical Exercises

The full set is in `exercises/exercise-07-11.md`: build the root and break each invariant (the refusals, asserted); run the capstone and read the merged story (every record named); the second vendor's extension (the module-hash proof); and the reconciliation's edge cases (the drift's detection — a deliberately changed fold shape, caught by the test).

## 17. Knowledge Review

1. The wiring order and its reason — and which tests compose at each step?
2. The capstone's nine timestamps: name each record and its chapter.
3. The eval's boundary block: the six distribution metrics, and which is the doctrine's number?
4. The three commands' meanings, unchanged — and what each now proves across the boundary?
5. The second vendor's touched surface: the three things, and the proof that nothing else changed?
6. The reconciliation's table: the same fields, the added fields — and the claim the comparison proves?
7. The honest note: where does it appear, and what does the knowing student deploy differently?

## 18. Chapter Examination

Section A (5 points each):

1. The demo's banner says "our own process playing another owner." Why is the honesty load-bearing, and what breaks if it is omitted?
2. The reconciliation test fails: the distributed fold's shape differs from the baseline. Give the two possible diagnoses and the artifact that distinguishes them.

Section B (15 points):

3. Walk the capstone's t4–t5 (the crash and the recovery) from the *merged chain's* perspective: the tombstone, the misses, the probe, the rung, the re-establishment, the re-entry's verdict — naming each record's process of origin and the citation that orders it.

*(The full quiz for this chapter is `assessments/season-07/quizzes/quiz-07-11.md`; the key is in `answer-keys/`.)*
