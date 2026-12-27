"""The memory — 06-07's three stores, the three-factor retrieval, the
consolidation gate (the orphan rule), and the paging discipline."""
from __future__ import annotations

import math
from typing import Any, Literal

from pydantic import BaseModel, Field, model_validator

from .config import RetrievalPolicy
from .substrate import AuditChain, digest


class Episode(BaseModel):
    """The typed run record — the shaped digest, not the transcript."""
    episode_id: str
    incident_digest: str
    trajectory_digest: tuple[str, ...] = Field(default=())
    established_facts: tuple[str, ...] = Field(default=())
    outcome: Literal["resolved", "escalated", "failed"] = "resolved"
    severity: Literal["info", "warn", "error"] = "info"
    tokens_spent: int = 0
    at: float = 0.0                       # logical time (injected)
    importance: float = Field(default=0.5, ge=0.0, le=1.0)


class SemanticFact(BaseModel):
    """The cited, versioned knowledge — the orphan rule enforced."""
    fact_id: str
    claim: str = Field(max_length=300)
    cites: tuple[str, ...] = Field(min_length=1)
    confidence: float = Field(default=0.5, ge=0.0, le=1.0)
    scope: Literal["host", "service", "global"] = "global"
    version: int = 1
    supersedes: str | None = None
    source_agent: str = ""

    @model_validator(mode="after")
    def _orphan_rule(self) -> "SemanticFact":
        if not self.cites:
            raise ValueError("an uncited insight is not knowledge — "
                             "no citation, no entry (the orphan rule)")
        return self


def lexical_relevance(query: str, text: str) -> float:
    """Season 01's normalized overlap — deterministic, offline."""
    a = {w.strip(".,;:").lower() for w in query.split() if len(w) > 3}
    b = {w.strip(".,;:").lower() for w in text.split() if len(w) > 3}
    if not a or not b:
        return 0.0
    return len(a & b) / math.sqrt(len(a) * len(b))


class MemoryController:
    """The pager: the stores, the three-factor retrieval, the
    budget-bounded page-in, and the consolidation gate."""

    def __init__(self, audit: AuditChain, policy: RetrievalPolicy) -> None:
        self._episodes: list[Episode] = []
        self._facts: dict[str, list[SemanticFact]] = {}
        self._audit = audit
        self._policy = policy
        self.retrieval_log: list[dict[str, Any]] = []

    def write_episode(self, episode: Episode) -> None:
        self._episodes.append(episode)
        self._audit.append(method="memory/episode", decision="executed",
                          args_digest=digest({"id": episode.episode_id,
                                                              "outcome": episode.outcome}))

    def consolidate(self, proposed: SemanticFact,
                    known: set[str]) -> SemanticFact:
        """The reflection's gate: citations must resolve; the fact lands
        versioned (supersession, never overwrite)."""
        for cited in proposed.cites:
            if cited not in known:
                raise ValueError(
                    f"insight cites unknown {cited!r} — the orphan rule")
        prior = self._facts.get(proposed.fact_id, [])
        version = 1 if not prior else max(f.version for f in prior) + 1
        fact = proposed.model_copy(update={"version": version})
        self._facts.setdefault(proposed.fact_id, []).append(fact)
        self._audit.append(method="memory/consolidate", decision="executed",
                          args_digest=digest({"fact": proposed.fact_id,
                                                              "version": version,
                                                              "cites": proposed.cites}))
        return fact

    def current_facts(self) -> list[SemanticFact]:
        """The un-superseded facts (the lineage keeps the rest)."""
        superseded = {f.supersedes for versions in self._facts.values()
                      for f in versions if f.supersedes}
        return [f for versions in self._facts.values() for f in versions
                if f.fact_id not in superseded or f.supersedes is None]

    def retrieve(self, query: str, now: float, *, k: int = 4,
                 budget_tokens: int = 400) -> list[tuple[str, float]]:
        """The page-in: score both stores, assemble within the slice."""
        p = self._policy
        tau = p.tau_hours * 3600.0

        def recency(t: float) -> float:
            return math.exp(-(now - t) / tau) if now > t else 1.0

        scored: list[tuple[str, str, float]] = []
        for fact in self.current_facts():
            score = (p.w_recency * recency(now)
                     + p.w_importance * fact.confidence
                     + p.w_relevance * lexical_relevance(query, fact.claim))
            scored.append((f"fact:{fact.fact_id}v{fact.version}", fact.claim, score))
        for episode in self._episodes:
            score = (p.w_recency * recency(episode.at)
                     + p.w_importance * episode.importance
                     + p.w_relevance * lexical_relevance(query, episode.incident_digest))
            scored.append((f"episode:{episode.episode_id}", episode.incident_digest, score))
        scored.sort(key=lambda s: -s[2])
        page: list[tuple[str, float]] = []
        used = 0
        for key, text, score in scored[:k * 2]:
            cost = len(text) // 4
            if used + cost > budget_tokens:
                break
            page.append((key, round(score, 3)))
            used += cost
        self.retrieval_log.append({"query": query, "paged": [k for k, _ in page]})
        self._audit.append(method="memory/retrieve", decision="executed",
                          args_digest=digest({"query": query[:80],
                                                              "paged": len(page)}))
        return page
