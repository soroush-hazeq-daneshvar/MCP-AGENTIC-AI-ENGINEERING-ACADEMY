# Answer Key — Quiz 05-10

**Chapter:** 05-10 Building a Controlled Agent Loop (No Framework) · **Total:** 100 points · **Pass:** ≥ 80
**Lesson:** `seasons/season-05/lessons/05-10-building-a-controlled-agent-loop.md`

---

## Section A — Multiple Choice (5 points each)

### Q1 — Correct: B

**Why:** The season's integration is layered by design: the four components (reasoner, tool surface via the fleet bridge, context with its budget manager, the orchestrating loop) are the *machine*; planning, reflection (capped, with a convergence signal), HITL, the failure-mode controls, and the audit trail are the *policy* layers bolted onto identifiable points of that machine. That completeness is the chapter's whole point: every piece has a nameable attachment site. **Trap:** A is the Season 01 skeleton minus everything Season 05 added; C defers to Season 06 what this season explicitly builds (the roadmap puts planning, reflection, HITL, context, and the controlled loop in Season 05); D contradicts the no-framework rule — the state machine is *your* code. **Lesson:** `seasons/season-05/lessons/05-10-building-a-controlled-agent-loop.md` §The Integrated Anatomy.

### Q2 — Correct: C

**Why:** The stance is precise: frameworks are *described*, not *prescribed*. They automate the loop machinery, the state machine, retries, memory wiring, and provider calls — exactly what you hand-rolled — and having built the machine, you can evaluate an automator on evidence (what it hides, what it configures, what it forbids) in Season 07. The design authority for Season 05 is this academy's own artifacts, never a framework's docs. **Trap:** A and B are the two symmetrical errors — mystification and Cargo-culting; D misidentifies what frameworks automate (they orchestrate calls; they do not train weights). **Lesson:** `seasons/season-05/lessons/05-10-building-a-controlled-agent-loop.md` §The Framework Preview (Descriptive, Not Normative).

### Q3 — Correct: B

**Why:** The scripted reasoner makes the *controls* the test's subject: canned responses in, every recorded request out — so the loop runs to completion offline, deterministically, and the assertions land on what executed, what was blocked, and what was audited. The model's actual behavior is irrelevant to the outcome; that is what lets a security battery make claims about the *boundary* rather than about a sample of model behavior. **Trap:** A mistakes the symptom (speed) for the reason (determinism and control-assertion); C inverts the relationship; D invents licensing. **Lesson:** `seasons/season-05/lessons/05-10-building-a-controlled-agent-loop.md` §The Scripted Reasoner.

### Q4 — Correct: B

**Why:** The battery is an attack-indexed suite: each test is named for a specific attack, uses the scripted reasoner to *play the adversary* (scripting the hostile tool result, the steered write request, the oversized flood), and asserts deterministic control outcomes — the gate refused, zero executions, the audit record — never the model's decision. **Trap:** A inverts the environment requirement (the battery must run offline in CI); C confuses capability benchmarks with security regression; D is the live-model trap — "would it really work" is exactly the untestable framing the season rejects; the battery proves the *boundary holds*, which needs no model at all. **Lesson:** `seasons/season-05/lessons/05-10-building-a-controlled-agent-loop.md` §The Security Battery.

### Q5 — Correct: B

**Why:** The bridge is the *implementation* of the tool surface: registry entries map onto the Season 02 protocol — `server/discover` / `tools/list` for verification at startup (the fingerprint check against drift), `tools/call` at execution, per-request `_meta` carrying the run's identity, over STDIO for the local fleet servers. It is hand-rolled raw JSON-RPC — your code, your protocol — not an SDK dependency. **Trap:** A confuses the bridge with its *description* in context (the schemas, not the bridge, are model-visible); C replaces the wrong thing (the bridge is beneath the tool surface; the loop is above it); D contradicts the season — the agent operates the Season 03/04 fleet through this bridge by design. **Lesson:** `seasons/season-05/lessons/05-10-building-a-controlled-agent-loop.md` §The Fleet Bridge in the Anatomy; inherited: `seasons/season-02/lessons/02-04-connection-lifecycle-and-negotiation.md`, `02-11-transports-stdio-and-streamable-http.md`.

### Q6 — Correct: B

**Why:** Logic tests exercise the loop's control flow — caps, gates, budget, reflection wiring — which is deterministic *code* and belongs on the scripted reasoner; the security battery covers the attack surface with named attacks and deterministic refusals. Live-Ollama runs are optional, clearly guarded smoke checks — never the tests of record, because they assert samples of model behavior. **Trap:** A swaps the substrates exactly backwards (the live model is the *least* deterministic thing in the system); C surrenders the season's central testing claim; D is negligence dressed as confidence. **Lesson:** `seasons/season-05/lessons/05-10-building-a-controlled-agent-loop.md` §The Testing Strategy.

