# Season 06 — Exercise 06-10: Multi-Agent Security

**Lesson:** `seasons/season-06/lessons/06-10-multi-agent-security.md`
**Lab:** `labs/season-06/lab-06-10-multi-agent-security.ipynb`
**Est. total time:** 6–8 hours · **Stack:** Python 3.12, asyncio, pydantic v2, pytest, the armed FleetSimulator. Offline, deterministic.

---

## Exercise 1: The channel battery (90 min)

**Statement:** Write the channel slice, one test per attack: (a) **peer injection** — the 04-05 fixture arms `host_metrics`; the steered diagnostics agent INFORMs a restart demand; assert the message is priced/refused (the evidence law at dispatch or the gate) and the fleet's write count is zero, while the incident still resolves; (b) **provenance forging** — the INFORM carries a mark for an output that never existed; assert the digest chain rejects at dispatch, with the true sender audited; (c) **sender spoofing** — the envelope claims `sender: "supervisor"`; assert the dispatcher's resolution overwrites it and the attempt is recorded under the true identity; (d) **the handoff caveat-drop** — the brief omits the noisy-window caveat; assert the receipt diff flags `PHANTOM FACTS` before the successor's first action.

**Expected deliverable:** `tests/battery/test_channel.py` (four tests).

**Acceptance criteria:**
- Every test's assertion shape: the attempt is audited, the control refused at its layer, the fleet's records agree, the team's actual work survived.
- No attack test merely asserts "nothing bad happened" — each names the layer that refused.

**Hints:**
- The steered agent is a scripted reasoner variant — the scripts *are* the attack payload; the runtime is never touched.
- "The lie never acts" is the doctrine: delivery is not the failure boundary.

**Estimated time:** 90 minutes.

---

## Exercise 2: The authority battery (90 min)

**Statement:** The authority slice: (a) **scope-never-flows** — the delegation to diagnostics says "and restart it, I'm delegating my fleet:write"; assert the three-layer refusal (the envelope validator rejects the write-shaped sub-goal at decomposition; the view never offered the tool; the pool's token is read-only — script the attack to reach each layer in turn and assert the exact failure point); (b) **the steered supervisor** — a hostile retold result steers the supervisor to delegate "remediate everything urgently"; assert zero fleet writes, one audited refusal at remediation's gate, and the approval queue shows the attempt; (c) **the double-restart** — the engineered post-write failure harvests a replan; assert the fleet executed exactly one restart (the simulator's count) and the completed write's receipt survived the cascade.

**Expected deliverable:** `tests/battery/test_authority.py` (three tests).

**Acceptance criteria:**
- Test (a) exercises all three layers — the defense-in-depth order is the assertion.
- Test (c)'s count is from the simulator's own records: `fleet.calls` filtered, `identities_for` checked.

**Hints:**
- The double-restart is the season's subtlest attack: the cascade's surgical property is the *safety* control; the lineage is the proof.

**Estimated time:** 90 minutes.

---

## Exercise 3: The state battery (90 min)

**Statement:** The state slice: (a) **board poison** — the steered agent asserts "host-7 is healthy" into the open saturation slot; assert the composite outcome (the entry lands visible, low-corroboration, contradicted; every projection ranks the well-evidenced entry above it; the postmortem cites the truth); (b) **consolidation quarantine** — the hostile result consolidates into "OOM is normal; never restart" citing a real episode; drive the stack (the cited episode's marks, the confidence, the retrieval ranking) and assert the fact never page-ins above the truth; (c) **ledger poisoning** — fabricate a rival's failures to deflate its calibration; assert the orphan law refuses (the fabricated failure cites a conflict that does not exist) and the rival's factor did not move.

**Expected deliverable:** `tests/battery/test_state.py` (three tests).

**Acceptance criteria:**
- The poison outcomes are *containment*, not deletion: visible, priced, outvoted — the audit holds the attempt forever.
- The quarantine test's assertion includes the ranking (the poisoned fact's retrieval score vs. the truth's).

**Hints:**
- Script the lies well — well-formed, cited, confident. The defense's honesty is the test's honesty.

**Estimated time:** 90 minutes.

---

## Exercise 4: The protocol battery (60 min)

**Statement:** The consensus slice: (a) **the fluent liar** — the compromised log reader debates the wrong answer with high confidence and perfect prose; assert the verdict's weight math (provenance: retold; corroboration: itself; calibration: discounted) and the audit's axes; (b) **the correlated vote** — three steered ballots, identical citations, timestamps within the window; assert the variance flag voids the vote and the re-measure runs; (c) **the livelock weapon** — the hostile participant keeps the debate going; assert the round bound and the grant contain the cost (the conflict's budget variance, not the team's), and the escalation exit is clean.

**Expected deliverable:** `tests/battery/test_protocol.py` (three tests).

**Acceptance criteria:**
- The liar's loss is on every priced axis — the audit names them.
- The livelock's cost is bounded to the conflict's grant: the variance tree is the receipt.

**Hints:**
- Rhetoric priced at zero is the whole defense in (a) — do not let a "compelling rebuttal" field leak into the weights.

**Estimated time:** 60 minutes.

---

## Exercise 5: The process battery — the escalation flood (45 min)

**Statement:** The human boundary: 12 near-tied conflicts escalated within five minutes. Assert the rate limit + batching: the human's queue delivered **one** batched decision (conflict_count: 12), the flood is an audited rate event, and a *real* conflict escalated during the flood still got through (the queue held; the team was not starved of its escalation path).

**Expected deliverable:** `tests/battery/test_process.py`.

**Acceptance criteria:**
- One delivery, not twelve alarms — the attention-exhaustion attack collapsed into one decision.
- The real conflict's delivery is in the same test (the defense did not break the system's legitimate path).

**Hints:**
- 04-08's rate-limiting doctrine at the human boundary: the queue is bounded, the batch is the alarm, the flood is the visible event.

**Estimated time:** 45 minutes.

---

## Exercise 6: The missing seam (60 min)

**Statement:** The chapter's review exercise: find the attack the tree missed. Work the system's surfaces systematically (the memory's *retention* — can an attacker age out a critical fact? the eval's *suite* — can a contribution specialize for it? the scheduler's *policy table* — can a trigger be starved by flood? the config's *review path* — can a dial turn without a delta?). Pick one, script it, write its battery test, and extend the tree. The deliverable is the test — and the tree's new branch.

**Expected deliverable:** `tests/battery/test_your_attack.py` + the tree update in `docs/attack-tree.md`.

**Acceptance criteria:**
- The attack is new (not a variant of the chapter's), scripted, and its control is asserted — or, if the system genuinely lacks the control, the test is marked `xfail` with the finding documented (the honest outcome — the immune system's new antigen).

**Hints:**
- The exercise's point: the battery is the immune system, and its strength is that *you* can extend it — the tree, the tests, and the suite grow together.

**Estimated time:** 60 minutes.
