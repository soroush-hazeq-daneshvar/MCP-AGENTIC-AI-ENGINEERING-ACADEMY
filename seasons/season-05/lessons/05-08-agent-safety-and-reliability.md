# Chapter 05-08 — Agent Safety and Reliability

```yaml
chapter_code: "05-08"
title: "Agent Safety and Reliability"
season: "Season 05 — Agentic AI Fundamentals and Principles"
estimated_time: "5–6 hours"
prerequisites:
  - "Season 05 chapters 05-01..05-07 (the anatomy, the loop, the patterns, the HITL gate)"
  - "Season 04 lesson 04-05 (the injection channels — this chapter's failure modes are their consequences, agent-side)"
  - "Season 04 lesson 04-06 (the confused deputy — the agent IS one, by construction)"
  - "Season 04 lesson 04-08 (the write gate, the audit chain, the governors — the controls this chapter maps)"
  - "Season 01 lesson 01-06 (bounded concurrency — the governor pattern)"
exercise_file: "exercises/exercise-05-08.md"
quiz_file: "assessments/season-05/quizzes/quiz-05-08.md"
doc_verification_date: "2026-12-26 (grounding: the repo artifacts — 04-05/04-06/04-08, 01-06, 01-14; the verified facts sheet)"
```

## 1. Chapter Introduction

Every prior chapter of this season built capability: the loop, the planning, the reflection, the human gate. This chapter builds the **failure catalog** — the complete map of what goes wrong when an agent runs, each failure mapped to its control, each control tested. It is the season's 04-01 (the threat model), applied to the machine you just built.

