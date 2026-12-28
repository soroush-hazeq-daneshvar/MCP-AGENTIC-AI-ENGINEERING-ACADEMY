# Chapter 08-10 — The Audited Weights

```yaml
prerequisites:
  - "Season 08 lesson 08-09 (the local weights — the artifact this chapter governs)"
  - "Season 07 lesson 07-10 (the audited learning — the loop this chapter extends)"
estimated_time: "3–4 hours"
lab: "lab-08-10-audited-weights"
project_anchor: "the weights' gate + the registry (the project's governance module)"
```

## 1. Chapter Introduction

Chapter 08-09 built the artifact: the tiny model, trained deterministically, the LoRA mechanics demonstrated. This chapter builds the **governance in action**: the audited weights — the 07-10 learning loop extended to the deepest artifact. The change's path, end to end: the **model card** (the diff's proxy — the verified Mitchell form, the behavior's description reviewed in the tensor's place), the **four-way pin** (the weights', the data's, the seed's, the hyperparameters' digests — the provenance's complete record), the **three-legged gate** (the eval's families, the battery's re-proof against the *new* behavior, and the reproducibility's k=3 identical artifacts), the **change's record** (the PR's form: the card, the pin, the evidence's links, the rollback's artifact), and the **runtime's check** (the pin's verification at the load — the drifted weights fail, the 07-07 discipline, one layer deeper).

The chapter's claim is the season's governance thesis, stated at the weights' depth: **a learned change is a PR — and the weights are the PR whose diff is unreadable, so the review's form must be reconstructed around the artifact.** The card is the diff's proxy; the pin is the provenance's promise; the gate is the quality's three legs; the record is the audit's answer. Every element is built in the season project and exercised in the tests: the uncarded artifact's refusal, the gate's three legs' assertions, the rollback's drill, the drift's detection — the governance, machine-checked.

