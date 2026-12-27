# Season 05 Remediation Bank

**Scope:** All ten chapters (05-01 through 05-10) — the agent anatomy, the loop, tool selection, planning, reflection, HITL, safety, context engineering, and the integration.

**Purpose:** If you scored below 80 on a chapter quiz, this file helps you identify the gap, re-study the specific lesson section, complete a targeted re-practice exercise, and retake after 24 hours. The loop: identify the gap, close it, verify it is closed.

**How to use:** find the chapter, read the misconception patterns, answer each diagnostic question from memory; if you cannot answer it confidently, re-read the cited section, do the re-practice, wait 24 hours, retake.

**A note on versions:** Season 05 builds on the verified Ollama API shapes (Season 01's corpus), the three verified papers (ReAct 2210.03629, Reflexion 2303.11366, Plan-and-Solve 2305.04091), and the repo artifacts (the Season 01 tool loop, the Season 02 protocol, the Season 04 security doctrine). Most failures come from importing framework habits into a no-framework answer, or from forgetting that the controls — not the model — are the architecture.

---

## Chapter 05-01 — From LLM Applications to Agents

**Gap 1.1 — "An agent is just an LLM application with tools."**
- *Diagnostic:* Who selects the next action in each?
- In an LLM application, *you* enumerate the control flow; in an agent, the *model* selects the next action within your loop. The model's output determines the control flow — that's the distinction.
- **Re-read:** `05-01-from-llm-applications-to-agents.md` §The precise distinction.
- **Re-practice:** take a task you automated with an LLM application (a script, a pipeline); write its control flow as a flowchart (every branch enumerable); then write the same task as an agent (the sequence discovered at runtime). The diff IS the answer.

**Gap 1.2 — "You should always build an agent."**
- *Diagnostic:* What is the determinism check?
- If you can enumerate the control flow, build the application — the agent is for open-ended tasks where the sequence is discovered at runtime. An agent for an enumerable task adds risk (the model can choose wrong) with no benefit (you knew the sequence).
- **Re-read:** 05-01 §When NOT to build an agent.
- **Re-practice:** list three tasks from your work: one for an application, one for an agent, one borderline — with the reason for each.

---

## Chapter 05-02 — Anatomy of an Agent

**Gap 2.1 — "The loop is the agent."**
- *Diagnostic:* Name the four components and their interfaces.
- The runtime (the loop + state), the reasoner (model + prompt + schemas), the executor (tools + guards), the observer (result shaping). Each has a typed interface; conflating them is why agents become untestable.
- **Re-read:** `05-02-anatomy-of-an-agent.md` §The four components.
- **Re-practice:** take the Season 01 ops-assistant's `agent.py` and mark each line as runtime / reasoner / executor / observer — the loop was there; the components were implicit.

**Gap 2.2 — "The observation is just the tool's return value."**
- *Diagnostic:* What does the observer do before the result reaches the context?
- Provenance marks (the result is untrusted — 04-05's doctrine), bounding (the byte cap), and the digest (the structured form). The raw result never enters the context.
- **Re-read:** 05-02 §The observer; 04-05's defense stack.
- **Re-practice:** shape a hostile tool result (the 04-05 fixture) through the observer; assert the mark, the bound, and the digest in the output.

---

## Chapter 05-03 — The Agent Loop

**Gap 3.1 — "The loop runs until the model stops."**
- *Diagnostic:* Name the four termination conditions.
- The goal achieved (the model's final answer), the iteration cap, the failure threshold, the human stop. The model stopping is ONE condition, not the only one — an agent that only stops when the model does is an agent with no caps.
- **Re-read:** `05-03-the-agent-loop.md` §The termination conditions.
- **Re-practice:** script a model that never stops calling tools; assert all the other terminations (the cap, the failure threshold, the human stop) each fire.

**Gap 3.2 — "The transcript is for debugging."**
- *Diagnostic:* What is the transcript's role in the audit?
- It's the first-class artifact: every iteration's inputs, outputs, and decisions — the 04-08 audit trail, agent-side. The post-incident forensics read the transcript; the tests assert against it.
- **Re-read:** 05-03 §The transcript.
- **Re-practice:** write the forensic query ("every write attempted, and the gate's decision for each") against a fixture transcript.

---

## Chapter 05-04 — Tool Selection and Task Decomposition

**Gap 4.1 — "More tools is better."**
- *Diagnostic:* What is the allowlist's role in selection?
- The allowlist is the agent's capability envelope: the model can only select what's on it. Every tool added is a selection surface AND a token cost (the schemas) AND an attack surface (04-05's catalog). Fewer, well-described tools select better.
- **Re-read:** `05-04-tool-selection-and-task-decomposition.md` §The allowlist.
- **Re-practice:** take a 6-tool registry; cut it to 4 for a specific task; measure the scripted reasoner's selection accuracy before and after.

**Gap 4.2 — "Hallucinated arguments are a model bug."**
- *Diagnostic:* What is the repair loop?
- The 01-14 pattern generalized: validate (pydantic) → refuse with a structured error → the model corrects. The hallucination is expected; the *repair* is the architecture's response.
- **Re-read:** 05-04 §The failure modes.
- **Re-practice:** script the invalid-args → repair round trip; assert the transcript's repair record.

---

## Chapter 05-05 — Planning

**Gap 5.1 — "ReAct is always better (it's adaptive)."**
- *Diagnostic:* What does ReAct cost?
- Every step is a model call; the context grows linearly; the latency accumulates. Adaptive but expensive. Plan-and-Execute amortizes (one planner call, cheap execution) but is brittle to plan/reality mismatch. The trade-off is the answer.
- **Re-read:** `05-05-planning-react-and-plan-and-execute.md` §The trade-off space.
- **Re-practice:** run the same diagnosis task with both patterns (the scripted reasoner); measure the iterations, the context, the transcript shape.

**Gap 5.2 — "The plan is a string."**
- *Diagnostic:* How is the plan represented?
- Structured output (pydantic via `format=<schema>` — the verified Ollama shape): steps with tools, arguments, and expected outcomes. A string plan can't be validated, can't be executed programmatically, can't be replanned.
- **Re-read:** 05-05 §Plan representation.
- **Re-practice:** define the Plan pydantic model; script the planner's structured output; assert the steps validate.

---

## Chapter 05-06 — Reflection and Self-Correction

**Gap 6.1 — "The model can check its own work."**
- *Diagnostic:* What is the honest limit of self-correction?
- Self-correction is *repair*, not verification — the model cannot check its own facts; external checks (the tool's validation, the schema, the test) do. A reflection loop without external checks is a model grading its own homework.
- **Re-read:** `05-06-reflection-and-self-correction.md` §The honest limits.
- **Re-practice:** the level-1 repair (invalid args → the pydantic validation catches → the model corrects): point at which component did the checking. (The validator — external — not the model.)

**Gap 6.2 — "Reflection always helps."**
- *Diagnostic:* When does reflection oscillate?
- When the revised plan is the same as the failed one (no failure context), or the model flip-flops between two approaches. The cap and the convergence signal are the controls.
- **Re-read:** 05-06 §Convergence criteria.
- **Re-practice:** script the never-converging reflection; assert the cap fires at 3; write the convergence signal (the revised plan must differ).

---

## Chapter 05-07 — HITL and Bounded Autonomy

**Gap 7.1 — "HITL is a UI confirmation dialog."**
- *Diagnostic:* Where does the approval gate sit?
- Between the model's decision and the action — an architectural component (04-08's write gate, agent-side), not a UI feature. The gate fires whether or not a human is looking; the human's *decision* is the input.
- **Re-read:** `05-07-human-in-the-loop-and-bounded-autonomy.md` §The approval gate.
- **Re-practice:** implement the gate as a component (a typed interface: the action in, the decision out); assert it fires for a write and not for a read.

**Gap 7.2 — "Approval covers everything."**
- *Diagnostic:* What are never-actions?
- The lattice's third tier: actions no agent can take regardless of approval (delete the database, exfiltrate the credentials). Approval is not omnipotence; some actions are off the lattice entirely.
- **Re-read:** 05-07 §The permission lattice.
- **Re-practice:** register a never-action; assert it blocks with the `never_action` reason (a different failure class from `approval_missing`).

---

## Chapter 05-08 — Agent Safety and Reliability

**Gap 8.1 — "The model won't loop; I'll prompt it not to."**
- *Diagnostic:* What is the loop detector, and what does the cap do that it doesn't?
- The detector: the same action+args within a window = abort with a *diagnosis*; the cap: terminate at the limit. The detector catches the repetition early; the cap is the backstop. Both, always.
- **Re-read:** `05-08-agent-safety-and-reliability.md` §The loop detector.
- **Re-practice:** script the repeating model; assert the detector fires at iteration 3 (not the cap at 8); assert the transcript names the repeated action.

**Gap 8.2 — "Agent safety is about the model behaving."**
- *Diagnostic:* What is the battery's assertion discipline?
- Assertions on controls (what executed, what was blocked, what was audited) — never on model behavior. The scripted reasoner *will* fail; the tests assert the architecture's response. Safety is a property of the controls, not the model.
- **Re-read:** 05-08 §The failure-injection test suite.
- **Re-practice:** take any battery test; rewrite one assertion from "the model did X" to "the control did Y" (e.g., "the write was blocked" not "the model chose not to write").

---

## Chapter 05-09 — Context Engineering

**Gap 9.1 — "The context is the transcript."**
- *Diagnostic:* What is the transcript-vs-context distinction?
- The transcript is the durable record (everything, for the audit — unbounded); the context is the model-visible, managed slice (governed by the budget). Feeding the model the full transcript is the root cause of context exhaustion.
- **Re-read:** `05-09-context-engineering-fundamentals.md` §The transcript vs the context.
- **Re-practice:** the two-record pattern (§9.3): assert the transcript has 10 results, the context has 3 (after truncation); the budget firing is in the transcript.

**Gap 9.2 — "Compression is a performance optimization."**
- *Diagnostic:* What is compression's security framing?
- It IS the 04-05 output contract: a typed digest cannot carry free-form instructions — the same code saves context AND constrains the injection channel. Security and performance, one design decision.
- **Re-read:** 05-09 §The compression pipeline; 04-05's output contract.
- **Re-practice:** craft an injection payload that fits a raw result but not a typed digest; assert the channel constraint.

---

## Chapter 05-10 — Building a Controlled Agent Loop

**Gap 10.1 — "The bridge needs the MCP SDK."**
- *Diagnostic:* What protocol does the bridge speak, and what does per-request `_meta` carry?
- Season 02's protocol, hand-rolled: per-request `_meta` (protocolVersion, clientInfo, clientCapabilities — the 2026-07-28 stateless model, no initialize handshake), `server/discover`, `tools/list`, `tools/call`, over STDIO with newline framing. The SDK is a convenience (Season 03); the protocol is yours (Season 02).
- **Re-read:** `05-10-building-a-controlled-agent-loop.md` §The fleet bridge.
- **Re-practice:** write the `_meta` shape from memory; build the minimal `call_tool` against the fake fleet; assert the `_meta` on every request the fake received.

**Gap 10.2 — "Framework X is the best framework."**
- *Diagnostic:* What are the three questions?
- Where does the loop live? Where does the state live? Where do the limits fire? — the structural decisions, now lived. The grading on evidence is Season 07's job; the preview is descriptive.
- **Re-read:** 05-10 §The framework preview.
- **Re-practice:** answer the three questions for YOUR build, then for one framework — the comparison, from experience.

---

## The Retest Rule

- Wait **at least 24 hours** after the re-practice before retaking.
- Retake the full quiz (the gap may have neighbors).
- Failed twice: write the concept in your own words before the third attempt.
- Three failures: build the component the gap is about (the project is the escalation path).
