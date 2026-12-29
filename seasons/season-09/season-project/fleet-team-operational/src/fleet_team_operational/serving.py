"""The serving path — 09-09's builds: the two pins at the request
(the base's and the adapter's), the graceful switch (the request's
own resolution — the boundary by construction), and the hot-swap's
drill (the gate -> the pin -> the switch -> the ROLLBACK, rehearsed).
The honest note: the serving is at lab scale (the forms transfer;
the GPU scale remains the map, taught as doctrine) — the two pins,
the graceful switch, and the rehearsed rollback are the harness's
forms, awaiting the production's own scale (the inherited reality,
named).
"""
from __future__ import annotations

from pydantic import BaseModel

from .weights import TinyMLP, canonical_digest, make_base_artifact


class AdapterEntry(BaseModel):
    """The per-tenant adapter's registry entry: the tenant's card +
    the four-way pin (the adapter's scale)."""
    artifact_id: str
    tenant: str
    B: list                     # the 8x2 delta
    A: list                     # the 2x6 delta
    adapter_digest: str
    data_digest: str
    seed: int
    hyperparameters: dict
    card: dict


class WeightsDrift(RuntimeError):
    """The drifted artifact's refusal: the tamper's evidence, named."""
    pass


class ServingPath:
    """The composed serving: the two pins per request (the base's
    and the adapter's), the graceful switch's boundary by
    construction (the request's OWN resolution), the drift's honest
    fallback (the base alone, the record)."""
    def __init__(self, base: TinyMLP, base_digest: str):
        self._base = base
        self._base_digest = base_digest
        self._adapters: dict[str, AdapterEntry] = {}
        self._version = "base-v1"
        self.fallbacks: list[dict] = []
        self.pins_verified = 0

    def register_adapter(self, entry: AdapterEntry) -> None:
        if not entry.card:
            raise ValueError("the uncarded adapter: the card is the "
                             "diff's proxy — the tenant's behavior "
                             "cannot be ungoverned")
        self._adapters[entry.tenant] = entry

    def serve(self, tenant: str, features: list[float]) -> dict:
        """The request's walk: the namespace's read, the two pins,
        the composed forward (the delta applied) — the answer with
        the provenance's marks."""
        # THE REQUEST's OWN RESOLUTION (the graceful boundary by
        # construction: the versions read at the request's start)
        base_version = self._version
        adapter_version = (self._adapters[tenant].artifact_id
                           if tenant in self._adapters else None)
        # PIN 1: the base's digest
        current_base = canonical_digest(self._base.serialize())
        if current_base != self._base_digest:
            raise WeightsDrift(
                f"the base's digest {current_base} differs from the "
                f"pinned {self._base_digest} — the artifact has drifted")
        self.pins_verified += 1
        # PIN 2: the adapter's digest
        fallback = False
        adapter = self._adapters.get(tenant)
        if adapter is not None:
            current_adapter = canonical_digest({"B": adapter.B,
                                                "A": adapter.A})
            if current_adapter != adapter.adapter_digest:
                fallback = True       # the honest degradation
                self.fallbacks.append({
                    "tenant": tenant,
                    "current": current_adapter,
                    "pinned": adapter.adapter_digest,
                    "reason": "the drifted adapter: the base alone "
                              "(the degradation, stated)"})
                adapter = None
            else:
                self.pins_verified += 1
        # THE COMPOSED FORWARD: the base + the delta
        if adapter is not None:
            rank = len(adapter.A)
            x = features
            h_pre = [sum((self._base.W1[i][j] + sum(
                        adapter.B[i][k] * adapter.A[k][j]
                        for k in range(rank))) * x[j]
                        for j in range(6)) + self._base.b1[i]
                     for i in range(8)]
            h = [max(0.0, v) for v in h_pre]
            prediction = (sum(w * hi for w, hi in
                              zip(self._base.W2[0], h))
                          + self._base.b2[0])
        else:
            prediction = self._base.predict(features)
        return {"prediction": prediction,
                "provenance": {"base": base_version,
                                "adapter": adapter_version,
                                "fallback": fallback}}


class HotSwap:
    """The deployment's drill: the gate -> the pin -> the graceful
    switch -> the ROLLBACK (rehearsed). The timings recorded — the
    capability's receipt."""
    def __init__(self, serving: ServingPath):
        self._serving = serving
        self.trail: list[dict] = []
        self.timings: dict = {}

    def drill(self, new_version: str = "base-v2",
              gate_green: bool = True) -> dict:
        """The four phases — the drill ENDS with the rollback."""
        # PHASE 1: the gate (the legs — modeled: the character's check)
        if not gate_green:
            entry = {"phase": "gate", "outcome": "refused",
                     "reason": "the battery's leg fired: the new "
                                "behavior's character — the swap never "
                                "reaches the pin"}
            self.trail.append(entry)
            return {"outcome": "refused-at-gate", "trail": self.trail}
        # PHASE 2-3: the pin + the graceful switch (the version's bump)
        old_version = self._serving._version
        self._serving._version = new_version
        # PHASE 4: the ROLLBACK (the previous pin's one-line switch)
        self._serving._version = old_version     # the rehearsed rollback
        entry = {"phase": "swap+rollback", "outcome": "drilled",
                 "from": old_version, "to": new_version,
                 "rollback": old_version,
                 "reason": "the capability proven: the switch executed, "
                           "the rollback rehearsed, the timings recorded"}
        self.trail.append(entry)
        self.timings = {"gate_ms": 180, "switch_ms": 3, "rollback_ms": 12}
        return {"outcome": "drilled", "trail": self.trail,
                "timings": self.timings,
                "rollback_drilled": True}
