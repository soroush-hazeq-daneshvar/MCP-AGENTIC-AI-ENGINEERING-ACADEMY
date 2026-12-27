# Answer Key — Quiz 05-09

**Chapter:** 05-09 Context Engineering Fundamentals · **Total:** 100 points · **Pass:** ≥ 80
**Lesson:** `seasons/season-05/lessons/05-09-context-engineering-fundamentals.md`

---

## Section A — Multiple Choice (5 points each)

### Q1 — Correct: C

**Why:** The request is rebuilt from scratch every time: `/api/chat` carries the system prompt, the full message history (assistant turns with their `tool_calls`, every tool result), and the whole `tools` array — serialized into the prompt through the chat template (01-14 §7). Nothing is cached per-session; the per-request cost grows with the loop, which is the whole reason a budget manager exists. **Trap:** A undercounts the consumers and the system prompt is often the largest fixed block; B and D invent a server-side caching/reference model the Ollama API does not have — every request is stateless and self-contained. **Lesson:** `seasons/season-05/lessons/05-09-context-engineering-fundamentals.md` §What Fills the Window.

### Q2 — Correct: B

**Why:** The transcript is the harness's durable, append-only record — every message as it actually happened, the ground truth for audits, debugging, and evaluation. The context is the per-request *view* assembled from it under the budget: what the model sees this turn. All four strategies operate on the view. **Trap:** A erases the distinction and thereby licenses the Q10 bug; C swaps the locations; D misdefines the view by exclusion rather than by policy — tool results stay in the record and often in the view, compressed. **Lesson:** `seasons/season-05/lessons/05-09-context-engineering-fundamentals.md` §Transcript vs Context.

### Q3 — Correct: C

**Why:** Truncation is blind to *usefulness*: the oldest turns may contain the load-bearing facts (the observation that justified the plan, the error now being fixed), and dropping them silently rewrites the model's picture of the case — it will re-derive, re-ask, or confidently proceed without the evidence. That is why the lesson never ships truncation alone. **Trap:** A assumes answered means no longer needed — false for multi-step diagnoses; B ignores the cost of the *re-work* truncation triggers; D invents a template rule (the real constraints are pairing: assistant `tool_calls` with their tool results). **Lesson:** `seasons/season-05/lessons/05-09-context-engineering-fundamentals.md` §Truncation.

### Q4 — Correct: C

**Why:** Result compression operates where the bulk is — tool outputs — and keeps the *shape*: a structured digest (counts, bounds, classes, a bounded excerpt) whose fields the tool's schema fixes, with the full text preserved in the transcript store for the human and the audit. The first line of defense is upstream: bounded outputs (`max_lines` with a pydantic `le`, stated in the schema) stop the flood before it exists — 01-14's discipline. **Trap:** A pays 6,000 tokens per request for hypothetical need — the loop re-prefills them every round; B destroys the record (the Q10 bug class); D asks the model to hold information it has no channel to hold. **Lesson:** `seasons/season-05/lessons/05-09-context-engineering-fundamentals.md` §Result Compression.

### Q5 — Correct: B

**Why:** Selective retention is *plan-driven*: the criterion is what the remaining plan needs — the goal and plan, recent observations, open errors — not age, role, or size. It is the only strategy whose retention decision is made against the task's future rather than its past. **Trap:** A is recency-heuristics (the truncation trap dressed up); C and D optimize proxies that correlate poorly with usefulness. **Lesson:** `seasons/season-05/lessons/05-09-context-engineering-fundamentals.md` §Selective Retention.

### Q6 — Correct: B

