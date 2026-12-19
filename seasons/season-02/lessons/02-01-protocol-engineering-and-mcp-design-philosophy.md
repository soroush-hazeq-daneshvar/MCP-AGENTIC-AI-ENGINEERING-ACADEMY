# Chapter 02-01 — Protocol Engineering and MCP Design Philosophy

```yaml
chapter_code: "02-01"
title: "Protocol Engineering and MCP Design Philosophy"
season: "Season 02 — MCP Architecture and Official Specifications"
estimated_time: "4–6 hours"
prerequisites:
  - "Season 01 complete (JSON-RPC 2.0 dispatcher, HTTP/SSE server, tool-calling loop, Ops Assistant)"
spec_revision: "2026-07-28 (current stable); historical revisions cited explicitly"
files_produced: []
exercise_file: "exercises/exercise-02-01.md"
quiz_file: "assessments/season-02/quizzes/quiz-02-01.md"
```

## 1. Chapter Introduction

In Season 01 you built protocol machinery from first principles: a JSON-RPC 2.0 dispatcher with pydantic models and the reserved error codes, an HTTP/SSE server on raw asyncio, and a tool-calling loop over Ollama. You already know what a wire protocol costs. Season 02 turns that machinery toward the **Model Context Protocol (MCP)** — the open protocol that standardizes how LLM applications integrate with external data sources and tools (spec: *Specification*, revision `2026-07-28`, index page).

This chapter is deliberately *not* about message formats — that is Chapter 02-03. It is about **why the protocol is shaped the way it is**. Every design decision in MCP has an engineering rationale, and most of those rationales are decisions *you* already faced in Season 01:

- You chose JSON-RPC 2.0 for the dispatcher because it is small, transport-agnostic, and debuggable with `jq`. MCP made the same choice and constrains it further.
- You fought with per-connection state in your asyncio HTTP server. MCP's `2026-07-28` revision removes protocol-level sessions entirely — every request is self-contained. That is a direct answer to the stateful-load-balancer problem you know from infra life.
- You watched your Ops Assistant integrate with N tools and felt the integration tax. MCP exists to collapse that tax from N×M to N+M.

We will also read the specification the way a protocol engineer reads one: RFC 2119 keyword discipline, revision history as a design ledger, and the SEP (Specification Enhancement Proposal) process as the change-control pipeline. By the end of this chapter you will be able to predict, from first principles, *why* a given MCP feature exists and *which revision* introduced or removed it — and you will have built tooling that encodes the revision timeline and the extension negotiation rules as executable Python.

**Sources used in this chapter** (local corpus, verified 2026-12-19): `index.mdx`, `changelog.mdx`, `basic__index.mdx`, `basic__versioning.mdx`, `architecture__index.mdx`, `schema.ts`.

## 2. Learning Objectives

By the end of this chapter you will be able to:

1. **Articulate the N×M integration problem** for LLM applications and explain how a shared protocol collapses it to N+M.
2. **State MCP's core design decisions** — JSON-RPC 2.0 base, stateless self-contained requests, per-request capability negotiation — and trace each to the spec page that defines it.
3. **Recount the full revision timeline** (`2024-11-05` → `2025-03-26` → `2025-06-18` → `2025-11-25` → `2026-07-28`) and what each revision changed, citing the changelog.
4. **Explain the SEP process** with worked examples: SEP-2322 (MRTR), SEP-2575 (removals), SEP-2577 (deprecations), SEP-2663 (tasks extension), SEP-2596 (feature-lifecycle policy).
5. **Read the spec like an implementer**: RFC 2119/BCP 14 keyword discipline, `schema.ts` as the authoritative source of truth.
6. **Describe the extension system**: `io.modelcontextprotocol/*` identifiers, the `extensions` capability map, and the `_meta` key naming rules.
7. **Build** a revision-compatibility matrix checker and an extension-negotiation validator in Python 3.12 with pydantic v2.

## 3. Prerequisites

- **Season 01 artifacts** (you built these):
  - JSON-RPC 2.0 dispatcher — `seasons/season-01/lessons/01-03-json-rpc-2-0.md`
  - HTTP/SSE transport on raw asyncio — `seasons/season-01/lessons/01-04-http-and-transport-fundamentals.md`
  - Function calling / tool loop — `seasons/season-01/lessons/01-14-function-calling-structured-outputs-tool-use.md`
- **Software**: Python 3.12, `pydantic` v2, `httpx`, `jsonschema`, `pytest`. No MCP SDKs — Season 02 is raw-protocol only (SDKs are Season 03).
- **Hardware**: any 8–16 GB RAM dev box; nothing here needs a GPU.
- **Mindset**: you should be comfortable reading normative prose ("MUST", "SHOULD", "MAY") without skimming. This chapter will make you do it a lot.

## 4. Theory: Detailed Explanation

### 4.1 The N×M integration problem

Before MCP, connecting M LLM applications (IDEs, chat UIs, agent frameworks) to N context sources (databases, file systems, APIs, observability stacks) required M×N bespoke integrations. Each integration re-solved the same problems: message framing, schema description, invocation semantics, auth, error taxonomy. You felt a miniature of this in Season 01's Ops Assistant: every new tool meant new plumbing in the host loop.

