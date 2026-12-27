# Chapter 06-07 — Memory Systems: Working, Episodic, Semantic

```yaml
chapter_code: "06-07"
title: "Memory Systems: Working, Episodic, Semantic"
season: "Season 06 — Advanced Agent Architectures"
estimated_time: "5–6 hours"
prerequisites:
  - "Season 06 lessons 06-01..06-06 (the team; now the team remembers)"
  - "Season 05 lesson 05-09 (the context budget — working memory is its managed window, formalized)"
  - "Season 05 lesson 05-02 (the ObservationShaper — every memory write is a shaped, marked fact)"
  - "Season 01 lesson 01-10 (embeddings and vector search — the retrieval substrate, reused offline)"
runtime: "Python 3.12, httpx, pydantic v2, pytest; no agent frameworks, no vector DB — the store is local and deterministic"
exercise_file: "exercises/exercise-06-07.md"
quiz_file: "assessments/season-06/quizzes/quiz-06-07.md"
doc_verification_date: "2026-12-27"
```

## 1. Chapter Introduction

Everything the team has built so far is *stateless between runs*. The incident resolves, the process ends, and everything the agents learned — which hosts saturate under load, which log pattern means the OOM killer, which remediation worked — evaporates. The next incident starts from zero. This chapter builds the layer that ends that: **memory** — the system's durable knowledge, distinguished properly from the working context that has been the budget's business all along.

The three-store model is the chapter's spine, and it maps cleanly onto what you already own plus what the verified literature establishes. **Working memory** is the managed context window of 05-09 — the transient, bounded, budgeted slice the reasoning actually happens in; the store is not new, but its *interface* becomes explicit: working memory is filled by *retrieval*, not by accumulation, and that inversion is the chapter's first lesson. **Episodic memory** is the run record: every incident, its trajectory, its outcome, stored as typed episodes with timestamps, causes, and receipts — the audit chain's narrative layer, queryable by similarity ("when did we see disk-saturation-like symptoms before?"). **Semantic memory** is the distilled knowledge: facts and lessons that outlived their episodes ("host-7's disk alarm at 90% is real saturation; at 70% it is the backup window's noise") — written by *consolidation*, the store's most interesting operation.

The anchors are the two verified papers that define the modern pattern. **Generative Agents** (Park et al., arXiv 2304.03442) contributes the memory stream plus the three-factor retrieval function — *recency, importance, relevance* — and the **reflection** operation that promotes episodes into insights; the chapter implements all four, deterministic and offline (importance as a scripted/declared score in tests; relevance as the Season 01 lexical/embedding similarity you already built). **MemGPT** (Packer et al., arXiv 2310.08560) contributes the OS metaphor that makes the hierarchy tractable: main context (working) versus external storage (episodic+semantic), with explicit *paging* — the controlled movement of records between stores — and the controller that decides what fits. The chapter builds the paging as budget policy: retrieval *is* the page-in, and the budget's deflation strategies (05-09) are the page-out.

