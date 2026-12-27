# Architecture 04 — The Context Budget

> Season 05 architecture reference · Companion lessons: 05-09 (builds the budget manager) · Season 01 anchors: 01-11 (tokens and context accounting), 01-13 (`num_ctx`, sampling options), [`../../season-01/architecture/04-token-pipeline.md`](../../season-01/architecture/04-token-pipeline.md) (the budget check in the loop)
> Companion lab: `labs/season-05/lab-05-09-context-engineering.ipynb` · Implemented by the season project's budget manager.

---

## 1. The window is the working memory

Everything the agent "knows" about this run is what sits in the context window at the moment of a reasoner call. Not the transcript, not the audit chain, not the plan document on disk — the **window**. Ollama sizes it with the `num_ctx` option (verified in the official API/Modelfile documentation, Season 01 register); on the academy's minimum hardware it is a small, finite, *budgeted* number, and an agent that ignores it does not fail loudly — it silently forgets the beginning of its own conversation, which is worse.

So the season treats the window the way an infrastructure engineer treats any constrained resource: as a **budget with an accounting system**. Before every reasoner call, the runtime asks the budget manager one question — *does this round fit?* — and acts on the answer: fit, reshape, or terminate.

Two numbers from the API make the accounting measurable rather than estimated (verified response stats): `prompt_eval_count` (the tokens the call actually consumed) and `eval_count` / `eval_duration` (the generation and its rate, `eval_count / eval_duration * 1e9` tokens/s). Estimates plan the budget; these numbers audit it.

---

## 2. What fills the window

For an infrastructure agent running plan-execute over a fleet, the window's consumers and their behavior over a run:

| Consumer | Enters how | Grows how | Notes |
|---|---|---|---|
| **System prompt** | once, position 0 | never | includes the operating rules; the one component that must never be evicted |
| **Tool schemas** | every call, via the `tools` array | with the *selected* tool count | schemas consume context even when never called (01-11, 01-14); this is why tool *selection* (05-04) is a budget strategy, not just a relevance strategy |
| **User goal** | once | never | pinned; the run's definition of "done" |
| **Plan / scratchpad** | per plan revision | with re-planning | the plan-and-execute pattern's standing state (05-05); superseded plan versions are eviction candidates |
| **Conversation history** | every turn | linearly | user + assistant turns, including the reasoning traces a ReAct run interleaves |
| **Tool results** | every execution | step-shaped, and *the* dominant consumer | a single log-reading or metrics call can return kilobytes; output caps (Season 01) bound each entry, the budget bounds their sum |
| **Reflection notes** | per reflection cycle | with retries | the verbal self-feedback of 05-06 is itself context spending |

The structural fact: **tool results are both the payload and the pressure.** The agent cannot do its job without reading the fleet's output, and reading the fleet's output is what fills the window. Every strategy below is a way to keep the evidence while spending less window on it.

---

## 3. Transcript vs context

The distinction the whole architecture turns on (introduced with the state machine, architecture/02 §6):

- The **transcript** is the append-only record of the run — every message, transition, consent, budget event, and outcome. It is complete, it is durable, it is the observer's artifact.
- The **context** is the *window assembled for one reasoner call* — a selection from the transcript plus live state (the plan, the selected tool schemas), fitted to the budget.

The transcript may be arbitrarily larger than the context. That is not a bug; it is the design that makes the strategies below *recoverable*: an evicted span is gone from the window but never from the record, so summarization and retention decisions can be revisited, audited, and — in Season 06 — resumed from.

```text
        TRANSCRIPT (append-only, complete)            CONTEXT WINDOW (num_ctx, per call)
 ┌─────────────────────────────────────────┐    ┌─────────────────────────────────────────┐
 │ system prompt (original)                │    │ system prompt                    ◀ pinned│
 │ goal (original)                         │───▶│ goal                             ◀ pinned│
 │ plan v1 … superseded                    │    │ plan (current revision)          ◀ pinned│
 │ plan v2 (current)                       │    │ selected tool schemas            ◀ chosen│
 │ turn 1 … turn 40 (every message)        │    │ recent turns (retained)          ◀ fitted│
 │ tool result 12 (full 4 KB log page)     │    │ tool result 12 (compressed digest)       │
 │ tool result 13 …                        │    │ reflection notes (current cycle)         │
 │ consent events, budget events, …        │    │                              ──────────  │
 │ every event, in order, forever          │    │                      free / reserve headroom
 └─────────────────────────────────────────┘    └─────────────────────────────────────────┘
          the OBSERVER owns this                        the RUNTIME assembles this,
          (architecture/01 §2.4)                        advised by the BUDGET MANAGER
```

---

## 4. The four strategies

Ordered roughly by cost — to compute, to fidelity, and to honesty:

| Strategy | Mechanism | Keeps | Loses | Cost | Use when |
|---|---|---|---|---|---|
| **Truncation** | drop or clip — oldest turns first, per-item caps on tool results | nothing of what is dropped | fidelity of early context; a truncated log page is a *wrong* log page | cheapest; no extra model call | bursts that a cap can absorb; results whose tail is provably noise |
| **Summarization** | replace a span with a model-written summary (a dedicated reasoner call) | the *gist*, in few tokens | specifics; summaries are lossy and — being model output — untrusted input again (04-05) | one extra call per summarization | long stretches of completed, self-contained work |
| **Compression** | replace prose with structured extraction — keep the typed facts, drop the text | the load-bearing fields (severity, host, counts, statuses) | narrative and nuance | cheap; deterministic when the schema exists | tool results that arrived as prose but have a natural schema |
| **Selective retention** | *pin* what must never leave (system prompt, goal, current plan, open questions); *evict* what is superseded (old plan versions, completed sub-steps, results already folded into the plan) | exactly the run's live state | nothing pinned; evicted items remain in the transcript | accounting only — no reshaping calls | always; this is the baseline policy the other three decorate |

Two rules govern the mix:

1. **Pin first, then fit.** Selective retention is not one strategy among four; it is the frame. The budget manager first pins the non-negotiables, then spends what remains on history and results, then — only if the remainder does not fit — reaches for compression, summarization, truncation, in that order of preference.
2. **Strategy outputs are untrusted input.** A summarization is model output and enters the transcript marked as such (provenance marking, 04-05). A summary that drifts from the record is a correctness bug the transcript can catch — one more reason the transcript is the artifact and the window is only a view.

Season 01's tool-budget rule generalizes here: *drop whole tools* when the budget is tight (`season-01/architecture/04-token-pipeline.md`) — in Season 05 that is tool selection (05-04), the executor's `advertise(selection)` rendering only what the runtime chose.

---

## 5. The budget manager's interface

A runtime component with a typed contract — the runtime asks; the manager answers; the manager never calls the model except through the runtime (a summarization is scheduled as a reasoner round, not smuggled in):

```python
class BudgetManager(Protocol):
    """Owns the window policy. Estimates plan it; prompt_eval_count audits it."""

    def account(self, window: Window) -> BudgetReport:
        """Token estimate for the assembled window: per-consumer breakdown,
        headroom against num_ctx, and the floor distance."""

    def fit(self, transcript: Transcript, selection: ToolSelection,
            plan: Plan) -> Window:
        """Assemble the next reasoner window: pin, retain, and — only as
        needed — compress/summarize/truncate. Returns the window plus the
        eviction record (every decision, for the observer to audit)."""

    def observe(self, usage: ActualUsage) -> None:
        """Fold the call's measured stats (prompt_eval_count, eval_count)
        back into the estimator. Estimates converge; the budget is evidence-
        based within a few rounds."""
```

Non-negotiable behaviors:

- **The floor is hard.** If even the pinned set plus a minimal working set exceeds `num_ctx`, the manager does *not* silently squeeze: the run terminates with reason `budget_floor` (architecture/02, termination condition 2). Silent degradation below the floor — the model losing its goal or its plan mid-run without anyone knowing — is the single worst failure mode in context engineering, and the machine is built so it cannot happen quietly.
- **Every eviction is recorded.** The eviction record is an ordinary `RunEvent`: what was dropped, by which strategy, why. Reflection (05-06) can consult it; the audit chain carries it; postmortems can reconstruct what the model could and could not see at any round.
- **Estimates are audited.** `prompt_eval_count` from each real call reconciles the estimate. A budget that is never checked against measurement is a guess with a namespace.

```mermaid
flowchart TB
    T["transcript (complete,<br/>append-only)"] --> FIT
    S["tool selection<br/>(runtime decision)"] --> FIT
    P["plan (current revision)"] --> FIT
    FIT["BUDGET MANAGER — fit()<br/>1. pin: system · goal · plan<br/>2. retain: recent turns · open questions<br/>3. compress → summarize → truncate (as needed)"]
    FIT -->|"window + eviction record"| RT["RUNTIME"]
    FIT -->|"every eviction → RunEvent"| OB["OBSERVER"]
    RT -->|"POST /api/chat (num_ctx)"| RS["REASONER"]
    RS -->|"prompt_eval_count · eval_count"| OBS2["observe() — estimates converge"]
    FIT -->|"floor breached"| TERM(["terminate: budget_floor<br/>— loud, never silent"])
```

---

## 6. Where this is reused later

| Season | Reuse |
|---|---|
| **06 — Advanced Agent Architectures** | advanced context engineering (06-08): hierarchical summaries, retrieval-backed eviction, cross-run memory beside the window |
| **07 — Frameworks** | what each framework's memory/window policy automates — and whether its floor is hard or silent |
| **08 — MCP and Agents** | multi-server tool catalogs multiply the schema cost; selection under budget becomes the discovery problem |
| **09 — Multi-Agent Systems** | per-agent budgets and the handoff summary as a boundary artifact |
| **10 — Production** | token accounting becomes cost management; eviction metrics become dashboards |

---

*Companion lessons: `lessons/05-09-context-engineering-fundamentals.md` (build it), `lessons/05-04-tool-selection-and-task-decomposition.md` (selection as strategy). Sources: [`../references/official-sources.md`](../references/official-sources.md) — the Ollama options and stats (`num_ctx`, `num_predict`, `prompt_eval_count`, `eval_count`, `eval_duration`), Season 01's token accounting (01-11, 01-13) and token-pipeline architecture.*
