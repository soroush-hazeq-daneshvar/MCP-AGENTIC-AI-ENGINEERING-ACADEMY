# Season 08 — Exercise 08-09: The Local Weights

**Lesson:** `seasons/season-08/lessons/08-09-the-local-weights.md`
**Lab:** `labs/season-08/lab-08-09-local-weights.ipynb`
**Est. total time:** 5–7 hours · **Stack:** Python 3.12, pydantic v2, pytest. **Pure Python — no PyTorch, no numpy, no GPU.** Offline, deterministic.

---

## Exercise 1: The backprop's build (120 min)

**Statement:** Build the tiny model and the hand-written backpropagation — the lesson's §4.3 derivation, line by line:

**Deliverables:**
1. `tiny_mlp.py` — the `TinyMLP` (the lesson's §7 shape: the seeded He init, the 6→8→1 layers, 65 parameters) + the `train()` loop (the lesson's §7 code: the seeded shuffle, the forward pass, the MSE, the backward pass — the gradients per the derivation, the update).
2. `test_tiny_mlp.py` — the three parts:
   - **The gradient's check:** the numerical gradient (the finite difference: `(L(w+ε) − L(w−ε)) / 2ε` for a sample of the weights) vs. the hand-derived — the agreement to the tolerance (1e-5), the check that the autograd's absence demands and the audit deserves.
   - **The training's curve:** the seeded run (200 epochs, the curated data), the loss's descent (the first/last epoch's values, the plateau's shape) — the learning, watched.
   - **The determinism:** the k=2 runs (the same seeds), the weights' canonical digests **identical** — the reproduction's gate, at lab scale.

**Assertions:**
- The numerical check's sample covers **both layers** (the W1 and the W2 — the chain rule's two segments, each verified).
- The curve's final loss is **< 30% of the initial** (the descent's evidence — the function recovered).
- The digests' identity: the canonical serialization (the sorted JSON of the nested lists), the byte-for-byte match.

---

## Exercise 2: The curation's A/B (60 min)

**Statement:** The lesson's §10 scenario 1, executable: the full set (the lucky included) vs. the curated (the excluded) — the two models' holdout errors, the filters' value measured in the weights' own metric.

**Deliverables:**
1. `data.py` — the synthetic generator (the seeded features from the fleet's shapes, the known target function + the noise) + the **four planted lucky fixtures** (the wrong features, the good target — the poisoning's benign rehearsal) + the curation (the four rails: the verifiable, the resolved, the reproducible, the never-the-lucky — the shape check on the planted four).
2. `test_curation_ab.py` — the A/B: the two training runs (the full 100, the curated 88 — the same seeds, the same hyperparameters), the two models' errors on the *clean* holdout (the 20 seeded examples) — the comparison table.

**Assertions:**
- The planted four are **excluded by the shape check** (the features-target's disagreement — the filter's assertion).
- The full-trained model's holdout error is **higher** than the curated's (the lucky trajectories bent the function — the filters' value, *quantified*).
- The data's digest (the pin's second element): the curated set's canonical hash, computed and stated — the training's input, pinned.

---

## Exercise 3: The LoRA demonstration (75 min)

**Statement:** The ΔW=BA mechanics, built by hand (the lesson's §4.4): the frozen base + the rank-2 adapter, the specialization's training (the gradients to B and A only), the rollback's drill.

**Deliverables:**
1. `lora.py` — the `lora_adapt()` (the lesson's §9 shape: the B (8×2) and A (2×6), the forward through the delta, the backward to B and A — the chain rule through the product), the specialized model's evaluation.
2. `test_lora.py` — the three parts:
   - **The frozen discipline:** the base's digest before/after the adaptation — **identical** (the base untouched, the proof).
   - **The specialization:** the new task's loss (the different target function, the seeded data) descends (the adapter's parameters learn — the without-the-retraining's evidence).
   - **The rollback:** the adapter's removal — the base's behavior restored (the original task's loss, the base's value — the containment's drill).

**Assertions:**
- The adapter's parameters: 16 + 12 = **28** vs. the full's 48 — the arithmetic stated in the test (the rank-r's economy, at the tiny scale).
- The gradients flow to **B and A only** — the base's rows asserted unchanged after each epoch (the frozen discipline, per-epoch).
- The rollback's drill: the removal's test (the base's forward pass, the original loss's match) — the tested capability.

---

## Exercise 4: The k=3 gate's drill (30 min)

**Statement:** The reproducibility's leg, exercised — and the failure injected: the unseeded shuffle's bug (the global `random.shuffle`), caught by the digests' disagreement.

**Deliverables:**
1. `test_k3.py` — the two parts:
   - **The green path:** the three runs (the seeded discipline), the identical digests — the gate's pass.
   - **The injected bug:** the run with the global-state shuffle (the unseeded order) — the digest's disagreement (the 2-vs-1), the failure's postmortem (the one-line diagnosis: the shuffle's seed's absence), the fix (the `Random(shuffle_seed)` instance), the re-run's agreement.

**Assertions:**
- The green path's three digests are **identical** (the byte-for-byte form).
- The injected bug's diagnosis is **named from the digests' disagreement** (the two agreeing runs point to the third's config — the postmortem's logic, rehearsed).
- The whole drill runs in **< 10 seconds** (the tiny scale's gift — the reproducibility's economic enabler, stated in the test's output).

---

## Grading

| Exercise | Points | Pass |
|---|---|---|
| 1 (the backprop) | 35 | the numerical check both layers; the identical digests |
| 2 (the curation A/B) | 25 | the planted four excluded; the error's quantification |
| 3 (the LoRA) | 30 | the frozen digest; the rollback's drill |
| 4 (the k=3) | 10 | the injected bug caught; the fix's re-run |

**Total: 100 · Pass ≥ 80.**
