# Answer Key — Quiz 06-03

**Chapter:** 06-03 Inter-Agent Communication · **Total:** 100 points · **Pass:** ≥ 80
**Lesson:** `seasons/season-06/lessons/06-03-inter-agent-communication.md`

---

## Section A — Multiple Choice (5 points each)

### Q1 — Correct: B

**Why:** The dispatcher resolves the sender from the mailbox the message *came from* and overwrites the payload field — a payload claiming `sender: "supervisor"` is data, not authority. The spoofing attack dies at dispatch, and the attempt is recorded under the true identity. **Trap:** D is too late — post-delivery validation cannot un-deliver a message that already entered a context.
**Lesson:** 06-03 §4.1, §4.3 (rule 3), §12.2.

### Q2 — Correct: B

**Why:** The act's model validator rejects it: an INFORM must carry evidence — an unevidenced claim is exactly the shape of the laundering attack (a steered agent asserting fleet truth with nothing behind it). The 04-05 law, lifted to the inter-agent channel. **Trap:** D would make trust a sender property — the doctrine is structural: *no* sender's unevidenced claims enter, trusted or not.
**Lesson:** 06-03 §4.2 (the act table), §9.1.

### Q3 — Correct: B

**Why:** The mailbox tracks every open QUERY/REQUEST against its deadline; expiry fires a typed `REFUSE(deadline)` and counts the violation. The taxonomy is machinery: the silent-peer failure becomes a typed event, not a hang — and the counter is a per-agent seam metric the eval reads. **Trap:** C is the audit's job (recording), not the enforcement; the enforcement is runtime state.
**Lesson:** 06-03 §4.2, §4.3 (rule 4).

### Q4 — Correct: B

**Why:** In-process, the dispatch is an `await` — it lands or raises, and "exactly-once" is not a meaningful claim where there is no retry. The `message_id` (dup-detection key) is present from day one because chapter 11's process boundary brings at-least-once delivery with it — the design pays the ID cost now so the transport swap needs no protocol change. **Trap:** C claims the guarantee nobody can implement; the honest engineering is at-most-once now, dedupe later.
**Lesson:** 06-03 §4.3 (rule 2).

### Q5 — Correct: B

**Why:** The handoff is lossy *by design* — the brief is a selected, typed summary (the transcript is the most expensive, least relevant, most hostile object in the system). The receipt closes the loop: the successor's re-statement (goal as understood, facts relied on, first action) diffs against the brief; phantom facts and goal drift surface in seconds. **Trap:** A is the naive answer the chapter spends §4.5 refuting — cost, safety (unshaped hostile bytes), and the fact that selection *is* the summary.
**Lesson:** 06-03 §4.5.

### Q6 — Correct: B

**Why:** A2A's core tenet — agents share no memory or internals; everything arrives in a message — adopted in-process deliberately: it keeps the seam honest (a shape that only works because both sides share a heap is not a protocol) and makes the eventual process boundary a deployment change, not a redesign. **Trap:** D inverts the split — the board is the *facts* substrate (06-04), and it exists by explicit design with its own contract, not as a replacement for coordination messages.
**Lesson:** 06-03 §4.6.

---

## Section B — Short Answer (15 points each)

### Q7 — Reference answer

(Any four, with reasons:) `message_id` — duplicate detection and the audit's primary key (a re-delivered message re-executes without it); `sender` — spoofing (resolved, never claimed); `recipient` — misdelivery (registry lookup; unknown = loud protocol error); `correlation_id`/`in_reply_to` — orphans (a REPLY without a live question is mechanically visible; the conversation tree reconstructs from the pair alone); `act` — meaning failures (the recipient's obligations key on it); `payload` — malformed input (per-act pydantic validation at dispatch — malformed never enters a mailbox); `evidence` — laundering (marks chain; forging dies at digest validation); `ts` — ordering/deadline accounting. **Immutability:** forwarding constructs a new envelope (new `message_id`, `in_reply_to` intact, evidence *appended*). Mutation would launder provenance: an agent editing a received envelope's evidence could strip or forge marks while claiming the original's lineage — the marks' chain is trustworthy precisely because envelopes are values, not slots. The new envelope's own audit record is the honest trail; the old one stays untouched.

**Grading guide:** 15 pts — four fields with their failures (8); the immutability mechanism (new envelope, appended marks) and the laundering it prevents (7).
**Lesson:** 06-03 §4.1.

