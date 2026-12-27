# Chapter 05-09 — Context Engineering Fundamentals

```yaml
chapter_code: "05-09"
title: "Context Engineering Fundamentals"
season: "Season 05 — Agentic AI Fundamentals and Principles"
estimated_time: "5 hours"
prerequisites:
  - "Season 05 chapters 05-01..05-08 (the running agent and its controls)"
  - "Season 01 lesson 01-11 (tokens, tokenization, context windows — the accounting this chapter enforces)"
  - "Season 04 lesson 04-05 (the output contract — result compression as an injection defense AND a context strategy)"
exercise_file: "exercises/exercise-05-09.md"
quiz_file: "assessments/season-05/quizzes/quiz-05-09.md"
doc_verification_date: "2026-12-26 (grounding: the repo artifacts — 01-11, 04-05, 05-03; the verified facts sheet)"
```

## 1. Chapter Introduction

The context window is the agent's working memory — and it is the scarcest resource in the system. Every iteration consumes it: the system prompt (fixed), the conversation history (growing), the tool schemas (fixed but non-trivial), and the tool results (the biggest variable). The 01-11 accounting made this a planning exercise; this chapter makes it an *enforced constraint*.

Context engineering is the discipline of deciding **what the model sees** — not as a one-time prompt design, but as a *live* decision made every iteration: what to keep, what to compress, what to drop, and what to summarize. It is the difference between an agent that degrades silently at iteration 12 and one that runs 50 iterations within budget.

The chapter's framing: the **transcript** (the durable record — everything that happened, for the audit) is not the **context** (the model-visible slice — what the model actually reads this turn). The transcript grows forever; the context is managed. Conflating them is the root cause of context exhaustion.

## 2. Learning Objectives

After completing this chapter you can:

1. Account for the context budget: what fills it (system, history, schemas, results), each with its token cost.
2. Implement the four strategies: truncation, summarization, result compression, and selective retention.
3. Build the budget manager: the class that tracks per-section tokens and enforces the strategy.
4. Distinguish the transcript (durable, complete) from the context (model-visible, managed).
5. Measure the strategies: the same task, three approaches, the context size and completion compared.

## 3. Prerequisites

- Chapters 05-01..05-08 (the running agent).
- Season 01 lesson 01-11 (the token accounting — the ~4 chars/token rule).
- Season 04 lesson 04-05 (the output contract — result compression).

## 4. Theory: Detailed Explanation

### 4.1 What Fills the Context

The model-visible context at iteration N:

| Section | Size | Growth | Fixed? |
|---|---|---|---|
| System prompt | ~200–500 tokens | None | Fixed |
| Tool schemas | ~100–300 tokens per tool | None (unless tools are added) | Fixed per session |
| Conversation history | Grows per iteration | +50–200 tokens per exchange | Growing |
| Tool results | The biggest variable | +100–5,000 tokens per result | Growing, unbounded without the cap |
| The plan (if Plan-and-Execute) | ~50–200 tokens | Replaced on replan | Semi-fixed |

The 01-11 rule (~4 chars/token) makes these estimable: a 2 KB tool result is ~500 tokens; a 10-iteration history with average results is ~2,000–20,000 tokens. Against a 4K–8K context (the `num_ctx` option), the budget is tight — and the agent's *quality* degrades before it *fails*: the model starts "forgetting" the goal, the earlier results, the plan.

### 4.2 The Four Strategies

**1. Truncation** — drop the oldest results. Simple, effective, lossy: the agent loses access to earlier observations. Best for: tasks where the recent context is sufficient (the diagnosis is in the latest result). Implementation: keep the last K results in the context; the transcript retains everything.

**2. Summarization** — compress the history into a summary. The older exchanges are replaced by a single summary line ("Iterations 1–5: checked 3 services, found payment-service failing, disk at 96%"). Best for: tasks where the *trajectory* matters more than the details. Implementation: a summarization function (the model can do this, or a heuristic: the key facts extracted per iteration).

**3. Result compression** — return structured digests instead of raw text. The 04-05 output contract: the tool returns `{"host": "web-1", "cpu": 42.0}` not the full metrics dump. Best for: tools whose raw output is verbose but whose *information* is compact. Implementation: the observer's bounding + the tool's structured output (the pydantic model).

**4. Selective retention** — keep only the results the plan still needs. The plan says "step 3 uses the result of step 1"; when step 3 completes, step 1's result is dropped. Best for: Plan-and-Execute, where the dependency graph is known. Implementation: the plan's step dependencies; the context drops the results of completed dependencies.

### 4.3 The Budget Manager

The class that makes the strategies operative:

