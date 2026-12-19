# Chapter 02-06 — Resources and Resource Templates

```yaml
chapter_code: "02-06"
title: "Resources and Resource Templates: Context on the Wire"
season: "Season 02 — MCP Architecture and Official Specifications"
estimated_time: "5–6 hours"
prerequisites:
  - "Chapters 02-01..02-05 (message layer, lifecycle, tools)"
  - "Season 01: 01-02-json-and-json-schema.md (URIs, base64), 01-04-http-and-transport-fundamentals.md"
spec_revision: "2026-07-28 (current stable); 2025-06-18 structured outputs; -32002→-32602 renumbering cited"
exercise_file: "exercises/exercise-02-06.md"
quiz_file: "assessments/season-02/quizzes/quiz-02-06.md"
```

## 1. Chapter Introduction

Tools are how models *act*; resources are how they *see*. A resource is "a standardized way for servers to expose … data that provides context to language models, such as files, database schemas, or application-specific information. Each resource is uniquely identified by a URI" (spec: *Server Features / Resources*, revision `2026-07-28`). If you have run a config-management or log-aggregation stack, you already think in resources: identifiers that address content, mime types that describe it, and freshness semantics that decide when to refetch.

MCP's resource model maps one-to-one onto that intuition, with three protocol-grade refinements you will implement this chapter. First, **URI templates** (RFC 6570): a server can expose a parameterized family of resources — `logs://{service}/{date}` — and the client expands the template to mint concrete URIs. Second, **subscriptions**: in `2026-07-28`, change notifications are transport-neutral and fully opt-in via `subscriptions/listen` with a per-resource filter, replacing the older `resources/subscribe`/`resources/unsubscribe` pair (removed by SEP-2575). Third, **the error contract**: a missing resource is `-32602` Invalid Params in this revision (renumbered from `-32002` by SEP-2164), and an empty `contents` array **MUST NOT** be used to signal absence.

We will build a log-serving MCP server over the raw protocol — static resources, a URI template, text and binary (base64) contents, list-changed and per-resource subscriptions — and a client that expands templates, caches with `ttlMs`, and invalidates on `notifications/resources/updated`.

**Sources used in this chapter** (local corpus, verified 2026-12-19): `server__resources.mdx`, `basic__patterns__subscriptions.mdx`, `schema.ts` (`Resource`, `ResourceTemplate`, `TextResourceContents`, `BlobResourceContents`, `SubscriptionFilter`, `SubscriptionsListenRequest`), `server__utilities__pagination.mdx`, `server__utilities__caching.mdx`, `server__utilities__completion.mdx`, `basic__patterns__mrtr.mdx`.

## 2. Learning Objectives

By the end of this chapter you will be able to:

1. **Implement `resources/list`** — the `Resource` shape (uri, name, title, description, mimeType, size, annotations), pagination, and cache hints.
2. **Implement `resources/read`** — `TextResourceContents` and `BlobResourceContents`, multi-content responses, and correct not-found errors (`-32602`, never an empty array).
3. **Design and serve resource templates** — RFC 6570 syntax, `resources/templates/list`, and template-to-URI expansion in the client.
4. **Run subscriptions** — `subscriptions/listen` with the `resourceSubscriptions` filter, acknowledgment ordering, `notifications/resources/updated` correlation by `subscriptionId`, cancellation, and graceful closure.
5. **Apply URI design principles** — `https://` for client-fetchable content, `file://` for filesystem-like resources, custom RFC 3986 schemes, and the security constraints on each.
6. **Use resource annotations** — `audience`, `priority`, `lastModified` — for host-side context selection.
7. **Wire MRTR into `resources/read`** — returning `InputRequiredResult` when reading requires client input.
8. **Build** a log-server exposing static resources + a template + subscriptions, with a pytest suite covering the read/error/subscription drills.

## 3. Prerequisites

- **Season 01 artifacts**: URI/encoding fundamentals (`01-02-json-and-json-schema.md`), HTTP/SSE streaming (`01-04-http-and-transport-fundamentals.md` — the same streaming intuitions back the `subscriptions/listen` stream).
- **Chapters 02-01 through 02-05** — the message models, dispatcher, and tool-server patterns are extended here.
- **Software**: Python 3.12, `pydantic` v2, `pytest`, stdlib `urllib`/`base64`. No MCP SDKs.

## 4. Theory: Detailed Explanation

### 4.1 The capability declaration

"Servers that support resources **MUST** declare the `resources` capability" (resources page, § Capabilities). Two optional flags: `listChanged` (will the server emit list-changed notifications) and `subscribe` (does the server support resource-specific update notifications for resources requested through `subscriptions/listen` using the `resourceSubscriptions` filter). Servers may advertise either, both, or neither — `{}` is legal. As with tools, the resource set **MUST** respond to `resources/list` with the set currently available to the requesting client; it **MAY** be empty and change over time, **MUST NOT** vary per-connection or as a side effect of other requests, and **MAY** vary by per-request authorization.

### 4.2 `resources/list` — inventory

Request: optional `cursor` (paginated; also cacheable). Response: `resources` (each a `Resource`), `nextCursor` when more pages exist, `ttlMs`/`cacheScope`. The `Resource` shape (resources page, § Data Types; schema.ts):

- **`uri`** — unique identifier (RFC 3986).
- **`name`** — required short name.
- **`title`** — optional human-readable display name.
- **`description`**, **`icons`**, **`mimeType`** — optional.
- **`size`** — optional, in bytes — a hint the host can use to budget context.
- **`annotations`** — optional (see §4.7).

### 4.3 `resources/read` — contents

Request: `uri`. Response: `contents` — an array of content objects. "Servers **MAY** return multiple resource contents in response to a single `resources/read` request. For example, a server could return the contents of several files when a directory resource is read" (resources page, § Reading Resources). Each content object is one of:

- **Text**: `{"uri": ..., "mimeType": ..., "text": "..."}` (`TextResourceContents`).
- **Binary**: `{"uri": ..., "mimeType": ..., "blob": "<base64>"}` (`BlobResourceContents`) — "Binary data **MUST** be properly encoded" (security considerations).