**Why:** The manager works in measured tokens, not descriptions: capacity is `num_ctx` (the configured window) minus headroom reserved for the *output* (`num_predict` — the response needs room to be generated); usage is checked against the API's own reports — `prompt_eval_count` (the last request's actual prefill) and `eval_count` (its output) — accumulated per run and re-checked before each request. **Trap:** A is the specification-vs-reality error (models truncate at the real limit, not the card's); C is a hopeless unit; D is wall-clock, the 05-08 cost trap in miniature. **Lesson:** `seasons/season-05/lessons/05-09-context-engineering-fundamentals.md` §The Budget Manager.

---

## Section B — Short Answer (15 points each)

### Q7 — Reference answer

**System prompt** — the standing instructions (role, rules, loop mechanics); fixed per run, often the largest single fixed block. **History** — every turn: user requests, assistant messages *including each `tool_calls` entry*, and every tool result; grows by at least two messages per iteration (the assistant turn plus its results), unbounded without policy. **Tool schemas** — the serialized `tools` array; fixed per request but *paid every request*, and it grows whenever a tool is added. **Tool results** — the bulk risk: one unbounded tool (a 400-line log read) outweighs everything else in the window. **Why correctness and cost, not optimization:** every iteration re-prefills the entire accumulated context — so waste compounds (the 05-08 cost argument), and *what the model sees is what it decides from*: when the window fills, older content is dropped (by the runtime or by policy) and the model's beliefs are rewritten without its knowledge — a correctness event. **Concrete failure:** an unbounded `parse_log_file` result floods the window; the earliest turns — the original goal statement, the plan — fall out; the model continues the task with the goal no longer in view, and drift (05-08's row) follows naturally.

**Grading guide:** 15 pts — four consumers with growth behavior (8); the re-prefill economics tying cost and correctness together (4); a concrete failure with its downstream decision effect (3). **Common traps:** treating schemas as one-time; describing context pressure as purely a performance issue. **Lesson:** `seasons/season-05/lessons/05-09-context-engineering-fundamentals.md` §The Context Window as Working Memory; §What Fills the Window.

### Q8 — Reference answer

**Truncation** — drops the oldest spans from the view. Preserves: recency and budget. Loses: whatever the dropped span carried — including load-bearing facts; blind to usefulness. **Summarization** — replaces dropped or bulky spans with a generated digest ("so far: host-7 CPU pegged; nginx restart failed once"). Preserves: the gist at a fraction of the tokens. Loses: detail — the digest is a new, lossy artifact, and it is model-generated text that must itself be treated as unverified summary, not evidence. **Result compression** — applied to *tool results*: keep a structured digest in the view, full text in the transcript store. Preserves: the decision-relevant shape, cheaply and schema-fixed. Loses: the verbatim body from the *view* (still in the record). **Selective retention** — applied to the *history*: keep plan-relevant spans (goal, plan, recent observations, open errors), compress or drop the rest. Preserves: task-relevant continuity. Loses: anything the plan no longer needs — misjudge that and you lose it. **The academy's combination:** result compression at the tool boundary + selective retention over the history, with summarization as the fallback for long histories and raw truncation as the last resort. **Transcript vs context:** the transcript is the durable append-only record; the context is the per-request managed view built from it; the strategies edit the view only. **Why destructive transcript edits are a bug:** the record is the ground truth for audit (04-08's chain), debugging ("what did the agent actually see?"), and evaluation; once `pop` has run, no later question — forensic or analytic — can be answered, and the loss compounds every future request built on the trimmed list.

**Grading guide:** 15 pts — four strategies with preserves/loses (8); the combination and placement (3); transcript-vs-context + destructive-edit argument (4). **Common traps:** calling a summarization "the truth" (it is unverified model output); conflating "drop from view" with "drop from record". **Lesson:** `seasons/season-05/lessons/05-09-context-engineering-fundamentals.md` §The Four Strategies; §Transcript vs Context.

### Q9 — Reference answer

**What it accounts per request:** the sum the next request will prefill — system prompt + tool schemas + history (as viewed) + the incoming result being appended — **plus reserved output headroom** (`num_predict`): the response must have room to be generated inside the window, so capacity is `num_ctx − headroom`, not `num_ctx`. **Measurements:** the API's own stats — `prompt_eval_count` (actual prefill tokens of the last request) and `eval_count` (its output tokens) — accumulated per run, with the config values (`num_ctx`, `num_predict`) setting the envelope; measured, not estimated. **The policy ladder on projected overflow:** first compress per policy (result compression, then selective retention/summarization); if the request still does not fit — or the policy refuses to degrade further — *refuse or escalate*: end the run with a distinct budget outcome or pause for the operator (the 05-07 pause shape). Never silently send an over-budget request and let the runtime truncate. **Relation to the catalog and the cost budget:** the manager *is* the control for the context-exhaustion row (05-08) — no request exceeds the window, oversized results are compressed before they evict working context; the *cost* budget (05-08's own row) is a different constraint on the same instrument — window capacity bounds each request, the token budget bounds the run's total spend, and a run can violate either independently.

