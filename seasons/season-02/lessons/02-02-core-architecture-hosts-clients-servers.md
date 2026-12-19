# Chapter 02-02 — Core Architecture: Hosts, Clients, Servers

```yaml
chapter_code: "02-02"
title: "Core Architecture: Hosts, Clients, Servers"
season: "Season 02 — MCP Architecture and Official Specifications"
estimated_time: "4–6 hours"
prerequisites:
  - "Chapter 02-01 (protocol engineering, revision timeline, extension system)"
  - "Season 01: 01-05-concurrency-and-async-models, 01-06-python-asyncio-engineering (async patterns)"
spec_revision: "2026-07-28 (current stable); legacy 2025-11-25 behavior cited explicitly"
exercise_file: "exercises/exercise-02-02.md"
quiz_file: "assessments/season-02/quizzes/quiz-02-02.md"
```

## 1. Chapter Introduction

Season 01 taught you that a protocol's *roles* determine its failure modes. Your HTTP/SSE server on raw asyncio was simultaneously the transport, the dispatcher, and the policy engine — one process, three hats. MCP refuses that conflation. It names three roles — **host**, **client**, **server** — and assigns each a narrow jurisdiction. The spec's architecture page opens with exactly this: "MCP follows a client-host-server architecture where each host can run multiple client instances. MCP is a stateless protocol: every request is self-contained and carries its own protocol version and capabilities" (spec: *Architecture*, revision `2026-07-28`).

This chapter is the map of *what lives where*. The host is the LLM application — the IDE, the agent runtime, the chat UI — and it is the security boundary. Clients are its connectors, each pinned 1:1 to exactly one server. Servers are the capability providers: files, databases, external APIs. If you have ever operated a service mesh, the topology will feel familiar: host ≈ control plane + user consent surface, client ≈ sidecar, server ≈ upstream. The difference is that MCP encodes the boundary in the protocol's bones, not in deployment YAML.

We will spend serious time on the trust model, because it is the part infra engineers most often get wrong: MCP **cannot** enforce security at the protocol level — the spec says so in plain words — so the host must. User consent, server isolation, and least privilege are host obligations with protocol vocabulary. We connect this to Season 01's process-boundary work: the same reasons you sandboxed your Ops Assistant's tool executor apply here, with sharper teeth.

**Sources used in this chapter** (local corpus, verified 2026-12-19): `index.mdx`, `architecture__index.mdx`, `basic__index.mdx`, `basic__versioning.mdx`, `server__discover.mdx`, `schema.ts`.

## 2. Learning Objectives

By the end of this chapter you will be able to:

1. **Define the three roles precisely** — host, client, server — with the responsibilities the architecture page assigns each, and state the 1:1 client-server rule.
2. **Explain the 2026-07-28 stateless per-request model** and contrast it with the legacy (`2025-11-25` and earlier) session-scoped model.
3. **Trace the modern capability flow**: `clientCapabilities` in every request's `_meta`, server capabilities in `server/discover`, capability-gated behavior.
4. **Apply the trust model**: user consent and control, data privacy, tool safety — and explain why annotations and `serverInfo` are untrusted inputs.
5. **Compare MCP with LSP** — what was inherited, what was deliberately changed.
6. **Build** a host/client skeleton in raw Python 3.12: a host that manages multiple 1:1 clients, a per-request `_meta` injection layer, and a capability-gated dispatcher with the `-32021` error path.

## 3. Prerequisites

- **Season 01 artifacts**:
  - Process boundaries and sandboxing — `seasons/season-01/lessons/01-01-protocols-apis-and-system-boundaries.md`
  - Asyncio engineering — `seasons/season-01/lessons/01-06-python-asyncio-engineering.md`
  - Tool-calling loop — `seasons/season-01/lessons/01-14-function-calling-structured-outputs-tool-use.md`
- **Chapter 02-01** of this season: revision timeline, `_meta` key grammar, extension negotiation.
- **Software**: Python 3.12, `pydantic` v2, `httpx`, `pytest`. No MCP SDKs.
- **Conceptual**: you should be able to explain what a sidecar/control-plane split buys you, because this chapter leans on that analogy repeatedly.

## 4. Theory: Detailed Explanation

### 4.1 The three roles, verbatim from the spec

The spec's overview page (index, `2026-07-28`) defines the cast in four lines: communication is established between "**Hosts**: LLM applications that initiate connections", "**Clients**: Connectors within the host application", and "**Servers**: Services that provide context and capabilities". The architecture page then expands each role's duties. Summarized with citations:

**Host** — the container and coordinator. It (1) creates and manages multiple client instances, (2) controls client connection permissions and lifecycle, (3) enforces security policies and consent requirements, (4) handles user authorization decisions, (5) coordinates AI/LLM integration, and (6) manages context aggregation across clients (spec: *Architecture*, § Host).