A shared protocol collapses this to M+N: each application implements the client side once; each data source implements the server side once. The spec's overview page puts the three roles in one sentence: the protocol "uses JSON-RPC 2.0 messages to establish communication between **Hosts** (LLM applications that initiate connections), **Clients** (connectors within the host application), and **Servers** (services that provide context and capabilities)" (spec: *Specification*, `2026-07-28`, Overview). Chapter 02-02 dissects those roles precisely; here we only need the shape: one host, many clients, each client bound to exactly one server.

For an infra engineer the analogy is exact: MCP is to LLM integrations what LDAP was to directory integrations, or what OpenTelemetry is to telemetry pipelines. Standardize the wire, and the ecosystem composes.

### 4.2 The design decisions

The spec's "Key Details" section (index page, `2026-07-28`) states the base protocol in three bullets that repay slow reading:

- **JSON-RPC message format.** MCP does not invent an envelope. It adopts JSON-RPC 2.0 and constrains it (named params only, non-null IDs, no batching — Chapter 02-03).
- **Stateless, self-contained requests.** From `basic__index.mdx` (§ Statelessness): "all the information needed to process a request is contained in the request itself. A server processes each request independently; no state should be inferred from previous requests, even those on the same connection or stream." Servers **MUST NOT** rely on prior requests to establish context; state that must span requests **MUST** be referenced by an explicit identifier the client passes on each request.
- **Per-request capability negotiation.** In `2026-07-28`, the client declares version and capabilities in `_meta` on *every request* (`io.modelcontextprotocol/protocolVersion` required, `io.modelcontextprotocol/clientCapabilities` required, `io.modelcontextprotocol/clientInfo` optional). There is no session-scoped capability handshake in the modern model.

Why statelessness? Because stateful protocols punish the exact infrastructure you run: load balancers can't route a second request to a different backend, rolling deploys break in-flight sessions, retries after a stream drop need server-side resumption state. The `2026-07-28` changelog records this as a deliberate, breaking move: "Make MCP stateless: remove the `initialize`/`notifications/initialized` handshake" (changelog, Major changes, item 2). The legacy handshake is still taught in Chapter 02-04 as the interop path, because servers in the wild still speak `2025-11-25`.

### 4.3 The LSP inspiration

The spec says it plainly: "MCP takes some inspiration from the Language Server Protocol, which standardizes how to add support for programming languages across a whole ecosystem of development tools. In a similar way, MCP standardizes how to integrate additional context and tools into the ecosystem of AI applications" (spec: *Specification*, `2026-07-28`, Overview). The inherited ideas: a thin, tool-agnostic core; a client embedded in the host per server process; capability declaration before feature use; and JSON-RPC as the envelope. The departures are equally instructive — LSP is a long-lived, stateful session over stdio; MCP's modern revision is stateless and transport-negotiated per request.

### 4.4 The revision timeline (teach from the changelog)

| Revision | What it changed (source: changelog + spec prose) |
|---|---|
| `2024-11-05` | First public revision. HTTP+SSE transport, `initialize` handshake, sessions. |
| `2025-03-26` | **Streamable HTTP replaces HTTP+SSE** for new implementations; HTTP+SSE deprecated from this revision (deprecated registry, `deprecated.mdx`). Single POST endpoint, SSE response streams. |
| `2025-06-18` | Elicitation; **structured tool output** (`structuredContent`); OAuth protected-resource metadata; **batching removed**. |
| `2025-11-25` | Tasks (experimental, in core); URL-mode elicitation; `includeContext: "thisServer"/"allServers"` soft-deprecated. Last initialize-handshake revision. |
| `2026-07-28` | Current stable. The big one — see below. |

The `2026-07-28` changelog (Major changes) is required reading; its headline items:

1. **Sessions removed** from Streamable HTTP (`Mcp-Session-Id` gone); list endpoints no longer vary per-connection; cross-call state uses server-minted handles passed as ordinary tool arguments (SEP-2567).
2. **Stateless protocol**: `initialize` handshake removed; per-request `_meta` carries version, identity, capabilities (SEP-2575).
3. **`server/discover` added**; servers **MUST** implement it; clients **MAY** call it first (SEP-2575).
4. **`subscriptions/listen`** replaces the HTTP GET stream and `resources/subscribe`/`resources/unsubscribe`; notifications are opted-in per type and tagged with `io.modelcontextprotocol/subscriptionId` (SEP-2575).
5. **`ping`, `logging/setLevel`, `notifications/roots/list_changed` removed**; log level is per-request via `io.modelcontextprotocol/logLevel` in `_meta` (SEP-2575).
6. **Tasks move to an extension** (`io.modelcontextprotocol/tasks`): polling via `tasks/get`, client input via `tasks/update`; `tasks/result`/`tasks/list` gone (SEP-2663).
7. **MRTR (Multi Round-Trip Requests)** replaces server-initiated requests (`roots/list`, `sampling/createMessage`, `elicitation/create` as standalone server→client requests are superseded) (SEP-2322).
8. **`resultType` required on all results**: `"complete" | "input_required"`; absent field from older servers **MUST** be treated as `"complete"` (SEP-2322).
9. **SSE resumability removed** (`Last-Event-ID` gone); a broken stream loses the in-flight request; clients **MUST** re-issue with a new request ID (SEP-2575).

