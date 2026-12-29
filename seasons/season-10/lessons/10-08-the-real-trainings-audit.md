# Chapter 10-08 — The Real Training's Audit

```yaml
prerequisites:
  - "Season 10 lessons 10-01..07 (the bridge's first three adapters)"
  - "Season 09 lessons 09-08/09 (the scaled governance, the serving path)"
estimated_time: "3–4 hours"
lab: "lab-10-08-real-trainings-audit"
project_anchor: "the audit module (the season project's audit.py)"
```

## 1. Chapter Introduction

The bridge's fourth adapter: **the real training's audit** — the protocol that verifies whatever scale arrives. Where 09-08 built the *forms* (the full card, the checkpoint's chain, the per-tenant gate — at the honest scale: the tiny model, the rank-2 adapters), this chapter builds the *procedure*: the audit's checklist for the real GPU-day — the **checkpoint's verification** (the resumption's preconditions, the chain's walk — the 09-08 discipline, rendered as the auditor's steps), the **environment's pin** (the image, the drivers, the versions — the re-run's precondition, the SLSA vocabulary's own form), the **card's fullness's check** (the walkability's audit: the data's lineage, the compute's provenance, the eval's independence — the checklist the auditor walks), and the **artifact's identity** (the spectral fingerprints' form — the verified anchor: the weights' own signature, the lineage's verification beyond the chain's hashes).

The chapter's honest frame: the audit is the *protocol* — the GPU-day is the production's, and the procedure is what arrives. The academy's *fixture training* (the tiny model's re-declared checkpoints — the S08 build, re-run as the audit's subject) exercises the procedure end-to-end: the auditor's checklist walked against the fixture, the verification's steps proven, the honest labels riding ("the fixture training: the academy's own — the real run's protocol, validated"). The verified anchors: yProv4ML (2507.01078 — the provenance's capture: the pipeline's lineage, the audit's academic form) and the spectral fingerprints (2608.07786 — the artifact's identity: the weights' signature, the "who built this model" beyond the records' attestations).

## 2. Learning Objectives

1. Build the audit's checklist: the real training's protocol (the checkpoint's verification, the environment's pin, the card's fullness, the artifact's identity) — the steps the auditor walks.
2. Build the checkpoint's verification's procedure: the resumption's preconditions (the window, the seed's state), the chain's walk (the 09-08 discipline, rendered).
3. Build the environment's pin's form: the image, the drivers, the versions — the re-run's precondition, the SLSA vocabulary.
4. Build the artifact's identity's check: the spectral form (the weights' signature — the lineage's verification beyond the hashes), the two proofs' complement (the chain's *records* and the weights' *own* signature).
5. State the adapter's contract: the method unchanged (the 09-08 governance's questions), the surface swapped (the academy's own training → the real run's procedure — the checklist, delivered).

## 3. Prerequisites

- **Lessons 10-01..07** — the bridge's law and the adapters: the audit's context.
- **Lessons 09-08/09** — the scaled governance and the serving path: the forms the audit renders as procedure.
- **The verified anchors**: yProv4ML (2507.01078), the spectral fingerprints (2608.07786).

## 4. Theory: Detailed Explanation

### 4.1 The audit's checklist (the real training's protocol)

The procedure, as the auditor's own document:

```
THE REAL TRAINING's AUDIT (the hand-off's fourth protocol)
──────────────────────────────────────────────────────────────────
SECTION A — THE CHECKPOINT's VERIFICATION (the training's own chain):
  [ ] the checkpoints' chain walked (the links verified — the
      09-08 discipline: the prev_checkpoint's digests)
  [ ] the resumption's preconditions verified (the window's
      digest, the seed's state — the resumed run's *same* data,
      the *same* determinism)
  [ ] the final artifact's pin (the weights' digest vs. the
      card's declared pin — the runtime's own check, applied at
      the audit)
SECTION B — THE ENVIRONMENT's PIN (the re-run's precondition):
  [ ] the image's digest (the training's environment: the OS,
      the drivers, the framework's versions — the SLSA form)
  [ ] the environment's *match* (the declared vs. the recorded:
      the run's logs' environment's entry — the re-run's
      precondition verified)
SECTION C — THE CARD's FULLNESS (the walkability's audit):
  [ ] the data's lineage (the batches' digests — the analyst's
      drill: the card's field -> the batch's pin -> the
      curation's record)
  [ ] the compute's provenance (the environment's digest [B], the
      run's seeds' chain — the three seeds, stated)
  [ ] the eval's independence (the re-run's record: who re-ran
      it, the numbers' agreement)
  [ ] the known limits' presence (the "what we have NOT
      verified" — the honesty's floor, the auditor's first stop)
SECTION D — THE ARTIFACT's IDENTITY (the weights' own signature):
  [ ] the spectral form's check (the weights' signature vs. the
      declared — the lineage's verification beyond the hashes:
      the artifact IS the declared model)
  [ ] the two proofs' complement: the chain's records (the
      custody's attestations) + the weights' signature (the
      artifact's own identity) — both, stated
──────────────────────────────────────────────────────────────────
the HONEST LABEL: "the fixture training: the academy's own —
  the real run's protocol, validated" (the audit's subject in
  the academy; the real GPU-day's audit, pending the hand-off)
```

### 4.2 The checkpoint's verification (the training's own chain)

The 09-08 discipline, rendered as the auditor's steps:

- **The chain's walk:** the checkpoints' links (each `prev_checkpoint` vs. the prior's digest) — the verification's walk (10-07's form, the training's own chain): the tamper's catch (the altered checkpoint detected at the successor's link), the walk's document rendered.
- **The resumption's preconditions:** the resumed run's *same* window (the digest's match) and the *same* seed's state — the partial re-derivation's verification (the 09-08 form, the procedure's own steps).
- **The final pin:** the artifact's digest vs. the card's declared pin — the runtime's check (the 08-10 law), applied at the audit: the artifact that arrives is the artifact the card declares.

### 4.3 The environment's pin (the SLSA form)

The re-run's precondition, the supply chain's own vocabulary:

- **The image's digest:** the training's environment as the *hashable* form (the container's image, the drivers' versions, the framework's pins) — the environment's identity, the re-run's requirement.
- **The match's verification:** the declared environment (the card's field) vs. the *recorded* environment (the run's logs' entry — the training's own telemetry): the match is the re-run's precondition verified; the mismatch is the *un-reproducible* training (the finding: the card's environment's field is wrong, or the run's logs are incomplete — either way, the audit's catch).
- **The SLSA's mapping:** the environment's pin is the provenance's level's own form (the "the build's environment is the record" level) — the vocabulary carried from the 09-08 chapter, the audit's own terms.

### 4.4 The artifact's identity (the spectral form)

The verified anchor's insight (2608.07786): the weights' *own* signature — the spectral fingerprints in the weight space, the model's lineage traceable *beyond* the records' attestations:

- **The form:** the weights' statistical signature (the spectral features — the academy's fixture: the simplified form, the weights' own digest-able characteristics beyond the raw hash).
- **The check:** the artifact's signature vs. the declared (the card's field, the lineage's record) — the *identity's* verification: the artifact IS the declared model, not merely the record's claim.
- **The two proofs' complement:** the chain (the records' attestations — the *custody*) and the signature (the artifact's own identity — the *what*): the audit's statement covers both — "the records attest the handling; the signature attests the artifact" — and the complement is the deep audit's own form (the single proof's gap: the records could attest the wrong artifact; the signature closes it).

### 4.5 The adapter's contract (the method unchanged, the surface swapped)

The 09-08 governance's questions (whose data? which eval? what limits? who approved?), rendered as the *auditor's procedure*:

- **The method unchanged:** the card's fullness, the checkpoint's discipline, the pin's check — the 09-08 forms, the audit's own subjects.
- **The surface swapped:** the academy's *own* training (the fixture — the tiny model's re-declared checkpoints) → the *real* run's procedure (the checklist, the steps, the expected values) — the audit's document is the hand-off's delivery, and the fixture's exercise is the procedure's validation.
- **The honest label:** the audit's subject in the academy is the *fixture training* (the honest label, riding the output); the real GPU-day's audit is the production's own walk of the *same checklist* — the bridge's gift, the fourth protocol.

## 5. Fundamental Concepts

- **The audit's checklist** — the four sections (the checkpoint, the environment, the card, the identity): the real training's protocol, the auditor's own document.
- **The checkpoint's verification** — the chain's walk (the training's own links), the resumption's preconditions, the final pin.
- **The environment's pin** — the image's digest, the match's verification, the SLSA vocabulary: the re-run's precondition.
- **The artifact's identity** — the spectral form: the weights' own signature, the lineage's verification beyond the records.
- **The two proofs' complement** — the chain (the custody) + the signature (the identity): the deep audit's both.
- **The fixture training's label** — the academy's own run as the audit's subject: the honest label, the protocol validated.

## 6. Technical Architecture

```
THE AUDIT (the adapter's stack)
─────────────────────────────────────────────────────────────
   the TRAINING's ARTIFACTS (the audit's subject):
     the checkpoints' chain · the card · the weights
        |
        v  [the ACADEMY's FIXTURE: the tiny model's re-declared
   checkpoints — the honest label riding]
   SECTION A: the CHECKPOINT's VERIFICATION
     (the chain's walk [10-07's form], the resumption's
     preconditions, the final pin)
        |
        v
   SECTION B: the ENVIRONMENT's PIN
     (the image's digest, the declared-vs.-recorded match —
     the SLSA form)
        |
        v
   SECTION C: the CARD's FULLNESS
     (the data's lineage's drill, the compute's provenance, the
     eval's independence, the limits' presence)
        |
        v
   SECTION D: the ARTIFACT's IDENTITY
     (the spectral form's check — the weights' signature; the
     two proofs' complement, stated)
        |
        v
   THE AUDIT's REPORT (the checklist's results, the findings,
     the honest label) ──> the HAND-OFF's fourth protocol
```

## 7. Internal Execution Details

The season project's `audit.py`: the `AuditChecklist` model (the four sections' items, each with the check's form and the expected value); the `walk_checkpoints(chain)` (the 10-07 form applied to the training's own chain); the `verify_environment(card, run_logs)` (the declared-vs.-recorded match); the `check_identity(weights, declared_signature)` (the fixture's spectral form: the weights' simplified signature — the digest of the weights' statistical characteristics, the identity's check); the `fixture_training()` (the S08 tiny model's re-declared checkpoints — the audit's subject, the honest label "fixture training: the academy's own").

## 8. Diagrams

```
THE TWO PROOFS' COMPLEMENT (the deep audit's both)
─────────────────────────────────────────────────────────────
   the CHAIN (the records' attestations — the CUSTODY):
     the checkpoints' links verified · the card's pins · the
     environment's match — "the handling is as recorded"
        +
   the SIGNATURE (the artifact's own identity — the WHAT):
     the weights' spectral form · the declared signature's
     match — "the artifact IS the declared model"
        |
   the COMPLEMENT: the chain alone could attest the WRONG
   artifact (the records' integrity without the identity); the
   signature alone could match an UNHANDLED artifact (the
   identity without the custody) — the deep audit states BOTH:
   "the records attest the handling; the signature attests the
   artifact" — the two proofs, one statement
```

## 9. Code Examples

The identity's check (the fixture's spectral form — the lab's core):