**Client** — created by the host, bound to exactly one server. It (1) communicates with exactly one server, (2) attaches protocol version and capabilities to every request, (3) routes protocol messages bidirectionally, (4) manages subscriptions and notifications, and (5) maintains security boundaries between servers (spec: *Architecture*, § Clients). "A host application creates and manages multiple clients, with each client having a 1:1 relationship with a particular server" (same page).

**Server** — the capability provider. It (1) exposes resources, tools, and prompts via MCP primitives, (2) operates independently with focused responsibilities, (3) requests client input (e.g. elicitation) via `InputRequiredResult` within a reply, (4) must respect security constraints, and (5) can be local processes or remote services (spec: *Architecture*, § Servers).

One nuance that matters for implementers: the footnote on the server bullet — sampling and roots requests are *also* delivered via `InputRequiredResult`, "but both are deprecated as of protocol version `2026-07-28` and should not be used in new implementations" (same page, footnote).

### 4.2 The stateless per-request model vs. legacy session state

In `2026-07-28` there is no protocol session. The client attaches "protocol version and capabilities to every request" (architecture page, § Clients), the server reads them from `_meta` on each request, and neither side may infer anything from prior traffic. From `basic__index.mdx` (§ Statelessness):

- Servers **MUST NOT** rely on prior requests over the same connection to establish context (capabilities, protocol version, client identity).
- Servers **SHOULD** be prepared to handle requests associated with multiple tasks, threads, or conversations.
- Servers **SHOULD NOT** require a client to reuse the same connection or process for related operations.
- Clients **SHOULD NOT** use an individual task, thread, or conversation as the lifetime boundary for the stdio process.
- State spanning multiple requests **MUST** be referenced by an explicit identifier the client passes on each request.

The spec's note is blunt: "an open connection, such as a STDIO process, is not a conversation or session: clients may interleave unrelated requests on the same transport, and a server must not treat connection or process identity as a proxy for conversation or session continuity."

The **legacy** model (`2025-11-25` and earlier) was session-scoped: an `initialize` handshake established protocol version, capabilities, and identity once per connection (stdio process or HTTP session with `Mcp-Session-Id`); `notifications/initialized` completed it; capabilities then applied for the session's lifetime. The `2026-07-28` changelog records the removal (SEP-2575) and Chapter 02-04 teaches the legacy handshake as the interop path — a dual-era client must still speak it.

### 4.3 The modern capability flow

Capabilities are per-request facts, not connection facts:

1. **Client → server, every request**: `params._meta` carries `io.modelcontextprotocol/protocolVersion` (**required**), `io.modelcontextprotocol/clientCapabilities` (**required**), `io.modelcontextprotocol/clientInfo` (optional; clients **SHOULD** include it) (spec: *Base Protocol / Overview*, § Per-request protocol fields, `2026-07-28`).
2. **Server → client, on demand**: `server/discover` returns `supportedVersions`, `capabilities` (tools/resources/prompts plus `extensions`), `instructions`, and caching hints. Servers **MUST** implement it; clients **MAY** call it before anything else or invoke RPCs inline (spec: *Server Features / Discovery*, `2026-07-28`).
3. **Server → client, every result**: servers **SHOULD** include `io.modelcontextprotocol/serverInfo` in each result's `_meta` (spec: *Base Protocol / Overview*, § Per-response protocol fields).
4. **Enforcement**: a server **MUST NOT** rely on capabilities the client has not declared. If a request needs a missing capability, the server **MUST** return `MissingRequiredClientCapabilityError` (`-32021`) with `data.requiredCapabilities` listing what is missing; on HTTP the status **MUST** be `400 Bad Request` (same page).

The architecture page's capability section adds the design intent: "Each capability unlocks specific protocol features on a per-request basis" — implemented server features must be advertised in capabilities, resource update notifications require a `subscriptions/listen` stream, and tool invocation requires the server's `tools` capability.

### 4.4 The trust model

The spec's Security and Trust & Safety section (index page, `2026-07-28`) defines three principles:

1. **User Consent and Control** — users must explicitly consent to and understand all data access and operations; users must retain control over what data is shared and what actions are taken; implementors should provide clear UIs for reviewing and authorizing activities.
2. **Data Privacy** — hosts must obtain explicit user consent before exposing user data to servers; hosts must not transmit resource data elsewhere without consent; user data should be protected with appropriate access controls.
3. **Tool Safety** — tools represent arbitrary code execution; descriptions of tool behavior (including annotations) should be considered untrusted unless from a trusted server; hosts must obtain explicit user consent before invoking any tool.