Minor changes worth memorizing: `extensions` field added to `ClientCapabilities`/`ServerCapabilities`; OpenTelemetry `_meta` keys (`traceparent`, `tracestate`, `baggage`) documented; deterministic tool ordering **SHOULD**; standard headers `Mcp-Method`/`Mcp-Name` required on Streamable HTTP; `ttlMs`/`cacheScope` caching hints required on list/read results; resource-not-found error renumbered `-32002` → `-32602` (SEP-2164); error-code allocation policy partitioning `-32000..-32019` (legacy) from `-32020..-32099` (spec-reserved).

Deprecations recorded in the same changelog (SEP-2577/SEP-2596): **Roots, Sampling, Logging** deprecated in `2026-07-28` with migration paths (tool params / resource URIs / config; direct LLM provider APIs; stderr + OpenTelemetry); HTTP+SSE reclassified Deprecated under the lifecycle policy; `includeContext` values reclassified; OAuth 2.0 Dynamic Client Registration deprecated in favor of Client ID Metadata Documents.

### 4.5 The SEP process

Changes are proposed as **Specification Enhancement Proposals** — markdown files in the `seps/` directory of the specification repository, with PR-derived numbering, sponsors, and status managed via PR labels (changelog, § Process changes, SEP-1850). The changelog cites SEPs inline; the ones this season keeps running into:

- **SEP-2322 — MRTR.** Server-initiated requests were removed because they force the server to hold per-client state (and force stateful load balancing). MRTR inverts the flow: the server replies to the *original* request with `InputRequiredResult` (`resultType: "input_required"`, `inputRequests` map, opaque `requestState`), and the client retries the original request with `inputResponses`. Chapter 02-04/02-05 implement it.
- **SEP-2575 — the stateless removals.** Sessions, `initialize`, `ping`, `logging/setLevel`, SSE resumability. The common thread: anything that made a request depend on prior requests.
- **SEP-2577 — deprecations.** Roots, Sampling, Logging. Features remain functional during a deprecation window but new implementations **SHOULD NOT** adopt them (deprecated registry, `deprecated.mdx`).
- **SEP-2663 — tasks extension.** Long-running operations move out of core into `io.modelcontextprotocol/tasks`, advertised via the `extensions` capability map.
- **SEP-2596 — feature lifecycle policy.** Defines **Active / Deprecated / Removed** states, a minimum twelve-month deprecation window, and the normative deprecated-features registry. "No features have been removed under this policy yet" (`deprecated.mdx`, § Removed).

### 4.6 How to read the spec

- **Keywords are normative.** "The key words MUST, MUST NOT, REQUIRED, SHALL, SHALL NOT, SHOULD, SHOULD NOT, RECOMMENDED, NOT RECOMMENDED, MAY, and OPTIONAL … are to be interpreted as described in BCP 14 [RFC2119][RFC8174] when, and only when, they appear in all capitals" (spec: *Specification*, `2026-07-28`, preamble). A sentence without capitals is informative.
- **`schema.ts` is the source of truth.** "The full specification of the protocol is defined as a TypeScript schema … This is the source of truth for all protocol messages and structures" (spec: *Base Protocol / Overview*, § Schema). The JSON Schema is generated from it. When prose and schema disagree, the schema wins; when you implement, you translate `schema.ts` interfaces into pydantic models — exactly what Chapter 02-03 does.
- **Every version-dependent statement names its revision.** The spec site is versioned by directory (`/specification/2026-07-28/…`); never cite a behavior without the revision.

### 4.7 The extension system

Beyond core, MCP defines optional extensions, "always opt-in and require explicit support from both client and server, negotiated through capabilities that clients declare on each request and servers declare in their `server/discover` result" (spec: *Specification*, `2026-07-28`, § Extensions). Notable: **Tasks** (`io.modelcontextprotocol/tasks`), **Skills over MCP**, **MCP Apps** (`io.modelcontextprotocol/ui`).

Mechanics (from `basic__versioning.mdx`, § Extension Negotiation):

- The `extensions` field of capabilities is a **map of extension identifiers to per-extension settings objects**; an empty settings object means "supported, no settings."
- Extension identifiers **MUST** follow the `_meta` key naming rules with a mandatory prefix.
- `_meta` key format: optional dotted prefix ending in `/`, then a name. Prefixes **SHOULD** use reverse DNS. Any prefix whose second label is `modelcontextprotocol` or `mcp` is **reserved** for MCP use — so `io.modelcontextprotocol/` is reserved, and `com.example.mcp/` is *not* (second label is `example`) (spec: *Base Protocol / Overview*, § `_meta`).
- If one party supports an extension and the other does not, the supporting party **MUST** either revert to core behavior or reject with an appropriate error; extensions **SHOULD** document their fallback.

## 5. Fundamental Concepts

1. **Host / Client / Server** — the three roles; one client per server; the host owns consent and orchestration (Chapter 02-02).
2. **Statelessness** — every request self-contained; cross-request state via explicit handles, never connection identity.
3. **Per-request negotiation** — `_meta` carries `io.modelcontextprotocol/protocolVersion` (required), `clientCapabilities` (required), `clientInfo` (optional) on every request in `2026-07-28`.
4. **`server/discover`** — the one RPC every server **MUST** implement; advertises `supportedVersions`, `capabilities`, identity, `instructions`.
5. **`resultType`** — every result carries `"complete"` or `"input_required"`; absent means `"complete"` (older servers).
6. **MRTR** — server needs input ⇒ reply with `InputRequiredResult`; client retries the original request with `inputResponses` + `requestState`.
7. **Extensions** — opt-in, prefixed identifiers, negotiated via the `extensions` capability map.
8. **Feature lifecycle** — Active → Deprecated (≥ 12 months) → Removed; the registry is normative.
9. **RFC 2119 discipline** — capitals are contract; lowercase is commentary.
10. **Revision dating** — protocol versions are dates (`2026-07-28`), and behavior is only meaningful relative to one.