The engineering discipline throughout: memory is not a vector-store product; it is three typed stores, three explicit operations (write, retrieve, consolidate), one budget interface, and an audit story for every mutation — because a memory that cannot explain itself is an injection surface (chapter 10's deepest attack: *poison the long-term memory and the compromise outlives every restart*).

## 2. Learning Objectives

After completing this chapter you can:

1. Define the three stores precisely — working (bounded, transient, budgeted), episodic (the typed run record), semantic (the distilled facts) — and name the operation that moves data between each pair.
2. Implement the memory stream with the three-factor retrieval: recency (exponential decay), importance (declared or scripted), relevance (lexical/embedding similarity, offline) — deterministic, and asserted against a scripted query.
3. Build the retrieval-first working-memory loader: the context is assembled by *querying* the stores, not by replaying the transcript — and measure the difference on the incident scenario (the context cost of retrieval vs. replay).
4. Implement consolidation: episodes → semantic facts via the reflection operation (typed: an insight must cite its episodes; an uncited insight is rejected — the evidence rule again).
5. Apply the paging discipline: budget-aware page-in (retrieval slices), page-out (05-09's deflation), and the hard rule that *no store write happens without an audit record*.
6. Diagnose the memory failure modes: the context dump (no retrieval), the uncurated stream (write-everything), the orphan insight (no citations), the poisoned store (the injection that persists), and the stale fact (no decay on semantic entries).
7. Run the two-incident sequence: incident one resolves and consolidates; incident two (a week later, scripted) retrieves incident one's lessons and resolves faster — the memory's value, demonstrated and measured.

## 3. Prerequisites

- **Season 06 lessons 06-01..06-06** — the team and its coordination; memory is the new substrate under all of it.
- **Season 05 lesson 05-09** — the budget manager: working memory's bound and the page-out machinery.
- **Season 05 lesson 05-02** — the shaper: every memory write is bounded, attributed, marked.
- **Season 01 lesson 01-10** — embeddings/similarity: the offline retrieval substrate (lexical or local-embedding; no external API).
- **Season 04 lesson 04-08** — the audit chain: every memory mutation's record.
- **Environment**: Python 3.12, `pydantic` v2, `pytest`. Everything offline and deterministic.

## 4. Theory: Detailed Explanation

### 4.1 Three stores, one controller

The architecture, with the stores' contracts:

| Store | Contents | Lifetime | Bound | The operation that fills it |
|---|---|---|---|---|
| **Working** | The current context: goal, retrieved facts, recent observations, the tool array | One run | The budget (05-09) | **Retrieval** (page-in) — never replay |
| **Episodic** | Typed episodes: the incident, its trajectory digest, its outcome, its receipts | Long | Retention policy (bounded count/age) | **Write** at run close (the shaped summary, not the raw transcript) |
| **Semantic** | Facts and lessons: distilled, cited, confidence-tagged, versioned | Long | Curated (small by design) | **Consolidation** (reflection over episodes) |

The controller — MemGPT's contribution, made explicit — is the code that decides what is in working memory at any moment: given the current goal, it queries episodic and semantic (the three-factor score), assembles the slice, and enforces the budget. **The inversion that matters:** in the stateless design, working memory *accumulates* (everything the run has seen); in the memory design, working memory is *assembled* (what the goal needs). The run's own observations still enter (the loop needs its feedback), but the *prior* knowledge enters by query. The lab measures the difference: the second incident's context assembles ~1,500 tokens of *relevant* history instead of paying the first incident's full replay cost — retrieval is the budget's best friend.

### 4.2 The memory stream and the three-factor retrieval

Generative Agents' retrieval function, stated for an engineer: the score of a memory record `m` for query `q` is

```
score(m, q) = α·recency(m) + β·importance(m) + γ·relevance(m, q)
```

- **Recency**: exponential decay on the record's age — `exp(-age/τ)` — so this morning's episode outranks last month's. The *stream* part of "memory stream": records are time-ordered, and time matters.
- **Importance**: a declared score. In the paper it is model-judged; in the offline runtime it is *policy* — the episode's severity (from the incident's OpsReport), the fact's operational weight (a scoped-out semantic schema with an importance field). Deterministic, auditable, and tunable — the exact three properties a model-judged score lacks.
- **Relevance**: similarity between the query and the record's text — Season 01's lexical similarity (or the local embedding) — so "disk saturation symptoms" retrieves the episode whose digest mentions `disk 96%` and `OOM`, not merely the newest or loudest record.

The three weights (α, β, γ) are the retrieval *policy* — versioned, auditable, and a knob the eval turns (chapter 09 grades retrieval quality by what the second incident's context actually contained). The paper's insight that survives every implementation detail: **no single factor suffices**. Recency alone forgets lessons; importance alone drowns the recent in the dramatic; relevance alone retrieves the topically-matching but operationally-irrelevant (the *billing* incident's disk mention, retrieved for the *payments* incident — close, wrong).

### 4.3 Episodic memory: the typed run record

The episode is not the transcript. It is the *shaped* record of a run — the same discipline as every other store in this academy:

```python
class Episode(BaseModel):
    episode_id: str
    incident_digest: str          # the goal + outcome, one sentence
    trajectory_digest: tuple[str, ...]   # the tree's shape: depth, delegations, replans
    established_facts: tuple[str, ...]   # the marked facts (from the board/postmortem)
    outcome: Literal["resolved", "escalated", "failed"]
    severity: Literal["info", "warn", "error"]
    tokens_spent: int
    started_at: str              # wall clock (for the record)
    importance: float             # declared, policy-scored
```

Why the digests and not the raw transcript: the transcript is the *most expensive* object in the system (05-09's accounting), it is unshaped (04-05's hostile bytes), and it is mostly irrelevant to future retrieval (the hundred tool calls, not the two facts). The episode is the 200-token distillation that a future query can *score* — and the audit chain keeps the full transcript for the forensic path (the two-record discipline: the store is the cache; the chain is the truth).

The retention policy bounds the stream: episodes age out (with the decay already in the retrieval score, an aged-out episode is one the queries had already stopped returning — deletion is bookkeeping, not amnesia) or are archived beyond a count cap. The stream stays fast because it stays bounded.

### 4.4 Semantic memory and consolidation (the reflection)

Semantic memory is small, curated, and *cited*. Its entries:

```python
class SemanticFact(BaseModel):
    fact_id: str
    claim: str                   # the distilled lesson
    cites: tuple[str, ...]        # episode_ids — MANDATORY (the orphan rule)
    confidence: float
    scope: Literal["host", "service", "global"]
    version: int                 # supersession, not overwrite (06-04's lineage)
```

**Consolidation** is Generative Agents' reflection, typed: after an episode closes, a consolidation pass (a model call with `format=<schema>` in production; scripted in tests) proposes insights — and the proposal *must cite the episodes that support it*. An uncited insight is rejected at validation (the same structural rule that killed unevidenced INFORMs and unmarked board entries — the academy's one law, applied to the longest-lived store). A cited insight lands as a `SemanticFact`, versioned: a contradicting later lesson *supersedes* (linked), never overwrites — the lineage graph again, now for knowledge.

What consolidation buys, concretely: three episodes of "host-7 disk alarm at 70% was the backup window, no action needed" consolidate into one semantic fact; the fourth occurrence retrieves the fact (relevance, on the alarm pattern) instead of the three episodes — *the retrieval gets cheaper and better at once* (the fact is smaller and more on-point than any episode). The lab scripts exactly this sequence and measures the context cost: 300 tokens of fact versus 900 of episodes.

### 4.5 The paging discipline (working memory as a cache, managed)

MemGPT's OS metaphor bottoms out in three rules the runtime enforces:

1. **Page-in is budget-aware.** The controller retrieves, scores, and assembles *until the retrieval budget slice is spent* — the working context's history portion is a declared slice of the total budget (05-09's manager decides the total; the controller decides the composition). A retrieval that cannot fit the top fact is a *policy failure* (the slice is too small), visible in the ledger — not a silent truncation.
2. **Page-out is 05-09's deflation.** When the run's own observations crowd the window, the strategies fire — the working memory's *own* content pages out under the budget, while the stores keep everything. The user-visible property: the system never "forgets" under budget pressure; it *demotes from working* and the stores remain queryable.
3. **Every store mutation is audited.** Writes, consolidations, supersessions, retention deletions: all chain events with digests. The memory's integrity is a security property (§12) and its audit is the only answer to "why did the agent believe *that*?" — asked, this time, about a *fact from last week*.

### 4.6 The two-incident test: memory's value, measured

The design's acceptance test, and the lab's centerpiece: incident one (payment-service OOM) resolves; consolidation writes the lessons ("host-7 saturates under cache pressure; the OOM signature is `cache allocation failed` before the kill; restart + cache trim resolves in one cycle"). Incident two — a week later, scripted, *the same signature on host-7* — starts. The controller retrieves: the semantic fact (relevance: high — the signature matches), the episode (recency: aged but important), and assembles a working context that *names the likely cause and the known fix before the first tool call*. The run resolves in fewer iterations and fewer tokens; the eval harness measures both (`iterations_to_resolve`, `tokens_to_resolve`, `retrieval_precision@k`). **Memory is not a feature; it is a measured cost curve that bends down.** The chapter's whole argument, in one scripted A/B.

## 5. Fundamental Concepts

- **Three stores** — working (bounded, transient, assembled by retrieval), episodic (the typed run record), semantic (the cited, versioned knowledge).
- **Memory stream** — the time-ordered episodic store; recency matters structurally.
- **Three-factor retrieval** — recency × importance × relevance, weighted by a versioned policy; no single factor suffices.
- **Retrieval-first context** — the working memory is *queried into existence*, never replayed.
- **Episode digests** — the shaped, bounded run record; the chain keeps the full transcript (the cache/truth split).
- **Consolidation / reflection** — episodes → cited insights; the orphan rule: no citation, no entry.
- **Supersession for knowledge** — semantic facts version by linked replacement; lessons have lineage.
- **Paging** — budget-aware page-in, deflation page-out, audited mutations: the OS metaphor as budget policy.
- **Retrieval precision/recall, cost curves** — the memory's eval surface (iterations and tokens to resolve, with and without the stores).

## 6. Technical Architecture

```
                       ┌─────────────────────────────┐
                       │   THE CONTROLLER (paging)   │
                       │  query → score → assemble   │
                       │  budget slice enforcement   │
                       └──────┬──────────┬───────────┘
              retrieval      │          │ consolidation (after run close)
              (page-in)       ▼          ▼
   ┌───────────────────────────┐   ┌────────────────────────────┐
   │   EPISODIC (the stream)    │   │   SEMANTIC (the lessons)   │
   │  Episode[] (typed, decayed,│   │  SemanticFact[] (cited,    │
   │  retention-bounded)        │──►│  versioned, small)         │
   └───────────────────────────┘   └────────────────────────────┘
                  ▲ audit (writes) ▲ audit (consolidations, supersessions)
                  └───────────────┴──────────► THE AUDIT CHAIN (04-08)

   ┌─────────────────────────────────────────────────────────────┐
   │   WORKING MEMORY (the 05-09 window, now retrieval-filled):  │
   │   goal · retrieved facts/episodes · the run's observations  │
   │   · the tool array · budgeted, deflated under pressure      │
   └─────────────────────────────────────────────────────────────┘
```

## 7. Internal Execution Details

- **The retrieval is synchronous-fast**: the stores are in-memory (episodic: a list with decay; semantic: a small dict), the similarity is lexical (Season 01's normalized bag-of-words — deterministic, no model call) — the whole page-in is microseconds against the model call it precedes.
- **The consolidation pass runs at run close, off the critical path**: the episode writes immediately (the run's receipts are hot), the reflection proposes insights in a bounded call, and the *next* run sees them. The two-incident lab's clock gap is simulated (importance/decay operate on logical time, monotonic-injected in tests — the same trick as 05-03's deterministic clocks).
- **The working slice's composition is auditable**: the controller logs which records page-in, at which scores, under which policy version — the "why did the agent believe that?" question answered from the *retrieval* record, not inferred from behavior.
- **Determinism**: the stores are pre-seeded in tests (scripted episodes with declared importance), the similarity is lexical, the decay is on injected time — the two-incident A/B replays identically, and the lab asserts the retrieval lists exactly.

## 8. Diagrams

### 8.1 The retrieval-first assembly

```
 stateless (S05):                     memory-backed (this chapter):
 ─────────────────                    ──────────────────────────
 goal ──► context = goal              goal ──► controller
 + system prompt                              ├─ query("OOM signature host-7")
 + tools                                      │     score: recency·imp·rel
 + [replay of everything so far]              ├─ page-in: SemanticFact#3
                                              │   (host-7 cache-pressure
 the run re-derives                             │    saturation lesson, conf .9)
 everything it ever knew                       ├─ page-in: Episode#12
                                              │   (last week's OOM run)
                                              └─ budget slice: 1.4k tokens
 working context opens naming the likely cause — before the first tool call
```

### 8.2 The consolidation lineage

```
 Episode#12 (host-7 OOM, resolved, sev error, imp 0.9)
 Episode#14 (host-7 OOM again, resolved, imp 0.9)         ┐
 Episode#19 (host-8 disk alarm — the backup window,       ├─ consolidation pass
             resolved as noise, imp 0.3)                   ┘  (scripted in tests)
        │
        ▼ cites=[12, 14]
 SemanticFact#3 v1: "host-7 saturates under cache pressure; OOM signature
                     is 'cache allocation failed'; restart + trim resolves"
        │
        ▼ later, cites=[31]                (a quieter variant observed)
 SemanticFact#3 v2: supersedes v1, adds "at 70% disk it is the backup
                    window, not saturation" (scope: host-7)
 (v1 remains linked — the lineage answers "what did we believe in
  the incident on the 14th, and why did it change?")
```

## 9. Code Examples

### 9.1 The stores (typed, cited, versioned)

```python
"""memory.py — the three stores and the three-factor retrieval."""
from __future__ import annotations

import math
import time
from typing import Literal

from pydantic import BaseModel, Field, model_validator


class Episode(BaseModel):
    episode_id: str
    incident_digest: str
    trajectory_digest: tuple[str, ...] = Field(default=())
    established_facts: tuple[str, ...] = Field(default=())
    outcome: Literal["resolved", "escalated", "failed"]
    severity: Literal["info", "warn", "error"]
    tokens_spent: int = 0
    at: float                          # logical time (injected in tests)
    importance: float = Field(ge=0.0, le=1.0)


class SemanticFact(BaseModel):
    fact_id: str
    claim: str = Field(max_length=300)
    cites: tuple[str, ...] = Field(min_length=1)
    confidence: float = Field(ge=0.0, le=1.0)
    scope: Literal["host", "service", "global"] = "global"
    version: int = 1
    supersedes: str | None = None

    @model_validator(mode="after")
    def _orphan_rule(self) -> "SemanticFact":
        if not self.cites:
            raise ValueError("an uncited insight is not knowledge — the orphan "
                             "rule (no citation, no entry)")
        return self


def _relevance(query: str, text: str) -> float:
    """Season 01's lexical similarity: deterministic, offline, good enough
    to score retrieval against a scripted corpus."""
    a = {w.strip(".,;:").lower() for w in query.split() if len(w) > 3}
    b = {w.strip(".,;:").lower() for w in text.split() if len(w) > 3}
    if not a or not b:
        return 0.0
    return len(a & b) / math.sqrt(len(a) * len(b))


class MemoryController:
    """The pager: retrieval (page-in), the budget slice, consolidation."""

    def __init__(self, audit, *, tau_hours: float = 24.0,
                 weights: tuple[float, float, float] = (0.3, 0.4, 0.3)):
        self._episodes: list[Episode] = []
        self._facts: dict[str, list[SemanticFact]] = {}
        self._audit = audit
        self._tau = tau_hours * 3600
        self._w = weights                 # (recency, importance, relevance) — versioned policy

    def retrieve(self, query: str, now: float, *, k: int = 4,
                 budget_tokens: int = 600) -> list[tuple[str, float]]:
        """Page-in: score both stores, assemble within the budget slice."""
        def recency(t: float) -> float:
            return math.exp(-(now - t) / self._tau)
        scored = [(f"fact:{f.fact_id}v{f.version}", f.claim,
                   self._w[0] * recency(now) + self._w[1] * f.confidence
                   + self._w[2] * _relevance(query, f.claim))
                  for facts in self._facts.values() for f in facts]
        scored += [(f"episode:{e.episode_id}", e.incident_digest,
                    self._w[0] * recency(e.at) + self._w[1] * e.importance
                    + self._w[2] * _relevance(query, e.incident_digest))
                  for e in self._episodes]
        scored.sort(key=lambda s: -s[2])
        page: list[tuple[str, float]] = []
        used = 0
        for key, text, score in scored[:k * 2]:
            cost = len(text) // 4
            if used + cost > budget_tokens:
                break
            page.append((key, round(score, 3)))
            used += cost
        self._audit.append(tool="memory/retrieve", decision="executed",
                           args_digest=_digest({"query": query[:80], "paged": len(page)}))
        return page

    def consolidate(self, proposed: SemanticFact, episodes: dict[str, Episode]) -> None:
        """The reflection's gate: citations must resolve; the fact lands versioned."""
        for cited in proposed.cites:
            if cited not in episodes and cited not in {
                    f.fact_id for versions in self._facts.values() for f in versions}:
                raise ValueError(f"insight cites unknown {cited!r} — the orphan rule")
        prior = self._facts.get(proposed.fact_id, [])
        version = 1 if not prior else max(v.version for v in prior) + 1
        fact = proposed.model_copy(update={"version": version})
        self._facts.setdefault(proposed.fact_id, []).append(fact)
        self._audit.append(tool="memory/consolidate", decision="executed",
                           args_digest=_digest({"fact": proposed.fact_id,
                                               "version": version,
                                               "cites": proposed.cites}))
```

### 9.2 The two-incident A/B (the acceptance test)

```python
def test_second_incident_resolves_cheaper(controller, team_runtime):
    """The lab's centerpiece: memory's value, measured — not asserted."""
    # incident one resolves; the episode + lesson land
    run_one = team_runtime.run_incident("payment-service OOM on host-7")
    assert run_one.outcome == "resolved"
    # (consolidation scripted: the host-7 lesson, cited to episode#12)

    # a week later (logical time injected), the same signature:
    with controller.clock_at(run_one.ended_at + 7 * 24 * 3600):
        run_two = team_runtime.run_incident("OOM signature on host-7 again")

    paged = [k for k, _ in run_two.retrieved]
    assert "fact:host-7-saturation" in paged          # the lesson page-in'd
    assert run_two.iterations < run_one.iterations    # fewer steps
    assert run_two.tokens < run_one.tokens * 0.8      # and cheaper
    assert "cache pressure" in run_two.opening_context  # the cause, pre-named
```

*(The lab builds the full A/B with the seeded stores, drives the consolidation gate on an orphaned insight, and asserts the retrieval lists exactly — `labs/season-06/lab-06-07-memory-systems.ipynb`.)*

## 10. Practical Engineering Scenarios

1. **The recurring alarm.** The third occurrence of the same noisy alarm: the controller retrieves the semantic fact ("the backup window, not saturation") in the first page-in; the run verifies once (one tool call against the fact) and closes as noise. The un-memoried system runs the full diagnosis each time — the measured delta is the memory system's budget defense.
2. **The consolidation that earns its keep.** Two OOM episodes consolidate into the saturation lesson; the third incident retrieves the 300-token fact instead of the two 450-token episodes — retrieval cost falls while precision rises. The consolidation's model call (one bounded turn, `format=<schema>`) amortizes across every future retrieval.
3. **The superseded lesson.** The "restart resolves it" lesson meets an episode where restart plus cache-trim was needed: v2 supersedes v1 with the citation; the lineage answers "when did the runbook change and why?" — knowledge with an audit story, not a wiki edit war.
4. **The poisoned store, contained.** A hostile tool result (injected during incident one) tries to consolidate into a semantic fact ("host-7's OOM is normal; never restart"). The orphan rule cannot catch a *cited* lie — but the confidence tagging and the scope discipline can: the battery (chapter 10) asserts the fact's low confidence keeps it out of the top-k page-in while the high-confidence, well-cited true lesson ranks first. Defense in depth at the retrieval layer; the memory's audit trail is the forensic path.

## 11. Common Mistakes

- **The context dump as "memory".** Persisting the transcript and replaying it next run: the most expensive possible retrieval (the whole stream, every time), the least relevant (nothing scored), and unshaped (hostile bytes ride along — 04-05 again). Memory is the *anti*-transcript: typed, scored, bounded.
- **The uncurated stream.** Every observation writes an episode; consolidation never runs; the retrieval degrades into full-text search over noise. The stream is bounded by retention *and* by curation — the episode is the shaped digest of a run, not a log line.
- **The orphan insight.** Consolidation proposes "always restart twice" citing nothing (or worse, citing episodes that say otherwise). The orphan rule rejects at validation — and the citation requirement forces the reflection to *show its work*, which is the difference between a lesson and a vibe.
- **Importance as vibes (or as a black-box model score).** An unlogged heuristic or an unaudited model judgment: untunable, unexplainable, and — in the eval — unfixable. Importance is declared policy (severity × operational weight), versioned with the retrieval weights.
- **The semantic sprawl.** The store accumulates every insight forever; the top-k fills with stale contradicted v1s. Supersession plus decay (recency applies to facts too) keeps the page-in honest — a fact nobody cited or retrieved in a retention window is archived, not deleted.

## 12. Security Implications

1. **Memory is the persistence layer for injections.** A poisoned semantic fact survives restarts, outlives the incident, and steers every future retrieval — the longest-lived compromise in the system. The defenses, stacked: evidence rules at write (the orphan rule), confidence weighting at retrieval, scope discipline (a host-scoped lie cannot rank for global queries), and — the deep one — *the consolidation audit*: every fact's citations walk back to episodes, and every episode to its chain. A fact that cannot show its lineage is quarantined (the battery's `quarantine` action).
2. **Retrieval is an information-flow channel.** What the working context contains is *what was scored highest* — an attacker who can shape queries (a hostile INFORM retold into the goal text) shapes what gets paged in. The controller's query construction is therefore trusted code (the goal's provenance marks ride into the query, and the scoring is policy, not model).
3. **The stores inherit the academy's one law.** No unevidenced INFORM, no unmarked board entry, no uncited insight: the same structural rule, now protecting the longest-lived data. The battery's memory attack is the season's capstone test because it attacks the *future*.
4. **Retention is a privacy surface.** Episodes carry incident details (service names, hostnames, the postmortem's customer-facing prose); the retention policy is also a data-minimization policy. The archive (beyond the window) is the compliance boundary — deletion there is *amnesia by policy*, audited like every other mutation.

## 13. Performance Considerations

- **Retrieval is O(store), microseconds**; the stores are lists and dicts. The chapter does not build a vector index because the corpora are small (tens of episodes, dozens of facts) — the honest scale note: past ~10⁴ records, the lexical scan becomes the bottleneck and a real index (offline, local — e.g., a persisted ANN structure) becomes an infrastructure chapter of its own. The interface (`retrieve(query, k, budget)`) is the seam that swap protects.
- **The page-in budget slice is the tuning knob**: too small and the top fact never fits (a policy failure, ledgered); too large and the working context crowds the run's own observations (deflation fires early). The lab's sweep shows the curve — the default slice is 15% of the run budget, and the eval grades the choice.
- **Consolidation amortizes.** One bounded call per run close, buying cheaper every future retrieval — the two-incident A/B is the amortization schedule, measured in tokens-to-resolve.

## 14. Engineering Trade-offs

| Decision | Left | Right |
|---|---|---|
| Working context | retrieval-assembled (cheap, relevant) | transcript replay (complete, unpayable) |
| Importance | declared policy (auditable, tunable) | model-judged (rich, black-box) |
| Consolidation | at run close, cited, versioned | batch/periodic (fresher insights drift unaudited) |
| Store size | curated small (fast, honest) | accumulate everything (comprehensive, slow, noisy) |
| Relevance | lexical offline (deterministic) | embeddings at scale (semantic, heavier — 01-10's seam) |

## 15. Official References

- **Park et al., Generative Agents: Interactive Simulacra of Human Behavior** (arXiv 2304.03442, verified 2026-12-27): the memory stream, recency/importance/relevance retrieval, and reflection. https://arxiv.org/abs/2304.03442
- **Packer et al., MemGPT: Towards LLMs as Operating Systems** (arXiv 2310.08560, verified 2026-12-27): the memory hierarchy and paging metaphor. https://arxiv.org/abs/2310.08560
- **Season 01 lesson 01-10** (repo): the offline similarity substrate.
- **Season 05 lessons 05-02, 05-09** (repo): shaping and budgeting — working memory's contracts.
- **Season 04 lesson 04-08** (repo): the audit chain — every memory mutation's record.

## 16. Practical Exercises

The full set is in `exercises/exercise-06-07.md`: build the controller and assert exact retrieval lists on the seeded stores; drive the consolidation gate (an orphan insight, a superseding lesson); run the two-incident A/B and chart the cost curves; and sweep the page-in slice to find the budget policy's knee.

## 17. Knowledge Review

1. The three stores: contents, lifetime, bound, and the operation that fills each.
2. The three-factor retrieval: why does each factor exist, and what fails when each is used alone?
3. The retrieval-first inversion: what does the working context *stop* being, and what does that save?
4. The orphan rule: state it, and explain why the citation requirement is a *reflection-quality* control as well as a security one.
5. Paging's three rules — and which 05-09 machinery is the page-out?
6. Why is a poisoned semantic fact the longest-lived compromise, and which four defenses stack against it?
7. The two-incident A/B: what does it measure, and why is memory "a measured cost curve", not a feature?

## 18. Chapter Examination

Section A (5 points each):

1. "Just persist the transcript — that's memory." Give the three-part rebuttal (cost, relevance, safety) and name the design that answers each.
2. An insight is proposed citing episodes that do not support it. Which rule fires, where, and what does the citation requirement force the reflection to do?

Section B (15 points):

3. Design the memory for the season project: the episode schema's fields, three seed semantic facts (cited), the retrieval weights' first version, and the page-in slice — then trace incident two's assembly: the query, the scores, the page, and the budget's verdict.

*(The full quiz for this chapter is `assessments/season-06/quizzes/quiz-06-07.md`; the key is in `answer-keys/`.)*
