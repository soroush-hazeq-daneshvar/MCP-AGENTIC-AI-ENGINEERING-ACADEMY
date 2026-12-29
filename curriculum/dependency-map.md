# Learning Dependency Map

**Rule:** a dependency means "the later material assumes working knowledge of the earlier material, not just exposure."

---

## 1. Season-level dependency graph

```
S01 Foundations ──► S02 MCP Spec ──► S03 MCP Server Eng ──► S04 Security & Production
                        │                                        │
                        │             (S04 hardens S03 servers  │
                        │              reused by later agents)   │
                        ▼                                        ▼
              S05 Agent Fundamentals ──► S06 Advanced Agents ──► S07 Distributed & Trust
                                                                    │
                    ┌───────────────────────────────────────────────┘
                    ▼
        S08 Regional Fleets ──► S09 Operational Fleet ──► S10 The Bridge (real events)
```

**Hard dependencies**

| From | To | What is assumed |
|---|---|---|
| S01 | S02 | JSON-RPC messages, async execution, HTTP/SSE/STDIO mechanics, token/context basics |
| S02 | S03 | Full lifecycle, capability negotiation, transports — SDKs are taught as implementations of it |
| S03 | S04 | Working servers to harden, deploy, and observe |
| S01+ S04 | S05 | The hand-built tool loop (01-14) becomes the agent loop; secured servers are its tools |
| S05 | S06 | The loop, bounded autonomy, HITL concepts; the single-agent machine |
| S06 | S07 | The in-process multi-agent system: envelopes, the board, the pool — every contract protocol-shaped so the process boundary is a deployment change, not a redesign |
| S07 | S08 | The distributed team across the boundary; its manifesto's four named limits (latency, Byzantine inheritance, single-simulator tenancy, implied weights) are what S08 pays |
| S08 | S09 | The regional fleet with its paid limits; the third manifesto's four assignments (real drills, threat maintenance, contracts, training governance) are what S09 pays |
| S09 | S10 | The operational fleet, its harnesses; the fourth manifesto's inheritance (the four realities: the first drill, the first re-pricing, the first counsel walk, the first audit) are what S10 bridges |

**The arc (S06–S10):** one narrative with an explicit inheritance discipline — each season's manifesto names the honest limits the next season pays. A2A, multi-server agents, and framework positioning are covered in S05–S06 (the raw fleet bridge speaks S02's protocol to multiple servers; A2A in the glossary and handoff material) rather than as the retired plan's separate season.

**Soft dependencies (parallel-safe):** S02 requires only S01 (not S03+); S05 requires only S01 conceptually but is sequenced after S04 so agents consume secured servers.

## 2. Season 01 chapter dependencies

```
01-01 Protocols/Boundaries ─┬─► 01-02 JSON/JSON Schema ─► 01-03 JSON-RPC 2.0 ─┐
                            │                                             ├─► 01-04 HTTP/Transports
                            └──────────────────────────────────────────────┘
01-05 Concurrency Models ─► 01-06 Python asyncio ─► 01-07 TypeScript async ─► 01-08 Rust/Tokio
01-09 AI/ML Map ─► 01-10 Neural Nets/Transformer ─► 01-11 Tokens/Context ─► 01-12 Embeddings/RAG
                                                     01-13 Inference Eng ─► 01-14 Tool Calling
```

| Chapter | Requires | Why |
|---|---|---|
| 01-02 | 01-01 | Schemas are contracts across boundaries |
| 01-03 | 01-02 | JSON-RPC messages are JSON documents |
| 01-04 | 01-01, 01-03 | Transports carry framed JSON-RPC |
| 01-05 | — | Pure concepts |
| 01-06 | 01-05 | asyncio instantiates the async model |
| 01-07 | 01-05, 01-06 | Comparisons assume asyncio knowledge |
| 01-08 | 01-05, 01-06 | Tokio compared against asyncio; serde vs pydantic |
| 01-09 | — | Pure concepts |
| 01-10 | 01-09 | Neurons/attention build on tensor/parameter basics |
| 01-11 | 01-10 | Context windows are an attention/KV-cache consequence |
| 01-12 | 01-09 | Embeddings as learned vectors |
| 01-13 | 01-11 | Sampling/latency explained in tokens |
| 01-14 | 01-03, 01-12, 01-13 | Tool calls = JSON-Schema protocol + structured outputs + loop |
| Project | 01-02…01-14 | Integrates all tracks |

**Study tracks** (valid orderings): A (01-01→04) → B (01-05→08) → C (01-09→14) → project. Tracks A and B are independent; C requires 01-09 onward.

## 3. Cross-season artifact continuity

| Artifact | Born in | Reused in |
|---|---|---|
| JSON-RPC dispatcher (01-03) | S01 | S02 raw-protocol lifecycle project |
| Tool-call loop (01-14 + project) | S01 | S05 agent loop; S08 MCP tool integration |
| Ops Assistant tools (project) | S01 | S03 become MCP server tools; S09 become specialist agents' tools |
| SSE/HTTP lab server (01-04) | S01 | S02 Streamable HTTP understanding |
| Embedding search corpus (01-12) | S01 | S06 agent memory; S10 production RAG |
| FakeOllamaClient test pattern | S01 project | Every later season's deterministic tests |

## 4. Progression gates

1. Chapter quiz ≥ 80 before moving on (remediation path in `assessments/season-01/remediation-season-01.md`).
2. Season exam ≥ 80 and practical assessment complete before season approval.
3. No season starts without explicit learner approval (master course document §9).
