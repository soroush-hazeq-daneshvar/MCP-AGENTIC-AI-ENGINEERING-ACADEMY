# Answer Key — Quiz 01-10

> Instructor material. Cross-referenced to `assessments/season-01/quizzes/quiz-01-10.md` by question number.
> Lesson pointers use `seasons/season-01/lessons/01-10-neural-networks-and-transformers.md`; section numbers refer to that chapter's sections (topic in parentheses).

---

## Section A — Multiple choice

### Q1 — Correct: B

A neuron computes `activation(w·x + b)`: a weighted sum of its inputs plus a bias term, passed through a nonlinear activation (ReLU, GELU, sigmoid, ...). The nonlinearity is essential — without it, any stack of dense layers collapses into a single linear map, and the network could not represent nonlinear functions.

**Traps:** Option C (plain average) is what you get with uniform weights and no activation — a linear model. Option A/D are confabulations with no role in the math.

**Lesson:** `seasons/season-01/lessons/01-10-neural-networks-and-transformers.md` §1 (The artificial neuron: weighted sum + activation).

### Q2 — Correct: C

For a batch, each dense layer is exactly a matrix multiply: `Y = XW (+ b)` followed by an elementwise activation. That is why neural networks are the ultimate "matmul workload" and why GPUs/matrix extensions accelerate them, and why the whole forward pass of a transformer is dominated by a handful of large matrix multiplications.

**Traps:** Option B is a trap for anyone who pictures "deep" networks as trees — depth is just more chained matmuls. Option D has no basis at all.

**Lesson:** `seasons/season-01/lessons/01-10-neural-networks-and-transformers.md` §2 (The forward pass as matrix multiplication).

### Q3 — Correct: A

Softmax maps a real-valued score vector to a probability distribution: every output is in [0, 1] and the outputs sum to exactly 1. This is why the LLM's final-layer projection over the vocabulary can be read as "probability of each token being next" (before sampling options reshape it).

**Traps:** Option B describes *argmax one-hot*, not softmax — softmax is smooth and gives nonzero probability to every class. Option C confuses the sum with the count of classes.

**Lesson:** `seasons/season-01/lessons/01-10-neural-networks-and-transformers.md` §3 (Softmax: properties and numerical stability).

### Q4 — Correct: D

`exp(1000)` overflows IEEE-754 doubles (`inf`), after which `inf/inf = nan` — the distribution silently becomes garbage. Subtracting the largest logit makes every exponent ≤ 0, so `exp` returns values in (0, 1] and no overflow occurs. Because softmax is shift-invariant (see Q10(c)), the subtraction changes nothing about the *result*, only its numerical safety. This is the standard "stable softmax" trick.

**Traps:** Option B is a real misconception — students think the subtraction sharpens/flattens the distribution; it does neither. Option A: summing to 1 is a property of the normalization, not of the subtraction.

**Lesson:** `seasons/season-01/lessons/01-10-neural-networks-and-transformers.md` §3 (Softmax: numerical stability via max subtraction).

### Q5 — Correct: A

`QKᵀ` is the full table of dot products between every query (one per output position) and every key (one per input position): entry (i, j) scores how relevant position j is to position i. The softmax then turns each row into weights that sum to 1, and multiplying by V produces, for each position, a weighted blend of value vectors — "attend to what matters."

**Traps:** Option B mixes up values with keys — V never appears in the similarity computation, only in the final weighted sum. Option D describes the *output* of a uniform-attention row, not the input similarities.

**Lesson:** `seasons/season-01/lessons/01-10-neural-networks-and-transformers.md` §4 (Q, K, V and scaled dot-product attention).

### Q6 — Correct: C

The causal mask sets the attention scores of all positions `> i` to negative infinity (in practice, a very negative number) before the softmax, so position *i* receives zero weight on future tokens. This preserves the autoregressive property — predicting token *i+1* may only use tokens 1..i — while still allowing all positions of a training sequence to be predicted in one parallel forward pass.

**Traps:** Option B is true of softmax output in general (non-negative weights) and has nothing to do with the mask. Option A invents a structural restriction that does not exist.

**Lesson:** `seasons/season-01/lessons/01-10-neural-networks-and-transformers.md` §5 (Causal masking in decoder-only models).

---

## Section B — Short answer

### Q7 — Loss, gradient descent, backpropagation (15 pts)

Model answer (5 pts per part):

- (a) **Loss function:** a single number measuring how wrong the model's predictions are on a batch of data (e.g., cross-entropy between the predicted next-token distribution and the actual next token). Training = minimizing it.
- (b) **Gradient descent:** an iterative optimization scheme. Compute the gradient of the loss with respect to every weight (how the loss changes if each weight moves a little), then nudge every weight a small step (the learning rate) in the direction that decreases the loss; repeat over many batches.
- (c) **Backpropagation:** the algorithm that computes all those gradients efficiently, by applying the chain rule backward through the network's layers, reusing intermediate results instead of perturbing each weight separately.
- **Connection:** backprop *supplies* the gradients; gradient descent *uses* them to update weights; the loss is the objective both operate on. One training step = forward pass → loss → backward pass (backprop) → weight update (descent).

