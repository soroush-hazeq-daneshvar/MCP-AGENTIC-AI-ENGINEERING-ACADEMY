# Chapter 09-08 — The Scaled Governance

```yaml
prerequisites:
  - "Season 09 lessons 09-01..07 (the drills, the threat model, the contracts)"
  - "Season 08 lessons 08-08/09/10/12 (the weights' question, the local build, the audit, the assignment)"
estimated_time: "3–4 hours"
lab: "lab-09-08-scaled-governance"
project_anchor: "the scaled governance (the season project's adapter module)"
```

## 1. Chapter Introduction

The third manifesto's fourth assignment: **the real training's governance** — the weights at production scale, where the artifact is the gigabytes, the training is the GPU-days, and the ecosystem's forms (the checkpoints, the serving, the multi-tenant adapters) are the *territory* the academy mapped as doctrine (08-08) and built at the honest scale (08-09/10). This chapter builds the **scaled forms**: the real training's *card* (the fullness at the gigabytes — the data's lineage at the 50k-trajectory scale, the compute's provenance, the eval's re-runs), the **checkpoint's discipline** (the re-derivation's cost at scale — the k=3's honest alternative, the checkpoint's provenance), and the **adapter's serving** (the Punica form, verified and carried — the tenants' adapters on the shared base, the per-tenant governance extended to the serving path).

The chapter's honest frame is the constraint's own restatement: the academy's build remains the tiny model (the kilobytes, the seconds) — the *forms* are the chapter's deliverable, exercised at the honest scale and stated for the real one. What the scaled forms add: the *checklist's weight* (the real card's fields — the data's lineage's depth, the compute's provenance, the eval's independence), the *checkpoint's economics* (the re-derivation at the GPU-days' cost — the k=3's infeasibility and the honest alternative), and the *serving's composition* (the adapter's registry, the hot-swap's gate, the rollback at the serving path — chapter 09's build, previewed).

The verified anchors (carried): LoRA (2106.09685 — the adapter's mechanics), the Model Cards (1810.03993 — the card's form), the trajectory set (the data's lineage), Punica (2310.18547 — the serving's form), PagedAttention (2309.06180 — the serving's systems anchor). The canonical lineage: the SLSA framework (the provenance's levels — the compute's provenance's vocabulary).

## 2. Learning Objectives

1. Build the real training's card: the fullness at scale — the data's lineage (the 50k trajectories' provenance's depth), the compute's provenance (the cluster's record, the seed's chain), the eval's independence (the re-runs' costs, the card's verification at scale).
2. Build the checkpoint's discipline: the re-derivation's cost analysis (the k=3 at the GPU-days — the honest alternative), the checkpoint's provenance (the resumable training's record), the artifact's versions at scale.
3. Build the adapter's serving form: the per-tenant adapters on the shared base (the Punica form), the adapter's registry (the per-tenant cards, the four-way pin at the adapter's scale), the serving's composition (the base + the adapters, the tenant's behavior).
4. Extend the per-tenant governance: the adapter's gate (the tenant's eval + the fleet's battery + the checkpoint's provenance), the hot-swap's drill at the serving path (chapter 09's preview).
5. State the honest limits: the forms transfer (the questions are scale-free); the costs re-derive (the GPU-days, the gigabytes) — the map is taught, the territory is the production's own.

## 3. Prerequisites

- **Lessons 08-08/09/10** — the weights' question (the policy), the local build (the tiny model, the k=3), the audited weights (the registry, the gate, the pin): the scaled forms' ancestor.
- **Lessons 09-04/05** — the threat model (the weights' supply chain in the ledger) and the red team (the adapter's attack surface).
- The verified set (carried): LoRA, the Model Cards, the trajectory papers, Punica, PagedAttention.
- The canonical lineage: SLSA's provenance levels (the compute's provenance's vocabulary).

## 4. Theory: Detailed Explanation

### 4.1 The real card's fullness (the fields at the gigabytes)

The tiny model's card (08-09) was the honest minimum; the real card's *fullness* is the scaled form:

```
THE REAL CARD's FIELDS (the fullness at the 50k scale)
───────────────────────────────────────────────────────────────────
THE DATA's LINEAGE (the 50k trajectories):
  the source's depth: not "50k curated trajectories" but the
  provenance's chain — the incidents' dates, the curation's runs
  (the filters' versions), the excluded's counts per rail, the
  store's digests per window (the quarterly batches, each pinned)
THE COMPUTE's PROVENANCE (the GPU-days' record):
  the cluster's identity (the environment's digest — the image,
  the drivers, the versions), the run's seed's chain (the
  initialization, the shuffle, the data — 08-09's three seeds,
  at scale), the checkpoints' cadence (the resumable's record)
THE EVAL's INDEPENDENCE (the re-runs at scale):
  the card's eval numbers re-run independently (the gate's first
  leg — 08-10's leg, at the hours' cost), the card's verification
  (the counts' cross-check — the store's re-curation vs. the
  card's claims: the two-record doctrine, at scale)
THE KNOWN LIMITS (the honest boundaries at scale):
  the emergent behaviors' caveat (the real model's un-tested
  behaviors — the card's own "what we have NOT verified"), the
  distribution's drift (the training's data's window vs. the
  production's), the scale's own honesty (the card is the
  behavior's description, never the behavior's totality)
```

The fullness's principle: the card at scale is the *supply-chain document* — the SLSA's levels' vocabulary applies (the data's lineage at the "verifiable" level: the digests per batch; the compute's provenance at the "the environment is the record" level) — and the card's *verification* is the same two-record doctrine (the card's claims vs. the store's and the ledger's re-runs), at the *hours* cost the scaled gate prices.

### 4.2 The checkpoint's discipline (the re-derivation's economics)

The k=3 identical digests (08-09's third leg) is the *seconds'* form; the real training's k=3 is the *GPU-days'* triple — the honest alternative is the **checkpoint's discipline**:

- **The resumable training's record:** the training's checkpoints (the per-epoch or the per-phase snapshots — the resumable's form), each with its own provenance (the step, the seed's state, the data's window's digest) — the *resumable* is the re-derivation's *partial* form: the checkpoint's re-run continues from the recorded state.
- **The checkpoint's integrity:** the digest per checkpoint (the tamper-evidence, 04-08's discipline at the training's scale), the chain of the checkpoints (each's link — the training's own chain), the resumable's verification (the resumed run's digest vs. the checkpoint's — the partial re-derivation's proof).
- **The k-form's honest alternative:** the full k=3 (the triple cost — the high-stakes' form, the production's *final* artifact's audit) vs. the checkpoint's verification (the partial re-derivation — the *iterative* form, the development's cadence) — the two forms, priced, honestly split: the checkpoint's discipline is the k-form's economics at scale.

### 4.3 The adapter's serving form (the Punica form, built)

The serving's composition (the verified Punica form, carried and extended):

```
THE SERVING's COMPOSITION (the base + the tenants' adapters)
───────────────────────────────────────────────────────────────
   the SHARED BASE (the fleet's general model): the card, the
     pin, the gate — the 08-10 governance, unchanged
        +
   the TENANTS' ADAPTERS (the per-tenant behaviors): the LoRA
     form (ΔW = B·A, the rank-r): tenant A's triage adapter,
     tenant B's billing adapter — each with the PER-TENANT card
     (the tenant's data's lineage, the specialization's eval),
     the four-way pin at the adapter's scale (the B/A's digest,
     the tenant's data's, the seed's, the hyperparameters')
        |
        v
   the SERVING (the composed inference): the base + the tenant's
     adapter at the request's time (the composition per the
     request's token — the tenant's behavior served on the shared
     infrastructure), the hot-swap (the new adapter's gate + pin
     at the deploy — chapter 09's build)
```

The form's honesty at the academy's scale: the base is the tiny model, the adapters are the rank-2 deltas (08-09's build), the serving is the *composed* forward pass (the base's W1 + the adapter's B·A — the delta's application per the request's tenant) — the *composition* is the chapter's build, the GPU scale is the map.

### 4.4 The per-tenant governance, extended (the adapter's gate)

The adapter's gate (the 08-10 gate, per-tenant):

- **The registry's extension:** the per-tenant adapters' registry (the adapter's card — the tenant's data's summary, the specialization's intended use, the known limits; the four-way pin — the adapter's own four elements) — the 08-10 registry's form, extended to the adapter's namespace.
- **The gate's legs, per tenant:** the eval's leg (the tenant's specialization's eval — the tenant's own numbers, no regression), the battery's leg (the fleet's controls against the *new tenant behavior* — the character's check, tenanted), the provenance's leg (the checkpoint's or the k-form's — the adapter's re-derivation at the adapter's *smaller* scale: the adapter's k=3 is the *seconds'* form again, the rank-2's economics).
- **The uncarded adapter's refusal (the 08-10 scenario, restated):** the tenant's adapter arriving without the card — the registry's typed refusal (the tenant's behavior is the ungoverned injection); the proper re-entry: the per-tenant card, the pin, the gate — the same governance, one boundary over.

### 4.5 The honest limits (the forms, the costs, the map)

The forms transfer (the card's fields, the checkpoint's record, the adapter's registry, the gate's legs — the questions are scale-free); the costs re-derive (the card's verification at the hours, the k=3 at the GPU-days' triple, the storage at the gigabytes — the *budgets* re-derived, 08-02's law, weights' edition); the map is taught (the real ecosystem's forms — the serving frameworks' batching, the paged attention's memory management — cited as the systems anchors, never built). The academy's build: the tiny base + the two adapters + the composed serving + the extended registry — the *form's* proof at the scale the audit can see, and the honest statement that the production's scale is the territory the map describes.

## 5. Fundamental Concepts

- **The card's fullness** — the data's lineage's depth (the batches' digests), the compute's provenance (the environment's record), the eval's independence (the re-runs' costs), the known limits' honesty at scale.
- **The checkpoint's discipline** — the resumable training's record, the checkpoints' chain, the partial re-derivation: the k-form's economics at scale.
- **The adapter's serving** — the base + the tenants' deltas (the Punica form): the composed behavior on the shared infrastructure.
- **The per-tenant gate** — the adapter's registry, the legs (the tenant's eval, the fleet's battery, the adapter's provenance): the governance extended to the tenant's behavior.
- **The forms vs. the costs** — the questions are scale-free; the budgets re-derive: the honest limits, restated.

## 6. Technical Architecture

```
THE SCALED GOVERNANCE's FORMS (at the academy's honest scale)
─────────────────────────────────────────────────────────────────
   the tiny base (08-09) + the tenants' adapters (the rank-2 deltas)
        |
        v
   the REAL CARD's form (the fullness's fields: the lineage, the
     compute, the eval's independence, the limits)  [§4.1]
        |
        v
   the CHECKPOINT's discipline (the resumable's record, the
     checkpoints' chain, the partial re-derivation)  [§4.2]
        |
        v
   the ADAPTER's REGISTRY (the per-tenant cards + pins; the
     uncarded's refusal)  [§4.4]
        |
        v
   the SERVING's composition (the base + the tenant's adapter,
     per the request's token)  [§4.3 — the chapter 09's build's
     substrate]
        |
        v
   the GATE (the per-tenant legs: the eval, the battery, the
     provenance) -> the hot-swap's drill (ch. 09)
```

## 7. Internal Execution Details

The season project's `serving.py` (chapter 09's core, previewed here): the `AdapterRegistry` (the per-tenant entries — the `AdapterEntry` with the card, the four-way pin, the tenant's namespace); the `ComposedModel` (the base + the adapter's delta — the forward pass through `W1 + B·A` per the request's tenant, 08-09's `lora_adapt`'s application form); the `HotSwap` (the new adapter's gate → the pin → the serving path's switch → the rollback's drill — chapter 09's full build). The scaled card's fixture: the `full_card()` — the tiny model's card with the *fullness's fields* filled (the data's batches' digests — the synthetic windows, the per-window pins; the compute's environment's digest; the eval's re-run's record), the form's proof at the honest scale.

## 8. Diagrams

```
THE CARD's FULLNESS at TWO SCALES (the same fields, the re-derived costs)
────────────────────────────────────────────────────────────────────────
   THE TINY (08-09):                       THE REAL (this chapter):
   the data: 60 curated, 4 excluded          the data: 50k, the batches'
     (the one window's digest)                 digests, the curation's runs
   the compute: the seconds' CPU             the compute: the GPU-days, the
     (the three seeds)                         environment's digest, the
                                              checkpoints' chain
   the k=3: the identical digests            the k=3: the checkpoint's partial
     (the seconds' cost)                       re-derivation (the GPU-days'
                                              honest alternative)
   the card's verification: the re-run        the card's verification: the
     (the seconds)                             independent re-runs (the hours)
────────────────────────────────────────────────────────────────────────
   THE QUESTIONS ARE THE SAME: whose data? which eval? what limits?
   who approved? — the costs re-derive, the forms transfer.
```

## 9. Code Examples

The checkpoint's record (the resumable's provenance — the lab's core):

```python
class Checkpoint(BaseModel):
    """The resumable training's record: the step, the seed's state,
    the data's window's digest — the partial re-derivation's form."""
    step: int
    seed_state: dict          # the RNG's serialized state
    data_window_digest: str   # the window's pin (the batch's)
    weights_digest: str       # the checkpoint's own integrity
    prev_checkpoint: str | None = None    # the chain's link

def verify_resumption(checkpoint: Checkpoint, resumed_digest: str,
                      expected_steps: int) -> tuple[bool, str]:
    """The partial re-derivation's proof: the resumed run (from the
    checkpoint) reaches the expected digest — the k-form's honest
    alternative at the scale where the full k=3 is the GPU-days."""
    if resumed_digest != checkpoint.weights_digest:
        return False, (f"the resumed run's digest {resumed_digest} "
                      "does not match the checkpoint's "
                      f"{checkpoint.weights_digest}")
    if checkpoint.step != expected_steps:
        return False, (f"the step's mismatch: {checkpoint.step} vs. "
                       f"{expected_steps}")
    return True, ("the resumption verified: the partial "
                  "re-derivation holds (the checkpoint's provenance)")
```

The checkpoint's chain (the `prev_checkpoint` links) is the training's own audit trail — the 04-08 discipline, extended to the training's *process*.

## 10. Practical Engineering Scenarios

**Scenario 1 — The card's fullness, audited.** The buyer's analyst audits the fleet's adapter's card: the data's lineage drills (the tenant's trajectories → the windows' digests → the curation's runs' records — the batches' pins verify), the compute's provenance (the environment's digest — the cluster's image, the drivers: the re-run's precondition), the eval's independence (the analyst's own re-run — the hours' cost, the *same* numbers: the card's claims verified). The audit's verdict: the card's fullness is the *supply-chain document* the analyst can walk — and the one field they check *first* is the known limits (the "what we have NOT verified" — the honesty's own marker). *The lesson:* the fullness is the audit's *walkability* — the card whose every claim has a path is the card that earns the trust; the limits' section is the walk's first stop.

**Scenario 2 — The checkpoint's resumption.** The training run crashes at the step 12,000 (the production's weather, GPU edition — the cluster's node's death). The resumption: the last checkpoint (the step 10,000 — the seed's state, the window's digest), the resumed run (the 2,000 steps — the *same* data's window, the *same* RNG's state), the final digest's comparison (the resumed vs. the uninterrupted — the *partial* re-derivation's question: does the resumption produce the identical artifact?). The honest answer: the resumption *verifies* against the checkpoint's own chain (the resumed run's per-checkpoint digests match the expected) — and the *uninterrupted* comparison is the *next* full run's luxury (the GPU-days' cost, the high-stakes' audit). *The lesson:* the checkpoint's discipline is the *operational* form of the determinism — the training that survives its own crashes with the provenance intact, and the k-form's economics at the scale where the full form is the exception.

