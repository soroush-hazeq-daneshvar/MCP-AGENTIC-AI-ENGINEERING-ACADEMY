# Season 07 — Exercise 07-06: The Multi-Process Runtime

**Lesson:** `seasons/season-07/lessons/07-06-the-multi-process-runtime.md`
**Lab:** `labs/season-07/lab-07-06-multi-process-runtime.ipynb`
**Est. total time:** 6–8 hours · **Stack:** the season's machinery (07-02..07-05); subprocess, asyncio. Offline, deterministic.

---

## Exercise 1: The topology and its broken invariants (60 min)

**Statement:** Implement the topology (the lesson's §9.1) and break each invariant deliberately: (a) two write tokens (the config's second `fleet:write` — the build refuses, the error names the invariant); (b) the supervisor with scopes (the prohibition, deployed — refused); (c) two board processes (the split-brain rule at *build* time — refused); (d) a process without a seed (the flake generator — refused at build). Then the healthy topology builds, and the invariants' assertions pass — the build-time discipline, both edges.

**Expected deliverable:** `src/topology.py` + `tests/test_topology.py` (four refusals + the healthy build).

**Acceptance criteria:**
- Each refusal names its invariant in the error message.
- The healthy build's asserted invariants are the *same* checks (assert, not trust).

**Estimated time:** 60 minutes.

---

## Exercise 2: The compositions, five seams (90 min)

**Statement:** Wire the five compositions (the lesson's §4.2) and assert each interface: (a) the mailbox over the transport (the 06-03 API — queue, pending, obligations — with the wire underneath: the obligations still close on REPLY across the boundary); (b) the delegation over the ladder (the DAG's `depends_on` respected across the transports' arrival orders); (c) the monitor over the process (the bands' transitions attached to the process handle); (d) the board client over the server (the marked projections, the epochs); (e) the fleet client over the collocated simulator (the `_meta` built at the pool, the token's identity). Each composition's test: the 06-0x test *reused* (the same assertions, the new bottoms).

**Expected deliverable:** `src/compositions.py` + `tests/test_compositions.py`.

**Acceptance criteria:**
- The 06-03 obligations test passes unchanged over the wire (the API survived the composition).
- The 06-02 DAG test passes with the transports' seeded reordering (the semantics made the orders agree where it matters).

**Estimated time:** 90 minutes.

---

## Exercise 3: The merge — links, cycles, and the honest limit (75 min)

**Statement:** Implement the causal merge (the lesson's §9.2) and prove: (a) the causal sort (three processes' chains with cross-citations, merged in link order — the timestamps shuffled deliberately, the merge ignores them); (b) the citation cycle (a fixture's circular references — the merge's assertion fails loudly: a protocol bug, not a hang); (c) the dangling reference (a citation to a deleted record — the verification fails: the two-record doctrine's missing half); and (d) the interleaved-arrival honest limit (two entries with no citation between them — the merge's deterministic tiebreak vs. the partial-order tolerance: *both* implemented, the test states when each is right).

**Expected deliverable:** `src/merge.py` + `tests/test_merge.py`.

**Acceptance criteria:**
- The timestamps' shuffle does not change the merged story (the links are the order).
- The cycle and the dangling each fail with the *named* record (the forensic answer).
- The interleaved case's two policies are both implemented and both asserted.

**Estimated time:** 75 minutes.

---

## Exercise 4: The harness — `wait_for_story` and the gate (60 min)

**Statement:** Build the deterministic harness: `wait_for_story(predicates, deadline)` — the causal poll (the merged chain is queried until the story's facts land; no sleeps); the reproducibility gate (k=3 runs of a seeded multi-process scenario, the stories causally equivalent — and the *deliberate* wall-clock-dependent scenario failing the gate, the flake caught). The harness's discipline: the assertions on the story, never the clock.

**Expected deliverable:** `src/harness.py` + `tests/test_harness.py`.

**Acceptance criteria:**
- The healthy scenario passes the gate k=3.
- The broken scenario (a hidden time dependency) *fails* the gate — and the test documents the divergence it caught.
- No test uses a bare `sleep` for synchronization (grep the suite: the discipline is enforced).

**Estimated time:** 60 minutes.

---

## Exercise 5: The capstone incident, distributed (90 min)

**Statement:** The full run: the topology spawned (board → specialists → supervisor), the goal message on the supervisor's pipe, and the incident executed: the plan, the delegations crossing, the board's epochs advancing, the approved write reaching the fleet, the fold. With the drama: the diagnostics process's scripted death (its `death_on_cue` directive), the supervisor's detection (the bands → the probe → the ladder), the restart, the re-entry's verdict (the terminal record or the arbiter), and the incident *completing* — the `TeamResult` asserted field-for-field against the Season 06 baseline's shared fields (the reconciliation, met here at the runtime level; the full comparison is 07-11's).

**Expected deliverable:** `tests/test_capstone.py`.

**Acceptance criteria:**
- The merged story contains the death (the tombstone, the misses, the rung), the recovery (the restart, the re-establishment, the verdict), and the success (the fold, the count: 1).
- The `TeamResult`'s shared fields match the in-process baseline.
- The run completes in the harness's discipline (no wall-clock waits).

**Estimated time:** 90 minutes.

---

## Exercise 6 (stretch): The direct-call violation (45 min)

**Statement:** The anti-test: a suite that imports the distributed runtime and calls the supervisor's `run()` in-process — and the finding: what it *doesn't* test (the transports, the ladders, the merge — the boundary's whole machinery skipped). Write the comparison: the direct-call suite's green vs. the harness suite's coverage list; the deltas are the discipline's argument. Then the fix: the direct-call test converted to the goal-message form, and the coverage's return.

**Expected deliverable:** `tests/test_direct_call_violation.py` (the demonstration) + `docs/the-interfaces-rule.md` (the finding).

**Acceptance criteria:**
- The demonstration runs *both* suites and lists the machinery the direct call skips.
- The finding states the rule: the tests use the system's own interfaces, or they test a different system.

**Estimated time:** 45 minutes.
