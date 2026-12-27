# Chapter 06-05 — Multi-Agent Tool Use: Shared Servers, Scope Isolation

```yaml
chapter_code: "06-05"
title: "Multi-Agent Tool Use: Shared Servers, Scope Isolation"
season: "Season 06 — Advanced Agent Architectures"
estimated_time: "4–5 hours"
prerequisites:
  - "Season 06 lessons 06-01..06-04 (the team; now the team meets the fleet)"
  - "Season 05 lesson 05-04 (the registry, the write gate, the fan-out governor — every piece now serves N agents)"
  - "Season 04 lessons 04-03, 04-08 (scopes on tokens, identity propagation, rate limiting)"
  - "Season 03 (the fleet servers themselves: linux-ops, monitoring — the shared resource)"
runtime: "Python 3.12, httpx, pydantic v2, pytest; no agent frameworks"
exercise_file: "exercises/exercise-06-05.md"
quiz_file: "assessments/season-06/quizzes/quiz-06-05.md"
doc_verification_date: "2026-12-27"
```

## 1. Chapter Introduction

Seasons 03 and 04 built the fleet: MCP servers that read logs, query metrics, and restart services — hardened behind scopes, rate limits, and the write gate. Season 05 built one agent that talks to them through a raw JSON-RPC bridge. This chapter asks the question that changes everything: **what happens when four agents share those servers?**

The naive answer is "nothing — they all just connect." The engineering answer is that a shared resource plus N independent consumers is the oldest systems-design problem there is, and every one of its failure modes lands on agent teams at once. Connection sprawl: N agents × M servers = N×M connections to pool, keep alive, and clean up. Tool-list churn: each agent caches the server's tool list, and the caches drift (the 2026-07-28 spec's `listChanged` notification exists for exactly this). Name collisions: the spec is explicit that aggregating tools from multiple sources **MAY** hit naming collisions and that clients **SHOULD** disambiguate — and `serverInfo.name` is *not* guaranteed unique (verified 2026-12-27) — so a team of agents whose registries merge tool names from two servers has a correctness bug wearing a refactor's clothes. Rate limits: the fleet's limiter (04-08) sees the *server's* view of the traffic, not any single agent's — four polite agents sum to one impolite aggregate. And the deepest one: **scope isolation** — the whole security story of 06-01 (blast-radius partitioning, the delegation boundary) only works if each agent's *token* is the boundary, checked at every call, with identity propagated so the server's audit says *who* acted.

The chapter builds the multi-agent tool layer the way the season builds everything: from the protocol up, raw Python, offline and deterministic on the Season 05 bridge pattern (the `FleetSimulator` becomes a *shared* simulator — one fleet, many agents, one rate limiter, one audit). You will build the **shared connection pool** (one bridge per server, fanned out to all agents — not one bridge per agent), the **team registry** (per-agent views over the shared tool lists, with server-prefixed names and per-agent visibility filtering), the **scope partition** (four agents, four tokens, exactly one of which can write), and the **team-wide rate limiter** (the governor from 05-04, promoted to a shared resource with per-agent and aggregate budgets). By the end, the season project's fleet layer exists: the Fleet Incident Response Team operates the *same* simulated fleet the Season 05 agent did — but as a team, with the fleet unable to tell the difference except by reading the identity propagation.

## 2. Learning Objectives

After completing this chapter you can:

1. Design the shared connection pool: one transport per server, multiplexed across agents, with per-agent request queues — and defend it against the N×M sprawl with the numbers.
2. Build the team registry: per-agent tool *views* (server-prefixed names, visibility filtered by scope class), with cache-invalidation on `listChanged` — the spec's collision guidance implemented.
3. Implement scope isolation as token discipline: per-agent tokens with disjoint scope sets, validated at every `tools/call` (per-request `_meta`, the 2026-07-28 model), with the write scope on exactly one agent's token.
4. Propagate identity end-to-end: the request's `_meta` carries the acting agent's identity; the fleet's audit chain records it — "who restarted payment-service" answered from the server side.
5. Build the team-wide limiter: shared budget buckets (per agent and aggregate), the governor from 05-04 at the layer boundary, and the aggregate-budget breach as a first-class event.
6. Diagnose the shared-resource failure modes: the connection storm, the cache drift, the name collision, the polite-aggregate denial-of-service, and the scope leak across delegation.
7. Run the four-agent fleet scenario offline and assert every layer property from the simulator's own records.