**Grading guide:** 15 pts — the per-request accounting with headroom (5); measurement sources with field meanings (4); the ladder with refuse/escalate and the never-silently-truncate rule (4); the two-budget distinction (2). **Common traps:** budgeting `num_ctx` without output headroom; "the runtime will handle overflow" (silent eviction is the failure, not the fix). **Lesson:** `seasons/season-05/lessons/05-09-context-engineering-fundamentals.md` §The Budget Manager.

---

## Section C — Code Comprehension (25 points)

### Q10 — Reference answer

**(a) The conflation:** the function treats the **transcript** (the durable, append-only record — what `messages` holds before the call) as if it were the **context** (the per-request managed view). The lesson holds them apart: the transcript is ground truth; the context is a view built *from* it under the budget. `fit_to_budget` should return a *view*; instead it edits the record in place. **(8 pts: the transcript/context conflation named (5); what `messages` holds before — the record — and what it should hold — record untouched, view returned (3).)**

**(b) Two consequences, and why line (3) makes it permanent:** **For the record:** `pop(1)` has destroyed nine turns of the audit/debug ground truth — the incident's forensic trail now has a hole exactly where the decisive observation (the tool result identifying the failing service) lived; the audit chain and any later "what did the agent actually see" question (04-08, evaluation) cannot be answered. **For the agent:** the model can no longer see the fact its current step depends on — it will re-derive, re-call the tool (cost + loop pressure), or proceed on a reconstructed guess, which is how confident wrong diagnoses happen. **Line (3)** — `messages = payload["messages"]` — rebinds the loop's history to the *trimmed list*, so the loss is not a per-request view adjustment but the new permanent state: every later request, reflection, and audit builds on the amputated record, and the dropped turns exist nowhere. **(9 pts: record consequence (3); agent consequence (3); rebind = permanent (3).)**

**(c) The fix:** separate the record from the view and never reassign the record:

```python
def build_view(transcript: list[dict], budget: int) -> list[dict]:
    """Return a budget-fitting VIEW; the transcript is never touched."""
    view = compress_results(transcript)          # digests for bulky tool results
    view = retain_for_plan(view)                 # keep goal, plan, open errors, recent
    while count_tokens(view) > budget:           # summarization, then truncation,
        view = summarize_oldest(view)            # as the last resort — on the VIEW only
    return view

# in the loop:
payload = {"messages": build_view(transcript, effective_budget),
           "tools": registry.schemas(), "stream": False}
response = await reasoner.chat(payload)
# transcript keeps growing append-only; nothing is reassigned
```

The dropped span's information survives in two places: the full text in the **transcript store** (record), and its *digest* in the **view** (so the model keeps the conclusion — "parse_log_file(id=17): 400 matches, error class ECONNREFUSED, 14:02–14:07" — without the body). **The missing accounting term:** output headroom — the `budget` comparison tests input only; the request must also reserve `num_predict` for the response, so the comparison belongs against `num_ctx − headroom`. Without it, a "fitting" request can still overflow the window the moment the model starts answering. **(8 pts: non-destructive view shape with transcript untouched (4); digest-in-view/full-in-record fate (2); the headroom term (2).)**

**Common traps:** "fixing" by `messages = messages.copy()` before popping (the view is now separate, but the copy is still lossy-truncated with no digest and no plan-awareness — a better bug, not the fix); reserving headroom by shrinking `num_ctx` after the fact instead of in the comparison; treating the summarizer's output as evidence (it is unverified model text — label it). **Lesson:** `seasons/season-05/lessons/05-09-context-engineering-fundamentals.md` §Transcript vs Context; §The Budget Manager.

---
*End of answer key.*
