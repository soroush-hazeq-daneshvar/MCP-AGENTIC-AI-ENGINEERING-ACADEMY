# Season 07 — Exercise 07-12: The Second Manifesto

**Lesson:** `seasons/season-07/lessons/07-12-the-second-manifesto.md`
**Lab:** — (this chapter has no notebook; the exercise set is its lab)
**Est. total time:** 4–5 hours · **Stack:** the project (`seasons/season-07/season-project/fleet-team-distributed/`), its three commands, its artifacts.

---

## Exercise 1: The checklist v2, answered with artifacts (90 min)

**Statement:** Answer the sixteen questions (the twelve, extended, plus the four boundary questions) against the project, in writing — every "yes" carrying its **artifact** (the file to open, the test to run, the report to read). Run the three commands to generate the artifacts; spot-check three at random (the reviewer's discipline) and document what you actually found.

**Expected deliverable:** `docs/production-checklist-v2.md` — sixteen rows: question, answer, artifact, spot-check result.

**Acceptance criteria:**
- No "yes" without an artifact path.
- The three spot-checks document the actual findings (not the expectations).
- Any honest "no" carries its finding and its remediation.

**Estimated time:** 90 minutes.

---

## Exercise 2: The platform evaluation, boundary edition (60 min)

**Statement:** Take one real "managed" boundary platform (a message broker, a service mesh, a managed agent runtime — your choice) and ask it the sixteen: show me the delivery semantics per message class; the two tables; the crash window's discipline; the merge's verification; the hop's price; the mint's derivation; the expiry's enforcement; the pattern history; the PR form for the learned change. Answer from the platform's *own documentation* (evidence-based, not tribal), and produce the verdict per the doctrine: the platform that answers has stopped hiding; the one that cannot is a hiding place. Map each gap to the season's chapter that builds it.

**Expected deliverable:** `docs/platform-evaluation-v2.md`.

**Acceptance criteria:**
- Every answer cites the platform's documentation (the page, the quote).
- The gaps' list maps to the chapters (each hidden seam → the built machinery).
- The verdict is a procurement decision with reasons — not a slogan.

**Estimated time:** 60 minutes.

---

## Exercise 3: The decay review — a scripted quarter, distributed (75 min)

**Statement:** Simulate a quarter of distributed operation: three seeded regressions (a codec's rejection rate trending — a peer's misbehaving library; a vendor's quota spiking — their new tool's runaway; a calibration trending down — their honest regression, cross-checked and confirmed) — plus one *deliberate* doctrine violation (a knob moved without a change's entry: the un-audited learning, planted). Your only instruments: the decay map (the lesson's §8.1) and the project's reports. Run the review: which metric caught which regression, and — the finding that matters — *which doctrine decayed* on the planted violation (audited learning; the missing entry is the audit's own absence, detected by the doctrine's habit).

**Expected deliverable:** `docs/quarterly-review-v2.md` (four findings) + the extended test for at least one finding.

**Acceptance criteria:**
- Each regression is caught by its doctrine's signal (the map's row).
- The planted violation is *detected by its absence* (the knob-without-an-entry — the review's sharpest finding).
- The battery/suite extension for one finding is written (the immune system grew).

**Estimated time:** 75 minutes.

---

## Exercise 4: The doctrine essay — one law, defended against yourself (45 min)

**Statement:** Pick the doctrine you are *least* convinced by (of the seven: the wire's contracts, the priced hop, the per-party budgets, the merged truth, audited learning, idempotence-as-design, trust-as-protocol) and argue against it honestly — the strongest case for the cheaper alternative (the untyped wire "for flexibility"; the unpriced marks "they're a reputable vendor"; the direct tuning "we know our system"). Then answer your argument using only the season's receipts (the scenario that fails, the doctrine's attack, the decay metric). The essay's rule: your counter-case must be *good* — strong enough that a smart teammate would make it — and the answer must cite artifacts.

**Expected deliverable:** `docs/doctrine-essay-v2.md` (~800 words).

**Acceptance criteria:**
- The counter-case is genuinely strong (no strawmen).
- Every rebuttal cites a chapter's proof, an attack scenario, or a metric.
- The essay ends with the honest residual cost (the trade-off's row, named).

**Estimated time:** 45 minutes.

---

## Exercise 5: The Season 08 inheritance note (45 min)

**Statement:** The hand-off (the lesson's §4.3): the four limits (geographic latency, Byzantine tolerance, multi-tenant fleets, the weights), each as an inheritance note — the assets it holds (the machinery, the shapes, the disciplines), the gaps (what the season modeled but did not pay), and the chapter it becomes. The note's discipline: every asset is *checkable* (the file, the test, the pattern), and every gap is named without shame (the engineering fact with its plan).

**Expected deliverable:** `docs/season-08-inheritance.md`.

**Acceptance criteria:**
- All four limits have their assets (checkable) and their gaps.
- The weights chapter's note includes the *already-built* doctrine (the gate, the PR form — the inheritance is the discipline, not the drift).

**Estimated time:** 45 minutes.

---

## Exercise 6: The final review — the season, audited by its own doctrine (60 min)

**Statement:** The capstone: run the project's three commands; read the battery's scope metadata (the honest ceiling, in the artifact); read the demo's merged story at the crash's timestamps (t4–t5 — the death and the recovery, told from the records); read the eval's boundary block (the distribution metrics, the doctrine's number). Then answer, in writing, the season's own thesis question: *did the boundary change the physics, and did the contracts hold?* — with the reconciliation's table as your evidence. The answer is the season's receipt, signed by its own doctrine.

**Expected deliverable:** `docs/final-review.md` (the three commands' outputs + the thesis answer, evidenced).

**Acceptance criteria:**
- The three artifacts are real (the commands run, the outputs read).
- The thesis answer cites the reconciliation's fields (not the manifesto's prose).
- The scope metadata's statement is quoted (the honesty, part of the receipt).

**Estimated time:** 60 minutes.