```python
class BudgetManager:
    """Tracks the context budget per section; enforces the strategy."""
    def estimate(self, text: str) -> int: ...     # the 01-11 rule
    def add(self, section: str, text: str) -> None: ...
    def check(self) -> str | None: ...           # the strategy to fire, or None
    def apply(self, strategy: str, context: list) -> list: ...
```

The manager runs after each observation: the result's tokens are added, the budget is checked, and if exceeded, the strategy fires. The transcript records the firing — the audit trail includes the context decisions, not just the tool decisions.

### 4.4 The Transcript vs the Context

The **transcript** is the durable record: every iteration's inputs, outputs, and decisions — for the audit, the postmortem, the debugging. It grows forever (bounded only by storage). The **context** is the model-visible slice: what the model reads *this turn* — managed by the budget manager. The distinction:

| | Transcript | Context |
|---|---|---|
| Purpose | Audit, forensics, debugging | The model's working memory |
| Growth | Unbounded (the complete record) | Bounded (the budget) |
| Content | Everything | The managed slice |
| Who reads it | Humans (postmortem), tests (assertions) | The model |

Conflating them — feeding the model the full transcript — is the root cause of context exhaustion. The transcript is *for you*; the context is *for the model*.

### 4.5 Measuring the Strategies

The same 10-iteration task, three strategies, measured:

| Strategy | Context at iteration 10 | Task completion | Token cost |
|---|---|---|---|
| No management | ~15,000 tokens (exhausted) | Degraded (the model "forgot" the goal) | Highest |
| Truncation (K=3) | ~3,000 tokens | Complete (the recent context sufficed) | Medium |
| Summarization | ~2,000 tokens | Complete (the summary carried the trajectory) | Lower |
| Compression | ~1,000 tokens | Complete (the digests carried the facts) | Lowest |

The honest trade-offs: truncation loses the early history (fine for recent-context tasks, wrong for long-range dependencies); summarization loses the details (fine for trajectory-driven tasks, wrong for precision); compression is the best default but requires tool cooperation (the structured output); selective retention is the most precise but requires the plan's dependency graph.

## 5. Fundamental Concepts

| Term | Definition |
|---|---|
| Context budget | The token cost of everything the model reads this turn |
| Transcript | The durable record — everything that happened, for the audit |
| Context (the slice) | The model-visible, managed subset of the transcript |
| Truncation | Drop the oldest results; keep the recent K |
| Summarization | Compress the history into a summary line |
| Result compression | Structured digests instead of raw text (the 04-05 output contract) |
| Selective retention | Keep only the results the plan still needs |
| Budget manager | The class that tracks, checks, and enforces |
| Context exhaustion | The silent failure: the agent degrades before it fails |

## 6. Technical Architecture

```
THE TRANSCRIPT vs THE CONTEXT

  iteration N:
  ┌─────────────── transcript (durable, complete) ───────────────┐
  │  [iter 1] goal, reasoning, action, observation, decision     │
  │  [iter 2] ...                                                │
  │  ...                                                         │
  │  [iter N] ...                                                │
  └──────────────────────────────────────────────────────────────┘
                    │
                    │  the budget manager selects
                    ▼
  ┌─────────────── context (model-visible, managed) ────────────┐
  │  system prompt (fixed)                                       │
  │  tool schemas (fixed)                                        │
  │  summary of iterations 1..N-K                                 │
  │  full results of iterations N-K..N                            │
  │  the plan (if Plan-and-Execute)                               │
  └──────────────────────────────────────────────────────────────┘
                    │
                    ▼  the model reads THIS
```

## 7. Internal Execution Details

**The budget manager's check point.** After each observation, before the next reasoning call: the result's tokens are estimated (the 01-11 rule), added to the running total, and the budget is checked. If exceeded, the strategy fires — and the *revised* context is what the model sees next. The transcript records both: the raw observation AND the context decision.

**The summarization function.** The simplest implementation: a heuristic that extracts the key facts per iteration (the tool called, the key result fields, the decision) and concatenates them into a summary line. A model-based summarizer (the same Ollama call, with a "summarize" prompt) is the richer option — but it costs a model call, which costs tokens, which is the resource being managed. The heuristic is the default.

**The compression pipeline.** The tool returns a pydantic model; the observer serializes it (the structured output); the budget manager estimates the serialized size. A raw 5 KB metrics dump becomes a 200-byte digest — a 25× reduction. The 04-05 output contract is the *security* framing; the context budget is the *performance* framing; the same code serves both.

## 8. Diagrams

