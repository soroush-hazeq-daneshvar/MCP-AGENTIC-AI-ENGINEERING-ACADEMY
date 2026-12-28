# Season 07 — Exercise 07-11: The Distributed Team, End to End

**Lesson:** `seasons/season-07/lessons/07-11-the-distributed-team-end-to-end.md`
**Lab:** `labs/season-07/lab-07-11-distributed-team.ipynb`
**Est. total time:** 6–8 hours · **Stack:** the season's whole machinery; the project (`seasons/season-07/season-project/fleet-team-distributed/`). Offline, deterministic.

---

## Exercise 1: The composition root — invariants, broken and whole (60 min)

**Statement:** The distributed root (the lesson's §9.1): the healthy build passes its asserted invariants (the partition, the singular board, the prohibition, the pinned card, the computed mint, the seeds); and the five broken configs each die at build with the invariant named: the two-write-token config; the scoped supervisor; the second board; the changed card (the pin's mismatch); the unseeded process. The build's refusals are the security floor — the tests are the floor's proof.

**Expected deliverable:** `tests/test_root.py` (five refusals + the healthy build).

**Acceptance criteria:**
- Each refusal's message names its invariant.
- The healthy build's *own* assertions are the same checks (assert, not trust).

**Estimated time:** 60 minutes.

---

## Exercise 2: The capstone — read the merged story (75 min)

**Statement:** Run the capstone incident (the lesson's §8.1: the nine timestamps) and *read the merged chain*: for each record in the story, name its process of origin, its citation (what it links to), and its chapter (which machinery produced it). The deliverable is the annotated story — every record accounted for, the merge's order defended link by link.

**Expected deliverable:** `docs/capstone-story.md` (the annotated merged chain) + the test that asserts the story's shape (the nine records, their origins, their links).

**Acceptance criteria:**
- The nine timestamps' records are each annotated (origin + citation + chapter).
- The crash's records (the tombstone, the misses, the rung) and the recovery's (the restart, the re-establishment, the verdict) are in the story.
- The vendor's priced entry and the consent's join are present and linked.

**Estimated time:** 75 minutes.

---

## Exercise 3: The reconciliation — field by field (60 min)

**Statement:** The thesis, executed (the lesson's §9.2): the distributed run's `TeamResult` against the Season 06 baseline — the shared fields asserted equal (the termination, the fold's shape, the fleet's count), the boundary's fields asserted present (the restart flag, the retries, the vendor's priced evidence, the caveats), and the doctrine's number asserted (`chain_merge_disagreements == 0`). Then the drift's detection: a deliberately changed fold shape (a config's tweak) — the reconciliation test *fails*, naming the field — the test's teeth, demonstrated.

**Expected deliverable:** `tests/test_reconciliation.py` (the match + the deliberate drift's failure).

**Acceptance criteria:**
- The shared fields match; the added fields are present; the doctrine's number is 0.
- The deliberate drift is caught (the failing assertion names the field).

**Estimated time:** 60 minutes.

---

## Exercise 4: The second vendor — open/closed, proven (75 min)

**Statement:** The extension (the lesson's §4.6): add "vendor-metrics" — the card flow (the fetch, the pin, the translation table's rows), the mint (the per-party token), the battery slice (the new vendor's scenarios) — and *nothing else*: the module-hash check asserts the untouched files (the runtime, the supervisor, the board, the specialists). Then the three-way conflict (ours 1.0, A's 0.6, B's 0.55): the arbitration's weights decide, the lineage holds all three, and the verdict cites them.

**Expected deliverable:** `tests/test_second_vendor.py` (the module-hash diff + the three-way conflict).

**Acceptance criteria:**
- The changed set is exactly the allowed (the card flow, the mint, the battery).
- The three-way conflict's resolution cites all three entries in the lineage.
- The second vendor's calibration entry starts fresh (their own history — no inheritance from A's).

**Estimated time:** 75 minutes.

---

## Exercise 5: The three commands, distributed (60 min)

**Statement:** Wire and run: `make test` (the unit suite + the multi-process battery + the gate — in CI time; measure and report the suite's wall-clock), `make demo` (the capstone, the merged chain rendered — the records, not a staged transcript), `make eval` (the suite on the distributed team: the four families + the boundary's block, the baseline, the verdict). Write the operator's guide: what each command proves, what to read first (the battery's refusals; the demo's story at t4–t5; the report's boundary block).

**Expected deliverable:** the Makefile targets + `docs/operators-guide-v2.md`.

**Acceptance criteria:**
- The three commands' outputs are the artifacts (the demo's rendering is the merge — asserted).
- The guide's "read first" per artifact is correct.
- The suite's wall-clock is reported (the determinism contract's fourth rule, kept).

**Estimated time:** 60 minutes.

---

## Exercise 6 (stretch): The honest note, everywhere (45 min)

**Statement:** The simulated-adversary design's honesty, enforced: grep-test that every artifact touching the vendor (the README, the demo's banner, the labs' intros, the card's docstring) carries the honest note ("our own process playing another owner"). Then write the deployment note: the three things that change when the stand-in becomes a real other owner (the key management, the TLS, the legal/organizational consent) — the step the honesty prepares for, stated as the production checklist's items.

**Expected deliverable:** `tests/test_honest_note.py` + `docs/real-vendor-deployment.md`.

**Acceptance criteria:**
- The note is present in every vendor-touching artifact (the grep asserts the count).
- The deployment note names the three changes (and cites A3's TLS mandate as one).

**Estimated time:** 45 minutes.
