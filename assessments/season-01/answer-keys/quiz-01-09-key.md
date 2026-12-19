# Answer Key — Quiz 01-09

> Instructor material. Cross-referenced to `assessments/season-01/quizzes/quiz-01-09.md` by question number.
> Lesson pointers use `seasons/season-01/lessons/01-09-ai-ml-deep-learning-foundations.md`; section numbers refer to that chapter's sections (topic in parentheses).

---

## Section A — Multiple choice

### Q1 — Correct: B

The nesting is AI ⊃ ML ⊃ DL: AI is the broad goal (machines doing intelligent tasks, including hand-written rules), ML is the approach of learning behavior from data rather than programming it, and DL is the sub-family of ML that uses deep (many-layer) neural networks trained end to end. LLMs live at the bottom of that stack: they are deep-learning models.

**Traps:** Option A and D invert the nesting — DL is the *narrowest* term. Option C reflects the "these are marketing buzzwords" view; the course relies on the precise containment.

**Lesson:** `seasons/season-01/lessons/01-09-ai-ml-deep-learning-foundations.md` §1 (The AI ⊃ ML ⊃ DL hierarchy).

### Q2 — Correct: C

Generative models produce new content in the same modality as their training data (here: natural-language text continuing a prompt). The other three are predictive/classification tasks: spam/not-spam (classification), a numeric disk-usage forecast (regression), and clustering (unsupervised structure discovery). "Predicting the next word" is the training objective of an LLM, but the *product* — new fluent text — is generative.

**Traps:** Option B tempts via the word "predicting", which the question distinguishes from generative output. Option D is unsupervised learning, not generation.

**Lesson:** `seasons/season-01/lessons/01-09-ai-ml-deep-learning-foundations.md` §2 (Generative vs predictive models).

### Q3 — Correct: D

A usable model is an artifact bundle, not a bare weight file: the trained weights (quantized or not), configuration describing the architecture and hyperparameters so the runtime knows how to interpret the weight blobs, and the tokenizer files (vocabulary + merge rules) so raw text can be converted to the token IDs the model was trained on. Ollama packages exactly this bundle (in its own `Modelfile`/blob layout). A weights-only file (A) is unusable without the other two.

**Traps:** Option A is the most common misconception among infra engineers new to ML — "a model is a big tensor file". Option B: the architecture may be compiled into the runtime, but the artifact must at least declare which architecture to use. Option C: training data is typically *not* shipped with the model.

**Lesson:** `seasons/season-01/lessons/01-09-ai-ml-deep-learning-foundations.md` §4 (What a model artifact actually is).

### Q4 — Correct: A

Quantization replaces high-precision weights (typically 16-bit floats) with lower-precision representations — 8-bit, 4-bit, or lower — so the same parameter count occupies fewer bytes and less memory bandwidth at inference time, at the cost of some (usually small) degradation. The course's running example: a 3B model needs ~6 GB at 16-bit, ~3 GB at 8-bit, ~1.5 GB at 4-bit.

**Traps:** Option B confuses model compression with dataset compression. Option C is quantization's homonym in other domains (e.g., signal processing) — in ML it refers to numeric precision, not porting code.

**Lesson:** `seasons/season-01/lessons/01-09-ai-ml-deep-learning-foundations.md` §6 (Quantization: what it means).

### Q5 — Correct: B

Training is the expensive, data-intensive phase that adjusts weights (via gradient descent) to minimize a loss function; the result is a frozen artifact. Inference is running that frozen artifact on new inputs to produce outputs — it computes forward passes only, never updates weights. When Ollama answers your chat request, it is doing inference only.

**Traps:** Option A inverts the definitions. Option D is an infrastructure myth the course explicitly retires — both can run on CPU; local-first is the whole point of the season.

**Lesson:** `seasons/season-01/lessons/01-09-ai-ml-deep-learning-foundations.md` §3 (Training vs inference).

### Q6 — Correct: A

Generating one token requires a forward pass over (essentially) all of the model's weights. With batch size 1, each weight is used for one multiply-accumulate, so the arithmetic is tiny relative to the cost of streaming gigabytes of weights from RAM to the CPU. Compute-bound work (training, large-batch serving) keeps the arithmetic units busy enough to hide memory latency; single-stream decode does not. That is why "memory-bandwidth-bound" is the default performance model for local inference, and why quantization (fewer bytes per weight) speeds up local decode, not just shrink RAM.

**Traps:** Option B is training data, not needed at inference. Options C and D are confabulated mechanics — tokenization is microseconds of CPU work and not a bottleneck at this scale.

**Lesson:** `seasons/season-01/lessons/01-09-ai-ml-deep-learning-foundations.md` §7 (Why local inference is memory-bandwidth-bound).

---

## Section B — Short answer

### Q7 — Learning paradigms (15 pts)

Model answer (roughly 3 pts per part, 6 pts for (d)):

- (a) **Supervised:** learn a mapping from labeled examples — inputs paired with correct outputs provided by a teacher/annotator (e.g., spam emails labeled spam/ham).
- (b) **Self-supervised:** learn from raw, unlabeled data by constructing the labels automatically from the data itself (e.g., "predict the masked-out or next token of this text").
- (c) **Reinforcement:** learn behavior from an environment that returns rewards or penalties for actions taken over time, without being told the correct action (e.g., post-training preference tuning from human ratings).
- (d) LLM pretraining is **self-supervised**: given a huge corpus, the model repeatedly sees the prefix of a document and must predict the **next token** — the token IDs that actually follow in the corpus are the labels. It learns a probability distribution over the vocabulary conditioned on all preceding context, which is why sampling from it generates coherent text.

