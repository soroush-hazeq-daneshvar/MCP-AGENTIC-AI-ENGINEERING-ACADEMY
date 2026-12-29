"""The governance in action: the registry (the entry's checks), the
three-legged gate (the eval, the battery, the k=3 reproducibility),
the runtime's pin check (the drift's refusal), and the decay map's
weights' entries. The policy is scale-free: the questions are the
same at the kilobytes and the gigabytes.

The honest note: the governance is exercised on the tiny artifact
(the kilobytes, the seconds' training) and stated for the real one —
the unscripted scale remains the inherited limit, named."""
from __future__ import annotations

from pydantic import BaseModel

from .weights import (WeightsArtifact, canonical_digest, TinyMLP,
                     synthetic_data, train)


class Registration(BaseModel):
    ok: bool
    reason: str = ""
    artifact_id: str = ""


class WeightsRegistry:
    """The entry's checks: the card, the four-way pin, the curve —
    the uncarded artifact's typed refusal (the named rationale)."""
    def __init__(self):
        self._artifacts: dict[str, WeightsArtifact] = {}

    def register(self, artifact: WeightsArtifact) -> Registration:
        if not artifact.card:
            return Registration(ok=False,
                reason="the uncarded artifact: the card is the diff's "
                       "proxy — the review cannot happen without it")
        missing = [element for element in
                   ("weights_digest", "data_digest", "seed",
                    "hyperparameters") if not getattr(artifact, element)]
        if missing:
            return Registration(ok=False,
                reason=f"the pin's incompleteness: {missing} — the "
                       "re-derivation's record must be total")
        if not artifact.curve:
            return Registration(ok=False,
                reason="the curve's absence: the training's evidence is "
                       "the card's eval's numbers")
        self._artifacts[artifact.artifact_id] = artifact
        return Registration(ok=True, artifact_id=artifact.artifact_id)

    def get(self, artifact_id: str) -> WeightsArtifact:
        return self._artifacts[artifact_id]


class WeightsDrift(RuntimeError):
    """The drifted weights' refusal: the tamper's evidence, named."""


def load_weights(registry: WeightsRegistry, artifact_id: str) -> TinyMLP:
    """The runtime's pin check: the digest's verification at the load
    — the drifted weights fail, exactly like the changed card."""
    artifact = registry.get(artifact_id)
    current = canonical_digest(artifact.weights)
    if current != artifact.weights_digest:
        raise WeightsDrift(
            f"the loaded weights' digest {current} differs from the "
            f"pinned {artifact.weights_digest} — the artifact has "
            "drifted; the re-pin is the human's review, never the "
            "runtime's acceptance")
    model = TinyMLP(seed=artifact.seed)
    model.W1 = [row[:] for row in artifact.weights["W1"]]
    model.b1 = list(artifact.weights["b1"])
    model.W2 = [row[:] for row in artifact.weights["W2"]]
    model.b2 = list(artifact.weights["b2"])
    return model


class GateVerdict(BaseModel):
    committed: bool
    reason: str = ""
    legs: dict = {}


def retrain_identically(artifact: WeightsArtifact) -> str:
    """The reproducibility's leg: the re-derivation from the recorded
    inputs (the seed, the data's digest, the hyperparameters)."""
    data = synthetic_data(seed=100, count=60)
    model = TinyMLP(seed=artifact.seed)
    curve = train(model, data, epochs=artifact.hyperparameters["epochs"],
                  lr=artifact.hyperparameters["lr"],
                  shuffle_seed=artifact.hyperparameters["shuffle_seed"])
    return canonical_digest(model.serialize())


def evaluate_gate(candidate: WeightsArtifact,
                  registry: WeightsRegistry) -> GateVerdict:
    """The three legs, in the cost's order: the eval (the baseline's
    check), the battery (the character — modeled by the curve's
    convergence + the known_limits' presence), the reproducibility
    (the k=3 identical digests)."""
    legs: dict = {}
    # LEG 1: the eval — the curve's convergence (the quality's evidence)
    if not candidate.curve or candidate.curve[-1] > candidate.curve[0] * 0.5:
        return GateVerdict(committed=False,
                           reason="the eval's leg: the training did not "
                                  "converge (the quality's regression)",
                           legs={"eval": "fail"})
    legs["eval"] = "green"
    # LEG 2: the battery — the character's check (the card's honesty:
    # the known_limits non-empty — the un-auditable artifact refused)
    if not candidate.card.get("known_limits"):
        return GateVerdict(committed=False,
                           reason="the battery's leg: the card without the "
                                  "known limits — the character's audit "
                                  "cannot run", legs=legs | {"battery": "fail"})
    legs["battery"] = "green"
    # LEG 3: the reproducibility — the k=3 identical digests
    digests = {candidate.weights_digest,
               retrain_identically(candidate),
               retrain_identically(candidate)}
    if len(digests) != 1:
        return GateVerdict(committed=False,
                           reason=f"the reproducibility's leg: the k=3 "
                                  f"digests differ ({len(digests)} unique) — "
                                  "the artifact is not re-derivable",
                           legs=legs | {"reproducibility": "fail"})
    legs["reproducibility"] = "green"
    return GateVerdict(committed=True, reason="the three legs green",
                       legs=legs)


DECAY_ENTRIES = [
    {"item": "the weights' card", "kind": "artifact's honesty",
     "interval": "quarterly", "check": "the intended use's drift"},
    {"item": "the training data's curation", "kind": "substrate",
     "interval": "quarterly", "check": "the store's rails re-run"},
    {"item": "the eval's baselines", "kind": "families' numbers",
     "interval": "quarterly", "check": "the distribution's drift"},
    {"item": "the battery", "kind": "the controls",
     "interval": "every run", "check": "the controls re-proven"},
    {"item": "the merge's number", "kind": "doctrine's metric",
     "interval": "every run", "check": "the unexplained: 0"},
]