**Traps:** "Gradient descent computes the gradients" — no, backprop does; descent only applies them. "The loss is averaged over the whole dataset every step" — in practice it is a mini-batch.

**Lesson:** `seasons/season-01/lessons/01-10-neural-networks-and-transformers.md` §6 (Loss, gradient descent, and backpropagation — conceptually).

### Q8 — Attention's O(n²) cost (15 pts)

Model answer (roughly 8 pts (a), 7 pts (b)):

- (a) Attention is all-pairs: `QKᵀ` computes a similarity score for **every** (query position, key position) pair. With *n* tokens there are *n* queries and *n* keys, hence *n²* scores, plus *n²* work in the softmax and the weighted sum over the same table. Doubling the sequence quadruples the attention compute (and the attention matrix storage).
- (b) Any one of: a 100k-token prompt makes the attention tables huge — 10¹⁰ score entries per layer per head — so prefill becomes extremely slow and memory-hungry on a local CPU machine; long contexts may exceed RAM; practical systems must cap context, chunk the input, or use sparse/approximate attention variants. The key insight: cost scales with the *square* of prompt length, so "just paste the whole log file" is not a free operation.

**Traps:** "Attention is O(n) because each token looks at itself" — each token looks at *every* token. "O(n²) only applies to training" — it applies to prefill at inference too; decode with a KV cache is cheaper per step but the cache itself grows linearly.

**Lesson:** `seasons/season-01/lessons/01-10-neural-networks-and-transformers.md` §4 (The O(n²) cost of attention).

### Q9 — The KV cache (15 pts)

Model answer (5 pts per part):

- (a) The KV cache stores, **per layer**, the **K** (key) and **V** (value) projection vectors of every token processed so far — the two projections its name refers to. (Queries are only needed for the single new token being decoded.)
- (b) Without it, generating token *t+1* would require re-running a forward pass over the *entire* prompt plus everything generated so far, recomputing K and V for all earlier tokens at every single step. The cache computes each token's K and V exactly once and reuses them, making each decode step proportional to one token's work rather than the whole sequence.
- (c) The cache grows **linearly** with the number of tokens in context — every token contributes its K and V at every layer (and every head). That is the direct mechanism by which "context length costs memory": a larger context window (`num_ctx`) means a proportionally larger cache at runtime, on top of the model weights.

**Traps:** "The cache stores the model's outputs" — it stores intermediate K/V projections, not generated text. "It grows quadratically like attention" — the cache is linear in context length; the *compute* of the score table is quadratic during prefill.

**Lesson:** `seasons/season-01/lessons/01-10-neural-networks-and-transformers.md` §7 (The KV cache and why context length costs memory).

---

## Section C — Code comprehension

### Q10 — (25 pts)

Reference answers and point split:

- **(a) 9 pts** — Exact output:
  ```
  sum=1.0
  argmax=2
  ```
  Trace: `z = row - row.max() = [1000, 1001, 1002] - 1002 = [-2, -1, 0]`; `e = [exp(-2), exp(-1), exp(0)] ≈ [0.135, 0.368, 1.0]`; `e.sum() ≈ 1.503`; `p ≈ [0.090, 0.245, 0.665]`. The outputs are non-negative and sum to 1 (printed as `1.0` with one decimal), and the largest probability is at index `2` — `argmax` returns the **index**, not the value.
- **(b) 8 pts** — Without the subtraction, `np.exp(1000.0)` overflows: IEEE-754 doubles cap near 1.8 × 10³⁰⁸, so all three exponentials become `inf` (NumPy emits a RuntimeWarning: overflow). Then `e.sum()` is `inf` and `inf / inf` is `NaN`, so the function returns `[nan, nan, nan]` — a garbage "distribution" that no longer sums to 1. The bug is silent in production code unless warnings are treated as errors.
- **(c) 8 pts** — Softmax is **shift-invariant**: for any constant *c*,
  `softmax(z − c)ᵢ = exp(zᵢ − c) / Σⱼ exp(zⱼ − c) = exp(zᵢ)·exp(−c) / (Σⱼ exp(zⱼ)·exp(−c)) = exp(zᵢ) / Σⱼ exp(zⱼ) = softmax(z)ᵢ`.
  The `exp(−c)` factors cancel between numerator and denominator. Choosing `c = max(z)` is purely the numerically safest choice — every exponent becomes ≤ 0 — while leaving the resulting distribution identical.

**Common traps:** Reporting `argmax=1002` (the value) instead of the index 2. Claiming the subtraction changes the distribution (it does not — that is the entire point of the trick). In (b), saying "it returns 0" or "it errors" — NumPy does not raise; it warns and returns NaN.

**Lesson:** `seasons/season-01/lessons/01-10-neural-networks-and-transformers.md` §3 (Softmax: properties and numerical stability via max subtraction).
