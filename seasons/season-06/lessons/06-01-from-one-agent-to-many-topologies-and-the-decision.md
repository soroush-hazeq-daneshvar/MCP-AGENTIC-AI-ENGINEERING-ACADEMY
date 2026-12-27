# Chapter 06-01 — From One Agent to Many: Topologies and the Decision

```yaml
chapter_code: "06-01"
title: "From One Agent to Many: Topologies and the Decision"
season: "Season 06 — Advanced Agent Architectures"
estimated_time: "4–5 hours"
prerequisites:
  - "Season 05 complete (the single agent: the loop, the gates, the budgets — the thing this season multiplies)"
  - "Season 05 lesson 05-01 (the application/agent distinction — this chapter extends it one level up)"
  - "Season 05 season project — the Infrastructure Agent (the runtime this season scales out)"
  - "Season 04 lessons 04-05, 04-08 (the action boundary, the write gate — the controls every agent in a system still needs)"
runtime: "Python 3.12, httpx against the Ollama HTTP API, pydantic v2, pytest; no agent frameworks"
exercise_file: "exercises/exercise-06-01.md"
quiz_file: "assessments/season-06/quizzes/quiz-06-01.md"
doc_verification_date: "2026-12-27"
```

## 1. Chapter Introduction

Season 05 ended with one agent that works: a loop with typed contracts, gates that bound its authority, budgets that bound its context, and an audit chain that reconstructs every decision it made. It is a complete, honest, production-shaped piece of engineering. So the obvious question is: why not two? Why not a diagnostics agent, a remediation agent, a reporting agent — each with its own prompt, its own scopes, its own loop — talking to each other and covering more ground than any single context window could?

This chapter is the decision chapter. Before any topology is built, you will learn to ask the only question that matters at the whiteboard: **does this task have a decomposition that is real, or is "multi-agent" a way to escape a problem you have not diagnosed?** The industry default — visible in every framework demo and most production postmortems — is to add agents the way teams add meetings: because coordination *feels* like progress. The failure research is unambiguous. *Why Do Multi-Agent LLM Systems Fail?* (Cemri et al., arXiv 2503.13657) taxonomizes 150+ failure points across real systems into three root-cause categories, and the largest is not "the model was not smart enough" — it is **specification and system design**: the coordination was specified as vibes, not as contracts. Multi-agent systems fail at the seams between agents, not inside them.

So the chapter builds the decision as an engineer's test. First: the honest inventory of what a second agent actually buys you (context isolation, prompt specialization, parallelism, independent verification, blast-radius partitioning) and what it costs (a communication protocol you must now design, N budgets to manage, an attack surface that now includes your own agents, and the compounding of errors across boundaries). Second: the topology taxonomy — supervisor, pipeline, peer-to-peer, hierarchical, blackboard — each as a control-flow claim you can draw on one diagram, with its canonical coordination failure attached. Third: the determinism escalation of Season 05-01, restated for systems: enumerate the *delegation graph*; if the graph is closed at development time, you have a workflow, not a multi-agent system — and that is often the better engineering.

The chapter closes by auditing the Season 05 project as the seed: the Infrastructure Agent is already two cooperating components in one process (the runtime and the fleet bridge), and the step from there to two agents is a protocol, not a miracle. That protocol is the rest of the season.

## 2. Learning Objectives

After completing this chapter you can:

1. State the single-agent/multi-agent distinction as a control-flow claim: multi-agent begins when a *second* reasoner's output can select actions, and the two reasoners' coordination is itself specified code.
2. Name the four things a second agent genuinely buys (context isolation, prompt specialization, parallelism, independent verification) and the four costs (protocol design, N budgets, expanded attack surface, error compounding) — and test a proposed system against both lists.
3. Draw the five canonical topologies — supervisor, pipeline, peer-to-peer, hierarchical, blackboard — as control-flow diagrams with the coordination contract each *requires*, and attach each topology's canonical failure mode.
4. Apply the workflow-vs-system test: enumerate the delegation graph; a closed graph is Anthropic's "workflow" (orchestrated through predefined code paths) and should be built as one; an open graph is a multi-agent system and must pay the protocol tax.
5. Map the Cemri failure taxonomy's three categories (specification/system design, inter-agent misalignment, task verification) to concrete controls you will build in this season.
6. Defend the anti-pattern list: agent-as-microservice-by-default, the prompt-split "team", the orchestrated demo topology that cannot carry load, and multi-agent as a fix for a context-budget problem.
7. Scope the season project (the Fleet Incident Response Team) from the decision test: which decompositions are real, which agents exist, and what coordination contract they will share.

