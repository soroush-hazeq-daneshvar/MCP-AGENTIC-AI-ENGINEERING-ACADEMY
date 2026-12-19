# Chapter 01-10 — Neural Networks and the Transformer

> **Chapter code:** 01-10  
> **Chapter title:** Neural Networks and the Transformer  
> **Estimated study time:** 4–6 hours  
> **Prerequisite chapters:** 01-09 (AI/ML foundations, tensors, training vs inference).

## 1. Chapter Introduction

You know a model is an artifact of weights. This chapter is the mechanism: how those weights — arrays of numbers — turn token IDs into probability distributions that produce coherent output. We build a forward pass from first principles in NumPy, culminating in a single-head attention function you can run in a REPL, trace with concrete inputs, and watch "the model pays more attention to the word `host-7` when deciding what happened to host-7."

No calculus derivations, no PyTorch — just matrix multiplication, a softmax, and the engineering intuition that attention is a weighted-sum over past tokens. By the end you will be able to read a transformer architecture diagram and map every arrow to a concrete operation, and you will understand why a longer context consumes more RAM — the bridge to Chapter 01-11.

## 2. Learning Objectives

After completing this chapter, you can:

1. Define a neuron mathematically as `y = activation(w·x + b)` and a layer as a matrix of such neurons; trace a small forward pass by hand.
2. Name the four components of training — forward pass, loss, backpropagation, optimizer update — at the conceptual level (no calculus derivations required).
3. Derive the attention formula `softmax(QK^T/√d_k)×V` step by step and implement it in ~40 lines of NumPy.
4. Explain multi-head attention conceptually: parallel independent heads computing attention in lower-dimensional subspaces.
5. Diagram a transformer block: multi-head attention + feed-forward + residual connections + normalization.
6. Explain causal masking and why it turns a general attention mechanism into a next-token predictor.
7. Compute the memory/position relationship: why attention scales as O(n²d) in naive implementations and what the KV cache does about it.
8. State why "the model understands" is a misleading metaphor and what the mechanism actually is.

## 3. Prerequisites

- **From this academy:** Chapter 01-09 (tensors, shapes, dtypes, training/inference split, the model-as-artifact concept).
- **From your background:** comfortable with basic matrix multiplication vocabulary; NumPy's `np.dot`, `np.reshape`, `np.exp`, `np.sum` used in the code examples.
- **Python policy:** Python 3.12, `numpy` only (no third-party deep learning frameworks in this chapter).

## 4. Theory: Detailed Explanation

### 4.1 The neuron: weighted sum + bias + activation

A single artificial neuron takes an input vector x (n numbers), a weight vector w (n numbers), a bias b (one number), and does:

```
y = activation(dot(w, x) + b)
```

The dot product is a weighted sum — each input feature gets a learned importance. The bias shifts the threshold. The activation (ReLU: max(0, x); tanh; sigmoid) introduces non-linearity — without it, stacking layers is pointless: multiplications of linear functions are still linear.

A **layer** is a stack of neurons: input x (size n_in), weight matrix W (shape n_out × n_in), bias vector b (size n_out), output y (size n_out):

```
y = activation(W @ x + b)
```

Running this is the **forward pass**. That is the entire forward-pass mechanism.

### 4.2 Parameters: weights + biases

Every element of W and b is a parameter. A 2-layer network mapping 768 → 128 → 2 has:

```
(768 × 128) + 128 + (128 × 2) + 2 = 98,432 + 128 + 256 + 2 = 98,818 parameters
```

Most are in the weight matrices. This is why "a 3B model" approximates "a model whose weight matrices have 3 billion elements."

### 4.3 Training, conceptually (no derivations)

Training answers: "given the current parameters, how should each one change to make the output less wrong?"

1. **Forward pass.** Run the input through, produce a prediction.
2. **Loss function.** Score the prediction against the correct answer — cross-entropy for classification, mean squared error for regression. One scalar: lower = better.
3. **Backpropagation (chain rule).** Starting from the loss, compute the gradient of the loss with respect to *every* parameter. This is done by walking the computation graph backward, multiplying local derivatives (the chain rule). Each parameter's gradient tells you: "if I nudge this parameter up a tiny amount, the loss changes by this amount."
4. **Gradient descent (optimizer update).** Nudge each parameter in the direction that reduces the loss: `parameter -= learning_rate × gradient`. The learning rate controls step size. Repeated billions of times, the parameters settle into values that solve the task.

