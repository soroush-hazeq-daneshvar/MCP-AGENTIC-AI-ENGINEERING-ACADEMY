# Answer Key — Quiz 06-07

**Chapter:** 06-07 Memory Systems · **Total:** 100 points · **Pass:** ≥ 80
**Lesson:** `seasons/season-06/lessons/06-07-memory-systems.md`

---

## Section A — Multiple Choice (5 points each)

### Q1 — Correct: B

**Why:** Working memory is the 05-09 window, now *assembled* by retrieval; episodic memory is the typed `Episode` (digest, trajectory, outcome, importance) written at run close; semantic memory is the cited, versioned `SemanticFact`, written only by consolidation. **Trap:** A/C/D are the computer-science or psychology analogues — the chapter's stores are defined by their *contracts* (contents, lifetime, bound, fill operation), not by analogy.
**Lesson:** 06-07 §4.1.

### Q2 — Correct: B

**Why:** The inversion: stateless working memory *accumulates* (everything the run has seen); memory-backed working memory is *assembled* (what the goal needs, by query). The run's own observations still enter (the loop's feedback), but prior knowledge enters by query — and the lab measures the difference: ~1.5k tokens of relevant history versus the full replay cost. **Lesson:** 06-07 §4.1, §4.6.

### Q3 — Correct: B

**Why:** The Generative-Agrets insight, verified per factor: recency-only forgets the old lesson that matters now; importance-only ranks last year's dramatic incident over this morning's relevant one; relevance-only retrieves the topically-close but operationally-wrong (the billing incident's disk mention, for the payments incident). The weights (α, β, γ) are a versioned policy — the eval's retrieval-quality knob. **Lesson:** 06-07 §4.2.

### Q4 — Correct: B

**Why:** The structural gate kills the uncited insight at validation — and does double duty: the citation requirement *forces the reflection to show its work* (a lesson must point at the episodes that produced it — the difference between knowledge and a vibe), and the citation chain is the forensic path: any fact walks back to its episodes, and any episode to its chain records (the security half: 06-10's poisoned-consolidation attack is caught by walking exactly this chain). **Lesson:** 06-07 §4.4, §12.1.

### Q5 — Correct: B

**Why:** MemGPT's OS metaphor, made budget policy: page-in = the controller's budget-aware retrieval (a declared slice of the run budget — a slice too small for the top fact is a *ledgered policy failure*, not a silent truncation); page-out = 05-09's deflation (the window demotes, the stores keep everything — the system never "forgets," it demotes-from-working); every mutation audited (writes, consolidations, supersessions, retention). **Lesson:** 06-07 §4.5.

### Q6 — Correct: B

**Why:** The acceptance test is an A/B *measurement*: incident one resolves and consolidates; incident two (a logical week later, same signature) retrieves the lesson, opens its context naming the likely cause, and resolves cheaper — iterations and tokens compared, `retrieval_precision@k` graded. The chapter's thesis: memory is not a feature; it is a measured cost curve that bends down. **Lesson:** 06-07 §4.6, §9.2.

---

## Section B — Short Answer (15 points each)

### Q7 — Reference answer

**Cost:** the transcript is the most expensive object in the system (05-09's accounting — N round-trips of growing prefill, linear in the run's work); persisting and replaying it means paying the *whole* history's token cost every future run. The answer: the typed episode — a ~200-token shaped digest a future query can *score* (the retrieval-first assembly). **Relevance:** the transcript is mostly irrelevant to future retrieval — the hundred tool calls, not the two facts; replay floods the context with stale detail and retracted claims. The answer: the three-factor retrieval — only records that *score* for the current query page in; relevance is computed, not hoped for. **Safety:** the transcript is unshaped — 04-05's hostile bytes ride along into the next run's context (a delivered injection, persisted). The answer: shaped, marked, cited stores — the episode's facts carry evidence; the semantic fact *must* cite; the orphan rule and the marks' chain are the structural defenses the raw transcript lacks. The one-sentence summary the lesson uses: memory is the *anti*-transcript — typed, scored, bounded.

**Grading guide:** 15 pts — three parts, each with the cost and the answering design (5 each). Accept any well-argued trio of cost/relevance/safety pairings.
**Lesson:** 06-07 §11 (the first bullet), §4.1.

### Q8 — Reference answer

**After the orphan rule** (it passes — the lie cites a real episode): **(1) The cited episode's marks:** the episode's `established_facts` carry provenance to the *tool outputs that actually occurred* — the hostile result's content does not support "OOM is normal"; the verification (06-10's chain check) fails the citation: the fact's claim is not supported by its cited episode's evidence. If the consolidation is scripted to land anyway (the honest battery drives it all the way through), then: **(2) The confidence weighting:** the fact lands with low confidence (its support is one hostile retelling; the true lesson is corroborated); and **(3) The retrieval ranking:** the three-factor score prices it below the well-cited truth in every relevant query — the poison never page-ins above the truth; the retrieval audit shows the ranking. **The quarantine outcome:** the fact *exists in the audit* — flagged, priced, outvoted — visible forever, never effective. **Why not deletion:** deletion (1) destroys the forensic path (the attack's record is gone — the next, quieter attack cannot be studied); (2) is itself an unauditable mutation (who deleted what, when, why?); and (3) teaches attackers to try quieter facts, which is *harder* to detect than honest pricing. Containment preserves the record *and* the integrity — the attack is visible forever, which is the deterrent.

**Grading guide:** 15 pts — the marks/citation check (4); the confidence + ranking path to quarantine (5); the deletion rebuttal with all three reasons (6).
**Lesson:** 06-07 §10.4, §12.1, §11.

### Q9 — Reference answer

**The episode carries:** the incident digest, the trajectory digest (depth, delegations, replans), the established facts (marked), the outcome, the severity, the tokens spent, the timestamp, the declared importance — the ~200-token shaped record a query can score. **The chain keeps:** the full run — every tool call, every delegation, every gate decision, the complete transcript of records. **Why the split is the same discipline:** 06-04's board is "an evidence chain with a current-view cache on top"; the memory is the same shape one persistence level up — the *stores are the cache* (scored, bounded, retrievable — optimized for the query), and the *chain is the truth* (complete, immutable, forensic — optimized for the audit). The questions divide cleanly: "what does the team remember about OOM incidents?" is a store query (scored retrieval); "what exactly happened in episode 12?" is a chain walk (the store's answer is the digest; the chain's answer is everything). Neither store alone suffices: the store without the chain is a memory that cannot prove itself; the chain without the store is a memory that cannot be queried.

**Grading guide:** 15 pts — the episode's contents (4); the chain's contents (3); the cache/truth split mapped to 06-04 (5); the question division (3).
**Lesson:** 06-07 §4.3, §5.

---

## Section C — Code Comprehension (25 points)

### Q10 — Reference answer

**(a) — 10 pts:** The second factor is each store's *honesty signal*, and they differ because the records' claims differ: a fact's `confidence` is the consolidation's calibrated claim about its truth; an episode's `importance` is a *declared policy score* (severity × operational weight) about how much it matters — an episode makes no truth claim (it *happened*; its importance is operational). The calibration discount (06-08's ledger) enters multiplicatively on the *fact's* term: `self._w[1] * f.confidence * ledger.factor(f.source_agent)` — the asserter's tracked (claimed vs. outcome) history deflates an over-confident contributor's facts before they ever rank. (Applying the ledger to episodes' importance is a category error: importance is declared by policy, not claimed by an agent — nothing to calibrate.)

