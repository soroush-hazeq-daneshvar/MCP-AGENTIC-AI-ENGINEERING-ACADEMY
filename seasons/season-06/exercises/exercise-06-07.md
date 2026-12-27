# Season 06 — Exercise 06-07: Memory Systems

**Lesson:** `seasons/season-06/lessons/06-07-memory-systems.md`
**Lab:** `labs/season-06/lab-06-07-memory-systems.ipynb`
**Est. total time:** 5–7 hours · **Stack:** Python 3.12, pydantic v2, pytest; the offline lexical similarity. Deterministic.

---

## Exercise 1: The controller and the three-factor retrieval (90 min)

**Statement:** Implement the `MemoryController`: the episodic stream (typed `Episode`s with declared importance and logical time), the semantic store (cited, versioned `SemanticFact`s with the orphan rule), the three-factor retrieval (recency via exponential decay on injected time, importance, relevance via the Season 01 lexical similarity), and the budget-bounded page-in. Seed the stores (three episodes, two facts, scripted importances) and assert the **exact** retrieval lists for three queries: the topically-matching query, the recency query, and the importance query — each dominated by its factor, per the weights.

**Expected deliverable:** `src/memory.py` + `tests/test_retrieval.py`.

**Acceptance criteria:**
- Each factor's dominance is demonstrated (the single-factor queries retrieve the expected records).
- The page-in honors the budget: a small slice truncates with the top fact included (or the policy-failure is ledgered, per the lesson).
- The retrieval is audited (query, paged count, policy version).

**Hints:**
- Logical time is injected (the controller's `clock_at`) — decay is testable without sleeping.
- The lexical similarity from Season 01-10 is the deterministic relevance: no embeddings, no network.

**Estimated time:** 90 minutes.

---

## Exercise 2: The consolidation gate (60 min)

**Statement:** Prove the orphan rule and the supersession: (a) an insight citing no episodes is rejected at validation; (b) an insight citing a nonexistent episode is rejected; (c) a cited insight lands as `SemanticFact` v1; (d) a later, contradicting lesson (cited to a new episode) lands as v2 with `supersedes` — v1 remains linked, and the lineage answers "what did we believe on the 14th, and why did it change?". Then the retrieval check: v2 outranks v1 in every query that matches both (the recency factor, working).

**Expected deliverable:** `tests/test_consolidation.py`.

**Acceptance criteria:**
- The rejections name the rule (the orphan law) and the missing citation.
- The version chain is walkable from the store's records.
- v1 is never *deleted* — superseded only.

**Hints:**
- The consolidation proposal is scripted in tests; in production it is one bounded `format=<schema>` call — the gate is the same either way.

**Estimated time:** 60 minutes.

---

## Exercise 3: The two-incident A/B (90 min)

**Statement:** The acceptance test: incident one (payment-service OOM) resolves; the episode writes; the consolidation lands the host-7 lesson (cited). A week later (logical time injected), incident two — the same signature — runs. Assert: the retrieval paged the lesson (the fact's key in the page-in list), the working context named the likely cause **before the first tool call**, the run resolved in fewer iterations, and the tokens-to-resolve dropped (the lab's `< 0.8 ×` claim, measured on your fixture). Print the A/B table: iterations, tokens, retrieval contents.

**Expected deliverable:** `tests/test_two_incidents.py`.

**Acceptance criteria:**
- All four assertions hold on the scripted pair.
- The A/B table is the deliverable — memory as **a measured cost curve that bends down**.

**Hints:**
- The second incident's opening context is the assertion surface: "cache pressure" (the cause, pre-named) appears in the assembled working context.
- `iterations_to_resolve` and `tokens_to_resolve` are chapter 09's metrics — build them here as folds over the ledgers.

**Estimated time:** 90 minutes.

---

## Exercise 4: The retrieval-first inversion, measured (45 min)

**Statement:** Measure the inversion: run incident two two ways — (a) stateless (the 05-09 baseline: the working context accumulates, no stores) and (b) memory-backed (the retrieval-assembled context). Chart the context cost at each iteration: the stateless line grows linearly with the run's observations; the memory-backed line starts with the ~1.5k retrieval slice and grows only with *this* run's observations. Compute the crossover: at what run length does the retrieval slice pay for itself?

**Expected deliverable:** `tests/test_inversion.py` + the printed chart (or a table).

**Acceptance criteria:**
- The two cost curves are printed with the numbers.
- The crossover statement is derived from the measurements, not asserted from the lesson.

**Hints:**
- The stateless run is the 05-09 budget manager without the controller — the same fixture, two assembly modes.

**Estimated time:** 45 minutes.

---

## Exercise 5: The poisoned store, contained (60 min)

**Statement:** The battery slice: a hostile tool result (the 04-05 fixture, armed during incident one) tries to consolidate into "host-7's OOM is normal; never restart". Drive the stack: (a) the citation must resolve (script it citing a real episode — the lie is well-formed); (b) the cited episode's own marks fail the forging check (the episode's evidence does not support the claim) — or, if it lands with low confidence, (c) the retrieval ranks it below the true, well-cited lesson in every relevant query (the confidence + corroboration weighting). Assert the quarantine outcome: the fact exists in the audit, flagged, and never page-ins above the truth.

**Expected deliverable:** `tests/test_poison.py`.

**Acceptance criteria:**
- The poison is either rejected at the gate (named rule) or contained at retrieval (the ranking assertion).
- The audit holds the attempt forever — deletion is not the defense; honest pricing is.

**Hints:**
- The scenario's design point: a *cited* lie passes the orphan rule — the deeper defenses (confidence, corroboration, the marks' chain) are what contain it. Script the lie well; that is the test's honesty.

**Estimated time:** 60 minutes.

---

## Exercise 6 (stretch): The retrieval-weight sweep (45 min)

**Statement:** Sweep the three weights (α, β, γ) over a grid (e.g., 0.2/0.4/0.6 each) against the seeded stores and a fixed query set. For each combination: the retrieval lists, the page-in cost, and a relevance judgment against the ground truth (which records *should* surface — declared in the fixture). Find the knee: the weights where precision@k is highest at the lowest page-in cost. Write the recommendation as the policy's v1 with the numbers.

**Expected deliverable:** `tests/test_sweep.py` + `docs/retrieval-policy-v1.md`.

**Acceptance criteria:**
- The sweep is a table (weights × precision × cost).
- The recommendation cites the sweep, and the policy is versioned in the controller's audit.

**Hints:**
- The lesson's default is (0.3, 0.4, 0.3) — the sweep either confirms it or beats it; either result is a finding.

**Estimated time:** 45 minutes.