## 6. Technical Architecture

Where things live in the modern (post-`2025-11-25`) stack:

```
┌──────────────────────────── MCP ecosystem ────────────────────────────┐
│                                                                       │
│  Host process (IDE, agent runtime, chat UI)                           │
│  ┌───────────────┐  ┌───────────────┐  ┌───────────────┐             │
│  │ Client 1      │  │ Client 2      │  │ Client N      │   1:1 each  │
│  │ (_meta per    │  │               │  │               │             │
│  │  request)     │  │               │  │               │             │
│  └──────┬────────┘  └──────┬────────┘  └──────┬────────┘             │
└─────────┼──────────────────┼──────────────────┼──────────────────────┘
          │ stdio            │ Streamable HTTP   │ Streamable HTTP
          │ (newline JSON)   │ (POST + SSE)      │
┌─────────▼───────┐  ┌───────▼─────────┐  ┌──────▼──────────┐
│ Server: files   │  │ Server: DB      │  │ Server: external│
│ MUST implement  │  │                 │  │ APIs            │
│ server/discover │  │                 │  │                 │
└─────────────────┘  └─────────────────┘  └─────────────────┘
```

Layering, top to bottom:

- **Primitives layer**: resources, prompts, tools (server features) — Chapters 02-05, 02-06.
- **Message layer**: JSON-RPC 2.0 constrained by MCP — Chapter 02-03.
- **Lifecycle layer**: version + extension negotiation, `server/discover`, legacy interop — Chapter 02-04.
- **Transport layer**: stdio and Streamable HTTP — Season 02 references these; deep transport work is a Season 03+ subject.
- **Governance layer**: SEPs, revisions, lifecycle policy — this chapter.

The design consequence of statelessness at each layer: a request may be retried, replayed, or routed to a different server instance with no coherence loss, *provided* the client re-issues with a new request ID and any server-minted handles are passed explicitly.

## 7. Internal Execution Details

What actually happens on the wire in the modern model, step by step:

1. **Client constructs a request.** Any method — say `tools/list`. It fills `params._meta` with `io.modelcontextprotocol/protocolVersion: "2026-07-28"`, `io.modelcontextprotocol/clientCapabilities: {...}`, and **SHOULD** include `clientInfo`. A request missing a required `_meta` field is malformed; the server **MUST** reject with `-32602` (spec: *Base Protocol / Overview*, § Per-request protocol fields).
2. **Optional discovery.** The client **MAY** first call `server/discover`, which returns `supportedVersions`, `capabilities`, `instructions`, `ttlMs`, `cacheScope`, and `_meta['io.modelcontextprotocol/serverInfo']` (spec: *Server Features / Discovery*, `2026-07-28`).
3. **Version check.** If the server does not implement the requested version, it **MUST** return `UnsupportedProtocolVersionError` (`-32022`) whose `data.supported` lists what it does support; the client **SHOULD** pick a mutually supported version and retry (spec: *Versioning and Compatibility*, `2026-07-28`).
4. **Capability check.** A server **MUST NOT** rely on capabilities the client has not declared; if it needs one, it returns `MissingRequiredClientCapabilityError` (`-32021`) with `data.requiredCapabilities` (spec: *Base Protocol / Overview*, § Per-request protocol fields).
5. **Dispatch and result.** The server replies with a result carrying `resultType` (`"complete"` normally) and **SHOULD** include `_meta['io.modelcontextprotocol/serverInfo']`.
6. **Input needed?** For `tools/call`, `resources/read`, `prompts/get` the server **MAY** instead return `InputRequiredResult`; the client gathers input and *retries the original request* (new JSON-RPC `id`) with `inputResponses` and the opaque `requestState` echoed back verbatim (spec: *Multi Round-Trip Requests*, `2026-07-28`).

Note what is *absent*: no `initialize`, no `notifications/initialized`, no session id, no capability cache. Every step is derivable from the single request in hand.

## 8. Diagrams

**The N×M problem and its collapse:**

```
WITHOUT MCP (N×M links)                    WITH MCP (N+M links)

  Apps: [IDE] [Chat] [Agent] [CI-bot]       Apps: [IDE] [Chat] [Agent] [CI-bot]
          \  |    /   |   /                           \  |    /   |   /
        bespoke integrations ×N×M                     [ MCP clients ]
          /  |    \   |   \                                |
  Sources: [Git] [DB] [Docs] [K8s] [Logs]                 ▼
                                             Servers: [Git] [DB] [Docs] [K8s] [Logs]
                                                      (one MCP server each)
```

**Revision timeline as a design ledger:**

```
2024-11-05 ──► 2025-03-26 ──► 2025-06-18 ──► 2025-11-25 ──► 2026-07-28 (stable)
   │              │               │               │                │
 first rev      Streamable      elicitation    tasks in core   STATELESS:
 HTTP+SSE       HTTP replaces   structured     URL elicitation sessions gone
 initialize     HTTP+SSE        tool output    (experimental)   initialize gone
 sessions       (deprecated)    batching                        server/discover
                                REMOVED                         MRTR, resultType
                                                                subscriptions/listen
                                                                Roots/Sampling/Logging
                                                                DEPRECATED
```