Then the sentence that should be pinned above every implementer's desk: "While MCP itself cannot enforce these security principles at the protocol level, implementors **SHOULD**: [build consent flows, document implications, implement access controls, follow best practices, consider privacy]." The protocol is a *vocabulary for policy*, not the policy.

Isolation is architectural: design principle 3 on the architecture page — "Servers should not be able to read the whole conversation, nor 'see into' other servers. Servers receive only necessary contextual information; full conversation history stays with the host; each server maintains isolation; cross-server interactions are controlled by the host" (spec: *Architecture*, § Design Principles). This is why the host, not the client, owns context aggregation: no client can leak what it was never given.

### 4.5 What lives where (the responsibility matrix)

| Concern | Host | Client | Server |
|---|---|---|---|
| User consent & authorization UI | **owns** | displays via host callbacks | never |
| LLM orchestration / model choice | **owns** | relays | never |
| Context aggregation across servers | **owns** | routes own server's data | own resources only |
| Per-request `_meta` (version, caps) | configures | **attaches** | validates |
| `server/discover` | optional pre-fetch | **MAY** call | **MUST** implement |
| Tool execution | consent gate | invokes `tools/call` | **executes** |
| Resource data | consent gate | fetches `resources/read` | **serves** |
| Subscriptions demux | UI updates | **correlates by `subscriptionId`** | tags |
| Security boundary between servers | **enforces** | maintains | respects |

### 4.6 Comparison with LSP