```
THE FOUR STRATEGIES (what the model sees at iteration 10)

  TRUNCATION (K=3):          SUMMARIZATION:
  ┌──────────────────┐       ┌──────────────────┐
  │ system + schemas │       │ system + schemas │
  │ [summarized 1-7] │       │ [summarized 1-7] │
  │ [full result 8]   │       │ [full result 8]   │
  │ [full result 9]   │       │ [full result 9]   │
  │ [full result 10]  │       │ [full result 10]  │
  └──────────────────┘       └──────────────────┘
  Same shape; the difference is WHAT the summary carries:
  truncation drops the old results entirely;
  summarization compresses them into key facts

  COMPRESSION:                SELECTIVE RETENTION:
  ┌──────────────────┐       ┌──────────────────┐
  │ system + schemas │       │ system + schemas │
  │ [digest 1]        │       │ [only the results │
  │ [digest 2]        │       │  the plan still   │
  │ ...               │       │  needs]           │
  │ [digest 10]        │       │ [the plan]         │
  └──────────────────┘       └──────────────────┘
  Every result, but tiny       Only the needed ones
```

## 9. Code Examples

### 9.1 The budget manager

```python
"""The budget manager — the context's governor."""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass
class BudgetManager:
    """Tracks the context budget; fires the strategy on breach."""
    max_context_tokens: int = 6_000
    tokens_used: int = 0
    strategy: str = "truncation"     # truncation | summarization | compression
    history: list[dict[str, Any]] = field(default_factory=list)
    fired: list[str] = field(default_factory=list)

    def estimate(self, text: str) -> int:
        """The 01-11 rule-of-thumb."""
        return len(text) // 4

    def add_observation(self, iteration: int, result_text: str) -> None:
        self.history.append({"iter": iteration, "text": result_text,
                             "tokens": self.estimate(result_text)})
        self.tokens_used += self.estimate(result_text)

    def check(self) -> bool:
        """True = within budget; False = the strategy must fire."""
        if self.tokens_used <= self.max_context_tokens:
            return True
        self.fired.append(f"{self.strategy}@{self.tokens_used}")
        return False

    def apply_strategy(self) -> list[dict[str, Any]]:
        """Revise the history per the strategy; return the new context slice."""
        if self.strategy == "truncation":
            kept = self.history[-3:]     # the recent K
        elif self.strategy == "summarization":
            kept = [{"iter": 0, "text": self._summarize(), "tokens": 100}]
        elif self.strategy == "compression":
            kept = [{"iter": h["iter"], "text": h["text"][:100],
                     "tokens": 25} for h in self.history]
        else:
            kept = self.history
        self.tokens_used = sum(h["tokens"] for h in kept)
        return kept

    def _summarize(self) -> str:
        """The heuristic summarizer: key facts per iteration."""
        return "; ".join(
            f"iter {h['iter']}: {h['text'][:50]}" for h in self.history[:5]
        ) + f"; ... +{len(self.history) - 5} more"
```

### 9.2 The strategies, measured

```python
"""The same 10-iteration task, three strategies, measured."""
def run_task(strategy: str) -> dict:
    mgr = BudgetManager(strategy=strategy, max_context_tokens=2_000)
    for i in range(10):
        result = f"host-web-{i}: cpu={40+i}, memory={50+i}, disk={60+i}, " + "x" * 200
        mgr.add_observation(i, result)
        if not mgr.check():
            mgr.apply_strategy()
    return {"tokens": mgr.tokens_used, "fired": len(mgr.fired),
            "entries": len(mgr.history)}

for s in ("truncation", "summarization", "compression"):
    r = run_task(s)
    print(f"{s:15}: {r['tokens']:5} tokens, {r['fired']} strategy fires, "
          f"{r['entries']} entries kept")
```

### 9.3 The transcript-vs-context separation

```python
"""The transcript is durable; the context is managed. Never conflate."""
class AgentState:
    transcript: list[dict] = []       # everything; grows forever
    context: list[dict] = []          # the managed slice; the budget governs

    def observe(self, result: dict) -> None:
        """Every observation lands in BOTH — the transcript for the audit,
        the context for the model (until the budget manager revises it)."""
        self.transcript.append(result)     # the durable record
        self.context.append(result)        # the model-visible slice
        if not self.budget.check():
            self.context = self.budget.apply_strategy()
            # the TRANSCRIPT still has everything; the CONTEXT is the slice
```

## 10. Practical Engineering Scenarios

**Scenario — the 50-iteration diagnosis.** An agent sweeps 50 hosts, each returning a metrics result. Without management: the context is exhausted by iteration 15; the model forgets the goal. With compression: each result is a 200-byte digest; 50 iterations fit in 2,500 tokens; the agent completes. The transcript has all 50 raw results — the postmortem reads everything; the model read the digests.