**SEP flow (change control):**

```
[problem]──►SEP draft (seps/*.md)──►PR + labels──►sponsor review──►accepted
                                                                    │
                        ┌───────────────────────────────────────────┤
                        ▼                                           ▼
              Active (normative in next revision)          Deprecated (registry,
                                                        ≥12-month window) ──► Removed
```

**Extension negotiation decision:**

```
client request _meta.clientCapabilities.extensions ─┬─ has "io.modelcontextprotocol/X"
                                                    │   and server/discover advertised X?
                                                    ├─ yes ──► use extension X
                                                    └─ no ───► core behavior OR reject
                                                               (extension SHOULD document fallback)
```

## 9. Code Examples

All examples: Python 3.12, pydantic v2, full type annotations, no MCP SDKs.

### 9.1 The revision timeline as an executable model

Model the changelog so your tooling can answer "which revision removed X?" — the same discipline as tracking API versions in infra automation.

```python
"""revision_timeline.py — MCP revision ledger, modeled from the 2026-07-28 changelog."""
from __future__ import annotations

from enum import StrEnum
from typing import Self

from pydantic import BaseModel, Field, model_validator


class ChangeKind(StrEnum):
    ADDED = "added"
    CHANGED = "changed"
    REMOVED = "removed"
    DEPRECATED = "deprecated"


class RevisionChange(BaseModel):
    """One changelog entry, attributed to its SEP when the changelog cites one."""
    kind: ChangeKind
    summary: str
    sep: str | None = None


class Revision(BaseModel):
    version: str  # e.g. "2026-07-28"
    changes: list[RevisionChange] = Field(default_factory=list)

    def removed(self) -> list[RevisionChange]:
        return [c for c in self.changes if c.kind is ChangeKind.REMOVED]

    def deprecated(self) -> list[RevisionChange]:
        return [c for c in self.changes if c.kind is ChangeKind.DEPRECATED]


TIMELINE: list[Revision] = [
    Revision(version="2024-11-05", changes=[
        RevisionChange(kind=ChangeKind.ADDED, summary="First revision: HTTP+SSE transport, initialize handshake, sessions"),
    ]),
    Revision(version="2025-03-26", changes=[
        RevisionChange(kind=ChangeKind.ADDED, summary="Streamable HTTP transport introduced"),
        RevisionChange(kind=ChangeKind.DEPRECATED, summary="HTTP+SSE transport deprecated", sep="SEP-2596 (reclassified)"),
    ]),
    Revision(version="2025-06-18", changes=[
        RevisionChange(kind=ChangeKind.ADDED, summary="Elicitation; structured tool output; OAuth protected-resource metadata"),
        RevisionChange(kind=ChangeKind.REMOVED, summary="JSON-RPC batching removed"),
    ]),
    Revision(version="2025-11-25", changes=[
        RevisionChange(kind=ChangeKind.ADDED, summary="Tasks (experimental, in core); URL-mode elicitation"),
        RevisionChange(kind=ChangeKind.DEPRECATED, summary='includeContext "thisServer"/"allServers" soft-deprecated'),
    ]),
    Revision(version="2026-07-28", changes=[
        RevisionChange(kind=ChangeKind.REMOVED, summary="Protocol-level sessions and Mcp-Session-Id header", sep="SEP-2567"),
        RevisionChange(kind=ChangeKind.REMOVED, summary="initialize/notifications/initialized handshake", sep="SEP-2575"),
        RevisionChange(kind=ChangeKind.ADDED, summary="server/discover (servers MUST implement)", sep="SEP-2575"),
        RevisionChange(kind=ChangeKind.ADDED, summary="subscriptions/listen replaces GET stream and resources/subscribe", sep="SEP-2575"),
        RevisionChange(kind=ChangeKind.REMOVED, summary="ping, logging/setLevel, notifications/roots/list_changed", sep="SEP-2575"),
        RevisionChange(kind=ChangeKind.CHANGED, summary="Tasks moved to extension io.modelcontextprotocol/tasks", sep="SEP-2663"),
        RevisionChange(kind=ChangeKind.ADDED, summary="MRTR replaces server-initiated requests", sep="SEP-2322"),
        RevisionChange(kind=ChangeKind.ADDED, summary="resultType required on all results", sep="SEP-2322"),
        RevisionChange(kind=ChangeKind.REMOVED, summary="SSE resumability (Last-Event-ID)", sep="SEP-2575"),
        RevisionChange(kind=ChangeKind.DEPRECATED, summary="Roots, Sampling, Logging deprecated", sep="SEP-2577"),
    ]),
]


class RevisionLedger(BaseModel):
    revisions: list[Revision]

    @model_validator(mode="after")
    def _check_ordering(self) -> Self:
        versions = [r.version for r in self.revisions]
        if versions != sorted(versions):
            raise ValueError("revisions must be in chronological order")
        return self

    def first_revision_where(self, predicate) -> str | None:
        for rev in self.revisions:
            if any(predicate(c) for c in rev.changes):
                return rev.version
        return None


LEDGER = RevisionLedger(revisions=TIMELINE)

if __name__ == "__main__":
    print("Removed in 2026-07-28:")
    for change in LEDGER.revisions[-1].removed():
        print(f"  - {change.summary} ({change.sep or 'no SEP'})")
    print("First revision with MRTR:",
          LEDGER.first_revision_where(lambda c: "MRTR" in c.summary))
```

