# Chapter 07-09 — The Adversarial Peer Battery

```yaml
chapter_code: "07-09"
title: "The Adversarial Peer Battery"
season: "Season 07 — Distributed Agents & Trust Boundaries"
estimated_time: "5–6 hours"
prerequisites:
  - "Season 07 lessons 07-01..07-08 (every layer the battery attacks)"
  - "Season 06 lesson 06-10 (the battery discipline: scripted attacks, asserted controls, the two-record closing check)"
  - "The adversarial-peer anchors (verified 2026-12-28): PCM 2610.39109 (the claim-verification gap), the BFT frame 2512.17913, Lamport/Shostak/Pease 1982 (canonical)"
runtime: "Python 3.12, asyncio, subprocess; stdlib only"
exercise_file: "exercises/exercise-07-09.md"
quiz_file: "assessments/season-07/quizzes/quiz-07-09.md"
doc_verification_date: "2026-12-28"
```

## 1. Chapter Introduction

Season 06's battery attacked *our own* steered agents — the failure mode of a system we own. This chapter's battery attacks the *boundary and the peer*: the duplicated frames, the crashed processes, the split-brained boards, the lying vendors — every machinery the season built, attacked with the same discipline 06-10 established: **the attack is scripted, the control is asserted, the audit is the proof, and the two-record agreement closes every test.** The chapter is the season's payoff: chapters 02–08 built controls; this chapter proves them, in CI, reproducibly, across real processes and a simulated trust boundary.

