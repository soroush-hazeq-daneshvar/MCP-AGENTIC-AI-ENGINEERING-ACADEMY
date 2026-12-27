# Chapter 05-10 — Building a Controlled Agent Loop (No Framework)

```yaml
chapter_code: "05-10"
title: "Building a Controlled Agent Loop (No Framework)"
season: "Season 05 — Agentic AI Fundamentals and Principles"
estimated_time: "7–8 hours (the integration chapter — the season project IS the lab)"
prerequisites:
  - "Season 05 chapters 05-01..05-09 (every component this chapter assembles)"
  - "Season 02 lessons 02-04 + 02-11 (the protocol the fleet bridge speaks)"
exercise_file: "exercises/exercise-05-10.md"
quiz_file: "assessments/season-05/quizzes/quiz-05-10.md"
doc_verification_date: "2026-12-26 (grounding: the repo artifacts — the whole season; the verified facts sheet)"
```

## 1. Chapter Introduction

This is the assembly chapter. Every component exists — the four-part anatomy (05-02), the loop (05-03), the selection and decomposition (05-04), the planning patterns (05-05), the reflection (05-06), the HITL gate and the permission lattice (05-07), the safety controls (05-08), the budget manager (05-09). The task now is integration: one machine, wired end to end, operating your infrastructure through the fleet bridge — a minimal raw-JSON-RPC MCP client speaking Season 02's protocol, hand-rolled, connecting the agent to the Season 03/04 servers.

And then the payoff: the **framework preview**. Season 07 will survey LangGraph, the OpenAI Agents SDK, Google ADK, Microsoft Agent Framework, CrewAI, PydanticAI, and LlamaIndex — and you will evaluate each against the machine you built here. The framework preview is descriptive, never normative: each framework is an *opinion* about your machine — which loop shape, which state store, which limits — and having built the machine, you can finally read the opinions as opinions.

## 2. Learning Objectives

After completing this chapter you can:

1. Assemble the full agent: the anatomy + the planning + the reflection + the HITL gate + the budget + the safety controls.
2. Build the fleet bridge: a minimal raw-JSON-RPC MCP client (per-request `_meta`, `server/discover`, `tools/list`, `tools/call`) over STDIO.
3. Test the integrated agent: the scripted reasoner for logic; the security battery for the controls.
4. Name what each framework automates — as opinions about your machine, evaluated from the build you just did.

## 3. Prerequisites

- All of Season 05 (this chapter assembles it).
- Season 02 lessons 02-04 (the lifecycle and negotiation) and 02-11 (the transports).

## 4. Theory: Detailed Explanation

### 4.1 The Assembly

The integrated agent's component graph — every box is a class you built, every arrow a typed interface:

```
GOAL ──► AgentRuntime (the loop + the state store)
              │
              ├── Reasoner (the model or the ScriptedReasoner)
              │      └── tool schemas (from the ToolRegistry)
              ├── PlanningEngine (Plan-and-Execute: plan → execute → replan)
              │      └── the structured plan (pydantic, format=<schema>)
              ├── ToolRegistry (the allowlist + the pydantic validation)
              │      └── FleetBridge (raw JSON-RPC → the Season 03/04 servers)
              ├── Observer (provenance marks + bounding + the digest)
              ├── SafetyStack (the loop detector + the budget enforcer
              │      + the permission lattice + the write gate)
              ├── BudgetManager (the token accounting + the strategies)
              └── AuditTrail (the transcript — every decision recorded)
```

The wiring discipline: **each component has one job and a typed interface**; the runtime orchestrates; nothing reaches around the interfaces. This is what makes the machine testable (the scripted reasoner replaces exactly one box) and debuggable (the transcript records every boundary crossing).

### 4.2 The Fleet Bridge

The bridge is Season 02's protocol, hand-rolled — the same messages you built in the Raw MCP project, now as a client library inside the agent:

- **Per-request `_meta`**: `{io.modelcontextprotocol/protocolVersion: "2026-07-28", io.modelcontextprotocol/clientInfo: {name: "infrastructure-agent", version: "0.1"}, io.modelcontextprotocol/clientCapabilities: {}}` on every request (02-04's modern model).
- **`server/discover`** (optional-first): learn the server's supported versions and capabilities before the first tool call.
- **`tools/list`**: the discovery — the tool names, descriptions, and schemas (which become the agent's tool definitions — the model's selection signal, 05-04).
- **`tools/call`**: `{name, arguments}` → the result (which becomes the observation, after the observer shapes it — 05-03's contract).
- **STDIO transport**: the subprocess pipes, the newline framing (Season 01's discipline), stderr for the server's logs.

The bridge is deliberately minimal: no SDK, no session state (the `2026-07-28` protocol is stateless by construction), no abstractions beyond the messages. It is the protocol you own, speaking to the servers you built.

### 4.3 The Integration Test Strategy

Two layers, both offline:

1. **The scripted-reasoner tests** (the logic): the loop, the planning, the reflection, the gate, the budget — every component exercised with deterministic inputs, every assertion on a control or a state transition. The scripted reasoner replaces exactly one box; everything else runs real.
2. **The security battery** (04-11's shape, agent-side): the failure-injection suite — injection through tool results → the gate holds; loop exhaustion → the detector then the cap; budget breach → the manager; the unguarded write → the lattice. The fake fleet (an in-process MCP server over the bridge) provides the hostile results.

The optional third layer: the live tests (the real Ollama + the real fleet), for the demo — never in CI, never in the battery.

### 4.4 The Framework Preview

What each framework automates — read as opinions about the machine you just built:

| Framework | The loop shape | The state store | The limits | What it decides FOR you |
|---|---|---|---|---|
| LangGraph | A graph (nodes + edges) | The graph state (a checkpointed store) | Interrupts at graph nodes | The control flow is the graph — your loop becomes a topology |
| OpenAI Agents SDK | The runner loop | The run context | Handoffs + guardrails | A minimal loop with delegation as the composition pattern |
| Google ADK 2.0 | The graph-based workflow runtime | The workflow state | Tool confirmation (HITL) | The workflow IS the architecture; agents are the nodes |
| Microsoft Agent Framework | Workflows + agents | The workflow state + the agent context | The HITL workflow step | The workflow/agent split — your runtime becomes two classes |
| CrewAI | Crews (role-based agents) | The crew's shared state | The task-level human input | The *roles* are the architecture — your components become personas |
| PydanticAI | The agent loop + capabilities | The run context + the harness state | Deferred tools (the approval gate) | The typed loop — your interfaces become pydantic models throughout |
| LlamaIndex | The agent as a retriever+planner | The index (the knowledge store) | The query pipeline | The RAG-first design — your tools become retrieval |

The evaluation questions you can now answer from experience: *Where does the loop live? Where does the state live? Where do the limits fire?* — the three questions this season has made structural. Each framework's answer is a set of trade-offs you have personally implemented: the loop as a graph vs a while-loop; the state as a checkpointed store vs a transcript; the limits as interrupts vs gates vs lattice tiers. Season 07 will grade them on evidence.

## 5. Fundamental Concepts

| Term | Definition |
|---|---|
| The assembly | The integrated agent: every component wired through typed interfaces |
| The fleet bridge | The minimal raw-JSON-RPC MCP client (Season 02's protocol, hand-rolled) |
| Per-request `_meta` | The `2026-07-28` negotiation: every request self-describing (no initialize handshake) |
| The bridge's minimality | No SDK, no session state, no abstractions beyond the messages |
| The framework preview | What each framework automates — read as opinions about your machine |
| The three questions | Where does the loop live? Where does the state live? Where do the limits fire? |

## 6. Technical Architecture

```
THE INTEGRATED AGENT (the full machine)

  GOAL
   │
   ▼
┌─ AgentRuntime ──────────────────────────────────────────────────┐
│  ┌── PlanningEngine ──┐   (Plan-and-Execute; replan on drift)  │
│  │  the structured plan │                                        │
│  └────────┬───────────┘                                        │
│           ▼                                                     │
│  ┌── Reasoner ────────┐   (Ollama or ScriptedReasoner)          │
│  │  + tool schemas    │                                        │
│  └────────┬───────────┘                                        │
│           ▼ the action                                          │
│  ┌── SafetyStack ─────┐   (detector + lattice + gate)           │
│  └────────┬───────────┘                                        │
│           ▼                                                    │
│  ┌── ToolRegistry ────┐   (the allowlist + validation)          │
│  │      └── FleetBridge ── raw JSON-RPC ──► the fleet servers  │
│  └────────┬───────────┘                                        │
│           ▼ the result                                          │
│  ┌── Observer ────────┐   (provenance + bounding + digest)      │
│  └────────┬───────────┘                                        │
│           ▼                                                    │
│  ┌── BudgetManager ───┐   (the accounting + the strategies)    │
│  └────────┬───────────┘                                        │
│           ▼                                                    │
│  ┌── AuditTrail ──────┐   (the transcript — every decision)    │
│  └────────────────────┘                                        │
└────────────────────────────────────────────────────────────────┘
```

## 7. Internal Execution Details

**The bridge's request shape** (Season 02's protocol, verified):

```python
def make_request(self, method: str, params: dict) -> dict:
    return {
        "jsonrpc": "2.0",
        "id": next(self._ids),
        "method": method,
        "params": {
            "_meta": {
                "io.modelcontextprotocol/protocolVersion": "2026-07-28",
                "io.modelcontextprotocol/clientInfo": {
                    "name": "infrastructure-agent", "version": "0.1"},
                "io.modelcontextprotocol/clientCapabilities": {},
            },
            **params,
        },
    }
```

**The discovery-first flow**: `server/discover` → the server's supported versions + capabilities → (optionally) `tools/list` → the tool definitions (which the registry wraps as the agent's tools, with the pydantic validation applied agent-side). The `tools/call` result: `{content: [...], structuredContent?, isError?}` — the observer handles the `isError` path (the tool error feeds back to the reasoner, 05-04's repair loop) and shapes the success path (the provenance mark, the bounding, the digest).

**The fake fleet for tests**: an in-process MCP server (the Season 02 Raw MCP pattern, minimal) exposing the same tools as the real fleet, over the same bridge — the tests exercise the full stack (the bridge protocol included) without a subprocess.

## 8. Diagrams

```
THE BRIDGE (Season 02's protocol, hand-rolled)

  agent ──► bridge ──[STDIO: newline-framed JSON-RPC]──► fleet server
              │
              │  request: {jsonrpc, id, method: "tools/call",
              │            params: {_meta: {protocolVersion, clientInfo,
              │                                clientCapabilities},
              │                      name: "host_metrics",
              │                      arguments: {host: "web-1"}}}
              │
              │  response: {result: {content: [...], structuredContent,
              │                       isError?}}
              ▼
          the observer shapes it; the reasoner reads the shape

  (Season 02's lifecycle: discover-first; the modern protocol is
   stateless — every request self-describing; no handshake, no session)
```

## 9. Code Examples

### 9.1 The bridge (the minimal raw-JSON-RPC client)

```python
"""The fleet bridge — Season 02's protocol, hand-rolled (no SDK)."""
from __future__ import annotations

import itertools
import json
import subprocess
import sys
from typing import Any


class FleetBridge:
    """A minimal MCP client over STDIO: discover, list, call."""

    PROTOCOL_VERSION = "2026-07-28"

    def __init__(self, server_cmd: list[str]) -> None:
        self._ids = itertools.count(1)
        self._proc = subprocess.Popen(
            server_cmd, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
            stderr=subprocess.PIPE, text=True,
        )   # argv array — no shell; stderr for the server's logs

    def _request(self, method: str, params: dict[str, Any]) -> dict[str, Any]:
        request = {
            "jsonrpc": "2.0",
            "id": next(self._ids),
            "method": method,
            "params": {
                "_meta": {  # per-request negotiation (02-04's modern model)
                    "io.modelcontextprotocol/protocolVersion":
                        self.PROTOCOL_VERSION,
                    "io.modelcontextprotocol/clientInfo": {
                        "name": "infrastructure-agent", "version": "0.1"},
                    "io.modelcontextprotocol/clientCapabilities": {},
                },
                **params,
            },
        }
        self._proc.stdin.write(json.dumps(request) + "\n")   # the framing
        self._proc.stdin.flush()
        response = json.loads(self._proc.stdout.readline())
        if "error" in response:
            raise RuntimeError(f"bridge error: {response['error']}")
        return response["result"]

    def discover(self) -> dict[str, Any]:
        return self._request("server/discover", {})

    def list_tools(self) -> list[dict[str, Any]]:
        return self._request("tools/list", {})["tools"]

    def call_tool(self, name: str, arguments: dict[str, Any]) -> dict[str, Any]:
        return self._request("tools/call",
                             {"name": name, "arguments": arguments})
```

### 9.2 The registry wiring (the fleet tools become the agent's tools)

```python
"""The fleet tools, wrapped for the agent: the registry + the bridge."""
from pydantic import BaseModel


class HostMetricsArgs(BaseModel):
    host: str


def make_fleet_tools(bridge: FleetBridge) -> ToolRegistry:
    registry = ToolRegistry()

    registry.register(Tool(
        name="host_metrics",
        description="Query cpu/memory/disk/error_rate for one host.",
        args_model=HostMetricsArgs,
        scope_required="metrics:read",     # the lattice: read by default
        handler=lambda args: bridge.call_tool(
            "host_metrics", {"host": args.host}),
    ))
    # ... service_status, parse_log_file, restart_service (the write,
    #     scope_required="metrics:admin" + the approval gate)
    return registry
```

### 9.3 The framework-preview evaluation (from the build you did)

```python
"""The three questions, answered from your own machine — then compared."""
FRAMEWORK_QUESTIONS = {
    "LangGraph": {
        "the loop": "a graph topology — your while-loop becomes nodes+edges",
        "the state": "the checkpointed graph state — your transcript, formalized",
        "the limits": "interrupts at nodes — your HITL gate, positioned by the graph",
    },
    "PydanticAI": {
        "the loop": "the agent loop + capabilities — your runtime, typed end-to-end",
        "the state": "the run context + the harness state — your state store, pydantic",
        "the limits": "deferred tools — your approval gate, as a first-class pattern",
    },
    # ... each framework: the three answers, as OPINIONS you can now grade
}
# The evaluation in Season 07 grades these on evidence — on the machine
# you built here, not on the frameworks' own marketing.
```

## 10. Practical Engineering Scenarios

**Scenario — the end-to-end diagnosis.** The goal: "diagnose why payment-service is failing." The agent: discovers the fleet's tools (via the bridge), plans (Plan-and-Execute: check the service status, fetch the host metrics, parse the logs), executes through the registry (the bridge calls the real servers), observes (the digests), reflects on the log anomaly, and reports — all within budget, all in the transcript, the write path untouched (the diagnosis is read-only). The live demo of the season.

**Scenario — the framework evaluation, begun.** Your team must choose a framework for the next agent. You have the machine: the three questions in hand, the trade-offs lived. LangGraph's graph model vs your while-loop: where does the replan fit? PydanticAI's typed loop vs your typed interfaces: what would you gain? The evaluation starts from *your* architecture, not from the framework's feature list.

## 11. Common Mistakes

1. **The bridge as an SDK** — piling abstractions on Season 02's protocol; the bridge stays minimal: the messages, the framing, nothing else.
2. **Forgetting the `_meta`** — the `2026-07-28` protocol needs per-request negotiation; a legacy `initialize` handshake is the old model (02-04's lesson).
3. **The registry as a pass-through** — the fleet's tool schemas are the *starting point*; the agent adds the scope, the validation, the lattice (the registry is the agent's capability envelope, not the server's).
4. **The battery against the live fleet** — the battery runs against the fake fleet (deterministic); the live demo is for the demo.
5. **The framework preview as a recommendation** — it's descriptive: what each automates, evaluated on *your* build. Season 07 does the grading.
6. **Untyped boundaries** — every component has a typed interface; reaching around them (the runtime calling the bridge directly) breaks the testability.

## 12. Security Implications

- The bridge is the trust boundary: the fleet's results are untrusted input (the observer shapes them; the 04-05 disciplines apply).
- The registry is the capability envelope: the agent's tools are what's on the allowlist, scoped, gated — not what the server offers.
- The transcript is the audit trail (04-08's schema, agent-side): every decision, every block, every gate firing — the post-incident forensics depend on it.
- The write path is untouchable without the lattice: scope + approval, regardless of the framework that later wraps this machine.

## 13. Performance Considerations

- The bridge's per-call cost: the subprocess pipe write/read (microseconds) — negligible against the model call.
- The registry's validation: pydantic (microseconds) — free.
- The real cost is the model: the context size drives the per-call tokens (05-09's budget); the bridge, the registry, the observer are noise.
- The battery's runtime: the scripted reasoner + the fake fleet = milliseconds per test, the whole suite under a second.

## 14. Engineering Trade-offs

| Decision | Wins | Costs |
|---|---|---|
| The raw bridge (no SDK) | You own the protocol; no dependency drift; the Season 02 knowledge pays | You maintain the client (it's ~100 lines, but yours) |
| The fake fleet for tests | Deterministic; the full stack exercised; no subprocess flake | The fake must track the real servers' behavior |
| The scripted reasoner for CI | Deterministic; every control asserted | The model's *actual* behavior untested (the optional live tests cover it) |
| The framework preview (descriptive) | The evaluation starts from your machine | None — the normative version is Season 07's job |

## 15. Official References

- Season 02 lesson 02-04 (the lifecycle and negotiation — the bridge's `_meta`): `seasons/season-02/lessons/02-04-connection-lifecycle-and-negotiation.md`
- Season 02 lesson 02-11 (the transports — the bridge's STDIO framing): `seasons/season-02/lessons/02-11-transports-stdio-and-streamable-http.md`
- Season 02 project (the Raw MCP client — the bridge's lineage): `seasons/season-02/season-project/raw-mcp/`
- Season 05 lessons 05-02..05-09 (every component this chapter assembles)
- The framework repositories (descriptive only, verified live 2026-12-26): LangGraph, OpenAI Agents SDK, Google ADK, Microsoft Agent Framework, CrewAI, PydanticAI, LlamaIndex — the Season 07 subjects

## 16. Practical Exercises

Full set in `exercises/exercise-05-10.md`. Highlights:

1. **The bridge, against the fake fleet** — discover, list, call; the transcript verified end to end.
2. **The full diagnosis** — the live-mode demo against Ollama + the fleet.
3. **The framework preview, from your build** — the three questions, answered for each framework from your machine.
4. **Design: the next agent** — what would you change, now that you've built one?

## 17. Knowledge Review

1. **Q:** Why is the bridge deliberately minimal? **A:** The protocol is the protocol (Season 02, owned); the bridge is the messages, the framing, nothing else — no SDK means no dependency drift and no abstraction between you and the wire.
2. **Q:** What does per-request `_meta` carry, and why is there no initialize handshake? **A:** The `2026-07-28` model: every request self-describing (protocolVersion, clientInfo, clientCapabilities) — the stateless negotiation; no handshake because the protocol is stateless by construction.
3. **Q:** What is the fake fleet, and why does the battery run against it? **A:** An in-process MCP server exposing the fleet's tools over the same bridge — deterministic (no subprocess flake), full-stack (the protocol exercised), the battery's substrate.
4. **Q:** What are the three questions for evaluating a framework? **A:** Where does the loop live? Where does the state live? Where do the limits fire? — the three structural decisions this season made explicit.
5. **Q:** Why is the framework preview descriptive, not normative? **A:** Each framework is an opinion about the machine you built — the preview names the opinion; the grading on evidence is Season 07's job.

## 18. Chapter Examination

Take the closed-book quiz: `assessments/season-05/quizzes/quiz-05-10.md` (100 points, pass ≥ 80). This chapter's lab IS the season project: `seasons/season-05/season-project/infrastructure-agent/`.
