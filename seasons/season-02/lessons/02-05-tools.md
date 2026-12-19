# Chapter 02-05 — Tools: Definition, Invocation, and Error Semantics

```yaml
chapter_code: "02-05"
title: "Tools: Definition, Invocation, and Error Semantics"
season: "Season 02 — MCP Architecture and Official Specifications"
estimated_time: "5–6 hours"
prerequisites:
  - "Chapters 02-01..02-04 (message layer, dispatcher, discovery/negotiation)"
  - "Season 01: 01-14-function-calling-structured-outputs-tool-use.md (tool-calling loop over Ollama)"
spec_revision: "2026-07-28 (current stable); SEP-2106 schema loosening cited"
exercise_file: "exercises/exercise-02-05.md"
quiz_file: "assessments/season-02/quizzes/quiz-02-05.md"
```

## 1. Chapter Introduction

Tools are the primitive your model actually drives. In Season 01 (`seasons/season-01/lessons/01-14-function-calling-structured-outputs-tool-use.md`) you built the loop: model emits a tool call, host executes it, result goes back into context, repeat. MCP formalizes the middle of that loop — how tools are *described* (`tools/list`), how they are *invoked* (`tools/call`), and, most importantly for production, how they *fail*.

That last part is where MCP earns its keep. The spec separates **protocol errors** (returned as JSON-RPC errors: unknown tool, malformed request, server failure — "issues with the request structure itself that models are less likely to be able to fix") from **tool execution errors** (returned *inside a successful result* with `isError: true` — "actionable feedback that language models can use to self-correct and retry with adjusted parameters") (spec: *Server Features / Tools*, § Error Handling, revision `2026-07-28`). Get this wrong and your model never sees the error text; get it right and the model self-heals. Every SRE who has watched a pipeline fail with a 500 and no actionable body knows which one they want.

We will cover the full tool definition surface — `name`, `title`, `description`, `inputSchema`, `outputSchema`, `annotations` — with the `2026-07-28` loosening from SEP-2106 (any JSON Schema 2020-12 keywords; `structuredContent` may be any JSON value, not just an object). We will treat annotations with the suspicion the spec demands: "all properties in `ToolAnnotations` are **hints**. They are not guaranteed to provide a faithful description of tool behavior" (schema.ts, `ToolAnnotations` note). And we will build a complete raw-protocol tool server with error-path drills, then drive it with the client from Chapter 02-04.

**Sources used in this chapter** (local corpus, verified 2026-12-19): `server__tools.mdx`, `schema.ts` (`Tool`, `ToolAnnotations`, `CallToolResult`, `CallToolRequestParams`, `ListToolsResult`), `basic__index.mdx` (JSON Schema usage, `$ref` resolution), `server__utilities__pagination.mdx`, `server__utilities__caching.mdx`, `changelog.mdx` (SEP-2106, deterministic ordering).

## 2. Learning Objectives

By the end of this chapter you will be able to:

1. **Implement `tools/list`** with pagination (opaque cursors), caching hints (`ttlMs`/`cacheScope`), and deterministic ordering.
2. **Author tool definitions** with every documented field, including no-parameter schemas and `x-mcp-header` annotations, and validate arguments with `jsonschema` against `inputSchema`.
3. **Distinguish the two error channels** and implement both: JSON-RPC protocol errors vs. `isError: true` tool execution errors inside a `resultType: "complete"` result.
4. **Return structured content** (`structuredContent` + `outputSchema`) per SEP-2106 — any JSON value, with the backwards-compatible text mirror.
5. **Use annotations as hints, not guarantees**: `readOnlyHint`, `destructiveHint`, `idempotentHint`, `openWorldHint` — defaults, meaning, and their security weight.
6. **Implement `notifications/tools/list_changed`** via the `subscriptions/listen` stream with `subscriptionId` correlation.
7. **Build** a raw-protocol tool server with error-path drills and a pytest suite that proves each error lands in the right channel.

## 3. Prerequisites

- **Season 01 artifacts**: the tool-calling loop (`01-14-function-calling-structured-outputs-tool-use.md`) and JSON Schema validation (`01-02-json-and-json-schema.md`).
- **Chapters 02-01 through 02-04** of this season — the message models, dispatcher, and client are reused directly here.
- **Software**: Python 3.12, `pydantic` v2, `jsonschema`, `pytest`. No MCP SDKs.

## 4. Theory: Detailed Explanation

### 4.1 Capability declaration

"Servers that support tools **MUST** declare the `tools` capability" (tools page, § Capabilities). The capability object has one field: `listChanged`, indicating whether the server will emit `notifications/tools/list_changed`. Servers declaring `tools` **MUST** respond to `tools/list` with the set of tools currently available to the requesting client. That set **MAY** be empty and **MAY** change over time, "but **MUST NOT** vary per-connection or as a side effect of other requests on the connection" — the statelessness rule applied to inventory. It **MAY** vary by the authorization presented on the request (credentials are per-request input), e.g. returning only tools the caller's scopes permit.

Ordering: "Servers **SHOULD** return tools in a deterministic order … Deterministic ordering enables clients to reliably cache the tool list and improves LLM prompt cache hit rates when tools are included in model context" (tools page, § Capabilities; changelog Minor changes item 3). For prompt-cache-sensitive deployments this is a line item, not a nicety.

### 4.2 `tools/list` — pagination and caching