```python
def weights_signature(weights: dict) -> str:
    """The artifact's own identity: the weights' statistical
    signature (the fixture's simplified spectral form — the
    verified anchor's insight, the academy's scale). The
    signature is the artifact's OWN characteristic — beyond the
    records' attestations, the artifact's 'who I am'."""
    w1 = weights["W1"]
    # the fixture's form: the layers' statistical profile
    profile = {
        "w1_row_means": [round(sum(r) / len(r), 6) for r in w1],
        "w1_row_stds": [round(
            (sum(x * x for x in r) / len(r)) ** 0.5, 6)
            for r in w1],
        "b1_sum": round(sum(weights["b1"]), 6),
    }
    return canonical_digest(profile)


def check_identity(weights: dict, declared: str) -> tuple[bool, str]:
    """The identity's check: the artifact's signature vs. the
    declared — the lineage's verification beyond the hashes. The
    two proofs' complement: the chain attests the handling; the
    signature attests the artifact."""
    actual = weights_signature(weights)
    if actual != declared:
        return False, (f"the identity's mismatch: the artifact's "
                       f"signature {actual[:8]} vs. the declared "
                       f"{declared[:8]} — the artifact is NOT the "
                       "declared model (the records' attestations "
                       "notwithstanding)")
    return True, ("the identity verified: the artifact's signature "
                  "matches the declared — the two proofs' complement "
                  "stated (the chain: the handling; the signature: "
                  "the artifact)")
```

The identity's check is the audit's *deep* form — the artifact's own signature, the lineage's verification that the records alone cannot provide.

## 10. Practical Engineering Scenarios

**Scenario 1 — The environment's mismatch.** The audit's section B: the card's declared environment ("the image X, the framework 2.1") vs. the run's logs' recorded entry ("the image Y — the hot-patched driver") — the *mismatch*: the training's re-run's precondition fails (the declared environment is not the run's environment). The finding: the card's field is wrong (the honest error — the card's update, the PR) or the run's logs are incomplete (the telemetry's gap — the logging's fix); either way, the audit's catch is the *reproducibility's* own (the training that cannot be re-run in the declared environment is the training whose card lies). *The lesson:* the environment's pin is the re-run's precondition — the audit's section B is the supply chain's own gate, and the mismatch is the card's or the logs' own honesty's test.

