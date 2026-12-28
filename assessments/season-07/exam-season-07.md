# Season 07 Examination — Distributed Agents & Trust Boundaries

**Season:** 07 — Distributed Agents & Trust Boundaries · **Total points:** 100 · **Pass:** ≥ 80 · **Est. time:** 3 hours (in-class) + the take-home

> **Student instructions**
>
> - This exam is **closed-book** for Sections A–C: no lessons, notes, AI assistants, or answer keys. Section D is a take-home practical (you may use your code, the repo, and the season's lessons; not the answer key). Section E is design — answer from the doctrine, with reasons.
> - Write answers in your own words. Precision beats volume.
> - The exam covers all twelve chapters. Point values per section are fixed; allocate accordingly (A ≈ 25 min · B ≈ 40 min · C ≈ 40 min · D ≈ take-home · E ≈ 25 min).

---

## Section A — Conceptual Knowledge (20 points, 1 point each)

Answer each in one or two sentences.

1. The five takings — name any three, with their payback contracts.
2. The seam audit's headline finding.
3. Why is exactly-once *delivery* a myth — and what replaces it?
4. EOF as a value vs. the reset as an exception: the caller's two different decisions.
5. The three disciplines of cross-trust authorization.
6. The anti-lattice: name two of its four members.
7. The crash window's hazard point and the write-ahead's two records.
8. "The process is the lock" — one sentence on what it means.
9. The epoch's two roles (the write's response and the read's annotation).
10. The concurrent-supersession tiebreak: what is the outcome, and where does the resolution live?
11. The split-brain defense's structural rule.
12. The merge's order source — and what the timestamps are for.
13. The heartbeat's tolerance bands: what does miss-1 earn, and why is killing-on-miss a self-inflicted wound?
14. The law's inversion across the trust boundary — state it.
15. The card's pin: what does the changed card trigger, and why is the re-pin a review?
16. The three claim-verification layers, in order — and the residue.
17. The poison replay: why does the dedupe window not defend, and what does?
18. The battery's honest scope: two fault classes proven, one inherited — and why is the statement a control?
19. The learning loop's gate: why does a learned change carry a *battery* leg?
20. The reconciliation's claim: the same fields, plus the boundary's — what does the field-for-field test prove?

## Section B — Technical Depth (20 points, 2.5 points each)

Answer each in 4–8 sentences.

21. Walk the double-delivery resolution end to end: the layers' responses, the ledger's items, the fleet's count — and the poison-replay variant (past the window): what changes, what holds.

22. The crash-mid-write scenario: the three records, the hostile timing, the recovery's two-source verdict — and why the arbiter must be the fleet, not the restarting process.

23. The concurrent supersession across two processes: the epochs' serialization, both entries landing, the visible conflict, and the arbitration's resolution in the lineage — with the 06-08 detector reused client-side.

24. The vendor's lying claim: the full walk (the price → the alarm → the cross-check → the ledger) — and the honest twin's path through the same layers (what the pair isolates).

25. The elevation's forensic chain: the four linked records, and the question the join answers — why is the authorization's audit a join, not a log review?

26. The merged chain's construction: the two-level verification, the citation sources, and the interleaved-arrival honest limit (the two fixes, and when each is right).

27. The two-quarter learning simulation: what the ledger converges to (the honest and the lazy vendor), what the refuted arbitration teaches, and why the curation excludes the lucky.

28. The Byzantine ceiling: what "raising the cost" means concretely (two mechanisms and their priced attacks), and what "tolerance" would require that the season does not build.

## Section C — Code Comprehension (20 points)

Read the excerpt from the season's receiver and answer all parts.

```python
def process(self, message_id: str, execute, *, now: float) -> dict:
    # 1. the terminal table: the PERSISTENT defense
    if message_id in self._terminal:
        return {"status": "replayed", "result": self._terminal[message_id]}
    # 2. the dedupe window: the EPHEMERAL defense
    if self._in_window(message_id, now):
        return {"status": "in-flight"}
    # 3. fresh: execute exactly once, record, answer
    self._record_window(message_id, now)
    result = execute()
    self._terminal[message_id] = result
    return {"status": "executed", "result": result}
```

29. (7 pts) A teammate proposes swapping layers 1 and 2 (window first). Script the poison replay under both orders and state the outcome of each — then name the rule the correct order encodes (the persistent layer's position).

30. (6 pts) The `_terminal` in the project *is* the audit chain's records (07-03's economy). An adversary deletes a terminal record to force a re-execution. Name the two independent detections that fire, and the doctrine they compose.

31. (7 pts) The `in-flight` answer (layer 2) has no result. Explain why the timing makes a result impossible, what the sender's ladder does with the answer, and what the *concurrent-duplicate* case would do if layer 2 were removed (the second handler's execution — the double-write).

## Section D — Take-Home Practical (30 points)

Build, test, and document the **trust-boundary integration** on the season's machinery (the project's substrate or your own):

1. **(10 pts)** The vendor, deployed: the loopback process (the honest note stated), the card flow (fetch → validate → pin, with the changed-card refusal scripted), the computed mint (the greedy card's ceiling asserted), and the header channel (no identity in any payload — grep-tested).

2. **(10 pts)** The claim walk, as the pair: the honest vendor's claim through the three layers (price earned, check agrees, cross-check confirms, factor rises) and the lying vendor's (the alarm, the disagreement, the discount) — the pair's diff asserted as the machinery's isolation.

3. **(10 pts)** The elevation, end to end: the over-ask, the consent's deliverable (with the pattern history and the calibration context), the elevated action, the expiry's per-call enforcement (the post-expiry 403 audited), and the forensic join ("who authorized this?" answered from the four linked records).

**Grading:** all-or-nothing per part on assertions passing + the deliverable's completeness; a failing assertion with an honest documented finding earns half.

## Section E — Architecture and Design (10 points)

32. The capstone design question. A production team proposes the **cross-organization incident-response consortium**: three companies' agents (mutual-aid fleet diagnostics, shared over each other's trust boundaries), a shared incident board, and a human escalation path that crosses the consortium. Answer with the season's doctrine:

- (a) The topology and the boards: how many boards, whose, and the split-brain rule applied to the consortium's "shared" state (3 pts)
- (b) The three vendors' contracts: the cards, the mints, the pricing ladders — and what the *consortium* adds that the single-vendor season did not build (the Byzantine question raised by three principals) (3 pts)
- (c) The authorization's shape: the delegations' narrowing across *two* trust boundaries (ours → the consortium → theirs), the elevations' direction, and the audits' joins (2 pts)
- (d) The honest scope statement for the consortium's README: what the battery proves with three principals and what it inherits (2 pts)

---

*Season 07 of the MCP & Agentic AI Engineering Academy. The answer key is instructor material: `assessments/season-07/answer-keys/exam-season-07-key.md`. If you score below 80, work through `assessments/season-07/remediation-season-07.md` before retaking.*