### 9.2 `_meta` key naming and extension identifiers, enforced

The spec's `_meta` rules are machine-checkable. This validator enforces the prefix/name grammar and the reserved-prefix rule — the exact logic a gateway would run before trusting a vendor extension key.

```python
"""meta_keys.py — validate _meta key names and extension identifiers per 2026-07-28."""
from __future__ import annotations

import re

# Name segment: begins/ends alphanumeric; interior may contain -, _, ., alphanumerics.
_NAME_RE = re.compile(r"^[a-zA-Z0-9]([a-zA-Z0-9._-]*[a-zA-Z0-9])?$")
# Prefix labels: start with letter, end letter-or-digit, interior letters/digits/hyphens.
_LABEL_RE = re.compile(r"^[a-zA-Z][a-zA-Z0-9-]*[a-zA-Z0-9]$")

RESERVED_SECOND_LABELS = frozenset({"modelcontextprotocol", "mcp"})


def split_meta_key(key: str) -> tuple[str | None, str]:
    """Split '_meta' key into (prefix, name). Raises ValueError on malformed keys.

    Grammar (spec: Base Protocol / Overview, § _meta, revision 2026-07-28):
      prefix := label ('.' label)* '/'   (reverse-DNS recommended)
      name   := alphanumeric [interior] alphanumeric | empty
    """
    if "/" in key:
        prefix, _, name = key.rpartition("/")
        if not prefix:
            raise ValueError(f"key {key!r}: prefix must not be empty when '/' present")
        labels = prefix.split(".")
        for label in labels:
            if not _LABEL_RE.match(label):
                raise ValueError(f"key {key!r}: invalid prefix label {label!r}")
        return prefix, name
    if key and not _NAME_RE.match(key):
        raise ValueError(f"key {key!r}: invalid name segment")
    return None, key


def is_reserved(key: str) -> bool:
    """True when the key sits in the MCP-reserved prefix space.

    A prefix is reserved when its SECOND dot-separated label is
    'modelcontextprotocol' or 'mcp' — e.g. io.modelcontextprotocol/ is reserved,
    com.example.mcp/ is not (second label is 'example').
    """
    prefix, _ = split_meta_key(key)
    if prefix is None:
        return key in {"traceparent", "tracestate", "baggage"}  # OTel exception
    labels = prefix.split(".")
    return len(labels) >= 2 and labels[1].lower() in RESERVED_SECOND_LABELS


def validate_extension_id(ext_id: str) -> None:
    """Extension identifiers MUST follow _meta key naming rules, prefix mandatory."""
    prefix, name = split_meta_key(ext_id)
    if prefix is None:
        raise ValueError(f"extension id {ext_id!r}: mandatory prefix missing")


if __name__ == "__main__":
    for key in [
        "io.modelcontextprotocol/protocolVersion",
        "io.modelcontextprotocol/tasks",
        "com.example.corp/tenant-id",
        "com.example.mcp/thing",       # NOT reserved: second label is 'example'
        "dev.mcp/thing",                # reserved: second label is 'mcp'
        "traceparent",
    ]:
        prefix, name = split_meta_key(key)
        print(f"{key:45s} prefix={prefix!r:30s} reserved={is_reserved(key)}")
    validate_extension_id("io.modelcontextprotocol/tasks")
    try:
        validate_extension_id("tasks")  # no prefix -> must raise
    except ValueError as exc:
        print("rejected:", exc)
```

### 9.3 Extension negotiation as a compatibility gate

Encode the `extensions` capability map rules: opt-in on both sides, empty settings object = supported, fallback-or-reject when one side lacks support (spec: *Versioning and Compatibility*, § Extension Negotiation, `2026-07-28`).

```python
"""extension_negotiation.py — decide usable extensions for a request."""
from __future__ import annotations

from dataclasses import dataclass

ExtensionSettings = dict[str, object]          # per-extension settings object
ExtensionMap = dict[str, ExtensionSettings]    # id -> settings


@dataclass(frozen=True)
class NegotiationOutcome:
    usable: ExtensionMap
    client_only: tuple[str, ...]
    server_only: tuple[str, ...]


def negotiate_extensions(
    client_extensions: ExtensionMap,
    server_extensions: ExtensionMap,
) -> NegotiationOutcome:
    """Both sides must opt in; an empty settings object means 'supported, no settings'.

    Per the spec, if one party supports an extension and the other does not,
    the supporting party MUST either revert to core behavior or reject the
    request with an appropriate error. This function reports the facts; policy
    (revert vs reject) belongs to the caller.
    """
    usable: ExtensionMap = {}
    for ext_id, settings in client_extensions.items():
        if ext_id in server_extensions:
            # Server settings win for server-side behavior; client settings are
            # what the client declared per-request. Both being present = agreed.
            usable[ext_id] = settings or server_extensions[ext_id]
    client_only = tuple(sorted(set(client_extensions) - set(server_extensions)))
    server_only = tuple(sorted(set(server_extensions) - set(client_extensions)))
    return NegotiationOutcome(usable=usable, client_only=client_only, server_only=server_only)


def describe(outcome: NegotiationOutcome) -> str:
    lines = ["Extension negotiation:"]
    for ext_id in sorted(outcome.usable):
        lines.append(f"  [usable]    {ext_id} settings={outcome.usable[ext_id]}")
    for ext_id in outcome.client_only:
        lines.append(f"  [client-only -> core fallback or reject] {ext_id}")
    for ext_id in outcome.server_only:
        lines.append(f"  [server-only -> client never invokes]   {ext_id}")
    return "\n".join(lines)


if __name__ == "__main__":
    client = {
        "io.modelcontextprotocol/tasks": {},
        "io.modelcontextprotocol/ui": {"mimeTypes": ["text/html;profile=mcp-app"]},
        "com.example.corp/bulk-export": {"maxRows": 1000},
    }
    server = {
        "io.modelcontextprotocol/tasks": {},
        "com.example.corp/bulk-export": {},
    }
    print(describe(negotiate_extensions(client, server)))
    # Expected: tasks + bulk-export usable; ui is client-only -> core fallback.
```