## 3. Prerequisites

- **Season 05 complete** — especially lesson 05-01 (the application/agent line) and the season project (the Infrastructure Agent: `seasons/season-05/season-project/infrastructure-agent/`). This season assumes you can build, gate, budget, and audit a single agent from scratch.
- **Season 05 lesson 05-08** (the failure-mode catalog and the battery discipline): the per-agent controls this season replicates per agent.
- **Season 04 lessons 04-05, 04-08** (the action boundary; the write gate and audit chain): the security floor every agent in a system inherits unchanged.
- **Environment**: Python 3.12, `httpx`, `pydantic` v2, `pytest`. This chapter has no lab; its material is exercised in `exercises/exercise-06-01.md` and carried into every later chapter.

## 4. Theory: Detailed Explanation

### 4.1 What "multi-agent" must mean, precisely

Season 05-01 drew the line between an application and an agent: who owns the branch. In an application, your code enumerates every branch; in an agent, the model's output selects the next action inside your loop. Extend the same test one level up:

> **Single-agent system**: one reasoner's output selects actions. The runtime, the gates, the budget, and the audit all bound one model's choices. The Infrastructure Agent is this.

> **Multi-agent system**: two or more reasoners exist, each with its own loop and bounds, and the *coordination between them* — who may call whom, with what payload, under what authority — is itself specified code. The system's control flow is no longer the branch inside one loop; it is the delegation graph across loops.

Two clarifications keep the definition honest:

- **Two prompts is not two agents.** A pipeline that runs prompt A then prompt B — with your code carrying the output between them — is Anthropic's *workflow*: "systems where LLMs and tools are orchestrated through predefined code paths" (*Building Effective Agents*, verified 2026-12-27). The prompts do not observe each other, cannot refuse each other, and select nothing about the flow. It is a multi-*call* application. It may be exactly the right engineering (§4.4), but calling it multi-agent obscures that no one is home.
- **One agent calling a tool is not multi-agent** — even when the tool is expensive, smart, or stateful. The fleet bridge of Season 05 is a protocol boundary, not a reasoner: it executes, it does not decide. The moment the *tool* contains a model whose output selects actions of its own — an agent exposed as a tool (the pattern the MCP Tasks extension formalizes, and the A2A protocol standardizes between opaque agents) — you have crossed the line. The line is: **does a second model's output select anything?**

### 4.2 What the second agent actually buys

The honest inventory. Each benefit is a design force, and each has a cheap alternative you must rule out first:

1. **Context isolation.** The strongest benefit. A diagnosis over 40 hosts does not fit one context window — not because the model is small but because the *transcript* grows linearly with the work while the window is fixed (Season 05-09's budget mathematics). Two agents give you two budgets: the diagnostics agent burns its window on logs, hands over a 400-token summary, and the coordinator never sees the logs at all. **Rule out first**: can the *same* budget goal be met by Season 05-09's strategies (compression, selective retention, deflation)? If the context fits one managed window, you do not need a second agent; you need a better budget policy.
2. **Prompt specialization.** A prompt that must diagnose *and* draft the customer-facing postmortem is mediocre at both; two prompts, each with its own system contract, beat one universal prompt — this is Anthropic's routing pattern at agent scale, and MetaGPT's core observation (arXiv 2308.00352): human teams specialize by *role*, and the role's SOP (standard operating procedure) is what makes the specialization composable. **Rule out first**: is this just a prompt-engineering problem — one agent, two tool descriptions? If the tools cleanly separate, try one agent first.
3. **Parallelism.** Independent subtasks run concurrently — three hosts checked at once, each iteration a fan-out (Season 05-04's governor, now across agents). Latency divides where the dependency graph allows. **Rule out first**: one agent fanning out tool calls in a batch already parallelizes I/O-bound work; you only need parallel *agents* when the subtasks have long serial reasoning phases.
4. **Independent verification.** The evaluator-optimizer shape: a second model that did not produce an answer checks it. Debate and voting (arXiv 2305.14325; the sampling-and-voting baseline of arXiv 2402.05120) are the same force. Verification by a *different* context is more robust than self-checking, which is known to be weak. **Rule out first**: is the check *deterministic*? A test suite, a schema, a lint — Season 01's `format=<schema>` — is stronger than any model's opinion and costs nothing.

Against these four, the costs:

1. **You must design a protocol.** Payload shapes, addressing, correlation, error semantics, timeouts — all of it is now your code (chapters 03, 04, 09). Bad protocols are the failure category Cemri et al. call *inter-agent misalignment*.
2. **N budgets, N loops, N failure modes.** Every agent needs its own cap, detector, and gate (Season 05-08), and the *system* needs a budget-of-budgets or one runaway agent starves the team.
3. **The attack surface includes your own agents.** A compromised or steered diagnostics agent now writes into the remediation agent's context — injection with a new delivery channel (chapter 10).
4. **Errors compound across boundaries.** The handoff is a lossy channel; the next chapter's summary compresses away exactly the detail a later step needed, and no single transcript shows the whole truth.

The decision is the sum: **a second agent is justified when at least one benefit on the left is load-bearing for the task AND the corresponding cheap alternative has been tried and measured insufficient.** Anything less is topology theater.

### 4.3 The five topologies, as control-flow claims

A topology is a claim about where the delegation decisions live. Draw each of these before building; if you cannot draw it, you do not have a design.

**1. Supervisor (hub-and-spoke).** One orchestrator decomposes the goal, delegates sub-tasks to specialist agents, aggregates their results. The delegation decisions live *entirely in the supervisor*; specialists never talk to each other. This is Anthropic's orchestrator-workers with agents as workers; it is MetaGPT's manager-employee shape; it is the season project's topology. **Required contract**: the delegation envelope (sub-goal, budget, authority) and the result envelope (finding, confidence, cost) — chapter 02. **Canonical failure**: the supervisor becomes the bottleneck and the single point of specification failure — every malformed delegation is the system's malformed delegation (Cemri's category 1, concentrated in one prompt).

**2. Pipeline (chain).** Agent A's verified output is agent B's input, along a fixed path. The delegation graph is *authored*, not discovered. **Required contract**: the output schema of each stage (the strongest possible: a typed artifact, validated before handoff — otherwise errors flow downhill). **Canonical failure**: no recovery path — a bad stage-1 output poisons everything downstream, and because the path is fixed, nothing downstream can *ask stage 1 what it meant*.

**3. Peer-to-peer (mesh).** Agents address each other directly as equals; there is no fixed center. **Required contract**: the richest — discovery (who exists: A2A's Agent Card, chapter 03), addressing, speech-act conventions, and deadlock/livelock freedom (a protocol proof, not a hope). **Canonical failure**: coordination collapse — infinite politeness loops ("I think you should handle it"), duplicated work, and the untraceable action: *who* decided, in the mesh, to restart the service? The audit chain must still answer that (Season 04-08, now a distributed-systems problem).

**4. Hierarchical (tree).** Recursion of supervisors: a root decomposes into sub-supervisors, which decompose further — the HTN shape (chapter 06). **Required contract**: budget inheritance (a sub-tree cannot spend more than its grant) and escalation paths that terminate at a human. **Canonical failure**: depth compounds error and latency — every level's summary loses detail, and the root answers from a summary of a summary of a summary.

**5. Blackboard.** No direct messages at all: agents read from and write to a shared, structured workspace; a control policy decides who works next. The classic architecture (Erman et al.'s Hearsay-II, 1980 — the *pattern's* lineage) revived for LLMs (arXiv 2507.01701; arXiv 2510.01285). **Required contract**: the schema of the board (the system's shared state type), locking/ownership rules, and the scheduler policy. **Canonical failure**: the board becomes an unmanaged context — everyone writes, nobody curates, and each agent's read is an unbounded slice (the Season 05-09 budget problem, now *shared*).

Every later chapter builds one of these contracts. The point of the taxonomy is not to pick one at random: **the topology is the first security and reliability decision you make**, because it determines which failures are possible at all.

### 4.4 The workflow-vs-system test (the determinism check, one level up)

Season 05-01's determinism check said: enumerate the control flow; if the enumeration closes at development time, build an application. The system-level version:

> **Enumerate the delegation graph.** List, for every goal the system must handle, which agent delegates to which, with what sub-goal. If the graph's *shape* is the same for every goal — every input follows the same authored path — you have a **workflow**: build it as one, with your code holding every handoff, and get the predictability, testability, and auditability of fixed code paths. If the graph's shape *depends on the content* — the decomposition, the routing, or the termination is discovered at runtime — you have a **multi-agent system**: pay the protocol tax deliberately, on the specific edges that are actually open.

The test is not a hierarchy of sophistication. Anthropic's engineering guidance (verified 2026-12-27) is blunt: "find the simplest solution possible, and only increase complexity when needed"; workflows "offer predictability and consistency for well-defined tasks", agents "where flexibility and model-driven decision-making is needed at scale". A workflow is not a lesser multi-agent system; it is often the *correct* system, and it is dramatically cheaper to make reliable. The most common production mistake this season exists to prevent is paying the multi-agent tax on all edges because the demo needed it open on one.

### 4.5 The failure taxonomy, mapped to this season's controls

*Why Do Multi-Agent LLM Systems Fail?* (Cemri et al., arXiv 2503.13657 — 150+ failure points across real frameworks, clustered): the three root-cause categories, and where this season answers each:

1. **Specification and system design** (the largest): under-specified roles, ambiguous delegation, missing termination conditions, no budget policy for the team. → **Controls**: the typed envelopes and role contracts (03), the delegation budget (02), the planning layer (06), and this chapter's decision test.
2. **Inter-agent misalignment**: agents that disagree about the goal or the shared state; formats that do not round-trip; handoffs that drop context. → **Controls**: the blackboard's single source of truth (04), the consensus protocols (08), the handoff contract (03), and the eval harness (09) that measures information loss across seams.
3. **Task verification**: no one checks the work; the system *reports* success. → **Controls**: independent verification agents (08), the deterministic battery (10), and the grading of the delegation graph itself (09).

The season is, in effect, a controls catalogue for this taxonomy. Keep the mapping in mind in every chapter: a pattern without the failure it prevents is decoration.

### 4.6 The seed audit: from the Infrastructure Agent to the team

Audit the Season 05 project as the starting point. It is already more than one actor: the `AgentRuntime` (the reasoner loop) and the `McpBridge` (the raw-JSON-RPC client) are separate components with a typed contract (`ToolCallResult`), and the `FleetSimulator` is an independent "environment" with its own scopes. But it is one agent: one reasoner selects every action; the bridge executes and never decides.

The step to the Fleet Incident Response Team is therefore not mystical:

- The **supervisor** is a reasoner whose "tools" include three specialist agents (the MCP Tasks shape — a delegation returns a task handle, and the handle resolves to a result envelope; chapter 02 builds it raw).
- Each **specialist** is a Season 05-shaped agent: its own loop, its own ScriptedReasoner (scripted per role in tests), its own gates and budgets — with scopes partitioned so only remediation can write, behind the approval gate (04, 05, 10).
- The **coordination** is typed envelopes over in-process mailboxes (03) and a shared blackboard for incident state (04) — raw Python, no framework, exactly the Season 02 method applied at the new boundary.
- The **eval harness** (09) scores the team on the fleet's incident scenarios: task success, trajectory quality, cost, and the delegation graph's shape; the **security battery** (10) injects the failures from the taxonomy and asserts the controls.

Everything is already in your hands from Seasons 01–05. What is new is the *protocol* — and that is what "advanced agent architectures" means: not bigger models, but engineered seams.

## 5. Fundamental Concepts

- **Multi-agent system** — two or more reasoners, each with its own loop and bounds, whose coordination is itself specified code.
- **Delegation graph** — the directed graph of who may delegate what to whom; the system's real control flow. Closed graph ⇒ workflow; open graph ⇒ multi-agent system.
- **Workflow** — orchestrated LLM calls through predefined code paths (Anthropic's category); the predictable, cheaper sibling that must be ruled out first.
- **Topology** — a claim about where delegation decisions live: supervisor, pipeline, peer-to-peer, hierarchical, blackboard.
- **The four buys** — context isolation, prompt specialization, parallelism, independent verification.
- **The four costs** — protocol design, N budgets, expanded attack surface, error compounding.
- **The failure taxonomy** — specification/system design, inter-agent misalignment, task verification (Cemri et al.).
- **Blast-radius partitioning** — dividing scopes across agents so a compromised agent still cannot write (the Season 04 floor, made structural by decomposition).

## 6. Technical Architecture

The chapter's architecture artifact is not code; it is the **system design document** the exercise produces. Its sections:

```
System Design Document (the deliverable of exercise-06-01)
├── 1. The task decomposition
│     └── for each sub-task: could one agent do it? (if yes everywhere: stop — workflow)
├── 2. The delegation graph
│     └── nodes = agents; edges = delegations, labeled with payload + authority
├── 3. The topology choice, justified against §4.3's failure modes
├── 4. The per-agent contract (role, tools, scopes, budget, termination)
├── 5. The coordination contract (envelope shapes → chapters 02–04)
├── 6. The security floor (per-agent gates + the delegation attack surface → chapter 10)
└── 7. The evaluation plan (what "the team worked" means, measured → chapter 09)
```

## 7. Internal Execution Details

No new runtime internals in this chapter — but two facts about the season's implementation stance, established now and binding later:

1. **Everything is in-process until chapter 11.** The mailboxes, blackboard, and delegation calls are raw Python objects with async boundaries — the same method as Season 05's `FleetSimulator`: build the *contract* first, the process boundary second. This keeps every lab offline and deterministic, and it keeps the protocol honest (a shape that only works because both sides share a heap is not a protocol — the exercise for 06-03 makes you find them).
2. **The ScriptedReasoner scales by role.** Each agent in a test gets its own scripted reasoner with its own canned script; the *system's* script is the product of the per-agent scripts plus the coordination code. Deterministic composition: same scripts, same run, byte for byte.

## 8. Diagrams

### 8.1 The decision tree

```
                       ┌──────────────────────────────┐
                       │   Does the task need > 1     │
                       │   reasoner's decisions?     │
                       └──────────────┬───────────────┘
                     no (deterministic│enumerable flow)
                  ┌───────────────────┴────────────────────┐
                  ▼                                        ▼
        BUILD A WORKFLOW                    ┌──────────────────────────────┐
        (your code holds every              │ Does one agent fit, with a   │
         handoff; fixed paths;              │ managed budget + fan-out?    │
         full auditability)                 └──────────────┬───────────────┘
                                            no (context > 1 window that
                                                compression cannot bridge;
                                             OR independent verification
                                                is load-bearing)
                                           ┌────────────────┴───────────────┐
                                           ▼                                ▼
                                  ONE AGENT (S05)              BUILD THE MULTI-AGENT SYSTEM
                                  + 05-09 strategies           (this season: pick the topology,
                                   measured                       design the contracts,
                                   insufficient                   budget the team,
                                   → this branch)                  battery the seams)
```

### 8.2 The five topologies (the canonical diagrams)

```
SUPERVISOR                    PIPELINE                 PEER-TO-PEER
 ┌──────────┐                 A ──► B ──► C           A ◄──► B
 │supervisor│──delegate──┐    (fixed path,            │ ╲  ╱ │
 └────▲─────┘            │     typed artifacts)      │  ╳   │
      │aggregate         ▼                           │ ╱  ╲ │
 ┌────┴────┬────────┬────┴┐                          C ◄──► D
 │special- │special- │special-                     (no center; discovery +
 │ist A    │ist B    │ist C                        deadlock freedom are hard)
 └─────────┴─────────┴───────
 (one brain; specialists mute)

HIERARCHICAL                             BLACKBOARD
     ┌────────┐                          ┌────────────────┐
     │ root   │                          │  the BOARD     │
     └───┬──┬─┘                          │ (typed, locked) │
   ┌─────┘  └─────┐                        └───┬─────┬────┬┘
   ▼              ▼              write ────────┘     │     └────── read
┌──────┐      ┌──────┐             ▼                ▼            ▼
│sub-  │─…    │sub-  │         ┌──────┐        ┌──────┐     ┌──────┐
│sup 1 │      │sup 2 │         │ A    │        │ B    │     │ ctrl  │
└──────┘      └──────┘         └──────┘        └──────┘     │policy │
(recursion of supervisors;                (no direct messages; a scheduler
 budget inheritance + escalation                             │ decides who works next)
 are the contracts)                                          └──────┘
```

### 8.3 The delegation graph, closed vs open

```
CLOSED (workflow):             OPEN (multi-agent system):
  goal                            goal: "diagnose payment-service"
   ├── A ──► B ──► C              ├── supervisor
   │    (every goal                │   ├── ► diagnostics  (if logs needed)
   │     follows this)             │   ├── ► remediation   (IF failed AND
   │                               │   │                    approved — a
   └── the path is code            │   │                    content-dependent
                                    │   └── ► reporting    (always)
                                    └── which edges fire, and in what
                                        order, depends on the observations
```

## 9. Code Examples

No runnable lab for this chapter; two minimal code artifacts anchor the definitions. Both are extended by the exercises and reused by every later chapter.

### 9.1 The topology as data (the claim you can assert on)

```python
"""topology.py — a multi-agent system's shape, as data you can test.

The topology is not a mood; it is a graph with contracts on its edges.
The exercise makes you serialize it and assert on it.
"""
from __future__ import annotations

from enum import Enum
from typing import Any

from pydantic import BaseModel, Field


class TopologyKind(str, Enum):
    SUPERVISOR = "supervisor"
    PIPELINE = "pipeline"
    PEER_TO_PEER = "peer_to_peer"
    HIERARCHICAL = "hierarchical"
    BLACKBOARD = "blackboard"


class AgentSpec(BaseModel):
    """One agent of the system: role, authority, and bounds — the
    per-agent contract of §4.3. Everything here is assertable."""

    name: str
    role: str = Field(description="The SOP the agent runs (its system prompt's contract).")
    tools: tuple[str, ...] = Field(default=(), description="The allowlist.")
    scopes: tuple[str, ...] = Field(default=(), description="Season 04 scopes on its token.")
    max_iterations: int = Field(default=8, ge=1, le=64)
    context_token_budget: int = Field(default=4_000, ge=256)
    can_delegate_to: tuple[str, ...] = Field(default=(), description="The delegation graph, one row per agent.")


class SystemSpec(BaseModel):
    """The whole system: the delegation graph plus the coordination kind."""

    name: str
    kind: TopologyKind
    agents: dict[str, AgentSpec]
    shared_state_schema: str | None = Field(
        default=None,
        description="The blackboard's type name, if the topology shares state (chapter 04).",
    )

    def delegation_edges(self) -> list[tuple[str, str]]:
        """The graph: (from, to) pairs. Assert on this in tests."""
        return [
            (name, target)
            for name, spec in self.agents.items()
            for target in spec.can_delegate_to
        ]

    def is_closed(self) -> bool | None:
        """The workflow-vs-system test, one probe: True if the graph is a
        DAG with a single fixed path (a workflow shape); False if branching
        depends on content; None if the spec is degenerate. The full test
        is the exercise's, not this cheap structural probe."""
        if not self.agents:
            return None
        edges = self.delegation_edges()
        # a pipeline is closed: every node has ≤ 1 outgoing edge and the
        # graph is a chain — a probe, not the full content-dependence check
        out_degree = {name: 0 for name in self.agents}
        for _src, dst in edges:
            if dst not in self.agents:
                raise ValueError(f"edge to unknown agent {dst!r}")
            out_degree[_src] += 1
        return all(degree <= 1 for degree in out_degree.values())
```

### 9.2 The decision test as a checklist (the runbook)

```python
"""decision.py — the four-buys/four-costs test, as a runbook script.

Usage: run it before proposing a multi-agent system. It does not decide
for you; it forces the honest enumeration.
"""
from __future__ import annotations

BUYS = {
    "context_isolation": "the transcript does not fit one managed window, "
                         "measured, after 05-09 strategies",
    "prompt_specialization": "the SOPs conflict in one prompt, demonstrated",
    "parallelism": "independent serial-reasoning subtasks exist",
    "independent_verification": "a *model* must check a model's open-ended "
                                "output (no deterministic check exists)",
}

COSTS = {
    "protocol_design": "envelopes, addressing, correlation, error semantics — "
                       "your code, chapters 03–04",
    "n_budgets": "caps, detectors, gates per agent + a team budget",
    "attack_surface": "injection via agent-to-agent channels — chapter 10",
    "error_compounding": "handoff loss across every seam — measured in 09",
}


def justify(proposal: dict[str, str]) -> tuple[bool, str]:
    """Check that at least one buy is load-bearing and its cheap
    alternative was tried. `proposal` maps buy-name → why-it-applies."""
    load_bearing = [name for name in proposal if name in BUYS]
    if not load_bearing:
        return False, ("no benefit from the four buys applies — build the "
                       "workflow / single agent instead")
    for name in load_bearing:
        if "measured" not in proposal[name] and "demonstrated" not in proposal[name]:
            return False, (f"{name}: claimed without measurement — apply the "
                           "cheap alternative first and measure")
    return True, f"justified by: {', '.join(load_bearing)}"
```

## 10. Practical Engineering Scenarios

1. **The 40-host diagnosis.** The on-call asks "why is checkout slow?" across 40 hosts. Determinism check: enumeration does not close — which hosts to pull depends on the first observations. One agent *with fan-out* covers it: the tools parallelize, the budget manager compresses. Multi-agent verdict: **no** — the cheap alternative works; a second agent would only move the logs into a second window without adding a reasoner's decision.
2. **Diagnose → remediate → report.** Three SOPs with genuinely different contracts: the diagnosis's open-ended investigation, the remediation's approval-gated writes, the customer-facing report with its tone/format constraints. One prompt doing all three is measurably worse at each. Verdict: **supervisor topology, three specialists** — this is the season project, and the scoping exercise builds its SystemSpec.
3. **The tier-1 triage pipeline.** Every incident follows the same five authored steps — intake, classify, enrich, route, close — with the classification being the only model decision. Delegation graph closes ⇒ **workflow**: the router is a one-step agent (Season 05-01's boundary case) inside fixed code paths. Building a supervisor team here buys the protocol tax and loses auditability.
4. **The patch-verification loop.** A coding agent proposes a fix; the tests pass; but did the fix match the *intent*? Deterministic checks (tests) exist and are strong; the residual is open-ended ("is this the right fix for the issue?"), and self-check is weak. Verdict: **evaluator-optimizer pair** — a second agent with the issue text and the diff, no write scope on the repo, verdict as a typed artifact. The buy is independent verification, load-bearing because the deterministic check cannot cover intent.

## 11. Common Mistakes

- **Multi-agent as a context-budget fix.** The window overflows, so a second agent is added to "share the load" — without trying compression, selective retention, or deflation (05-09). The failure appears two chapters later as handoff loss: the summary that "solved" the budget dropped the detail the next step needed. The budget is a *policy* problem first; a topology problem only when measured so.
- **The prompt-split "team".** One codebase, five prompts, all called in fixed order — marketed as a "five-agent system". It is a workflow; call it one, and you get the testing and audit story right (your code holds every handoff, so every handoff is a breakpoint you can log).
- **Supervisor-as-god-object.** The decompose/aggregate logic, the domain knowledge, *and* the write authority all in one prompt. The specialists become expensive tool calls. Fix: the supervisor delegates *and nothing else*; it holds no fleet scopes at all (chapter 02's separation, chapter 10's escalation defense).
- **Choosing the topology from the demo.** Peer-to-peer meshes demo beautifully (agents "discussing!") and die in production: no scheduler, no deadlock freedom, no answer to "who decided?". Choose from the failure modes (§4.3), not the demo.
- **Skipping the design document.** Straight to code, coordination as vibes. Cemri category 1 is exactly this. The exercise's document is not bureaucracy; it is the first test of the system.

## 12. Security Implications

The attack surface of a multi-agent system is the single agent's surface *plus the delegation graph*. Three consequences, expanded in chapter 10:

1. **Injection gains inter-agent channels.** A hostile tool result can now steer not just one agent's next call but the *message it sends to another agent* — a delivery channel the single-agent defense stack never saw (04-05's provenance marks must now ride the envelopes; chapter 03).
2. **Delegation is a confused-deputy path.** If the supervisor holds `fleet:write` and delegates "restart the service" to a read-only specialist, the specialist's refusal is the control *working*; the design that lets scope flow across delegation edges *is* the vulnerability (the confused deputy, 04-06, at team scale — scope must never be inherited through delegation).
3. **Blast-radius partitioning is the win to design for.** Scopes divided across agents mean a fully compromised diagnostics agent still cannot write to the fleet: its token cannot, and no approval gate will ever see a legitimate request from it. Decomposition is a security control when — and only when — scopes are partitioned by the same cut.

## 13. Performance Considerations

- **The latency floor is the critical path, not the sum.** With parallelism, the team's latency is the longest dependency chain in the fired sub-graph; the supervisor's aggregation adds one round-trip of its own prefill. Measure the *trace*, not the agent count.
- **Each agent's cost is Season 05's cost model, summed.** N round-trips of growing prefill per agent; the handoff summaries are the only tokens that appear in two budgets — they are the protocol's tax rate (short summaries = cheap coordination, high loss; long = the reverse). The trade-off is measured in chapter 09's eval harness.
- **Concurrency is a budget, not a virtue.** The team's in-flight delegation cap is 05-04's governor at the new boundary: unbounded fan-out to specialists is a self-inflicted load spike on the same Ollama process (`OLLAMA_NUM_PARALLEL` is finite, Season 01).

## 14. Engineering Trade-offs

| Decision | Take the left when… | Take the right when… |
|---|---|---|
| Workflow vs multi-agent | the delegation graph is closed; predictability and auditability dominate | content-dependent decomposition/routing is the point |
| One agent + fan-out vs a team | the transcript fits a managed budget; one SOP suffices | context isolation or specialization is load-bearing, measured |
| Supervisor vs blackboard | the decomposition is natural to state as sub-goals | the work is opportunistic over shared state; agents are interchangeable readers/writers |
| Hierarchy depth 1 vs deeper | the task decomposes once cleanly | sub-tasks themselves need decomposition — and budget inheritance (06) is designed |
| Rich envelopes vs thin | handoff loss is provably expensive (09 measures it) | the payloads are big and the channel is trusted; thin + typed beats rich + vague |

## 15. Official References

- **Anthropic — Building Effective Agents** (engineering post, published 2024-12-19; fetched and verified 2026-12-27): the workflow/agent distinction, the workflow taxonomy (prompt chaining, routing, parallelization [sectioning/voting], orchestrator-workers, evaluator-optimizer), "find the simplest solution possible", the ACI/poka-yoke tool guidance. https://www.anthropic.com/engineering/building-effective-agents
- **Cemri et al., Why Do Multi-Agent LLM Systems Fail?** (arXiv 2503.13657, verified 2026-12-27): the 3-category, 150+-failure-point taxonomy that structures this season's controls. https://arxiv.org/abs/2503.13657
- **Hong et al., MetaGPT** (arXiv 2308.00352, verified 2026-12-27): roles + SOPs as the coordination contract. https://arxiv.org/abs/2308.00352
- **MCP spec, 2026-07-28 revision** (verified 2026-12-27): the Tasks extension (delegation as task handles) and tools (stateful tools via explicit handles) — the protocol primitives this season hand-rolls. https://modelcontextprotocol.io/specification/2026-07-28/server/tools · https://modelcontextprotocol.io/extensions/tasks/overview
- **A2A Protocol v1.0** (Linux Foundation; fetched and verified 2026-12-27): the inter-agent design study — Agent Cards, tasks, opaque agents, "MCP connects agents to tools; A2A connects agents to agents". https://a2a-protocol.org/latest/

## 16. Practical Exercises

The full set is in `exercises/exercise-06-01.md`: the System Design Document for the Fleet Incident Response Team (the season project scoped by this chapter's test), the closed-graph audit of a fixed triage pipeline, and the anti-pattern debugger (a "team" that is a workflow in disguise).

## 17. Knowledge Review

1. State the single/multi distinction as a control-flow claim (two sentences).
2. Name the four buys and the four costs. Why must each buy's cheap alternative be tried first?
3. Draw the five topologies with each one's required contract and canonical failure.
4. What does the delegation-graph enumeration decide? What does a closed graph imply about how you should build?
5. The Cemri taxonomy's three categories — and one control from this season for each.
6. Why is scope inheritance across delegation a vulnerability rather than a convenience?
7. When is a blackboard better than a supervisor, and what budget problem does the board inherit?

## 18. Chapter Examination

Section A (5 points each — choose one):

1. A team proposes: "five agents — intake, classify, enrich, solve, close — each a prompted role, invoked in that order by the orchestrator script." Under this chapter's definitions, what have they built, and what should they check before calling it multi-agent?
2. Which of the four buys is load-bearing in "diagnose → remediate → report", and why is its cheap alternative insufficient there?

Section B (15 points — write 4–8 sentences):

3. The delegation-graph test: state it, apply it to the 40-host diagnosis, and explain what changes in the *engineering* (not the marketing) when the answer is "workflow".

*(The full quiz for this chapter is `assessments/season-06/quizzes/quiz-06-01.md`; the key is in `answer-keys/`.)*