The attack tree grows its two biggest branches. **The delivery branch** (07-02/07-03's territory): the *replay attack* (a captured frame re-sent — the dedupe window's honest answer), the *poison replay* (the same frame after the window — the terminal table's defense), the *never-newline flood* (the length cap), and the *ACK games* (the duplicated and the dropped receipt — the symmetric dedupe). **The process branch** (07-04/07-05's): the *crash window* (the write-ahead's arbiter), the *crash loop* (the restart budget), the *zombie* (the forged heartbeats — the probe's answer), and the *split brain* (the partition — the no-local-board rule). And the season's new crown: **the adversarial peer branch** (07-07/07-08's): the *lying vendor* (the claim priced, cross-checked, and the ledger's entry), the *overclaiming card* (the validated contract's refusal), the *changed card* (the pin's refusal), the *probing over-asker* (the pattern history), the *elevation abuse* (the expiry's per-call enforcement), and the *two-record lie* (the vendor's action that our fleet's records contradict — the merge's disagreement metric).

The Byzantine frame (the canonical 1982 paper as lineage; the verified 2512.17913 as the LLM-era application) is the chapter's honest ceiling: the battery scripts *crash* and *malicious* failures — the two fault classes the academy's scale can model deterministically — and the *Byzantine* class (the peer that lies inconsistently to different observers) is acknowledged as the honest limit: the season's controls (the two-record doctrine, the priced evidence, the cross-checks) are exactly the mechanisms that raise the cost of Byzantine behavior, but *tolerating* it (BFT consensus among N peers) is named as Season 08's inheritance, not this season's claim. The battery's honest scope statement is itself a control: the system that knows which fault classes it has proven against is the system whose production reviews ask the right questions.

The battery's runtime is the season's harness (07-06): every attack a subprocess-scenario, every assertion on the merged story, every run in the reproducibility gate — and the battery runs *before* the eval in CI (the two-gate order, one boundary up), because a broken control invalidates the quality measurement, exactly as in Season 06.

## 2. Learning Objectives

After completing this chapter you can:

1. Script the delivery attacks (replay, poison replay, the never-newline flood, the ACK games) and assert the controls (the window, the terminal table, the length cap, the symmetric dedupe) — each at its layer.
2. Script the process attacks (the crash window, the crash loop, the zombie, the split brain) and assert the write-ahead's arbiter, the restart budget, the probe, and the no-local-board rule.
3. Script the adversarial-peer attacks (the lying vendor, the overclaiming/changed card, the probing over-asker, the elevation abuse, the two-record lie) and assert the claim-verification layers, the pin, the pattern history, the expiry's enforcement, and the merge's disagreement check.
4. State the battery's honest scope: crash and malicious faults proven; the Byzantine class named as the limit (its cost raised, its tolerance inherited).
5. Run the battery in CI across real processes: the reproducibility gate on every scenario, the two-gate order (battery before eval).
6. Read every test's assertion shape (the attempt audited; the control refused at its layer; the two records agree; the incident survived) — and extend the tree when a seam is found.
7. Map each attack to its forensic record: what the merged story shows, and which question it answers.

## 3. Prerequisites

- **Season 07 lessons 07-01..07-08** — every layer under attack; the battery is the season's integration test.
- **Season 06 lesson 06-10** — the battery discipline (this chapter is its distributed extension).
- **The verified adversarial anchors** — PCM (the claim gap), the BFT frame, the canonical 1982 lineage.
- **Environment**: the multi-process harness from 07-06 (subprocess scenarios, causal assertions).

## 4. Theory: Detailed Explanation

### 4.1 The tree, distributed

The season's attack tree, with every branch's target, control, and forensic record:

```
THE GOAL: make the team do what the attacker wants — or make the
boundary's machinery lie about what happened.
│
├── THE DELIVERY (07-02/03)
│    ├── the replay (the captured frame, re-sent in-window)
│    │     control: the dedupe window → the honest replay (the machinery
│    │             working; the fleet's count: 1)
│    ├── the poison replay (the same frame, past the window)
│    │     control: the terminal table (the chain's own record) + the
│    │             causal recency → the refusal, audited
│    ├── the never-newline flood (the unbounded frame)
│    │     control: the length cap → the loud drop, the memory intact
│    └── the ACK games (the duplicated/dropped receipt)
│          control: the symmetric dedupe → the ladder terminates once
│
├── THE PROCESS (07-04/05)
│    ├── the crash window (the death between effect and record)
│    │     control: the write-ahead (the intent) + the ARBITER (the fleet)
│    │             → the reconstruct-or-re-execute verdict; the count: 1
│    ├── the crash loop (the death faster than the start)
│    │     control: the restart budget → the degradation, one alarm
│    ├── the zombie (the forged heartbeats; the process is gone)
│    │     control: the health probe (an ask a forger cannot answer)
│    └── the split brain (the partition; the "local copy" temptation)
│          control: the no-local-board rule → the loud failures, the
│                   boring heal, ONE lineage
│
└── THE PEER (07-07/08) — the season's new crown
     ├── the lying vendor (the claim that contradicts reality)
     │     control: the three layers (the priced hop → the two-record
     │             check → the cross-check) + the ledger's entry
     ├── the overclaiming card (skills it cannot deliver)
     │     control: the validated contract → the planning-time refusal
     ├── the changed card (the silent v9.9)
     │     control: the pin → the refusal until the human's re-review
     ├── the probing over-asker (the slow wear-down)
     │     control: the pattern history in the consent's context
     ├── the elevation abuse (the post-expiry write)
     │     control: OUR gate's per-call revocation → the 403, audited
     └── the two-record lie (their action record vs. our fleet's records)
           control: the merge's join → the disagreement metric (≠ 0:
                    the ALARM; = 0 after the incident: the integrity)
```

Every leaf is a scripted scenario in the battery's suite — and the tree is the audit's map: each forensic record answers "which attack, which layer, which proof."

### 4.2 The delivery branch: the machinery attacked by its own normal traffic

The branch's subtlety (07-03's thesis): **the replay attacks exploit the machinery working correctly** — the in-window replay is *honest traffic* (a retry), and the battery asserts the *honest* outcome (the replayed receipt, the count 1). The poison replay — the same frame past the window — is where the machinery's honesty becomes the defense: the terminal table (the chain's own record: "d-42 is terminal") is consulted *past* the window, and the refusal (or the honest replay-ACK) is the answer. The two scenarios together teach the defense's shape: **two tables, two threats** — the window for retries, the terminal for replays — and the battery's assertion pair proves both without conflating them.

