# Answer Key — Quiz 06-04

**Chapter:** 06-04 Shared State and the Blackboard · **Total:** 100 points · **Pass:** ≥ 80
**Lesson:** `seasons/season-06/lessons/06-04-shared-state-and-the-blackboard.md`

---

## Section A — Multiple Choice (5 points each)

### Q1 — Correct: B

**Why:** The fit test: the supervisor coordinates *work* (a decomposable goal, directed sub-goals, an aggregation); the blackboard coordinates *facts* (opportunistic contributions to one evolving picture, discovered interleavings, no authorable dependency graph). **Trap:** A describes the supervisor's fit; C/D are unrelated to the choice.
**Lesson:** 06-04 §4.1.

### Q2 — Correct: B

**Why:** Evolution by linked replacement: the refined measurement is a new entry with `supersedes` pointing at the coarse one; `current()` derives the view by folding out superseded entries. The history lives forever — "what did we believe at 14:02?" is a replay, and any current fact walks its lineage to the original tool output. **Trap:** C is the shared-dict behavior — deletion kills the history and the postmortem with it.
**Lesson:** 06-04 §4.2, §4.3 (rule 2).

### Q3 — Correct: B

**Why:** Conflicts are data, not exceptions: both entries stand, both carry evidence, and the slot's view shows both with confidences — visible to every reader and to the arbitration (06-08), which resolves it as another board event (an entry superseding both, citing both). **Trap:** A is the silent last-write-wins — arbitrary, unaudited, exactly the failure the typed store exists to prevent; D forbids the topology's normal output (independent verification *means* disagreement sometimes).
**Lesson:** 06-04 §4.3 (rule 3).

### Q4 — Correct: B