## 10. Practical Engineering Scenarios

- **Platform team standardizing AI integrations.** You run 6 internal LLM apps and 20 data sources. Adopting MCP moves you from 120 integrations to 26. Your job: publish an internal MCP server template (Chapter 02-05/02-06) and a client library wrapper — raw protocol first, so you can debug any vendor's server with `curl` and `jq`.
- **Multi-revision fleet.** Your gateway fronts servers written against `2025-11-25` (initialize-based) and `2026-07-28` (per-request `_meta`). The compatibility matrix in *Versioning and Compatibility* (`2026-07-28`) is your routing table; a modern client hitting a legacy server fails, so the gateway probes with `server/discover` on stdio or inspects `400` bodies on HTTP before dispatch.
- **Deprecation watch.** You use Roots and Logging today. The registry says both are deprecated in `2026-07-28` with earliest removal on-or-after `2027-07-28`. Migration: pass directories via tool parameters or resource URIs; log to stderr (stdio) or OpenTelemetry. Put this in your quarterly planning now — the window is contractual.
- **Extension rollout.** Long-running batch jobs need the tasks extension (`io.modelcontextprotocol/tasks`). Client and server both advertise it in `extensions`; clients that don't, get core behavior (synchronous tools) — the graceful-degradation path the spec mandates.

## 11. Common Mistakes

1. **Treating MCP as "JSON-RPC with extra steps."** The constraints matter: no batching (removed `2025-06-18`), named params only, non-null IDs, `_meta` required fields. A Season-01 dispatcher dropped in unmodified will produce malformed requests in `2026-07-28`.
2. **Assuming a session exists.** Post-`2026-07-28` there is no `initialize`, no `Mcp-Session-Id`, no capability cache. Storing "negotiated capabilities" per connection is a spec violation, not an optimization.
3. **Confusing deprecated with removed.** Roots/Sampling/Logging still work in `2026-07-28`; nothing has been removed under the lifecycle policy yet. But new implementations **SHOULD NOT** adopt them.
4. **Citing behavior without a revision.** "MCP supports batching" was true in `2024-11-05` and false since `2025-06-18`. Every claim in your design docs needs a version date.
5. **Reading `MAY` as `MUST`.** Clients **MAY** call `server/discover` — meaning they can also skip it and invoke RPCs inline, handling `-32022`. Building a hard dependency on discovery makes your client brittle against servers that only implement the minimum.
6. **Inventing extension keys without a prefix.** `tasks` is invalid; `io.modelcontextprotocol/tasks` is reserved for the official extension, and your own must use a vendor prefix like `com.example.corp/…`.

## 12. Security Implications

- **The trust model is host-enforced, not protocol-enforced.** "While MCP itself cannot enforce these security principles at the protocol level, implementors **SHOULD**" build consent flows, document security implications, and apply access controls (spec: *Specification*, `2026-07-28`, § Security and Trust & Safety). The protocol gives you the vocabulary (capabilities, annotations); you supply the policy.
- **User consent and control** are listed first among the key principles: users must explicitly consent to data access and operations; hosts must obtain consent before exposing user data to servers or invoking any tool.
- **Statelessness is a security feature.** With no session, there is no session-hijacking surface at the protocol level; every request re-asserts its own version and capabilities, so a replayed request cannot inherit a prior request's authority.
- **Self-reported identity is not authentication.** `clientInfo`/`serverInfo` "are self-reported … **SHOULD NOT** be relied on for security decisions" (spec: *Base Protocol / Overview*, § Per-request/per-response protocol fields). Log them; never authorize on them.
- **Extension keys are a namespace attack surface.** The reserved-prefix rule exists so a malicious server cannot smuggle keys that look official (`dev.mcp/…` is reserved). Validate keys before honoring them.

## 13. Performance Considerations

- **Statelessness trades per-request bytes for horizontal scale.** Every request carries `_meta` (version + capabilities + identity). That is a few hundred bytes — negligible next to the JSON body of a tool call — and it buys you any-cast routing, restart-safe retries, and no sticky sessions at the LB.
- **Deterministic tool ordering is a cache optimization.** Servers **SHOULD** return tools in deterministic order so clients can cache the list and improve LLM prompt-cache hit rates (changelog, Minor changes, item 3). For an infra audience: this is ETag-stability thinking applied to model context.
- **`ttlMs`/`cacheScope` cut polling.** List/read results carry freshness hints; clients avoid re-fetching within the TTL, and notifications invalidate early (spec: *Server Utilities / Caching*, `2026-07-28`).
- **MRTR removes stateful load balancing.** Because the server encodes needed context in `requestState` and the client echoes it on retry, any backend can serve the retry — no affinity required. This is the performance rationale behind SEP-2322.