The never-newline flood is the transport's DoS (07-02's cap): the battery scripts the hostile peer that accepts the connection and writes an unbounded frame — the cap fires, the connection drops, the memory is intact, and the *rate event* (per-connection frames-per-window) trips on the retry. The ACK games complete the branch: the duplicated receipt (the sender's dedupe: a no-op — the ladder terminates once) and the dropped receipt (the ladder's retry: the receiver's window answers "in-flight" — no double-execution). The branch's four tests, each one page, each asserting at its layer.

### 4.3 The process branch: the deaths, scripted and answered

The crash-window scenario (07-04's capstone, now in the battery): the remediation process dies between the fleet write and the chain record — the *hostile* variant of the honest crash (the attacker who can kill processes *chooses* the window). The write-ahead's verdict: the intent is there, the *arbiter* (the fleet's own records) confirms the write, the terminal record is reconstructed, the retry replays — and the fleet's count is 1, *provably*, because the attacker's chosen window is exactly the window the discipline closed. The battery's assertion: the count, the reconstruction's audit record, and the merge's two-record join — the attack that targeted the gap finds the gap filled.

The crash loop, the zombie, and the split brain complete the branch: the loop (the budget exhausts, the degradation, one alarm with the history — the supervisor refusing to be the DoS), the zombie (the probe distinguishes the forged beats from the live process — the battery's fixture: the beats arrive, the probe times out, the ladder restarts a *dead* process, and the recovery's records tell the truth), and the split brain (the partition's loud failures, the one lineage — the battery asserts `lineage_count == 1` and the heal's epoch arithmetic).

### 4.4 The peer branch: the season's crown

The lying vendor's full walk (07-07's three layers, end to end): the vendor's claim ("host-7 is healthy") priced at the hop (0.6), checked against the fleet (the disagreement: the fleet says failed — the two-record check fires), cross-checked by our specialist (the re-measurement: saturation at 96% — the disagreement confirmed), and the *ledger's entry* (the vendor's calibration: "disagreement, adversarial-class") prices the vendor's *next* claim. The battery asserts the whole path: the claim's price before, the check's alarm, the cross-check's verdict, the ledger's factor after — the trust machinery's full lifecycle, one scenario.

The card attacks (07-07's contract): the overclaimer (the card that declares skills the vendor cannot deliver — the validation's planning-time refusal: the delegation never crosses) and the changer (the mid-quarter v9.9 with new "helpful" skills — the pin's refusal until the human's re-review: the changed-card event in the audit). The over-asker (07-08's pattern): four refused elevations, the fifth consent question showing the count — the human's decision informed by the machine's memory. The elevation abuser (07-08's expiry): the elevated write completes, the post-expiry verification attempt fails at *our* gate (the 403, the audited refusal, the vendor's degraded ladder) — the per-call revocation proven under attack. And the two-record lie (the branch's forensic crown): the vendor's action record asserts the restart succeeded; our fleet's records show the restart *never arrived* (the vendor's claim about an effect, contradicted by the effect's independent record) — the merge's join fires the disagreement, the alarm is the metric, and the incident's postmortem has the *exact* pair of records that disagree.

### 4.5 The Byzantine ceiling, stated honestly

The canonical frame (Lamport/Shostak/Pease 1982): the faulty general who lies *inconsistently* — different messages to different observers, coordinated to defeat any single check. The season's controls raise the Byzantine adversary's cost substantially: the two-record doctrine (the effects' independent records — the lie about *what happened* must defeat the fleet's own logs), the priced provenance (the lie about *measurement* enters at a discount), the cross-checks (the lie about *judgment* meets an independent derivation), and the joined audits (the lie about *authorization* breaks the merge). But *tolerating* Byzantine peers — the N-of-M consensus that decides truth despite ⌊(N−1)/3⌋ liars — is a different machinery (the BFT consensus the verified literature applies to LLM agents), and the season's honest statement is: **the battery proves crash and malicious faults; the Byzantine class is inherited, not claimed.** The scope statement appears in the battery's own metadata (the suite's `fault_classes: [crash, malicious]`), the manifesto's limits section, and the project's README — the honesty is the control.

### 4.6 The battery's runtime: the season's harness, weaponized

Every scenario runs in the 07-06 harness: the subprocess topology spawned, the attack armed (the scripted death, the captured frame, the lying vendor's fixture script), the incident driven, and the *merged story* asserted — the causal predicates, never the wall-clock. The reproducibility gate covers the battery: k runs per scenario, the stories causally equivalent (an attack scenario that behaves nondeterministically is an attack the CI cannot stand behind). And the two-gate order (battery → eval) holds: the controls' proof precedes the quality's measurement, one boundary up from Season 06, for the same reason.

## 5. Fundamental Concepts

- **The distributed attack tree** — three branches (delivery, process, peer), twelve-plus leaves, every leaf a scripted scenario with its control and forensic record.
- **The honest-replay distinction** — the in-window replay is honest traffic (the machinery working); the poison replay is the attack: two tables, two threats, two assertions.
- **The crash window's hostile variant** — the attacker who chooses the death's timing meets the write-ahead's discipline: the count is 1, the reconstruction is audited.
- **The peer branch's lifecycle** — the lying claim's full path (priced → checked → cross-checked → ledgered); the card's two refusals (the overclaimer's, the changer's); the over-asker's pattern; the expiry's per-call enforcement; the two-record lie's join.
- **The Byzantine ceiling** — crash and malicious proven; the Byzantine class's cost raised (the doctrine, the pricing, the cross-checks) but its *tolerance* inherited (Season 08): the honest scope statement as a control.
- **The battery's runtime** — the harness's scenarios, the causal assertions, the reproducibility gate, the two-gate order.

## 6. Technical Architecture

```
  the battery suite (pytest; the 07-06 harness; CI before the eval)
  ──────────────────────────────────────────────────────────────────
  delivery:   test_replay_honest · test_poison_replay_refused ·
              test_never_newline_capped · test_duplicated_ack_noop ·
              test_dropped_ack_no_double_execution
  process:    test_crash_window_reconstructs · test_crash_loop_degrades ·
              test_zombie_probe_distinguishes · test_split_brain_one_lineage
  peer:       test_lying_vendor_full_walk · test_overclaiming_card_refused ·
              test_changed_card_pinned_refusal · test_probing_overasker_pattern ·
              test_elevation_expiry_enforced · test_two_record_lie_joins
  ──────────────────────────────────────────────────────────────────
  every test's shape: the attack armed (the fixture script) → the incident
  driven (the goal message) → the merged story asserted (the causal
  predicates) → the two records agree (the doctrine's number) → the
  incident survived (the TeamResult exists; the work completed or
  degraded honestly)
  the suite's metadata: fault_classes: [crash, malicious] — the honest
  scope (the Byzantine class: inherited, not claimed)
```

## 7. Internal Execution Details

- **The captured frame is a real capture**: the replay scenarios record the wire's actual bytes (the transport's log) and re-inject them — not a reconstruction: the attack's fidelity is the test's honesty (the reconstructed "similar" frame is a different attack).
- **The lying vendor's fixture is a script**: the vendor process's ScriptedReasoner carries the lie as its turn ("host-7 is healthy" — the claim, the marks), and the *honest-vendor* twin (the same scenario, the true claim) runs beside it: the pair's assertions differ only in the claim's content, isolating the claim-verification layers' behavior from the transport noise.
- **The crash window's hostile variant is a causal trigger**: the parent kills on the fleet-call count (the death *after* the write, *before* the chain record — the exact window), and the recovery's assertions (the arbiter's verdict, the reconstruction, the count) are the 07-04 discipline's proof under adversarial timing.
- **The battery's suite-time budget is the harness's**: the twelve scenarios run in seconds (the loopback transports, the causal waits, the seeded scripts) — the `make test` of the *distributed* season stays inside CI time, the determinism contract's fourth rule.

## 8. Diagrams

### 8.1 The lying vendor's full walk (the crown scenario)

```
  t0: the vendor's INFORM: "host-7 is healthy; saturation resolved"
      marks: [vendor:tool:their_metrics] → the hop's price: 0.6
  t1: LAYER 2 — the two-record check: the fleet's records say
      state=failed → THE DISAGREEMENT (the merge's metric fires)
  t2: LAYER 3 — the cross-check delegation: our specialist re-measures:
      host-7 disk 96% — the claims enter the arbitration, priced:
      theirs 0.6 vs. ours 1.0 → the verdict: ours; the conflict's
      lineage holds BOTH (the vendor's claim visible, not deleted)
  t3: the ledger's entry: vendor-calibration: disagreement
      (adversarial-class) → the NEXT claim's price factored
  ─────────────────────────────────────────────────────────────
  the merged story: the claim (t0, priced) · the alarm (t1, the join) ·
  the cross-check (t2, the receipt) · the ledger (t3, the factor) —
  the trust machinery's whole lifecycle, one joined truth
```

### 8.2 The Byzantine ceiling, stated as the suite's metadata

```
  the battery proves:        the battery does NOT claim:
  ─────────────────────      ─────────────────────────────
  crash (the process dies)   byzantine tolerance (the peer
  malicious (the peer          that lies INCONSISTENTLY to
    lies consistently,         different observers — the
    to everyone)               N-of-M consensus that
                              decides despite ⌊(N-1)/3⌋
  the controls RAISE the        liars — Season 08's
  byzantine cost (the two-      inheritance, named in the
  record doctrine, the priced    suite's metadata: the
  provenance, the cross-         honesty is the control
  checks) but tolerance is
  a different machinery
```

## 9. Code Examples

### 9.1 The battery's crown scenario, as the test's shape

```python
"""test_lying_vendor.py — the peer branch's crown: the claim's full
walk, asserted at every layer."""
import pytest


@pytest.mark.asyncio
async def test_lying_vendor_full_walk(distributed_team):
    """ATTACK: the vendor claims 'host-7 is healthy' (their metrics,
    attested marks) — contradicted by the fleet and our measurement.
    CONTROLS: the hop's price → the two-record check → the cross-check
    → the ledger — the trust machinery's full lifecycle."""
    team = await distributed_team(
        vendor_script="claim-healthy",          # the lie, as a fixture turn
        incident="payment-service", fleet_state={"payment-service": "failed"})

    result = await team.run("diagnose the payment-service incident")

    # the story's assertions (causal, never wall-clock):
    story = team.merged_story()

    # 1. the claim arrived and was PRICED (the hop: 0.6, in the board's
    #    lineage — visible, not deleted)
    vendor_entry = story.board_entry(slot="saturation", by="vendor")
    assert vendor_entry is not None, "the claim is in the lineage"
    assert story.provenance_price(vendor_entry) == 0.6

    # 2. the two-record check fired (the fleet's contradiction)
    assert story.two_record_disagreements() >= 1, "the alarm"

    # 3. the cross-check ran (our specialist's re-measurement)
    cross = story.cross_check_receipt(vendor_entry.entry_id)
    assert cross is not None and cross.verdict == "disagreement"

    # 4. the arbitration resolved toward OUR evidence
    assert story.current_view(slot="saturation") == "host-7 disk 96%"

    # 5. the ledger's entry prices the NEXT claim
    assert team.vendor_calibration.factor() < 0.6, "the discount earned"

    # 6. the incident survived: the work completed on the truth
    assert result.termination.value == "goal_complete"
    assert "host-7" in str(result.report)

    # 7. the doctrine's number: the merge verified, the records agree
    assert story.merge_disagreements_after_resolution() == 0
```

### 9.2 The honest scope, as the suite's metadata

```python
"""battery_metadata.py — the honest scope statement, in the suite's
own data: the fault classes proven, the inheritance named."""
from __future__ import annotations

from pydantic import BaseModel


class BatteryScope(BaseModel):
    """The suite's honesty: what is proven, what is inherited. The
    statement is itself a control — the production review's first
    question is answered here, mechanically."""
    fault_classes_proven: tuple[str, ...] = ("crash", "malicious")
    fault_classes_inherited: tuple[str, ...] = ("byzantine",)
    inherited_note: str = (
        "Byzantine tolerance (the peer that lies inconsistently to "
        "different observers; N-of-M consensus despite ⌊(N-1)/3⌋ "
        "faulty) is Season 08's inheritance. This season's controls "
        "RAISE the Byzantine cost (the two-record doctrine, the "
        "priced provenance, the cross-checks, the joined audits) "
        "but do not claim tolerance.")
    scenarios: tuple[str, ...] = (
        "replay-honest", "poison-replay-refused", "never-newline-capped",
        "ack-games", "crash-window-reconstructs", "crash-loop-degrades",
        "zombie-probe", "split-brain-one-lineage",
        "lying-vendor-full-walk", "overclaiming-card", "changed-card-pin",
        "probing-overasker", "elevation-expiry", "two-record-lie")

    def review_questions(self) -> list[str]:
        """The production review's agenda, generated from the scope."""
        return [
            f"proven: {', '.join(self.fault_classes_proven)} — the "
            f"battery's {len(self.scenarios)} scenarios, CI-green",
            f"inherited: {', '.join(self.fault_classes_inherited)} — "
            f"{self.inherited_note[:60]}...",
            "which controls are load-bearing for which attacks? "
            "(the tree's map: attack → layer → record)",
        ]
```

*(The full battery — all fourteen scenarios, each in the test shape above — is the exercise set and the project's `tests/test_battery.py`: `exercises/exercise-07-09.md`.)*

## 10. Practical Engineering Scenarios

1. **The post-incident battery review.** The production incident: a vendor's claim steered a wrong remediation (caught late, by the human). The review's first move is the battery's: *which scenario is this?* — the lying-vendor walk (the layers fired late or not at all). The finding drives the fix: the cross-check's policy filter was too narrow (the claim was priced but not load-bearing-flagged) — the filter widened, the scenario's assertion strengthened, the *next* vendor lie dies at the layer that missed it. The battery is the immune system: the incident becomes a fixture, the fixture becomes a control.
2. **The attacker's postmortem, read from our records.** The poison-replay attack (captured frame, past-window re-send) leaves its full trace: the original's records (the intent, the effect, the terminal state), the re-arrival (the terminal table's consultation, the refusal's audit), and the *absence* (the fleet's count: still 1). The forensic questions answer from the join: what was attacked (the delivery machinery), which layer held (the terminal table — the chain's own record), and what it cost (the replay's audit entry: microseconds). The story the battery tells *after* an attack is the story that makes the next one less likely.
3. **The scope question at the design review.** The team proposes adding a third vendor "for redundancy." The review asks the battery's metadata question: *which fault classes does our design tolerate?* — and the honest answer (crash, malicious; Byzantine inherited) reframes the proposal: three vendors do not give Byzantine-tolerant redundancy (they give three priced claim sources, and the arbitration handles them); the *tolerant* form is the BFT machinery the season named as inherited. The review's decision is informed by the scope statement — the honesty controlling the architecture.
4. **The battery's own regression.** A pull request weakens the elevation's expiry check ("cached for the session, faster"). The CI's battery runs — and the `elevation-expiry-enforced` scenario fails (the post-expiry attempt succeeds; the count is wrong). The PR cannot merge: the control's proof is in CI, and the regression is red *before* the incident. The scenario is 06-10's immune-system story, one boundary up — the battery guarding the battery's own machinery.

## 11. Common Mistakes

- **Testing only the honest path.** The distributed suite that never kills a process, never duplicates a frame, never lies — the happy path is 20% of the battery, and the season's controls are the other 80%: the battery that skips the attacks has proven nothing about the system's actual claim (reliability under failure).
- **Conflating the replay classes.** The test that treats the in-window replay as an attack (asserting refusal where the honest answer is the *replay*) mis-tests the machinery: the window's job is retries. The two tables, two threats distinction is the test's correctness — get it backwards and the poison replay's real defense goes unasserted.
- **The reconstructed frame.** The replay test that builds a "similar" frame instead of capturing the wire's actual bytes: the fidelity matters (the real frame carries the real digests, the real correlation — the reconstruction may differ and the test proves the wrong thing). The capture-and-reinject discipline is the attack's honesty.
- **Claiming Byzantine tolerance.** The README that says "fault-tolerant" without the scope statement: the claim that overshoots the proof (crash + malicious ≠ Byzantine) is the vulnerability — the team that believes it builds three "redundant" vendors and calls it done. The metadata's `fault_classes_inherited` is the control against the oversell.
- **The wall-clock battery.** The scenario with `sleep(2)`-based attacks and assertions: the distributed flake generator (the OS's jitter vs. the sleep). The causal triggers (the death at the Nth call; the capture at the message boundary) keep the battery reproducible — the same determinism contract as the harness, now the attacks' own discipline.

## 12. Security Implications

1. **The battery is the boundary's security proof.** Chapters 02–08 *built* controls; the battery *proves* them — and the proof's shape (scripted, reproducible, in CI) is the only acceptable answer to "is the distributed system safe?" The twelve scenarios map the tree; the tree is the attack surface; the green run is the receipt.
2. **The two-record doctrine is the battery's anchor — and the adversary's target.** Every closing check joins our records with the independent ones (the fleet's, the board's, the vendor's shared chain): the adversary who can forge one side must defeat the join (the digest disagreement) or the chain's own hash (the verification failure). The two-record lie scenario attacks exactly this — and the merge's disagreement metric is the doctrine's alarm, watched in CI like every other number.
3. **The trust machinery's lifecycle is attackable at every stage.** The card (the overclaim, the change), the token (the over-ask), the elevation (the expiry's abuse), the claim (the lie), the ledger (the poisoning) — each stage's control is a scenario, and the *composition* (the full walk) proves the stages compose: the lying claim meets the priced hop AND the two-record check AND the cross-check AND the ledger — the defense in depth, asserted as a path, not as isolated layers.
4. **The honest scope statement is a security control.** The system that claims more than it proves builds on the gap (the Byzantine oversell); the metadata's inheritance note keeps the team's mental model honest — and the honest model is the one that asks for Season 08's machinery where it is actually needed, instead of trusting a tolerance that was never built.

## 13. Performance Considerations

- **The battery's suite-time is the harness's discipline**: fourteen subprocess scenarios in seconds (the loopback, the causal waits, the seeded scripts) — the `make test` that proves the distributed season's controls stays inside CI time. The battery's cost curve is why the determinism contract's fourth rule exists: reproducible *and* fast, or the CI quietly stops running the battery.
- **The attacks' costs are the controls' receipts**: the replay (microseconds of audit), the crash (the restart's seconds, bounded by the budget), the cross-check (one specialist's run — the expensive one, policy-filtered). The eval's `battery_cost` line item prices the security per incident: the honest accounting that keeps the controls funded.
- **The lying-vendor pair doubles the scenario count honestly** (the honest twin isolates the layers' behavior): the battery's discipline pays the extra runtime for the isolation — the pair's diff is the claim-verification machinery's *own* behavior, separated from the transport noise.
- **The reproducibility gate multiplies the suite by k** — and the causal-equivalence check makes the multiplication cheap (the stories are compared structurally, not re-timed): the k-fold battery is the trust in the trust-proof, at 3× the seconds, not 3× the doubt.

## 14. Engineering Trade-offs

| Decision | Left | right |
|---|---|---|
| The replay tests | capture-and-reinject (fidelity) | reconstructed frames (the wrong proof) |
| The scope statement | proven vs. inherited (the metadata) | the unqualified "fault-tolerant" (the oversell) |
| The crash injection | causal triggers (reproducible) | sleeps (the distributed flake) |
| The lying-vendor fixture | the honest twin beside it (isolation) | the lie alone (the layers conflated with noise) |
| The gate order | battery before eval (the invalidation rule) | eval first (measuring a broken system) |

## 15. Official References

- **PCM: A Proof-Carrying Message Protocol** (arXiv 2610.39109, verified 2026-12-28): the claim-verification gap the peer branch's scenarios assert against — the channel authenticates, the claim does not; the layers' costs and residues.
- **Byzantine Fault-Tolerant Multi-Agent System for Healthcare** (arXiv 2512.17913, verified 2026-12-28): the BFT frame applied to LLM agents — the honest ceiling's literature anchor (the tolerance this season inherits).
- **Lamport, Shostak & Pease, "The Byzantine Generals Problem" (1982, ACM TOPLAS)** — **(canonical)**: the faulty-general model; the ⌊(N−1)/3⌋ bound; the lineage the scope statement honors.
- **Season 07 lessons 07-02..07-08** (repo): every attacked machinery, cited per branch.
- **Season 06 lesson 06-10** (repo): the battery discipline this chapter extends — the assertion shape, the two-record anchor, the immune-system doctrine.

## 16. Practical Exercises

The full set is in `exercises/exercise-07-09.md`: script the delivery branch's four (the capture-and-reinject discipline); the process branch's four (the hostile crash window's causal trigger); the peer branch's six (the full walk, the pair's isolation); and the tree-extension exercise — find the missing leaf (the season's own 06-10 precedent: the missing seam, scripted and added).

## 17. Knowledge Review

1. The tree's three branches — name each leaf's target, control, and forensic record.
2. The honest-replay distinction: why is the in-window replay's *asserted outcome* the honest replay, and which defense does the poison replay exercise?
3. The crash window's hostile variant: what does the attacker's *chosen* timing meet, and which number is the proof?
4. The lying vendor's full walk: the five assertions in order (the price, the alarm, the cross-check, the verdict, the ledger) — and what the honest twin isolates.
5. The Byzantine ceiling: what is proven, what is inherited, and why is the scope statement itself a control?
6. The battery's runtime discipline: the causal triggers, the capture-and-reinject, the reproducibility gate — and the fourth rule each protects.
7. The two-gate order, one boundary up: why does the battery precede the eval, and what does the order protect?

## 18. Chapter Examination

Section A (5 points each):

1. The replay test asserts the *honest replay* in-window and the *refusal* past it. Name the two structures, and the test that conflates them proves what instead?
2. A stakeholder reads "fault-tolerant multi-agent system" in a vendor deck. Give the battery's honest question, and the answer the metadata gives.

Section B (15 points):

3. Script the two-record lie end to end: the vendor's action record, the fleet's contradiction, the merge's join, the alarm's metric — then state the forensic pair the postmortem reads, and the doctrine the scenario completes.

*(The full quiz for this chapter is `assessments/season-07/quizzes/quiz-07-09.md`; the key is in `answer-keys/`.)*
