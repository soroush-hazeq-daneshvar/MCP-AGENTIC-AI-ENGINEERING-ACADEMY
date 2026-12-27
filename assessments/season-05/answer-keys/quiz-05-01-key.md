# Answer Key — Quiz 05-01

**Chapter:** 05-01 From LLM Applications to Agents · **Total:** 100 points · **Pass:** ≥ 80
**Lesson:** `seasons/season-05/lessons/05-01-from-llm-applications-to-agents.md`

---

## Section A — Multiple Choice (5 points each)

### Q1 — Correct: C

**Why:** The distinction is about who owns the control-flow decision. In an LLM application, the developer's code is the control flow — the model is called at fixed points to fill slots (summarize, classify, extract), and the sequence of steps is enumerable at code-writing time. In an agent, the model sits *inside* the developer's loop and selects the next action from accumulated observations; the developer still owns the loop itself, its bounds, and its tools. **Trap:** A is the exact conflation the question plants — a model in the loop is necessary but not sufficient; B and D are non-definitions (size and latency are properties, not the boundary). **Lesson:** `05-01-from-llm-applications-to-agents` §4.1 The Precise Distinction.

### Q2 — Correct: B

**Why:** An observation is not raw tool output: it is what enters the transcript *after* shaping — bounded to the byte budget, attributed to the tool that produced it (`tool_name`), and provenance-marked so its origin is readable downstream. The anatomy's "observation" names a contract, which is why the season gives the shaping its own component (the observer). **Trap:** A confuses the observation with the initial user message; C invents a hidden-state channel that does not exist (the model is stateless between requests); D is the system prompt — prompt content, not an environment interaction. **Lesson:** `05-01-from-llm-applications-to-agents` §4.2 The Definitional Anatomy; cross-reference `05-02-anatomy-of-an-agent` §4.4 The Observation Shaper.

### Q3 — Correct: A

**Why:** Structured errors are feedback in the loop's engineering sense: they are appended as tool results the model can read and act on. The example names the field that failed and the bound it violated, which is why the next round typically contains the corrected call — the self-healing property the Season 01 loop established (01-14 §4.3). **Trap:** B mislabels the element; C conflates the environment with the feedback channel (the environment produced the rejection, but the element that closes the learning arc is the feedback delivered to the reasoner); D misreads the runtime's gatekeeping as an action. **Lesson:** `05-01-from-llm-applications-to-agents` §4.2 The Definitional Anatomy; 01-14 §4.3 Argument Validation.

### Q4 — Correct: D

**Why:** The taxonomy is about who carries goal state across iterations. A tool-using assistant reacts turn-by-turn; a planner maintains an explicit or transcript-implicit multi-step plan and selects actions to advance it; the autonomous agent tier adds broader action surface and longer horizons. Model size, permissions, and hardware are not the tiering axis. **Trap:** A and C are resource red herrings; B confuses capability scope with the architectural property — write permissions matter (Season 04) but do not define the planner tier. **Lesson:** `05-01-from-llm-applications-to-agents` §4.3 The Capability Taxonomy.

### Q5 — Correct: B