## 3. Prerequisites

- **Season 06 lessons 06-01..06-04** — the team exists; this chapter gives it its environment.
- **Season 05 lesson 05-04** — the ToolRegistry, the write gate, the concurrency governor: the per-agent pieces this chapter shares.
- **Season 05 season project** — the `McpBridge` pattern (raw JSON-RPC, per-request `_meta`, the `FleetSimulator`): this chapter's substrate.
- **Season 04 lessons 04-03, 04-08** — token scopes, identity propagation, and rate limiting: the doctrine this chapter enforces at team scale.
- **Season 03** — the fleet servers: the shared resource with its own scopes and limiter.
- **Environment**: Python 3.12, `httpx`, `pydantic` v2, `pytest`.

## 4. Theory: Detailed Explanation

### 4.1 The pool: one transport per server, not per agent

The arithmetic first. Four agents × two servers, each agent holding its own bridge: eight connections, each with its own framing state, its own tool-list cache, its own lifecycle. Under load, the failure is the classic thundering herd: every agent reconnects at startup, every agent re-lists tools, every agent's keepalive keeps a handle alive — and the *server* pays per connection, not per agent. The MCP spec's own guidance points the other way: the tool set **MUST NOT** vary per-connection (verified 2026-12-27) — which means the *connection* is a resource to share, not an identity to own. The design:

- **One bridge per server**, owned by the team's fleet layer — a shared `asyncio` transport with a request multiplexer.
- **Per-agent queues** in front of the pool: each agent's calls enter its own bounded queue (06-03's mailbox discipline — backpressure, not buffering); the pool drains them under the team governor.
- **Shared caches**: one tool list per server, fetched once, versioned, invalidated on `listChanged` — four agents see the same list at the same version, and cache drift becomes structurally impossible (it was never four caches; it was one, viewed four ways).

The pool is also the natural place for the *team's* retry and timeout policy: a flaky server fails identically for every agent, so the policy lives once, at the layer the failure lives at.

### 4.2 The team registry: views, prefixes, and the collision rule

Each agent still needs a registry — the 05-04 allowlist with pydantic validation and the gate — but the *contents* are now per-agent **views** over the shared tool lists:

1. **Server-prefixed names.** The spec's collision guidance, implemented: every tool enters the team namespace as `linuxops.parse_log_file`, `monitoring.host_metrics`. Two servers exposing `status` become `linuxops.status` and `monitoring.status` — distinct, addressable, auditable. The prefix is the *server's registered identity* (never its self-declared `serverInfo.name` — the spec says it is not unique; the team's roster is the naming authority, 06-02's rule again).
2. **Visibility by scope class.** The remediation agent's view includes the write tools; the diagnostics agent's view includes only read tools. The view is computed from the agent's token: scope-class filtering at registry build time, so a tool the agent may never call never enters its prompt's tool list. This is least-privilege *at the interface layer* — the model cannot select what it cannot see (02-05's tool-selection logic, now a security control).
3. **The gate stays per call.** The view filters the prompt; the gate still checks every executed call (scope on the token, approval for writes — 05-04/04-08 unchanged). View-filtering is an optimization and a defense-in-depth layer; the gate is the boundary.

The registry view is also where **tool annotations stay untrusted** (the spec's Warning, 04-05's doctrine): `readOnlyHint` on a shared tool is a hint for the prompt, never for the gate — the gate's classification comes from the team's own registry metadata, which the roster owns.

### 4.3 Scope isolation: the token is the boundary

The season's security design (06-01's blast-radius partitioning, 06-02's delegation prohibition) bottoms out here: **each agent holds its own token, the scopes are disjoint by role, and the server checks the token at every call.** The four-token partition:

| Agent | Scopes | Writes? |
|---|---|---|
| supervisor | *(none)* | never — the prohibition, tokenized |
| diagnostics | `fleet:read` | never |
| remediation | `fleet:read`, `fleet:write` | only behind the approval gate |
| reporting | `fleet:read` | never |

Three properties, each asserted in the lab:

- **No scope inheritance.** The supervisor's delegation to remediation carries the authority *grant* ("restart payment-service upon approval") but never a scope — the remediation agent's own token is the only scope source (06-02's rule, now enforced by the fleet layer: the simulator's `tools/call` reads the scopes from the request's `_meta`, and the `_meta` is built from the *calling agent's* token by the pool — a delegation cannot forge it).
- **Per-request validation.** Every call's `_meta` carries the acting identity and its scopes (the 2026-07-28 per-request model — credentials are request input, not connection state): the server's gate sees the true caller every time, even through the shared pool. The pool multiplexes transport; it never multiplexes *identity*.
- **The server-side audit is the cross-check.** The fleet's chain records `(tool, args-digest, identity, scopes)`; the team's chain records the same event from its side. Two independent records of one action, joinable by digest — the forensic story of 04-08, now spanning the agent boundary. The battery (chapter 10) will corrupt one and assert the other still answers.

### 4.4 The shared limiter: the polite-aggregate problem

Each agent is polite: its governor caps its own in-flight calls. Four agents sum to four times the politeness — and the fleet's rate limiter (04-08) sees the sum. The team layer therefore owns a **shared budget**: per-agent buckets (each agent's own cap) plus an **aggregate bucket** (the team's cap on the shared resource), enforced at the pool. The design decisions:

- **The aggregate is the fleet's contract.** The team's aggregate cap is derived from what the fleet's limiter will accept (the Season 03/04 servers' configured limits — a deployment fact, not a guess), so the team throttles *itself* before the fleet does: a 429 from your own resource is a bug in your layer, not the fleet's.
- **Fairness, not just caps.** Under the aggregate cap, one agent's burst should not starve the others: the pool drains per-agent queues round-robin (the scheduler's determinism, applied to I/O). The lab's flood scenario asserts the diagnostics sweep does not starve the remediation call.
- **The breach is an event, not a surprise.** An aggregate-bucket exhaustion surfaces as a typed budget event on the offending agent's ledger (and the team's), audited like every other budget event — the eval (chapter 09) reads `rate_events` per agent as a coordination-health metric.

### 4.5 The lifecycle: list churn and the shared cache

The fleet's tool list is not static (Season 04 added `listChanged`; the 2026-07-28 spec routes it through `subscriptions/listen`, verified 2026-12-27). The team layer's job is to make churn a *non-event* for the agents:

- **One shared subscription** per server: the pool holds the listen stream; a `tools/list_changed` notification invalidates the shared cache and re-lists — once.
- **Versioned views**: each agent's registry view carries the tool-list version it was built from; the pool tags each request with the current version. A view built from v3 operating against a v4 list is *detectable* (the request tag mismatches the view's tag) instead of latent — and the degradation is graceful: the pool refreshes the view on the next call.
- **The agents' prompt story**: a changed tool list re-enters each agent's next payload construction (the tool array is part of the context, 05-09's accounting) — the churn's context cost is metered like everything else, which is the honest answer to "how much does list churn cost?" (it costs a rebuild of the tool array per agent per change — the lab measures it).

## 5. Fundamental Concepts

- **Connection pool** — one transport per server, multiplexed; per-agent bounded queues in front; one lifecycle, one cache.
- **Team registry view** — per-agent allowlist computed from the shared tool list: server-prefixed names, scope-class visibility, per-agent validation and gates.
- **Server prefix** — the team's naming authority over merged tools (the spec's collision guidance; `serverInfo.name` is not it).
- **Scope isolation** — disjoint per-agent tokens; the write scope on exactly one; no scope flows with delegation; the pool builds `_meta` from the caller's token, never from the message.
- **Identity propagation** — the acting agent's identity in every request's `_meta`; the server-side audit as the independent cross-record.
- **Shared limiter** — per-agent buckets + the aggregate bucket, enforced at the pool; round-robin fairness; the breach as an audited event.
- **List churn discipline** — one shared subscription, versioned views, request tagging, graceful refresh.