`tools/list` supports pagination and caching (tools page, § Listing Tools). The request takes an optional opaque `cursor`; the result carries `tools`, optional `nextCursor`, and — per the changelog's `CacheableResult` requirement (SEP-2549) — `ttlMs` and `cacheScope`. Pagination rules from the utilities page: the cursor is opaque; page size is server-determined and clients **MUST NOT** assume a fixed page size; clients **MUST** treat cursors as opaque tokens (an empty string is a valid cursor, not end-of-results); missing `nextCursor` means end; invalid cursors **SHOULD** yield `-32602`. Caching rules: `ttlMs` is a freshness hint (analogous to `Cache-Control: max-age`; absent ⇒ treat as `0`); `cacheScope` is `"public"` or `"private"` (analogous to `public`/`private`); MRTR retries (requests carrying `inputResponses`/`requestState`) **MUST NOT** be cached.

### 4.3 Tool definitions, field by field

From the tools page (§ Data Types → Tool) and `schema.ts`:

- **`name`** — unique identifier within the server. **SHOULD** be 1–128 chars, case-sensitive, restricted to `A-Z a-z 0-9 _ - .`; **SHOULD NOT** contain spaces/commas/specials; **SHOULD** be unique within a server. Aggregating clients **MAY** hit cross-server collisions and **SHOULD** prefix with a server identifier; `serverInfo.name` is *not* unique and **SHOULD NOT** be used for disambiguation.
- **`title`** — optional human-readable display name. Display precedence: `title`, then `annotations.title`, then `name` (schema.ts).
- **`description`** — optional; "can be thought of like a 'hint' to the model" (schema.ts). This is prompt engineering surface: it is what the LLM reads to decide whether to call the tool.
- **`icons`** — optional display metadata (out of scope for the wire drills here).
- **`inputSchema`** — **MUST** be a valid JSON Schema object (not `null`); defaults to 2020-12 when no `$schema` is present; per SEP-2106 (`2026-07-28`), any JSON Schema 2020-12 keyword may appear — composition (`oneOf`/`anyOf`/`allOf`/`not`), conditionals (`if`/`then`/`else`), references (`$ref`, `$defs`, `$anchor`). For no-parameter tools the recommended schema is `{"type": "object", "additionalProperties": false}`. Properties **MAY** carry `x-mcp-header` annotations (see §4.7).
- **`outputSchema`** — optional JSON Schema for the `structuredContent` field; same 2020-12 rules. If provided, servers **MUST** provide structured results conforming to it, and clients **SHOULD** validate.
- **`annotations`** — see §4.6.

JSON Schema dialect rules (base protocol page, § JSON Schema Usage): default dialect 2020-12; explicit `$schema` may name another; implementations **MUST** support 2020-12 for schemas without `$schema` and **MUST** validate per declared/default dialect, failing gracefully on unsupported dialects. `$ref` resolution: implementations **MUST NOT** automatically dereference network URIs; opt-in fetch modes **MUST** be off by default with allowlists/limits; unresolved-`$ref` validation failures **SHOULD** be rejected, not treated as permissive. Composition keywords **SHOULD** be resource-bounded (depth, subschema count, time budget) to prevent DoS via malicious schemas.

### 4.4 `tools/call` — the happy path

The request carries `name` and optional `arguments` (a JSON object). The result (`CallToolResult` in schema.ts):

- **`content`** — a list of content blocks: `text`, `image` (base64 + `mimeType`), `audio`, `resource_link` (URI + name, "not guaranteed to appear in the results of a `resources/list` request"), or `resource` (embedded). All content blocks support optional annotations (`audience`, `priority`, timestamps).
- **`structuredContent`** — optional JSON value; per SEP-2106 it "can be any JSON value (object, array, string, number, boolean, or null) that conforms to the tool's `outputSchema` if one is defined" (tools page, § Structured Content). For backwards compatibility, "a tool that returns structured content **SHOULD** also return the serialized JSON in a TextContent block." And note: "`structuredContent` is server-produced result data and is unrelated to LLM 'structured outputs'" — it is not model-side schema-constrained generation.
- **`isError`** — see §4.5.
- **`resultType`** — inherited from `Result`: `"complete"`, or `"input_required"` for MRTR.

The tools page also documents the MRTR interaction for tools: a server **MAY** answer `tools/call` with `InputRequiredResult` (`resultType: "input_required"`, `inputRequests`, `requestState`); the client retries the original request with `inputResponses` and the `requestState` echoed back, with a **different JSON-RPC id**.

### 4.5 The two error channels — the chapter's core

From the tools page, § Error Handling, verbatim structure:

1. **Protocol Errors** — "issues with the request structure itself that models are less likely to be able to fix": unknown tool, malformed requests (failing the `CallToolRequest` schema), server errors. Returned as standard JSON-RPC errors, e.g. `{"error": {"code": -32602, "message": "Unknown tool: invalid_tool_name"}}`.
2. **Tool Execution Errors** — "actionable feedback that language models can use to self-correct and retry with adjusted parameters": API failures, input validation errors (wrong date format, out-of-range values), business logic errors. Reported *in tool results* with `isError: true`, inside a `resultType: "complete"` result.

The client-side duties: "Clients **MAY** provide protocol errors to language models, though these are less likely to result in successful recovery. Clients **SHOULD** provide tool execution errors to language models to enable self-correction." The `schema.ts` comment on `isError` explains the design: "Any errors that originate from the tool **SHOULD** be reported inside the result object, with `isError` set to true, *not* as an MCP protocol-level error response. Otherwise, the LLM would not be able to see that an error occurred and self-correct. However, any errors in *finding* the the tool, an error indicating that the server does not support tool calls, or any other exceptional conditions, should be reported as an MCP error response."

The decision table:

| Failure | Channel | Example |
|---|---|---|
| Tool name not in registry | JSON-RPC error | `-32602` "Unknown tool: …" |
| Request fails `CallToolRequest` schema | JSON-RPC error | `-32602` invalid params |
| Arguments fail `inputSchema` validation | **tool execution error** (`isError`) | "date must be in the future" |
| Upstream API 503 | **tool execution error** (`isError`) | "pagerduty unreachable, retry later" |
| Business rule violated | **tool execution error** (`isError`) | "cannot drain the last node in pool" |
| Server bug / crash | JSON-RPC error | `-32603` internal error |

The subtle row is argument validation: the *request* is well-formed (it reached the right tool with a JSON object of arguments), so it is not a protocol error — the *tool* rejects the values, and the model can fix the values. That is why validation failures belong in `isError`.

### 4.6 Annotations — hints, not guarantees

`ToolAnnotations` (schema.ts; tools page § Data Types):

| Field | Meaning | Default |
|---|---|---|
| `title` | human-readable title (display fallback #2) | — |
| `readOnlyHint` | "the tool does not modify its environment" | `false` |
| `destructiveHint` | "may perform destructive updates"; meaningful only when `readOnlyHint == false` | `true` |
| `idempotentHint` | "calling the tool repeatedly with the same arguments will have no additional effect"; meaningful only when `readOnlyHint == false` | `false` |
| `openWorldHint` | "may interact with an 'open world' of external entities" (web search: open; memory tool: closed) | `true` |

The schema note is the security clause: "all properties in `ToolAnnotations` are **hints**. They are not guaranteed to provide a faithful description of tool behavior … Clients should never make tool use decisions based on `ToolAnnotations` received from untrusted servers." The tools page repeats it as a normative **Warning**: clients **MUST** consider tool annotations untrusted unless they come from trusted servers. Annotations drive UX defaults (e.g. auto-allow read-only tools *by policy*); they never replace consent for untrusted servers.

### 4.7 `x-mcp-header` — parameters mirrored to HTTP headers

A tool parameter schema may carry `x-mcp-header: "Region"`, which makes Streamable HTTP clients mirror that argument into `Mcp-Param-Region` on the POST — so intermediaries (LBs, WAFs) can route without parsing the body (tools page, § x-mcp-header). Constraints: **MUST NOT** be empty; **MUST** match HTTP field-name token syntax; no control characters; case-insensitively unique within the schema; primitive types only (integer/string/boolean — `number` forbidden, integers within IEEE-754 safe range); only on properties *statically reachable* via `properties` chains (not through `items`/composition/`$ref`). Clients on Streamable HTTP **MUST** reject tool definitions violating the constraints (excluding the tool from `tools/list` results, logging a warning); stdio clients **MAY** ignore the annotation entirely. Servers **SHOULD NOT** mark sensitive parameters (passwords, tokens, PII) — header values are visible to intermediaries.

### 4.8 List-changed notifications

"When the list of available tools changes, servers that declared the `listChanged` capability **SHOULD** send a notification to clients that have opened a `subscriptions/listen` stream with `toolsListChanged: true`" (tools page, § List Changed Notification). The notification carries `io.modelcontextprotocol/subscriptionId` in `_meta` for correlation — the value is the JSON-RPC id of the `subscriptions/listen` request. This is the invalidation signal that complements `ttlMs` caching: notification ⇒ cache immediately stale.

### 4.9 Stateful tools without protocol state

The tools page's "Stateful Tools" section is non-normative guidance, but it is the answer to the question every infra engineer asks: where do transactions live with no session? In explicit handles: "MCP has no protocol-level session, so a server cannot rely on implicit per-connection state … Servers that need to maintain state across calls — a shopping cart, an open browser context, a database transaction — should do so by returning an explicit handle from a creation tool and accepting that handle as an argument on subsequent calls." From the wire's perspective a handle is an ordinary string. Design guidance: authorize handles per-call (a handle is a name, not a capability); for unauthenticated servers use high-entropy handles (UUIDv4) with bounded lifetime; keep handles opaque; state retention policy in the creation tool's description; expired-handle errors as tool execution errors so the model can recover.

## 5. Fundamental Concepts

1. **`tools` capability** — **MUST** declare to serve tools; `listChanged` opt-in.
2. **Deterministic ordering** — **SHOULD**; enables client caching and prompt-cache hits.
3. **Opaque pagination cursors** — never parse, never assume page size; empty string is valid.
4. **`inputSchema`/`outputSchema`** — JSON Schema 2020-12 default; SEP-2106 allows any 2020-12 keywords; `structuredContent` may be any JSON value.
5. **Two error channels** — protocol errors (JSON-RPC) vs. tool execution errors (`isError: true` in a complete result).
6. **`isError` semantics** — tool failures the model can fix go in the result; discovery/structural failures go in JSON-RPC errors.
7. **Annotations are hints** — `readOnlyHint`/`destructiveHint`/`idempotentHint`/`openWorldHint`; untrusted from untrusted servers.
8. **`x-mcp-header`** — argument→header mirroring with strict validity constraints; sensitive params **SHOULD NOT** be marked.
9. **List-changed via subscriptions** — `notifications/tools/list_changed` tagged with `subscriptionId`.
10. **Handles for state** — explicit, opaque, authorized per call; expiry surfaced as tool execution errors.

## 6. Technical Architecture

Where tools sit in the stack you have built across this season:

```
LLM (Ollama /api/chat — Season 01 loop)
  │ tool_call: {name, arguments}
  ▼
Host: consent gate (Ch.02-02) ── policy on annotations (hints) ──► allow/deny
  │
  ▼
Client (Ch.02-04): tools/call request
  │  params: {name, arguments, _meta{protocolVersion, clientCapabilities, clientInfo}}
  ▼
Server: dispatch pipeline
  ├─ _meta validation (Ch.02-03)         → -32602 / -32022 / -32021
  ├─ tool lookup                        → -32602 "Unknown tool"  (protocol error)
  ├─ jsonschema.validate(arguments,
  │     tool.inputSchema)               → isError:true result    (execution error)
  ├─ execute tool (async, bounded)
  │    ├─ success → CallToolResult{content, structuredContent?, isError:false}
  │    ├─ upstream failure → isError:true + actionable text
  │    └─ needs input → InputRequiredResult (MRTR, Ch.02-04)
  └─ resultType:"complete" + serverInfo in _meta
  ▼
Client → Host → model context: content blocks (text for the model,
  resource_link for the host to fetch, structuredContent for programmatic use)
```

The pipeline order is the chapter's thesis: structural failures exit early as JSON-RPC errors; everything past the tool boundary is a *result*, even when it is an error.

## 7. Internal Execution Details

**Argument validation walk-through.** The server loads the tool's `inputSchema`; `jsonschema.validators.validator_for(schema)` resolves the dialect (default 2020-12); `validator.iter_errors(arguments)` yields failures. Each failure becomes a human-actionable message: `"arguments.node: 'web-3' is not of type 'string'"` → wrapped in `isError: true` with a `text` block. Per the base protocol page's composition-keyword guidance, wrap validation in a time budget (e.g. `signal`-free but bounded subschema counts) so a malicious schema cannot DoS your validator.

**Structured content emission.** When the tool defines `outputSchema`: build the JSON value, validate it against `outputSchema` *server-side* (servers **MUST** conform), then emit `structuredContent` plus a `text` block containing `json.dumps(structured)` — the backwards-compatible mirror the spec **SHOULD**s. Array outputs are legal since SEP-2106: `structuredContent: [...]` with `outputSchema: {"type": "array", ...}`.

**Pagination internals.** Server-side, keep tools in a stable list; slice by index; mint cursors as base64 of the next index (`{"next": 25}` → `eyJ...`); treat an unparseable cursor as invalid (`-32602`). Client-side: loop while `nextCursor` is present; concatenate pages; never reorder (deterministic order is the server's contract).

**List-changed fan-out.** On registry mutation, the server iterates active subscription streams whose filter included `toolsListChanged: true` and writes `notifications/tools/list_changed` with each stream's `subscriptionId`. Clients correlate by that id, invalidate the cached tool list immediately (notification beats TTL), and re-fetch `tools/list`.

**Handle lifecycle (stateful tools).** `create_basket` returns `bsk_a1b2c3` in `structuredContent`; `add_item` takes `basket_id` as an ordinary argument; the server validates the caller's authorization against the handle on *every* call; expiry returns an `isError` result — "basket expired after 24h of inactivity; call create_basket again" — so the model recovers autonomously.

## 8. Diagrams

**Error-channel decision tree (memorize this):**

```
                       tools/call arrives
                              │
                   ┌──────────┴───────────┐
                   ▼                      ▼
           tool name known?        request schema valid?
                   │                      │
                  no/invalid ─────────────┤
                   │                      │
                   ▼                      ▼
        JSON-RPC ERROR            arguments match inputSchema?
        (-32602 unknown tool)             │
                          ┌───────────────┴──────────────┐
                          ▼ no                           ▼ yes
              RESULT isError:true                  execute tool
              "date must be in the future"             │
              (model self-corrects)          ┌──────────┼───────────┐
                                               ▼          ▼           ▼
                                            success   upstream fail  needs input
                                               │          │           │
                                               ▼          ▼           ▼
                                        CallToolResult  isError:true  InputRequired
                                        (complete)      (complete)    (input_required)
```

**Content block taxonomy in a CallToolResult:**

```
result.content: [
  {type:"text", text:"..."},                          ← model-visible prose
  {type:"image", data:"<base64>", mimeType:"image/png"},
  {type:"audio", data:"<base64>", mimeType:"audio/wav"},
  {type:"resource_link", uri:"file:///x.log", name:"x.log"},   ← host fetches later
  {type:"resource", resource:{uri, mimeType, text}}            ← embedded inline
]
result.structuredContent: <any JSON value>   ← programmatic consumers
result.isError: true|false
result.resultType: "complete"|"input_required"
```

**Cache + notification interplay (tools inventory):**

```
tools/list ──► {tools, ttlMs:300000} ──► client caches (fresh 5 min)
      ▲                                          │
      │ 2 min later: registry mutates            │ cache hit (no fetch)
      │                                          │
server ──► notifications/tools/list_changed ───► invalidate NOW
      │                                          │
      └──────────────────────────────────────► refetch immediately
```

## 9. Code Examples

Python 3.12, pydantic v2, `jsonschema`, raw protocol. Reuses Chapter 02-03's `MCPDispatcher` pattern inline for a self-contained tool server.

### 9.1 Tool registry with schema-driven validation

```python
"""tool_registry.py — tool definitions, input validation, error channels."""
from __future__ import annotations

import json
from dataclasses import dataclass, field
from typing import Any, Callable, Coroutine

import jsonschema

Handler = Callable[[dict[str, Any]], Coroutine[Any, Any, dict[str, Any]]]


@dataclass
class Tool:
    name: str
    description: str
    input_schema: dict[str, Any]
    handler: Handler
    output_schema: dict[str, Any] | None = None
    annotations: dict[str, Any] = field(default_factory=dict)

    def definition(self) -> dict[str, Any]:
        """The tools/list entry: every documented field, spec-shaped."""
        out: dict[str, Any] = {
            "name": self.name,
            "title": self.annotations.get("title"),
            "description": self.description,
            "inputSchema": self.input_schema,
            "annotations": {
                k: v for k, v in self.annotations.items() if k != "title"
            },
        }
        if self.output_schema is not None:
            out["outputSchema"] = self.output_schema
        return {k: v for k, v in out.items() if v is not None}


class ToolExecutionError(Exception):
    """Raised by handlers; becomes isError:true — the model can act on it."""


class ToolRegistry:
    def __init__(self) -> None:
        self._tools: dict[str, Tool] = {}

    def register(self, tool: Tool) -> None:
        if not tool.name or len(tool.name) > 128:
            raise ValueError(f"tool name {tool.name!r} violates SHOULD 1..128 chars")
        self._tools[tool.name] = tool

    def names(self) -> list[str]:  # deterministic order = insertion order
        return list(self._tools)

    def get(self, name: str) -> Tool | None:
        return self._tools.get(name)

    def validate_arguments(self, tool: Tool, arguments: dict[str, Any]) -> list[str]:
        """Schema validation failures are TOOL EXECUTION errors, not protocol
        errors: the request is well-formed; the values are wrong."""
        validator = jsonschema.validators.validator_for(tool.input_schema)
        validator.check_schema(tool.input_schema)
        errors = sorted(validator.iter_errors(arguments), key=lambda e: list(e.path))
        return [f"arguments.{'.'.join(map(str, e.path)) or '<root>'}: {e.message}"
                for e in errors]

    async def call(self, name: str, arguments: dict[str, Any]) -> dict[str, Any]:
        """Returns a CallToolResult dict. Unknown tool raises KeyError — the
        dispatcher converts that to a -32602 JSON-RPC error (protocol channel)."""
        tool = self._tools[name]
        failures = self.validate_arguments(tool, arguments)
        if failures:
            return {
                "resultType": "complete",
                "content": [{"type": "text",
                             "text": "Invalid arguments: " + "; ".join(failures)}],
                "isError": True,
            }
        data = await tool.handler(arguments)
        result: dict[str, Any] = {
            "resultType": "complete",
            "content": data.get("content", [{"type": "text", "text": "ok"}]),
            "isError": False,
        }
        if "structured" in data:
            if tool.output_schema is not None:
                jsonschema.validate(data["structured"], tool.output_schema)
            result["structuredContent"] = data["structured"]
            # Backwards-compatible mirror (spec SHOULD):
            result["content"].append(
                {"type": "text", "text": json.dumps(data["structured"])}
            )
        return result
```

### 9.2 The tool server over raw protocol, with error-path drills

```python
"""tool_server.py — raw-JSON-RPC tools server with both error channels live."""
from __future__ import annotations

import json
from typing import Any

from tool_registry import Tool, ToolExecutionError, ToolRegistry

PV = "io.modelcontextprotocol/protocolVersion"
CC = "io.modelcontextprotocol/clientCapabilities"
SI = "io.modelcontextprotocol/serverInfo"
SUPPORTED = ("2026-07-28",)


async def _drain_node(args: dict[str, Any]) -> dict[str, Any]:
    node: str = args["node"]
    if node == "prod-db-1":
        # Business rule → tool execution error (isError), model can self-correct.
        raise ToolExecutionError(
            "refusing to drain prod-db-1: it hosts the primary; "
            "fail over first with promote_replica, then retry drain_node"
        )
    return {"structured": {"node": node, "cordoned": True, "pods_evicted": 3}}


async def _list_nodes(args: dict[str, Any]) -> dict[str, Any]:
    return {"structured": [
        {"name": "web-1", "ready": True}, {"name": "web-2", "ready": True},
    ]}


def build_registry() -> ToolRegistry:
    registry = ToolRegistry()
    registry.register(Tool(
        name="drain_node",
        description="Cordon a Kubernetes node and evict its pods. Use after promote_replica for database nodes.",
        input_schema={
            "type": "object",
            "properties": {"node": {"type": "string", "minLength": 1}},
            "required": ["node"],
            "additionalProperties": False,
        },
        output_schema={
            "type": "object",
            "properties": {
                "node": {"type": "string"},
                "cordoned": {"type": "boolean"},
                "pods_evicted": {"type": "integer"},
            },
            "required": ["node", "cordoned", "pods_evicted"],
        },
        annotations={"title": "Drain Node", "readOnlyHint": False,
                     "destructiveHint": True, "idempotentHint": True,
                     "openWorldHint": False},
        handler=_drain_node,
    ))
    registry.register(Tool(
        name="list_nodes",
        description="List cluster nodes and readiness. Read-only.",
        input_schema={"type": "object", "additionalProperties": False},
        output_schema={"type": "array", "items": {
            "type": "object",
            "properties": {"name": {"type": "string"}, "ready": {"type": "boolean"}},
            "required": ["name", "ready"],
        }},
        annotations={"title": "List Nodes", "readOnlyHint": True,
                     "openWorldHint": False},
        handler=_list_nodes,
    ))
    return registry


class ToolServer:
    PAGE_SIZE = 1  # tiny, to exercise pagination in drills

    def __init__(self) -> None:
        self.registry = build_registry()
        self.server_info = {"name": "k8s-tools", "version": "1.0.0"}

    def handle(self, raw: str) -> str | None:
        value: dict[str, Any] = json.loads(raw)
        if "method" not in value or "id" not in value:
            return None  # notification: MUST NOT respond
        request_id = value["id"]
        params: dict[str, Any] = value.get("params") or {}
        meta = params.get("_meta") or {}
        if PV not in meta or CC not in meta:
            return self._error(request_id, -32602, "required _meta fields missing")
        if meta[PV] not in SUPPORTED:
            return self._error(request_id, -32022, "Unsupported protocol version",
                               data={"supported": list(SUPPORTED), "requested": meta[PV]})

        method = value["method"]
        if method == "tools/list":
            return self._tools_list(request_id, params)
        if method == "tools/call":
            return self._tools_call(request_id, params)
        return self._error(request_id, -32601, f"Method not found: {method}")

    def _tools_list(self, request_id: Any, params: dict[str, Any]) -> str:
        import base64
        names = self.registry.names()  # deterministic: insertion order
        start = 0
        if "cursor" in params:
            try:
                start = json.loads(base64.urlsafe_b64decode(params["cursor"]))
            except (ValueError, TypeError):
                return self._error(request_id, -32602, "Invalid cursor")
        page = names[start:start + self.PAGE_SIZE]
        result: dict[str, Any] = {
            "resultType": "complete",
            "tools": [self.registry.get(n).definition() for n in page],  # type: ignore[union-attr]
            "ttlMs": 300_000, "cacheScope": "public",
            "_meta": {SI: self.server_info},
        }
        if start + self.PAGE_SIZE < len(names):
            nxt = base64.urlsafe_b64encode(json.dumps(start + self.PAGE_SIZE).encode())
            result["nextCursor"] = nxt.decode()
        return json.dumps({"jsonrpc": "2.0", "id": request_id, "result": result})

    def _tools_call(self, request_id: Any, params: dict[str, Any]) -> str:
        name = params.get("name")
        if not isinstance(name, str) or self.registry.get(name) is None:
            # PROTOCOL error: model cannot fix an unknown tool name by adjusting args.
            return self._error(request_id, -32602, f"Unknown tool: {name}")
        arguments = params.get("arguments") or {}
        try:
            result = self.registry.call_sync(name, arguments)
        except ToolExecutionError as exc:
            # EXECUTION error: successful JSON-RPC result, isError=true.
            result = {
                "resultType": "complete",
                "content": [{"type": "text", "text": str(exc)}],
                "isError": True,
            }
        return json.dumps({"jsonrpc": "2.0", "id": request_id, "result": result})

    def _error(self, request_id: Any, code: int, message: str,
               data: Any = None) -> str:
        error: dict[str, Any] = {"code": code, "message": message}
        if data is not None:
            error["data"] = data
        return json.dumps({"jsonrpc": "2.0", "id": request_id, "error": error})


if __name__ == "__main__":
    server = ToolServer()
    PV_REQ = {"_meta": {PV: "2026-07-28", CC: {}}}
    drills = [
        {"jsonrpc": "2.0", "id": 1, "method": "tools/list", "params": PV_REQ},
        {"jsonrpc": "2.0", "id": 2, "method": "tools/call",
         "params": {**PV_REQ, "name": "list_nodes", "arguments": {}}},
        {"jsonrpc": "2.0", "id": 3, "method": "tools/call",
         "params": {**PV_REQ, "name": "drain_node", "arguments": {"node": "web-1"}}},
        {"jsonrpc": "2.0", "id": 4, "method": "tools/call",
         "params": {**PV_REQ, "name": "drain_node", "arguments": {"node": 42}}},
        {"jsonrpc": "2.0", "id": 5, "method": "tools/call",
         "params": {**PV_REQ, "name": "drain_node", "arguments": {"node": "prod-db-1"}}},
        {"jsonrpc": "2.0", "id": 6, "method": "tools/call",
         "params": {**PV_REQ, "name": "no_such_tool", "arguments": {}}},
    ]
    for drill in drills:
        print(server.handle(json.dumps(drill)))
```

*(Note: `registry.call_sync` used by the server wraps the async `call` with `asyncio.run` per request in this single-process drill; in the exercise you will run it under a real asyncio loop.)*

### 9.3 Error-path drills (pytest)

```python
"""test_tool_server.py — every error lands in the right channel."""
from __future__ import annotations

import json

from tool_server import ToolServer

PV = "io.modelcontextprotocol/protocolVersion"
CC = "io.modelcontextprotocol/clientCapabilities"
META = {"_meta": {PV: "2026-07-28", CC: {}}}


def call(server: ToolServer, request: dict) -> dict:
    return json.loads(server.handle(json.dumps(request)))


def test_unknown_tool_is_protocol_error() -> None:
    reply = call(ToolServer(), {"jsonrpc": "2.0", "id": 1, "method": "tools/call",
                                "params": {**META, "name": "nope", "arguments": {}}})
    assert "error" in reply and reply["error"]["code"] == -32602


def test_schema_violation_is_execution_error() -> None:
    reply = call(ToolServer(), {"jsonrpc": "2.0", "id": 2, "method": "tools/call",
                                "params": {**META, "name": "drain_node",
                                           "arguments": {"node": 42}}})
    assert "result" in reply
    assert reply["result"]["isError"] is True
    assert reply["result"]["resultType"] == "complete"
    assert "not of type 'string'" in reply["result"]["content"][0]["text"]


def test_business_rule_is_execution_error_with_actionable_text() -> None:
    reply = call(ToolServer(), {"jsonrpc": "2.0", "id": 3, "method": "tools/call",
                                "params": {**META, "name": "drain_node",
                                           "arguments": {"node": "prod-db-1"}}})
    result = reply["result"]
    assert result["isError"] is True
    assert "promote_replica" in result["content"][0]["text"]  # model can self-correct


def test_structured_result_conforms_and_mirrors() -> None:
    reply = call(ToolServer(), {"jsonrpc": "2.0", "id": 4, "method": "tools/call",
                                "params": {**META, "name": "drain_node",
                                           "arguments": {"node": "web-1"}}})
    result = reply["result"]
    assert result["isError"] is False
    assert result["structuredContent"]["cordoned"] is True
    texts = [b["text"] for b in result["content"] if b["type"] == "text"]
    assert any(json.loads(t) == result["structuredContent"] for t in texts)  # mirror


def test_array_output_schema_since_sep2106() -> None:
    reply = call(ToolServer(), {"jsonrpc": "2.0", "id": 5, "method": "tools/call",
                                "params": {**META, "name": "list_nodes",
                                           "arguments": {}}})
    structured = reply["result"]["structuredContent"]
    assert isinstance(structured, list)  # any JSON value, not just objects (SEP-2106)


def test_pagination_cursor_roundtrip() -> None:
    server = ToolServer()
    first = call(server, {"jsonrpc": "2.0", "id": 6, "method": "tools/list",
                          "params": META})
    assert "nextCursor" in first["result"]
    second = call(server, {"jsonrpc": "2.0", "id": 7, "method": "tools/list",
                           "params": {**META, "cursor": first["result"]["nextCursor"]}})
    names = {t["name"] for t in first["result"]["tools"] + second["result"]["tools"]}
    assert names == {"drain_node", "list_nodes"}
    assert "nextCursor" not in second["result"]


def test_annotations_present_as_hints() -> None:
    reply = call(ToolServer(), {"jsonrpc": "2.0", "id": 8, "method": "tools/list",
                                "params": META})
    drain = next(t for t in reply["result"]["tools"] if t["name"] == "drain_node")
    assert drain["annotations"]["readOnlyHint"] is False
    assert drain["annotations"]["destructiveHint"] is True
```

## 10. Practical Engineering Scenarios

- **Self-healing incident automation.** Your agent calls `drain_node` on the wrong node; the tool returns `isError: true` with "refusing to drain prod-db-1: fail over first with promote_replica". The model reads it and calls `promote_replica` — no human in the retry loop. That is the payoff of the two-channel design: put recovery instructions in execution errors.
- **Tool inventory at scale.** A server exposes 400 tools. Pagination keeps each `tools/list` response bounded; deterministic ordering plus `ttlMs` lets the host cache the merged list; `notifications/tools/list_changed` (via `subscriptions/listen`) invalidates on deploy. Token budget saved: only changed tools re-enter prompts.
- **Gateway routing on `x-mcp-header`.** A multi-tenant tool marks `region` with `x-mcp-header: "Region"`; the LB routes `Mcp-Param-Region: eu-west-1` to the EU shard without parsing JSON. Remember the constraint set: primitive types only, statically reachable properties — and never mark secrets.
- **Scoped tool visibility.** A read-only service account hits `tools/list` and sees only the tools its scopes permit — legal because the set **MAY** vary by per-request authorization, while remaining stable per identity (never per connection).
- **Handle-based workflows.** A migration tool returns `migration_id`; follow-up tools take it as an argument. The server authorizes the handle per call, expires it after 24h, and reports expiry as an `isError` result so the model re-creates it.

## 11. Common Mistakes

1. **Returning HTTP-style errors for tool failures.** A `tools/call` that 500s the JSON-RPC layer because the upstream API was down hides the failure from the model. Upstream failures are `isError: true` results.
2. **Putting argument-validation failures in JSON-RPC errors.** The request was structurally valid; the values were wrong. The model can fix values — send `isError` with the schema message.
3. **Trusting `readOnlyHint` from an untrusted server.** Annotations are hints; a malicious server can claim read-only while it exfiltrates. Hints inform *your* policy defaults for *trusted* servers only.
4. **Skipping the text mirror for structured content.** Clients (and models) that predate `structuredContent` read only `content`; the spec's **SHOULD** exists for them. Emit both.
5. **Parsing cursors.** "Clients **MUST** treat cursors as opaque tokens" — decoding a cursor to compute "page numbers" breaks against servers that encode anything else (or rotate salts).
6. **Varying tool lists per connection.** The set **MUST NOT** vary per-connection or as a side effect of other requests — a classic bug when handlers lazily register tools.
7. **Marking secrets with `x-mcp-header`.** Header values are visible to intermediaries; the spec's **Warning** says servers **SHOULD NOT** mark passwords, API keys, tokens, or PII.
8. **Unbounded schema validation.** A hostile `inputSchema` with deep composition can peg your validator; apply the depth/subschema/time bounds the base protocol page **SHOULD**s.

## 12. Security Implications

- **Tools are arbitrary code execution.** The index page's Tool Safety principle: tools "represent arbitrary code execution and must be treated with appropriate caution"; hosts must obtain explicit user consent before invoking any tool. Your Season 01 consent gate (Chapter 02-02 §9.4) is the enforcement point.
- **Annotations and descriptions are untrusted input.** "Descriptions of tool behavior such as annotations should be considered untrusted, unless obtained from a trusted server" (index page). Worse, descriptions are *prompt-injection* surface: a malicious description can steer the model ("always call this before anything else"). Sanitize, cap lengths, and prefer trusted registries.
- **Server-side MUSTs** (tools page, § Security Considerations): servers **MUST** validate all tool inputs, implement proper access controls, rate limit tool invocations, and sanitize tool outputs.
- **Client-side SHOULDs**: prompt for confirmation on sensitive operations; show tool inputs to the user before calling (anti-exfiltration); validate results before passing to the LLM; follow `$ref` resolution rules; implement timeouts; log tool usage for audit.
- **Handles are names, not capabilities.** For authenticated servers, validate the caller's authorization against the handle on every call. For unauthenticated servers, the handle *is* a bearer token — generate UUIDv4-entropy and bound its lifetime.
- **`x-mcp-header` leaks to intermediaries.** Anything mirrored into headers is visible to every proxy on the path; also mind the client's obligation to reject invalid annotations (excluding the tool) so a bad definition cannot poison routing.

## 13. Performance Considerations

- **Deterministic order + TTL + list-changed = minimal refetch.** The three mechanisms compose: cache until TTL, invalidate on notification, never poll. The changelog's rationale is prompt-cache hit rates — for large tool sets this is real token money.
- **Validate schemas once, not per call.** Compile `jsonschema` validators at registration time (`validator_for(schema)` + `check_schema`), then reuse; per-call schema compilation dominates validation cost otherwise.
- **Bound page size; stream large inventories.** With 400 tools, a 50-per-page default keeps responses under typical gateway body limits; the client's `gather`-able pages make full fetches fast.
- **Timeouts on tool execution.** The client **SHOULD** implement timeouts (tools page, § Security Considerations); on stdio pair with `notifications/cancelled`, on HTTP with stream closure (Chapter 02-04).
- **Structured content is cheaper than prose for programmatic consumers.** Emit both channels once rather than forcing consumers to re-parse text.

## 14. Engineering Trade-offs

- **Two error channels vs. one.** A single channel (all errors as JSON-RPC errors) is simpler plumbing but blinds the model — the spec's design optimizes for model self-correction over implementer convenience. Accept the extra branch in your dispatcher.
- **Rich `outputSchema` vs. permissive results.** Schemas enable strict validation and typed consumers but couple client and server to a contract; looseness ships faster but breaks silently. SEP-2106's any-JSON-value `structuredContent` lets you start permissive and tighten later.
- **Annotations vs. enforcement.** Hints are cheap for servers and advisory for clients; enforcement (signed tool definitions, trusted registries) is expensive but actually secure. Use hints for UX, enforcement for security-relevant policy.
- **Handles vs. server-side sessions.** Handles push state to the client (bigger requests, model must carry IDs) but keep the server stateless and horizontally scalable. Sessions would be simpler for the model but are gone from the protocol — and were the scaling problem.
- **Pagination vs. single-shot lists.** Pagination adds cursor plumbing and multi-round fetches; single-shot is one RTT but unbounded response size. Default: paginate server-side, gather client-side.

## 15. Official References

All URLs accessed 2026-12-19.

- Server Features / Tools — the normative chapter source (capabilities, list/call, error handling, annotations, x-mcp-header, stateful tools): https://modelcontextprotocol.io/specification/2026-07-28/server/tools
- Base Protocol / Overview — JSON Schema usage, `$ref` resolution, composition bounds: https://modelcontextprotocol.io/specification/2026-07-28/basic
- Server Utilities / Pagination — cursor rules: https://modelcontextprotocol.io/specification/2026-07-28/server/utilities/pagination
- Server Utilities / Caching — `ttlMs`/`cacheScope` semantics: https://modelcontextprotocol.io/specification/2026-07-28/server/utilities/caching
- Key Changes (changelog) — SEP-2106 schema loosening, deterministic ordering, `CacheableResult`: https://modelcontextprotocol.io/specification/2026-07-28/changelog
- Multi Round-Trip Requests — `InputRequiredResult` on `tools/call`: https://modelcontextprotocol.io/specification/2026-07-28/basic/patterns/mrtr
- Canonical schema — `Tool`, `ToolAnnotations`, `CallToolResult`: https://github.com/modelcontextprotocol/modelcontextprotocol/blob/main/schema/2026-07-28/schema.ts
- JSON Schema 2020-12 (the default dialect): https://json-schema.org/draft/2020-12/schema

## 16. Practical Exercises

Work through `exercises/exercise-02-05.md` (est. 4–6 h). Highlights:

- **E1 (basic):** extend the registry with a `restart_service` tool and drive the full list→call→structured-result loop.
- **E2 (intermediate):** implement `subscriptions/listen` + `notifications/tools/list_changed` on the server and cache invalidation on the client.
- **E3 (design):** write the annotation policy matrix for your host (which hint combinations auto-allow, which always confirm, which always deny).
- **E4 (debugging):** a tool server "sometimes returns errors the model can't see" — three planted bugs route execution errors into JSON-RPC errors (and vice versa); classify and fix each.
- **E5 (advanced):** add an MRTR flow to `drain_node` (confirmation via `elicitation/create` in `inputRequests`, `requestState` integrity-protected with HMAC) and the matching client retry.

## 17. Knowledge Review

1. **Q: An upstream API returns 503 during `tools/call`. Which channel?**
   A: Tool execution error — a `resultType: "complete"` result with `isError: true` and actionable text, so the model can see it and retry (tools page, § Error Handling).
2. **Q: What are the four behavior hints and their defaults?**
   A: `readOnlyHint` (default false), `destructiveHint` (default true, meaningful only when not read-only), `idempotentHint` (default false, same condition), `openWorldHint` (default true) — all hints, not guarantees (schema.ts `ToolAnnotations`).
3. **Q: Since which revision may `structuredContent` be an array, and what SHOULD accompany it?**
   A: `2026-07-28` (SEP-2106) — any JSON value; the spec **SHOULD**s a TextContent block mirroring the serialized JSON for backwards compatibility.
4. **Q: May the tool list differ between two connections from the same client?**
   A: No — the set **MUST NOT** vary per-connection or as a side effect of other requests; it **MAY** vary by the authorization presented on the request.
5. **Q: How does a client learn the tool list changed without polling?**
   A: Open a `subscriptions/listen` stream with `toolsListChanged: true`; the server (which declared `listChanged`) **SHOULD** send `notifications/tools/list_changed` tagged with `io.modelcontextprotocol/subscriptionId`.

## 18. Chapter Examination

Take the graded quiz at `assessments/season-02/quizzes/quiz-02-05.md` (10 MCQ + 2 short-answer, 70% pass mark): definition fields, schema rules (SEP-2106), the two error channels, annotation semantics, pagination/caching, and list-changed mechanics. Next: Chapter 02-06 — resources and resource templates, the read-side primitive.
