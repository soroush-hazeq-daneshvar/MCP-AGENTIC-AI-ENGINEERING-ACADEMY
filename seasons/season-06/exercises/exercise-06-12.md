# Season 06 — Exercise 06-12: The Manifesto

**Lesson:** `seasons/season-06/lessons/06-12-the-manifesto-multi-agent-systems-in-production.md`
**Lab:** — (this chapter has no notebook; the exercise set is its lab)
**Est. total time:** 4–5 hours · **Stack:** the season project (`seasons/season-06/season-project/fleet-response-team/`), its three commands, its reports.

---

## Exercise 1: The twelve-question checklist, answered with artifacts (90 min)

**Statement:** Answer the production checklist against the season project, in writing: all twelve questions, each "yes" carrying its **artifact** (the file to open, the test to run, the report to read). Run the three commands to generate the artifacts; open three of them at random and verify they say what your answer claims (the spot-check discipline — a reviewer will do exactly this).

**Expected deliverable:** `docs/production-checklist.md` — twelve rows: question, answer, artifact, spot-check result.

**Acceptance criteria:**
- No "yes" without an artifact path.
- The three spot-checks are documented with what you actually found (not what you expected).
- Any question that answers "no" honestly carries its finding and its remediation (the honest checklist beats the rubber stamp).

**Hints:**
- The checklist's discipline is the artifact column — a "yes" without a thing someone can open is a hope.

**Estimated time:** 90 minutes.

---

## Exercise 2: The framework evaluation (60 min)

**Statement:** Take one real multi-agent framework (from the season's verified citations — e.g., the AutoGen or MetaGPT *libraries*, studied but never installed this season) and ask it the twelve questions. Answer each honestly from its documentation: what does it expose (typed schemas? the delegation's shape? the records' ownership? the dials' config?) and what does it hide? Produce the verdict per the doctrine: not "never" — but "not without the seams visible"; list the specific seams you would have to build anyway, and compare that work to the season's.

**Expected deliverable:** `docs/framework-evaluation.md`.

**Acceptance criteria:**
- Every answer cites the framework's own documentation (the evaluation is evidence-based, not tribal).
- The hidden-seams list maps each gap to the season's chapter that builds it.
- The final verdict is a procurement decision with reasons — not a slogan in either direction.

**Hints:**
- The doctrine's operational form: *show me the envelope's schema, the marks' chain, the bounds' config, the records' two chains, the report's deltas.* A framework that answers all twelve has stopped hiding — and is then a library of patterns you already own.

**Estimated time:** 60 minutes.

---

## Exercise 3: The decay review — a scripted quarter (60 min)

**Statement:** Simulate a quarter of operation: three seeded regressions land in the codebase over "time" (a weight table quietly changed; a queue bound loosened; a handoff field dropped). Your only instrument: the metrics map (the lesson's §8.2) and the baseline report. Run the decay review: regenerate the report at each "quarterly" checkpoint and read the deltas — which doctrine's decay signal fired, for which regression? Write the review as the engineering document it would be: the finding, the metric that caught it, the root cause, the fix, and the battery/suite extension that makes the regression permanently visible.

**Expected deliverable:** `docs/quarterly-review.md` (three findings) + the extended tests.

**Acceptance criteria:**
- Each regression is caught by its doctrine's signal (weights → the conflict resolution's trajectory; the queue bound → the rate/variance family; the handoff field → the seam family).
- Each finding's fix is verified by the report delta (the metric returned to baseline).
- The battery/suite extension for at least one finding is written (the immune system grew).

**Hints:**
- The doctrines are not posters; they are the maintenance schedule — this exercise is the schedule, run once.

**Estimated time:** 60 minutes.

---

## Exercise 4: The doctrine essay — one law, defended (45 min)

**Statement:** Pick the doctrine you are *least* convinced by (typed seams, evidence law, bounded coordination, total records, measured change) and argue against it honestly: the strongest case for the cheaper alternative (the vibe channel, the trust-everything team, the unbounded debate, the single record, the demo-as-evidence). Then answer your own argument using only the season's receipts (the attack that succeeds, the failure category from Cemri et al., the metric that decays). The essay's rule: your counter-case must be *good* — strong enough that a smart teammate would make it — and the answer must cite artifacts, not assert taste.

**Expected deliverable:** `docs/doctrine-essay.md` (~800 words).

**Acceptance criteria:**
- The counter-case is genuinely strong (no strawmen — the graders will know).
- Every rebuttal cites a chapter's proof, an attack, or a metric.
- The essay ends with the honest residual: what your doctrine *costs*, accepted (the trade-off table row, named).

**Hints:**
- The exercise is the manifesto's own test: doctrine that cannot survive its strongest counter-case is dogma; the season's doctrines survive because their receipts are reproducible.

**Estimated time:** 45 minutes.

---

## Exercise 5: The Season 07 inheritance note (30 min)

**Statement:** Write the hand-off: the four honest limits (distribution, adversarial trust boundaries, learning beyond calibration, scale), each as an inheritance note — what exists (the protocol-shaped contracts, the two-record doctrine, the calibration ledger, the seam interfaces), what is missing (the process boundary's delivery semantics, the attestation machinery, the training-side safety, the indexes), and what Season 07's first chapter on each subject inherits directly. The note's discipline: no limit is an embarrassment; each is a *planned* boundary with its assets listed.

**Expected deliverable:** `docs/season-07-inheritance.md`.

**Acceptance criteria:**
- All four limits have their assets and their gaps.
- The inheritance claims are checkable (the contract/file that Season 07's chapter starts from).

**Hints:**
- The academy's own doctrine applied to itself: the handoff *is* the typed seam — this note is the brief, and Season 07 will write the receipt.

**Estimated time:** 30 minutes.
