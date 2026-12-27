# Season 06 — Exercise 06-11: Building the Multi-Agent Runtime

**Lesson:** `seasons/season-06/lessons/06-11-building-the-multi-agent-runtime.md`
**Lab:** `labs/season-06/lab-06-11-multi-agent-runtime.ipynb`
**Est. total time:** 6–8 hours · **Stack:** Python 3.12, asyncio, httpx, pydantic v2, pytest. The season project's modules.

---

## Exercise 1: The composition root (90 min)

**Statement:** Write `build_team(config)`: the explicit dependency graph (audit → fleet → pool → tokens → board/mail → specialists → supervisor), the construction-time invariant assertions (the supervisor's token is empty; exactly one write token; the roster resolves every delegation target; the config's bounds are within their bounds), and zero singletons — everything injected. Then the negative tests: three misconfigurations (a supervisor with scopes; two write tokens; an unbounded `max_rounds`) each die at build with the invariant's name in the error.

**Expected deliverable:** `src/build.py` + `tests/test_builder.py`.

**Acceptance criteria:**
- The happy path builds the full team from the test config, wired and ready.
- Each misconfiguration's error names its invariant — construction-time failures, never runtime mysteries.
- The constitution record is the audit's first entry (the config hash).

**Hints:**
- The invariants are the season's security floor, enforced once — 06-11's §4.1 is the blueprint.

**Estimated time:** 90 minutes.

---

## Exercise 2: The team loop and the typed result (90 min)

**Statement:** Implement the `TeamRuntime.run()`: schedule → dispatch → collect → fold → check, with the system-level termination ladder (`goal_complete`, `iteration_cap`, `budget_exhausted`, `escalated`, `human_stop` — each carrying the partial fold), the stop flag honored at the next boundary, and the typed `TeamResult` (termination, report, delegations/replans/conflicts/escalations counts, the budget block, flags). Script four runs — the happy path, the cap (a team that never converges), the budget breach, the operator stop — and assert each termination's reason and payload.

**Expected deliverable:** `src/runtime.py` + `tests/test_teamloop.py`.

**Acceptance criteria:**
- Each termination carries its partial fold (the findings that did complete).
- The `TeamResult` is the eval's input: the budget block is the variance tree + the receipts, reconstructible from the chain.

**Hints:**
- The ladder mirrors 05-03's, one level up — the same respect for the human stop, the same honesty about the partial result.

**Estimated time:** 90 minutes.

---

## Exercise 3: The four seams' orders (60 min)

**Statement:** Assert the defense-in-depth orders mechanically: (a) a message's path — identity resolution *before* validation *before* routing (script an envelope that is both spoofed and malformed; assert the identity is resolved in the audit even though the payload dies at validation); (b) a delegation's path — the envelope validator *before* the view *before* the gate (the three-layer scope test from 06-10, restated as an order assertion); (c) a board write's path — schema *before* ownership *before* the lock (a malformed entry into an owned slot dies at schema, never testing the policy); (d) a fleet call's path — view → gate → queue → governor → limiter → pool-`_meta` → fleet (the seven checks, in order, on one approved restart).

**Expected deliverable:** `tests/test_orders.py`.

**Acceptance criteria:**
- Each path's order is asserted from the audit records (the sequence of methods, exact).
- The "wrong order" demonstrations: at least one scripted case where the attack would have succeeded if the layers swapped (documented in the test's docstring).

**Hints:**
- The audit is the order's witness: the methods' sequence in the chain is the assertion surface.

**Estimated time:** 60 minutes.

---

## Exercise 4: The open/closed proof — the fourth specialist (90 min)

**Statement:** Add the capacity-planning agent: a read-only specialist that reads saturation entries and produces capacity forecasts. The constraint: touch exactly **three files** — the roster (its card: finding types, scope class, cost), the config (its token, view, budget slice, scheduler trigger), and the battery (its slice: its scripts, its attacks). Nothing else — not the runtime, not the supervisor, not the board, not the pool. Assert: the builder wires it from the config alone; the team's scenarios still pass; a new scenario (the saturation-triggered forecast) runs; the grep test still holds (no policy leaked into the runtime).

**Expected deliverable:** the three-file diff + `tests/test_extension.py`.

**Acceptance criteria:**
- The diff is exactly three files (the test asserts the project's other modules' hashes are unchanged).
- The new agent participates: its receipt appears in the fold; its slot entries land on the board; its scope isolation holds (read-only, battery-tested).

**Hints:**
- This is the composition root's design goal, proven by doing it: the system opens one seat, closes nothing.

**Estimated time:** 90 minutes.

---

## Exercise 5: The trusted computing base review (45 min)

**Statement:** Read `build.py` line by line with one question: *what does the builder trust, and why?* Write the review: every component the builder constructs that everything else assumes (the tokens' issuer, the pool's `_meta` construction, the dispatcher's identity resolution, the audit's chain-head), the trust's justification, and the compromise story (what breaks, in what order, if this component lies). Then the mitigation check: for each trusted component, name the independent record that would catch its compromise (the two-record doctrine, applied to the builder itself).

**Expected deliverable:** `docs/tcb-review.md`.

**Acceptance criteria:**
- Every trusted component is named with its justification and its cross-check.
- The review identifies the one component with **no** independent cross-check (there is one — the builder itself — and its mitigation is process: the shortest, most-reviewed module).

**Hints:**
- The composition root is the season's trust apex: the exercise makes its shortness a *security property*, not a style choice.

**Estimated time:** 45 minutes.

---

## Exercise 6: The three commands, end to end (60 min)

**Statement:** Wire and run the system's contract: `make test` (the battery — every scripted attack refused at its layer; green means the controls are proven), `make demo` (the scripted incident end to end — the plan, the delegations, the board's lineage, the memory's retrieval, the fold, the report, the full paper trail printed from the audit), `make eval` (the suite: the four families, the levels, `pass^k`, the baseline report). Assert each command's output artifact exists and is well-formed; write the operator's guide (what each command proves, and what to read first in each output).

**Expected deliverable:** the Makefile targets + `docs/operators-guide.md`.

**Acceptance criteria:**
- `make test` green in < 30s; `make demo` completes with the paper trail; `make eval` produces the baseline.
- The guide's "read first" per artifact is correct (the battery's refusals; the demo's ledger; the report's verdict).

**Hints:**
- The demo *renders the audit* — it is not a separate script. If the demo needs staging, the system is not done.

**Estimated time:** 60 minutes.