**Scenario 3 — The adapter's dispute.** The tenant's adapter misbehaves in production (the specialization's eval passed, but the *live* traffic's pattern differs — the distribution's drift). The per-tenant governance's walk: the adapter's card's known limits (the "the distribution's window" — the caveat, *pre-stated*), the rollback's drill (the adapter's removal — the base's behavior restored, the tenant's traffic served by the general model — the *degraded* but honest form), the postmortem's amendment (the adapter's re-training on the drifted window — the *new* data's lineage, the new pin, the gate's re-run). The dispute never becomes the argument: the card's caveat was the honesty, the rollback was the drill, the amendment was the governance. *The lesson:* the per-tenant governance is the *contract's* form at the weights' layer — the adapter's card is the tenant's behavior's SLA, and the rollback is the remedy's drill.

## 11. Common Mistakes

1. **The card's thinness at scale** — the "50k trajectories" claim without the batches' digests: the fullness is the *walkability* — the thin card is the supply chain's unauditable claim.
2. **The k=3's dogma** — the full triple at every cadence (the GPU-days' cost paid thrice for the *iterative* runs): the checkpoint's discipline is the honest alternative — the full k at the *final* artifact, the partial at the cadence.
3. **The adapter's un-governed arrival** — the tenant's adapter served without the per-tenant card (the "it's just the delta" exemption): the adapter is the tenant's *behavior* — the governance's scale-freeness extends to the deltas.
4. **The environment's omission** — the compute's provenance without the environment's digest (the cluster's image, the drivers): the re-run's precondition — the un-pinned environment is the un-reproducible training.
5. **The serving's ungoverned composition** — the base + the adapter without the request's tenant's *verification* (the adapter's pin checked at the serving path): the composition is the governance's *runtime* — the pin's check at the load (08-10's law), serving's edition.
6. **The map's confusion** — the serving frameworks' forms cited as the *built* (the "we use the Punica-style batching" claim at the academy's scale): the map is the doctrine; the build is the composed forward pass — the honest distinction, restated.

## 12. Security Implications

- **The supply chain at the GPU scale:** the environment's digest is the *training's* tamper-evidence (the poisoned image — the compute's own attack surface): the SLSA's levels' vocabulary applies (the environment at the verifiable level), and the checkpoint's chain is the *process's* integrity (the tampered checkpoint caught at the resumption's verification).
- **The adapter as the tenant's injection point:** the adapter's delta is the tenant's behavior — the *poisoned* adapter (the tenant's data's adversary, the 08-08 §12's threat at the serving scale) is the injection's vector: the per-tenant gate's battery leg (the fleet's controls against the *new* behavior) is the defense, and the adapter's *small* re-derivation cost (the rank-2's seconds) makes the k-form's *full* application feasible — the adapter's economics *favor* the audit.
- **The base's integrity at the composition:** the shared base is the *fleet's* supply chain (the 08-10 pin) — the composed serving checks *both* (the base's pin at the load, the adapter's pin at the request): the composition's integrity is the two-pins' form, and the hot-swap (chapter 09) is the composition's own governance.

## 13. Performance Considerations

- **The card's verification's cost:** the independent re-runs (the eval's hours at the real scale — the buyer's audit's cost, the gate's first leg's price): the *scheduled* form (the quarterly's re-run, the decay map's entry) rather than the *per-demand* (the buyer's request served from the recent's record).
- **The checkpoint's cost:** the per-phase snapshots' storage (the gigabytes' chain — the storage's line item), the resumption's verification (the digest's checks — the milliseconds): the discipline's price is the *storage*, and the honest budget states it.
- **The composed serving's overhead:** the adapter's delta's application per request (the B·A's multiply-adds — the ~20% at 08-09's scale, the serving frameworks' optimization's territory at the real): the composition's cost is the *form's* note, and the adapter's *rank* is the trade's lever (the rank-2's economy vs. the specialization's depth).
- **The eval's weights block (the additions):** the per-tenant adapters' pins (verified at the serving), the checkpoints' chain's length, the card's fields' completeness (the fullness's audit), the composed serving's tests (the tenant's behavior's assertions) — the family's numbers, the serving path's display.

## 14. Engineering Trade-offs

- **The fullness vs. the maintenance:** the card's walkability (the full lineage, the environment, the re-runs) costs the documentation's discipline (the quarterly's update — the decay map's entry); the thin card costs the audit's trust. The season's line: the fullness at the *artifact's* level (the deployed model, the served adapters) — the *intermediate* artifacts (the development's checkpoints) carry the *minimal* form (the pin, the step — the resumable's own needs).
- **The k-form's cadence:** the full k=3 at the *final* artifact (the high-stakes' audit) vs. the checkpoint's partial at the *iterative* (the development's cadence): the two forms' split is the economics' honesty — the dogma's k at every step is the waste; the absence at the final is the gap.
- **The adapter's rank:** the rank-2's economy (the 28 params, the audit's seconds) vs. the rank-32's specialization (the depth, the audit's cost): the tenant's *need* vs. the governance's *cost* — and the adapter's small scale's *gift* is the audit's feasibility (the full k at the adapter's rank is the seconds, not the GPU-days).

## 15. Official References

- The carried set (all resolved 2026-12-28): LoRA (2106.09685 — the adapter's mechanics); the Model Cards (1810.03993 — the card's form, the fullness's ancestor); AgentBank (2410.07706 — the 50k scale: the data's lineage's territory), FireAct (2310.05915), the curation study (2607.17205 — the batches' filters); Punica (2310.18547 — the serving's form: the multi-tenant adapters); PagedAttention (2309.06180 — the serving's systems anchor: the memory's management).
- The canonical lineage: the SLSA framework (the provenance's levels — the compute's and the data's vocabulary); the supply-chain's frameworks (the environment's digest's ancestor).
- The academy's own anchors: `08-08/09/10` (the policy, the build, the audit — the forms' ancestor), `09-04/05` (the ledger's weights' entries — the supply chain's prices), `08-02` (the budget — the costs' re-derivation's law).

## 16. Practical Exercises

1. **The full card's build** (75 min): the tiny model's card at the *fullness* (the data's batches' digests — the synthetic windows; the environment's digest; the eval's re-run's record; the limits' honesty) — the lab's §13: the walkable card, every field with the path.
2. **The checkpoint's discipline** (60 min): the resumable's chain (the steps' checkpoints, the links), the crash's resumption (the node's death at the step 12,000), the partial re-derivation's verification — the k-form's economics, worked.
3. **The adapter's registry** (60 min): the two tenants' adapters (the per-tenant cards, the four-way pins), the uncarded's refusal, the composed serving (the base + the tenant's delta per the request) — the governance's extension, exercised.

*(The full exercise set: `seasons/season-09/exercises/exercise-09-08.md`.)*

## 17. Knowledge Review

1. The real card's four field-groups (the data's lineage, the compute's provenance, the eval's independence, the known limits): name each's *walkability* — the path the analyst follows.
2. The checkpoint's discipline: why is the partial re-derivation the k-form's *honest alternative* at scale, and when is the full k still required?
3. The adapter's serving: the Punica form's composition (the base + the deltas) — and the *two pins* at the composed request (the base's and the adapter's).
4. The per-tenant gate's three legs: the tenant's eval, the fleet's battery, the adapter's provenance — and why the adapter's *small* scale favors the audit.
5. The honest limits: the forms transfer, the costs re-derive — name one form and one cost, and the law that connects them (08-02's, weights' edition).

## 18. Chapter Examination

**Question 1 (the card's audit):** The analyst walks the adapter's card: the data's lineage (the tenant's windows' digests — verify two), the compute's environment (the digest's role — why is it the re-run's precondition?), the eval's independence (the re-run's hours — the buyer's cost), and the limits' section (the first stop — why?). Write the walk's verdict: the two fields the analyst checks, the two paths they follow, and the one absence that fails the audit.

**Question 2 (the resumption's verification):** The crash at the step 12,000; the checkpoint at the 10,000 (the seed's state, the window's digest). Walk the resumption: the resumed run's data (the *same* window — the pin's role), the resumed run's state (the *same* RNG — the seed's state's role), the verification's form (the per-checkpoint digests vs. the expected), and the honest statement of what the partial re-derivation proves (and what only the full run would).

**Question 3 (the honesty, scaled):** The constraint's restatement: the academy's build is the tiny base + the rank-2 adapters, and the claims are the *forms*. Write the two-paragraph hand-off to the production team: what transfers unchanged (the card's fields, the checkpoint's chain, the registry's refusals, the gate's legs — the questions), what re-derives (the hours, the GPU-days, the gigabytes — the budgets), and the one sentence that keeps the form's claim honest (the map vs. the territory).

*(The exam's key, the rubric, and the remediation bank: `assessments/season-09/`.)*

*Chapter 09-08 of the MCP & Agentic AI Engineering Academy's Season 09. The honest notes: the forms are built at the honest scale (the tiny base, the rank-2 adapters) and stated for the real one; the questions are scale-free, the costs re-derive; the map is the doctrine, the territory is the production's own. All third-party material cited remains the property of its respective owners.*
