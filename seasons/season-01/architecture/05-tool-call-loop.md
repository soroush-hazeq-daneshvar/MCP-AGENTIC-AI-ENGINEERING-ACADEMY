# Architecture 05 — The Tool-Call Loop

> **Part of:** Season 01 reference architecture · **Companion lessons:** 01-14 (builds this loop), 01-13, 01-02
> **Reused by:** Seasons 02, 05, 08, 09, 10
>
> **⚠ Label — read this first:** *This diagram is the seed of the Season 05 agent loop and the Season 08 MCP tool integration.* Season 05 wraps this exact loop with planning, memory, and reflection. Season 08 replaces the local `execute` step with `tools/call` over JSON-RPC to MCP servers. Nothing about the loop's shape changes. Learn it once, here, by hand.

---

## Why this document exists

Tool calling is the mechanism that turns a text generator into an agent-adjacent system: the model can *request* actions, the runtime *executes* them and reports back, and the model *continues* with the results. Every agent framework you will meet implements exactly this control flow with more polish. Season 01 forbids frameworks precisely so you build the loop naked, against Ollama, and own every decision in it — including the termination and error paths that frameworks hide.

The Season 01 instance is deliberately constrained: three **read-only** tools (`parse_log_file`, `service_status`, `host_metrics`), one local model (`llama3.2` via `http://localhost:11434/api/chat`), and typed validation of every tool argument with pydantic.

---

## The complete control flow

```
              ┌───────────────────────────────────────────────────────────┐
              │                       (next round)                        │
              ▼                                                           │
┌───────────────────────────┐                                              │
│ 1. ASSEMBLE REQUEST       │ system prompt + full history + tools array  │
│    (JSON Schema per tool) │ (context budget check — architecture/04)    │
└─────────────┬─────────────┘                                              │
              ▼                                                            │
┌───────────────────────────┐                                              │
│ 2. CALL THE MODEL         │ POST /api/chat  (messages, tools)            │
│    (bounded by timeout)   │ Ollama: llama3.2                             │
└─────────────┬─────────────┘                                              │
              ▼                                                            │
┌───────────────────────────┐      no tool_calls       ┌──────────────┐    │
│ 3. INSPECT THE REPLY      │ ───────────────────────▶ │ TERMINATE:   │    │
│    message.tool_calls?    │    final content         │ final answer │    │
└─────────────┬─────────────┘                          └──────────────┘    │
              │ tool_calls present                                         │
              ▼ (possibly several calls in one round — execute in     │
                parallel where independent, bounded by a semaphore)   │
┌───────────────────────────┐                                              │
│ 4. VALIDATE ARGUMENTS     │ pydantic: JSON text → typed model           │
└─────┬─────────────┬───────┘                                              │
      │ valid       │ invalid                                              │
      ▼             ▼                                                      │
┌──────────────┐ ┌───────────────────────────┐                            │
│ 5. EXECUTE   │ │ append an ERROR tool      │                            │
│    TOOL      │ │ result: "invalid args: …" │  (the model sees its       │
│ (allowlist + │ │                           │   own mistake and retries) │
│  read-only + │ └───────────────────────────┘                            │
│  output cap +│                                                          │
│  timeout)    │                                                          │
└──────┬───────┘                                                          │
       │ success / failure                                                 │
       ▼                                                                   │
┌───────────────────────────┐                                              │
│ 6. APPEND TOOL RESULT     │ role="tool", tool name + result text         │
│    MESSAGES (one per call)│ (truncated per the token budget)             │
└─────────────┬─────────────┘                                              │
              └───────────────────────────────────────────────────────────┘
```

```mermaid
flowchart TD
    A["1. Assemble request<br/>system + history + tools with schemas"] --> B["2. Call model<br/>POST /api/chat, bounded timeout"]
    B --> C{"3. Reply contains<br/>tool_calls?"}
    C -- "no — final content" --> T["TERMINATE:<br/>return the final answer"]
    C -- "yes" --> D{"4. Validate arguments<br/>with pydantic"}
    D -- "valid" --> E["5. Execute tool<br/>allowlist, read-only, output cap, timeout"]
    D -- "invalid" --> G["Append validation error<br/>as tool result message"]
    E -- "success" --> H["6. Append tool result message"]
    E -- "failure or timeout" --> I["Append execution error<br/>as tool result message"]
    G --> J{"Round budget left?"}
    H --> J
    I --> J
    J -- "yes" --> B
    J -- "no — max rounds" --> K["TERMINATE:<br/>stop with best partial answer + reason"]
```

---

## The loop, in code shape

The Season 01 reference implementation (full version built in lesson 01-14 and the Ops Assistant project):