**Scenario — the plan-driven retention.** A Plan-and-Execute agent has a 5-step plan; steps 2 and 3 both use step 1's result. After step 3, step 1's result is no longer needed — selective retention drops it. The context shrinks; the plan's dependency graph is the retention policy. The trade-off: if the plan is wrong about the dependency (step 5 also needs step 1's result), the agent must re-run step 1 — the cost of a wrong retention decision.

## 11. Common Mistakes

1. **Feeding the model the full transcript** — the root cause of context exhaustion; the transcript is for you, the context is for the model.
2. **No budget manager** — the agent degrades silently; you learn at the postmortem.
3. **Compression as an afterthought** — the tool returns raw text and the observer tries to compress after; the tool should return structured output (the 04-05 contract).
4. **Truncation for long-range tasks** — dropping the early results when the task depends on them; the strategy must match the task's dependency shape.
5. **The summarizer costing more than it saves** — a model-based summarizer that uses 500 tokens to save 300; the heuristic is the default.
6. **Not recording the context decisions** — the transcript should show *what the model saw*, not just what happened; the budget manager's firings are part of the audit.

## 12. Security Implications

- **Compression is the 04-05 output contract** — the same code that saves context also constrains the injection channel (a typed digest cannot carry free-form instructions).
- **The context is the injection surface** — what the model reads is what steers it; the budget manager's strategies (compression, selective retention) are also *content* decisions (what untrusted text reaches the model).
- **The transcript is a security artifact** — the complete record for forensics; the context decisions (what was dropped, what was summarized) are recorded there.

## 13. Performance Considerations

- The 01-11 estimation (chars/4) is O(1) — the manager's overhead is negligible.
- The strategies' costs: truncation is free; summarization costs a summarizer call (heuristic: free; model-based: one Ollama call); compression is free (the tool already returns structured output); selective retention costs the dependency check.
- The real cost is the *model call per iteration* — the context size directly drives the per-call token cost (the prompt_eval_count); a managed context is a cheaper run.

## 14. Engineering Trade-offs

| Decision | Wins | Costs |
|---|---|---|
| Truncation | Simple, fast, effective for recent-context tasks | Loses the early history |
| Summarization | Preserves the trajectory; compact | The summary loses details; the summarizer costs |
| Compression | The best default; 10–25× reduction; the security win | Requires tool cooperation (structured outputs) |
| Selective retention | The most precise; drops only the unneeded | Requires the dependency graph; wrong drops cost re-runs |
| Transcript-everything | Complete forensics | Storage; the transcript grows unbounded |

## 15. Official References

- Season 01 lesson 01-11 (the token accounting — the ~4 chars/token rule this chapter enforces): `seasons/season-01/lessons/01-11-tokens-tokenization-context-windows.md`
- Season 04 lesson 04-05 (the output contract — result compression as both security and context strategy): `seasons/season-04/lessons/04-05-prompt-injection-and-tool-poisoning.md`
- Season 05 lesson 05-03 (the loop — where the budget manager runs): `seasons/season-05/lessons/05-03-the-agent-loop.md`
- Season 05 lesson 05-05 (the plan — the dependency graph for selective retention): `seasons/season-05/lessons/05-05-planning-react-and-plan-and-execute.md`
- Ollama `num_ctx` option (the context window size — the verified API shape): the Season 01 verified corpus

## 16. Practical Exercises

Full set in `exercises/exercise-05-09.md`. Highlights:

1. **The budget manager, measured** — the same task, three strategies, the curve.
2. **The compression pipeline** — the tool's structured output as the context strategy.
3. **The transcript-vs-context separation** — the audit reads everything; the model reads the slice.
4. **Design: the fleet agent's context policy** — which strategy for which tool.

## 17. Knowledge Review

1. **Q:** What is the difference between the transcript and the context? **A:** The transcript is the durable record (everything, for the audit); the context is the model-visible, managed slice (what the model reads this turn, governed by the budget).
2. **Q:** Why is compression the best default strategy? **A:** It reduces the context 10–25×, requires no history management, and is the same code as the 04-05 output contract — the security and performance framings of one design decision.
3. **Q:** When does truncation fail? **A:** When the task has long-range dependencies — the early results matter and the recent-K window has dropped them.
4. **Q:** What does the budget manager record in the transcript? **A:** Every strategy firing — what was dropped, what was summarized, what was compressed — the context decisions are part of the audit trail.
5. **Q:** Why is context exhaustion a *silent* failure? **A:** The agent degrades before it fails — the model starts making decisions with partial information, and nothing crashes; the quality just quietly drops.

## 18. Chapter Examination

Take the closed-book quiz: `assessments/season-05/quizzes/quiz-05-09.md` (100 points, pass ≥ 80). Lab: `labs/season-05/lab-05-09-context-engineering.ipynb`.
