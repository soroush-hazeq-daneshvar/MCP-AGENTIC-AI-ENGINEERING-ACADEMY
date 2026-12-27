# Architecture 01 — The Four Components

> Season 05 architecture reference · Companion lessons: 05-01 (the definition), 05-02 (builds this anatomy) · Season 01 anchor: [`../../season-01/architecture/05-tool-call-loop.md`](../../season-01/architecture/05-tool-call-loop.md) (the seed)
> Companion labs: `labs/season-05/lab-05-02-anatomy-of-an-agent.ipynb` · The season project implements the whole anatomy.

---

## 1. Why four components

The Season 01 tool loop (`agent.py`, the Ops Assistant) is one function: assemble, call, inspect, validate, execute, append. It works because it is small and read-only. The moment an agent gains planning, consent, a budget, a fleet of servers, and an audit obligation, that one function becomes the place where every concern fights every other concern: the termination policy is tangled with the prompt, the permission check is tangled with the transport, and the audit trail is tangled with both.

The fix is the standard one — separation of concerns — applied to exactly four responsibilities. Every agent system you will ever meet, hand-rolled or frameworked, decomposes into these four; the frameworks differ in what they name, what they hide, and what they decide for you.

| Component | Owns | Never touches |
|---|---|---|
| **Runtime** | the loop, the state machine, termination, caps, the budget gate, the HITL gates | the model API, the wire protocol |
| **Reasoner** | the model call: `/api/chat`, tools advertisement, sampling options, structured outputs | execution, policy, persistence |
| **Executor** | the tool registry, argument validation, the permission lattice, timeouts, output caps, the fleet bridge | the model API, the transcript's shape |
| **Observer** | the transcript, the audit chain, the trace, run metrics | decisions — it records, it never decides |

Two rules make the decomposition hold under pressure:

1. **The reasoner is the only component that talks to the model.** Everything the agent does that is *not* a model call is deterministic code — and everything deterministic is testable without a model (§6).
2. **The observer records; it never decides.** The moment the audit layer can influence an action, the audit is no longer evidence. (Season 04's separation of the forwarder from the server, applied inside the agent.)

---

## 2. The four interfaces

Each component is a typed interface — a `Protocol` at the seam, a pydantic model at the data boundary. The sketches below are the contract the season builds against; implementations evolve, the seam does not.

### 2.1 The reasoner — the model boundary

```python
class Reasoner(Protocol):
    """The only component that talks to the model.

    The payload is the Ollama /api/chat contract (verified Season 01,
    re-confirmed 2026-12-26): model, messages, tools?, stream:false,
    format?, options?. The scripted reasoner implements this exact
    interface, which is why every test runs offline.
    """
    def chat(self, payload: dict[str, Any]) -> dict[str, Any]: ...
```

What belongs here and nowhere else: the `tools` array rendering, `temperature`/`seed` policy (0.0–0.2 for planning, higher for exploration), `num_ctx` (handed down from the budget manager — the reasoner never *decides* the budget, it obeys it), `num_predict`, `stop`, and the `format` structured-output call that forces the typed final answer. The response's `message.tool_calls` and the `role:"tool"` result shape are this interface's currency.

### 2.2 The executor — the action boundary

```python
class Executor(Protocol):
    """Resolve, authorize, validate, execute — in that order."""
    def advertise(self, selection: ToolSelection) -> list[ToolSpec]: ...
    def execute(self, call: ToolCall) -> Observation: ...
```

`advertise` renders the *selected* tools as the `tools` array — selection is the runtime's decision under the budget (05-04); the executor only renders what it is handed. `execute` is the Season 01 `_execute_tool_call` grown a spine: registry lookup (unknown tool → error result, never an exception into the loop), pydantic validation of arguments (model output is untrusted input), the **permission lattice check** (architecture/03 — new in Season 05, consulted *before* anything runs), the actual invocation, and the bounded result (timeout, output cap). The fleet bridge lives behind this interface: a local function in Season 01, a raw JSON-RPC `tools/call` over stdio in Season 05 — the executor's callers cannot tell the difference, which is the point.

### 2.3 The runtime — the loop and its limits

```python
class Runtime(Protocol):
    """Owns the state machine, the caps, the budget gate, the gates."""
    async def run(self, goal: Goal) -> RunResult: ...
```

The runtime is the only component with control flow. It assembles each round's window (transcript slice + selected tools — architecture/04), calls the reasoner, classifies the turn (tool calls? final answer?), drives the state machine (architecture/02), enforces the iteration cap and the budget floor, raises the HITL checkpoints, and terminates with a reason — never silently. The runtime holds *no* domain logic: it cannot validate an argument or parse a tool result, because a runtime that understands the domain is a runtime you cannot reuse for the next agent.

### 2.4 The observer — the record

```python
class Observer(Protocol):
    """Append-only. Every event, in order, with no gaps."""
    def record(self, event: RunEvent) -> None: ...
    def transcript(self) -> Transcript: ...
```

`RunEvent` covers state transitions, every message as it enters the history, every consent decision (granted, denied, scope), every budget event (evictions, floor breaches), every tool outcome, and the terminal reason. The transcript it maintains is a **first-class artifact** — the run's durable record, append-only per Season 04's audit doctrine (04-08), hash-chainable, and the substrate that reflection (05-06) and resumability (Season 06's durable execution) are built on. The observer is also the season's observability seam: rounds, failures, latency, and token counts are all `RunEvent`s.

---

## 3. How the Season 01 loop maps onto the anatomy

Nothing conceptual is new in Season 05's anatomy; it is the Season 01 loop with its concerns *named and separated*. The mapping, step by step against `season-01/architecture/05-tool-call-loop.md`:

| Season 01 step | Component in the anatomy | What Season 05 adds |
|---|---|---|
| 1. Assemble request (system + history + tools) | **Runtime**, with `Executor.advertise()` and the budget manager | tool *selection* under budget (05-04); window assembly from transcript + live state (05-09) |
| 2. Call the model (`POST /api/chat`) | **Reasoner** | sampling policy per phase (planning vs exploration); the scripted reasoner for tests |
| 3. Inspect the reply (`tool_calls`?) | **Runtime** | the state transition; termination check against the four conditions (architecture/02) |
| 4. Validate arguments (pydantic) | **Executor** | the permission lattice check *before* validation (architecture/03) |
| 5. Execute tool (allowlist, read-only, cap, timeout) | **Executor** | the fleet bridge: raw JSON-RPC `tools/call` to the Season 03/04 servers; the write gate |
| 6. Append tool result messages | **Observer** (recording) + **Runtime** (appending) | provenance marking of untrusted results (04-05); the transcript as artifact |
| — (implicit in `main()`) | **Runtime** | everything implicit in Season 01's `main()` is now explicit: caps, gates, termination reasons |

The Season 01 invariants all survive, relocated rather than replaced: the iteration cap becomes the runtime's cap policy; `FakeOllamaClient` becomes the **scripted reasoner** implementing `Reasoner`; the read-only allowlist becomes the permission lattice's default band; the trace list becomes the observer's transcript.

---

## 4. The data flow

One round of the loop, components and boundaries:

```text
            goal (Goal)
               │
               ▼
 ┌──────────────────────────┐   window + selected tools   ┌──────────────────────────┐
 │          RUNTIME         │────────────────────────────▶│        REASONER          │
 │  state machine · caps ·  │                             │   POST /api/chat         │
 │  budget gate · HITL      │◀────────────────────────────│   temperature · seed     │
 └───────┬────────────┬─────┘   turn: tool_calls |         └──────────────────────────┘
         │            │          final answer
         │            │ action (name, args) — untrusted until validated
         │            ▼
         │ ┌──────────────────────────┐    tools/call (JSON-RPC, raw)   ┌──────────────────┐
         │ │         EXECUTOR         │────────────────────────────────▶│  Season 03/04    │
         │ │ registry → lattice check │◀────────────────────────────────│  fleet servers   │
         │ │ → validate → execute     │         observation             │  linux-ops-mcp   │
         │ │ → bound (timeout, cap)   │                                 │  monitoring-mcp  │
         │ └───────┬──────────────────┘                                 └──────────────────┘
         │         │ every event: transitions, messages, consents,
         │         │ budget events, outcomes, terminal reason
         ▼         ▼
 ┌──────────────────────────┐
 │         OBSERVER         │  transcript (append-only) · audit chain · trace · metrics
 └──────────────────────────┘
```

```mermaid
flowchart TB
    G(["goal"]) --> RT["RUNTIME<br/>state machine · caps · budget gate · HITL"]
    RT -- "window + selected tools" --> RS["REASONER<br/>POST /api/chat<br/>tools · options · format"]
    RS -- "turn: tool_calls or final answer" --> RT
    RT -- "action (untrusted)" --> EX["EXECUTOR<br/>registry → lattice → validate → execute<br/>timeout · output cap"]
    EX -- "tools/call (raw JSON-RPC over stdio)" --> FLEET["Season 03/04 fleet<br/>linux-ops-mcp · monitoring-mcp"]
    FLEET -- "observation" --> EX
    EX -- "observation (bounded)" --> RT
    RT -- "refusal / pause on gated write" --> EX
    EX -- "every event" --> OB["OBSERVER<br/>transcript · audit chain · trace"]
    RT -- "every transition" --> OB
    RT -- "goal reached → validated final answer" --> OUT(["RunResult"])
```

Read the diagram against the threat model and the data flow *is* the security argument: the only path from the model to a side effect runs through the executor's lattice check; the only path from the fleet back to the model runs through the observer's provenance-marked, budget-bounded transcript. There is no edge that skips a boundary.

---

## 5. What the framework automates (a preview)

Descriptive only — this is what the Season 07 subjects would take over from the anatomy above, not a recommendation:

| Anatomy concern | What a framework typically automates |
|---|---|
| Runtime: the loop, the state machine, termination | graph/node execution engines, checkpointing, resume — the control flow you wrote by hand in architecture/02 |
| Runtime: the gates | built-in interrupt/approval hooks — the paused state and its resume path, with the framework's own consent semantics |
| Reasoner: the model call and retries | a model abstraction layer with provider adapters, retry/backoff, streaming |
| Executor: registry, validation, dispatch | tool decorators and auto-generated schemas from signatures/docstrings |
| Observer: transcript and tracing | callback-based tracing, run-tree persistence, token accounting dashboards |

Every row is machinery you will have built and understood first. Season 07's question — *which opinions do you accept?* — is answerable only from this side of the table. (The framework names and their one-line descriptions are in [`../references/further-reading.md`](../references/further-reading.md); Season 05 does not use them and does not cite them as authority.)

---

## 6. The scripted reasoner: why the seam pays for itself

Because the reasoner is the *only* model-touching component, the entire agent runs offline against a scripted one:

```python
class ScriptedReasoner:
    """The FakeOllamaClient pattern (Season 01), promoted to the agent loop.
    Pops canned responses; records every request for assertions."""
    def __init__(self, script: list[dict]): ...
    def chat(self, payload: dict) -> dict: ...   # pops, records, returns
```

The consequence is the season's testing posture, inherited by every lab and by the project's security battery:

- The loop runs to **completion** in milliseconds, deterministically, with no model, no network, no GPU.
- Assertions are on the **controls**: which tools executed, which writes were gated or refused, what the audit chain recorded, what the budget evicted, which termination reason fired.
- The model's actual behavior is irrelevant to the test's outcome — which is the only honest way to test a system whose non-deterministic component sits behind a seam you own.

A "bad model" script — wrong arguments, unknown tool names, injection attempts in tool results, an infinite tool-call loop — is just data. Season 01's lab watched a scripted model recover from its own mistakes; Season 05's labs watch the *machine* hold its boundaries while the scripted model misbehaves on purpose.

---

## 7. Where this is reused later

| Season | Reuse |
|---|---|
| **06 — Advanced Agent Architectures** | the runtime gains durable execution and persistent state; the observer's transcript becomes the resumability substrate; memory layers slot in beside the budget manager |
| **07 — Frameworks** | the anatomy is the evaluation rubric: for each framework, what does it automate, what does it decide, what does it hide |
| **08 — MCP and Agents** | the fleet bridge's hand-rolled JSON-RPC is replaced by a real MCP client inside the runtime — the executor seam is unchanged |
| **09 — Multi-Agent Systems** | one agent's executor dispatches to another agent: the seam already delegates |
| **10 — Production** | the observer's event stream becomes the OpenTelemetry/Langfuse surface; the caps become SLOs |

---

*Companion lessons: `lessons/05-01-from-llm-applications-to-agents.md` (why these four), `lessons/05-02-anatomy-of-an-agent.md` (build them). Sources: [`../references/official-sources.md`](../references/official-sources.md) — the Ollama API contract (Season 01 register) and the repo artifacts (`season-01/architecture/05-tool-call-loop.md`, `season-01/season-project/ops-assistant/src/ops_assistant/agent.py`).*