**Why:** In-process asyncio does not preempt inside a section — the lock defends against `await` points, so the real invariant is *no awaits inside sections*: a lock held across a model or tool call is the category error (the exercise's stress test tears the state under exactly that). **Trap:** D invites the "asyncio is single-threaded, no lock needed" fallacy — the single thread *yields* at awaits, and that is the interleaving.
**Lesson:** 06-04 §4.3 (rule 1), §11.

### Q5 — Correct: B

**Why:** Deterministic given (board, policy) — the tests assert exact orderings and the eval grades whole schedules; audited — every scheduling decision appends to the chain ("who decided?" extends to the invisible hand); terminating — quiescence as a fold over triggers, the difference between a system that finishes and a space heater. **Trap:** C is the anti-pattern ("agents decide when to contribute" — the vibes scheduler, §11's failure).
**Lesson:** 06-04 §4.4.

### Q6 — Correct: B

**Why:** The board only grows (append-only) while each reader's window is fixed: the projection (slot selection, newest-first, budget truncation, marks intact) is 05-09's manager turned outward. The reader needs the *current, relevant* slice; the *complete* history is the audit chain's business — completeness in the reasoner's context is unpayable and mostly irrelevant. **Lesson:** 06-04 §4.5.

---

## Section B — Short Answer (15 points each)

### Q7 — Reference answer

**The lineage:** e1 `saturation: host-7 disk 96%` (diagnostics, evidence `[tool:host_metrics digest@1]`) → e3 `saturation: host-7 disk 96.4%` (measured again, higher precision; `e3.supersedes = e1`; evidence `[tool:host_metrics digest@2]`) → the current view folds out e1 and shows e3; both remain in storage, linked. **"What did we believe at 14:02?"** — replay the entries with `at ≤ 14:02`: the view at that moment contained e1 (the 96% entry) — the belief is reconstructible from the board's own history, not from anyone's memory. **"Why did it change?"** — e3's record: who asserted it (the resolved identity), on what evidence (the digest chain to the second tool output), and its `supersedes` link to e1. The change is an *auditable event* with a cause, a measurement, and a citation — "the measurement was refined" is a fact the chain proves, not a mystery the postmortem guesses at. (The naive dict answers neither: the overwritten field erases the belief, and no record names the changer or the evidence.)

**Grading guide:** 15 pts — the lineage walked with links (6); the at-time belief answered as a replay (4); the change answered from the new entry's fields (5).
**Lesson:** 06-04 §4.2, §10.3.

### Q8 — Reference answer

**The alignment:** slot ownership and token scopes are the same doctrine applied at two layers — authority over shared state (the board's owned slots) must agree with authority over the world (the token's scopes): the remediation agent's token carries `fleet:write` *and* the `remediation_status` slot names remediation as its owner; the battery asserts both sides of the agreement. **The attack:** the steered diagnostics agent asserts `remediation_status: restarted` into the board to close the incident early (read-only token, but the slot is where the write *would* land if the board were the path). **The stop:** `BoardWriteRefused` — the slot's owners list does not include diagnostics; the refusal is loud and audited (the attempt is a chain record with the resolved writer identity). **Why the alignment matters both ways:** a token without slot ownership cannot launder its write through the board (the attack above), and slot ownership without the token cannot exist by construction (the builder issues tokens and slots from the same config — 06-11's invariant, previewed) — either mismatch would be an escalation path, so the battery asserts the *pair*.

**Grading guide:** 15 pts — the alignment stated as one doctrine/two layers (5); the attack scripted concretely (5); the refusal + audit outcome (3); the both-directions point (2).
**Lesson:** 06-04 §4.2 (rule 4), §12.2.

### Q9 — Reference answer

**The evidence chain** (the entries with identity, evidence, confidence, and `supersedes` links — plus the audit chain of every write and scheduling decision) provides the *truth about what happened*: who asserted what, on what tool output, when, and what it replaced. It answers the forensic questions: "who concluded what, when, on what evidence?" and "why did the log reader act at 14:03?" (the scheduler's chain record). **The current-view cache** (`current()` — the derived fold over un-retracted, un-superseded entries) provides the *working picture*: the slice readers and the scheduler see, computed, deterministic, testable. It answers the operational questions: "what is the incident's state right now?" and "which entries should this projection show?" **The sentence's point:** the naive shared-dict is *only* a cache with no chain — it answers the operational questions badly (no lineage, no identity) and the forensic questions not at all. Keeping the chain as the primary structure and the view as a *derived* fold is what makes every forensic question mechanical: the cache can be recomputed from the chain at any time; the chain can never be reconstructed from the cache.

**Grading guide:** 15 pts — the chain's provision + its questions (5); the cache's provision + its questions (5); the dict's failure and the derived-fold's primacy (5).
**Lesson:** 06-04 §4.6, §11.

---

## Section C — Code Comprehension (25 points)

### Q10 — Reference answer

**(a) — 8 pts:** It anticipates 06-07's *recency* factor (the working-set heuristic from 05-09's strategies): newest entries first keeps the projection filled with the freshest state — the same exponential-decay intuition, implemented as sort order here. The trade: recency bias can drop *old but load-bearing* facts (an early OOM-evidence entry superseded in the reader's attention by newer, noisier entries) — the long-range dependency failure of truncation that 05-09 named. (The projection mitigates it structurally: the supersession lineage means "old but current" entries still rank by their `at` — but a slot the reader did not request is invisible, which is why the slot selection is a policy, not an implementation detail.)

**(b) — 8 pts:** Silent truncation is indistinguishable from completeness: the reader's context would show three saturation entries with no indication a fourth existed — and the reasoning would proceed on an unknown-partial picture (the same failure as the unaudited budget breach). The named truncation makes the loss *in-band*: the reader (and every reviewer of its transcript) sees "… projection truncated at budget" and can react — request a wider budget, narrow the slots, or treat the missing entries as an explicit unknown. It is the difference between "bounded and honest" and "bounded and lying by omission" — the same discipline that made 05-09's deflation a visible event.

**(c) — 9 pts:** The recompute's correctness argument: `read` is a function of (entries, slots, budget) evaluated at the moment of the call — a reader sees *all writes up to its read, none after*, because the board and the read share one event-loop turn (no awaits inside `current()`'s fold), so the freshness guarantee is exact, not eventual. A cached view breaks this: a write between the cache's build and the read makes the reader reason on stale state — the staleness the messages-vs-board split was supposed to eliminate (06-03 §4.6's cache-drift point). The cache is safe only if invalidation is *synchronous with the write path* (the write invalidates the cache inside the same lock section — the board's own lock guarantees it), i.e., when the cache is a pure memo of the fold invalidated at every mutation, never a separately-managed copy. Even then, the recompute is O(entries-in-slot) microseconds — the cache buys nothing until the board is large, which is 06-07's honest-scale note.

**Grading guide:** (a) 8 — recency + the trade (the long-range loss). (b) 8 — in-band visibility vs lying-by-omission, with the 05-09 parallel. (c) 9 — the freshness guarantee (all-writes-to-the-read) + the synchronous-invalidation condition.
**Lesson:** 06-04 §4.5, §7; 06-07 §4.2.
