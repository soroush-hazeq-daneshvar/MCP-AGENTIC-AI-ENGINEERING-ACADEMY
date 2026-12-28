# Chapter 08-08 — The Weights Question

```yaml
prerequisites:
  - "Season 08 lessons 08-01..07 (the limits paid: the distance, the liar, the tenants)"
  - "Season 07 lesson 07-10 (the audited learning — the discipline this chapter inherits)"
estimated_time: "3 hours"
lab: "lab-08-08-the-weights-question"
project_anchor: "the weights' policy (the project's governance config)"
```

## 1. Chapter Introduction

The second manifesto's fourth limit: **the weights** — the trajectory store's shape implied the program, the policy space was the license, and the fine-tuning lineage was the map. Season 07 drew the line: the policy space only (the configs, the thresholds, the prompts — changed by the gated, audited PR), the weights out of scope, licensed by the verified latent-strategies paper (2512.20629: the strategy evolution without the fine-tuning). This chapter is the line's *examination*: the weights question, asked at full depth — what changes when the weights change, why the ecosystem's default (the fine-tune) is both powerful and the deepest supply chain, and what the honest path looks like when the constraint (the academy's: no PyTorch, no GPU, no cloud) meets the real need (the fleet's behavior must *improve*).

The chapter's posture is deliberately two-sided: the fine-tuning map is taught as **doctrine** — the verified lineage (AgentBank's 50k trajectories, FireAct's fine-tuning path, the curation study's quality rails, LoRA's low-rank mechanics) is real engineering, cited accurately, and the academy does not caricature it. The line the academy draws is *its own* constraint's line, not a judgment of the map: the constraint is the teacher (raw Python, CPU, offline — the same reason we hand-rolled the framing and the quorum). But the constraint's line has a consequence the chapter makes explicit: **the weights are the deepest supply chain the fleet can consume** — deeper than the vendor's card (07-07), deeper than the platform's defaults — because the weights are the *behavior*: the artifact whose change is invisible in the code review and total in the system's character.

The chapter's deliverable is the *policy*: the weights' governance, stated before any weights exist in the season's build (chapter 09's tiny model is the honest minimum; chapter 10's audit is the discipline). The question is asked first; the build answers second — the order is the chapter's own lesson.

## 2. Learning Objectives

1. Teach the fine-tuning map honestly: the trajectory-to-weights lineage (AgentBank, FireAct), the curation's quality rails, and LoRA's mechanics (the ΔW=BA form — the paper's authority, the chapter's citation).
2. Analyze the weights as the supply chain: the behavior's artifact — the change's invisibility in review, the totality in character; the three consumption points (the base model, the adapter, the policy's learned knobs) and each's provenance need.
3. State the constraint's line and its consequence: what the academy's build (the tiny pure-Python model, chapter 09) *does* prove, what it deliberately does not (the real fine-tune), and why the map is taught rather than skipped.
4. Define the weights' governance policy: the model card's form (the verified Mitchell et al. lineage), the provenance's pin (the data's hash, the seed, the hyperparameters), the two-legged gate's extension (the eval + the battery re-proven against the new behavior).
5. Place the policy space's sufficiency: the honest comparison — what the 07-10 loop (the configs' learning) achieved, what the weights would add, and the trade's terms (the depth of change vs. the depth of audit).

## 3. Prerequisites

- **Lesson 07-10** — the audited learning: the curation's filters, the two-legged gate, the change's PR form. The weights' chapter is this discipline's extension to the deepest artifact.
- **Lessons 08-01..07** — the season's limits (paid): the weights are the fourth, and the earlier three (the distance, the liar, the tenants) are the *environment* the weights would operate in.
- The verified papers (all resolved 2026-12-28): AgentBank (2410.07706), FireAct (2310.05915), the curation study (2607.17205), the latent-strategies license (2512.20629), LoRA (2106.09685), the Model Cards (1810.03993).

## 4. Theory: Detailed Explanation

### 4.1 The fine-tuning map (taught as doctrine)

The verified lineage, each paper's claim stated fairly:

- **AgentBank (2410.07706, Song et al., 2024):** the trajectory-for-capability thesis — 50,000+ interaction trajectories, curated and fine-tuned, generalize the LLM agent's ability. The map's scale: the *data* is the substrate (the trajectories the fleet already records — the 07-10 store's shape), and the fine-tune is the *transfer* (the trajectories become the behavior).
- **FireAct (2310.05915, Chen et al., 2023):** the path — the language agent fine-tuned on its own successful traces; the method's form (the SFT on the task-annotated data) and the gains (the specialized agent beats the prompted one at the trained tasks).
- **The curation study (2607.17205, Han, 2026):** the quality rails — the trajectory data's curation determines the fine-tune's value; the noisy trajectories teach the noise, and the "more data" intuition fails without the filters. The study's conclusion is 07-10's own (the never-the-lucky, the reproducible, the verifiable) — the same insight, one substrate over: the *curation* is the learning's gate, whether the substrate is the config or the weights.
- **LoRA (2106.09685, Hu et al., 2021):** the mechanics — the low-rank adaptation: the weight update ΔW = BA (the product of two small matrices, the rank r far below the full dimension), the adapter's size a fraction of the base, the serving's composability (the base + many adapters — the multi-tenant form, Punica's serving). The paper is the *authority* for the form; chapter 09 builds the mechanics on the small matrices by hand.

The map's honest summary: the trajectory-to-weights pipeline is *real capability engineering* — the fleet that records its traces (we do), curates them (we do), and fine-tunes (we do not) is one step short of the map's full path. The chapter's question is whether that step is the *right* one — and the answer is the trade's terms (§4.4), not a dogma.

### 4.2 The weights as the supply chain (the behavior's artifact)

The supply chain's depth ranking, from the shallow to the deepest:

1. **The platform's defaults** (07-12's interrogation): the retry bounds, the delivery semantics — *visible* in the config, auditable in the review.
2. **The vendor's card** (07-07): the external agent's self-description — *pinned* by the hash, the change is an event.
3. **The learned config** (07-10): the fleet's own knobs, changed by the PR — *derived* from the evidence, the change is a record.
4. **The weights:** the behavior's *parameters* — the change is **invisible in the code review** (the diff is a tensor, not a line), **total in the system's character** (the same prompt, the new behavior), and **opaque in its cause** (which trajectory taught which change? the map is lost in the gradient).

The weights' supply-chain properties, named:

- **The provenance's opacity:** the weights' *data* lineage (which trajectories trained them) is the supply chain's question — the same question as the card's (whose build? which version?) but with the answer *diffuse* (the 50k trajectories, each a contribution's fraction, none individually traceable to a behavior).
- **The review's blindness:** the PR that changes the weights has no readable diff — the review's form (07-10's: the version, the knob, the evidence, the rollback) must be *reconstructed* for the weights: the card as the diff's proxy (the intended use, the training data's summary, the eval's numbers — the *behavior's* description, reviewed instead of the tensor).
- **The rollback's weight:** the config's rollback is one line; the weights' rollback is the *previous artifact* (the stored weights — the versioned artifact, the storage's cost, the pin's necessity).
- **The blast radius's totality:** the config's change touches the named knob; the weights' change touches *every behavior that flows through the model* — the battery's re-proven requirement (the controls must hold against the *new* behavior, not the old's memory).

### 4.3 The constraint's line (and its consequence)

The academy's constraint, restated for this chapter: **no PyTorch, no GPU farm, no cloud training — the raw Python + pydantic + stdlib discipline, offline, CPU, deterministic.** The line's consequence for the weights: the real fine-tune (the 7B model, the GPU cluster, the 50k trajectories) is *out of scope by constraint* — and the honest alternative is the **smallest honest fine-tune**: the tiny model (the seeded MLP over the synthetic trajectory data), the hand-written backprop (the gradient's arithmetic, visible and auditable), the CPU's seconds (the training run, deterministic and reproducible), and the LoRA mechanics *demonstrated* on the small matrices (the ΔW=BA form, the rank-r adaptation — the paper's mechanics, built at the scale where every number can be inspected).

What the tiny build *does* prove (chapter 09's honest claims):

- The **pipeline's shape**: the trajectories → the curation → the training data → the gradient → the new weights → the gated eval — the whole path, at the scale where the audit can see every step.
- The **discipline's transfer**: the curation's filters (07-10's), the card's form, the gate's legs, the pin's provenance — the governance, exercised on the tiny weights, transfers to the real ones because the *questions* are scale-free.
- The **determinism's proof**: the seeded training run reproduces (the same seed, the same data, the same weights — the k=3 gate, applied to the artifacts).

What it *deliberately* does not (the honest limits, stated):

- The **scale's reality**: the 7B model's behaviors, the emergent capabilities, the fine-tune's qualitative shifts — the map's territory, taught not built.
- The **data's reality**: the production trajectories' volume and noise — the synthetic data is the fixture, honestly labeled.
- The **serving's reality**: the adapter's deployment at the inference layer (the Punica form — the multi-tenant serving, the verified anchor) — taught as the lineage, built as the simulated integration.

### 4.4 The trade's terms (the policy space vs. the weights)

The honest comparison — what the 07-10 loop achieved, what the weights would add:

| The axis | The policy space (07-10, built) | The weights (the map, taught) |
|---|---|---|
| The change's depth | the knobs (the thresholds, the prompts) — the *strategy* layer | the parameters — the *behavior* layer, deeper than any knob |
| The audit's form | the diff is readable; the derivation is explicit | the card is the diff's proxy; the data's lineage is the audit |
| The rollback | one config line | the versioned artifact (the stored weights) |
| The evidence's link | the curated trajectories' IDs, one per knob | the training set's *summary* (the diffuse lineage) |
| The blast radius | the named knob's behavior | every behavior through the model |
| The determinism | the config's reproducibility | the seed's reproducibility (the training's determinism — harder, deeper) |
| The cost | the PR's hours | the training's compute + the audit's depth |

The trade's terms, stated: the weights buy the *depth* (the behavior's change the config cannot reach) at the cost of the *audit's opacity* (the lineage's diffusion, the review's blindness, the rollback's weight) — and the academy's line is drawn at the *constraint* (the compute's absence) but the *governance* is built for both (the card, the gate, the pin: the questions are scale-free, and the fleet that answers them for the tiny weights has the form for the real ones).

### 4.5 The governance policy (the chapter's deliverable)

The weights' policy, stated before the build (the season's own rule: the question before the machinery):

```
THE WEIGHTS' POLICY (the governance, stated)
────────────────────────────────────────────
1. THE CARD IS THE DIFF: every weights' artifact carries the model
   card (the verified Mitchell form): the intended use, the training
   data's summary (the curation's filters, the counts, the source),
   the eval's numbers (the families, the before/after), the known
   limits. The card is reviewed; the tensor is not.
2. THE PIN IS THE PROVENANCE: the artifact's digest (the weights'
   hash), the data's digest (the training set's), the seed, the
   hyperparameters — the four-way pin, recorded in the chain. The
   running fleet checks the pin (the drifted weights fail, exactly
   like the changed card).
3. THE GATE HAS THREE LEGS: the eval (the families, no regression),
   the battery (the controls re-proven against the NEW behavior),
   AND the reproducibility (the k=3 training runs, the identical
   weights — the determinism's proof at the artifact's level).
4. THE ROLLBACK IS THE ARTIFACT: the previous weights, versioned
   and stored; the rollback is the one-line switch, tested (the
   drill: the switch executed, the eval re-run, the battery green).
5. THE AMENDMENT IS THE PROCESS: the weights' change follows the
   PR's form (07-10) — the candidate, the evidence, the gate, the
   record — with the card as the diff and the human as the approver.
```

The policy's honest note: it is built for the tiny weights (chapter 09's artifact) and stated for the real ones — the transfer is the *questions*' scale-freeness, and the fleet that skips the policy for the tiny model ("it's just a demo") has already skipped it for the real one.

## 5. Fundamental Concepts

- **The trajectory-to-weights map** — the verified lineage's pipeline: the traces, the curation, the fine-tune, the behavior.
- **The weights as the supply chain's deepest layer** — the behavior's artifact: the review's blindness, the provenance's opacity, the blast radius's totality.
- **The constraint's line** — the academy's raw-Python discipline: the smallest honest fine-tune as the honest alternative.
- **The card as the diff's proxy** — the model card (the verified form): the behavior's description, reviewed instead of the tensor.
- **The four-way pin** — the weights', the data's, the seed's, the hyperparameters' digests: the provenance's record.
- **The three-legged gate** — the eval, the battery (re-proven against the new behavior), and the reproducibility (the k=3 training).
- **The trade's terms** — the depth (the behavior's change) vs. the opacity (the audit's cost): the honest comparison, no dogma.

## 6. Technical Architecture

```
THE WEIGHTS' PLACE IN THE STACK (the season's honest form)
─────────────────────────────────────────────────────────
   the trajectory store (07-10's shape, the fleet's own records)
      |  the curation's filters (the verifiable/resolved/reproducible,
      |  never-the-lucky — the same rails, the weights' substrate)
      v
   the training data (the curated set -> the synthetic features, ch. 09)
      |  the data's digest (the pin's second element)
      v
   the tiny model (the seeded MLP; the hand-written backprop)
      |  the training run (the seed, the hyperparameters — the pin's
      |  third and fourth elements); the LoRA mechanics demonstrated
      v
   the artifact (the weights, versioned) + THE CARD (the diff's proxy)
      |
      v
   the three-legged gate: the eval + the battery + the reproducibility
      |
      v
   the change's record (the PR's form: the card, the pin, the evidence)
      |
      v
   the fleet's runtime (the policy's learned knobs + the weights' seat)
```

## 7. Internal Execution Details

The season project's governance config (the policy's executable form — chapter 10's build, previewed):

```python
class WeightsPolicy(BaseModel):
    """The governance, stated as config (the build's constitution)."""
    card_required: bool = True          # the diff's proxy, always
    pin_required: bool = True          # the four-way provenance
    gate_legs: tuple[str, ...] = ("eval", "battery", "reproducibility")
    reproducibility_k: int = 3         # the training runs' count
    rollback_artifact: bool = True     # the versioned previous
    amendment_process: str = "the PR form (07-10), the human's approval"
```

The policy's enforcement points: the artifact's *entry* (the card's presence, the pin's completeness — the registry refuses the uncarded weights), the change's *gate* (the three legs, asserted), and the runtime's *check* (the pin's verification at the load — the drifted weights fail, the 07-07 discipline, one layer deeper).

## 8. Diagrams

```
THE SUPPLY CHAIN'S DEPTH (the review's visibility, per layer)
──────────────────────────────────────────────────────────────
   the config knob     : [diff: 1 line, readable]   review: YES
   the learned knob    : [diff: 1 line + the derivation's record] review: YES
   the vendor's card   : [diff: the hash's change]  review: YES (the pin's event)
   THE WEIGHTS         : [diff: a tensor, unreadable] review: BLIND
                          -> THE CARD as the diff's proxy:
                             [intended use, data's summary, eval's numbers,
                              known limits] — the behavior's description,
                             reviewed in the tensor's place
   the audit's form, per layer:
     knob -> the derivation · card -> the pin · WEIGHTS -> the card + pin + gate
```

## 9. Code Examples

The card's form (the verified Mitchell lineage, at academy scale — chapter 10's build, previewed):

```python
class ModelCard(BaseModel):
    """The weights' description — the review's substitute for the tensor.
    The form follows the verified lineage (Mitchell et al., 1810.03993)."""
    model_name: str
    version: str
    intended_use: str                  # the tasks, the fleet's seat
    training_data: DataSummary          # the curation's filters, the counts
    eval_results: dict[str, float]     # the families, the before/after
    known_limits: tuple[str, ...]      # the honest boundaries
    weights_digest: str                # the pin's first element
    data_digest: str                   # the pin's second
    seed: int                          # the pin's third
    hyperparameters: dict[str, float]  # the pin's fourth

class DataSummary(BaseModel):
    trajectory_count: int
    curation_filters: tuple[str, ...]   # ("verifiable", "resolved",
                                        #  "reproducible", "never-the-lucky")
    excluded_count: int                 # the honest denominator
    source: str                         # the store's provenance
```

The card's *fields are the audit*: the data's summary carries the curation's rails (the same filters, one substrate over); the eval's numbers carry the before/after (the gate's first leg, recorded); the known limits carry the honesty (the tiny model's scale, stated in the artifact itself).

## 10. Practical Engineering Scenarios

**Scenario 1 — The uncarded artifact's refusal.** The team trains the tiny model (chapter 09's build) and drops the weights into the fleet's seat without the card. The registry refuses (the policy's entry check: the card's absence, the pin's incompleteness — the typed refusal, named). The team's protest ("it's just the demo model!") meets the policy's rationale: the fleet that skips the card for the tiny weights has established the practice for the real ones — and the refusal is the practice's correction. *The lesson:* the governance's scale-freeness is its point: the questions (whose data? which eval? what limits?) are the same at every scale, and the answers' discipline is built at the scale where it is cheap.

**Scenario 2 — The battery's re-proven requirement.** The new weights (the trained artifact) pass the eval (the families improved: the diagnosis's accuracy up) — and the battery's leg finds the *over-ask's* control weakened: the new behavior, trained on the trajectories that included the successful escalations, now escalates more readily (the pattern the training data taught). The gate refuses (the second leg): the quality's gain does not ship with the control's loss — the candidate returns to the curation (the escalation-heavy trajectories' re-examination: the never-the-lucky's next shape — the *successful* trajectory whose lesson is the bad habit). *The lesson:* the battery's leg exists because the weights' blast radius is total — the eval measures the goal's numbers, the battery measures the *character*, and the character's regression is the gate's refusal.

**Scenario 3 — The reproducibility's failure.** The k=3 training runs produce *different* weights (the first: the seed's handling bug — the data's shuffle unseeded; the second: the same, caught). The gate's third leg refuses: the artifact is not reproducible — the fleet cannot audit what it cannot re-produce. The fix (the shuffle's seed, the run's determinism), the re-run (the identical weights, byte-for-byte), the gate's pass — and the pin's meaning restored (the digest is a *promise* about re-derivation, not just a fingerprint). *The lesson:* the reproducibility's leg is the weights' unique gate requirement — the config's determinism is trivial (the file's hash), the training's is earned (the whole pipeline's discipline), and the season's k=3 gate is the proof.