**Traps:** "Next-token prediction is supervised because the next token tells the model it was wrong" — the labels come from the corpus itself, not human annotation; that is the definition of self-supervised. Calling RLHF "reinforcement learning pretraining" — RL appears in *post*-training, after self-supervised pretraining.

**Lesson:** `seasons/season-01/lessons/01-09-ai-ml-deep-learning-foundations.md` §5 (Learning paradigms; next-token prediction as pretraining).

### Q8 — Determinism within a build vs across builds (15 pts)

Model answer (roughly 8 pts for (a), 7 pts for (b)):

- (a) **Within one build:** the same model artifact (same weights, same quantization), the same runtime version on the same hardware, an identical prompt (including identical tokenization), and fully deterministic inference settings — greedy/temperature ~0, fixed `seed` — will reproduce the same token sequence. The computation is a fixed sequence of deterministic operations on the same numbers, so nothing varies between runs.
- (b) **Across builds:** the guarantee does not transfer. Causes include: floating-point operations are not associative, so different parallelization/kernel orders or different hardware (CPU vs GPU, SIMD widths) produce slightly different sums that can flip a close sampling decision; library/runtime versions change kernels and reduction strategies; different quantization or batch size changes the arithmetic itself. One differing logit in a near-tie changes a token, and the divergence then cascades through the rest of the generation.

**Traps:** "temperature=0 is a guarantee of cross-vendor determinism" — it removes sampling randomness, not arithmetic differences. "Determinism means the model gives the same answer to paraphrased prompts" — that is robustness, a different property entirely.

**Lesson:** `seasons/season-01/lessons/01-09-ai-ml-deep-learning-foundations.md` §8 (Determinism: within a build vs across builds).

### Q9 — Model provenance and supply chain (15 pts)

Model answer (any three risks × ~2.5 pts; any three checks × ~2.5 pts):

- (a) **Risks:** (1) tampered or poisoned weights — a model that behaves maliciously or embeds backdoors triggered by specific prompts; (2) provenance and license violations — you cannot know what the weights were trained on or whether the license permits commercial/internal use, creating legal exposure; (3) integrity/corruption — a truncated or substituted multi-GB file wastes hours or crashes the runtime; (4) embedded unsafe content or data exfiltration behaviors; (5) wrong artifact (mismatched tokenizer/config) that silently degrades outputs.
- (b) **Verify:** (1) the **publisher** — is the model served by the official registry/organization, not a mirror of unknown origin; (2) **integrity** — the published file hash/checksum (or signature) matches your download; (3) **licensing and acceptable use** from the model card; (4) the **model card** documents training data, intended use, and known limitations; (5) that the tokenizer/config actually belong to that model release.

The one-line principle: a model is a **supply-chain dependency** like any package — pin it, hash it, and check its license before running it inside your infrastructure.

**Traps:** "It's just a data file — it can't hurt anything" — a model artifact drives application behavior and can encode malicious behaviors; treat it as untrusted input. "The antivirus scan covers it" — signature scanners do not evaluate model semantics or licenses.

**Lesson:** `seasons/season-01/lessons/01-09-ai-ml-deep-learning-foundations.md` §9 (Model provenance and the supply chain).

---

## Section C — Code comprehension

### Q10 — (25 pts)

Reference answers and point split:

- **(a) 8 pts** — Exact output:
  ```
  4-bit: 1.50 GB
  8-bit: 3.00 GB
  saved: 1.50 GB
  ```
  Reasoning: 4 bits = 0.5 bytes/param → 3 × 10⁹ × 0.5 / 10⁹ = 1.5 GB; 8 bits = 1 byte/param → 3.0 GB; difference 1.5 GB. The `:.2f` formatting forces two decimals, so `1.5` prints as `1.50`.
- **(b) 7 pts** — Yes: at ~1.5 GB of weights, a 3B 4-bit model fits easily in 16 GB with large headroom. The estimate covers **weights only**; inference also needs memory for the **KV cache** (grows with context length), activations/intermediate buffers for the current pass, and the runtime's overhead (Ollama process, mmap bookkeeping, tokenizer). Weights are usually the dominant term for short contexts, but the KV cache can rival them at long context.
- **(c) 10 pts** — Approximately **16 billion parameters**. Reasoning: at 4-bit each parameter uses 4/8 = 0.5 bytes, so 8 GB = 8 × 10⁹ bytes holds 8 × 10⁹ / 0.5 = 16 × 10⁹ = 16B parameters. (Using the helper: `weight_memory_gb(n, 4) = n × 0.5 / 1e9 = 8` ⇒ `n = 16 × 10⁹`.)

**Common traps:** Forgetting the `1e9` divisor or the bits-to-bytes division and being off by 2–8×. Reading `:.2f` as rounding to 2 significant digits (would print `1.5`). Answering (b) "yes, 1.5 GB is all it needs" — the question explicitly asks what the estimate *excludes*.

**Lesson:** `seasons/season-01/lessons/01-09-ai-ml-deep-learning-foundations.md` §6 (Parameter arithmetic: 3B at 4-bit ≈ 1.5 GB).
