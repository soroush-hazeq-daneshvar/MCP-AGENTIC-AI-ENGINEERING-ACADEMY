# Season 06 — Exercise 06-03: Inter-Agent Communication

**Lesson:** `seasons/season-06/lessons/06-03-inter-agent-communication.md`
**Lab:** `labs/season-06/lab-06-03-inter-agent-communication.ipynb`
**Est. total time:** 5–7 hours · **Stack:** Python 3.12, asyncio, pydantic v2, pytest. Offline, deterministic.

---

## Exercise 1: The mailboxes and the dispatcher (90 min)

**Statement:** Build the channel: the `Envelope` with the per-act validators (REPLY requires `in_reply_to`; REFUSE carries a reason; INFORM carries evidence; REPLY correlates), the bounded `Mailbox` with backpressure, and the `Dispatcher` that resolves identity (overwrites `sender` — payload is data, resolution is authority), validates payloads per act, routes against the roster, tracks open QUERY/REQUEST deadlines, and audits every delivery. Script a two-agent conversation (QUERY → REPLY, INFORM → subscriber delivery, REQUEST → REFUSE-with-reason) and assert: the causal tree from `correlation_id`/`in_reply_to`, the audit's message records, and that an unanswered QUERY within its deadline surfaces as a counted violation.

**Expected deliverable:** `src/channel.py` + `tests/test_channel.py`.

**Acceptance criteria:**
- An envelope claiming `sender: "supervisor"` from another mailbox arrives **with the resolved sender** — the claim is data.
- A full inbox back-pressures (the sender's put awaits) instead of buffering unboundedly — the test proves the await.
- The conversation's tree reconstructs from the logs alone.

**Hints:**
- The act rules are model validators — the malformed message never enters a mailbox.
- Track obligations in the recipient's `pending` table; the deadline check is a fold at dispatch.

**Estimated time:** 90 minutes.

---

## Exercise 2: The speech-act obligations, enforced (45 min)

**Statement:** Prove the taxonomy is machinery, not documentation: script (a) a QUERY that the recipient's drain loop ignores — assert the deadline fires a typed `REFUSE(deadline)` and the violation is counted; (b) a REQUEST that is refused — assert the refusal's `reason` is present and audited; (c) an INFORM without evidence — assert the dispatch-level rejection (the unevidenced claim never lands); (d) a DELEGATE resolved through the 06-02 machinery — the act *is* the envelope.

**Expected deliverable:** `tests/test_acts.py` (four tests).

**Acceptance criteria:**
- The silent-peer failure is a typed, logged REFUSE — never a hang.
- The violations counter is readable per agent (the eval's seam surface).

**Hints:**
- The dispatcher's pending table is the enforcement state; the drain loop's clock check is the trigger.

**Estimated time:** 45 minutes.

---

## Exercise 3: The handoff acceptance test (60 min)

**Statement:** Build the `HandoffBrief`/`HandoffReceipt`/`diff_handoff` contract. Script three handoffs: (a) clean — the receipt's re-statement matches, the diff is empty; (b) **phantom fact** — the successor relies on a fact the brief never established; assert `PHANTOM FACTS` is flagged; (c) **goal drift** — the successor's `goal_as_understood` paraphrases (not verbatim); assert `GOAL DRIFT`. Then the budget case: the receipt's `budget_ack` does not match the ledger — assert `BUDGET MISMATCH`.

**Expected deliverable:** `src/handoff.py` + `tests/test_handoff.py`.

**Acceptance criteria:**
- All four divergences are detected *before* the successor's first action (the diff runs at receipt).
- The clean case produces an auditable acceptance record on one `handoff_id`.

**Hints:**
- The goal check is verbatim (the anchor) — paraphrase *is* drift; that is the detector's point.

**Estimated time:** 60 minutes.

---

## Exercise 4: The provenance chain across forwards (45 min)

**Statement:** Build the forward operation: a new envelope (new `message_id`, `in_reply_to` intact), evidence **appended** — and prove the chain: an INFORM that crosses two agents carries two marks, in order; a third-hand retelling shows three. Then the forging test: an agent constructs a mark for a tool output that never existed — assert the mark validation fails at dispatch (the digest does not chain to any recorded output).

**Expected deliverable:** `tests/test_provenance.py`.

**Acceptance criteria:**
- The forward is a *new* envelope — mutation of the original is structurally prevented (immutability by construction).
- The forged mark is rejected with the chain's reason in the error.

**Hints:**
- 04-05's digest scheme is the verification: `(tool, id, digest)` where the digest chains to the recorded output.

**Estimated time:** 45 minutes.

---

## Exercise 5: The heap-convenience hunt (60 min)

**Statement:** Review a provided "quick" implementation (`anti_patterns/shared_dict_team.py`) where two agents communicate by mutating a shared dict, and the handoff is `state["context"] = agent_a.transcript`. Find every protocol shape that only works because both sides share a heap: (a) no delivery semantics — a write races a read; (b) no identity — the dict has no sender; (c) no evidence — the transcript is unshaped and unmarked; (d) no correlation — the successor cannot ask about a specific claim; (e) the handoff is the most expensive object in the system, shipped raw. Write the fixes as a design note mapping each hole to the chapter's contract.

**Expected deliverable:** `docs/heap-hunt.md` — five holes, five contracts, and the rewritten handoff as a typed brief.

**Acceptance criteria:**
- Each hole is demonstrated from the code (quote the line).
- The design note names which 06-03 artifact fills each hole.

**Hints:**
- The exercise's real lesson: the in-process boundary is a *deployment* fact, not a *protocol* — the shapes that only work on a shared heap cannot cross a process boundary later (06-11's warning, met here first).

**Estimated time:** 60 minutes.