## 14. Engineering Trade-offs

- **Stateless vs. sessionful.** Sessions give you cheaper per-request envelopes and one-time negotiation; statelessness gives you LB freedom, trivial retries, and simpler failover. MCP chose statelessness in `2026-07-28` and pays for it with per-request `_meta` and explicit handles for cross-call state.
- **Stable core vs. rich core.** Tasks were experimental in core (`2025-11-25`) and moved to an extension (`2026-07-28`). Extensions keep the core auditable and let features ship at their own risk — at the cost of a negotiation step and fallback logic in every implementation.
- **Breaking change vs. compat burden.** Removing `initialize` broke every client written against `2024-11-05`..`2025-11-25`. The spec's answer: dual-era implementations (Chapter 02-04) plus a ≥12-month deprecation policy — the same strategy you use for API versioning, now formalized in SEP-2596.
- **JSON-RPC 2.0 vs. a bespoke envelope.** Reuse buys battle-tested semantics, tooling, and a tiny spec surface; it costs the ability to fix JSON-RPC's warts (e.g., no standard batching story after removal, integer/string ID duality). MCP accepted the warts and constrained the envelope instead.

## 15. Official References

All URLs accessed 2026-12-19. Revision-pinned pages are the normative sources for this chapter.

- MCP Specification — overview (hosts/clients/servers, JSON-RPC base, RFC 2119): https://modelcontextprotocol.io/specification/2026-07-28/ — revision `2026-07-28`.
- Key Changes (changelog) — revision timeline and SEP attributions: https://modelcontextprotocol.io/specification/2026-07-28/changelog
- Base Protocol / Overview — messages, statelessness, `_meta`, JSON Schema usage: https://modelcontextprotocol.io/specification/2026-07-28/basic
- Versioning and Compatibility — version + extension negotiation, backward compatibility: https://modelcontextprotocol.io/specification/2026-07-28/basic/versioning
- Architecture — core components and design principles: https://modelcontextprotocol.io/specification/2026-07-28/architecture
- Deprecated Features registry (normative): https://modelcontextprotocol.io/specification/2026-07-28/deprecated
- Canonical TypeScript schema (source of truth): https://github.com/modelcontextprotocol/modelcontextprotocol/blob/main/schema/2026-07-28/schema.ts (repo: `modelcontextprotocol/modelcontextprotocol`; the spec site also mirrors it under `modelcontextprotocol/specification`).
- Language Server Protocol (inspiration reference): https://microsoft.github.io/language-server-protocol/
- RFC 2119 / RFC 8174 via BCP 14: https://datatracker.ietf.org/doc/html/bcp14

## 16. Practical Exercises

Work through `exercises/exercise-02-01.md` (est. 3–4 h). Highlights:

- **E1 (basic):** extend the revision ledger with a query API ("what did revision R remove?").
- **E2 (basic):** build a `_meta` key linter that flags reserved-prefix violations in third-party payloads.
- **E3 (intermediate, design):** write a one-page RFC for adopting MCP in a fictional platform team, arguing N×M → N+M with real numbers.
- **E4 (debugging):** a "conformance" script that scans a directory of JSON request fixtures and reports which ones are malformed for `2026-07-28` (missing `_meta` fields, batched arrays, positional params) — find the planted bugs.
- **E5 (advanced):** implement a dual-era decision function (modern vs. legacy probe outcomes) that Chapter 02-04 will reuse.

## 17. Knowledge Review

1. **Q: What three bullet points define MCP's base protocol in `2026-07-28`?**
   A: JSON-RPC message format; stateless, self-contained requests; per-request capability negotiation (spec: *Specification*, Key Details).
2. **Q: Which revision removed batching, and which removed the `initialize` handshake?**
   A: Batching was removed in `2025-06-18`; the `initialize`/`notifications/initialized` handshake was removed in `2026-07-28` (SEP-2575, per the changelog).
3. **Q: Is `com.example.mcp/feature` a reserved `_meta` prefix?**
   A: No. A prefix is reserved only when its *second* dot-separated label is `modelcontextprotocol` or `mcp`; here the second label is `example` (spec: *Base Protocol / Overview*, § `_meta`).
4. **Q: What does SEP-2596 guarantee about deprecated features?**
   A: A minimum twelve-month deprecation window and a normative registry; deprecated features remain functional, new implementations **SHOULD NOT** adopt them, and nothing has been removed under the policy yet (`deprecated.mdx`).
5. **Q: Why does MRTR (SEP-2322) improve deployability?**
   A: It replaces server-initiated requests with in-reply `InputRequiredResult` + client retry, so the server holds no per-conversation state and retries can be served by any instance — no stateful load balancing.

## 18. Chapter Examination

Take the graded quiz at `assessments/season-02/quizzes/quiz-02-01.md` (10 multiple-choice + 2 short-answer items, 70% pass mark). It covers: the N×M argument, the five revisions and their headline changes, SEP examples, RFC 2119 discipline, `_meta` key grammar, and the extension negotiation rules. Then proceed to Chapter 02-02, where the host/client/server roles get the same rigorous treatment.
