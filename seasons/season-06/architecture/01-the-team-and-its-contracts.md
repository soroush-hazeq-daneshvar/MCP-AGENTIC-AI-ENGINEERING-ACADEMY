# Season 06 Architecture — 01: The Team, Its Contracts, and the Delegation Graph

> Season 06 architecture reference · Companion lessons: 06-01 (the decision and the topologies), 06-02 (the supervisor), 06-03 (the channel) · Season 05 anchor: the single-agent runtime this chapter multiplies

## 1. What this document fixes

The single agent of Season 05 is a loop with gates. The multi-agent system of Season 06 is a **protocol**: a set of typed contracts at the seams between reasoners, each with its failure modes and its controls. This document is the reference for the *system-level* shapes — the delegation graph, the envelope families, the token partition — the way Season 05's architecture references fixed the loop and its termination ladder. It is the design document the season's exercise 06-01 produces, stated once, canonically.

## 2. The delegation graph

The system's real control flow. Nodes are agents; edges are delegations, each carrying a typed envelope. Two properties are invariant:

- **The graph is explicit.** It exists in the roster (who may be delegated to), the plan (who is delegated to, this run), and the audit (who was, with what result). An edge that exists in none of these three places cannot execute — the roster is the allowlist, the plan is the authorization, the chain is the record.
- **The graph is bounded.** `max_children` and `max_depth` are schema constraints (06-06); the plan's fan-out and the tree's depth are bounded *structurally*, and the budget's conservation runs along the same edges (the grant flows down, the receipt flows up).

The graph's shape distinguishes the season's two build modes: a closed graph (the same shape for every goal) is a workflow and must be built as one (fixed code paths, full auditability); an open graph (content-dependent) is the multi-agent system — and the protocol tax is paid on the open edges only.

## 3. The envelope families

Three envelope families carry everything that crosses a seam. All are pydantic models, all are validated at their dispatch points, and all append to the audit chain.

### 3.1 The delegation envelope (06-02)

`delegation_id`, `to`, `sub_goal` (verifiable-verb, ≤300 chars), `budget_grant`, `authority_grant`, `deadline_ms`, `context` (selected facts, never the transcript), `retries` (≤1), `predecessor` (the retry link), `depends_on` (the sibling DAG). The result envelope answers symmetrically: `status`, `finding` (typed, declared at planning time), `confidence`, `cost_tokens` (the receipt), `artifacts`, `notes` (bounded).

The two **grants** — budget and authority — are *intent*, never capability: the specialist's token remains the hard boundary (§4). The task lifecycle (working → terminal; `input_required` for the HITL surface; terminal never reopens) is the MCP Tasks study, hand-rolled.

### 3.2 The message envelope (06-03)

`message_id`, `act` (INFORM/REQUEST/QUERY/DELEGATE/SUBSCRIBE/ESCALATE/REPLY/REFUSE), `sender` (overwritten by the dispatcher — resolution, never claim), `recipient`, `correlation_id`/`in_reply_to` (the causal tree), `deadline_ms` (for REQUEST/QUERY), `payload` (typed per act; INFORM requires evidence; REFUSE requires a reason). The mailbox is bounded with backpressure; the pending table enforces the QUERY/REQUEST obligations (a silent peer becomes a typed REFUSE).

The **handoff** is a special payload pair: the `HandoffBrief` (goal verbatim, established facts — marked, selected; open questions; the budget ledger; artifacts) and the `HandoffReceipt` (goal as understood, facts relied on, first action, budget ack) with the `diff_handoff` detector: phantom facts and goal drift surface *before* the successor's first action.

### 3.3 The board entry (06-04)

`entry_id`, `slot` (the schema's fact-kind vocabulary), `claim`, `evidence` (mandatory marks), `confidence`, `asserted_by` (resolved), `supersedes` (the lineage link), `retracted` (never deleted). The board's write protocol: schema → ownership → lock (no awaits inside) → append → chain. The current view is a pure fold; the reads are budgeted projections (newest-first, marks intact).

## 4. The token partition

Four agents, four tokens, scopes disjoint by role:

| Agent | Scopes | The write path |
|---|---|---|
| supervisor | *(none)* | structurally impossible (the prohibition) |
| diagnostics | `fleet:read` | never |
| remediation | `fleet:read`, `fleet:write` | only behind the per-delegation approval gate |
| reporting | `fleet:read` | never |

Three rules are invariant: **scope never flows with delegation** (the grant is intent; the token is the boundary — the three-layer refusal: envelope validator → view → pool/gate); **the pool builds `_meta`** (agents submit `(tool, args)`; the pool attaches the caller's identity and scopes from its token — the payload is data, the resolution is authority); **the visibility filter matches the token** (what the token cannot do, the prompt cannot offer — the registry views are scope-class-filtered at build time).

## 5. The coordination substrates, and their split

**Messages for coordination, the board for facts.** The messages carry obligations (requests, queries, delegation intent — point-to-point, "who asked what of whom" auditable from the causal tree); the board carries the shared picture (one entry, one lineage, every reader current). The split's economics: messages alone for facts pay fan-out, redundancy, and cache drift; the board centralizes but *inherits shared state's whole bill* — the schema, the lock, the scheduler, the projections, the ownership, the livelock guard. Deploy both; pay the board's bill only for facts.

The third substrate, **memory** (06-07), underlies both: the episodic stream and the semantic store feed every agent's working context by *retrieval* (recency × importance × relevance), with consolidation (cited insights only) closing the loop from runs to knowledge.

## 6. The system-level failure map

The Cemri taxonomy (arXiv 2503.13657), mapped to the controls this document's shapes carry:

| Category | The failure shape | The contract that prevents it |
|---|---|---|
| Specification / system design | the vague delegation; the unbounded plan; the unowned slot | the sub-goal validator (06-02); the tree's schema bounds (06-06); the slot ownership policy (06-04) |
| Inter-agent misalignment | the phantom fact; the stale picture; the drifted goal | the handoff receipt's diff (06-03); the board's lineage + projections (06-04); the memory's orphan rule (06-07) |
| Task verification | the unmeasured answer; the unauditable action | the typed fold (06-02/06); the two-record doctrine (06-05/06-10) |

## 7. The reference shapes (one diagram)

```
                    ┌──────────────────────────────┐
                    │  the supervisor (scopes: ∅)  │
                    │  decompose · delegate · fold  │
                    └───────┬──────────────┬────────┘
                 envelopes  │              │  the board (facts)
                 (the acts)  ▼              ▼
        ┌──────────────────────────────────────────────┐
        │  the specialists: each a complete S05 agent  │
        │  behind its mailbox · view · board · pool     │
        └───────┬──────────────────────────────────────┘
                ▼
        ┌──────────────────────────────────────────────┐
        │  the team fleet layer (one pool, tokens,     │
        │  the aggregate limiter, the shared cache)   │
        └───────┬──────────────────────────────────────┘
                ▼
           the fleet (S03/04 servers, their own scopes,
           their own audit — the independent record)
```

Every arrow is a typed contract from §3; every crossing is audited on both sides (§4); the memory underlies all of it. The remaining architecture references fix the moving parts in detail: 02 the loop and its termination ladder; 03 the control stack per agent and per team; 04 the budget's arithmetic from working memory to the plan tree.