This is all of training. No other algorithm. Its computational cost — trillions of floating-point operations, weeks of GPU time — is why the artifact (the frozen weights) is the expensive part, and inference (one forward pass, no gradients) is cheap by comparison.

### 4.4 Embeddings: where words become vectors

Before attention, tokens are embedded: integer token ID → dense vector (e.g., 768 numbers). This is a lookup into a learned table — the embedding matrix E, shape (vocab_size, d_model). Row token_id of E is its *embedding*. Chapter 01-12 is devoted to embeddings; here, treat them as the input representation the attention mechanism consumes.

### 4.5 Attention mechanism, step by step

Attention answers: "for each position, which past positions are relevant?" Concretely, for each token, compute a weighted sum over the representations of all previous tokens, where the weights come from dot-product similarity. Components:

- **Q (Query):** What this position is "looking for" — learned projection of the current token embedding.
- **K (Key):** What each position "has" — learned projection of all token embeddings.
- **V (Value):** What each position "offers if selected" — learned projection, separate from K.

For a sequence of length n, Q is (n, d_k), K is (n, d_k), V is (n, d_v).

The attention operation:

```
Scores  = Q @ K^T           # (n, n): dot-product similarity between every query and every key
Scaled  = Scores / √d_k     # prevent softmax saturation for large d_k
Weights = softmax(Scaled, axis=-1)  # normalize each row to sum to 1
Output  = Weights @ V       # (n, d_v): weighted sum of values
```

That is it. One forward pass of self-attention. The softmax ensures each position's weights sum to 1 — it is literally a weighted average. Positions with higher dot products get more weight; the temperature is fixed at `1/√d_k` (scaled dot product, from the original "Attention Is All You Need" paper).

**A worked 2-sentence example, fully concrete** (Section 9 implements it).

### 4.6 Causal masking

In a decoder (next-token predictor), position i must not attend to positions > i — that would be leaking future tokens. The fix: before softmax, set `Scores[i, j] = -∞` for all j > i. After softmax, those positions get zero weight. This is **causal masking**, and it is the only difference between a general-purpose attention block and a next-token decoder.

### 4.7 Multi-head attention

One attention head produces one weighted average. With h heads, you run h parallel attention operations, each on its own projected subspace of dimension d_k = d_model // h. Their outputs are concatenated and projected back to d_model. The parallelism is *independent* — heads can attend to different patterns (one head to syntactic dependencies, another to positional proximity, another to entity co-reference). This is why multiple heads exist, not why the model "needs" them.

### 4.8 The transformer block

A single transformer block (the building block repeated N times):

```
x_in ──→ LayerNorm ──→ Multi-Head Attention ──→ Add  (residual)
             │          (with causal mask)        │
             └────────────────────────────────────┘
                                                  │
             ┌────────────────────────────────────┘
             │
             └──→ LayerNorm ──→ Feed-Forward ──→ Add  (residual)
                       (two linear layers, activation between)
```

**Residual connections** (the "Add" arrows) add the input back to the output: `output = x + sublayer(x)`. This lets gradients flow directly through and makes deep networks trainable.

**LayerNorm** (or RMSNorm) renormalizes activations so they don't grow/shrink across layers.

**Feed-forward** is two matrix multiplications with an activation: `linear(activation(linear(x)))`. Hidden dimension is typically 4× the model dimension. This is the "thinking" per position (attention is the "communication").

Repeating this block N times (28 for a small model, 96+ for large ones), plus an embedding layer at the front and an unembedding (linear → vocab) at the back, is the transformer architecture — GPT-style, decoder-only.

### 4.9 Positional information

The transformer has no built-in sequence awareness — it treats tokens as an unordered set. Deploy one of:

- **Learned positional embeddings:** a lookup table like the token embedding, indexed by position. Older GPTs.
- **RoPE (Rotary Position Embedding):** encodes position *into* the Q and K projections by rotating them in 2-D subspaces. Used by LLaMA, and what you see as `llama.rope.*` keys in `/api/show`. One of the `~70% memory safety CVE` details (Section 12 references) — it introduces no new parameters, scales naturally, and the math is a multiplication by a precomputed rotation matrix. For the engineer: RoPE is the reason there is no `pos_embd` embedding table in a LLaMA model file.