## 11. Common Mistakes

1. **The map's caricature** — dismissing the fine-tuning lineage as "the framework's way": the map is real engineering (the verified papers' claims, fairly stated), and the academy's line is the *constraint's*, not the map's refutation. The honest course teaches the map and draws its own line.
2. **The review's blindness denied** — "we review the weights' PR like any other": the tensor's diff is unreadable; the card is the review's *substitute*, and the policy's card-required is the review's honesty.
3. **The scale's exemption** — the tiny model skipping the governance ("it's a demo"): the practice is the point — the questions are scale-free, and the exemption is the real artifact's vulnerability, rehearsed.
4. **The battery's leg skipped** — the weights gated on the eval alone: the blast radius's totality means the controls must be re-proven (the battery's leg) — the eval's improvement with the character's regression is the candidate that must refuse.
5. **The pin's incompleteness** — the weights' hash without the data's, the seed's, the hyperparameters': the pin's four elements are the re-derivation's *complete* record — the three-legged gate's third leg (the reproducibility) requires all four.
6. **The rollback's hope** — the "rollback to the previous model" without the versioned artifact and the tested drill: the rollback is the *stored* previous plus the *executed* switch (the drill), not the config's intention.

## 12. Security Implications

- **The weights as the attack's target:** the artifact whose corruption is invisible (the tensor's tampering — no diff, no review) and total (the behavior's change) is the highest-value target in the fleet. The pin's runtime check (the load's verification) is the defense — the tampered weights fail the digest, exactly like the changed card (07-07) and the drifted config (07-10): the supply-chain discipline, one layer deeper.
- **The data's poisoning:** the training set's corruption (the adversary's trajectories in the store — the successful-looking runs that teach the wrong lesson) is the weights' supply-chain attack *at the source*. The curation's rails (07-10's filters) are the defense: the never-the-lucky's shape check, the reproducible's requirement — the poisoning's trajectory must pass the filters, and the filters' honesty is the gate.
- **The card's lies:** the card as the diff's proxy is also the card as the *attack's surface* — the mis-described data ("50k curated trajectories" — the count includes the excluded), the inflated eval (the cherry-picked families). The card's *verification* is the countermeasure: the counts' cross-check (the store's own records vs. the card's summary), the eval's re-run (the gate's first leg, independently executed), the two-record doctrine applied to the card.
- **The amendment's coercion:** the "urgent" weights' change (the incident's pressure, the vendor's push) bypassing the PR's form: the policy's amendment process is the human's approval — and the 07-08 pattern (the over-ask's history) applies: the weights' emergency changes are the pattern's newest entry, counted and reviewed.

## 13. Performance Considerations

- **The training's cost (the tiny model's honesty):** the CPU's seconds (the seeded MLP, the synthetic data) — the constraint's gift: the training run is *cheap enough to repeat* (the k=3 gate's three runs cost seconds), which is the reproducibility's economic enabler. The real fine-tune's cost (the GPU-hours) makes the k=3 gate expensive — the trade stated, and the production's form (the checkpoint's discipline) noted as the lineage.
- **The artifact's storage:** the versioned weights (the current + the rollback) — the tiny model's kilobytes vs. the real adapter's megabytes vs. the base's gigabytes: the storage's cost scales with the depth, and the rollback's artifact is the policy's non-negotiable line item.
- **The gate's runtime:** the eval + the battery + the k=3 training — the gate's cost is the battery's (~1s at academy scale) plus the training's (seconds): the gate's total under a minute, the season's CI form. The production's gate (the eval's hours, the training's days) is the enterprise's form — the academy's is the shape, honestly scaled.
- **The eval's weights block (the new family):** the artifact's provenance (the pin's four digests, verified at the load), the gate's legs (the three, green), the reproducibility's runs (the k=3, identical) — the family's numbers, the reconciliation's weights additions.

## 14. Engineering Trade-offs

- **The depth vs. the opacity (§4.4's table, the decision's form):** the weights buy the behavior's change at the audit's cost — the decision is the fleet's *need* (the config's ceiling reached? the behavior's gap the knobs cannot close?) weighed against the governance's maturity (the card, the pin, the gate: built and exercised — the chapter's policy, the next chapter's build). The academy's answer: the governance first, the depth when the need and the maturity meet.
- **The full fine-tune vs. the adapter (the LoRA form):** the full update (the base's retraining — the deepest change, the largest artifact, the total blast radius) vs. the low-rank adapter (the ΔW=BA — the small artifact, the composability, the per-task form): the adapter's form is the multi-tenant fleet's natural citizen (the Punica serving: many adapters, one base — the tenant's adapter as the tenant's behavior). The season's tiny build demonstrates the mechanics; the production's form is the adapter's.
- **The base's choice (the inherited artifact):** the base model is the weights' supply chain's *inherited* layer (someone else's training, someone else's data) — the academy's pin (the base's digest, the card's inherited provenance) is the base's acceptance discipline: the base is consumed *as-is*, pinned and carded (the upstream's card, verified), never re-trained. The two-layer provenance (the base's inherited + the adapter's own) is the honest form.
- **The policy's rigidity vs. the incident's urgency:** the three-legged gate is the weights' change's *cost* — the urgent path (the incident's fix through the weights) is the policy's test: the emergency's form (the fast-tracked gate — the same legs, the compressed timeline, the human's explicit approval) is the doctrine's flexibility (07-12's "the exception path is explicit, written, battery-covered"), not the gate's bypass.

## 15. Official References

- The verified weights lineage (all resolved via the export API, 2026-12-28): *LoRA: Low-Rank Adaptation of Large Language Models* (2106.09685, Hu et al.) — the ΔW=BA mechanics (the chapter's citation for the form chapter 09 builds); *Model Cards for Model Reporting* (1810.03993, Mitchell et al.) — the card's form (the governance's diff's proxy); *AgentBank* (2410.07706, Song et al.) — the trajectory-for-capability thesis; *FireAct* (2310.05915, Chen et al.) — the fine-tuning path; *the curation study* (2607.17205, Han) — the quality rails (07-10's insight, one substrate over); *the latent-strategies license* (2512.20629, Tang) — the policy space's sufficiency, stated by the literature.
- The multi-tenant tie-in: *Punica* (2310.18547, Chen et al.) — the adapters' serving form (the tenants' behaviors, one base).
- The academy's own anchors: `07-10` (the audited learning — the governance's ancestor), `07-07` (the pin — the supply-chain discipline, one layer up), `07-12` (the manifesto's fourth limit — the question this chapter asks).

## 16. Practical Exercises

1. **The card's build** (60 min): the `ModelCard` for the *season's own* tiny model (chapter 09's artifact, pre-described): the intended use, the data's summary (the synthetic provenance, honestly stated), the eval's placeholders, the known limits (the scale, the fixture). The review's substitute, written before the tensor exists — the order's discipline.
2. **The trade's table** (45 min): §4.4's comparison, your own fleet's numbers: the config's ceiling (the knobs' reached limits — where the policy space has done its work), the behavior's gap (the tasks the knobs cannot close), the governance's maturity checklist (the card/pin/gate: built? exercised?). The decision's form, filled.
3. **The poisoning's filter-check** (45 min): the curation's rails against the poisoning shapes (the lucky trajectory, the escalation-heavy "success," the unreproducible "win") — the filters' pass/fail matrix, the two-record doctrine applied to the card's claims.

*(The full exercise set: `seasons/season-08/exercises/exercise-08-08.md`.)*

## 17. Knowledge Review

1. The trajectory-to-weights map's four papers (AgentBank, FireAct, the curation study, LoRA): name each's claim and its place in the pipeline.
2. The supply chain's depth ranking: why are the weights the deepest layer? Name the four properties (the provenance's opacity, the review's blindness, the rollback's weight, the blast radius's totality).
3. The card as the diff's proxy: what does the card carry, and why is the card's *verification* (the counts' cross-check, the eval's re-run) the countermeasure to the card's own lies?
4. The constraint's line: what does the tiny build prove (the pipeline, the discipline, the determinism), and what does it deliberately not (the scale, the data, the serving)?
5. The three-legged gate: the eval, the battery, and the reproducibility — why is the third leg the weights' unique requirement?

## 18. Chapter Examination

**Question 1 (the map, honestly):** State the trajectory-to-weights pipeline (the four papers' places), and the curation study's conclusion's relationship to 07-10's own filters — the same insight, one substrate over. Where does the academy's constraint draw its line, and what is the line's *consequence* (the honest alternative's form)?

**Question 2 (the supply chain):** The fleet's new weights artifact arrives without the card. Walk the refusal (the policy's entry check), the protest's answer (the scale's exemption's fallacy), and the artifact's proper re-entry (the card's fields, the pin's four elements, the gate's three legs) — the governance, end to end.

**Question 3 (the trade):** Your fleet has reached the config's ceiling: the diagnosis's accuracy plateaus at 82% across three quarters of the policy-space learning. The team proposes the real fine-tune (the production LLM, the GPU cluster, the 50k trajectories). Write the decision's analysis: the trade's terms (§4.4's table, applied), the governance's prerequisites (the card/pin/gate at the real scale), and the academy's honest answer (the constraint's line vs. the production's need — the two-liner that states what you would do and what the decision's audit requires).

*(The exam's key, the rubric, and the remediation bank: `assessments/season-08/`.)*

*Chapter 08-08 of the MCP & Agentic AI Engineering Academy's Season 08. The honest notes: the fine-tuning map is real engineering, cited fairly (the verified papers, 2026-12-28); the academy's line is the constraint's own; the governance is built for the scale-free questions. All third-party material cited remains the property of its respective owners.*
