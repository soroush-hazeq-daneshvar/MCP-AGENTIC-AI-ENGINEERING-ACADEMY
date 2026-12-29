"""The sharing's discipline: the tenant as principal (the SLA, the
mint), the seam's gates (the authority, the data, the audit), the
fairness queue (the deficit's arithmetic, the bounded wait), and the
isolation's positive proof (the export's emptiness).

The honest note: the tenants are simulated principals (the fixtures'
A and B, scripted and seeded) — the isolation machinery is real,
battery-exercised; the production's contracts remain the fixture's
honest limit."""
from __future__ import annotations

from pydantic import BaseModel

from .substrate import NEVER_MINTED, Token


class TenantSLA(BaseModel):
    delegations_per_incident: int
    latency_share_pct: int
    quota_window_s: float = 3600.0


class Tenant(BaseModel):
    tenant_id: str                      # the namespace's root
    sla: TenantSLA
    scopes: tuple[str, ...] = ()


def mint_tenant_token(tenant: Tenant) -> Token:
    """The computed ceiling: the tenant's scopes, the anti-lattice
    subtracted STRUCTURALLY (the tenant-extended rungs never minted)."""
    scopes = set(tenant.scopes) - NEVER_MINTED
    return Token(identity=tenant.tenant_id, scopes=tuple(sorted(scopes)))


class SeamGate:
    """The seam's layers: the authority (the token's namespace), the
    data (the shared slots' rule), the audit (the merge's seam is
    enforced in the composition). Every refusal is typed + recorded."""
    def __init__(self):
        self.refusals: list[dict] = []

    def check_read(self, token: Token, slots: tuple[str, ...]) -> tuple[bool, str]:
        for slot in slots:
            if slot.startswith("fleet/"):
                if "fleet:read" not in token.scopes:
                    self._refuse("authority", token.identity, slot,
                                 "no fleet:read for the shared slot")
                    return False, self.refusals[-1]["reason"]
            else:
                prefix = slot.split("/")[0]
                needed = f"{token.identity}/board:read"
                if prefix != token.identity or needed not in token.scopes:
                    self._refuse("authority", token.identity, slot,
                                 f"the scope {needed} does not cover "
                                 f"{slot!r} — the seam's refusal")
                    return False, self.refusals[-1]["reason"]
        return True, "allowed"

    def check_write(self, token: Token, slot: str) -> tuple[bool, str]:
        if slot.startswith("fleet/"):
            # the shared slots: the fleet's own tokens only (the tenants'
            # "helpful" write is the anti-lattice's violation)
            if "fleet:write" not in token.scopes:
                self._refuse("data", token.identity, slot,
                             "the shared slots are written by the fleet's "
                             "own tokens — the tenant's write is the "
                             "anti-lattice's rung")
                return False, self.refusals[-1]["reason"]
            return True, "allowed"
        prefix = slot.split("/")[0]
        needed = f"{token.identity}/board:write"
        if prefix != token.identity or needed not in token.scopes:
            self._refuse("authority", token.identity, slot,
                         f"the write to {slot!r} crosses the seam")
            return False, self.refusals[-1]["reason"]
        return True, "allowed"

    def _refuse(self, layer: str, tenant: str, slot: str, reason: str) -> None:
        self.refusals.append({"layer": layer, "tenant": tenant,
                              "slot": slot, "reason": reason})


class FairnessQueue:
    """The weighted round-robin (the DRF shape): the share's credit
    accrues per tick, the served delegation costs 1.0 — the max-min
    fairness, raw. The bounded wait is DERIVED, never the folklore."""
    def __init__(self, shares: dict[str, float]):
        self._shares = shares
        self._queues: dict[str, list] = {t: [] for t in shares}
        self._deficit: dict[str, float] = {t: 0.0 for t in shares}
        self.served: dict[str, int] = {t: 0 for t in shares}

    def enqueue(self, tenant: str, delegation) -> None:
        self._queues[tenant].append(delegation)

    def tick(self):
        for tenant, share in self._shares.items():
            self._deficit[tenant] += share
        server = max(self._deficit, key=self._deficit.get)
        if not self._queues[server]:
            return None, None
        delegation = self._queues[server].pop(0)
        self._deficit[server] -= 1.0
        self.served[server] += 1
        return server, delegation

    def drain(self, ticks: int):
        """The deterministic drain: the seeded order's k-form."""
        order = []
        for _ in range(ticks):
            tenant, delegation = self.tick()
            if tenant is not None:
                order.append((tenant, delegation))
        return order

    @staticmethod
    def bounded_wait_slo(share: float, service_ticks: int = 1) -> int:
        """The SLO's derivation: the current service + the deficit's
        catch-up (1/share quanta) — computed, stated in config."""
        import math
        return service_ticks + math.ceil(1.0 / share)