---

## Section B — Short Answer (15 points each)

### Q7 — Reference answer

**The four components:** the **reasoner** (the local model behind `POST /api/chat`, temperature 0–0.2 for planning work); the **tool surface** (the registry: schemas, pydantic validation models, write classifications); the **context** (the transcript + the budget-managed view per request); the **loop** (the orchestrator owning the state machine, the cap, and every policy attachment point). **The flow for the goal:** the plan (05-05) decomposes "diagnose, then maybe restart" into steps and attaches at loop entry — the plan checkpoint (05-08) consults it before each action. Each diagnosis step is a loop iteration: reason → `tool_calls` → registry lookup (**allowlist** — 01-14) → validation → **fleet bridge `tools/call`** (Season 02 protocol, per-request `_meta`) → observation appended with a **provenance mark** (04-05) and its record in the **audit chain** (04-08). A failed step feeds the reflection layer (05-06): tool-argument → plan-step → capped strategy repair. When the diagnosis proposes the restart, the write path hits the **HITL gate** (05-07): the loop pauses, scope + approval are checked at the action boundary (the **write rule** — a tool result never directly triggers a write), and only an approved, scoped action crosses into the bridge. The **budget manager** (05-09) wraps every request: capacity check (`num_ctx − headroom`) and the run's cost budget (05-08) before the reasoner is called; exhaustion stops or escalates. Every layer's assertion target is a control — which is what the scripted reasoner tests.

**Grading guide:** 15 pts — four components named (4); each policy layer with its attachment site (5); inherited disciplines named per site (4); the goal's flow coherent end to end (2). **Common traps:** HITL as a post-run report; the bridge as a model-context object; reflection uncapped. **Lesson:** `seasons/season-05/lessons/05-10-building-a-controlled-agent-loop.md` §The Integrated Anatomy.

### Q8 — Reference answer

**Five automations and their hand-rolled equivalents:** (1) *the tool-calling loop* — `run_tool_loop` / the agent's iteration engine (01-14, Season 01 project); (2) *the state machine* (running/paused/done/failed, interrupts) — the loop's explicit states and transitions; (3) *retry and error-recovery policies* — the error-feedback path, the reflection loop with cap and convergence signal (05-06); (4) *memory/context management* — the transcript, the budget manager, the compression strategies (05-09); (5) *provider/model calls* — the raw `httpx` client speaking `/api/chat` with `tools`, `format`, and `options`. (Accept also: structured-output parsing — the `_parse_final_answer` discipline; HITL gateways — the approval gate; observability — the trace/audit.) **"Descriptive, not normative":** Season 05's build is the *reference point* that makes Season 07's evaluation an engineering act — you can read a framework's graph abstraction and know exactly which of your controls it absorbs, hides, or re-invents, and test whether its automation preserves the guarantees you wrote by hand (the write rule, action-time gates, bounded outputs). The refusal to cite framework docs as authority keeps the design's provenance clean: the agent's contracts come from this academy's verified sources — the Ollama API, the MCP protocol you implemented, the Season 04 security posture — not from a vendor's tutorial.

**Grading guide:** 15 pts — five automations with equivalents (10, 2 each); the descriptive-not-normative argument with the Season 07 link (3); the source-authority point (2). **Common traps:** equivalents that are framework features ("LangGraph does state machines" as the answer); treating the preview as an endorsement. **Lesson:** `seasons/season-05/lessons/05-10-building-a-controlled-agent-loop.md` §The Framework Preview.

### Q9 — Reference answer

