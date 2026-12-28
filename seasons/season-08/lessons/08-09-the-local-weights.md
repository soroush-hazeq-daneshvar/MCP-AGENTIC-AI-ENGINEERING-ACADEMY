# Chapter 08-09 — The Local Weights

```yaml
prerequisites:
  - "Season 08 lesson 08-08 (the weights question — the policy this chapter builds under)"
  - "Season 07 lesson 07-10 (the curation's rails — the training data's filters)"
estimated_time: "4–5 hours"
lab: "lab-08-09-local-weights"
project_anchor: "the tiny model + the training run (the project's weights module)"
```

## 1. Chapter Introduction

Chapter 08-08 asked the question and stated the policy; this chapter builds the smallest honest answer: **the local weights** — a tiny neural network (a seeded MLP over synthetic trajectory data), trained by **hand-written backpropagation in pure Python**, on the CPU, in seconds, deterministically. No PyTorch, no numpy even (the arithmetic is lists and sums — the rawest form the discipline permits), no GPU, no cloud. The build's purpose is not the model's capability (the tiny MLP learns a small, honest function: the incident's triage score from the synthetic features); the purpose is the **pipeline's visibility** — every step of the weights' path (the data, the forward pass, the loss, the gradient, the update, the artifact) is a line of readable Python, auditable at a glance, and the whole path is what chapter 10 will gate, pin, and card.

The chapter also builds the **LoRA mechanics, demonstrated**: the ΔW=BA form (the paper's authority — 2106.09685, verified 2026-12-28) on the small matrices — the low-rank adaptation of the trained model's weights, built by hand, so the form that dominates the real ecosystem (the adapters, the multi-tenant serving) is *understood structurally*, not just cited. The rank-r demonstration: the tiny model's weight matrix (say 12×8), the adaptation as the product of a 12×2 and a 2×8 pair (the rank-2 update, the ΔW that changes the behavior at a fraction of the parameters) — the arithmetic visible, the mechanics owned.

The honest notes, riding the whole chapter: the model is tiny (the synthetic data, the seeded functions — the capability is a fixture, not a claim); the training is real (the gradient's arithmetic is the genuine backpropagation — the same mathematics the GPU farms run, at the scale where the audit can see it); the determinism is total (the seeded shuffle, the seeded initialization, the k=3 reproduction — the artifact's re-derivation, proven). What the build teaches is the *pipeline*, and the pipeline is what the governance (chapter 10) governs.

## 2. Learning Objectives

1. Build the tiny model: the seeded MLP (the initialization's arithmetic, the layers, the forward pass) — every component in readable pure Python.
2. Build the training data honestly: the synthetic trajectories (the seeded features from the fleet's shapes: the saturation, the OOM, the latency), the curation's rails applied (the same filters, the weights' substrate), the data's digest.
3. Implement the backpropagation by hand: the loss (the mean squared error), the gradient's derivation (the chain rule, line by line), the update (the learning rate, the epoch's loop) — the mathematics visible, no autograd's magic.
4. Demonstrate the LoRA mechanics: the ΔW=BA form on the small matrices (the rank-r adaptation, the frozen base, the adapter's update) — the paper's form, built and inspected.
5. Prove the determinism: the seeded run's reproduction (the k=3 gate's identical weights — the artifact's re-derivation), the training curve's stability, the artifact's digest.

## 3. Prerequisites

- **Lesson 08-08** — the policy (the card, the pin, the gate) and the constraint's line: this chapter is the policy's build.
- **Lesson 07-10** — the curation's rails (the filters the training data applies): the same discipline, the weights' substrate.
- The verified papers: LoRA (2106.09685 — the ΔW=BA mechanics' authority); the curation study (2607.17205 — the data's quality rails); AgentBank/FireAct (the map this build's *shape* mirrors, at the honest scale).
- The mathematics: the MLP's forward pass (the matrix-vector product, the activation), the MSE's loss, the chain rule — the season's only mathematical prerequisite beyond the arithmetic, and the chapter derives every step.

## 4. Theory: Detailed Explanation

### 4.1 The tiny model (the seeded MLP)

The model's honest size: an input layer of 6 features (the synthetic trajectory's summary: the saturation's level, the OOM's presence, the latency's tail, the delegations' count, the retries' rate, the escalations' count), one hidden layer of 8 units (the ReLU activation — the piecewise linearity), and an output of 1 (the triage score: the incident's priority, the target the training data carries). The parameters: 6×8 + 8 = 56 weights in the first layer, 8×1 + 1 = 9 in the second — **65 parameters**, the artifact's size (a list of floats, the digest's subject).

The initialization (the seeded form): the He initialization's shape (the Gaussian's draw scaled by the fan-in's root — the variance's discipline), the seed fixed (the run's determinism from the first line):

```python
class TinyMLP:
    """The seeded MLP: 65 parameters, pure Python, every line auditable."""
    def __init__(self, seed: int = 42):
        rng = random.Random(seed)
        self.W1 = [[rng.gauss(0, 1) * (2 / 6) ** 0.5 for _ in range(6)]
                   for _ in range(8)]      # 8x6, the He scale
        self.b1 = [0.0] * 8
        self.W2 = [[rng.gauss(0, 1) * (2 / 8) ** 0.5 for _ in range(8)]]
        self.b2 = [0.0]
```

The forward pass (the readable form): the hidden layer's pre-activation (the dot products), the ReLU, the output's dot product — three loops, no libraries. The model's *function* is honest: the triage score is a synthetic target (the seeded function of the features, plus the noise), and the training's goal is the recovery of the function — the *learning*, demonstrated at the scale where the loss's descent can be watched.

### 4.2 The training data (the synthetic trajectories, curated)

The data's generation: the synthetic trajectory's features drawn from the fleet's shapes (the seeded distributions: the saturation at the OOM incidents high, the latency's tail at the geographic incidents wide) and the target computed by the *known* synthetic function (the ground truth the training recovers) plus the seeded noise (the realism's dose). The curation's rails, applied to the *weights'* substrate:

- **The verifiable:** each trajectory carries its evidence links (the synthetic chain's digests — the same form as the real store's).
- **The resolved:** the incident's outcome (the target's label is the resolution's record, not the abandonment's).
- **The reproducible:** the trajectory's regeneration (the seed's function — the fixture's determinism).
- **The never-the-lucky:** the trajectory whose features are *wrong* but the target is *good* (the seeded "lucky" fixtures, planted deliberately) — the shape check (07-10's) excludes them: the same filter, the weights' substrate, the same lesson (the lucky trajectory teaches the wrong function with the success story's confidence).

The data's digest (the pin's second element): the canonical JSON of the curated set (the features and the targets, sorted, hashed) — the training's *input*, pinned before the run.

### 4.3 The backpropagation, by hand

The mathematics, derived in the chapter's notation (the pure-Python form's correspondence, line by line):

**The forward pass** (one example): `h_pre = W1·x + b1` (the 8 pre-activations), `h = ReLU(h_pre)`, `y = W2·h + b2` (the scalar output). **The loss** (the batch's mean squared error): `L = mean((y - t)²)` — the target's `t`, the prediction's `y`.

**The gradient's derivation** (the chain rule, backwards):
- `∂L/∂y = 2(y - t)/N` (the MSE's derivative, the batch's normalization).
- `∂L/∂W2[i][j] = ∂L/∂y · h[j]` (the output layer's weight: the error times the hidden activation).
- `∂L/∂h[j] = ∂L/∂y · W2[0][j]` (the hidden layer's error signal).
- `∂L/∂h_pre[j] = ∂L/∂h[j] · (h_pre[j] > 0)` (the ReLU's derivative: 1 where active, 0 where not — the dead-unit's honesty).
- `∂L/∂W1[i][j] = ∂L/∂h_pre[i] · x[j]` (the first layer's weight: the error signal times the input).

**The update** (the gradient's descent): `W -= lr · ∂L/∂W` — the learning rate (the config: 0.05, the honest value for the scale), the epoch's loop (the batch's pass, the shuffle's *seeded* order — the determinism's requirement, §4.5).

The implementation is ~40 lines of pure Python — the loops' correspondence to the derivation's lines is one-to-one, and the lab's §13 builds it with the assertions at each step (the gradient's *check*: the numerical gradient's comparison — the hand-derived gradient vs. the finite difference, the agreement to the tolerance — the backprop's own test, the classic check, built here because the autograd's absence demands it and the audit deserves it).

### 4.4 The LoRA mechanics, demonstrated

The paper's form (the authority, verified): the weight update as the low-rank product — `W' = W + ΔW` where `ΔW = B·A`, the `B` (the output's dimension × r) and the `A` (the r × the input's dimension), the rank `r` far below the full — the *adaptation* without the full retraining.

The demonstration at the tiny scale: the trained model's `W1` (the 8×6 matrix, 48 parameters) is the **frozen base** (the trained artifact, pinned); the adaptation is the rank-2 update: `B` (8×2) and `A` (2×6) — 16 + 12 = **28 parameters instead of 48** (the 58% reduction, the honest number at the tiny scale; the paper's 10,000× at the real scale, the same form). The adaptation's training: *only* `B` and `A` receive the gradient (the frozen base's rows untouched — the mechanics' point: the adapter's update is the product's gradient, `∂L/∂B = ∂L/∂h_pre · A^T` and `∂L/∂A = B^T · ∂L/∂h_pre`, the chain rule through the product) — the *specialization* (the new synthetic task: the triage's score with a different target function) learned *without* the base's retraining.

The demonstration's honest lessons: the adapter's **composability** (the base + the per-task adapters — the Punica serving's form, one boundary up: the multi-tenant fleet's *behavior* as the tenant's adapter), the update's **locality** (the base unchanged — the rollback is the adapter's removal, the blast radius's containment, one layer deeper), and the form's **scale-freeness** (the ΔW=BA at the 8×6 and at the 4096×4096 is the same mathematics — the constraint's scale-down changes the size, not the form).

### 4.5 The determinism's proof (the k=3 reproduction)

The training run's determinism is the artifact's audit condition (08-08's policy: the reproducibility's leg):

- **The seeded order:** the initialization's seed, the shuffle's seed, the data's seed — the three seeds in the config, and the run's *whole* randomness drawn from them (the `random.Random(seed)` instances, isolated per use — the global state's absence, the purity's discipline).
- **The k=3 gate:** three independent runs (the same seeds, the same data, the same hyperparameters) — the three artifacts' digests **identical**, byte-for-byte (the canonical serialization of the weights, hashed). The gate's assertion is the reproducibility's proof: the artifact is a *function* of its recorded inputs, not a coincidence of the machine's mood.
- **The curve's stability:** the training's loss curve (the per-epoch's MSE) is part of the artifact (the card's eval's numbers, the before/after) — the descent's shape reproduced across the runs, the learning's evidence.

The determinism's honest limits: the floating-point's order-sensitivity (the pure-Python sums are sequential, hence deterministic on a given interpreter — and the cross-platform's caveat is stated in the card's known limits: the artifact's reproduction is the *same interpreter's* guarantee, the production's form adds the platform's pin).

## 5. Fundamental Concepts

- **The tiny model** — the seeded MLP (65 parameters): the pipeline's visible form.
- **The curated training data** — the synthetic trajectories with the curation's rails (the same filters, the weights' substrate): the data's digest, the pin's second element.
- **The hand-written backprop** — the chain rule's derivation and the pure-Python loops: the gradient's check (the numerical comparison), the autograd's absence as the audit's presence.
- **The LoRA form** — ΔW=BA: the frozen base, the adapter's update, the rank-r adaptation — the mechanics demonstrated, the composable behavior.
- **The three seeds** — the initialization, the shuffle, the data: the determinism's sources, the reproduction's guarantee.
- **The k=3 gate** — the identical artifacts: the reproducibility's proof, the training's audit condition.
- **The artifact** — the versioned weights + the curve: the digest's subject, the card's companion.

## 6. Technical Architecture

```
THE WEIGHTS' PIPELINE (the honest scale)
──────────────────────────────────────────
   the synthetic trajectories (the seeded features, the known function
     + the noise) -> the curation's rails (the 4 filters) ->
   the training data (the digest: the pin's 2nd element)
      |
      v
   the tiny model (the seed: the pin's 3rd element; the He init)
      |
      v
   the training loop (the hand-written backprop; the shuffle's seed;
     the hyperparameters: the pin's 4th element; the loss curve)
      |
      v
   the artifact: the weights (the canonical serialization -> the
     digest: the pin's 1st element) + the curve (the card's numbers)
      |
      v
   the LoRA demonstration: the frozen base + the adapter (B, A) ->
     the specialization without the retraining (the composability's
     lesson, the multi-tenant behavior's form)
      |
      v
   the k=3 gate (chapter 10's third leg): the identical digests —
     the reproducibility, proven
```

## 7. Internal Execution Details

The training loop's core (the project's shape — the pure-Python discipline):

```python
def train(model: TinyMLP, data: list, *, epochs: int, lr: float,
          shuffle_seed: int) -> list[float]:
    """The hand-written backprop: the batch's pass, the gradient's
    descent, the seeded order — every line the derivation's peer."""
    rng = random.Random(shuffle_seed)
    curve = []
    for epoch in range(epochs):
        order = list(range(len(data)))
        rng.shuffle(order)                      # the seeded shuffle
        epoch_loss = 0.0
        for idx in order:
            x, t = data[idx]
            # the forward pass (the readable form)
            h_pre = [sum(w * xi for w, xi in zip(row, x)) + b
                     for row, b in zip(model.W1, model.b1)]
            h = [max(0.0, v) for v in h_pre]     # the ReLU
            y = sum(w * hi for w, hi in zip(model.W2[0], h)) + model.b2[0]
            # the loss
            err = y - t
            epoch_loss += err * err
            # the backward pass (the chain rule, line by line)
            dy = 2.0 * err / len(data)          # the MSE's derivative
            for j in range(8):
                dw2 = dy * h[j]                  # the output's gradient
                model.W2[0][j] -= lr * dw2
            dh = [dy * model.W2[0][j] for j in range(8)]
            dh_pre = [dh[j] * (1.0 if h_pre[j] > 0 else 0.0)
                      for j in range(8)]         # the ReLU's gate
            for i in range(8):
                for j in range(6):
                    model.W1[i][j] -= lr * dh_pre[i] * x[j]
                model.b1[i] -= lr * dh_pre[i]
        curve.append(epoch_loss / len(data))
    return curve
```

*(Note the gradient's order in the `W2` update: the loop computes the weight's gradient from the error signal and the hidden activation — the derivation's §4.3, line for line. The lab adds the numerical gradient's check: the finite difference vs. the hand-derived, the agreement asserted.)*

The artifact's serialization (the canonical form): the weights as the nested lists (the JSON, sorted keys, the seeded order) — the digest over the canonical bytes; the curve as the list (the card's numbers). The k=3 runs: the three artifacts' digests compared — the gate's assertion.

## 8. Diagrams

```
THE TINY MODEL (the honest size)
─────────────────────────────────
   the features (6): [saturation, oom, latency_tail,
                      delegations, retries, escalations]
        |
        v
   [ W1: 8x6 | b1: 8 ]   ->  h_pre -> ReLU -> h (8)
        |
        v
   [ W2: 1x8 | b2: 1 ]   ->  y (the triage score)
   the parameters: 65 (the artifact's kilobytes)

THE LoRA FORM (the frozen base + the adapter)
──────────────────────────────────────────────
   the base: W1 (8x6, FROZEN — the trained artifact, pinned)
   the adapter: B (8x2) x A (2x6) = the rank-2 update
   the specialized model: W' = W1 + B·A
   the parameters' arithmetic: 28 (the adapter) vs. 48 (the full)
   the rollback: the adapter's removal — the base, intact
```

## 9. Code Examples

The LoRA demonstration's core (the lab's §13):

```python
def lora_adapt(base: TinyMLP, data: list, *, rank: int = 2,
               lr: float, epochs: int, seed: int) -> tuple:
    """The specialization without the retraining: the frozen base,
    the adapter's (B, A) trained — the delta-W = B·A form."""
    rng = random.Random(seed)
    B = [[rng.gauss(0, 0.1) for _ in range(rank)] for _ in range(8)]
    A = [[rng.gauss(0, 0.1) for _ in range(6)] for _ in range(rank)]
    for epoch in range(epochs):
        for x, t in data:
            # the forward pass THROUGH the delta: W1' = W1 + B·A
            h_pre = [sum((base.W1[i][j] + sum(B[i][k] * A[k][j]
                        for k in range(rank))) * x[j]
                        for j in range(6)) + base.b1[i]
                     for i in range(8)]
            # ... the backward pass: the gradients flow to B and A
            # ONLY (the base is frozen) — the chain rule through
            # the product: dL/dB[i][k] += dh_pre[i] * A[k][j] * x[j],
            #              dL/dA[k][j] += dh_pre[i] * B[i][k] * x[j]
            ...
    return B, A

# the specialization's check: the base's digest UNCHANGED (the frozen
# discipline), the adapter's task learned, the rollback = the removal
```

The demonstration's assertions: the base's digest before/after (identical — the frozen discipline proven), the adapter's task's loss (descended — the specialization learned), the rollback's drill (the adapter removed: the base's behavior restored, the containment demonstrated).

## 10. Practical Engineering Scenarios

**Scenario 1 — The lucky trajectory's exclusion.** The training set's curation runs on the seeded data: 100 trajectories, 12 excluded by the filters — 4 unverifiable (the missing evidence links), 3 unresolved, 1 unreproducible, **4 lucky** (the planted fixtures: the features pointing at the OOM, the target claiming the saturation — the wrong function's success stories). The training's A/B: the full set (the 100, lucky included) vs. the curated (the 88) — the full-trained model's error on the *clean* holdout is higher (the lucky trajectories bent the function), the curated-trained model's is lower: the curation's value, *measured in the weights' own metric*. *The lesson:* the filters' discipline is the learning's quality at every substrate — and the weights are the substrate where the lucky trajectory's cost is invisible (the function bends, no diff shows it).

**Scenario 2 — The adapter's tenant.** The multi-tenant fleet's behavior question (08-06/07): the tenants' different triage needs (the tenant A's payment-incidents weigh the latency's tail; the tenant B's billing-incidents weigh the saturation). The LoRA form's answer: the *shared base* (the fleet's general triage, trained once, pinned) + the *per-tenant adapters* (the rank-2 updates, one per tenant — each trained on the tenant's own curated trajectories) — the behavior's composability, the isolation's artifact form (the tenant's adapter is the tenant's *behavior*, and the adapter's audit is the tenant's own: the card's per-adapter form). *The lesson:* the multi-tenant serving's shape (the Punica form) is the *governance's* shape too — the adapter's per-tenant provenance is the seam's artifact form, and the rollback (the adapter's removal) is the containment's.

**Scenario 3 — The reproduction's failure, caught.** The k=3 gate's first run produces a *different* digest than the second and third (which agree). The postmortem's walk: the first run's config carried an unseeded shuffle (the `random.shuffle` on the global state — the bug the discipline exists to catch). The fix (the `Random(shuffle_seed)` instance), the re-run (the three digests identical), the pin's meaning (the digest is the *function's* fingerprint, the re-derivation's promise) — and the gate's third leg's value, demonstrated in its own failure. *The lesson:* the reproducibility is the artifact's *audit condition* — the weights that cannot be re-derived cannot be trusted, and the k=3 gate is the check that makes the trust earned.

## 11. Common Mistakes

1. **The autograd's nostalgia** — "nobody writes backprop by hand": the constraint is the teacher (the audit's visibility — every gradient line checked), and the hand-written form is the *understanding* the platform's magic hides. The numerical gradient's check is the hand's own verification.
2. **The unseeded shuffle** — the training's order drawn from the global state: the artifact's irreproducibility, the k=3 gate's failure (scenario 3), the pin's broken promise. The three seeds are the determinism's *whole* source.
3. **The data's shortcut** — the raw trajectories without the curation's rails: the lucky trajectory's bend (scenario 1) — the filters are the weights' quality gate, not the config's decoration.
4. **The LoRA's magic word** — citing the adapter without the mechanics: the demonstration (the frozen base, the product's gradient, the rank-r arithmetic) is the difference between the citation and the understanding — and the form's audit (the base's unchanged digest) is the mechanics' proof.
5. **The capability's overclaim** — the tiny model's triage score presented as "the fleet's learned diagnosis": the honest build's claims are the pipeline (the data, the gradient, the artifact, the gate), never the scale's capability. The card's known limits state it.
6. **The curve's cherry-pick** — the training's loss curve trimmed to the descent's flattering epochs: the curve is the card's evidence, and the evidence's honesty is the full descent (the plateau, the noise, the final value — the whole story).

## 12. Security Implications

- **The data's poisoning, at the build:** the training set's curation is the poisoning's defense (08-08 §12): the rails (the verifiable, the reproducible, the never-the-lucky) are the poisoned trajectory's obstacles — and the lab's planted fixtures (the lucky four) are the poisoning's *benign* rehearsal, the filters' value measured in the model's own error.
- **The artifact's tampering:** the weights' digest (the pin's first element) is the tamper's defense — the runtime's load checks the digest (chapter 10's build), and the tampered weights fail exactly like the changed card: the supply-chain discipline, one layer deeper.
- **The adapter's supply chain:** the per-tenant adapter is the tenant's behavior — the adapter's provenance (the tenant's own card, the data's digest, the seed) is the seam's artifact form: the adapter that arrives uncarded is the tenant's uncarded behavior, and the registry's refusal (08-08's policy) extends to it.
- **The seed's secrecy fallacy:** the seed as the "secret" (the model's protection): the seed is the *provenance's record*, not the security's key — the pinned seed is the audit's condition (the re-derivation), and the model's protection is the pin's *verification*, never the seed's obscurity.

## 13. Performance Considerations

- **The training's cost (the honest scale):** the 65-parameter model, the 88-example curated set, the 200 epochs — the pure-Python loop's ~1-2 seconds on the CPU (the interpreter's arithmetic, no vectorization): the constraint's gift (the k=3 gate's three runs cost seconds) and the honest limit (the real model's cost is the GPU farm's — the map's territory, taught not built).
- **The memory's footprint:** the artifact's kilobytes (the 65 floats + the curve), the training's working set (the data's list — the kilobytes more): the whole pipeline's footprint is the smallest in the season — the scale's honesty, quantified.
- **The LoRA update's cost:** the adapter's forward pass (the product's extra term: the 8×2 and the 2×6 — the 28 extra multiply-adds per hidden unit) — the ~20% latency's cost at the tiny scale; the paper's form at the real scale (the adapter's serving overhead, the Punica batching's optimization) is the lineage's note.
- **The eval's weights block (the numbers):** the artifact's digest (the pin, verified), the curve's final loss (the before), the adapter's specialization loss (the after), the k=3 digests (identical) — the family's four numbers, the chapter's build feeding chapter 10's gate.

## 14. Engineering Trade-offs

- **The pure Python vs. the vectorized (the constraint's cost):** the loops' clarity (the audit's visibility — every gradient line) against the numpy's speed (the 100× at the tiny scale, the 10,000× at the real): the academy's line is the constraint's (the clarity), and the honest note: the *mathematics* is identical — the vectorized form is the same derivation, written denser. The student who owns the hand-written form reads the vectorized one; the reverse is not true.
- **The full update vs. the adapter (restated at the build):** the full fine-tune (the 48-parameter update — the deepest change, the largest artifact) vs. the LoRA adapter (the 28 — the composability, the frozen base): the tiny scale's numbers make the trade *visible* (the 58% reduction), and the form's choice at the real scale is the production's — the academy's demonstration is the understanding.
- **The hidden layers' depth:** the one-hidden-layer's honesty (the readable forward/backward) against the deeper network's capability (the 2-layer's expressivity): the academy's model stays at the one-hidden (the pipeline's visibility is the purpose; the depth's capability is the scale's territory). The exercise builds the 2-layer as the stretch, with the same disciplines.
- **The epochs' budget:** the 200-epoch's convergence (the curve's plateau, watched) against the overfitting's risk (the holdout's check — the lab splits the data: the train/the holdout, the curve's two lines): the budget is the config's term, and the overfitting's honesty (the holdout's divergence) is the card's known limit when it appears.

## 15. Official References

- The verified authority for the form: *LoRA: Low-Rank Adaptation of Large Language Models* (2106.09685, Hu et al. — resolved via the export API, 2026-12-28) — the ΔW=BA mechanics, the rank-r adaptation, the frozen-base discipline (the chapter's §4.4 builds its small-scale demonstration).
- The verified lineage for the data's rails: *the curation study* (2607.17205, Han) — the trajectory quality's gates (07-10's insight, one substrate over); *AgentBank* (2410.07706, Song et al.) and *FireAct* (2310.05915, Chen et al.) — the map's pipeline (the trajectory-to-weights path this chapter mirrors at the honest scale).
- The canonical mathematics (standard knowledge, no fetch): the backpropagation's classic derivation (the chain rule's application — the 1986 lineage); the He initialization's variance's discipline.
- The academy's own anchors: `08-08` (the policy this build lives under), `07-10` (the curation's rails — the same filters), `08-06/07` (the tenants — the adapter's per-tenant form).

## 16. Practical Exercises

1. **The backprop's build** (120 min): the `TinyMLP` (the seeded init), the forward pass, the hand-written backward (the derivation's §4.3, line by line), the numerical gradient's check (the finite difference's agreement, asserted) — the lab's §13: the training's curve, the descent watched.
2. **The curation's A/B** (60 min): the full set (the lucky included) vs. the curated (the 88) — the two models' holdout errors, the filters' value measured; the four planted lucky fixtures' exclusion, asserted.
3. **The LoRA demonstration** (75 min): the frozen base + the rank-2 adapter (the specialization's task), the base's digest unchanged (asserted), the adapter's gradient (the product's chain rule), the rollback's drill (the removal, the base's behavior restored).
4. **The k=3 gate's drill** (30 min): the three runs, the identical digests, the unseeded-shuffle's failure injected and caught (the bug's rehearsal) — the reproducibility's leg, exercised.

*(The full exercise set: `seasons/season-08/exercises/exercise-08-09.md`.)*

## 17. Knowledge Review

1. The model's honest size: the layers, the parameters (65), the artifact's footprint — and why the tiny scale is the *audit's* scale.
2. The backprop's derivation: the MSE's gradient, the ReLU's gate, the two layers' chain rule — and the numerical check's role as the hand's own verification.
3. The LoRA form: the ΔW=BA, the frozen base, the adapter's parameters' arithmetic (the 28 vs. the 48) — and the form's scale-freeness (the same mathematics at the 4096×4096).
4. The three seeds: the initialization's, the shuffle's, the data's — the determinism's whole source, and the k=3 gate's assertion.
5. The curation's A/B: the lucky trajectory's measured cost (the holdout's error) — the filters' value in the weights' own metric.

## 18. Chapter Examination

**Question 1 (the derivation):** Write the backward pass's gradients for the tiny model (the MSE's loss, the ReLU's hidden layer): `∂L/∂W2`, `∂L/∂W1` — and the update's arithmetic for one gradient-descent step (the learning rate's role, the epoch's normalization).

**Question 2 (the adapter's walk):** The fleet's shared base (trained, pinned) needs the per-tenant specialization. Walk the LoRA path: the frozen base's discipline (the digest's assertion), the adapter's training (the gradients to B and A only — the chain rule through the product), the specialization's evidence (the loss's descent), and the rollback (the adapter's removal — the base's behavior, restored).

**Question 3 (the honesty):** The chapter's build is the "smallest honest fine-tune." State what the build proves (the pipeline's visibility, the gradient's mathematics, the determinism's gate, the curation's value — each named with its evidence) and what it deliberately does not claim (the scale's capability, the real data's noise, the serving's reality) — and where the card's known limits carry the boundary.

*(The exam's key, the rubric, and the remediation bank: `assessments/season-08/`.)*

*Chapter 08-09 of the MCP & Agentic AI Engineering Academy's Season 08. The honest notes: the model is tiny (the synthetic data, the seeded functions — the capability is a fixture, honestly labeled); the training is real (the genuine backpropagation, visible line by line); the determinism is total (the three seeds, the k=3 identical digests). No PyTorch, no numpy, no GPU — the constraint is the teacher. All third-party material cited remains the property of its respective owners.*
