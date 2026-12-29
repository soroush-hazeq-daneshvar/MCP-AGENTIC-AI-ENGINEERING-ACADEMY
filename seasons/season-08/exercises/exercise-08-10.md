# Season 08 — Exercise 08-10: The Audited Weights

**Lesson:** `seasons/season-08/lessons/08-10-the-audited-weights.md`
**Lab:** `labs/season-08/lab-08-10-audited-weights.ipynb`
**Est. total time:** 4–5 hours · **Stack:** Python 3.12, pydantic v2, pytest. Offline, deterministic. The honest note: the governance is exercised on the tiny artifact (the kilobytes) and stated for the real one — the questions are scale-free.

---

## Exercise 1: The registry and the gate's build (90 min)

**Statement:** The governance in action: the `WeightsRegistry` (the entry's three checks — the card, the four-way pin, the curve), the `WeightsGate` (the three legs — the eval's no-regression, the battery's re-proof, the k=3 reproducibility), and the verdict's record.

**Deliverables:**
1. `governance.py` — the lesson's §7 shapes:
   - `WeightsRegistry.register(artifact)` — the uncarded refusal, the partial-pin refusal (the named missing elements), the curve's absence refusal; the registered artifact's ID.
   - `WeightsGate.evaluate(candidate, incumbent)` — the three legs in the cost's order (the eval, the battery, the k=3), each leg's failure with its named reason; the verdict with the rollback's digest.
2. `test_governance.py` — the refusals' battery: the uncarded artifact (the named error), the three-element pin (the missing `data_digest` — the named element), the eval's regression (the family that dipped), the battery's broken control (the character's check), the k=3's disagreement (the reproducibility) — each refused, each named; and the green path (the complete artifact, the three legs, the committed verdict).

**Assertions:**
- Every refusal's message names the **policy's element and its rationale** (the "why" in the error — the teaching's form).
- The gate's legs run in the **cost's order** (the eval before the battery before the k=3 — the economy, asserted by the legs' execution log).
- The verdict's record carries: the card's digest, the pin's four, the legs' evidence, the rollback's digest — the PR's form, complete.

---

## Exercise 2: The rollback's drill and the drift's detection (60 min)

**Statement:** The tested capability and the tamper's defense: the versioned previous, the switch's execution, and the runtime's pin check (the drifted weights' refusal).

**Deliverables:**
1. `runtime.py` — the `load_weights(registry, artifact_id)` (the lesson's §4.4 code: the digest's verification at the load, the `WeightsDrift` refusal) + the `rollback(registry, current_id)` (the previous artifact's load, the battery's re-run, the record's entry).
2. `test_runtime.py` — the two scenarios:
   - **The drift:** the tampered tensor (one weight altered after the pin) — the load's refusal (the digest's mismatch, the named digests), the *attempt's record* (the refusal is a chain entry — the tamper's evidence, even when the tamper fails).
   - **The drill:** the rollback's execution (the previous's load, the pin's verification — the previous's *own* pin), the battery's green, the eval's baseline — the tested switch, the record's entry (the linked cause, the timeline).

**Assertions:**
- The drift's refusal names **both digests** (the current and the pinned) — the operator's diagnosis from the error.
- The drill's record links the rollback to its cause (the incident's entry — the two-record doctrine, operational edition).
- The rollback's battery re-run is **green** (the previous behavior's controls — the tested capability, not the hope).

---

## Exercise 3: The card's verification (45 min)

**Statement:** The meta-governance: the card's claims vs. the store's records — the counts' cross-check, the filters' re-run, the mis-described card's catch (the lesson's §9 code).

**Deliverables:**
1. `card_verify.py` — the `verify_card(card, store)` (the lesson's §9: the count's cross-check, the filters' comparison — the discrepancies' list).
2. `test_card_verify.py` — the three cases: the honest card (the empty discrepancies — the pass), the count's lie (the card claims 100, the store's curation yields 88 — the named discrepancy), the filters' mismatch (the card's rails differ from the store's — the named element).

**Assertions:**
- The honest card's verification is the **independent re-run** (the store's curation re-executed, not the card's number trusted) — the two-record doctrine's form, stated in the docstring.
- Each discrepancy names the **claim and the record** (the card's number, the store's number — the reviewer's evidence).
- The gate's extension: the `WeightsGate` now includes the card's verification as the *entry's* fourth check (the wiring asserted — the meta-governance, integrated).

---

## Exercise 4: The decay map's entries (30 min)

**Statement:** The weights' maintenance, scheduled: the decay map's four entries (the card's re-review, the data's re-curation, the eval's re-baseline — quarterly; the battery's re-proof — every run), as the project's config.

**Deliverables:**
1. `decay_weights.py` — the entries' config (the item, the kind, the interval, the check's form) + the `next_due` computation (the calendar's arithmetic, from the last review's record).
2. `test_decay.py` — the entries' assertions: the battery's interval is **every run** (the CI's leg), the three others' quarterly (the calendar), the next-due's computation (the last review + the interval — the seeded test's date arithmetic).

**Assertions:**
- The battery's entry is the **only per-run** one (the distinction asserted — the controls' green is the meaning's floor; the rest is the decay's catch).
- The next-due computation derives from the **chain's record** (the last review's entry — the calendar's provenance, auditable).

---

## Exercise 5: The uncarded adapter (30 min)

**Statement:** The lesson's §10 scenario 3: the tenant's adapter arrives without the card ("it's just the small update") — the registry's refusal, the protest's answer, the proper re-entry (the per-tenant card, the pin, the gate).

**Deliverables:**
1. `test_adapter_governance.py` — the walk: the adapter's arrival (the 28-parameter B/A pair), the refusal (the uncarded artifact's named error), the protest's answer (the adapter is the tenant's *behavior* — the seam's artifact form, the same refusal one boundary over), the re-entry (the per-tenant card's fields, the adapter's own four-way pin, the gate's tenant-scoped legs), the registration's success.

**Assertions:**
- The refusal's rationale names the **seam's form** (the tenant's behavior, the ungoverned injection — the policy's scale-freeness, applied).
- The re-entry's card is **per-tenant** (the tenant's data's summary, the specialization's eval — not the fleet's card reused).
- The adapter's pin is its **own** four elements (the B/A's digest, the tenant's data's, the seed, the hyperparameters) — the provenance's completeness, at the adapter's scale.

---

## Grading

| Exercise | Points | Pass |
|---|---|---|
| 1 (the registry + gate) | 30 | the named refusals; the legs' cost's order |
| 2 (the drill + drift) | 25 | both digests named; the linked record |
| 3 (the card's verification) | 20 | the independent re-run; the named discrepancies |
| 4 (the decay map) | 10 | the battery's per-run distinction |
| 5 (the adapter) | 15 | the seam's rationale; the per-tenant card |

**Total: 100 · Pass ≥ 80.**