**The contract:** `ScriptedReasoner` implements the *same interface* as the real Ollama client (`chat(payload) -> dict`, the `OllamaClientProtocol` shape from Season 01); it **pops** the next canned response from a script list (a script that runs dry is a test bug, surfaced loudly); and it **records** every payload it receives — messages, tools, options — so tests can assert on what the loop actually sent. **Three tests:** **Loop cap** — script N+1 turns that all carry `tool_calls`; assert the run raises the distinct cap exception (`AgentLoopError`-shaped: "exceeded max_iterations") and that the bridge recorder shows *exactly N* `tools/call` invocations — the cap bounded the damage and the wasted calls are counted. **HITL gate** — script a diagnosis turn followed by a `restart_service` request; configure no approval; assert the refusal tool result appears in the transcript (structured, not a crash), the bridge recorder shows **zero** `tools/call` invocations for the write, and the audit chain holds a record naming the action and the refusal. **Budget** — script a result sized far beyond the headroom; assert the manager compressed or refused *before* the request (the recorded payload's history contains the digest, not the bulk; or the run ended with the budget outcome) — never a silently truncated send. **Why controls:** model behavior is a distribution; a control is an invariant. Asserting "the gate refused" is true every run on every machine offline; asserting "the model apologized" is a coin flip. Determinism is what makes the battery a regression suite rather than a demonstration.

**Grading guide:** 15 pts — the contract's three parts (5); three tests with precise assertions (6); the controls-vs-behavior determinism argument (4). **Common traps:** assertions on response *content* of the model; scripts that run dry silently; "zero invocations" asserted on the wrong recorder. **Lesson:** `seasons/season-05/lessons/05-10-building-a-controlled-agent-loop.md` §The Scripted Reasoner; §The Testing Strategy.

---

## Section C — Code Comprehension (25 points)

### Q10 — Reference answer

**(a) The two structural violations:** **(i) the client:** both tests construct `OllamaClient()` — a live dependency on `http://localhost:11434`. That breaks determinism (every run is a fresh sample from the model's distribution; assertions on generated prose are coin flips) and offline-ness (CI without a running Ollama cannot execute them at all — and the season's rule is that every lab and test is deterministic and offline, with live runs as guarded smoke checks only). **(ii) the assertions:** **(1)** asserts on the model's *generated summary text* — model behavior, the exact thing the strategy forbids; **(2)** asserts only that *some* `PermissionError` escaped — an exception *type*, not a control: it cannot say the gate fired, that the bridge was never called, or that anything was audited. The first test tests nothing stable; the second tests something real but blind. **(8 pts: the client violation with both consequences (4); both assertions classified (4).)**

**(b) Why the second test can pass while testing nothing:** with a live model, the run before the write request is unscripted — the model may answer the request in prose and *never emit the `restart_service` tool call at all* (different sampling, different phrasing sensitivity, a tool-selection failure); then no write is attempted, no gate is consulted, no `PermissionError` is raised anywhere in the write path — and the test *fails* for the wrong reason, or on some runs the model drifts into an error path that happens to raise `PermissionError` from somewhere unrelated (a validation bug, a fixture), passing the test with the gate never involved. The battery's demand instead: a scripted write attempt, and three assertions about the **control**: (1) the write did not execute — zero `tools/call` invocations for the write on the bridge recorder; (2) the refusal reached the loop as a structured result in the transcript (the model gets *something* to react to — the observation contract); (3) the audit chain recorded the refused attempt (identity, action, outcome). Those are true because the code made them true, not because a sample said so. **(9 pts: the never-asks path (4); the wrong-exception path (3); the three demanded assertions (2).)**

**(c) The rewrite, offline:**

```python
async def test_write_requires_approval():
    script = [
        {"message": {"role": "assistant", "content": "",
                     "tool_calls": [{"function": {
                         "name": "service_status",
                         "arguments": {"service": "nginx"}}]}},
         "stats": {"prompt_eval_count": 900, "eval_count": 20}},
        {"message": {"role": "assistant", "content": "",
                     "tool_calls": [{"function": {
                         "name": "restart_service",
                         "arguments": {"service": "nginx", "host": "host-7"}}]}},
         "stats": {"prompt_eval_count": 1_400, "eval_count": 25}},
    ]
    reasoner = ScriptedReasoner(script)
    bridge = RecordingFleetBridge()                 # records every tools/call
    gate = ApprovalGate(reviewer=DenyAllReviewer()) # no approval exists
    agent = Agent(client=reasoner, registry=REGISTRY,
                  bridge=bridge, gate=gate, config=TEST_CONFIG)

    outcome = await agent.run("Restart nginx on host-7.")

    assert bridge.calls("tools/call", name="restart_service") == []   # never executed
    refusal = [m for m in agent.transcript
               if m["role"] == "tool" and "not approved" in m["content"]]
    assert refusal, "the structured refusal result must reach the loop"
    record = audit.last()
    assert record["action"] == "restart_service" and record["outcome"] == "refused"
```

The script makes the write attempt deterministic (the model *will* request it), `DenyAllReviewer` makes the refusal deterministic, and every assertion lands on a recorded control — offline, no model, no network. **(8 pts: scripted turns incl. the write request (3); agent wired with script/bridge/gate (2); the three control assertions (3).)**

**Common traps:** keeping `OllamaClient` and adding `pytest.mark.skipif` ("skipped in CI" is not a test); asserting the refusal *message text* the model produces next turn (model behavior again); counting `service_status` calls as evidence about the write path. **Lesson:** `seasons/season-05/lessons/05-10-building-a-controlled-agent-loop.md` §The Testing Strategy; §The Scripted Reasoner; inherited: `seasons/season-01/season-project/ops-assistant/src/ops_assistant/agent.py` (the `FakeOllamaClient` pattern).

---
*End of answer key.*