The honest note, riding the chapter: the governance is exercised on the tiny artifact (the kilobytes, the seconds' training) and stated for the real one (the gigabytes, the GPU-days) — the questions are scale-free (whose data? which eval? what limits? who approved?), and the season's answer is the *form* that scales: the same card, the same pin, the same gate, the same record, at any size.

## 2. Learning Objectives

1. Build the weights' registry: the artifact's entry checks (the card's presence and completeness, the pin's four elements) — the uncarded artifact's typed refusal.
2. Build the three-legged gate: the eval's families (the before/after, no regression), the battery's re-proof (the controls against the new behavior — the blast radius's check), and the reproducibility's leg (the k=3 identical digests).
3. Build the change's record: the PR's form for the weights (the card as the diff, the pin as the provenance, the evidence's links, the rollback's artifact, the human's approval).
4. Build the runtime's check: the pin's verification at the load (the drifted weights' refusal), the rollback's drill (the switch, executed and tested).
5. Instrument the eval's weights block: the pin's verification, the gate's legs' numbers, the reproducibility's runs, the drift's absence — the family's numbers, the reconciliation's additions.

## 3. Prerequisites

- **Lesson 08-09** — the artifact (the tiny model, the training's determinism): the governance's subject.
- **Lesson 08-08** — the policy (the card, the pin, the gate, the rollback, the amendment): this chapter is the policy's execution.
- **Lesson 07-10** — the audited learning: the two-legged gate (the eval + the battery), the change's PR form, the decay map — the loop this chapter extends with the third leg and the deeper provenance.
- **Lesson 07-07** — the pin (the card's hash): the discipline this chapter applies to the weights.
- The verified papers: the Model Cards (1810.03993 — the card's form); LoRA (2106.09685 — the adapter's provenance, the per-tenant form); the curation study (2607.17205 — the data's summary's honesty).

## 4. Theory: Detailed Explanation

### 4.1 The registry (the artifact's entry checks)

The weights' registry is the artifact's gate at the *entry* — the fleet's seat refuses the uncarded, the unpinned, the unproven:

```python
class WeightsRegistry:
    """The artifact's entry: the card's presence, the pin's four
    elements, the curve's evidence — the uncarded weights refused."""
    def register(self, artifact: WeightsArtifact) -> Registration:
        if artifact.card is None:
            return Registration(ok=False,
                reason="the uncarded artifact: the card is the diff's "
                       "proxy — the review cannot happen without it")
        missing_pin = [element for element in
                       ("weights_digest", "data_digest", "seed",
                        "hyperparameters") if not getattr(artifact, element)]
        if missing_pin:
            return Registration(ok=False,
                reason=f"the pin's incompleteness: {missing_pin} — the "
                       "re-derivation's record must be total")
        if not artifact.curve:
            return Registration(ok=False,
                reason="the curve's absence: the training's evidence "
                       "is the card's eval's numbers")
        return Registration(ok=True, artifact_id=artifact.digest())
```

The refusal's *teaching* (the error message's form): each refusal names the policy's element and its rationale — the operator reads the *governance's* requirement, not a mystery. The registry's tests: the uncarded artifact (refused), the partial pin (refused), the complete artifact (registered) — the entry's discipline, asserted.

### 4.2 The three-legged gate (the quality's completeness)

The gate's legs, each with its assertion:

- **The eval's leg:** the families re-run against the new behavior — the before/after's numbers (the task's resolution, the trajectory's efficiency, the cost's families), the *no-regression* rule (the shared fields must not degrade: the reconciliation's discipline, applied to the learning). The leg's assertion: the families' table, the before/after, the regression's absence.
- **The battery's leg:** the controls re-proven against the *new* behavior — the 13 scenarios (07-09's battery + the season's branches) run with the new weights in the seat: the delivery's layers, the trust's gates, the Byzantine's vote, the tenant's seams — the *character's* check. The leg's assertion: the battery green, the controls' behaviors unchanged (the over-ask's refusal still refused, the seam's leak still blocked, the liar still outvoted).
- **The reproducibility's leg:** the k=3 training runs — the three artifacts' digests identical (08-09 §4.5's gate, now the change's third leg). The leg's assertion: the three digests, byte-for-byte equal, the re-derivation's promise kept.

The legs' *composition*: any leg's failure refuses the change — the eval's gain does not ship with the character's loss (08-08's scenario 2), the quality's numbers do not ship without the reproducibility's audit (08-09's scenario 3). The gate's record: the three legs' evidence, the candidate's verdict, the human's approval — the change's PR, complete.

### 4.3 The change's record (the PR's form, weights' edition)

The change's entry in the chain (the 07-10 form, extended):

```
THE WEIGHTS' CHANGE (the chain's newest record):
  change_id: wchg-1
  the card: the diff's proxy (the intended use, the data's summary,
    the eval's numbers, the known limits — the card's digest, the
    full card in the registry)
  the pin: the four elements (the weights', the data's, the seed's,
    the hyperparameters' digests — the provenance's complete record)
  the evidence: the gate's three legs (the eval's table, the
    battery's green, the k=3 digests — each leg's record linked)
  the rollback: the previous artifact's digest (the versioned
    weights, stored; the one-line switch, drilled)
  the approver: the human's signature (the review's record)
  the amendment: the policy's process (the PR's form, the
    emergency's explicit path if taken)
```

The record's *forensic power* (the 07-10 question, weights' edition): "who authorized this behavior, on what evidence, with what rollback?" — answered from the links: the card (the behavior's description), the pin (the provenance), the gate (the quality's evidence), the approver (the authority). The question that the code review cannot answer for the tensor, the record answers for the artifact.

### 4.4 The runtime's check (the pin at the load)

The fleet's runtime verifies the pin at every load — the drifted weights' refusal:

```python
def load_weights(registry: WeightsRegistry, artifact_id: str) -> TinyMLP:
    """The runtime's check: the pin's verification at the load — the
    drifted weights fail, exactly like the changed card."""
    artifact = registry.get(artifact_id)
    current_digest = canonical_digest(artifact.weights)
    if current_digest != artifact.weights_digest:
        raise WeightsDrift(
            f"the loaded weights' digest {current_digest} differs from "
            f"the pinned {artifact.weights_digest} — the artifact has "
            "drifted; the re-pin is the human's review, never the "
            "runtime's acceptance")
    return deserialize(artifact.weights)
```

The check's *placement*: the load (the seat's entry) — the drift's detection at the earliest use, the tampered or the corrupted artifact's refusal before any behavior flows. The check's tests: the drifted weights (the tampered tensor — the digest's mismatch, the refusal), the intact artifact (the load's success), the rollback's drill (the previous artifact's load, the behavior's restoration, the battery's re-run — the rollback as the *tested* capability).

### 4.5 The decay map's weights' entries (the maintenance, scheduled)

The weights' artifact joins the decay map (07-10's schedule, the weights' entries):

- **The card's re-review:** per quarter (the intended use's drift — the fleet's seat's evolution, the card's honesty's maintenance).
- **The data's re-curation:** per quarter (the store's new trajectories — the curation's rails' re-run, the *next* candidate's substrate).
- **The eval's re-baseline:** per quarter (the families' drift — the production's distribution's change, the baseline's update).
- **The battery's re-proof:** every run (the CI's leg — the controls against the *current* behavior, always).

The map's weights' entries are the governance's *maintenance* — the artifact's honesty is not a one-time registration but a scheduled discipline, and the decay map is the calendar that keeps it.

## 5. Fundamental Concepts

- **The registry's entry checks** — the card's presence, the pin's completeness, the curve's evidence: the uncarded artifact's typed refusal.
- **The three-legged gate** — the eval (no regression), the battery (the character, re-proven), the reproducibility (the k=3 identical): the quality's completeness.
- **The change's record** — the PR's form, weights' edition: the card as the diff, the pin as the provenance, the evidence's links, the rollback's artifact, the human's approval.
- **The runtime's pin check** — the load's verification: the drifted weights' refusal, the supply-chain discipline at the deepest layer.
- **The rollback's drill** — the versioned previous, the tested switch: the capability, not the hope.
- **The decay map's weights' entries** — the card, the data, the eval (quarterly), the battery (every run): the governance's maintenance.

## 6. Technical Architecture

```
THE WEIGHTS' GOVERNANCE (the project's governance module)
─────────────────────────────────────────────────────────
   the trajectory store -> the curation (the rails) ->
   the training (08-09: the three seeds) -> the ARTIFACT
      |
      v
   the REGISTRY (the entry: the card, the pin, the curve)
      |
      v
   the GATE (the three legs: the eval, the battery, the k=3)
      |
      v
   the CHANGE'S RECORD (the chain: the card, the pin, the evidence,
      the rollback, the approver)
      |
      v
   the RUNTIME (the load's pin check; the drift's refusal)
      |
      v
   the DECAY MAP (the quarterly card/data/eval; the per-run battery)
      |
      v
   the eval's weights block (the family's numbers, the reconciliation)
```

## 7. Internal Execution Details

The gate's implementation (the project's shape):

```python
class WeightsGate:
    """The three legs: the eval, the battery, the reproducibility —
    any leg's failure refuses the change."""
    def __init__(self, eval_runner, battery_runner, retrain_runner):
        self._eval, self._battery, self._retrain = (
            eval_runner, battery_runner, retrain_runner)

    def evaluate(self, candidate: WeightsArtifact,
                 incumbent: WeightsArtifact) -> GateVerdict:
        legs = {}
        legs["eval"] = self._eval.run(candidate, incumbent)
        # the no-regression rule: the families' shared fields
        if any(candidate.families[k] < incumbent.families[k]
               for k in incumbent.families):
            return GateVerdict(committed=False,
                reason="the eval's leg: the regression — the shared "
                       "fields must not degrade")
        legs["battery"] = self._battery.run(candidate)
        if not legs["battery"].green:
            return GateVerdict(committed=False,
                reason="the battery's leg: a control broke against the "
                       "new behavior — the quality's meaning is invalid")
        runs = [self._retrain.run(candidate.config) for _ in range(3)]
        legs["reproducibility"] = len({r.digest for r in runs}) == 1
        if not legs["reproducibility"]:
            return GateVerdict(committed=False,
                reason="the reproducibility's leg: the k=3 digests "
                       "differ — the artifact is not re-derivable")
        return GateVerdict(committed=True, legs=legs,
                          rollback_digest=incumbent.digest())
```

The gate's *order* (the eval, then the battery, then the reproducibility) is the cost's economy: the cheapest leg first (the eval's run), the character's check second (the battery's ~1s), the training's k=3 last (the seconds' cost — the production's hours, the order's same). The gate's record: the three legs' evidence, the verdict, the rollback's digest — the change's PR, assembled.

## 8. Diagrams

```
THE CHANGE'S PATH (the PR, weights' edition)
─────────────────────────────────────────────
   the candidate (the trained artifact + the card + the pin)
      |
      v  the REGISTRY: the entry's checks (the card, the pin, the curve)
      |
      v  the GATE: the three legs
      |     leg 1: the EVAL — the families, the before/after,
      |            the no-regression rule
      |     leg 2: the BATTERY — the controls against the NEW behavior
      |            (the character's check: the over-ask, the seam,
      |             the liar, the delivery — all re-proven)
      |     leg 3: the REPRODUCIBILITY — the k=3 identical digests
      |
      v  the RECORD: the chain's entry (the card's digest, the pin,
      |     the legs' evidence, the rollback's digest, the approver)
      |
      v  the RUNTIME: the load's pin check (the drift's refusal)
      |
      v  the DECAY MAP: the quarterly card/data/eval; the per-run battery

THE ROLLBACK'S DRILL (the tested capability)
──────────────────────────────────────────────
   the incident: the new behavior's regression (the eval's families
     dipped in production — the drift the gate's leg did not catch,
     the distribution's shift)
      -> the switch: the previous artifact's digest (the one line)
      -> the load: the pin's verification (the previous's own pin)
      -> the re-run: the battery (green) + the eval (the baseline)
      -> the record: the rollback's entry (the linked cause, the
         timeline, the review's follow-up: the candidate's re-work)
```

## 9. Code Examples

The card's verification (the two-record doctrine, applied to the card — the lab's §13):

```python
def verify_card(card: ModelCard, store: TrajectoryStore) -> list[str]:
    """The card's claims vs. the store's records: the counts' cross-
    check, the curation's re-run — the card's own honesty's check."""
    discrepancies = []
    curated = curate(store.trajectories())
    if curated.count != card.training_data.trajectory_count:
        discrepancies.append(
            f"the count's lie: the card claims "
            f"{card.training_data.trajectory_count}, the store's "
            f"curation yields {curated.count}")
    if set(curated.filters) != set(card.training_data.curation_filters):
        discrepancies.append("the filters' mismatch: the card's rails "
                              "differ from the store's re-run")
    return discrepancies
# the battery's assertion: the honest card yields [] (the empty list);
# the mis-described card yields the named discrepancies — the card's
# verification as the gate's fourth check (the card's own two-record)
```

The card's verification is the *meta-governance*: the artifact that reviews the artifact's review — the two-record doctrine (07-06/07) applied to the card's claims, the count's cross-check as the join.

## 10. Practical Engineering Scenarios

**Scenario 1 — The character's regression, refused.** The candidate passes the eval (the triage's accuracy up 4%) and *fails* the battery: the new behavior, trained on the trajectories that included the successful escalations, now over-escalates (the over-ask's scenario: the specialist's elevation request pattern shifted — the battery's peer branch's scenario fires on the *new* weights' behavior). The gate refuses (the second leg); the candidate returns to the curation (the escalation-heavy trajectories' re-examination: the *successful* trajectory whose lesson is the bad habit — the never-the-lucky's weights' edition). *The lesson:* the battery's leg is the character's check — the eval measures the goal, the battery measures the *behavior*, and the behavior's regression is the change that must not ship.

**Scenario 2 — The production drift, rolled back.** The gated artifact ships (the three legs green); the production's distribution shifts (the new incident types the training data never saw — the card's known limits, realized); the eval's families dip in the *production* numbers (the drift the gate could not see: the distribution's shift, not the artifact's fault). The rollback's drill: the switch (the previous artifact's digest), the load (the pin's verification), the re-run (the battery green, the eval at the baseline), the record (the rollback's entry: the cause, the timeline, the follow-up — the candidate's re-work with the new data). *The lesson:* the rollback is the *tested* capability (the drill, not the hope), and the drift's honesty is the card's known limits' *maintenance* — the decay map's re-review, scheduled.

**Scenario 3 — The uncarded adapter's refusal.** The tenant's adapter (the per-tenant specialization, 08-09's scenario 2) arrives without the card — "it's just the small update." The registry refuses (the uncarded artifact's typed error); the tenant's protest meets the policy's rationale: the adapter is the tenant's *behavior* (the seam's artifact form, 08-06/07), and the uncarded behavior is the ungoverned behavior — the same refusal, one boundary over. The proper re-entry: the per-tenant card (the tenant's data's summary, the specialization's eval, the known limits), the pin (the adapter's own four elements), the gate (the tenant's eval + the fleet's battery + the k=3). *The lesson:* the governance's scale-freeness is the *seam's* scale-freeness: the questions (whose data? which eval? what limits?) are the same at every boundary, and the refusal is the practice's correction.

## 11. Common Mistakes

1. **The gate's two legs** — the weights gated on the eval alone (the 07-10 form, unextended): the third leg (the reproducibility) is the weights' unique requirement — the artifact that cannot be re-derived cannot be audited, and the two-legged gate ships the coincidence.
2. **The card's decoration** — the card as the marketing (the intended use's inflation, the limits' omission): the card is the *review's substitute* — the card's honesty is the review's honesty, and the verification (the counts' cross-check) is the card's own check.
3. **The rollback's hope** — the "rollback to the previous" without the versioned artifact and the drilled switch: the rollback is the stored previous plus the *tested* switch (the drill's execution, the battery's re-run), not the config's intention.
4. **The pin's partiality** — the weights' digest without the data's, the seed's, the hyperparameters': the pin's four elements are the re-derivation's *complete* record — the three-legged gate's third leg requires all four, and the partial pin is the un-auditable artifact.
5. **The registry's bypass** — the "urgent" artifact loaded without the entry's checks: the emergency's path is the *explicit* form (the fast-tracked gate, the human's signature, the record's annotation) — never the registry's skip, and the bypass is the governance's breach (the amendment's coercion, 08-08 §12).
6. **The decay map's absence** — the weights registered once, never re-reviewed: the card's intended use drifts (the seat's evolution), the data's curation ages (the store's growth), the eval's baseline shifts (the distribution's change) — the quarterly entries are the governance's *maintenance*, and their absence is the artifact's slow dishonesty.

## 12. Security Implications

- **The tampered artifact's path, closed:** the runtime's pin check is the tamper's last defense (the registry's entry, the gate's legs, the record's links — the chain of checks, each independent): the adversary who substitutes the weights meets the digest's mismatch at the load, and the substitution's *attempt* is the refusal's record (the drift's audit — the tamper's evidence, even when the tamper fails).
- **The card's lie as the social engineering:** the mis-described card (the inflated data, the cherry-picked eval) is the *human* attack — the reviewer's deception. The card's verification (the counts' cross-check, the eval's re-run) is the countermeasure, and the *independent* re-run (the gate's first leg, executed by the fleet, not reported by the trainer) is the card's lie's structural defense.
- **The adapter's supply chain (restated, at the gate):** the per-tenant adapter is the tenant's behavior — the adapter's uncarded arrival is the ungoverned behavior's injection (the seam's artifact form): the registry's refusal extends to the adapters, and the tenant's card is the tenant's *contract* with the fleet's governance.
- **The k=3's adversary:** the reproducibility's leg is also the *integrity's* check: the artifact whose training cannot be re-derived may be the artifact whose training *was not what the card claims* (the poisoned data's substitution, the hidden hyperparameters) — the three identical digests are the provenance's *proof*, not the process's ceremony.

## 13. Performance Considerations

- **The gate's runtime (the honest scale):** the eval's leg (the families' run — the scripted scenarios' seconds), the battery's leg (the ~1s), the reproducibility's leg (the three training runs — the seconds at the tiny scale): the gate's total under a minute, the CI's form. The production's gate (the eval's hours, the training's days) is the enterprise's form — the *order* is the same (the cheapest first), and the order is the cost's economy, scaled.
- **The registry's footprint:** the artifacts' storage (the current + the rollback: the kilobytes at the tiny scale; the adapter's megabytes; the base's gigabytes at the real) — the rollback's artifact is the policy's non-negotiable line item, and the storage's cost is the honesty's price.
- **The runtime's check's cost:** the load's digest (the canonical serialization's hash — the milliseconds at the kilobytes, the seconds at the gigabytes): the check's cost is the load's latency's term, and the term is the supply chain's cheapest defense.
- **The eval's weights block (the family's numbers):** the pin's verification (the four digests, checked), the gate's legs (the three, green), the reproducibility's runs (the k=3, identical), the drift's absence (the runtime's check, clean) — the four numbers, the reconciliation's weights additions, the family's honesty.

## 14. Engineering Trade-offs

- **The gate's depth vs. the change's speed:** the three legs (the eval, the battery, the k=3) are the change's *cost* — the urgent path's temptation (the two legs, the "quick" update) is the governance's test: the emergency's form (the same legs, the compressed timeline, the human's explicit signature) is the doctrine's flexibility, not the gate's bypass (07-12's exception path, weights' edition).
- **The card's fullness vs. the reviewer's time:** the card's completeness (the data's summary, the eval's numbers, the limits) is the review's *substitute* — the thin card (the "see the training log" deferral) is the review's abdication. The card's fullness is the artifact's honesty, and the reviewer's time is the honesty's budget.
- **The rollback's storage vs. the risk's cost:** the versioned previous (the storage's line item) against the rollback's absence (the risk's line item): the drill's cost (the storage + the test) is the incident's insurance, and the insurance's price is the smallest in the season's trade table.
- **The reproducibility's k vs. the training's cost:** the k=3 runs (the threefold training's cost) against the artifact's auditability: the k is the *policy's* number (the config's term), and the production's form (the checkpoint's discipline — the *one* run, the checkpoints' re-derivation) is the lineage's optimization, noted honestly as the scale's difference.

## 15. Official References

- The verified authority for the card's form: *Model Cards for Model Reporting* (1810.03993, Mitchell et al. — resolved via the export API, 2026-12-28) — the intended use, the training data, the eval's numbers, the known limits: the chapter's card is the form at the academy's scale.
- The verified lineage: *LoRA* (2106.09685, Hu et al.) — the adapter's provenance (the frozen base, the per-task form — the registry's adapter's extension); *the curation study* (2607.17205, Han) — the data's summary's honesty (the card's counts, the curation's rails); *Punica* (2310.18547, Chen et al.) — the multi-tenant adapters' serving (the tenant's behavior's form).
- The academy's own anchors: `08-08` (the policy — this chapter's constitution), `08-09` (the artifact — this chapter's subject), `07-10` (the loop — the two-legged gate this chapter extends), `07-07` (the pin — the discipline, one layer deeper), `07-06/07` (the two-record doctrine — the card's verification).

## 16. Practical Exercises

1. **The registry and the gate's build** (90 min): the entry's checks (the uncarded, the partial pin — each refused, named), the three legs (the eval's no-regression, the battery's re-proof, the k=3 identical), the verdict's record — the lab's §13: the governance, end to end.
2. **The rollback's drill** (45 min): the versioned previous, the switch's execution, the load's verification, the battery's re-run — the tested capability; the drift's injection (the tampered tensor) and the runtime's refusal — the pin's defense, exercised.
3. **The card's verification** (45 min): the honest card's cross-check (the empty discrepancies), the mis-described card's catch (the count's lie, the filters' mismatch) — the two-record doctrine, applied to the governance's own artifact.

*(The full exercise set: `seasons/season-08/exercises/exercise-08-10.md`.)*

## 17. Knowledge Review

1. The registry's three entry checks (the card, the pin, the curve): name each and its refusal's rationale — the uncarded artifact's typed error.
2. The three-legged gate: the eval's no-regression, the battery's character's check, the reproducibility's k=3 — why is the third leg the weights' unique requirement?
3. The change's record: the PR's form, weights' edition — the five fields (the card, the pin, the evidence, the rollback, the approver) and the forensic question each answers.
4. The runtime's pin check: the load's verification, the drift's refusal — the supply-chain discipline at the deepest layer; the tamper's *evidence* (the refusal's record).
5. The decay map's weights' entries: the quarterly card/data/eval, the per-run battery — the governance's maintenance, scheduled.

## 18. Chapter Examination

**Question 1 (the gate's walk):** The candidate artifact arrives: the eval shows the triage's accuracy +4% with the cost's family −2%; the battery shows the over-ask's scenario firing on the new behavior; the k=3 runs show two identical digests and one different. Walk the gate: each leg's verdict, the refusal's reason, and the candidate's path back (the curation's re-examination, the shuffle's seed's fix — the two failures' different remedies).

**Question 2 (the record's forensic):** Six months later, the question: "who authorized this behavior, on what evidence, with what rollback?" — walk the answer from the record: the card's digest (the behavior's description), the pin's four elements (the provenance), the legs' evidence (the quality), the rollback's digest (the tested switch), the approver's signature (the authority). State the one question the record *cannot* answer (the tensor's diff — the review's blindness) and the card's role as its substitute.

**Question 3 (the honesty):** The governance is exercised at the tiny scale and stated for the real one. Name the scale-free elements (the card, the pin, the gate, the record, the decay map) and the scale-dependent costs (the training's time, the storage, the gate's runtime), and write the two-liner the production team needs: what transfers unchanged, and what must be re-budgeted.

*(The exam's key, the rubric, and the remediation bank: `assessments/season-08/`.)*

*Chapter 08-10 of the MCP & Agentic AI Engineering Academy's Season 08. The honest notes: the governance is exercised on the tiny artifact (the kilobytes, the seconds) and stated for the real one (the questions are scale-free); the card is the diff's proxy, the pin is the provenance's promise, the gate is the quality's three legs, and the record is the audit's answer. All third-party material cited remains the property of its respective owners.*
