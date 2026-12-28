# Season 07 — Exercise 07-01: The Process Boundary

**Lesson:** `seasons/season-07/lessons/07-01-the-process-boundary.md`
**Lab:** — (this chapter has no notebook; the exercise set is its lab)
**Est. total time:** 5–7 hours · **Stack:** Python 3.12, pydantic v2, pytest; the Season 06 project's code (read, not run). Offline.

---

## Exercise 1: The Boundary Audit — run against the Season 06 code (90 min)

**Statement:** Produce the season's design document (the §6 template): the seven-section audit, *run against the actual Season 06 project* (`seasons/season-06/season-project/fleet-response-team/`). For each of the seven seams (mailbox, dispatcher-identity, board, pool, delegation, chain, escalation): quote the line of code that carries the in-process assumption, name the boundary fact that breaks it (07-01's five takings), cite the Season 06 contract that pays it back, and classify it — already-protocol-shaped / needs-machinery / needs-redesign. Then extend the provided `SEASON06_SEAMS` table (`audit.py`, the lesson's §9.1) to all seven rows and run `headline()` — the assertion that *nothing needs redesign* must pass.

**Expected deliverable:** `docs/boundary-audit.md` (the seven sections) + `src/audit.py` (the completed table) + `tests/test_audit.py` (the headline assertion green).

**Acceptance criteria:**
- Every seam's assumption cites a real line from the Season 06 code (file + line, quoted).
- The seven classifications match the lesson's §4.2 findings (the escalation is shaped; the rest need machinery; zero need redesign).
- `headline(seams)` passes its own assertion.

**Hints:**
- The mailbox: `channel.py`'s `Mailbox.put` — the `asyncio.Queue` is the heap.
- The chain: `substrate.py`'s `AuditChain.append` — one writer, one order, `verify()` local.
- The escalation: `consensus.py`'s `Escalation` payload — a message shape already.

**Estimated time:** 90 minutes.

---

## Exercise 2: The five takings, mapped (45 min)

**Statement:** For each of the five takings (delivery, liveness, time, state, trust): write one paragraph naming (a) the in-process freebie the Season 06 code enjoyed, (b) the boundary's replacement fact, and (c) the payback contract — with the *specific Season 06 artifact* (the field, the class, the method) that provides it. Example shape for delivery: "`await put()` completes and cannot duplicate → at-least-once delivery means duplicates → `Envelope.message_id` (channel.py) is the dedupe key."

**Expected deliverable:** `docs/five-takings.md` — five rows, each with the code citation.

**Acceptance criteria:**
- All five, each with a real artifact citation (not the lesson's generic name).
- The trust row names the opacity discipline's *specific* mechanism (the card-as-interface, not "we were careful").

**Estimated time:** 45 minutes.

---

## Exercise 3: The exactly-once meeting (45 min)

**Statement:** Write the roleplay, as a document: a stakeholder demands "exactly-once delivery" on the delegation channel. Answer in four parts: (1) why exactly-once *delivery* cannot exist (the ack-can-always-be-lost argument, drawn); (2) what replaces it (at-least-once + idempotence + the result replay — the exactly-once *effect*); (3) the proof you would offer (the double-restart battery test: N deliveries, the fleet's count 1, the fleet's records as the independent count); (4) the message-class table (the honest scope: which classes get the full machinery, which get at-most-once, and why).

**Expected deliverable:** `docs/exactly-once.md` (~600 words + the table).

**Acceptance criteria:**
- The drawing (the ack-lost scenario) is explicit — sequence, not prose.
- The table covers at least 4 message classes with the semantics + one-sentence defense each.

**Estimated time:** 45 minutes.

---

## Exercise 4: The determinism contract's flake detector (60 min)

**Statement:** Implement `causal_pass_k` (the lesson's §9.2) and prove it: build a scripted multi-event scenario (seeded ordering; three "processes" simulated as coroutines with seeded yields), run it k=3, and assert the causal logs are equivalent. Then break it *deliberately*: introduce a wall-clock dependency (a decision keyed on `time.monotonic()` rather than the seed) and watch the gate fail. Write the finding: which assertion style absorbed the OS jitter and which did not.

**Expected deliverable:** `src/determinism.py` + `tests/test_determinism.py` (the pass and the deliberate-fail both asserted).

**Acceptance criteria:**
- The healthy scenario passes k=3 with identical causal logs.
- The wall-clock-broken scenario fails the gate — and the test documents *which* divergence the gate caught.

**Hints:**
- The causal log is the link-ordered event list (what cited what), never timestamps.
- `asyncio.sleep` with seeded durations; the OS still adds jitter — that is the *point*.

**Estimated time:** 60 minutes.

---

## Exercise 5: The trust-boundary classification (45 min)

**Statement:** Five proposed peers, each classified process-boundary or trust-boundary — with the law stated for each (bound-ours vs. verify-theirs) and the specific control that changes kind at the trust boundary: (a) the diagnostics specialist, moved to its own process; (b) the same specialist, deployed on another team's host under their ops; (c) a vendor's diagnostics agent over HTTP, their code, their token; (d) an open-source agent we self-host but did not write; (e) our own specialist, remotely operated by a third-party MSP.

**Expected deliverable:** `docs/peer-classification.md` — five rows: peer, boundary class, the law, the changed control.

**Acceptance criteria:**
- (d) is the interesting one: name both readings (their code, our deployment — the supply-chain question) and state which control each reading demands (the attestation vs. the gate).
- (e) names the *human* trust question (the operator's identity as a control surface).

**Estimated time:** 45 minutes.

---

## Exercise 6 (stretch): The seam-classification, inverted (60 min)

**Statement:** The anti-exercise: find a *hypothetical* Season 06 design change that WOULD require redesign across the boundary. Example candidates (or your own): a board built on in-place mutation (no supersession); an audit chain with per-agent local clocks as the ordering; an envelope carrying a Python object reference (not a serialized payload). Pick one, write the change, and show the audit's classification flips to needs-redesign — then state the repair (which Season 06 design property, added back, unflips it).

**Expected deliverable:** `docs/the-inverted-audit.md` — the hypothetical, the flipped classification, the repair.

**Acceptance criteria:**
- The hypothetical is a *plausible* shortcut someone would actually take.
- The repair names the Season 06 doctrine it restores (the lineage, the links, the value-typed envelopes).

**Estimated time:** 60 minutes.
