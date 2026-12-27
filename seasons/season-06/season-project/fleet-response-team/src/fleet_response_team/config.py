"""The configuration surface — the season's doctrine: one versioned,
audited, eval-gated file; the runtime holds no policy constants."""
from __future__ import annotations

from typing import Any

from pydantic import BaseModel, Field, model_validator


class WeightTable(BaseModel):
    """06-08's adjudication policy, versioned."""
    version: str = "1.0"
    w_provenance: float = 0.4
    w_confidence: float = 0.3
    w_corroboration: float = 0.3
    verdict_threshold: float = 0.7

    @model_validator(mode="after")
    def _bounds(self) -> "WeightTable":
        if not 0.5 <= self.verdict_threshold <= 0.9:
            raise ValueError("verdict_threshold outside [0.5, 0.9] — the bounds have bounds")
        if abs(sum((self.w_provenance, self.w_confidence, self.w_corroboration)) - 1.0) > 1e-6:
            raise ValueError("weights must sum to 1.0")
        return self


class RetrievalPolicy(BaseModel):
    """06-07's retrieval policy: the three weights + the page-in slice."""
    version: str = "1.0"
    w_recency: float = 0.3
    w_importance: float = 0.4
    w_relevance: float = 0.3
    tau_hours: float = 24.0
    page_in_slice_pct: float = Field(default=15.0, ge=5.0, le=40.0,
                                     description="The working budget's share for retrieval.")


class TeamConfig(BaseModel):
    """The system's constitution: every dial, one place. The audit's
    first record hashes `public_view()`."""

    # the roster + the token partition (the security floor)
    roles: tuple[str, ...] = ("supervisor", "diagnostics", "remediation", "reporting")
    write_role: str = "remediation"

    # the team budget + the loop bounds
    team_budget: int = Field(default=20_000, gt=0)
    max_schedule_rounds: int = Field(default=4, ge=1, le=8)
    max_in_flight: int = Field(default=2, ge=1, le=4)
    aggregate_per_minute: int = Field(default=60, ge=10, le=120)

    # the board
    slots: dict[str, tuple[str, ...]] = Field(default_factory=lambda: {
        "saturation": (),                    # open: any roster member
        "oom_evidence": (),
        "primary_cause": (),
        "remediation_status": ("remediation",),   # owned: the write role only
        "postmortem": (),
    })

    # the policies (versioned)
    weights: WeightTable = Field(default_factory=WeightTable)
    retrieval: RetrievalPolicy = Field(default_factory=RetrievalPolicy)

    # the debates + escalation (the bounds have bounds)
    max_debate_rounds: int = Field(default=2, ge=1, le=4)
    escalation_per_5min: int = Field(default=5, ge=1, le=10)
    per_agent_work_cap: int = Field(default=3, ge=1, le=6)

    # the plan tree (06-06)
    max_depth: int = Field(default=2, ge=1, le=3)
    max_children: int = Field(default=6, ge=1, le=8)

    @model_validator(mode="after")
    def _invariants(self) -> "TeamConfig":
        if self.write_role not in self.roles:
            raise ValueError(f"write_role {self.write_role!r} not in the roster")
        if "supervisor" in self.slots.get("remediation_status", ()):
            raise ValueError("the supervisor may not own remediation_status — the prohibition")
        return self

    def public_view(self) -> dict[str, Any]:
        """The constitution record's content: the policy, never the
        credentials (no token material — 06-11's public_view rule)."""
        return {
            "roles": list(self.roles), "write_role": self.write_role,
            "team_budget": self.team_budget,
            "max_schedule_rounds": self.max_schedule_rounds,
            "max_in_flight": self.max_in_flight,
            "aggregate_per_minute": self.aggregate_per_minute,
            "slots": {k: list(v) for k, v in self.slots.items()},
            "weights": self.weights.model_dump(),
            "retrieval": self.retrieval.model_dump(),
            "max_debate_rounds": self.max_debate_rounds,
            "escalation_per_5min": self.escalation_per_5min,
            "max_depth": self.max_depth, "max_children": self.max_children,
        }