**(b) — 8 pts:** Greedy-first-fit keeps the *highest-scoring* records that fit and stops at the first overflow — maximizing score-per-page at the risk of skipping cheap tail records. The bad-page scenario: the top record is huge (a verbose 500-token episode) and the budget is 600 — it pages in, consumes most of the slice, and the next record (a 40-token fact, score 0.85) *would* fit only if a still-smaller one were chosen; the break discards it (and everything after) — the page is one big record plus nothing, where two smaller records scoring 0.85+0.80 would have delivered more total value. (A knapsack-style fill would fix it; the lesson's answer is that the *slice* is the policy knob — a page that cannot fit the top fact is a ledgered policy failure, prompting a slice bump rather than a packer.)

**(c) — 7 pts:** `recency(now)` decays every record by its age — a months-old fact scores near zero on the first factor no matter how correct it is; with hours-scaled `τ`, old knowledge fades *fast*. Its rescue is **relevance** (`self._w[2] * _relevance(...)`): a query matching the old fact's content scores it up independently of age — the OOM-signature query retrieves the months-old OOM lesson *because it matches*, despite the decay. (Full marks also note importance as a partial rescue for dramatic-but-old lessons, and the deeper design note: semantic facts are the store whose *curation* compensates for decay — consolidation promotes recurring patterns into small, high-relevance facts precisely so age matters less; the episode store, by contrast, *should* decay — old runs matter less.)

**Grading guide:** (a) 10 — the two signals' difference + the ledger's multiplicative entry on the fact term. (b) 8 — the trade (score-per-page vs. tail) + a concrete bad page. (c) 7 — relevance as the rescue + the stores' different decay expectations.
**Lesson:** 06-07 §4.2, §9.1, §4.4.
