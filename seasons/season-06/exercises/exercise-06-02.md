# Season 06 — Exercise 06-02: The Supervisor Pattern

**Lesson:** `seasons/season-06/lessons/06-02-the-supervisor-pattern.md`
**Lab:** `labs/season-06/lab-06-02-the-supervisor-pattern.ipynb`
**Est. total time:** 5–7 hours · **Stack:** Python 3.12, asyncio, pydantic v2, pytest, per-role scripted reasoners. Offline.

---

## Exercise 1: The supervisor, built and proven (90 min)

**Statement:** Implement the supervisor runtime from the lesson's §9 on the per-role ScriptedReasoners: the `Delegation`/`ResultEnvelope`/`TaskPlan` contracts (with the verifiable-verb validator), the DAG-respecting `_delegate_all` under the governor, the task tracker with deadlines and cooperative cancel, and the aggregate fold. Then run the scripted incident (the lab's scenario) and assert: the plan validated (grants sum ≤ budget), the specialists' receipts folded, the audit chain holds every delegation and result.

**Expected deliverable:** `src/supervisor.py` + `tests/test_supervisor.py`.

**Acceptance criteria:**
- A delegation with a vague sub-goal ("look into the logs") is **rejected at validation** — the test proves it.
- An over-granting plan (children sum > node grant) raises before any dispatch.
- The full scripted run completes: `goal_complete`, the folded `SystemAnswer` typed, the chain intact.

**Hints:**
- The sub-goal validator is the specification review — make its error messages name the accepted verbs.
- The tracker's poll is `asyncio.wait_for` against `deadline_ms`; the timeout path and the cancel path are the same code.

**Estimated time:** 90 minutes.

---

## Exercise 2: The prohibition, refuted in code (45 min)

**Statement:** Prove the anti-god-object invariant with tests: (a) the supervisor's registry is empty and its scopes are an empty frozenset; (b) the system still completes the incident scenario; (c) every fleet fact in the final answer's evidence carries a specialist's provenance mark (the supervisor never touched a tool). Then write the attack that the prohibition contains: script a hostile result envelope that steers the supervisor to delegate a write, and assert the remediation specialist's gate refuses it (the wide-view agent steered is the no-authority agent contained).

**Expected deliverable:** `tests/test_prohibition.py`.

**Acceptance criteria:**
- All three positive assertions hold on the scripted run.
- The steered-supervisor attack ends with zero fleet writes and one audited refusal.

**Hints:**
- The lesson's §9.3 is the shape of the test; the §12.1 story is the narrative your docstring should tell.

**Estimated time:** 45 minutes.

---

## Exercise 3: The repair ladder, all four rungs (90 min)

**Statement:** Script four failures, one per rung: (rung 0) an optional sweep delegation fails and the fold absorbs it — the answer's `caveats` names the gap; (rung 1) a leaf failure re-dispatches **once** with the failure context in the envelope (`retries=1`, `predecessor` set) and succeeds; (rung 2) a sub-goal that is structurally wrong (the host does not exist) triggers the replan — the new plan replaces only the broken delegation, and the completed sibling's receipt is **not** re-spent; (rung 3) both re-dispatch and replan fail — the run terminates `escalated` with the partial fold attached. Assert each rung's audit records: the ladder is a tree of tasks, not a flat retry log.

**Expected deliverable:** `tests/test_ladder.py` (one test per rung, each scripted).

**Acceptance criteria:**
- Rung 1's re-dispatch carries the failure context and a `predecessor` link; a third attempt is structurally impossible (`retries` is capped at 1 by the schema).
- Rung 2's replan preserves the completed sibling (assert its receipt appears once in the ledger).
- Rung 3's result carries the partial fold: the findings that did complete, named.

**Hints:**
- The scripted reasoners make each rung deterministic: script the failure, then the success (or the second failure, for rung 3).
- The audit assertions are join-based: `predecessor` and `supersedes` links are the trajectory.

**Estimated time:** 90 minutes.

---

## Exercise 4: The budget ledger, end to end (45 min)

**Statement:** Instrument the run with the receipts: each envelope carries the grant in, each result carries the actual spend out. Fold the ledger: per-specialist receipts, the supervisor's own calls (decompose + fold), the team's net. Then assert the invariants on a three-specialist scripted run: conservation (no specialist spent more than its grant), the supervisor's overhead is metered (its two calls are line items), and the eval-readable variance (`spend/grant`) is within [0.3, 1.0] for every delegation.

**Expected deliverable:** `tests/test_ledger.py` + a printed ledger in the demo.

**Acceptance criteria:**
- A scripted over-spend (a specialist whose script exceeds its grant) is caught by **its own** budget manager — the receipt shows the cap, not the wish.
- The variance fold reads from the chain alone (the test reconstructs it from records, not from runtime state).

**Hints:**
- The receipt is the 06-02 result envelope's `cost_tokens` — the ledger is a fold over envelopes, no extra instrumentation.

**Estimated time:** 45 minutes.

---

## Exercise 5: The capability card, gamed and guarded (60 min)

**Statement:** Implement the roster with capability cards (name, SOP, finding types, scope class, cost profile). Then attack it: (a) a decomposition names a specialist not on the roster — assert the protocol error and its audit; (b) a card claims a finding type the specialist's scripts cannot produce — assert the decomposition-time validation failure; (c) the supervisor's decomposition prompt is rendered **from the cards only** — assert it contains no specialist internals (the opacity property: the card is the interface, like a tool description).

**Expected deliverable:** `tests/test_roster.py`.

**Acceptance criteria:**
- All three attacks are refused loudly (named errors, audited).
- The card-derived prompt contains each specialist's declared finding types and scope class — and nothing else.

**Hints:**
- The A2A study's Agent Card is the shape (verified 2026-12-27); the roster is the naming authority.

**Estimated time:** 60 minutes.
