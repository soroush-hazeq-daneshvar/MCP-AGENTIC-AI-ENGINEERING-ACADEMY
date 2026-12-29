"""The weights — the tiny model (the 08-09 build, carried), the
adapter's delta, and the artifact's pin. The honest note: the
capability is a fixture (the synthetic data, the seeded functions);
the pipeline's visibility is the purpose; the scale's capability is
never claimed."""
from __future__ import annotations

import hashlib
import json
import random


def canonical_digest(weights) -> str:
    canonical = json.dumps(weights, sort_keys=True,
                           separators=(",", ":"))
    return hashlib.sha256(canonical.encode()).hexdigest()[:16]


class TinyMLP:
    """6 -> 8 (ReLU) -> 1: 65 parameters, every line auditable."""
    def __init__(self, seed: int = 42):
        rng = random.Random(seed)
        he1 = (2 / 6) ** 0.5
        he2 = (2 / 8) ** 0.5
        self.W1 = [[rng.gauss(0, 1) * he1 for _ in range(6)]
                   for _ in range(8)]
        self.b1 = [0.0] * 8
        self.W2 = [[rng.gauss(0, 1) * he2 for _ in range(8)]]
        self.b2 = [0.0]

    def forward(self, x):
        h_pre = [sum(w * xi for w, xi in zip(row, x)) + b
                 for row, b in zip(self.W1, self.b1)]
        h = [max(0.0, v) for v in h_pre]
        y = sum(w * hi for w, hi in zip(self.W2[0], h)) + self.b2[0]
        return h_pre, h, y

    def predict(self, x):
        return self.forward(x)[2]

    def serialize(self):
        return {"W1": self.W1, "b1": self.b1,
                "W2": self.W2, "b2": self.b2}


def make_base_artifact(seed: int = 42) -> tuple[TinyMLP, str]:
    """The base + its pin (the fleet's supply chain)."""
    model = TinyMLP(seed=seed)
    return model, canonical_digest(model.serialize())


def make_adapter(tenant: str, seed: int = 11) -> dict:
    """The per-tenant delta (the rank-2 LoRA form): B (8x2) and
    A (2x6) — the 28 parameters instead of the 48."""
    rng = random.Random(seed)
    B = [[rng.gauss(0, 0.1) for _ in range(2)] for _ in range(8)]
    A = [[rng.gauss(0, 0.1) for _ in range(6)] for _ in range(2)]
    return {"B": B, "A": A,
            "adapter_digest": canonical_digest({"B": B, "A": A})}