**Scenario 2 — The wrong artifact, attested.** The deep audit's case: the chain verifies (the checkpoints' links hold, the card's pins match — the records are *consistent*), but the identity's check fails (the weights' signature ≠ the declared — the artifact is *not* the declared model: the wrong checkpoint loaded, the artifact swapped). The chain alone would have passed (the records attest the *handling* — and the handling was internally consistent); the signature catches the *what* (the artifact's own identity — the wrong model, the deep audit's own catch). The finding: the artifact's provenance's investigation (the swap's point — the loading's error or the tamper), and the audit's statement covers both proofs: "the records attest the handling; the signature attests the artifact — and the artifact is wrong." *The lesson:* the two proofs' complement is not the redundancy — it is the *closure*: the chain's gap (the consistent records, the wrong artifact) is the signature's own subject, and the deep audit needs both.

**Scenario 3 — The fixture's exercise (the protocol's validation).** The academy's own training (the S08 tiny model, the re-declared checkpoints) walks the audit's checklist: the section A (the chain's walk — the links hold), the B (the environment's pin — the academy's own: the Python version, the pydantic's — the match), the C (the card's fullness — the batches' digests, the limits' presence), the D (the identity — the weights' signature, the declared match). The audit's report: "the fixture training: the four sections green; the protocol validated; the real run's audit — the same checklist, the production's own walk." The hand-off's delivery: the checklist (the steps, the expected values, the honest labels' forms) — the fourth protocol. *The lesson:* the fixture's exercise is the *procedure's* validation — the audit that has walked the academy's own training is the audit whose steps are proven, and the production's GPU-day arrives with the protocol, not the hope.

## 11. Common Mistakes

1. **The records' sufficiency** — the audit that stops at the chain (the "the records verify, done"): the two proofs' complement — the chain's gap (the wrong artifact, attested) is the signature's subject, and the single proof is the deep audit's own hole.
2. **The environment's assumption** — the audit that trusts the card's declared environment without the logs' match (the "the card says X, fine"): the re-run's precondition is the *match* — the declared vs. the recorded — and the assumption is the reproducibility's own gap.
3. **The fixture's lie** — the audit's subject labeled "the real training" (the academy's own run claimed as the production's): the honest label ("the fixture training: the academy's own") is the audit's own integrity — the bridge's wall, the audit's edition.
4. **The limits' skip** — the audit that does not check the card's known limits' presence (the "the limits are the marketing's"): the limits are the honesty's floor — the auditor's first stop (the 09-08 law), and the skip is the audit's own shallowness.
5. **The checklist's rigidity** — the audit that cannot adapt (the real run's *differences* — the new framework, the different cluster — breaking the checklist's assumptions): the checklist's *form* (the sections, the checks' principles) is the constant; the *values* (the image's specifics, the drivers' versions) are the production's own — and the adaptable checklist is the protocol's own life.
6. **The identity's over-claim** — the spectral form presented as the *complete* identity (the "the signature proves everything"): the fixture's form is the *simplified* signature — the verified anchor's insight, the academy's scale; the production's form (the full spectral analysis) is the real run's own, and the over-claim is the fixture's dishonesty.

## 12. Security Implications

- **The audit as the supply chain's gate:** the real training's artifacts (the weights, the checkpoints) are the fleet's *behavior* — the audit is the gate that verifies the artifacts' provenance before the serving: the 08-10 pin's check, the *audit's* edition (the pre-deployment's deep verification).
- **The identity's adversarial case:** the artifact swap (the wrong model, the tampered weights) is the supply chain's deepest attack — the records' forgery (the consistent chain over the wrong artifact) is the *insider's* sophisticated form, and the signature's check is the attack's own catch: the two proofs' complement is the security's own closure.
- **The environment's poisoning:** the hot-patched driver (the mismatched environment) is the *compute's* supply chain — the poisoned environment (the training's subtle corruption, the 09-08 warning) is the audit's section B's own subject: the match's verification is the poisoning's gate.

## 13. Performance Considerations

- **The audit's cost: the checklist's minutes** — the chain's walk (the O(n) over the checkpoints), the environment's match (the fields' comparison), the card's drill (the batches' digests' verification), the identity's check (the signature's computation — the weights' statistical pass, the O(n) over the parameters): the audit is the *reading* of the artifacts, and the procedure's cost is the minutes at any scale (the GPU-day's artifacts audited in the minutes — the protocol's own economy).
- **The fixture's exercise: the academy's seconds** — the tiny model's checkpoints (the five), the card (the two batches), the identity (the 65 parameters' profile): the *validation's* cost, the protocol's proof.
- **The real run's audit (the production's form):** the same checklist, the larger artifacts (the gigabytes' checkpoints — the *sampled* verification's option: the chain's every link, the identity's sampled profile), the honest line item in the hand-off's checklist.
- **The eval's bridge block (the audit's lines):** the sections' results (the four greens), the findings (the mismatches' catches), the identity's verifications (the signatures' matches), the honest labels' presence — the family's numbers, the adapter's display.

## 14. Engineering Trade-offs

