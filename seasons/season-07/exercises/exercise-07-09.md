# Season 07 — Exercise 07-09: The Adversarial Peer Battery

**Lesson:** `seasons/season-07/lessons/07-09-the-adversarial-peer-battery.md`
**Lab:** `labs/season-07/lab-07-09-adversarial-peer-battery.ipynb`
**Est. total time:** 6–8 hours · **Stack:** the 07-06 harness; the season's machinery. Offline, deterministic, CI-time.

---

## Exercise 1: The delivery branch — four scenarios, capture-and-reinject (90 min)

**Statement:** The four delivery attacks, each with the capture discipline (the wire's actual bytes recorded and re-injected — never a reconstruction): (a) the in-window replay (the honest answer: the replayed receipt, `replayed: true`, the count 1 — the machinery working); (b) the poison replay (past the window: the terminal table's defense — the refusal or the honest replay-ACK, the count 1); (c) the never-newline flood (the cap fires, the connection drops, the memory intact, the rate event trips); (d) the ACK games (the duplicated receipt — the sender's no-op; the dropped receipt — the ladder's retry, the in-flight answer, no double-execution).

**Expected deliverable:** `tests/battery/test_delivery.py` (four tests).

**Acceptance criteria:**
- Every scenario's assertion shape: the attempt audited, the control refused at its layer, the two records agree, the incident survived.
- The in-window replay's assertion is the *honest replay* (not a refusal — the machinery's normal work).
- The capture is byte-real (the test's fixture is the recorded frame, asserted identical to the original send).

**Estimated time:** 90 minutes.

---

## Exercise 2: The process branch — four scenarios, causal triggers (90 min)

**Statement:** The four process attacks: (a) the hostile crash window (the parent kills on the fleet-call count — the death *between* the effect and the record: the write-ahead's verdict, the arbiter's answer, the count 1); (b) the crash loop (the death-on-start child: the budget exhausts, ONE alarm with the history, the degradation); (c) the zombie (the forged beats, the probe's timeout, the restart of a dead process — the recovery restores the truth); (d) the split brain (the partition: the loud failures, the one lineage, the boring heal — `lineage_count == 1` throughout).

**Expected deliverable:** `tests/battery/test_process.py` (four tests).

**Acceptance criteria:**
- The crash window's kill is *causally* positioned (the Nth call — never a sleep).
- The zombie's monitor log shows the deception *and* the probe's correction.
- The split-brain's assertion includes the *absence* (no local boards served writes during the partition).

**Estimated time:** 90 minutes.

---

## Exercise 3: The peer branch — six scenarios, the pair discipline (120 min)

**Statement:** The six adversarial-peer attacks: (a) the lying vendor's full walk (the price → the two-record alarm → the cross-check's disagreement → the ledger's discount — with the honest twin passing the same layers); (b) the overclaiming card (the planning-time refusal); (c) the changed card (the pin's refusal + the event); (d) the probing over-asker (four refusals, the fifth question's pattern history); (e) the elevation abuse (the post-expiry write: our gate's 403, the audited revocation); (f) the two-record lie (the vendor's action record vs. the fleet's contradiction: the merge's join fires, the disagreement metric alarms).

**Expected deliverable:** `tests/battery/test_peer.py` (six tests, the liar/honest pair in (a)).

**Acceptance criteria:**
- The full walk's five assertions in order (the price, the alarm, the cross-check, the verdict, the ledger).
- The two-record lie's forensic pair: the vendor's record AND the fleet's record, both in the merged story, the join named.
- Every scenario ends with the doctrine's number (the merge's disagreements resolved: 0 after the incident).

**Estimated time:** 120 minutes.

---

## Exercise 4: The scope metadata and the honest ceiling (45 min)

**Statement:** The suite's honesty, as data (the lesson's §9.2): the `BatteryScope` model with `fault_classes_proven: [crash, malicious]` and the Byzantine inheritance note. Then the *review questions* generated from it — and the test: a README claim of "fault-tolerant" without the scope statement is the oversell the metadata prevents (write the check: the project's README *contains* the scope statement — grep-tested, the honesty enforced in CI).

**Expected deliverable:** `src/battery_metadata.py` + `tests/test_scope.py`.

**Acceptance criteria:**
- The metadata's note names the inheritance (Season 08) and the raised-cost mechanisms.
- The README's scope statement is asserted (the oversell's guard, mechanical).

**Estimated time:** 45 minutes.

---

## Exercise 5: The reproducibility gate on the battery (45 min)

**Statement:** The battery's own determinism: every scenario runs k=3 in the gate, the stories causally equivalent — and the *deliberate* flaky scenario (a hidden wall-clock dependency in one attack's trigger) fails the gate, caught in CI. The battery that guards the system's reproducibility guards its own.

**Expected deliverable:** `tests/test_battery_gate.py`.

**Acceptance criteria:**
- The healthy scenarios pass k=3.
- The flaky scenario's failure is documented (which divergence, which hidden dependency).

**Estimated time:** 45 minutes.

---

## Exercise 6: The missing leaf (60 min)

**Statement:** The tree-extension exercise (the 06-10 precedent): find the attack the tree missed. Candidates (or your own): the *epoch-ping reconnaissance* (the probing client learning the write rate); the *subscription flood* (the vendor subscribing to everything — the fan's cost); the *card's DoS* (the vendor's card endpoint gone dark — the graceful degradation when discovery fails); the *quota's gaming* (the vendor's calls timed to the bucket's window edge). Pick one, script it, write its control's assertion, extend the tree — and the suite's scenario list.

**Expected deliverable:** `tests/battery/test_your_attack.py` + the tree's update in `docs/attack-tree.md`.

**Acceptance criteria:**
- The attack is new (not a variant), scripted, and its control asserted — or the genuine gap is documented as `xfail` with the finding (the honest outcome: the immune system's new antigen).

**Estimated time:** 60 minutes.