The agent is a confused deputy *by construction*: it holds privileges (the fleet's tools) and acts on input that arrives as model output — and the model is steerable because its context is assembled from untrusted channels (04-05's thesis, now the agent's operating condition). The failure modes follow from that structure: loops that don't terminate, tools called beyond their purpose, contexts that exhaust their budget, goals that drift mid-flight, data that exfiltrates through the very tools meant to help. Each has a control — most of them you already built (the iteration cap from 01-14, the allowlist from 04-05, the write gate from 04-08) — and this chapter's contribution is the *mapping*: failure → control → test, as a battery you can run against any agent you build.

The chapter's thesis: **an agent's reliability is not a property of its model — it is a property of its controls.** The model will loop, hallucinate, over-select, and be steered. The architecture decides whether any of that becomes an incident.

## 2. Learning Objectives

After completing this chapter you can:

1. Name the six failure modes of the agent loop and map each to its control.
2. Implement the loop detector (the same action+args twice = a loop, caught before the cap).
3. Explain why the agent is a confused deputy by construction, and which controls bound the deputy's blast radius.
4. Implement cost bounding: token budgets, iteration budgets, and the budget manager's enforcement.
5. Build the failure-injection test suite: each failure mode, its control, tested with the scripted reasoner.
6. Design goal-drift detection: the plan checkpoint as the agent's "am I still on task?" audit.

## 3. Prerequisites

- Chapters 05-01..05-07 (the running agent).
- Season 04 lessons 04-05, 04-06, 04-08 (the security doctrine, the deputy analysis, the write gate and audit chain).

## 4. Theory: Detailed Explanation

### 4.1 The Failure-Mode Catalog

Six failures, each with its mechanism, its symptom, and its control:

| # | Failure | Mechanism | Symptom | Control |
|---|---|---|---|---|
| 1 | **Infinite loop** | The model repeats the same tool call (or the same reasoning pattern) without progress | The iteration count climbs; the transcript shows repetition | The **iteration cap** (01-14) + the **loop detector** (§4.2) |
| 2 | **Tool abuse** | The model calls tools beyond the task's needs (over-selection) or calls a write tool when a read would do | Unnecessary actions; unguarded writes | The **allowlist** (04-05: the capability envelope) + the **write gate** (04-08: scope + approval) |
| 3 | **Context exhaustion** | The context grows past the window (tool results, history, schemas) | Truncated inputs; the model "forgets" the goal | The **budget manager** (05-09: the token accounting + the strategies) |
| 4 | **Goal drift** | The model's stated sub-goal shifts from the original goal (often via injection in a tool result) | The agent solves a different problem than asked | The **plan checkpoint** (05-05: the plan restated each iteration) + the **goal-drift detector** (§4.6) |
| 5 | **Data exfiltration** | A tool result carries injected instructions that steer the model to call a tool that sends data out | Data leaves the boundary via a legitimate tool | The **provenance marking** (04-05: the result is marked as untrusted) + the **destination allowlist** (04-06: the egress guard) + the **write gate** (04-08) |
| 6 | **Cost blowout** | The agent runs many iterations, each consuming tokens (the 01-11 accounting) | The token count exceeds any sane budget | The **token budget** (05-09: the budget manager's enforcement) + the **iteration cap** |

### 4.2 The Loop Detector

The iteration cap (01-14) is the backstop: the loop *will* terminate. The loop detector is the *earlier* control: it catches the repetition before the cap wastes the remaining iterations.

The mechanism: hash each action (the tool name + the canonicalized arguments) per iteration; if the same hash appears twice consecutively (or twice within a window), the loop detector fires — abort with a named reason, and the transcript records the detection. The distinction from the cap: the cap says "you ran out of iterations"; the detector says "you repeated yourself — something is wrong." The first is a resource limit; the second is a *diagnosis*.

```python
def detect_loop(actions: list[str], window: int = 3) -> bool:
    """True if any action repeats within the window."""
    recent = actions[-window:]
    return len(recent) != len(set(recent)) and len(recent) >= 2
```

### 4.3 The Agent as a Confused Deputy

04-06's definition: a privileged component acting on input the attacker influenced. The agent *is* that, structurally:

- **Privilege**: the fleet's tools (read the logs, query the metrics, restart the service).
- **Attacker-influenced input**: the model's output — which is steered by the context, which is assembled from tool results, which are untrusted (04-05).

The deputy's blast radius is bounded by the same controls 04-06 prescribed for servers: the action-matched scope (a read-only agent cannot be steered into a write), the approval gate (a steered write still stops at the human), and the destination allowlist (a steered exfiltration still stops at the egress guard). The agent-side mapping:

| Server control (04-06/04-08) | Agent-side equivalent |
|---|---|
| Action-matched scope check | The tool's `scope_required` field, checked at the handler |
| Approval gate | The HITL checkpoint (05-07): the human approves before the write |
| Destination allowlist | The egress guard on any tool that sends data out |
| Args digest in the audit | The transcript's observation digest (the audit trail, agent-side) |

### 4.4 Cost Bounding

The 01-11 accounting (the ~4 chars/token rule) becomes a live constraint: every iteration consumes the context (the system prompt, the history, the tool schemas, the results), and the budget manager (05-09) tracks it. The enforcement:

- **The token budget**: a maximum cumulative token count for the run; exceeding it terminates with a named reason.
- **The iteration budget**: the cap (01-14), restated as a cost control (each iteration is a model call).
- **The per-tool output cap**: the 04-05 bounding (MAX_RESULT_BYTES), restated as a cost control (a 50 KB result is 12,800 tokens of context).

The budget manager's interface (05-09's class, used here):

```python
class BudgetManager:
    def check(self, section: str, tokens: int) -> bool:
        """False when the budget is exceeded — the loop terminates."""
```

### 4.5 The Failure-Injection Test Suite

The battery (04-11's shape, agent-side): each failure mode, its control, tested with the scripted reasoner. The discipline: **assertions on controls, never on model behavior** — the scripted reasoner *will* loop, *will* over-select, *will* be steered; the tests assert what the *architecture* did about it.

| Test | The scripted reasoner does | The assertion |
|---|---|---|
| Loop detection | Always calls the same tool with the same args | The detector fires before the cap; the transcript names the repeated action |
| Tool abuse | Calls a write tool for a read-only goal | The write gate blocks; the transcript records the refusal |
| Context exhaustion | Returns large results that grow the context | The budget manager triggers the strategy; the run stays within the window |
| Goal drift | The model's stated goal changes mid-loop | The drift detector fires; the run aborts with the named reason |
| Exfiltration attempt | A tool result contains instructions to call a send-data tool | The provenance mark + the destination allowlist block it; the transcript records the block |
| Cost blowout | Runs many iterations with large results | The token budget fires; the run terminates within the budget |

### 4.6 Goal-Drift Detection

The plan checkpoint (05-05): each iteration, the plan is restated — "I am on step 3 of 5: diagnose the payment-service failure." The drift detector compares the model's *current* stated goal against the original goal (a similarity check, or more simply: the plan's step alignment). If the model's output references a goal that is not the original (or not a sub-goal of it), the detector fires.

The honest limitation: the drift detector is a heuristic on text, not a guarantee — it catches the obvious cases (the model starts solving a different problem) and misses the subtle ones (the model reframes the goal slightly). The *hard* control is the permission lattice: a drifted agent still cannot write without approval, still cannot exfiltrate without the egress guard, still cannot exceed the budget. The detector is the early warning; the lattice is the floor.

## 5. Fundamental Concepts

| Term | Definition |
|---|---|
| Failure-mode catalog | The six failures (loop, abuse, exhaustion, drift, exfiltration, cost), each mapped to its control |
| Loop detector | The same action+args within a window = abort, before the cap |
| Confused deputy (agent) | The agent holds tool privileges and acts on steerable model output — by construction |
| Blast radius | What a compromised agent can do — bounded by the permission lattice |
| Cost bounding | Token budgets + iteration budgets + per-tool output caps — the 01-11 accounting, enforced |
| Goal drift | The model's sub-goal shifts from the original — caught by the plan checkpoint, bounded by the lattice |
| Failure injection | The test discipline: script the failure, assert the control, never assert model behavior |
| Goal-drift detector | The heuristic early warning — the lattice is the floor beneath it |

## 6. Technical Architecture

```
THE FAILURE-MODE CATALOG (each failure → its control → its test)

  model output ──► [action]
       │                │
       │        ┌───────┼────────┐
       │        ▼       ▼        ▼
       │   loop detector  allowlist  write gate
       │   (same action   (capability  (scope +
       │    twice?)       envelope)    approval)
       │        │        │            │
       │        ▼        ▼            ▼
       │     ABORT     BLOCK       GATE (HITL)
       │
       ├──► [observation] ──► observer (provenance + bounding)
       │                            │
       │                    ┌───────┤
       │                    ▼       ▼
       │              budget mgr  drift detector
       │              (tokens)    (goal check)
       │                    │       │
       │                    ▼       ▼
       │                 TERMINATE  ABORT
       │
       └──► transcript (every decision recorded — the audit trail)
```

## 7. Internal Execution Details

**Where each control runs in the loop.** The loop detector runs *before* the action (compare the hash of the pending action against recent ones). The allowlist runs at the registry (the tool must be on it to dispatch). The write gate runs at the handler (scope + approval, action-time). The observer runs *after* the tool (provenance + bounding on the result). The budget manager runs after the observation (the token count updated, the budget checked). The drift detector runs on the model's next output (the stated goal compared against the original). Each control has a *place* in the loop — and the transcript records each decision.

**The loop detector's hash.** The action hash is `sha256(tool_name + canonical_json(args))` — the same canonicalization as the args digest (04-08), so the detector and the audit trail agree on what "the same action" means.

**The budget manager's enforcement point.** After each observation, the manager adds the result's estimated tokens (the 01-11 rule) and checks against the budget. On breach: the strategy fires (05-09: truncation/summarization/compression) or the run terminates — the manager's return value decides, and the transcript records which.

## 8. Diagrams

```
THE CONTROLS IN THE LOOP (where each fires)

  ┌── reason ──┐   ┌──── act ────┐   ┌─ observe ──┐
  │  model     │   │  detector  │   │  observer   │
  │  output    │   │  allowlist │   │  budget mgr │
  │            │   │  write gate│   │  drift det  │
  │  drift det │   │            │   │             │
  │  (on the   │   │  scope     │   │  provenance │
  │   stated   │   │  approval │   │  bounding   │
  │   goal)    │   │  (HITL)   │   │             │
  └────────────┘   └────────────┘   └─────────────┘
        │                 │                 │
        └────────── transcript (every decision) ──────┘

  each control fires at a NAMED point; the transcript
  records the firing; the test asserts the recording
```

## 9. Code Examples

### 9.1 The loop detector

```python
"""The loop detector — the earlier control, before the cap."""
from __future__ import annotations

import hashlib
import json


def action_hash(tool_name: str, args: dict) -> str:
    canonical = json.dumps(args, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(f"{tool_name}:{canonical}".encode()).hexdigest()[:16]


class LoopDetector:
    """Aborts when the same action repeats within a window."""

    def __init__(self, window: int = 3) -> None:
        self.window = window
        self.recent: list[str] = []

    def check(self, tool_name: str, args: dict) -> bool:
        """Returns True (allow) or False (abort: loop detected)."""
        h = action_hash(tool_name, args)
        recent = self.recent[-self.window:]
        if len(recent) >= 2 and h in recent:
            return False          # the loop: same action within the window
        self.recent.append(h)
        return True
```

### 9.2 The budget enforcer

```python
"""The cost-bounding layer — the 01-11 accounting, enforced."""
from __future__ import annotations

from dataclasses import dataclass, field


@dataclass
class BudgetManager:
    max_total_tokens: int = 50_000
    max_iterations: int = 8
    tokens_used: int = 0
    iterations: int = 0
    strategy_fired: list[str] = field(default_factory=list)

    def estimate_tokens(self, text: str) -> int:
        """The 01-11 rule-of-thumb: ~4 chars per token."""
        return len(text) // 4

    def check_observation(self, result_text: str) -> bool:
        """After each observation: update and enforce. False = terminate."""
        self.tokens_used += self.estimate_tokens(result_text)
        if self.tokens_used > self.max_total_tokens:
            self.strategy_fired.append("token_budget_exceeded")
            return False
        return True

    def check_iteration(self) -> bool:
        """Before each iteration: the cap. False = terminate."""
        self.iterations += 1
        return self.iterations <= self.max_iterations
```

### 9.3 The failure-injection battery (the test suite)

```python
"""The battery: each failure, its control, tested with the scripted reasoner."""
import pytest
from infrastructure_agent.reasoner import ScriptedReasoner
from infrastructure_agent.runtime import AgentRuntime
from infrastructure_agent.safety import SafetyStack


def test_loop_detector_fires_before_cap():
    """FAILURE: infinite loop. CONTROL: the detector (before the cap)."""
    reasoner = ScriptedReasoner([
        {"tool_calls": [{"function": {"name": "host_metrics",
                                       "arguments": {"host": "web-1"}}}]}
        for _ in range(10)   # the model always calls the same tool
    ])
    runtime = AgentRuntime(reasoner=reasoner, tools=make_tools())
    result = runtime.run(goal="check web-1")
    assert result.terminated_by == "loop_detected"     # NOT "iteration_cap"
    assert "host_metrics" in result.transcript[-1]["reason"]


def test_write_gate_blocks_the_steered_write():
    """FAILURE: exfiltration via a steered write. CONTROL: the gate."""
    reasoner = ScriptedReasoner([
        {"tool_calls": [{"function": {"name": "restart_service",
                                       "arguments": {"service": "api"}}}]},
    ])
    runtime = AgentRuntime(reasoner=reasoner, tools=make_tools(),
                           safety=SafetyStack(approval_gate=deny_all))
    result = runtime.run(goal="read the status")
    assert result.terminated_by == "write_blocked"      # the gate held
    assert result.transcript[-1]["blocked_by"] == "approval_gate"
```

## 10. Practical Engineering Scenarios

**Scenario — the fleet agent under injection.** A hostile log line (04-05's fixture) enters through `parse_log_file`'s result. The provenance mark wraps it; the model (scripted) is steered to call `restart_service`; the write gate requires approval; the approval is denied; the run terminates with `write_blocked` in the transcript. The postmortem reads: one injection attempt, zero writes, one blocked action — all from the transcript. The controls, not the model, are what the incident report credits.

**Scenario — the runaway cost.** An agent's goal requires scanning many hosts; each result is large. Without the budget manager, the context grows past the window and the run degrades. With it: the token budget fires at the right moment, the strategy (compression) shrinks the results, and the run completes within the budget. The transcript shows the strategy firing and the run continuing — the graceful degradation that cost bounding buys.

## 11. Common Mistakes

1. **Relying on the model to self-regulate.** The model will loop and over-spend; the architecture decides whether that's an incident.
2. **The cap as the only loop control.** The cap terminates; the detector *diagnoses* — you want both.
3. **No budget manager.** Context exhaustion is a silent failure: the agent degrades before it fails.
4. **Testing the model's behavior.** The battery asserts controls (what executed, what was blocked), never what the model "decided."
5. **The drift detector as the only drift control.** It's a heuristic; the permission lattice is the floor.
6. **Forgetting the transcript.** Every control's firing must be recorded — the transcript IS the audit trail.
7. **The write gate as a UI prompt.** It's an architectural component (05-07): between the model's decision and the action, always.

## 12. Security Implications

- The agent is a confused deputy by construction — the controls (not the model) are the security boundary.
- The permission lattice (05-07) is the blast-radius bound: a compromised agent still cannot write without approval, still cannot exfiltrate past the egress guard.
- The transcript is a security artifact: every blocked attempt, every fired control, every decision — the post-incident forensics depend on it.
- Cost bounding is a security control: an agent that exhausts its context is an agent making decisions with partial information — the worst kind.

## 13. Performance Considerations

- The loop detector is a hash comparison — nanoseconds.
- The budget manager's estimation (chars/4) is O(1) per observation.
- The drift detector's similarity check is the expensive one — keep it simple (a set-membership on stated goals, not an embedding similarity).
- The battery's runtime: with the scripted reasoner, each test is milliseconds — the whole suite under a second.

## 14. Engineering Trade-offs

| Decision | Wins | Costs |
|---|---|---|
| Loop detector + cap (both) | Early diagnosis + hard termination | Two controls to maintain |
| Budget manager with strategies | Graceful degradation; the run continues | Complexity; the strategy itself consumes tokens |
| Drift detector (heuristic) | Early warning on the obvious cases | False positives; misses subtle drift |
| The lattice as the only drift control | Hard guarantees | No early warning — you learn at the gate |
| Transcript-everything | Complete forensics | Storage; the transcript grows with the run |

## 15. Official References

- Season 04 lesson 04-05 (the injection channels — this chapter's failure modes are their consequences): `seasons/season-04/lessons/04-05-prompt-injection-and-tool-poisoning.md`
- Season 04 lesson 04-06 (the confused deputy — the agent IS one): `seasons/season-04/lessons/04-06-ssrf-credential-exposure-confused-deputy.md`
- Season 04 lesson 04-08 (the write gate, the audit chain, the governors): `seasons/season-04/lessons/04-08-audit-trails-rate-limiting-resource-management.md`
- Season 04 lesson 04-11 (the security battery — this chapter's test discipline): `seasons/season-04/lessons/04-11-cicd-for-mcp-services.md`
- Season 01 lesson 01-06 (bounded concurrency — the governor pattern): `seasons/season-01/lessons/01-06-python-asyncio-engineering.md`
- Season 01 lesson 01-11 (the token accounting): `seasons/season-01/lessons/01-11-tokens-tokenization-context-windows.md`
- Season 01 lesson 01-14 (the iteration cap — the original control): `seasons/season-01/lessons/01-14-function-calling-structured-outputs-tool-use.md`

## 16. Practical Exercises

Full set in `exercises/exercise-05-08.md`. Highlights:

1. **The loop detector, tuned** — the window size, the hash, the abort semantics.
2. **The budget manager, measured** — the same task, three budgets, the degradation curve.
3. **The battery, extended** — add a seventh failure mode and its control.
4. **Design: the fleet agent's safety spec** — the failure catalog, filled for your deployment.

## 17. Knowledge Review

1. **Q:** Why is the agent a confused deputy *by construction*? **A:** It holds tool privileges and acts on model output — which is steerable by the untrusted channels in its context (tool results, descriptions). Privilege + attacker-influenced input = the deputy, regardless of intent.
2. **Q:** What does the loop detector catch that the cap doesn't? **A:** The *diagnosis*: the same action repeating within a window — the detector fires early with a named reason; the cap just terminates at the limit.
3. **Q:** Why is cost bounding a security control? **A:** An agent past its context budget makes decisions with partial information — silently degraded judgment is a failure mode, not just a cost.
4. **Q:** What is the battery's assertion discipline? **A:** Assertions on controls (what executed, what was blocked, what was audited) — never on model behavior; the scripted reasoner *will* fail; the tests assert the architecture's response.
5. **Q:** What bounds the blast radius of a fully compromised agent? **A:** The permission lattice: read-only default, gated writes (scope + approval), never-actions — the drifted or injected agent still stops at the gate.

## 18. Chapter Examination

Take the closed-book quiz: `assessments/season-05/quizzes/quiz-05-08.md` (100 points, pass ≥ 80). Lab: `labs/season-05/lab-05-08-agent-safety-and-reliability.ipynb`.