### Q8 — Reference answer

**The detection:** the successor builds its `HandoffReceipt`: `goal_as_understood`, `facts_relied_on` (⊆ the brief's `established`), `first_intended_action`, `budget_ack`. The diff (`diff_handoff`) checks: `facts_relied_on` against `established` — the phantom fact ("the billing-api is unaffected") appears in the receipt but not the brief → `PHANTOM FACTS` fires; `goal_as_understood` against the brief's verbatim `goal` → any paraphrase is `GOAL DRIFT`; the ledger sums against `budget_ack` → `BUDGET MISMATCH`. The check runs at receipt, *before* the successor's first action. **Without the receipt:** the successor proceeds on its phantom fact — the plan targets the wrong scope, the work happens, and the failure surfaces at the fold (the acceptance criterion mismatches), at the eval (the task family fails), or worse, in the postmortem ("why did the remediation skip the billing check?"). The receipt converts a silent context corruption into a seconds-scale, named, pre-action event — the difference between a caught misalignment and a three-chapter-later wrong remediation (Cemri's category 2, caught at the seam).

**Grading guide:** 15 pts — the receipt's fields and the diff's checks (7); the pre-action timing (3); the without-receipt timeline with the late surfacing (5).
**Lesson:** 06-03 §4.5, §10.4.

### Q9 — Reference answer

**The split:** messages (envelopes, acts) carry *coordination* — requests, queries, delegation intent, subscriptions, refusals: point-to-point obligations where the *relationship* matters and the audit must answer "who asked what of whom." The board carries *facts* — the shared picture: saturation entries, OOM evidence, remediation status: one entry, one lineage, every reader current. **Why the split is cheaper for facts:** messages alone pay fan-out (every fact two agents need must be addressed to both — subscription lists become routing tables), redundancy (the same fact retold in N envelopes is N provenance chains to keep consistent), and cache drift (each agent's picture is exactly as stale as its last message). The board centralizes: one write, one chain, N current readers. **What the board pays:** it is shared state, and it inherits shared state's whole bill — the schema contract, the lock discipline, the scheduler policy, bounded projections (reads are budget events), the ownership policy, and the livelock guard (06-04's chapter is the payment). The rule of thumb is not "boards are better" — it is: pay the board's bill only for the facts; keep the obligations in messages.

**Grading guide:** 15 pts — what each carries (5); the three message costs (fan-out, redundancy, drift) (5); the board's inherited bill named (5).
**Lesson:** 06-03 §4.6 (the fork); 06-04 §4.1.

---

## Section C — Code Comprehension (25 points)

### Q10 — Reference answer

**(a) — 10 pts:** `Undeliverable` signals the lost-message failure class made *visible*: the inbox is full and stuck past the block timeout — the message never landed. It raises into the sender's error boundary because the sender is the party who must learn: its dispatch failed, its message did not arrive, and its obligation (the QUERY it asked, the REQUEST it made) is unmet — the sender's own pending-table deadline will fire a typed REFUSE if it does not handle the raise. Dropping the error (or logging it elsewhere) recreates the silent loss: the sender believes it asked; nobody answers; the hang is indistinguishable from a slow peer. The loud path is 06-03's §4.3 rule 5.

**(b) — 10 pts:** The wedge: unbounded queues (or infinite blocking) let a fast producer pile messages onto a slow consumer until memory dies — the "memory leak with a queue's name." This code prevents it structurally: the capacity is finite; a full inbox *back-pressures* the sender (its put awaits the drain) — and if the drain never comes (the consumer is stuck), the `block_timeout` converts the infinite wait into the typed failure. The trade: `block_timeout` balances false `Undeliverable`s under legitimate load spikes (too short) against sender threads held on wedged consumers (too long) — it is the queue's deadline, the same bounded-wait discipline as every other deadline in the season.

**(c) — 5 pts:** Queue *speed* is irrelevant: the wedge is a *rate* mismatch (a producer faster than its consumer), and in-process speed cannot fix a consumer that is stuck on a model call — the bound is the signal, arriving early enough to matter.

**Grading guide:** (a) 10 — the visible-loss point plus the sender's-boundary rationale (the pending-table consequence earns the last points). (b) 10 — the wedge plus the backpressure-as-signal plus the timeout trade. (c) 5 — the rate-mismatch point (any phrasing that rejects "fast means safe").
**Lesson:** 06-03 §4.3 (rules 1, 5), §11.