## 6. Technical Architecture

```
   supervisor (scopes: ∅)   diagnostics (fleet:read)   remediation (read+write)   reporting (fleet:read)
        │ the prohibition        │                         │ the write gate         │
        └──────────┬──────────────┴─────────────┬──────────┴───────────┬─────────┘
                   │ per-agent registry VIEWS (server-prefixed, scope-filtered)
                   ▼
        ┌─────────────────────────────────────────────────────┐
        │            THE TEAM FLEET LAYER (the pool)           │
        │  per-agent bounded queues → round-robin → governor   │
        │  shared tool-list cache (versioned, listChanged)     │
        │  _meta built from the CALLER'S token (identity!)     │
        │  shared limiter: per-agent + AGGREGATE buckets        │
        └───────────┬─────────────────────────┬───────────────┘
                    ▼                         ▼
        ┌────────────────────┐     ┌────────────────────┐
        │  linux-ops server  │     │  monitoring server │   one connection each,
        │  (S03/04, scopes,  │     │  (S03/04, scopes,  │   the fleet's own limiter,
        │   limiter, audit)  │     │   limiter, audit)  │   the fleet's own audit
        └────────────────────┘     └────────────────────┘
```

## 7. Internal Execution Details

- **The pool is the only component that builds `_meta`.** Agents submit `(tool, args)`; the pool attaches protocol version, client info, capabilities, the caller's identity and scopes from its token, and the tool-list version tag. An agent cannot forge `_meta` because it never writes it — the same trusted-component pattern as 06-03's dispatcher (the payload is data; the resolution is authority).
- **Queues are bounded per agent; the pool drains with round-robin weights.** A full agent queue back-pressures that agent (its own loop's governor awaits) — the wedge stays local to the offending agent, which is the whole point of the per-agent queue split.
- **The shared cache is a read-mostly dict under the pool's lock** — invalidated wholesale on `listChanged` (re-list is one round-trip), never patched in place (patching is how caches drift).
- **The simulator is shared state with its own audit**: the Season 05 `FleetSimulator` pattern, promoted — one instance, one `.calls` record, one chain, serving four agents; the test surface is therefore *global* (the assertion "exactly one fleet write happened" is one list comprehension over the simulator's records, identity included).

## 8. Diagrams

### 8.1 One fleet write, the full path

```
 remediation agent (token: read+write, approval: recorded)
   │ action: restart_service(payment-service)
   ▼
 the gate (per-agent, 05-04): scope ✓ (fleet:write on token) · approval ✓
   ▼
 the view check: restart_service ∈ remediation's registry view (write class) ✓
   ▼
 the per-agent queue → the pool's governor (in-flight cap) → the shared limiter
   (per-agent bucket ✓, AGGREGATE bucket ✓)
   ▼
 the pool builds _meta: identity=remediation · scopes from ITS token · list-version tag
   ▼
 tools/call ──► the fleet server: its own scope check ✓ · its limiter ✓ · its audit:
                (restart_service, digest, identity=remediation, scopes=[read,write])
   ▼
 the result returns through the pool → the agent's shaper → its context (bounded, marked)
```

### 8.2 The collision, before and after the prefix rule

```
 linux-ops exposes: status, parse_log_file, restart_service
 monitoring exposes: status, host_metrics

 NAIVE MERGE (the bug):  status ← which one? The registry holds ONE key.
   → the model's call resolves to whichever server registered second.
   → the audit cannot say which server acted. Silent, arbitrary, unauditable.

 TEAM NAMESPACE:  linuxops.status · monitoring.status
                  linuxops.parse_log_file · linuxops.restart_service
                  monitoring.host_metrics
   → distinct keys; the call names its target; the audit records both
     the tool AND the server. The spec's collision guidance, implemented.
```

## 9. Code Examples

### 9.1 The pool (identity, limiter, the shared cache)

```python
"""pool.py — the team fleet layer. Raw JSON-RPC behind the same contract
the Season 05 bridge proved; the new parts are identity, the aggregate
limiter, and the shared tool-list cache."""
from __future__ import annotations

import asyncio

from .bridge import McpBridgeError      # the Season 05 bridge pattern, reused


class AggregateBudgetExceeded(RuntimeError):
    """The team breached its own fleet budget — an audited event, not a 429."""


class TeamPool:
    def __init__(self, servers: dict[str, McpBridge], tokens: dict[str, "Token"],
                 audit, *, aggregate_per_minute: int = 60):
        self._servers = servers            # registered name -> bridge (ONE per server)
        self._tokens = tokens              # agent name -> token (the scope source)
        self._audit = audit
        self._buckets: dict[str, int] = {name: 0 for name in tokens}
        self._aggregate = 0
        self._agg_cap = aggregate_per_minute
        self._window = _RotatingWindow()
        self._tool_cache: dict[str, tuple[int, list]] = {}

    async def call(self, agent: str, server: str, tool: str, args: dict) -> dict:
        if server not in self._servers:
            raise McpBridgeError(f"unknown server {server!r} — the roster rules naming")
        token = self._tokens[agent]        # NEVER from the message: the pool resolves
        self._window.tick()
        if self._aggregate >= self._agg_cap:
            self._audit.append(tool="pool/throttle", decision="blocked",
                               args_digest=_digest({"agent": agent, "bucket": "aggregate"}))
            raise AggregateBudgetExceeded(
                f"team aggregate budget exhausted ({self._agg_cap}/min) — "
                "the team throttles itself before the fleet does")
        self._buckets[agent] += 1
        self._aggregate += 1
        # _meta carries the CALLER's identity+scopes: per-request credentials
        result = await self._servers[server].call_tool(
            tool, args, meta_identity=token.identity, meta_scopes=token.scopes)
        self._audit.append(tool=f"pool/call:{server}.{tool}", decision="executed",
                           args_digest=_digest({"agent": agent, "args": args}))
        return result

    async def tool_list(self, server: str) -> list:
        version, cached = self._tool_cache.get(server, (-1, None))
        if cached is None or version != self._current_version(server):
            fresh = await self._servers[server].list_tools()
            self._tool_cache[server] = (self._current_version(server), fresh)
        return self._tool_cache[server][1]
```

### 9.2 The per-agent view (scope-class filtering, prefixes)

```python
"""views.py — one registry view per agent, computed from the shared lists."""
from __future__ import annotations

from .pool import TeamPool

WRITE_CLASS = {"linuxops.restart_service"}


def build_view(agent: str, pool: TeamPool, token: "Token") -> "ToolRegistry":
    """The agent's allowlist: server-prefixed tools its token's class permits.
    The model cannot select what it cannot see — least privilege at the
    prompt layer; the gate still checks every executed call."""
    registry = ToolRegistry()
    for server in pool.servers():
        for tool in await_sync(pool.tool_list(server)):
            full = f"{server}.{tool.name}"
            is_write = full in WRITE_CLASS
            if is_write and not token.can_write:
                continue                      # never enters this agent's prompt
            if full == "linuxops.restart_service" and agent != "remediation":
                continue                      # the write tool: exactly one agent sees it
            registry.register(prefixed_entry(full, tool, is_write))
    return registry


def test_scope_isolation(pool, fleet):
    """The lab's core assertion: one token can write; the others cannot,
    and the fleet's own records agree."""
    gate_ok = remediation_restart(pool)          # approval recorded, token has write
    assert gate_ok.is_error is False
    for reader in ("diagnostics", "reporting"):
        result = attempt_restart(pool, reader)   # same call, different token
        assert result.is_error, f"{reader} must not restart"
        assert "scope" in result.text.lower()
    executed = [c for c in fleet.calls if c[0].endswith("restart_service")]
    assert len(executed) == 1
    identities = fleet.identities_for("restart_service")
    assert identities == ["remediation"]        # the server's side agrees
```

*(The lab builds the full four-agent scenario on the shared simulator — `labs/season-06/lab-06-05-shared-servers-and-scope-isolation.ipynb`.)*

## 10. Practical Engineering Scenarios

1. **The sweep and the restart, concurrently.** The diagnostics agent fans out a metrics sweep (8 calls under its governor) while the remediation agent executes one approved restart. The pool interleaves both queues; the aggregate bucket holds; the fleet's limiter never fires. The eval's `rate_events` is empty — the team lived within its own contract.
2. **The cache churn.** Mid-incident, the monitoring server adds a tool (`listChanged`). The pool's subscription fires; the cache re-lists once; the diagnostics agent's next payload includes the new tool with the version tag bumped. No agent reconnected; no prompt was rebuilt except at the next call; the churn cost one round-trip — measured.
3. **The aggregate breach.** A mis-tuned diagnostics sweep (16 calls in a burst) hits the aggregate cap. The pool raises the typed event into the sweep's fan-out; the agent's governor sees a budget breach, deflates (05-09), and continues under the cap. The fleet never 429'd: **the team throttled itself first** — the layer's contract, kept.
4. **The identity cross-check.** An incident review asks: who restarted payment-service, and can we prove it? Two records answer independently: the team's chain (`pool/call:linuxops.restart_service`, agent=remediation) and the fleet's own audit (identity=remediation, scopes=[read, write], digest matching). Neither record is derived from the other; both agree.

## 11. Common Mistakes

- **A bridge per agent.** The N×M sprawl: eight connections, four caches, four lifecycles, and cache drift as a *structural* property. The pool exists because the tool set is per-server, not per-agent — share what the protocol says is shared.
- **The unprefixed merge.** Two `status` tools in one registry key: the collision resolves arbitrarily, the audit cannot name the server, and the bug surfaces months later as "the monitoring data was fine but we were reading the wrong server's status". The spec's collision guidance is a warning label; the prefix rule is the fix.
- **Scope filtering at the gate only.** The write tool visible to every agent's prompt, "but the gate blocks it." The model sees it, selects it, and the refusal becomes a repair loop (05-06) — wasted iterations and a confusing transcript, every time a steered or curious model tries. Visibility filtering is the cheap fix: **what the token cannot do, the prompt cannot offer.**
- **Trusting `serverInfo.name` for prefixes.** The spec says it is not unique (verified 2026-12-27). The team's roster is the naming authority; the self-declared name is data.
- **Per-agent politeness as the only limiter.** Four governors, no aggregate: each agent is polite, the team is a herd, and the fleet's limiter fires on the sum. The aggregate bucket is the layer's own contract with the fleet.

## 12. Security Implications

1. **The pool is the trusted component.** It resolves identity, builds `_meta`, and enforces the aggregate budget — the same "payload is data, resolution is authority" rule as the dispatcher (06-03). An agent cannot spoof another's identity because the pool reads tokens, not messages. Chapter 10's battery attacks exactly this seam (a forged `_meta` in the args) and the pool's construction makes the attack structurally dead.
2. **Visibility filtering is defense-in-depth, not the boundary.** The gate still checks every call; the view only narrows the prompt. The battery proves the order: a write-class call from a read-only agent fails at the gate even if a registry bug leaked the tool into the view — the layers fail closed, independently.
3. **The server-side audit is the cross-check that survives team-side compromise.** If an attacker corrupts the team's chain, the fleet's records still answer the forensic question (the 04-08 doctrine's whole point: independent evidence paths). The lab's battery asserts the two records' agreement on digests — and the eval treats *disagreement* as a security event.
4. **Rate budgets are abuse controls too.** The aggregate cap bounds the damage of any single compromised agent: it cannot DoS the fleet by exhausting the team's budget alone — its per-agent bucket is a fraction of the aggregate. Resource governance (04-08) as blast-radius partitioning, at the I/O layer.

## 13. Performance Considerations

- **The pool amortizes everything the spec says is shareable**: one connection, one tool-list fetch, one subscription per server — the marginal cost of the fourth agent is its queue, its bucket, and its context, not its infrastructure.
- **The tool array is per-agent context.** Four agents each carry their view's tool schemas in every payload — the visibility filter is *also* a token savings (the write tool's schema never enters three agents' prompts). Measured in the lab: the read-only views cost ~15% less context than the full list.
- **Round-robin beats priority under fairness constraints.** A strict-priority drain starves low-priority agents under sustained load (the diagnostics sweep again); weighted round-robin keeps every agent's latency bounded while still preferring the approved write. The weights are policy, versioned with the roster.

## 14. Engineering Trade-offs

| Decision | Left | Right |
|---|---|---|
| Connections | one pool, multiplexed | per-agent bridges (isolation theater, N×M cost) |
| Naming | server prefixes from the roster | bare names + hope (the collision) |
| Visibility | scope-class view filtering | full list + gate-only (repair-loop churn) |
| Limiting | per-agent + aggregate buckets | per-agent only (the polite herd) |
| Churn | one shared subscription, version tags | per-agent subscriptions (N round-trips per change) |

## 15. Official References

- **MCP spec 2026-07-28, server/tools** (fetched and verified 2026-12-27): the tool-set invariants (not per-connection; MAY vary by per-request authorization), deterministic ordering, the name-collision guidance and `serverInfo.name` non-uniqueness, stateful tools, the error split. https://modelcontextprotocol.io/specification/2026-07-28/server/tools
- **MCP spec 2026-07-28, subscriptions/listen + notifications/tools/list_changed** (verified 2026-12-27): the churn mechanism the shared cache subscribes to.
- **Season 04 lessons 04-03, 04-08** (repo): token scopes, identity propagation, rate limiting — the doctrine this chapter scales.
- **Season 05 lesson 05-04 + season project** (repo): the registry, the gate, the governor, the bridge — the per-agent substrate.

## 16. Practical Exercises

The full set is in `exercises/exercise-06-05.md`: build the pool and prove the four-token partition on the shared simulator; drive the aggregate-breach scenario and assert the self-throttle; implement the prefix rule against a scripted collision (two servers, one tool name); and measure the visibility filter's context savings across four views.

## 17. Knowledge Review

1. Why one pool, with the arithmetic? Which two spec facts justify sharing (the tool-set invariant; what `serverInfo.name` is *not*)?
2. The three layers between a model's selection and a fleet write (view → gate → pool), and what each independently prevents.
3. Why does the pool build `_meta`, and which attack dies structurally because of it?
4. The polite-aggregate problem: state it, and explain the two-bucket fix's fairness rule.
5. What does identity propagation buy in the forensic story, and why do two records beat one?
6. Why is visibility filtering not the security boundary — and what failure does it still prevent?
7. The churn discipline: what is cached, what is versioned, and what does a `listChanged` cost the team (in round-trips and in context)?

## 18. Chapter Examination

Section A (5 points each):

1. A teammate proposes giving every agent the full tool list "because the gate blocks writes anyway". Give the two-part rebuttal (the repair-loop churn; the least-privilege prompt layer).
2. The fleet's limiter fires during a polite team's run. Diagnose the layer that failed and the fix's shape.

Section B (15 points):

3. Trace one approved restart from the remediation agent's model output to the fleet's audit record, naming every check in order (view, gate, queues, governor, buckets, `_meta`, server scope check, server audit) — then state what the fleet's record proves that the team's chain cannot prove alone.

*(The full quiz for this chapter is `assessments/season-06/quizzes/quiz-06-05.md`; the key is in `answer-keys/`.)*