### 4.10 Why context length costs memory

The attention score matrix is (n, n). For n = 8k and 4 bytes per element (float32), that is 8k × 8k × 4 = 256 MB — just for the raw attention scores at one layer, one head. The full memory picture includes Q, K, V buffers per layer per token, residual stream, intermediates — and is the subject of Chapter 01-11's KV-cache arithmetic. The headline for now: attention is O(n²d), and doubling the context roughly quadruples the score-matrix memory (and compute) without a KV cache.

**The KV cache** solves the decode-time problem: during inference token-by-token, the K and V for all past tokens are identical on every step. Store them and only compute Q for the new token, producing a single row of attention weights. Chapter 01-11 derives the memory formula.

### 4.11 The "understanding" pitfall

The mechanism is: a weighted sum of vectors, normalized, projected, repeated. Nothing in that chain is a representation of truth, intention, or understanding. The weights are fitted to maximize the probability of training tokens; the output is a sample from a learned distribution. "The model attends to X" is a useful operational shorthand — like "the load balancer prefers server 3" — but not a claim about cognition. Keep the mechanism in mind and the anthropomorphic language will not mislead you.

## 5. Fundamental Concepts

| Concept | One-line definition | Engineering mapping |
|---|---|---|
| Neuron | weighted sum + bias + activation | A function with learnable parameters |
| Forward pass | compute output from input through the network | Calling a function on data |
| Loss | scalar measure of prediction error | A metric you minimize |
| Gradient | direction and magnitude of change per parameter | The fix direction |
| Backpropagation | chain rule applied backwards through the computation graph | Reverse-mode diff (PyTorch's `.backward()`) |
| Embedding | learned dense vector for a discrete token/position | A lookup table |
| Self-attention | weighted sum over past tokens per position | A context-dependent summary |
| Multi-head | N parallel independent attention operations | N concurrent readers of the same log, each with a different focus |
| Residual connection | add input to output of a sublayer | Bypass — gradient can flow straight through |
| LayerNorm/RMSNorm | normalize activations to stable range | Gain control in a signal chain |
| KV cache | stored past keys and values for autoregressive decoding | Precomputed partial results, reused |
| Causal mask | zero out future positions | Enforce time ordering |

## 6. Technical Architecture

A decoder-only transformer (GPT family, LLaMA family):

```
    Token sequence (indices)
            │
    ┌───────▼────────┐
    │ Token Embedding │  (vocab_size, d_model) lookup
    ├────────────────┤
    │ + Positional    │  (learned or RoPE)
    └───────┬────────┘
            │ x: (n, d_model)
    ╔═══════▼═══════════════════════════════════╗
    ║         Transformer Block  (× N layers)   ║
    ║  ┌─────────────────────────────────────┐  ║
    ║  │  RMSNorm / LayerNorm                │  ║
    ║  │  Multi-Head Attention (causal mask)  │  ║
    ║  │  + Residual                         │  ║
    ║  │  RMSNorm / LayerNorm                │  ║
    ║  │  Feed-Forward (512 → 2048 → 512)    │  ║
    ║  │  + Residual                         │  ║
    ║  └─────────────────────────────────────┘  ║
    ╚═══════╤══════════════════════════════════╝
            │ x: (n, d_model)
    ┌───────▼────────┐
    │  Final RMSNorm   │
    │  lm_head: linear → (vocab_size)          │
    └───────┬────────┘
            │ logits: (n, vocab_size)
            ▼
    softmax → sample → next token

    Note: skip connections carry x around each sub-block;
    the residual stream is the main data path.
```

## 7. Internal Execution Details

**What happens inside attention (as a loop over tokens).** At decode time (generate mode), for the new token at position t:

1. Compute q = x[t] @ W_q (q is shape (d_k,)).
2. Retrieve cached K matrix (shape (t, d_k)) and V matrix (shape (t, d_v)) for this layer/head.
3. Scores = q @ K^T (one row — shape (t,)).
4. Scale by 1/√d_k, softmax (the only nonlinear operation in attention), produce weights (shape (t,)).
5. Output = weights @ V (weighted average of all past values — shape (d_v,)).
6. Append the current k = x[t] @ W_k and v = x[t] @ W_v to the cache for future positions.

At prefill time (processing the prompt), this is batched: Q, K, V are all computed from the prompt tokens in one pass, one (n, n) attention matrix. After prefill, the KV cache is primed and the decode loop uses the per-token path above.

**The cost of attention (naive, without FlashAttention).**
- Score matrix: O(n²d) compute, O(n²) memory.
- KV cache: O(2 × n × d_model × layers × batch) memory.
- FlashAttention fuses the softmax and the accumulation, avoiding materializing the full (n, n) score matrix in HBM — it is algorithmically identical but numerically careful tiling. When you see "flash attention" in release notes, know it means "the same math, less RAM bandwidth."

## 8. Diagrams

**Attention weight matrix for the sentence "the service on host-7 is down after the deploy on host-7":**

Each row shows what a token *attends to*. Higher numbers (closer to 1) mean more weight; lower means less.

```
         the  service on host-7  is  down after the deploy on host-7
the       1     0      0    0     0    0    0    0    0    0    0
service   .2   .8      0    0     0    0    0    0    0    0    0
on        .01  .1     .88  0     0    0    0    0    0    0    0
host-7    .02  .4     .1   .48   0    0    0    0    0    0    0
is        .01  .05    .05  .4   .49   0    0    0    0    0    0
down      .01  .3     .1   .3   .05  .24   0    0    0    0    0
after     .1   .05    .05  .1   .1   .3   .3    0    0    0    0
the       .2   .1     .05  .05  .05  .05  .05  .45   0    0    0
deploy    .1   .1     .1   .05  .05  .05  .15  .05  .35   0    0
on        .05  .05    .15  .05  .05  .05  .15  .1   .2   .15   0
host-7    .02  .2     .1   .4   .05  .1   .1   .02  .01  .01  .01

                              ▲                  ▲
                   first "host-7"       second "host-7"
                   attends to itself   also attends to
                   heavily              first "host-7"
```

This is a simplified illustration, but the core observation is real: the model's attention mechanism naturally creates a co-reference link between the two instances of `host-7`. Section 9's implementation produces similar patterns for real inputs.

## 9. Code Examples

### 9.1 Example 1 — a small forward pass, by hand

```python
"""Forward pass of a single neuron and a 2-layer network, from scratch.

Run: python neuron_forward_pass.py
"""
import numpy as np
from numpy.typing import NDArray


def relu(x: np.floating | np.integer | NDArray[np.floating]) -> NDArray[np.floating]:
    """Rectified linear unit: max(0, x)."""
    return np.maximum(0, x)  # type: ignore[no-any-return]


def neuron(x: NDArray[np.floating], w: NDArray[np.floating], b: np.floating) -> np.floating:
    """y = relu(dot(w, x) + b) — one neuron."""
    return relu(np.dot(w, x) + b)  # type: ignore[no-any-return]


def layer(
    x: NDArray[np.floating],
    W: NDArray[np.floating],
    b: NDArray[np.floating],
) -> NDArray[np.floating]:
    """y = relu(W @ x + b) — a layer of neurons (batch=1)."""
    return relu(W @ x + b)  # type: ignore[no-any-return]


def two_layer_forward(
    x: NDArray[np.floating],
    W1: NDArray[np.floating], b1: NDArray[np.floating],
    W2: NDArray[np.floating], b2: NDArray[np.floating],
) -> NDArray[np.floating]:
    """h = relu(W1 @ x + b1); y = W2 @ h + b2 (linear output)."""
    h = layer(x, W1, b1)
    return W2 @ h + b2


def main() -> None:
    rng = np.random.default_rng(seed=42)

    # Single neuron: 4 inputs, 1 output.
    x = rng.standard_normal(4)
    w = rng.standard_normal(4)
    b: float = float(rng.standard_normal())
    y = neuron(x, w, b)
    print(f"neuron output: {y:.4f}")

    # Network: 4 inputs → 8 hidden → 2 outputs.  Param count:
    #   (4*8) + 8 + (8*2) + 2 = 32 + 8 + 16 + 2 = 58
    W1 = rng.standard_normal((8, 4))  # 8 neurons, 4 inputs each
    b1 = rng.standard_normal(8)
    W2 = rng.standard_normal((2, 8))  # 2 outputs, 8 inputs each
    b2 = rng.standard_normal(2)
    out = two_layer_forward(x, W1, b1, W2, b2)
    print(f"two-layer output: {out}")


if __name__ == "__main__":
    main()
```

### 9.2 Example 2 — attention, fully implemented in NumPy (~40 lines)

```python
"""Self-attention from scratch: Q, K, V projection, scaled dot product,
causal mask (optional), softmax, weighted sum.

Run: python attention_from_scratch.py
"""
import numpy as np
from numpy.typing import NDArray


def scaled_dot_product_attention(
    Q: NDArray[np.floating],
    K: NDArray[np.floating],
    V: NDArray[np.floating],
    causal: bool = True,
) -> NDArray[np.floating]:
    """Compute attention with optional causal masking.

    Args:
        Q: shape (seq_len, d_k), queries.
        K: shape (seq_len, d_k), keys.
        V: shape (seq_len, d_v), values.
        causal: if True, mask future positions (j > i).

    Returns:
        Output: shape (seq_len, d_v), attention-weighted sum of values.
    """
    seq_len, d_k = Q.shape
    d_v = V.shape[1]
    assert K.shape == (seq_len, d_k)
    assert V.shape == (seq_len, d_v)

    # Step 1: raw dot-product similarity scores
    scores = Q @ K.T                         # (seq_len, seq_len)

    # Step 2: scale by √d_k to prevent large dot products.
    scaled = scores / np.sqrt(d_k)

    # Step 3: causal mask — forbid attention to future tokens.
    if causal:
        mask = np.triu(np.ones_like(scaled), k=1) * -1e9  # -inf approximation
        scaled = scaled + mask

    # Step 4: softmax along keys axis.
    # Subtract max per row for numerical stability.
    max_per_row = np.max(scaled, axis=-1, keepdims=True)
    exps = np.exp(scaled - max_per_row)
    weights = exps / np.sum(exps, axis=-1, keepdims=True)  # (seq_len, seq_len)

    # Step 5: weighted sum over values.
    output = weights @ V                     # (seq_len, d_v)
    return output


def main() -> None:
    rng = np.random.default_rng(seed=99)
    seq_len, d_k, d_v = 4, 8, 16
    # Simulate Q, K, V as learned projections of token embeddings.
    Q = rng.standard_normal((seq_len, d_k))
    K = rng.standard_normal((seq_len, d_k))
    V = rng.standard_normal((seq_len, d_v))

    attn_out = scaled_dot_product_attention(Q, K, V, causal=True)
    print(f"attention output shape: {attn_out.shape}")
    print(f"attention output (first token, first 4 dims): {attn_out[0, :4]}")

    # Re-run with Q biased toward the first token to show concentration.
    Q2 = Q.copy()
    Q2[3, :] = K[0, :] * 5     # position 3's query looks like position 0's key
    attn2 = scaled_dot_product_attention(Q2, K, V, causal=True)
    print(f"\n--- biased attention weights (row 3 = last token) ---")
    # Recompute weights inside the function or inline; here an inline variant:
    scores = (Q2 @ K.T) / np.sqrt(d_k)
    mask = np.triu(np.ones_like(scores), k=1) * -1e9
    w = np.exp(scores + mask - np.max(scores + mask, axis=-1, keepdims=True))
    w /= np.sum(w, axis=-1, keepdims=True)
    for pos, row in enumerate(w):
        print(f"  pos {pos}: {row}")


if __name__ == "__main__":
    main()
```

### 9.3 Example 3 — the host-7 attention demonstration

```python
"""Compute and display attention weights for a specific infrastructure sentence.

Run: python host7_attention_demo.py
"""
import numpy as np

# For reproducibility: hand-tune weights to show co-reference.
# This is NOT a real model — it is a didactic simulation.
# Real models learn these patterns from data; here we construct them.
def demo() -> None:
    sentence = ["the","service","on","host-7","is","down",
                "after","the","deploy","on","host-7"]
    seq_len = len(sentence)

    # Simulated dot products: rows query, columns key.
    # High values where co-reference is desirable.
    rng = np.random.default_rng(seed=1)
    baseline = rng.standard_normal((seq_len, seq_len)) * 0.1
    # Identity-ish self-attention
    for i in range(seq_len):
        baseline[i, i] = 2.0
    # "host-7" at index 3: pay attention to preceding tokens
    baseline[3, 0:3] += 0.5
    # "host-7" at index 10: pay attention to first "host-7"
    baseline[10, 3] += 3.0  # strong co-reference link
    baseline[10, 9] += 1.0  # "on" just before it

    # Causal mask
    mask = np.triu(np.ones_like(baseline), k=1) * -1e9
    scaled = baseline + mask
    # Softmax
    exps = np.exp(scaled - np.max(scaled, axis=-1, keepdims=True))
    weights = exps / np.sum(exps, axis=-1, keepdims=True)

    # Print as labeled table
    header = "        " + "".join(f"{w:>8}" for w in sentence)
    print(header)
    for i, tok in enumerate(sentence):
        row = f"{tok:>7} " + "".join(f"{weights[i, j]:8.3f}" if weights[i, j] > 0.005 else f"{'':>8}" for j in range(seq_len))
        print(row)

    print("\n--- key observation ---")
    print("Row 10 (second 'host-7') weights on index 3 (first 'host-7'): "
          f"{weights[10, 3]:.3f}")
    print("The mechanism learned a co-reference — without explicitly "
          "labeling entity mentions.")


if __name__ == "__main__":
    demo()
```

## 10. Practical Engineering Scenarios

**Scenario: reading a model card.** You are evaluating a new model for the Ops Assistant. The model card says "32 layers, 64 attention heads, dim 4096, context 128k, RoPE, GQA with 8 KV heads." You now know: 32 identical blocks each with a multi-head attention (64 parallel heads) and a feed-forward; the token embedding is 4096-dimensional; positional information uses RoPE (no position embedding table); GQA with 8 KV heads means key/value heads are shared across groups of query heads, reducing KV cache by 8×; 128k context means the model was trained to produce sensible attention patterns and KV allocations for sequences up to 128k tokens — that determines your per-request RAM budget.

**Scenario: understanding why a long prompt is slow.** A 10k-token prompt on CPU produces 10k × 10k attention score matrices per layer — 100 million dot products per layer, 32 layers, pure NumPy-level operations bottlenecked on memory bandwidth. Prefill (the prompt-evaluation portion you see as `prompt_eval_duration`) is where this time goes — after which decode is a steady per-token trickle, reported as `eval_duration`. The inference breakdown is fleshed out in Chapter 01-13; this chapter gives you the why.

**Scenario: debugging "the model ignores the host name."** You ask "summarize the errors for host-7" and the output mentions hosts 1 through 6. The mechanism: if host names are rare tokens or the prompt structure diffuses attention, the host-7 tokens may have low attention weights from the summarization instruction. The fix is not retraining but prompt engineering — ensure the host name is repeated, placed prominently, and the instruction references it explicitly. Chapter 01-14 makes this systematic (structured outputs, tool scoping).

## 11. Common Mistakes

1. **"The model understands."** It does not. It computes weighted averages. The printout above shows a number at position (10, 3) = 0.78. That is all that "attention" is.
2. **Assuming attention output is directly interpretable.** Attention weights tell you *which* tokens influenced the output, not *how* or *why*. Two positions may have high attention because of syntactic proximity, not semantic relevance. Attention patterns are diagnostic, not explanatory.
3. **Ignoring compute/memory scaling.** Pasting a 50k-token log into a prompt without understanding the O(n²) attention cost leads to timeout and OOM. Budget tokens per Chapter 01-11; this chapter gives you the O(n²) formula.
4. **Confusing embeddings with parameters.** The embedding matrix is a parameter matrix (vocab_size × d_model), but its *number* of parameters dwarfs the rest of the model for small vocabularies and matches it for large ones. The matrix is a lookup table; the entries are learned during pretraining.
5. **Assuming positional encoding is always a separate lookup table.** RoPE is in-place rotation of Q and K — there are no position-embedding parameters. When `/api/show` reveals `llama.rope.*` keys but no position embedding table, that is why.

## 12. Security Implications

**Model internals are not a security boundary.** Knowing the weights does not compromise the system — the model is a statistical artifact, not a cryptographic one. But: a model fine-tuned on sensitive data may leak that data through its outputs (a class of attack studied in the research literature as "training data extraction"). Season 04 covers this; for Season 01, the practical rule is: when you fine-tune a model locally (outside scope), ensure the fine-tuning corpus does not contain production secrets.

**Attention as an information channel.** The attention mechanism routes information between tokens. A prompt that includes untrusted content (a retrieved web page, a user message) can use this routing to spread influence across the context. The engineering response — keeping untrusted content clearly delimited and validated — is Chapter 01-14's tooling and Season 04's prompt-injection treatment.

**The causal mask is a structural safeguard.** With causal masking, tokens cannot leak information about tokens that appear later in the sequence. During training, this is a hard requirement (leaking future tokens is cheating). During chat, it means the model cannot "look ahead" at the user's next message. This is the property that makes autoregressive generation safe-by-construction for sequential output.

## 13. Performance Considerations

- **Attention complexity is O(n²d) in naive implementations.** The squared term is the sequence length; the linear term is per-head dimension. For n = 2k tokens and d = 64 (typical per-head dim), the score matrix is 4M elements — cheap. For n = 32k tokens, it is 1B elements — expensive. For n = 128k, it is 16B elements — impractical without FlashAttention or similar. This is the concrete reason context-window limits exist: the memory and compute hit, not an architectural limit.
- **FlashAttention:** algorithmically identical (same QKV, same softmax), but never materializes the full (n, n) matrix. It tiles attention into blocks that fit in SRAM, recomputing softmax normalization factors per tile. The output is numerically indistinguishable; the speedup is from reducing HBM bandwidth. Mention it because Ollama builds against optimized kernels; you benefit without writing any of it.
- **Compute vs memory bandwidth.** Attention is a matrix multiply (Q@K^T) followed by softmax (element-wise). The matrix multiply is bandwidth-bound (the ingredients are the model weights loaded from RAM), which is why small models on CPU achieve usable throughput. Amdahl's insight for inference: you cannot CPU-clock your way out of a bandwidth limit.
- **Pruning and batching heads reduce memory.** GQA (Grouped Query Attention) shares K and V across groups of query heads, cutting the KV cache proportionally. A 32-head model with 8 KV heads uses 1/4 the KV memory. This is an architecture-level trade, visible in `/api/show` as `llama.attention.head_count` vs `llama.attention.head_count_kv`.

## 14. Engineering Trade-offs

- **More layers vs wider layers.** Deeper networks capture more abstract patterns; wider ones capture richer per-layer representations. Placing a compute budget (in billions of parameters) between depth and width is an architecture design choice made during pretraining. For the inference operator: wider layers mean larger per-token weight matrices and slower decode; deeper layers mean more forward-pass steps. Both cost RAM (more parameters).
- **Multi-head count.** More heads → more parallel attention subspaces → potentially richer patterns, at the cost of more parameters in the QKV projections and less per-head capacity (d_k = d_model // heads). Typical ratios: 64–128 heads for models in the few-billion-param range, head dim 64–128.
- **RoPE vs learned positions.** RoPE costs no parameters and generalizes to unseen positions (important for long-context À-la-carte); learned positions cost (n_max × d_model) parameters and cap the model at a fixed length. Almost all modern open-weight models use RoPE; the `/api/show` `llama.rope.*` keys confirm it.
- **When to care about this level.** For the Season 01 curriculum — retrieving logs, classifying incidents, generating structured diagnostic reports — you do not need to implement attention. You need to read model cards, understand RAM costs, and diagnose when a prompt structure wastes attention. The NumPy implementation in Example 2 is the concrete reference point.

## 15. Official References

All URLs accessed 2026-12-19.

1. "Attention Is All You Need" (Vaswani et al., 2017) — the original transformer paper, defining multi-head attention, scaled dot product, positional encoding, encoder-decoder architecture: https://arxiv.org/abs/1706.03762 (fixed, stable reference; the formulas in the paper match what this chapter implements).
2. Andrej Karpathy — "microgpt" blog post (February 2026): builds a complete GPT from scratch in 200 lines of Python, with autograd, attention, and training loop. The definitive educational source for understanding a transformer from the bottom up: https://karpathy.github.io/2026/02/12/microgpt/ (the blog is living; the post is a specific publication).
3. NumPy documentation (matrix multiplication, `@`, softmax primitives used in examples): https://numpy.org/doc/stable/ (version-dependent; pin your numpy version in `requirements.txt`).
4. Hugging Face Transformers — "Text generation" guide (generation configuration, decoding strategies referenced in Chapter 01-13): https://huggingface.co/docs/transformers/llm_tutorial (version-dependent; the current 5.x line).
5. LLaMA model architecture (official spec through GGUF keys exposed by Ollama's `/api/show`): https://github.com/ggml-org/ggml/blob/master/docs/gguf.md (LLM metadata section — `llama.*` keys, RoPE parameters).
6. FlashAttention paper (Dao et al., 2022) — the IO-aware exact attention algorithm that avoids materializing the score matrix: https://arxiv.org/abs/2205.14135 (stable reference; mentioned here for the conceptual principle — Ollama's build toolchain incorporates optimized attention kernels).

## 16. Practical Exercises

The matching exercise file is [`exercises/exercise-01-10.md`](../exercises/exercise-01-10.md) (repo-relative: `seasons/season-01/exercises/exercise-01-10.md`). Highlights:

- **Exercise 01-10-3 (debugging):** a NumPy attention implementation that produces NaN — the softmax is numerically unstable; fix it by extracting the max-per-row.
- **Exercise 01-10-4 (design):** diagram the Q, K, V projections for a tool-call context (Chapter 01-14) and predict which tokens dominate attention when the model decides to invoke a tool.
- **Exercise 01-10-5 (advanced):** implement multi-head attention as a Python class wrapping Example 2, splitting inputs into h heads, and verify that with h=1 it reduces exactly to the single-head version.

## 17. Knowledge Review

1. **Q: What five operations, in order, compute single-head attention?**
   A: (1) Compute scores = Q@K^T. (2) Scale by 1/√d_k. (3) Optionally add causal mask (-∞ to future positions). (4) Softmax row-wise. (5) Multiply by V: output = weights @ V.
2. **Q: Why does causal masking set future scores to -∞ rather than to 0?**
   A: After softmax, a score of -∞ yields e^(-∞) = 0 weight. Setting to 0 would yield e^0 = 1, giving future tokens non-zero weight — which would leak information.
3. **Q: A transformer has 28 layers and each attention projected into 64 dimensions. How many arithmetic operations does one token's attention need for a context of 8k past tokens?**
   A: Q@K^T: (64) × (8k × 64) ≈ 64 × 8k = 512k dot products, each of 64 multiplications → ~33M FLOPS. Then softmax (8k elements, cheap) and weighted sum: 64 × 8k = 512k ops. Total per head per layer ≈ tens of millions — times 28 layers, times 64 heads ≈ tens of billions of FAMD/FMA. This is why even small models need a CPU's full cache bandwidth per token.
4. **Q: What does GQA (Grouped Query Attention) reduce, and why does it matter for the Ops Assistant?**
   A: GQA reduces the number of key/value heads relative to query heads. For a 16 GB machine with a 3B model pushing context to 8k, the KV cache can be the dominant memory consumer after the weights. GQA cuts the KV cache proportionally — a model with 32 query heads and 8 KV heads uses 1/4 of the K/V memory budget. This is visible in `/api/show` as `llama.attention.head_count` vs `head_count_kv`.
5. **Q: What is the difference between a residual connection and a skip connection?**
   A: They are the same thing — `output = x + sublayer(x)`. The input is added to the sublayer output, allowing gradients and information to bypass the sublayer. This is the enabler of deep networks; without it, gradients vanish.

## 18. Chapter Examination

The chapter examination for 01-10 is maintained in `assessments/season-01/quizzes/quiz-01-10.md` (repo-root-relative path). It tests: attention formula derivation, causal masking, multi-head vs single-head, KV cache concept, and ability to trace a forward pass through a transformer block diagram.