- **The full verification vs. the sampled:** the every-checkpoint walk (the complete — and the long at the real scale) vs. the sampled (the representative links, the endpoints' full): the season's line is the *every link for the chain* (the integrity's own form — the sampled walk is the gap's risk) and the *sampled profile for the identity* (the statistical form's own economy).
- **The fixture's fidelity:** the re-declared checkpoints (the S08 build's own — the *real* fixture: the academy's actual training artifacts) vs. the synthesized (the fake checkpoints for the audit's test): the season's line is the *re-declared real* — the academy's own training as the audit's subject (the honest label, the true exercise).
- **The checklist's delivery:** the document's form (the steps, the values — the *paper* protocol) vs. the code's form (the `AuditChecklist`'s executable — the *tool* the auditor runs): the season's line is the *both* — the document for the counsel's and the auditor's reading, the code for the procedure's own validation (the bridge's gift: the protocol *and* the tool).

## 15. Official References

- The verified anchors (resolved 2026-12-29): yProv4ML (2507.01078, Padovani et al.) — the provenance's capture (the pipeline's lineage: the audit's academic form); the spectral fingerprints (2608.07786, Chen et al.) — the artifact's identity (the weights' signature: the lineage's verification beyond the records — the audit's section D's own anchor).
- The canonical lineage: SLSA's levels (the environment's pin's vocabulary — the provenance's levels, carried); the Model Cards (1810.03993 — the card's fullness's form, the 09-08 anchor).
- The academy's own anchors: `10-01..07` (the bridge's law and the adapters), `09-08/09` (the scaled governance and the serving — the forms the audit renders), `04-08` (the chain — the walk's foundation), `10-07` (the walk's renderer — the audit's own procedure).

## 16. Practical Exercises

1. **The checklist's build** (90 min): the four sections (the checkpoint, the environment, the card, the identity), the fixture training's walk (the S08 artifacts, the honest label) — the lab's §13: the audit's report (the greens, the findings' forms).
2. **The identity's check** (60 min): the weights' signature (the fixture's spectral form), the declared match, the *wrong artifact's* case (the swap caught — the two proofs' complement demonstrated).
3. **The environment's mismatch** (45 min): the declared-vs.-recorded case (the hot-patched driver), the finding's form (the card's or the logs' honesty's test), the fix's path.

*(The full exercise set: `seasons/season-10/exercises/exercise-10-08.md`.)*

## 17. Knowledge Review

1. The audit's four sections: name each and its check's form.
2. The two proofs' complement: what does the chain attest, what does the signature attest — and what is the chain's own gap (the wrong artifact, attested)?
3. The environment's pin: why is the *match* (the declared vs. the recorded) the re-run's precondition — and what does the mismatch catch?
4. The fixture training's label: what is the audit's subject in the academy, and what is the honest label's form?
5. The identity's over-claim: what is the fixture's spectral form (the simplified), and what is the production's own (the full analysis)?

## 18. Chapter Examination

**Question 1 (the deep audit's walk):** The fixture training's artifacts: the five checkpoints, the card (the two batches, the declared environment, the declared signature). Walk the four sections: the chain's links (the walk's result), the environment's match, the card's drill (the limits' presence — the first stop), and the identity's check (the signature's match). State the audit's report's form (the greens, the honest label).

**Question 2 (the complement's case):** The wrong artifact, attested: the chain verifies (the consistent records), the identity fails (the signature's mismatch). Diagnose: what did the chain attest (the handling — internally consistent), what did the signature catch (the artifact — the wrong model), and what is the finding's investigation's form (the swap's point: the loading's error or the tamper)? Why is the single proof (the chain alone) the deep audit's own hole?

**Question 3 (the honesty, the audit's edition):** The production team asks: "can you audit our training run?" Write the honest answer: the protocol delivered (the checklist — the four sections, the steps, the tool), the fixture's validation (the academy's own training — the honest label), and the boundary (the real run's audit is the production's own walk of the same checklist — the bridge's gift, the fourth protocol). What does the *fixture's exercise* prove about the protocol (the steps validated — the procedure, not the hope)?

*(The exam's key, the rubric, and the remediation bank: `assessments/season-10/`.)*

*Chapter 10-08 of the MCP & Agentic AI Engineering Academy's Season 10. The honest notes: the audit's subject in the academy is the fixture training (the honest label — the real run's protocol, validated); the two proofs' complement is the deep audit's both (the chain and the signature); the GPU-day is the production's — the procedure is what arrives. All third-party material cited remains the property of its respective owners.*