Inherited from LSP (per the spec's own overview): standardize an ecosystem by fixing the *integration* contract, not the tooling; one thin protocol; a per-server connector inside the host application; JSON-RPC as the envelope; capability-gated features. Departures:

| Aspect | LSP | MCP (`2026-07-28`) |
|---|---|---|
| Session | long-lived, stateful per process | stateless; per-request `_meta` |
| Negotiation | once, at `initialize` | every request (legacy interop via `initialize`) |
| Server→client requests | yes (e.g. `workspace/configuration`) | no — replaced by MRTR replies (SEP-2322) |
| Discovery | implicit in `initialize` result | `server/discover` (MUST implement) |
| Transport | stdio + custom sockets | stdio + Streamable HTTP (POST/SSE) |
| Security model | trusted local tooling | explicit trust/consent model for arbitrary data access |

## 5. Fundamental Concepts

1. **Host** — LLM application; owns consent, policy, orchestration, context aggregation.
2. **Client** — host-created connector; 1:1 with one server; attaches per-request `_meta`; demultiplexes notifications by `io.modelcontextprotocol/subscriptionId`.
3. **Server** — capability provider (tools/resources/prompts); `server/discover` is mandatory.
4. **1:1 rule** — each client talks to exactly one server; multiple servers means multiple clients.
5. **Per-request capability flow** — `clientCapabilities` required in every request's `_meta`; servers gate on them; `-32021` for missing.
6. **Statelessness** — no session, no connection-identity semantics; explicit handles for cross-request state.
7. **Server isolation** — a server sees only what it is sent; never the whole conversation, never other servers.
8. **Untrusted metadata** — annotations, `clientInfo`, `serverInfo` are self-reported and advisory.
9. **Design principles** — servers easy to build, composable, isolated; features progressive via capabilities.
10. **Dual-era** — implementations supporting both modern (per-request) and legacy (initialize) protocol revisions.

## 6. Technical Architecture

A full deployment view of the modern model, with the trust boundary drawn explicitly:

```
┌───────────────────────── HOST PROCESS ─────────────────────────┐
│  ┌────────────────┐                                            │
│  │ LLM runtime    │  Ollama / provider API (Season 01 loop)    │
│  └───────┬────────┘                                            │
│          │ model↔tool decisions                                │
│  ┌───────▼──────────────────────────────────────────────┐     │
│  │ Host core: consent gate · policy · context aggregation│     │
│  └──┬───────────────┬──────────────────┬────────────────┘     │
│     │               │                  │                       │
│  ┌──▼───┐       ┌──▼───┐          ┌───▼──┐   each client:      │
│  │Clnt A│       │Clnt B│          │Clnt C│   1:1 with ONE      │
│  │+meta │       │+meta │          │+meta │   server; attaches  │
│  └──┬───┘       └──┬───┘          └───┬──┘   version+caps per  │
└─────┼──────────────┼──────────────────┼─────────────────────────┘
      │ stdio        │ Streamable HTTP  │ Streamable HTTP
      │ (subprocess) │ POST /mcp        │ POST /mcp (+SSE streams)
┌─────▼─────┐  ┌─────▼──────┐     ┌─────▼──────┐
│ Server:   │  │ Server:    │     │ Server:    │
│ filesystem│  │ postgres   │     │ pagerduty  │
│ tools/res │  │ tools      │     │ tools      │
│ MUST impl │  │            │     │            │
│ discover  │  │            │     │            │
└───────────┘  └────────────┘     └────────────┘
   TRUST: each server is an independent trust domain. The host is the
   only component that sees the whole conversation and every server.
```

Message flow in the modern model (architecture page, § Capability Negotiation sequence):

```
Host ──► Client: user/model action
Client ──► Server: request (_meta: protocolVersion, clientCapabilities)
Server ──► Client: result (resultType: "complete", _meta: serverInfo)
   [optional pre-step] Client ──► Server: server/discover
   [if input needed]   Server ──► Client: InputRequiredResult
                        Client ──► Server: retry w/ inputResponses (new id)
   [optional]          Client ──► Server: subscriptions/listen (filter)
                        Server ──► Client: notifications tagged subscriptionId
```

## 7. Internal Execution Details

Walking a `tools/list` call through the roles, modern model, stdio transport:

1. **Host** decides the model needs tool inventory. It asks *its* client for server A's tools — the host never speaks the protocol itself.
2. **Client** builds the request: `{"jsonrpc":"2.0","id":41,"method":"tools/list","params":{"_meta":{"io.modelcontextprotocol/protocolVersion":"2026-07-28","io.modelcontextprotocol/clientInfo":{"name":"ops-host","version":"1.4.0"},"io.modelcontextprotocol/clientCapabilities":{}}}}`. Two `_meta` fields are required (`protocolVersion`, `clientCapabilities`); `clientInfo` is a **SHOULD**. A request missing required fields is malformed — server rejects with `-32602` (spec: *Base Protocol / Overview*, § Per-request protocol fields).
3. **Client** writes one newline-delimited JSON line to the subprocess's stdin. Nothing else may appear on stdin (stdio transport rules).
4. **Server** parses, validates `_meta`, checks the version (unsupported ⇒ `-32022` `UnsupportedProtocolVersionError` with `supported` list), checks capabilities needed by the method, and dispatches to its tool registry.
5. **Server** replies on stdout: a result with `resultType: "complete"`, the `tools` array, pagination cursor if any, caching hints (`ttlMs`, `cacheScope`), and **SHOULD** include `_meta['io.modelcontextprotocol/serverInfo']`.
6. **Client** correlates by `id` 41, applies its cache (fresh within `ttlMs`), and returns the list to the host, which merges it with other clients' lists for the model — *prefixing tool names per server*, because "the server `name` (from `serverInfo`) is not guaranteed to be unique across servers and **SHOULD NOT** be relied upon for disambiguation" (spec: *Server Features / Tools*, tool-name note, `2026-07-28`).

Legacy (`2025-11-25`) differences at each step: step 2 would carry no per-request `_meta` (capabilities were declared once at `initialize`); step 4 would instead consult session state captured during the handshake; and on HTTP the request would carry a `Mcp-Session-Id` header minted by the server. In `2026-07-28` all three are gone.

## 8. Diagrams

**Consent gate before a tool invocation:**

```
Model: "restart the canary pod"
   │
   ▼
Host: resolve tool → client C (server: k8s)  ── policy check
   │                                            │ consent?
   │                        ┌───────────────────┤
   │                        ▼ no                ▼ yes
   │                    deny + explain     ┌────────────┐
   │                                       │ Client C   │
   │                                       │ tools/call │
   │                                       └─────┬──────┘
   │                                             ▼
   │                                       Server executes
   │                                             │
   └──────────── result / isError ◄──────────────┘
```

**Context aggregation with isolation (three servers, one conversation):**

```
Conversation: [system] [user] [assistant] [tool_result_A] [assistant] ...
                                        │
                 host copies ONLY the slices each server is authorized to see
                                        │
   ┌────────────────────┬───────────────┴──────────────┐
   ▼                    ▼                              ▼
 Client A sees      Client B sees                 Client C sees
 tool_result_A      nothing from A or C            nothing from A/B
 (its own output)   (fresh request only)           (fresh request only)
```

**Dual-era decision (from basic__versioning.mdx, § Backward Compatibility):**

```
            ┌─ modern request ─► recognized modern error (-32022 etc.)?
            │        yes ──► MODERN server; retry w/ supported version
 client ────┤
            │        no  ──► LEGACY server; fall back to initialize
            └─ (stdio probe: server/discover first; HTTP: inspect 400 body)
```

## 9. Code Examples

Python 3.12, pydantic v2, full annotations, no MCP SDKs. These three modules are the season's client-side foundation — later chapters extend them.

### 9.1 Role models: host, client, server registry

```python
"""roles.py — host/client/server model with the 1:1 rule enforced."""
from __future__ import annotations

from enum import StrEnum

from pydantic import BaseModel, Field, model_validator


class TransportKind(StrEnum):
    STDIO = "stdio"
    STREAMABLE_HTTP = "streamable_http"


class ServerConfig(BaseModel):
    """Static description of a server the host may launch/connect to."""
    name: str
    command: str | None = None          # stdio: launch command
    endpoint: str | None = None         # streamable_http: MCP endpoint URL
    transport: TransportKind

    @model_validator(mode="after")
    def _transport_fields(self) -> "ServerConfig":
        if self.transport is TransportKind.STDIO and not self.command:
            raise ValueError("stdio transport requires a launch command")
        if self.transport is TransportKind.STREAMABLE_HTTP and not self.endpoint:
            raise ValueError("streamable_http transport requires an endpoint URL")
        return self


class ClientBinding(BaseModel):
    """A client instance: exactly one server, per the 1:1 rule."""
    client_name: str
    client_version: str
    server: ServerConfig
    protocol_version: str = "2026-07-28"

    model_config = {"frozen": True}


class Host(BaseModel):
    """The container/coordinator. Owns consent and policy; never speaks MCP itself."""
    bindings: list[ClientBinding] = Field(default_factory=list)

    def add_server(self, config: ServerConfig, client_name: str) -> ClientBinding:
        binding = ClientBinding(
            client_name=client_name, client_version="1.0.0", server=config
        )
        self.bindings.append(binding)
        return binding

    def bindings_for(self, server_name: str) -> list[ClientBinding]:
        return [b for b in self.bindings if b.server.name == server_name]


if __name__ == "__main__":
    host = Host()
    host.add_server(ServerConfig(name="files", command="uv run files-server", transport=TransportKind.STDIO), "ops-host")
    host.add_server(ServerConfig(name="postgres", endpoint="https://db.internal/mcp", transport=TransportKind.STREAMABLE_HTTP), "ops-host")
    for b in host.bindings:
        print(f"{b.client_name} -> {b.server.name} via {b.server.transport.value}")
    # Each binding is a separate client: 1 client = 1 server, enforced by construction.
```

### 9.2 Per-request `_meta` injection — the client's core duty

```python
"""request_meta.py — build valid 2026-07-28 requests with required _meta."""
from __future__ import annotations

import itertools
from typing import Any

from pydantic import BaseModel, Field

PROTOCOL_VERSION = "2026-07-28"
PV = "io.modelcontextprotocol/protocolVersion"
CI = "io.modelcontextprotocol/clientInfo"
CC = "io.modelcontextprotocol/clientCapabilities"


class Implementation(BaseModel):
    """schema.ts Implementation: name + version required, rest optional."""
    name: str
    version: str
    title: str | None = None


class ClientCapabilities(BaseModel):
    """Client capability declaration, per schema.ts ClientCapabilities.

    Fields shown are the ones Season 02 exercises; the full type also
    covers elicitation and deprecated sampling/roots.
    """
    elicitation: dict[str, Any] | None = None
    extensions: dict[str, dict[str, Any]] | None = None

    model_config = {"extra": "allow"}


class ClientRequestBuilder:
    """Attaches version + capabilities (+ identity) to every request.

    The required-_meta rule (spec: Base Protocol / Overview, § Per-request
    protocol fields, 2026-07-28): a request missing protocolVersion or
    clientCapabilities is malformed and MUST be rejected with -32602.
    """

    def __init__(self, client_info: Implementation, capabilities: ClientCapabilities) -> None:
        self._info = client_info
        self._caps = capabilities
        self._ids = itertools.count(1)

    def _meta(self) -> dict[str, Any]:
        meta: dict[str, Any] = {
            PV: PROTOCOL_VERSION,
            CI: self._info.model_dump(exclude_none=True),
            CC: self._caps.model_dump(exclude_none=True),
        }
        return meta

    def build(self, method: str, params: dict[str, Any] | None = None) -> dict[str, Any]:
        merged: dict[str, Any] = dict(params or {})
        merged["_meta"] = {**self._meta(), **merged.get("_meta", {})}
        return {
            "jsonrpc": "2.0",
            "id": next(self._ids),
            "method": method,
            "params": merged,
        }


if __name__ == "__main__":
    builder = ClientRequestBuilder(
        client_info=Implementation(name="ops-host", version="1.4.0"),
        capabilities=ClientCapabilities(extensions={"io.modelcontextprotocol/tasks": {}}),
    )
    import json
    print(json.dumps(builder.build("tools/list"), indent=2))
    print(json.dumps(builder.build("tools/call", {"name": "restart_pod", "arguments": {"name": "canary"}}), indent=2))
```

### 9.3 Capability-gated dispatch — the server side of the contract

```python
"""capability_gate.py — server enforces 'MUST NOT rely on undeclared capabilities'."""
from __future__ import annotations

from typing import Any

from pydantic import BaseModel, Field

CC = "io.modelcontextprotocol/clientCapabilities"
PV = "io.modelcontextprotocol/protocolVersion"


class JsonRpcError(BaseModel):
    code: int
    message: str
    data: Any | None = None


class MethodSpec(BaseModel):
    method: str
    required_client_capabilities: tuple[str, ...] = ()
    handler: str  # registry key; wiring omitted for clarity


class CapabilityGate(BaseModel):
    """Returns -321?? errors per spec; -32021 when required client capability is absent.

    Rules implemented (spec: Base Protocol / Overview, § Per-request protocol
    fields, revision 2026-07-28):
      - missing required _meta field      -> -32602 Invalid params
      - missing required client capability -> -32021 with data.requiredCapabilities
    """
    supported_versions: tuple[str, ...] = ("2026-07-28", "2025-11-25")
    methods: dict[str, MethodSpec] = Field(default_factory=dict)

    def check(self, request: dict[str, Any]) -> JsonRpcError | None:
        params = request.get("params") or {}
        meta = params.get("_meta") or {}

        if PV not in meta or CC not in meta:
            return JsonRpcError(
                code=-32602,
                message="Malformed request: required _meta fields missing",
                data={"required": [PV, CC], "present": sorted(meta)},
            )
        if meta[PV] not in self.supported_versions:
            return JsonRpcError(
                code=-32022,
                message="Unsupported protocol version",
                data={"supported": list(self.supported_versions), "requested": meta[PV]},
            )
        declared: dict[str, Any] = meta[CC]
        spec = self.methods.get(request.get("method", ""))
        if spec is None:
            return JsonRpcError(code=-32601, message=f"Method not found: {request.get('method')}")
        missing = [c for c in spec.required_client_capabilities if c not in declared]
        if missing:
            return JsonRpcError(
                code=-32021,
                message="Missing required client capability",
                data={"requiredCapabilities": missing},
            )
        return None


if __name__ == "__main__":
    gate = CapabilityGate(methods={
        "tools/call": MethodSpec(method="tools/call", required_client_capabilities=("elicitation",), handler="call_tool"),
        "tools/list": MethodSpec(method="tools/list", handler="list_tools"),
    })
    bad_requests: list[dict[str, Any]] = [
        {"jsonrpc": "2.0", "id": 1, "method": "tools/list", "params": {"_meta": {}}},  # no _meta fields
        {"jsonrpc": "2.0", "id": 2, "method": "tools/list", "params": {"_meta": {PV: "1999-01-01", CC: {}}}},
        {"jsonrpc": "2.0", "id": 3, "method": "tools/call", "params": {"_meta": {PV: "2026-07-28", CC: {}}}},
        {"jsonrpc": "2.0", "id": 4, "method": "tools/call", "params": {"_meta": {PV: "2026-07-28", CC: {"elicitation": {}}}}},
    ]
    for req in bad_requests:
        err = gate.check(req)
        status = "OK" if err is None else f"reject code={err.code} data={err.data}"
        print(f"id={req['id']}: {status}")
    # Expected: 1 -> -32602, 2 -> -32022, 3 -> -32021 (elicitation missing), 4 -> OK
```

### 9.4 Host-side consent gate (policy, not protocol)

```python
"""consent_gate.py — the host obligation the protocol cannot enforce itself."""
from __future__ import annotations

from collections.abc import Awaitable, Callable
from dataclasses import dataclass

AnnotationCheck = dict[str, bool]


@dataclass(frozen=True)
class ConsentDecision:
    allowed: bool
    reason: str


class ConsentGate:
    """Host-side policy: humans authorize tool use. The spec only says hosts
    'must obtain explicit user consent before invoking any tool' — HOW is ours.

    Annotations (readOnlyHint, destructiveHint, ...) are HINTS, not guarantees
    (schema.ts ToolAnnotations note), so they inform UX defaults, never policy.
    """

    def __init__(self, auto_allow_readonly: bool = False) -> None:
        self.auto_allow_readonly = auto_allow_readonly

    def decide(
        self,
        tool_name: str,
        annotations: AnnotationCheck,
        arguments: dict[str, object],
    ) -> ConsentDecision:
        if self.auto_allow_readonly and annotations.get("readOnlyHint", False):
            return ConsentDecision(True, "read-only hinted tool; auto-allowed by policy")
        if annotations.get("destructiveHint", True) and not annotations.get("readOnlyHint", False):
            return ConsentDecision(
                False,
                f"tool {tool_name!r} is hinted destructive; requires explicit user confirmation",
            )
        return ConsentDecision(False, f"tool {tool_name!r} requires explicit user confirmation")


async def invoke_with_consent(
    gate: ConsentGate,
    tool_name: str,
    annotations: AnnotationCheck,
    arguments: dict[str, object],
    ask_user: Callable[[str], Awaitable[bool]],
    call_tool: Callable[[str, dict[str, object]], Awaitable[dict[str, object]]],
) -> dict[str, object] | str:
    decision = gate.decide(tool_name, annotations, arguments)
    if decision.allowed or await ask_user(decision.reason):
        return await call_tool(tool_name, arguments)
    return f"denied: {decision.reason}"


if __name__ == "__main__":
    import asyncio

    async def main() -> None:
        gate = ConsentGate()
        result = await invoke_with_consent(
            gate,
            tool_name="delete_pod",
            annotations={"readOnlyHint": False, "destructiveHint": True},
            arguments={"pod": "canary"},
            ask_user=lambda reason: asyncio.to_thread(print, reason) or asyncio.sleep(0),
            call_tool=lambda n, a: {"content": [{"type": "text", "text": "deleted"}]},
        )
        print("result:", result)

    asyncio.run(main())
```

## 10. Practical Engineering Scenarios

- **Multi-server Ops Assistant v2.** Season 01's assistant had tools baked into the host loop. The MCP-shaped rebuild: host + one client per server (filesystem server for log tails, postgres server for CMDB queries, HTTP server for the ticketing API). The host's job becomes consent + context aggregation; each server stays small and independently deployable.
- **Server isolation audit.** Your compliance team asks: "can the ticketing server see database rows?" Answer by architecture: no — each client routes only its own server's data; the host decides what context each request carries. Document this from the design principles (architecture page, principle 3), not from vendor claims.
- **Rolling out a second LLM app.** The DB team already built the postgres MCP server for the Ops Assistant. The new release-notes bot adds a *client* (host-side), zero new server work. That is the N+M dividend from Chapter 02-01 realized at the architecture layer.
- **Incident response topology.** A server subprocess (stdio) crashes mid-incident. Because the protocol is stateless, the host restarts it and retries in-flight requests with new IDs; subscriptions must be re-established (`subscriptions/listen` re-send) — the stdio transport page says exactly this.

## 11. Common Mistakes

1. **One client, many servers.** The 1:1 rule is structural: a client is a connector to *one* server. Multiplexing several servers through one client collapses the isolation boundary and defeats the trust model.
2. **Host speaks the protocol.** If your host core writes JSON-RPC frames, you have fused host and client. The host calls clients; clients speak MCP. Keep the seam clean or you cannot enforce per-server policy.
3. **Caching capabilities across requests (server side).** "Servers **MUST NOT** rely on prior requests over the same connection to establish context." Reading capabilities from a per-connection cache is a spec violation in `2026-07-28`.
4. **Trusting annotations or `serverInfo`.** All are self-reported. `readOnlyHint: true` from an untrusted server is a claim, not a fact; `serverInfo` "SHOULD NOT be relied on for security decisions."
5. **Omitting `clientCapabilities` "to save bytes."** It is required. A `{}` value is legal — it means "no optional capabilities" — but absence makes the request malformed.
6. **Designing the consent gate inside servers.** Consent is the host's job. A server that assumes "the host already asked" has no way to verify it; a server that asks the user itself has no user interface. Policy lives in the host.

## 12. Security Implications

- **The host is the security kernel.** Everything the spec says about consent, privacy, and tool safety lands on the host: "hosts must obtain explicit user consent before exposing user data to servers … hosts must not transmit resource data elsewhere without user consent … hosts must obtain explicit user consent before invoking any tool" (spec: *Specification*, § Security and Trust & Safety, `2026-07-28`).
- **Isolation by construction.** Servers cannot read the whole conversation or see into other servers (architecture design principle 3). This limits blast radius: a compromised server learns only what the host sent it.
- **Process boundaries still matter.** A stdio server is a subprocess you launched — the Season 01 lesson applies: least-privilege user, no ambient credentials beyond what the server needs, stderr captured (not trusted as an error signal — "the client **SHOULD NOT** assume `stderr` output indicates error conditions", stdio transport page).
- **Per-request capabilities are an authorization input.** Treat `clientCapabilities` like a scoped token: the server gates behavior on declared capabilities (`-32021`), which prevents a client from accidentally exercising features it never declared — and makes misuse observable.
- **Untrusted-input discipline.** Annotations, icons, `instructions`, `clientInfo`, `serverInfo` — all advisory, all attacker-controllable when the server is untrusted. Validate, cap sizes, and never auto-execute on their basis.

## 13. Performance Considerations

- **N+M at request time.** One host with K servers issues K parallel `tools/list` calls (they are independent — statelessness again); aggregate latency is max, not sum. Use `asyncio.gather` in the host.
- **The per-request `_meta` tax is fixed and small.** ~200–400 bytes per request; on stdio it is noise, on HTTP it rides the same POST. Budget it once and forget it.
- **Deterministic ordering and TTLs compound.** Servers **SHOULD** order tools deterministically (prompt-cache friendly) and **MUST** attach `ttlMs`/`cacheScope` to list results; a host that honors both rarely re-fetches inventory.
- **Client count is cheap.** Clients are protocol state machines, not processes. One host, 10 clients, one process. The subprocess-per-server cost applies to stdio only; Streamable HTTP servers are shared across hosts.
- **Don't serialize the model behind the protocol.** Overlap: while the model generates, the client can already refresh stale tool lists (TTL-expired) so the next turn starts warm.

## 14. Engineering Trade-offs

- **1:1 clients vs. a multiplexing client.** Multiplexing saves objects and connections but forfeits isolation and per-server policy seams. MCP chose 1:1; pay the object cost.
- **Host-owned context vs. server-pulled context.** Pushing the whole conversation to servers (à la some agent frameworks) makes servers smarter but violates isolation and bloats tokens. MCP's push-only-what's-needed keeps tokens lean at the cost of host-side aggregation logic.
- **Stateless requests vs. cheaper envelopes.** Re-sending capabilities per request costs bytes and validation CPU; in exchange, LB routing, retries, and deploys become trivial. For a protocol meant to run through gateways and proxies, the trade is right.
- **Consent UX vs. autonomy.** Every tool call gated on human confirmation is safe but slow; auto-allowing `readOnlyHint` tools (with a policy toggle) is a reasonable middle — *only* because it is your policy, not the protocol's promise.

## 15. Official References

All URLs accessed 2026-12-19.

- Architecture (roles, design principles, capability flow): https://modelcontextprotocol.io/specification/2026-07-28/architecture
- Specification overview (hosts/clients/servers, security & trust principles): https://modelcontextprotocol.io/specification/2026-07-28/
- Base Protocol / Overview (statelessness, `_meta` per-request fields): https://modelcontextprotocol.io/specification/2026-07-28/basic
- Versioning and Compatibility (per-request negotiation, backward compatibility matrix): https://modelcontextprotocol.io/specification/2026-07-28/basic/versioning
- Server Features / Discovery (`server/discover`): https://modelcontextprotocol.io/specification/2026-07-28/server/discover
- stdio transport (subprocess lifecycle, stderr rules, restart semantics): https://modelcontextprotocol.io/specification/2026-07-28/basic/transports/stdio
- Canonical schema (roles-capability types): https://github.com/modelcontextprotocol/modelcontextprotocol/blob/main/schema/2026-07-28/schema.ts
- Language Server Protocol (comparison reference): https://microsoft.github.io/language-server-protocol/

## 16. Practical Exercises

Work through `exercises/exercise-02-02.md` (est. 3–4 h). Highlights:

- **E1 (basic):** extend `roles.py` with validation that a client cannot be re-bound to a second server.
- **E2 (intermediate):** build the host-side aggregator that merges `tools/list` from N clients with per-server name prefixing.
- **E3 (design):** specify the consent policy matrix (annotation hints × user confirmation × audit log) for the Ops Assistant v2.
- **E4 (debugging):** a client that "randomly" gets `-321??`/`-32602` errors — find the `_meta`-injection bug and the capability-cache bug planted in the starter.
- **E5 (advanced):** simulate a dual-era topology and verify the compatibility-matrix outcomes from `basic__versioning.mdx` in pytest.

## 17. Knowledge Review

1. **Q: Which role attaches protocol version and capabilities to every request?**
   A: The client (architecture page, § Clients): "Attaches protocol version and capabilities to every request." The host configures; the server validates.
2. **Q: What is the relationship between clients and servers?**
   A: 1:1 — "each client having a 1:1 relationship with a particular server"; a host runs multiple clients to reach multiple servers.
3. **Q: What error does a server return when a request needs a capability the client did not declare, and what does its data carry?**
   A: `MissingRequiredClientCapabilityError` (`-32021`) with `data.requiredCapabilities` listing the missing capabilities (spec: *Base Protocol / Overview*, § Per-request protocol fields).
4. **Q: Can a server read the whole conversation?**
   A: No — design principle 3: servers receive only necessary contextual information; full conversation history stays with the host; cross-server interactions are controlled by the host.
5. **Q: In the legacy model, where were capabilities established?**
   A: Once, in the `initialize` handshake (`2025-11-25` and earlier), scoped to the stdio process or HTTP session — versus per-request `_meta` in `2026-07-28`.

## 18. Chapter Examination

Take the graded quiz at `assessments/season-02/quizzes/quiz-02-02.md` (10 MCQ + 2 short-answer, 70% pass mark): role responsibilities, the 1:1 rule, statelessness constraints, the capability flow, trust-model obligations, and the LSP comparison. Next: Chapter 02-03 — the message layer, where your Season 01 dispatcher grows `_meta` and `resultType`.
