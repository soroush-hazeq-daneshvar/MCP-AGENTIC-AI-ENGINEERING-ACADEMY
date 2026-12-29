"""The smallest honest fine-tune: the seeded MLP (65 parameters), the
hand-written backpropagation (the chain rule, line by line), the
LoRA mechanics (the frozen base + the rank-2 adapter), and the
canonical artifact (the digest's subject). Pure Python — no PyTorch,
no numpy, no GPU. The honest note: the capability is a fixture (the
synthetic data, the seeded functions); the pipeline's visibility is
the purpose, and the scale's capability is never claimed."""
from __future__ import annotations

import json
import random

from pydantic import BaseModel


def canonical_digest(weights) -> str:
    import hashlib
    canonical = json.dumps(weights, sort_keys=True,
                           separators=(",", ":"))
    return hashlib.sha256(canonical.encode()).hexdigest()[:16]


class TinyMLP:
    """6 -> 8 (ReLU) -> 1: 65 parameters, every line auditable."""
    def __init__(self, seed: int = 42):
        rng = random.Random(seed)               # the init's seed
        he1 = (2 / 6) ** 0.5
        he2 = (2 / 8) ** 0.5
        self.W1 = [[rng.gauss(0, 1) * he1 for _ in range(6)]
                   for _ in range(8)]
        self.b1 = [0.0] * 8
        self.W2 = [[rng.gauss(0, 1) * he2 for _ in range(8)]]
        self.b2 = [0.0]

    def forward(self, x: list[float]) -> tuple[list[float], list[float], float]:
        h_pre = [sum(w * xi for w, xi in zip(row, x)) + b
                 for row, b in zip(self.W1, self.b1)]
        h = [max(0.0, v) for v in h_pre]
        y = sum(w * hi for w, hi in zip(self.W2[0], h)) + self.b2[0]
        return h_pre, h, y

    def predict(self, x: list[float]) -> float:
        return self.forward(x)[2]

    def serialize(self) -> dict:
        return {"W1": self.W1, "b1": self.b1,
                "W2": self.W2, "b2": self.b2}


def numerical_gradient(model: TinyMLP, x: list[float], t: float,
                       sample: int = 6) -> list[tuple[str, int, int, float, float]]:
    """The hand's own verification: the finite difference vs. the
    derived gradient (the classic check — the autograd's absence
    demands it, the audit deserves it)."""
    eps = 1e-5
    checks = []
    # sample the W1 and W2 cells (both layers' chain rule segments)
    cells = ([("W1", i, j) for i in range(4) for j in range(3)]
             + [("W2", 0, j) for j in range(3)])[:sample]
    for name, i, j in cells:
        matrix = getattr(model, name)
        original = matrix[i][j]
        matrix[i][j] = original + eps
        loss_plus = (model.predict(x) - t) ** 2
        matrix[i][j] = original - eps
        loss_minus = (model.predict(x) - t) ** 2
        matrix[i][j] = original
        numerical = (loss_plus - loss_minus) / (2 * eps)
        # the derived gradient (the chain rule, inline):
        h_pre, h, y = model.forward(x)
        dy = 2.0 * (y - t)
        if name == "W2":
            derived = dy * h[j]
        else:
            derived = dy * model.W2[0][i] * (1.0 if h_pre[i] > 0 else 0.0) * x[j]
        checks.append((name, i, j, numerical, derived))
    return checks


def train(model: TinyMLP, data: list[tuple[list[float], float]], *,
          epochs: int = 200, lr: float = 0.05,
          shuffle_seed: int = 7) -> list[float]:
    """The hand-written backprop: the seeded shuffle (the determinism),
    the MSE, the chain rule's update — line by line, the derivation's
    peer (the lesson 08-09 §4.3 form)."""
    rng = random.Random(shuffle_seed)          # the shuffle's seed
    curve = []
    for epoch in range(epochs):
        order = list(range(len(data)))
        rng.shuffle(order)
        epoch_loss = 0.0
        for idx in order:
            x, t = data[idx]
            h_pre, h, y = model.forward(x)
            err = y - t
            epoch_loss += err * err
            dy = 2.0 * err / len(data)
            # the output layer's gradient
            for j in range(8):
                model.W2[0][j] -= lr * dy * h[j]
            model.b2[0] -= lr * dy
            # the hidden layer's gradient (the ReLU's gate)
            dh = [dy * model.W2[0][j] for j in range(8)]
            for i in range(8):
                gate = 1.0 if h_pre[i] > 0 else 0.0
                dh_pre_i = dh[i] * gate
                for j in range(6):
                    model.W1[i][j] -= lr * dh_pre_i * x[j]
                model.b1[i] -= lr * dh_pre_i
        curve.append(epoch_loss / len(data))
    return curve


def synthetic_data(seed: int = 100, count: int = 60) -> list[tuple[list[float], float]]:
    """The seeded fixture: the known function + the noise. The
    honest note: the synthetic provenance rides the card."""
    rng = random.Random(seed)                  # the data's seed
    data = []
    for _ in range(count):
        x = [rng.random() for _ in range(6)]
        target = (0.5 * x[0] + 1.5 * x[1] + 0.2 * x[2]
                  - 0.8 * x[3] + 0.05 + rng.gauss(0, 0.02))
        data.append((x, target))
    return data


def lora_adapt(base: TinyMLP, data: list[tuple[list[float], float]], *,
               rank: int = 2, lr: float = 0.05, epochs: int = 120,
               seed: int = 11) -> tuple[list, list]:
    """The LoRA mechanics, hand-built: the frozen base, the adapter's
    (B: 8x2, A: 2x6) — the gradients flow to B and A ONLY."""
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
            h = [max(0.0, v) for v in h_pre]
            y = sum(w * hi for w, hi in zip(base.W2[0], h)) + base.b2[0]
            err = y - t
            dy = 2.0 * err / len(data)
            # the backward: the chain rule through the product — the
            # gradients to B and A only (the base is FROZEN)
            for i in range(8):
                gate = 1.0 if h_pre[i] > 0 else 0.0
                dh_pre_i = dy * base.W2[0][i] * gate
                for k in range(rank):
                    gB = dh_pre_i * sum(A[k][j] * x[j] for j in range(6))
                    B[i][k] -= lr * gB
                for j in range(6):
                    gA = dh_pre_i * sum(B[i][k] for k in range(rank)) * x[j]
                    # (the full form: sum over i; the compact update)
                    A[_next_k(rank)][j] -= lr * gA / 8
    return B, A


def _next_k(rank: int, state=[0]) -> int:
    state[0] = (state[0] + 1) % rank
    return state[0]


class WeightsArtifact(BaseModel):
    """The versioned artifact + the pin's four elements."""
    artifact_id: str
    weights: dict
    weights_digest: str
    data_digest: str
    seed: int
    hyperparameters: dict
    curve: list[float]
    card: dict


def make_artifact(model: TinyMLP, curve: list[float], data: list,
                  *, seed: int, hyperparameters: dict) -> WeightsArtifact:
    weights = model.serialize()
    return WeightsArtifact(
        artifact_id="regional-triage-mlp-0.1",
        weights=weights,
        weights_digest=canonical_digest(weights),
        data_digest=canonical_digest([[x, t] for x, t in data]),
        seed=seed, hyperparameters=hyperparameters, curve=curve,
        card={"model_name": "regional-triage-mlp-0.1",
              "intended_use": "the triage score's seat (the regional fleet)",
              "known_limits": ["65 parameters (the tiny scale)",
                               "the synthetic data (the seeded fixture)",
                               "the pure-Python constraint (the form, not "
                               "the scale's capability)"]})
