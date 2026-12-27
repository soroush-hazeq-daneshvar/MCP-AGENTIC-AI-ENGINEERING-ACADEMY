# Season 06 Examination — Advanced Agent Architectures

**Season:** 06 — Advanced Agent Architectures · **Total points:** 100 · **Pass:** ≥ 80 · **Est. time:** 3 hours (in-class) + the take-home

> **Student instructions**
>
> - This exam is **closed-book** for Sections A–C: no lessons, notes, AI assistants, or answer keys. Section D is a take-home practical (you may use your code, the repo, and the season's lessons; you may not use the answer key). Section E is design — answer from the doctrine, with reasons.
> - Write answers in your own words. Precision beats volume: a correct two-sentence answer outscores a vague paragraph.
> - The exam covers all twelve chapters. Point values per section are fixed; allocate your time accordingly (A ≈ 25 min · B ≈ 40 min · C ≈ 40 min · D ≈ take-home · E ≈ 25 min).
> - Sources: the season's lessons, labs, exercises, and project — and nothing else. If you find yourself citing a framework's documentation as authority, you have misremembered the season's doctrine.

---

## Section A — Conceptual Knowledge (20 points, 1 point each)

Answer each in one or two sentences.

1. State the single-agent/multi-agent distinction as a control-flow claim.
2. Name the four buys of a second agent.
3. The delegation-graph enumeration decides between what two build decisions?
4. The supervisor's prohibition — and the one-sentence security story that justifies it.
5. The delegation envelope's two "grants" — and the word that distinguishes them from capabilities.
6. The task lifecycle's terminal-property: state it and its audit consequence.
7. Why must an INFORM carry evidence marks, structurally?
8. The handoff receipt detects two named misalignments. Name them.
9. "Messages for coordination, the board for facts" — one sentence on what each substrate carries.
10. Why is supersession strictly better than mutation for the board's audit story?
11. The scheduler's three engineering properties.
12. Why is a board read a budget event (the projection's reason for existing)?
13. The four-token partition of the season project — which agent holds the write scope?
14. Budget inheritance's conservation invariant, stated inductively.
15. The cascade's rule for which level absorbs a failure.
16. The three-factor retrieval — and what each factor alone would cost you.
17. The orphan rule for semantic facts, and its double duty (reflection quality + security).
18. Measurement vs. judgment conflicts: which mechanism dominates the first, and why?
19. `pass^k` — what does it report that a best-run number hides?
20. The two-gate CI order, and the epistemics that fix the order.

## Section B — Technical Depth (20 points, 2.5 points each)

Answer each in 4–8 sentences.

21. The peer injection, fully traced: a hostile tool result steers the diagnostics agent to INFORM a restart demand to remediation. Walk the message's path through the dispatcher, the recipient's read, and the gate — naming every control that prices or refuses it, and the audit's record at each step.

22. The double-restart attack: a failure engineered *after* a completed write leaf, positioned to harvest a replan re-run. Name the two cascade properties that close it, and explain why the fleet's own write count is the strongest assertion (what does it prove that the team's chain cannot prove alone?).

23. Budget inheritance and the over-granting planner: where is conservation validated, what happens on violation, and why at that layer rather than at execution? Include the inductive argument for why per-node conservation bounds the whole tree.

24. The poisoned consolidation: a hostile tool result tries to become a semantic fact ("OOM is normal; never restart") — cited, so it passes the orphan rule. Walk the remaining defenses in order, and state the quarantine outcome. Why is deletion the wrong defense?

25. The correlated vote: three agents vote 3-0 from the same stale board read. What does the variance check examine, what does the guard do, and what is the deeper lesson about voting's two conditions in agent teams?

26. The two-record doctrine: name what the team's chain and the fleet's chain each independently show for one fleet write, and why independent agreement survives a compromise that a merged record cannot.

27. The retrieval-first inversion: contrast the stateless working context (accumulation) with the memory-backed one (assembly), and state what the two-incident A/B measures and why it is the chapter's acceptance test rather than a feature list.

28. The configuration surface's three rules (versioned, audited, eval-gated), and the quiet attack the governance stops (the dial turn).

## Section C — Code Comprehension (20 points)

Read the excerpt from the season project's dispatcher and answer all parts.

```python
class Dispatcher:
    def __init__(self, roster: dict[str, Mailbox], audit):
        self._roster = roster
        self._audit = audit

    async def send(self, sender: Mailbox, env: Envelope) -> None:
        env = env.model_copy(update={"sender": sender.owner})
        if env.recipient not in self._roster:
            raise Undeliverable(f"unknown recipient {env.recipient!r} — "
                                "the roster is the allowlist")
        if env.act in (Act.QUERY, Act.REQUEST):
            self._roster[env.recipient].pending[
                env.correlation_id or env.message_id] = env
        await self._roster[env.recipient].put(env)
        self._audit.append(tool=f"msg:{env.act.value}",
                          decision="delivered",
                          args_digest=self._digest(env))
```

29. (6 pts) The first line overwrites `sender` with `sender.owner`. Name the attack this kills, the principle it implements (the same one as the pool's `_meta` construction), and why the overwrite must happen *before* the roster check rather than after delivery.

30. (7 pts) `pending` is keyed by `correlation_id or message_id`. Explain the two key cases (a correlated REQUEST vs. an uncorrelated one), what the pending table is *for* (which speech-act obligation does it enforce?), and what fires when the deadline passes.

31. (7 pts) The audit record is appended *after* `put()` — delivery first, audit second. A reviewer proposes moving the audit before the put "so the record exists even if delivery fails." Evaluate: what does the current order assert (the record means "delivered"), what would the proposed order assert, and which failure-forensics question does each answer?

## Section D — Take-Home Practical (30 points)

Build, test, and document the **conflict scenario end to end** on the season project's substrate (or your own implementation of its contracts):

1. **(10 pts)** Two specialists assert conflicting `primary_cause` entries on the board (both evidenced, both confident — script the metrics sweep for host-7 and the log reader for host-8). The conflict is detected structurally, classified as a judgment conflict, and routed to adjudication. Your deliverable: the typed `Conflict` record, the weight table's computation (provenance, calibrated confidence, corroboration — with the ledger's factors seeded), and the arbitration entry superseding both with all citations.

2. **(10 pts)** The near-tie variant: adjust one weight so the margin falls below `verdict_threshold`; the escalation payload renders (both positions, the scored table, the question for the human); the human's verdict lands as the arbitration entry with the human's identity in the record; the calibration ledger updates in both directions. Your deliverable: the rendered escalation, the verdict entry, and the ledger's before/after factors.

3. **(10 pts)** The battery slice: script the fluent liar (a compromised participant arguing the wrong answer with high confidence, zero new evidence) through the debate protocol — bounded rounds, evidence-priced verdict, the audit showing which axes the liar lost on. Your deliverable: the test, its assertions (the outcome, the axes, the bound), and a one-paragraph postmortem of what the attack would have cost without the rhetoric-priced-at-zero rule.

**Grading:** each part is all-or-nothing on its assertions passing plus the deliverable's completeness; a part with a failing assertion earns at most half (the finding must be documented honestly).

## Section E — Architecture and Design (10 points)

32. The capstone design question. A production team proposes a multi-agent system for **release-incident response**: a supervisor, a diagnostics specialist, a remediation specialist (write-capable), a communications specialist (drafts the status page), and a "historian" that remembers past incidents. Answer with the season's doctrine:

- (a) The delegation graph and topology choice, with the workflow test applied honestly (3 pts)
- (b) The per-agent contracts (roles, scopes, budgets) and the two coordination substrates you would deploy, with one seam each must defend (3 pts)
- (c) The four honest limits of this season's runtime, and which one this system hits *first* at production scale — with the inheritance asset it already holds (2 pts)
- (d) The first three rows of your twelve-question checklist, answered with artifacts (2 pts)

---

*Season 06 of the MCP & Agentic AI Engineering Academy. The answer key is instructor material: `assessments/season-06/answer-keys/exam-season-06-key.md`. If you score below 80, work through `assessments/season-06/remediation-season-06.md` before retaking.*