```python
async def run_loop(messages, tools, max_rounds: int = 5) -> str:
    for round_no in range(1, max_rounds + 1):
        reply = await chat(messages, tools=tools)          # layer: Ollama /api/chat
        tool_calls = reply.message.tool_calls or []
        if not tool_calls:
            return reply.message.content                    # termination 1: model is done
        for call in tool_calls:
            try:
                args = ARG_MODELS[call.function.name].model_validate_json(
                    call.function.arguments
                )                                           # step 4: typed validation
            except ValidationError as exc:
                result = f"invalid arguments: {exc}"        # error path: feed back
            else:
                try:
                    async with asyncio.timeout(10):         # bound every execution
                        result = await execute(call.function.name, args)
                except TimeoutError:
                    result = "tool timed out after 10s"
                except ToolError as exc:
                    result = f"tool error: {exc}"
            messages.append(tool_message(call.id, result))  # step 6: append result
    raise MaxRoundsExceeded(max_rounds)                     # termination 2: budget
```

---

## Termination conditions

A loop without explicit termination conditions is an outage generator. This loop has exactly four:

1. **The model finishes** — reply carries content with no `tool_calls`. Normal exit.
2. **Round budget exhausted** — `max_rounds` reached (5 in the Season 01 default). Exit with the best partial answer *and the reason*, never silently.
3. **Token budget exhausted** — the context-budget check (architecture/04) fails before a round can be assembled. Exit with an explicit budget error.
4. **Unrecoverable transport failure** — Ollama is unreachable and retries (bounded, with backoff) are spent. Exit with a diagnosable error.

Everything else — invalid arguments, tool failures, timeouts — is **not** termination. It is information fed back to the model on the next round.

---

## Error paths, precisely

| Failure | Where | Handling | Why this way |
|---|---|---|---|
| Malformed JSON in tool arguments | Step 4 | Pydantic `ValidationError` message appended as the tool result | The model can see and repair its own mistake — cheaper than aborting |
| Unknown tool name | Step 4/5 | Error tool result: `"unknown tool"` | Names are model output; treat them as untrusted input |
| Tool execution raises | Step 5 | Error text as the tool result (exception detail capped) | Keeps the loop alive; the model may route around a failing host |
| Tool timeout | Step 5 | `asyncio.timeout` → "tool timed out" result | One hung `host_metrics` must never hang the assistant |
| Oversized tool result | Step 5/6 | Truncate at the tool boundary (output cap) | Protects the token budget (architecture/04) |
| Validation repeatedly fails | Step 4, repeated | Counted per tool; after N attempts, error result and continue | A model stuck re-sending bad JSON must not spin the loop |

Two design invariants hold throughout: **error messages are data for the model, not control-flow exceptions in the loop**, and **every tool result — success or failure — is bounded in size before it enters the history**.

---

## Safety rails (Season 01's deliberate constraints)

The Ops Assistant is read-only by construction, and the constraints generalize:

- **Tool allowlist.** The loop dispatches only over the registered `ARG_MODELS`/handlers — an allowlist, not a lookup-anything registry. `execute` cannot reach anything the allowlist does not name.
- **Read-only tools.** `parse_log_file`, `service_status`, `host_metrics` parse and inspect; they never mutate. The model cannot request a write because no write exists to request.
- **Bounded execution.** Timeouts, output caps, round budgets, concurrency caps (semaphore) — every unbounded dimension is a future incident.
- **No shell, no eval.** Tools are typed functions taking pydantic-validated arguments, not stringly-typed commands.

Season 04 turns each of these into threat-model entries (prompt injection asking for nonexistent tools, tool-result poisoning, resource exhaustion); Season 10 hardens them into production controls. The rails are load-bearing from day one.

---

## Where this is reused later

| Season | Reuse |
|---|---|
| **02 — MCP Architecture** | The `tools` array is what `tools/list` serves; a tool call crossing the wire is a `tools/call` JSON-RPC request — this loop, viewed from the protocol side (`architecture/02`). |
| **05 — Agentic AI Fundamentals** | **This loop is the seed of the agent loop.** Planning, memory, and reflection wrap it; the termination conditions become the agent's stop policy. |
| **08 — MCP + Agents** | **This loop is the seed of MCP tool integration.** Step 5's local `execute` becomes a JSON-RPC `tools/call` to a remote MCP server; the loop's shape is unchanged. |
| **09 — Multi-Agent Systems** | One agent's "tool" is another agent — step 5 delegates instead of executing; error feedback across agent boundaries. |
| **10 — Production** | Loop observability (rounds, failures, latency), retry policy, tool-call audit trails, degraded-mode termination. |

---

*Companion lessons: `lessons/01-14-function-calling-structured-outputs-tool-use.md` (build it), `lessons/01-02-json-and-json-schema.md` (the schemas in the `tools` array), `lessons/01-13-llm-inference-engineering.md` (the model call). Project: `season-project/ops-assistant/`. Sources: `references/official-sources.md`.*