**Why:** This is the determinism check in its cleanest form: the five commands and their order are fully enumerable before the run starts, so the control flow is known. A fixed pipeline with bounded loops is deterministic, cheaper in tokens and latency, and trivially auditable; an agent would delegate step selection to a statistical process where no statistical decision exists to make. **Trap:** A argues scale, not structure — 40 hosts is a loop, not a decision problem; C is the right instinct about bounding applied to the wrong architecture; D inverts the safety argument (agents add failure modes here, they don't remove them). **Lesson:** `05-01-from-llm-applications-to-agents` §4.4 When NOT to Build an Agent: The Determinism Check.

### Q6 — Correct: C

**Why:** The environment is the world the agent acts on and observes — in this academy, the Season 03/04 fleet servers (Linux ops, monitoring) reached through the Season 02 protocol bridge. The model is the reasoner *about* the environment, not the environment itself; the tool schemas are the interface *to* the environment, not the environment. **Trap:** A and B collapse the anatomy's separations (reasoner/model, interface/environment); D mistakes the user's terminal for the operational world. **Lesson:** `05-01-from-llm-applications-to-agents` §4.2 The Definitional Anatomy.

---

## Section B — Short Answer (15 points each)

### Q7 — Reference answer

In an LLM application, **your control flow is the program**: the developer enumerates the steps at code-writing time, and the model is invoked at fixed points to fill slots inside that flow. An agent keeps your loop, your bounds, and your tools — but within it, **the model selects the next action**, based on the observations accumulated in the transcript, and may stop by emitting no tool call. What remains the developer's responsibility even in a full agent: the loop bounds (iteration cap, failure threshold), the tool allowlist (what is invocable at all), argument validation before execution (untrusted input), and the write gate (scope + approval). Delegating *action selection* does not delegate *authority*: the model proposes; the runtime disposes — every action still passes deterministic checks the developer wrote, which is the Season 04 posture (the model is steerable infrastructure; the boundary is the action layer).

**Grading guide:** 15 pts — both halves of the distinction stated precisely (6), the developer's retained responsibilities with at least three named controls (6), the selection-vs-authority separation (3). **Common traps:** defining the agent as "more model calls" or "a model with tools" (the loop-ownership point is the answer); claiming the agent makes the model responsible for bounds. **Lesson:** `05-01-from-llm-applications-to-agents` §4.1 The Precise Distinction; §4.4 The Determinism Check.

### Q8 — Reference answer

**Goal** — what the run is for: in the Ops Assistant, the user's investigation request ("Investigate the incident on host-7"), completed as a validated `IncidentReport`. **Environment** — the world acted on and observed: the fleet's read-only tools (`parse_log_file`, `service_status`, `host_metrics`) behind the Season 02 bridge. **Observation** — a shaped tool result entering the transcript: the `{"role": "tool", "content", "tool_name"}` message, bounded and attributed. **Action** — the model's selected next move: a `tool_calls` entry whose name and arguments are validated before execution. **Feedback** — the structured result of acting, including `ToolError` payloads (`unknown_tool`, `invalid_arguments`, `tool_failed`) that let the loop self-correct. The anatomy is definitional because each element names a component you must build: the runtime holds the goal and the loop; the reasoner proposes actions; the executor validates and performs them; the observer shapes results into observations and delivers feedback — four typed contracts, not four folders.

**Grading guide:** 15 pts — five elements, each defined and mapped to a concrete Season 01 piece (10, 2 each), the components-each-element-obliges conclusion (5). **Common traps:** defining observation as "the raw tool result" (the shaping contract is the point); defining goal as "the system prompt." **Lesson:** `05-01-from-llm-applications-to-agents` §4.2 The Definitional Anatomy.

### Q9 — Reference answer

(a) **Pipeline.** The step sequence is fully enumerable in advance (five known commands, forty hosts, fixed order) — the determinism check fails the agent: no statistical decision is required, only bounded loops. (b) **Agent.** The control flow is not enumerable: which service, host, or log to inspect next depends on what the previous observation showed, so the next action is genuinely a run-time decision the model is positioned to make — within the developer's loop, bounds, and allowlist. (c) **LLM application (pipeline), not an agent.** Retrieve → summarize → format is fixed; the model fills one slot (the summary) inside developer-owned control flow. Delegating prose to a model does not delegate step selection.

**Grading guide:** 15 pts — verdict + reason per case (5 each; verdict alone earns 1 of the 5). **Common traps:** calling (b) a pipeline "because ops is deterministic" (the task's control flow is what the check measures, not the domain); calling (c) an agent because a model is involved. **Lesson:** `05-01-from-llm-applications-to-agents` §4.4 When NOT to Build an Agent: The Determinism Check.

---

## Section C — Code Comprehension (25 points)

### Q10 — Reference answer

**(a)** `summarize_host`: the developer selects everything — the two tool calls (`host_metrics`, `service_status`) are written into the source with fixed arguments, and the function returns unconditionally after one model call (the comment lines "step 1/2/3: developer-chosen" are the evidence). The model's only contribution is the content of the returned summary; it cannot add, skip, or reorder a step. `diagnose_host`: the model selects at run time — it chooses whether to call tools (`tool_calls`), which ones and with what arguments, and when to stop (the `if not calls: return` branch is the model's stop decision). The loop's cap (`max_steps`) is the only bound on how many selections it gets.

**(b)** `max_steps` is the iteration cap — a termination condition that bounds how many times the model may act before the run aborts. It is owned by the runtime (the loop body checks it; the model is never consulted about it). Raising `AgentLoopError` at exhaustion classifies non-convergence as a **loop-level failure**, distinct from tool errors: it means the model never produced a final answer within budget, and it aborts loudly with the transcript rather than feeding the failure back to the model as if it were tool output.

**(c)** Agency is a property of the **control flow**, not of the model's presence. The refutation is the enumeration: `summarize_host`'s control flow is exactly three fixed steps — fetch metrics, fetch status, call the model once, return. There is no loop; no point in the function reads the model's output to decide what happens next (the return value is the model's text, not a routing decision). In `diagnose_host`, the model's output *is* the routing decision: `tool_calls` selects the next action; its absence selects termination. Same model, different owner of the control-flow decision — only the second is an agent.

**Grading guide:** (a) 10 pts — per-function attribution with the evidencing lines (5 each; the stop-decision point is required in (a) for full marks on `diagnose_host`). (b) 7 pts — cap as termination condition owned by the runtime (4), loop-level failure classification distinct from tool errors with the abort-with-transcript behavior (3). (c) 8 pts — control-flow ownership as the criterion (4), the enumerated three-step refutation (4). **Common traps:** answering (c) with "agents use tools and this one doesn't" (true but not the criterion — the property is decision ownership, not tool presence); calling `AgentLoopError` a tool error. **Lesson:** `05-01-from-llm-applications-to-agents` §4.1 The Precise Distinction; §4.4 The Determinism Check; cross-reference 01-14 §4.4 The Loop Contract.

---
*End of answer key.*
