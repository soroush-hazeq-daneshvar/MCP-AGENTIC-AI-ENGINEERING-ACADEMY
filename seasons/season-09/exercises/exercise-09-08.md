# Season 09 — Exercise 09-08: The Scaled Governance

**Lesson:** `seasons/season-09/lessons/09-08-the-scaled-governance.md`
**Lab:** `labs/season-09/lab-09-08-scaled-governance.ipynb`
**Est. total time:** 4–6 hours · **Stack:** Python 3.12, pydantic v2, pytest. Offline, deterministic — the pure-Python weights (no PyTorch, no numpy). The honest note: the forms are built at the honest scale (the tiny base, the rank-2 adapters) and stated for the real one — the questions are scale-free, the costs re-derive. The honest note: the forms are built at the honest scale (the tiny base, the rank-2 adapters) and stated for the real one — the questions are scale-free, the costs re-derive.

---

## Exercise 1: The full card's build (75 min)

**Statement:** The tiny model's card at the *fullness* — the real card's fields, filled at the honest scale: the data's lineage (the batches' digests), the compute's provenance (the environment's digest), the eval's independence (the re-run's record), the known limits' honesty.

**Deliverables:**
1. `full_card.py` — the `FullCard` model: the data (the windows' digests — the synthetic batches, each pinned; the curation's runs' versions; the excluded's counts per rail), the compute (the environment's digest — the interpreter, the versions; the three seeds' chain), the eval (the re-run's numbers + the *independence's* note — who re-ran it), the limits (the honest boundaries — the "what we have NOT verified").
2. `test_full_card.py` — the walkability's audit: the analyst's drill (the data's field → the windows' digests → the curation's records — the path resolves), the limits' non-empty (the card without limits is the marketing), the *first* field the analyst checks (the limits — the honesty's own marker).

**Assertions:**
- The data's lineage is *deep* (the batches' pins — never the "50k trajectories" alone).
- The limits' section names the *un-verified* (the distribution's window, the scale's caveat — the honesty's floor).

---

## Exercise 2: The checkpoint's discipline (60 min)

**Statement:** The resumable's chain: the per-phase checkpoints (the step, the seed's state, the window's digest, the links), the crash's resumption (the node's death at the step 12,000), the partial re-derivation's verification — the k-form's honest alternative at scale.

**Deliverables:**
1. `checkpoint.py` — the `Checkpoint` model + the chain's builder (the per-phase snapshots, the `prev_checkpoint` links) + the `verify_resumption` (the lesson's §9 code).
2. `test_checkpoint.py` — the crash's walk: the chain at the step 10,000 (the last checkpoint), the resumed run (the *same* window — the pin; the *same* RNG — the seed's state), the resumption's verification (the per-checkpoint digests match), and the honest statement (what the partial proves — and what only the *full* run would).

**Assertions:**
- The resumed run's *conditions* are verified (the window's pin, the seed's state — the resumption's preconditions).
- The honest statement distinguishes the partial (the chain's consistency) from the full (the artifact's identity) — the k-form's economics, worked.

---

## Exercise 3: The adapter's registry (60 min)

**Statement:** The per-tenant adapters' registry: the two tenants' entries (the per-tenant cards, the four-way pins at the adapter's scale), the uncarded's refusal, and the composed serving's *substrate* (the base + the delta per the request — 09-09's preview).

**Deliverables:**
1. `adapter_registry.py` — the `AdapterEntry` (the tenant's card: the tenant's data's summary, the specialization's eval, the known limits; the four-way pin: the B/A's digest, the tenant's data's, the seed's, the hyperparameters') + the registry's entry checks.
2. `test_adapter_registry.py` — the three:
   - **The registered adapters:** the two tenants' entries, the pins' completeness.
   - **The uncarded's refusal:** the tenant's adapter without the card — the typed refusal (the ungoverned behavior's injection, named).
   - **The gate's legs, per tenant:** the tenant's eval (the specialization's numbers), the fleet's battery (the controls against the *new tenant behavior*), the provenance (the adapter's k=3 — the *seconds'* form at the rank-2's scale).

**Assertions:**
- The per-tenant card is *the tenant's own* (the data's summary, the intended use — not the fleet's card reused).
- The adapter's k=3 is priced (the rank-2's seconds — the audit's feasibility, the scale's gift).

---

## Exercise 4: The map's honest form (30 min)

**Statement:** The map vs. the territory: the serving frameworks' forms (the batching, the paged attention — the verified anchors) cited as the *doctrine*, never claimed as the built — the honest distinction, exercised.

**Deliverables:**
1. `map_check.md` — the two-paragraph placement: what the academy's build *is* (the sequential composed pass, the queue's fairness — the forms at the honest scale) and what it *cites* (the Punica-style batching, the PagedAttention's memory — the real scale's optimizations, the map) — the claim's honesty, written.

**Assertions:**
- The placement names the *claim's* boundary (the built vs. the cited — the map's confusion is the mistake).
- The two paragraphs are the *hand-off's* form (the production team's reading).

---

## Grading

| Exercise | Points | Pass |
|---|---|---|
| 1 (the full card) | 30 | the batches' pins; the un-verified named |
| 2 (the checkpoint) | 25 | the preconditions verified; the partial vs. the full |
| 3 (the registry) | 30 | the per-tenant cards; the uncarded's refusal; the legs |
| 4 (the map) | 15 | the built vs. the cited, precisely |

**Total: 100 · Pass ≥ 80.**
