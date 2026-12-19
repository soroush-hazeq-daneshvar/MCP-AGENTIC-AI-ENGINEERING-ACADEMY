# Exercise 01-10 — Neural Networks and the Transformer

**Linked lesson:** [01-10-neural-networks-and-transformers.md](../lessons/01-10-neural-networks-and-transformers.md)  
**Estimated total time:** 3–4 hours  
**Prerequisites:** Lesson 01-10 (study before attempting); Python 3.12 with `numpy` installed.

---

## Exercise 01-10-1 — Neuron and layer forward pass

**Statement:** Implement `neuron(x, w, b, activation)` and `layer(x, W, b, activation)` supporting `relu`, `sigmoid`, and `tanh` activations, selected by a string parameter. Write three `pytest` tests verifying: (1) `relu(-1) == 0`, (2) a layer with `W = identity`, `b = 0` and activation `linear` (add "linear" as a fourth option) returns its input, (3) a `ValueError` is raised for an unknown activation name.

**Starter code:**

```python
import numpy as np
from numpy.typing import NDArray


def neuron(
    x: NDArray[np.floating],
    w: NDArray[np.floating],
    b: float,
    activation: str,
) -> float:
    """Compute one neuron's output: activation(dot(w, x) + b)."""
    # Your implementation here.
    ...


def layer(
    x: NDArray[np.floating],
    W: NDArray[np.floating],
    b: NDArray[np.floating],
    activation: str,
) -> NDArray[np.floating]:
    """Compute a layer's output: activation(W @ x + b)."""
    # Your implementation here.
    ...
```

**Acceptance criteria:**
- All three tests pass.
- Functions are fully type-annotated.
- Activations are dispatched via a dictionary, not a chain of `if` statements.

**Hints:**
- `np.identity(n)` creates the identity matrix.
- `1 / (1 + np.exp(-x))` is sigmoid; `np.tanh` is built in.

**Estimated time:** 25 minutes.

---

## Exercise 01-10-2 — Single-head attention, general form

**Statement:** Implement `attention(Q, K, V, causal: bool)` returning both the output and the attention weights. Verify with three hand-constructed cases:

1. **Uniform attention.** Q all equal to one vector, K all equal to that vector: every weight is 1/n after softmax.
2. **Identity attention.** Q = K = identity matrix, V = identity: the output should equal the lower-triangular part of the identity (row i averages values 0..i, all zeros except where the identity has a 1 in that range).
3. **Concentration.** Q[3] = 10 * K[0] (scaled strongly): row 3 of the weights should place nearly all mass (≥0.95) on column 0.

**Acceptance criteria:** The three cases produce the stated weights (within `1e-6` tolerance); `causal=True` zeroes all j > i positions in the weight matrix.

**Estimated time:** 30 minutes.

---

## Exercise 01-10-3 — Debugging: NaN attention

**Statement:** The starter implementation of attention produces `NaN` in the output for a particular input. Diagnose and fix.

**Starter code:**

```python
import numpy as np


def attention_buggy(Q: np.ndarray, K: np.ndarray, V: np.ndarray) -> np.ndarray:
    scores = Q @ K.T / np.sqrt(Q.shape[1])
    weights = np.exp(scores) / np.sum(np.exp(scores), axis=-1, keepdims=True)
    return weights @ V


def main() -> None:
    rng = np.random.default_rng(0)
    Q = rng.standard_normal((4, 8)) * 200   # large magnitudes
    K = rng.standard_normal((4, 8)) * 200
    V = rng.standard_normal((4, 16))
    out = attention_buggy(Q, K, V)
    print(out)  # contains NaN
```

**Tasks:**
1. Explain *why* the NaN appears (hint: `np.exp` overflows above ~709).
2. Fix the function using the max-subtraction trick shown in the lesson.
3. Add a regression test using the same `rng.standard_normal(...) * 200` input that asserts no NaN.

**Acceptance criteria:** The fixed function produces finite outputs for the given input; a `pytest` test reproduces the bug (fails on the old function, passes on the new).

**Estimated time:** 20 minutes.

---

## Exercise 01-10-4 — Design: attention topology for a tool-call prompt

**Statement:** You are designing the prompt structure for the Season 01 Ops Assistant (full tool-calling protocol arrives in Chapter 01-14). The prompt contains: a system message ("You are an ops assistant..."), 5 tool definitions (JSON Schemas), a 10-turn conversation history, and a current user question. Draft an ASCII diagram showing which regions of this prompt you expect to receive the highest attention weights when the model emits the decision to call tool `parse_log_file`. Then write a one-paragraph justification referencing: recency bias (later tokens get more attention by default), tool-name token co-reference, and the causal mask.

**Expected deliverable:** An ASCII diagram with at least 4 labeled regions and a justification paragraph.

**Acceptance criteria:**
- The diagram shows all four prompt regions (system, tools, history, user question) in causal order.
- The justification names the causal mask as the reason the user question cannot attend to the response that follows.
- The justification explains why the tool schema for `parse_log_file` — not just its name — is predicted to receive high attention (the schema contains the parameter descriptions the model needs to fill in arguments).

**Estimated time:** 35 minutes.

---

## Exercise 01-10-5 — Multi-head attention wrapper

**Statement:** Implement a `MultiHeadAttention` class:

```python
class MultiHeadAttention:
    def __init__(self, d_model: int, n_heads: int) -> None: ...
    def forward(self, x: np.ndarray) -> np.ndarray: ...
    def attention_weights(self, x: np.ndarray) -> list[np.ndarray]: ...
```

Requirements:
- `__init__` creates per-head projection matrices `Wq`, `Wk`, `Wv` (each `d_head × d_model` where `d_head = d_model // n_heads`), and an output projection `Wo` (`d_model × d_model`), initialized with `np.random.default_rng(seed).standard_normal` scaled by `1/sqrt(d_model)`.
- `forward` splits `x` into heads, applies single-head attention to each (reusing your Exercise 01-10-2 function), concatenates, and applies `Wo`.
- `attention_weights` returns the per-head weight matrices (for interpretability/inspection).
- Assert `d_model % n_heads == 0`.

**Acceptance criteria:**
- With `n_heads=1`, `forward` is exactly the single-head attention of the input with the given projections (verify by comparing against a direct single-head computation).
- `forward` output shape is `(seq_len, d_model)` for any input of shape `(seq_len, d_model)`.
- `attention_weights` returns `n_heads` matrices, each `(seq_len, seq_len)`, each row summing to 1.

**Estimated time:** 45 minutes.

---

## Exercise 01-10-6 — From attention weights to a diagnostic claim

**Statement:** Using your `attention_weights` from Exercise 01-10-5, write a script that:
1. Constructs a token sequence for the sentence from Section 8 of the lesson (with two occurrences of `host-7`).
2. Feeds it through your `MultiHeadAttention` with random projections.
3. Prints, for each head, the weight that the *second* `host-7` token places on the *first* `host-7` token, versus its average weight across all other positions.
4. Writes a short interpretation: with random (untrained) projections, is the co-reference link present? Why or why not? What would training change?

**Acceptance criteria:**
- The script runs without error and prints the specified comparison per head.
- The interpretation correctly states that random projections produce no meaningful co-reference, and that training adjusts Q/K so that token identity (same string → often same embedding) creates high dot products — the mechanism is representational, not magical.

**Estimated time:** 25 minutes.