The operation supports caching; the spec's example uses `ttlMs: 60000, cacheScope: "private"` — read results default to private scope because they often depend on the authenticated user.

**MRTR interaction**: "Servers **MAY** also respond to `resources/read` with an `InputRequiredResult` to indicate that additional input is needed before the resource can be read … When retrying the request, clients include `inputResponses` and, if provided by the server, `requestState`" (resources page, § Reading Resources). The MRTR page's table confirms `resources/read` is one of the three requests that support it (`prompts/get`, `resources/read`, `tools/call`), and servers **MUST NOT** send `InputRequiredResult` on any other request.

### 4.4 Not-found semantics — the sharp edge

From the resources page, § Error Handling:

- "If the requested resource does not exist, servers **MUST** return a JSON-RPC error with code `-32602` (Invalid Params)" — renumbered from `-32002` by SEP-2164 in `2026-07-28`.
- "Servers **SHOULD** return `-32603` for internal errors."
- "For backwards compatibility, clients **SHOULD** also accept `-32002` as a resource not found error, as earlier protocol versions used this code."
- "Servers **MUST NOT** return an empty `contents` array for a non-existent resource. An empty array is ambiguous — it could mean the resource exists but has no content, or that it doesn't exist at all."

That last rule is the one implementations violate most: returning `{"contents": []}` reads as success to a naive client, which then "sees" an empty resource. Fail loudly with `-32602` and the URI in `data`.

### 4.5 Resource templates — RFC 6570

"Resource templates allow servers to expose parameterized resources using URI templates" (resources page, § Resource Templates). A `ResourceTemplate` carries `uriTemplate`, `name`, optional `title`/`description`/`mimeType`/`annotations` — the `mimeType` "only included if all resources that match the template have the same type." Templates are listed by `resources/templates/list` (paginated + cacheable). "Arguments may be auto-completed through the completion API" — `completion/complete` with a `ref` of type `ref/resource` naming the template and an `argument` `{name, value}`.

RFC 6570 level-1 expansion is the common case: `{var}` substitutes a percent-encoded value. Level 2/3 operators (`{+var}` reserved expansion, `{#var}`, `{.var}`, `{/var}`, `{;var}`, `{?var}`, `{&var}`) change encoding and prefix behavior. For log URIs, `{+path}` is handy when the value is already a path segment sequence. Clients **SHOULD** validate expanded URIs against the template's variable constraints the server declares in `description` (conventionally) or via their own knowledge.

Templates are *metadata*: the concrete URI still flows through `resources/read`. And note the tools-page counterpart — tools may return `resource_link` blocks pointing at URIs that are "not guaranteed to appear in the results of a `resources/list` request."

### 4.6 Subscriptions — the 2026-07-28 model

Subscriptions are now **transport-neutral** and consolidated into one request: `subscriptions/listen` (subscriptions page, `2026-07-28`). The client sends a request whose `notifications` filter selects what it wants:

| Field | Type | Delivers |
|---|---|---|
| `toolsListChanged` | `boolean` | `notifications/tools/list_changed` |
| `promptsListChanged` | `boolean` | `notifications/prompts/list_changed` |
| `resourcesListChanged` | `boolean` | `notifications/resources/list_changed` |
| `resourceSubscriptions` | `string[]` | `notifications/resources/updated` for these URIs |

All fields optional; omission = no subscription. "The server **MUST NOT** send notification types the client has not explicitly requested."

**Acknowledgment**: "The server **MUST** send `notifications/subscriptions/acknowledged` as the first message carrying the subscription's ID in `_meta` under `io.modelcontextprotocol/subscriptionId`, and **MUST NOT** send any notification on the subscription before it." (On stdio, where subscriptions share one channel, the ordering is per subscription ID — other subscriptions' messages **MAY** interleave before it.) The acknowledgment's `notifications` field reflects the subset the server agreed to honor; unsupported types are omitted, and the client **SHOULD** check the acknowledged filter against what it requested.

**Correlation**: every notification on the stream carries `io.modelcontextprotocol/subscriptionId`, "identifying the `subscriptions/listen` request that opened the stream. The value is the JSON-RPC ID of the `subscriptions/listen` request." Multiple concurrent subscriptions are fine — demultiplex by ID.

**Delivery transport**: on Streamable HTTP the response to `subscriptions/listen` is itself an SSE stream that stays open; on stdio, notifications flow on the shared channel (correlated only by `subscriptionId`). Request-scoped notifications (`notifications/progress`, `notifications/message`) flow only on the response stream of the request they relate to, never on the listen stream.

**Lifecycle**: a subscription ends when the client cancels (close the SSE stream on HTTP; `notifications/cancelled` referencing the listen request ID on stdio), when the server tears it down (it **SHOULD** respond to the original request with a `resultType: "complete"` result tagged with the `subscriptionId` — graceful closure — then close), or when the transport closes. "On stdio, if the connection is terminated and then re-established, the client **MUST** re-send `subscriptions/listen` to re-establish its subscriptions — the server holds no subscription state across reconnections."

**What was removed**: the `2026-07-28` changelog (SEP-2575) records that `subscriptions/listen` "replaces the HTTP GET endpoint and `resources/subscribe`/`resources/unsubscribe`". When interop literature mentions `resources/subscribe`, that is pre-`2026-07-28` vocabulary.

### 4.7 Annotations on resources

`audience` (array of `"user"`/`"assistant"`), `priority` (0.0–1.0, "1 means most important (effectively required), 0 means least"), `lastModified` (ISO 8601). Clients use them to filter (user-only vs. model-context), prioritize context inclusion, and sort by recency. Same caveat as tool annotations: they are hints; with untrusted servers they are advisory at best.

### 4.8 URI design principles

From the resources page, § Common URI Schemes:

- **`https://`** — "Used to represent a resource available on the web. Servers **SHOULD** use this scheme only when the client is able to fetch and load the resource directly from the web on its own." Otherwise, "servers **SHOULD** prefer to use another URI scheme, or define a custom one, even if the server will itself be downloading resource contents over the internet." The signal `https://` sends is: *you can fetch this yourself; don't ask me*.
- **`file://`** — filesystem-like resources; "the resources do not need to map to an actual physical filesystem." Servers **MAY** use XDG MIME types like `inode/directory` for non-regular files.
- **`git://`** — version-control integration.
- **Custom schemes** — **MUST** comply with RFC 3986. Inventing a scheme is legitimate protocol design; sloppy URI construction is not.

Design heuristics for infra servers: encode the *identity* of the data, not the location of the process (`logs://svc/api/2026-12-19`, not `http://host:9200/index/_search?q=...`); make URIs stable across server restarts; make templates' variables match how operators actually slice the data (service, date, severity).

## 5. Fundamental Concepts

1. **Resource** — URI-addressed context data; `name` required; optional type/size/annotation metadata.
2. **`resources/read` returns an array** — one read may yield many contents (directory reads).
3. **Text vs. blob contents** — `text` for UTF-8 strings, base64 `blob` for binary; **MUST** be properly encoded.
4. **Not-found = `-32602`** (renumbered from `-32002`); never an empty `contents` array.
5. **Templates** — RFC 6570 `uriTemplate`; listed via `resources/templates/list`; completion via `completion/complete`.
6. **`subscriptions/listen`** — one transport-neutral request; opt-in filter; acknowledgment-first ordering.
7. **`subscriptionId` correlation** — equals the listen request's JSON-RPC ID; on every notification.
8. **`notifications/resources/updated`** — per-resource invalidation; complements `ttlMs` caching.
9. **`listChanged`** — inventory-level invalidation via `notifications/resources/list_changed`.
10. **`audience`/`priority`/`lastModified`** — host-side context selection hints.

## 6. Technical Architecture

The read path and the notify path are deliberately decoupled:

```
                ┌──────────── client ────────────┐
                │  resource cache (uri→contents, │
                │  t_received, ttlMs, scope)     │
                └───┬───────────────────┬────────┘
      resources/read│                   │ subscriptions/listen
      (pull, per-uri)│                   │ {resourceSubscriptions:[uris]}
                    ▼                   ▼
        ┌───────────────────── server ──────────────────┐
        │  registry: static resources + templates       │
        │  read: uri → [Text|Blob contents] (-32602 if  │
        │        missing; MAY be InputRequiredResult)   │
        │  watch: uri → file watcher / poll loop        │
        │  ack: subscriptions/acknowledged (FIRST)      │
        │  emit: notifications/resources/updated        │
        │        (+ subscriptionId in _meta)            │
        └───────────────────────────────────────────────┘

  cache logic (caching page): fresh while now < t_received + ttlMs;
  notification ⇒ immediately stale; re-read on next access.
  scope: private ⇒ never share across authorization contexts.
```

The two paths meet only in the client's cache: pulls fill it, notifications invalidate it. The server never pushes contents — only the *signal* that a URI changed; the client decides whether to re-read.

## 7. Internal Execution Details

**A read, end to end.** Client sends `resources/read` with `{"uri": "logs://api/2026-12-19"}` and full `_meta`. Server: validates `_meta` (Chapter 02-03 rules), resolves the URI against its registry — static match, template expansion match, or nothing. Nothing ⇒ `-32602` with `data: {"uri": ...}`. Match ⇒ load content; choose `TextResourceContents` for UTF-8 (with `mimeType`, e.g. `text/plain`), `BlobResourceContents` with base64 for binary (e.g. a gzipped log bundle, `application/gzip`). Multi-content for directory-style URIs: one array entry per child. Attach `ttlMs` and `cacheScope: "private"` (read results are usually user-scoped). Client: cache keyed by (method, uri) — the caching page defines the key as method + result-affecting params; MRTR retries (with `inputResponses`/`requestState`) **MUST NOT** be cached.

**Template expansion (client).** Given `uriTemplate: "logs://{service}/{date}"` and desired `{"service": "api", "date": "2026-12-19"}`, level-1 expansion percent-encodes each value and substitutes: `logs://api/2026-12-19`. With `{+path}` (reserved expansion), pre-encoded slashes survive. A minimal RFC 6570 subset — `{var}` and `{+var}` — covers most MCP servers; the exercise implements both.

**Subscription lifecycle, internally.** Client allocates a request ID (say `41`) for `subscriptions/listen` with `resourceSubscriptions: ["logs://api/2026-12-19"]` and keeps the request logically open (HTTP: the SSE response stream; stdio: just remembers the ID). Server registers watcher state keyed by subscription ID 41, then **must** write `notifications/subscriptions/acknowledged` with `_meta['io.modelcontextprotocol/subscriptionId'] = 41` and the agreed filter *before* any `notifications/resources/updated`. On file change: write the updated notification with the same `subscriptionId` and `params.uri`. On teardown: respond to request 41 with `{"resultType": "complete", "_meta": {"io.modelcontextprotocol/subscriptionId": 41}}` — the graceful-closure shape — then drop the watcher. On stdio cancel: client sends `notifications/cancelled` with `requestId: 41`; server stops the watcher, sends nothing further.

**Cache invalidation wiring.** The updated notification names a URI; the client marks that cache entry stale immediately (the caching page: notification invalidates even a fresh entry). List-changed notifications invalidate the *inventory* cache (`resources/list` pages). MRTR interim results are never cached.

## 8. Diagrams

**Read vs. subscribe vs. notify (timeline):**

```
client                                server
  │ resources/read {uri:logs://api}    │
  │──────────────────────────────────►│ resolve → text contents
  │◄──────────────────────────────────│ result{contents, ttlMs:60000,
  │ cache(uri, t_recv, ttl)            │   cacheScope:"private"}
  │                                    │
  │ subscriptions/listen {id:41,       │
  │   resourceSubscriptions:[uri]}     │ register watcher
  │──────────────────────────────────►│
  │◄─ notifications/subscriptions/acknowledged (_meta.sub=41)  ← FIRST
  │                                    │
  │                                    │ file changes
  │◄─ notifications/resources/updated  │
  │   {_meta.sub:41, uri}              │
  │ invalidate cache[uri] → re-read    │
  │ resources/read (new id) ──────────►│
```

**Error decision for `resources/read`:**

```
uri resolves?
  ├─ no ──► JSON-RPC error -32602 {data:{uri}}   (NEVER contents:[])
  ├─ yes, needs input ──► InputRequiredResult (resultType:"input_required")
  └─ yes ──► contents[]
        ├─ text is UTF-8 ──► {uri, mimeType, text}
        └─ binary ──► {uri, mimeType, blob: base64}
        scope: "private" unless identical for all users
```

**Graceful vs. abrupt subscription close:**

```
graceful (server teardown):
  server ──► result{id:41, resultType:"complete", _meta.sub:41} ──► close
  client: subscription closed cleanly; log it.

abrupt (transport drop / crash):
  no terminal result; client MAY reconnect, and on stdio MUST re-send
  subscriptions/listen (server holds no state across reconnections).
```

## 9. Code Examples

Python 3.12, pydantic v2, raw protocol. A log-serving server: static resources, one RFC 6570 template, text + binary contents, subscriptions with acknowledgment ordering.

### 9.1 The resource store

```python
"""resource_store.py — resources, templates, contents, and watchers."""
from __future__ import annotations

import base64
from dataclasses import dataclass, field
from typing import Any
from urllib.parse import quote


@dataclass(frozen=True)
class TextContents:
    uri: str
    text: str
    mime_type: str = "text/plain"

    def wire(self) -> dict[str, Any]:
        return {"uri": self.uri, "mimeType": self.mime_type, "text": self.text}


@dataclass(frozen=True)
class BlobContents:
    uri: str
    blob: bytes
    mime_type: str = "application/octet-stream"

    def wire(self) -> dict[str, Any]:
        return {"uri": self.uri, "mimeType": self.mime_type,
                "blob": base64.b64encode(self.blob).decode("ascii")}


@dataclass
class ResourceEntry:
    uri: str
    name: str
    title: str | None = None
    description: str | None = None
    mime_type: str | None = None
    size: int | None = None
    annotations: dict[str, Any] = field(default_factory=dict)

    def listing(self) -> dict[str, Any]:
        out = {"uri": self.uri, "name": self.name}
        if self.title: out["title"] = self.title
        if self.description: out["description"] = self.description
        if self.mime_type: out["mimeType"] = self.mime_type
        if self.size is not None: out["size"] = self.size
        if self.annotations: out["annotations"] = self.annotations
        return out


@dataclass
class ResourceTemplateEntry:
    uri_template: str      # RFC 6570, e.g. "logs://{service}/{date}"
    name: str
    variables: tuple[str, ...]
    description: str | None = None
    mime_type: str | None = None

    def listing(self) -> dict[str, Any]:
        out = {"uriTemplate": self.uri_template, "name": self.name}
        if self.description: out["description"] = self.description
        if self.mime_type: out["mimeType"] = self.mime_type
        return out


def expand_rfc6570(template: str, values: dict[str, str]) -> str:
    """Level-1 ({var}) and reserved ({+var}) expansion — the practical subset."""
    out, i = [], 0
    while i < len(template):
        if template[i] == "{":
            end = template.index("}", i)
            var = template[i + 1:end]
            reserved = var.startswith("+")
            name = var[1:] if reserved else var
            if name not in values:
                raise KeyError(f"missing template variable {name!r}")
            raw = values[name]
            out.append(raw if reserved else quote(raw, safe=""))
            i = end + 1
        else:
            out.append(template[i])
            i += 1
    return "".join(out)


class ResourceStore:
    def __init__(self) -> None:
        self.resources: dict[str, ResourceEntry] = {}
        self.templates: dict[str, ResourceTemplateEntry] = {}
        self.contents: dict[str, TextContents | BlobContents] = {}
        self.watched: dict[str, set[int]] = {}      # uri -> subscription ids
        self.subscription_filter: dict[int, dict[str, Any]] = {}

    def add(self, entry: ResourceEntry, contents: TextContents | BlobContents) -> None:
        self.resources[entry.uri] = entry
        self.contents[entry.uri] = contents

    def read(self, uri: str) -> list[dict[str, Any]] | None:
        content = self.contents.get(uri)
        return [content.wire()] if content else None

    def notify_change(self, uri: str) -> list[tuple[int, dict[str, Any]]]:
        """Emit notifications/resources/updated for watchers of uri."""
        out: list[tuple[int, dict[str, Any]]] = []
        for sub_id in self.watched.get(uri, set()):
            out.append((sub_id, {
                "jsonrpc": "2.0",
                "method": "notifications/resources/updated",
                "params": {
                    "_meta": {"io.modelcontextprotocol/subscriptionId": sub_id},
                    "uri": uri,
                },
            }))
        return out
```

### 9.2 The resource server over raw JSON-RPC

```python
"""resource_server.py — resources + templates + subscriptions, raw protocol."""
from __future__ import annotations

import json
from typing import Any

from resource_store import (
    BlobContents, ResourceEntry, ResourceStore, ResourceTemplateEntry, TextContents,
    expand_rfc6570,
)

PV = "io.modelcontextprotocol/protocolVersion"
CC = "io.modelcontextprotocol/clientCapabilities"
SI = "io.modelcontextprotocol/serverInfo"
SUB = "io.modelcontextprotocol/subscriptionId"


def build_store() -> ResourceStore:
    store = ResourceStore()
    store.add(
        ResourceEntry(
            uri="logs://api/2026-12-19", name="api.log.2026-12-19",
            title="API service log", description="Today's API service log",
            mime_type="text/plain", size=2048,
            annotations={"audience": ["user", "assistant"], "priority": 0.8,
                         "lastModified": "2026-12-19T14:30:00Z"},
        ),
        TextContents(uri="logs://api/2026-12-19",
                     text="14:30:01 GET /health 200\n14:30:04 POST /api/tool 500\n"),
    )
    store.add(
        ResourceEntry(
            uri="logs://api/2026-12-19.gz", name="api.log.2026-12-19.gz",
            description="Gzipped bundle of today's API logs",
            mime_type="application/gzip",
        ),
        BlobContents(uri="logs://api/2026-12-19.gz", blob=b"\x1f\x8b\x08raw-gzip",
                     mime_type="application/gzip"),
    )
    store.templates["logs-by-service-date"] = ResourceTemplateEntry(
        uri_template="logs://{service}/{date}",
        name="Service logs by date", variables=("service", "date"),
        description="Access a service's log for a given date",
        mime_type="text/plain",
    )
    return store


class ResourceServer:
    def __init__(self) -> None:
        self.store = build_store()
        self.server_info = {"name": "log-server", "version": "1.0.0"}
        self.capabilities = {"resources": {"listChanged": True, "subscribe": True}}

    def handle(self, raw: str) -> list[str]:
        """Returns the response/notification lines for one incoming message."""
        value: dict[str, Any] = json.loads(raw)
        if "method" not in value:
            return []
        params: dict[str, Any] = value.get("params") or {}
        meta = params.get("_meta") or {}
        if "id" not in value:  # notification in
            return self._on_notification(value, params)
        if PV not in meta or CC not in meta:
            return [self._error(value["id"], -32602, "required _meta fields missing")]

        method = value["method"]
        request_id = value["id"]
        if method == "resources/list":
            return [self._resources_list(request_id)]
        if method == "resources/templates/list":
            return [self._templates_list(request_id)]
        if method == "resources/read":
            return [self._resources_read(request_id, params)]
        if method == "subscriptions/listen":
            return self._subscriptions_listen(request_id, params)
        if method == "server/discover":
            return [self._discover(request_id)]
        return [self._error(request_id, -32601, f"Method not found: {method}")]

    # --- list/read -----------------------------------------------------------

    def _resources_list(self, request_id: Any) -> str:
        return json.dumps({"jsonrpc": "2.0", "id": request_id, "result": {
            "resultType": "complete",
            "resources": [r.listing() for r in self.store.resources.values()],
            "ttlMs": 60_000, "cacheScope": "public",
            "_meta": {SI: self.server_info},
        }})

    def _templates_list(self, request_id: Any) -> str:
        return json.dumps({"jsonrpc": "2.0", "id": request_id, "result": {
            "resultType": "complete",
            "resourceTemplates": [t.listing() for t in self.store.templates.values()],
            "ttlMs": 60_000, "cacheScope": "public",
            "_meta": {SI: self.server_info},
        }})

    def _resources_read(self, request_id: Any, params: dict[str, Any]) -> str:
        uri = params.get("uri")
        if not isinstance(uri, str):
            return self._error(request_id, -32602, "params.uri must be a string")
        # Template expansion: URIs not in the static registry may still be
        # servable if they match a registered template with concrete values.
        contents = self.store.read(uri)
        if contents is None and "{" not in uri:
            contents = self._try_template_fill(uri)
        if contents is None:
            # MUST be -32602 (renumbered from -32002 by SEP-2164); MUST NOT
            # return an empty contents array for a missing resource.
            return self._error(request_id, -32602, "Resource not found",
                               data={"uri": uri})
        return json.dumps({"jsonrpc": "2.0", "id": request_id, "result": {
            "resultType": "complete", "contents": contents,
            "ttlMs": 60_000, "cacheScope": "private",
            "_meta": {SI: self.server_info},
        }})

    def _try_template_fill(self, uri: str) -> list[dict[str, Any]] | None:
        for template in self.store.templates.values():
            prefix = template.uri_template.split("{")[0]
            if uri.startswith(prefix):
                tail = uri[len(prefix):]
                parts = tail.split("/")
                if len(parts) == len(template.variables):
                    values = dict(zip(template.variables, parts, strict=True))
                    synthetic = f"{expand_rfc6570(template.uri_template, values)}"
                    if synthetic == uri:  # round-trip check
                        text = f"log for {values} (synthesized from template)"
                        return [TextContents(uri=uri, text=text).wire()]
        return None

    # --- subscriptions ---------------------------------------------------------

    def _subscriptions_listen(self, request_id: Any, params: dict[str, Any]) -> list[str]:
        wanted: dict[str, Any] = params.get("notifications") or {}
        agreed: dict[str, Any] = {}
        uris: list[str] = []
        if wanted.get("resourcesListChanged"):
            agreed["resourcesListChanged"] = True
        if isinstance(wanted.get("resourceSubscriptions"), list):
            uris = [u for u in wanted["resourceSubscriptions"]
                    if isinstance(u, str) and u in self.store.contents]
            if uris:
                agreed["resourceSubscriptions"] = uris
                for uri in uris:
                    self.store.watched.setdefault(uri, set()).add(request_id)
        self.store.subscription_filter[request_id] = agreed

        # Acknowledgment MUST be the first message on this subscription.
        ack = json.dumps({
            "jsonrpc": "2.0", "method": "notifications/subscriptions/acknowledged",
            "params": {"_meta": {SUB: request_id}, "notifications": agreed},
        })
        # The final result arrives only at graceful closure (not now);
        # on stdio the request stays logically open. We return just the ack.
        return [ack]

    def graceful_close(self, request_id: Any) -> str:
        """Server-initiated teardown: complete result + subscriptionId."""
        for watchers in self.store.watched.values():
            watchers.discard(request_id)
        self.store.subscription_filter.pop(request_id, None)
        return json.dumps({"jsonrpc": "2.0", "id": request_id, "result": {
            "resultType": "complete", "_meta": {SUB: request_id},
        }})

    def _discover(self, request_id: Any) -> str:
        return json.dumps({"jsonrpc": "2.0", "id": request_id, "result": {
            "resultType": "complete",
            "supportedVersions": ["2026-07-28"],
            "capabilities": self.capabilities,
            "_meta": {SI: self.server_info},
            "ttlMs": 3_600_000, "cacheScope": "public",
        }})

    def _on_notification(self, value: dict[str, Any], params: dict[str, Any]) -> list[str]:
        if value["method"] == "notifications/cancelled":
            request_id = params.get("requestId")
            for watchers in self.store.watched.values():
                watchers.discard(request_id)
            self.store.subscription_filter.pop(request_id, None)
        return []  # notifications get no response

    def _error(self, request_id: Any, code: int, message: str,
               data: Any = None) -> str:
        error: dict[str, Any] = {"code": code, "message": message}
        if data is not None:
            error["data"] = data
        return json.dumps({"jsonrpc": "2.0", "id": request_id, "error": error})
```

### 9.3 Client-side: template expansion, caching, and subscription demux

```python
"""resource_client.py — read, cache, expand, subscribe, invalidate."""
from __future__ import annotations

import json
import time
from typing import Any

from resource_store import expand_rfc6570

PV = "io.modelcontextprotocol/protocolVersion"
CC = "io.modelcontextprotocol/clientCapabilities"
CI = "io.modelcontextprotocol/clientInfo"
SUB = "io.modelcontextprotocol/subscriptionId"


class ResourceClient:
    """Minimal raw-protocol client for the resource surface."""

    def __init__(self, transport: Any) -> None:  # transport: send(str) -> None
        self._transport = transport
        self._replies: list[dict[str, Any]] = []
        self._cache: dict[str, tuple[float, dict[str, Any]]] = {}
        self._subscriptions: dict[int, dict[str, Any]] = {}

    def _request(self, method: str, params: dict[str, Any]) -> dict[str, Any]:
        payload = {"jsonrpc": "2.0", "id": id(self), "method": method, "params": {
            **params, "_meta": {PV: "2026-07-28", CC: {},
                                CI: {"name": "ops-host", "version": "1.0"}}}}
        # id() is a stand-in for a proper allocator in this single-threaded drill.
        self._transport.send(json.dumps(payload))
        return {}

    # --- pull path -------------------------------------------------------------

    def read(self, uri: str, fresh_within_ms: int = 0) -> dict[str, Any] | None:
        cached = self._cache.get(uri)
        if cached and (time.monotonic() - cached[0]) * 1000 < fresh_within_ms:
            return cached[1]
        reply = self._request("resources/read", {"uri": uri})
        if "result" in reply:
            self._cache[uri] = (time.monotonic(), reply)
            return reply
        if reply.get("error", {}).get("code") in (-32602, -32002):
            # Modern: -32602. Legacy: -32002 (clients SHOULD accept both).
            return None
        raise RuntimeError(f"resources/read failed: {reply.get('error')}")

    def list_templates(self) -> list[dict[str, Any]]:
        reply = self._request("resources/templates/list", {})
        return reply.get("result", {}).get("resourceTemplates", [])

    def expand(self, template_uri: str, values: dict[str, str]) -> str:
        return expand_rfc6570(template_uri, values)

    # --- notify path --------------------------------------------------------------

    def on_message(self, raw: str) -> None:
        value = json.loads(raw)
        if value.get("method") == "notifications/subscriptions/acknowledged":
            sub_id = value["params"]["_meta"][SUB]
            self._subscriptions[sub_id] = value["params"].get("notifications", {})
        elif value.get("method") == "notifications/resources/updated":
            sub_id = value["params"]["_meta"][SUB]
            uri = value["params"]["uri"]
            self._cache.pop(uri, None)            # invalidate immediately
            print(f"[sub {sub_id}] invalidated {uri}")
        elif value.get("method") == "notifications/resources/list_changed":
            self._cache.clear()                    # inventory changed: drop all
            print("[list_changed] inventory cache cleared")

    def subscribe(self, request_id: int, uris: list[str]) -> None:
        payload = {"jsonrpc": "2.0", "id": request_id,
                   "method": "subscriptions/listen",
                   "params": {
                       "notifications": {"resourceSubscriptions": uris},
                       "_meta": {PV: "2026-07-28", CC: {}},
                   }}
        self._transport.send(json.dumps(payload))
```

### 9.4 Drills (pytest)

```python
"""test_resource_server.py — read/error/subscription drills."""
from __future__ import annotations

import json
from typing import Any

from resource_server import ResourceServer

PV = "io.modelcontextprotocol/protocolVersion"
CC = "io.modelcontextprotocol/clientCapabilities"
META = {"_meta": {PV: "2026-07-28", CC: {}}}


def handle(server: ResourceServer, request: dict[str, Any]) -> dict[str, Any]:
    lines = server.handle(json.dumps(request))
    return json.loads(lines[0]) if lines else {}


def test_read_text_contents() -> None:
    reply = handle(ResourceServer(), {"jsonrpc": "2.0", "id": 1, "method": "resources/read",
                                      "params": {**META, "uri": "logs://api/2026-12-19"}})
    contents = reply["result"]["contents"]
    assert contents[0]["text"].startswith("14:30:01")
    assert reply["result"]["cacheScope"] == "private"


def test_read_blob_contents_base64() -> None:
    import base64
    reply = handle(ResourceServer(), {"jsonrpc": "2.0", "id": 2, "method": "resources/read",
                                      "params": {**META, "uri": "logs://api/2026-12-19.gz"}})
    blob = reply["result"]["contents"][0]["blob"]
    assert base64.b64decode(blob).startswith(b"\x1f\x8b")  # gzip magic


def test_missing_resource_is_32602_not_empty() -> None:
    reply = handle(ResourceServer(), {"jsonrpc": "2.0", "id": 3, "method": "resources/read",
                                      "params": {**META, "uri": "logs://nope/2020-01-01"}})
    assert reply["error"]["code"] == -32602            # renumbered from -32002 (SEP-2164)
    assert reply["error"]["data"]["uri"] == "logs://nope/2020-01-01"
    assert "result" not in reply                        # NEVER contents: []


def test_templates_listed_and_expansion_served() -> None:
    server = ResourceServer()
    templates = handle(server, {"jsonrpc": "2.0", "id": 4,
                                "method": "resources/templates/list",
                                "params": META})["result"]["resourceTemplates"]
    assert templates[0]["uriTemplate"] == "logs://{service}/{date}"
    reply = handle(server, {"jsonrpc": "2.0", "id": 5, "method": "resources/read",
                            "params": {**META, "uri": "logs://worker/2026-12-18"}})
    assert reply["result"]["contents"][0]["uri"] == "logs://worker/2026-12-18"


def test_subscription_ack_first_then_updated() -> None:
    server = ResourceServer()
    listen = {"jsonrpc": "2.0", "id": 41, "method": "subscriptions/listen",
              "params": {**META, "notifications": {
                  "resourceSubscriptions": ["logs://api/2026-12-19"]}}}
    lines = server.handle(json.dumps(listen))
    first = json.loads(lines[0])
    assert first["method"] == "notifications/subscriptions/acknowledged"
    assert first["params"]["_meta"]["io.modelcontextprotocol/subscriptionId"] == 41

    updates = server.store.notify_change("logs://api/2026-12-19")
    assert len(updates) == 1
    updated = json.loads(updates[0][1])
    assert updated["method"] == "notifications/resources/updated"
    assert updated["params"]["uri"] == "logs://api/2026-12-19"
    assert updated["params"]["_meta"]["io.modelcontextprotocol/subscriptionId"] == 41


def test_graceful_closure_shape() -> None:
    server = ResourceServer()
    server.handle(json.dumps({"jsonrpc": "2.0", "id": 41,
                              "method": "subscriptions/listen",
                              "params": {**META, "notifications": {"resourceSubscriptions": [
                                  "logs://api/2026-12-19"]}}}))
    closure = json.loads(server.graceful_close(41))
    assert closure["result"]["resultType"] == "complete"
    assert closure["result"]["_meta"]["io.modelcontextprotocol/subscriptionId"] == 41
```

## 10. Practical Engineering Scenarios

- **Log context for incident agents.** The Ops Assistant v2 attaches `logs://{service}/{date}` as a resource template; the model (or the user via picker) expands to a concrete URI and reads. Annotations route it: `audience: ["assistant"]` + `priority: 0.8` puts it into model context automatically; `priority: 0.2` documentation stays in the UI.
- **Live tail without polling.** The host opens `subscriptions/listen` for the incident's URIs; the server watches the files (asyncio `watchfiles`-style loop) and emits `notifications/resources/updated`; the client invalidates and re-reads only on demand. Between notifications, `ttlMs` prevents gratuitous refetches — the exact composition the caching page describes.
- **Config-as-resource with privacy.** `config://prod/database` returns `cacheScope: "private"` because contents vary by the caller's scopes; the host must key its cache by authorization context (caching page: "Caches **MUST NOT** be shared across authorization contexts").
- **Binary artifacts.** Runbooks, flamegraphs, and core dumps served as `BlobResourceContents` with base64 and correct `mimeType`; the host decides whether the model ever sees them (usually the host renders, the model gets a `resource_link`).
- **Directory-style multi-content.** `logs://api/` (one read, many contents) lets a host pull a whole day in one request — implement it as multiple `TextResourceContents` in one array, per the spec's directory example.

## 11. Common Mistakes

1. **Empty `contents` for missing resources.** The spec forbids it: `MUST NOT` return an empty array for a non-existent resource — it is ambiguous. Return `-32602` with the URI in `data`.
2. **Emitting `-32002`.** That code is pre-`2026-07-28`; modern servers **MUST NOT** emit it, though clients **SHOULD** accept it. Servers emit `-32602`; runbooks carry both.
3. **Sending notifications before the acknowledgment.** The acknowledgment **MUST** be the first message on the subscription; emitting an `updated` before it breaks clients that demultiplex strictly.
4. **Forgetting `subscriptionId` on notifications.** On stdio there is no per-request stream — without `io.modelcontextprotocol/subscriptionId` in `_meta`, the client cannot correlate anything.
5. **Caching across authorization contexts.** `cacheScope: "private"` results **MUST NOT** be shared across authorization contexts; a shared LRU keyed only by URI leaks data between tokens.
6. **Overloading `https://`.** Only for resources the client can fetch itself; a server that proxies web content should use a custom scheme so clients know to route through `resources/read`.
7. **Template URIs that don't round-trip.** If expansion of collected values cannot reproduce the URI, template resolution is broken (percent-encoding, reserved operators). The server's round-trip check in `_try_template_fill` is the cheap guard.
8. **Pushing contents on update.** `notifications/resources/updated` carries only the URI. Pushing full contents in the notification is a protocol violation (server **MUST NOT** send unrequested notification types) and defeats the client's cache control.

## 12. Security Implications

- **Path traversal is the classic resource attack.** "Servers **MUST** sanitize file paths to prevent directory traversal attacks when serving `file://` resources" (resources page, § Security Considerations). Resolve and constrain to a root; reject `..` and symlink escapes; never interpolate raw URIs into filesystem paths.
- **URIs are attacker-controlled input.** "Servers **MUST** validate all resource URIs" — scheme allowlists, length caps, and template-variable validation before any resolution.
- **Access controls before content.** Resource permissions **SHOULD** be checked before operations; the set a caller sees **MAY** vary by per-request authorization — use it (scope-filtered `resources/list`), and never rely on `cacheScope` alone for access control (caching page: servers **MUST** apply per-primitive access controls).
- **Binary data **MUST** be properly encoded** — and consumers must treat declared `mimeType` as advisory: sniff magic bytes before rendering (the base-protocol icons guidance applies the same discipline).
- **`https://` resources are fetches, not reads.** When the client fetches directly, the usual web rules apply: SSRF posture, no credential forwarding, scheme validation.
- **Subscription filters are consent.** The server **MUST NOT** send notification types the client did not request — treat a filter violation as a protocol breach worth alerting on; a chatty server is either broken or probing.

## 13. Performance Considerations

- **Pull only what changed.** The subscription model pushes a *signal*, not the payload; re-read happens only if the model still needs the URI. For large logs this is the difference between kilobytes and gigabytes of traffic.
- **`ttlMs` prevents refetch storms.** Fresh-window caching with `private` scope and notification-based invalidation gives you HTTP-like semantics without HTTP; the caching page's note applies — TTL is a freshness hint, not a guarantee, and polling (if you choose it) **MUST** apply jitter and backoff.
- **`size` is a budgeting hint.** Hosts can refuse to read resources whose `size` would blow the context window; set it honestly.
- **Multi-content reads amortize round trips.** One `resources/read` for a directory beats N per-file reads on latency-bound transports.
- **Base64 inflates binary by ~33%.** For big blobs prefer letting the client fetch via `https://` (when the content is web-servable) or emitting `resource_link` and deferring the fetch.
- **Demux cost is O(1) per notification** with the `subscriptionId` map — but keep watcher sets tidy on cancel, or fan-out grows monotonically.

## 14. Engineering Trade-offs

- **Resources vs. tools for read access.** Resources are application-driven (host picks what enters context) and cacheable; tools are model-driven (the LLM decides to call) and side-effect-ful. Exposing a read-only DB query as a *tool* costs you caching, annotation-driven context selection, and subscription invalidation; exposing a mutation as a *resource* abuses the read path. Match the primitive to the consumer.
- **Templates vs. enumerated resources.** Templates compress inventory (one row covers ∞ URIs) at the cost of client-side expansion and completion UX. For bounded, small sets, enumerate; for cartesian families, template.
- **Subscriptions vs. TTL-only.** Subscriptions give instant invalidation but require a long-lived stream and server-side watcher state (scoped to the request — still stateless across requests, but a live resource); TTL-only is simpler but stales. The spec lets both coexist — use subscriptions for hot incident data, TTL for cold reference data.
- **Private vs. public cache scope.** `public` maximizes cache hits across users; `private` is correct whenever content varies by authorization. Wrong `public` is a data leak; wrong `private` is only a perf loss. Bias to `private`.
- **Text vs. blob.** Text rides directly into model context; blob defers decoding to the host. When the model never needs the bytes, blob + `resource_link` is cheaper.

## 15. Official References

All URLs accessed 2026-12-19.

- Server Features / Resources — the normative chapter source: https://modelcontextprotocol.io/specification/2026-07-28/server/resources
- Basic Protocol / Patterns / Subscriptions — `subscriptions/listen` mechanics: https://modelcontextprotocol.io/specification/2026-07-28/basic/patterns/subscriptions
- Basic Protocol / Patterns / Multi Round-Trip Requests — `InputRequiredResult` on `resources/read`: https://modelcontextprotocol.io/specification/2026-07-28/basic/patterns/mrtr
- Server Utilities / Caching — `ttlMs`/`cacheScope`, invalidation on notification: https://modelcontextprotocol.io/specification/2026-07-28/server/utilities/caching
- Server Utilities / Pagination — cursor rules for list operations: https://modelcontextprotocol.io/specification/2026-07-28/server/utilities/pagination
- Server Utilities / Completion — template argument autocomplete: https://modelcontextprotocol.io/specification/2026-07-28/server/utilities/completion
- Key Changes (changelog) — SEP-2575 (subscriptions/listen replaces resources/subscribe), SEP-2164 (-32002 → -32602): https://modelcontextprotocol.io/specification/2026-07-28/changelog
- RFC 6570 — URI templates: https://datatracker.ietf.org/doc/html/rfc6570
- RFC 3986 — URI generic syntax: https://datatracker.ietf.org/doc/html/rfc3986
- Canonical schema — `Resource`, `ResourceTemplate`, `SubscriptionsListenRequest`: https://github.com/modelcontextprotocol/modelcontextprotocol/blob/main/schema/2026-07-28/schema.ts

## 16. Practical Exercises

Work through `exercises/exercise-02-06.md` (est. 4–6 h). Highlights:

- **E1 (basic):** serve your own `~/.local/log` directory as resources with correct text/blob contents and `size`.
- **E2 (intermediate):** add a `metrics://{host}/{metric}/{window}` template with validation and a completion provider (`completion/complete` with `ref/resource`).
- **E3 (design):** write the URI scheme design doc for an internal infra MCP server — schemes, variables, cache scopes, and privacy rules.
- **E4 (debugging):** a resource server "leaks data across users" and "sometimes returns empty reads" — the planted bugs are a shared cache keyed only by URI and a not-found path returning `contents: []`; find and fix both.
- **E5 (advanced):** implement the full subscription loop over a real stdio subprocess: watch a file with asyncio, acknowledge-first, emit `updated`, handle `notifications/cancelled`, and verify the post-restart re-subscription requirement.

## 17. Knowledge Review

1. **Q: What error must a `2026-07-28` server return for a missing resource, and what must it never return?**
   A: `-32602` (Invalid Params), renumbered from the legacy `-32002` by SEP-2164; it must never return an empty `contents` array for a non-existent resource (ambiguous).
2. **Q: How does a client subscribe to changes of one specific resource in `2026-07-28`?**
   A: `subscriptions/listen` with `notifications.resourceSubscriptions: [uri]` — replacing the pre-`2026-07-28` `resources/subscribe`/`resources/unsubscribe` (removed by SEP-2575). Updates arrive as `notifications/resources/updated` tagged with `subscriptionId`.
3. **Q: What is the ordering rule for the subscription acknowledgment?**
   A: `notifications/subscriptions/acknowledged` **MUST** be the first message on the subscription (carrying the `subscriptionId`), and the server **MUST NOT** send any notification on the subscription before it.
4. **Q: When should a server use the `https://` scheme for a resource?**
   A: Only when the client can fetch and load the resource directly from the web on its own; otherwise prefer another or custom scheme, even if the server itself downloads the content over the internet.
5. **Q: Which three requests support `InputRequiredResult`, per the MRTR page?**
   A: `prompts/get`, `resources/read`, and `tools/call` — and servers **MUST NOT** send it on any other request.

## 18. Chapter Examination

Take the graded quiz at `assessments/season-02/quizzes/quiz-02-06.md` (10 MCQ + 2 short-answer, 70% pass mark): the resource model, contents variants, template mechanics, the subscription lifecycle, error-code semantics, and URI design. That completes Season 02's core protocol track — next, Season 03 replaces your hand-rolled client/server with official SDKs and shows what the abstractions buy (and hide).
