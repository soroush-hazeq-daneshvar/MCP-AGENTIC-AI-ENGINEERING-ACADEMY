# Chapter 03-03 — Resources, URI Templates, Media, and Subscriptions

```yaml
chapter_code: "03-03"
title: "Resources, URI Templates, Media, and Subscriptions"
season: "Season 03 — Professional MCP Server Engineering"
estimated_time: "5–6 hours"
prerequisites:
  - "Chapters 03-01, 03-02 (SDK architecture; tools and the Context)"
  - "Season 02: 02-06-resources-and-resource-templates.md (raw resources/read, templates, subscriptions), 02-10 (subscriptions/listen wire contract)"
sdk_versions:
  python_mcp: "2.4.0 (PyPI; requires Python >= 3.11 — this season uses 3.12)"
spec_revision: "2026-07-28 served natively; legacy resources/subscribe still served for pre-2026 clients"
exercise_file: "exercises/exercise-03-03.md"
quiz_file: "assessments/season-03/quizzes/quiz-03-03.md"
doc_verification_date: "2026-12-21 (official SDK doc trees, downloaded from modelcontextprotocol/python-sdk@main)"
```

## 1. Chapter Introduction

Season 02 lesson 02-06 taught you the resource half of the protocol by hand: a registry keyed by URI, a separate list for templates, the `TextResourceContents`/`BlobResourceContents` split, MIME types, and the subscription loop. You wrote `_h_resources_list`, `_h_resources_read`, `_h_templates_list`, and `_h_subscriptions_listen` in `seasons/season-02/season-project/raw-mcp/src/raw_mcp/server.py` — and you learned the design rule that separates this primitive from tools: **a resource is application-controlled** ("a `GET` — it loads data and changes nothing," first-steps), addressed by URI, not invoked by name.

The SDK compiles all of that into one decorator and a URI string. `@mcp.resource("config://app")` on a function is the entire static-resource registration; a `{placeholder}` in the URI moves it from `resources/list` to `resources/templates/list` and binds the placeholder to a function parameter. The MIME type is yours to declare, `str`/`bytes`/anything-JSON-serializable map onto the wire's text/blob contents, and — the part with the most new machinery — the 2026-07-28 subscription model (`subscriptions/listen`) plus the legacy `resources/subscribe` path are both served by the same `MCPServer`, with publishing reduced to `await ctx.notify_resource_updated(uri)`.

Two engineering themes recur through this chapter. **Addressing is a design surface**: URI shape, template operators (RFC 6570), and the SDK's path-safety checks determine what clients can ask for and what an attacker can smuggle into a handler. **Change notification is a contract about *cues*, not payloads**: every frame on a `subscriptions/listen` stream carries the subscription id and the URI that changed, never the content — clients refetch — and your Season 02 finding that the two eras listen on different pipes becomes the two-line publish pattern.

**Sources used in this chapter** (local corpus, verified 2026-12-21): `py/docs_servers_resources.md`, `py/docs_servers_uri-templates.md`, `py/docs_servers_media.md`, `py/docs_handlers_subscriptions.md`, `py/docs_handlers_context.md`, `py/docs_run_legacy-clients.md`.

## 2. Learning Objectives

By the end of this chapter you will be able to:

1. **Register resources** with `@mcp.resource(uri)` — static URIs and RFC 6570 templates — and predict exactly which wire method each generates (`resources/list`, `resources/templates/list`, `resources/read`).
2. **Use the full template operator set**: `{name}`, type conversion via annotations, `{+name}` multi-segment, `{?a,b}` query params, `{/name*}` segment lists — plus the parse-time rejections (adjacent variables, two multi-segment variables, defaulted query params).
3. **Return the right content kind** with the right `mime_type`: `str` → `TextResourceContents`, `bytes` → `BlobResourceContents` (base64), anything else → JSON text; and know when a resource should be an `EmbeddedResource` in a tool result instead.
4. **Configure path safety**: the default checks (`..`, absolute paths, null bytes), per-parameter exemptions with `ResourceSecurity(exempt_params=...)`, server-wide `resource_security=`, and `safe_join` as the real filesystem containment boundary.
5. **Publish and serve change notifications for both eras**: `ctx.notify_resource_updated` / `notify_*_changed` for `subscriptions/listen` streams, `ctx.session.send_*` for legacy sessions, and the two-line both-eras pattern.
6. **Scale subscriptions past one process** with a custom `SubscriptionBus`, or turn them off entirely with `MCPServer(subscriptions=False)`.

## 3. Prerequisites

- **Chapters 03-01, 03-02** — the mapping table, `MCPServer`, the `Context` object.
- **Season 02 lesson 02-06** — the raw wire contract: `Resource`, `ResourceTemplate`, `ReadResourceResult`, `resources/subscribe`, and the URI-matching you implemented by hand. Lesson 02-10 for the `subscriptions/listen` frames (acknowledgment first, subscription id in `_meta`, filter as contract).
- **Software**: Python 3.12, `mcp` 2.4.0, `pytest`. No paid APIs.
- **Data**: the exercises build a small `manuals/` directory tree — no network access required anywhere in this chapter.

## 4. Theory: Detailed Explanation

### 4.1 The resource and its two listings

"`@mcp.resource(uri)` on a function makes it a resource. The URI is the address, the return value is the content, the docstring is the description" (`py/docs_servers_resources.md`). "Resources are addressed, not named. A client asks for `config://app`, never for `get_config`." The SDK reads name and description from the function exactly as it does for tools.

One URI per record doesn't scale, so a **placeholder** moves the registration into the other listing: "`{user_id}` in the URI, `user_id: str` on the function. That is the entire contract … it leaves `resources/list` and shows up in `resources/templates/list` instead, as a pattern rather than an address" (resources). The client fills in the placeholder, reads a concrete URI, and one function answers all of them — with the matched value passed in. The result's `uri` is the concrete URI the client asked for, not the template.

The placeholder/parameter agreement is enforced at import time: "Rename the function parameter to `user` while the URI still says `{user_id}` and the decorator refuses **at import time**, before any client gets near it: `ValueError: Mismatch between URI parameters {'user_id'} and function parameters {'user'}`" (resources). A v2 change worth flagging: "URI templates are real RFC 6570 now. `{+path}`, `{?query}` and friends work, matching is exact instead of regex-loose, and path traversal in extracted values is rejected by default. Stricter templates fail at decoration time, not on the first request" (whats-new).

**Listing is lazy.** "Listing is cheap. Your function is **not** called during `resources/list`, only during `resources/read`, and only for the URI that was asked for. Expose a thousand resources and you pay for the ones somebody opens" (resources) — the same lazy contract you designed into your Season 02 registry.

### 4.2 The template operator set (RFC 6570)

From `py/docs_servers_uri-templates.md`, the operators that matter:

| Pattern | Example input | You get |
|---|---|---|
| `{name}` | `alice` | `"alice"` — stops at the first `/` |
| `{+path}` | `docs/intro.md` | `"docs/intro.md"` — keeps slashes |
| `{?a,b}` | `?a=1&b=2` | `"1"`, `"2"` — query params, lenient |
| `{/path*}` | `/a/b/c` | `["a", "b", "c"]` — segments as a list |

- **Type conversion**: "Extracted values arrive as strings, but you can declare a more specific type and the SDK will convert" — `order_id: int` receives `12345`, not `"12345"`.
- **Query params are lenient**: order doesn't matter, extras are ignored, and "omitted params fall through to your function defaults." Because of that leniency, `@mcp.resource` raises `ValueError` when a parameter bound to a trailing `{?...}`/`{&...}` variable has **no Python default** — it "would only surface as an opaque internal error on the first request that omits it" (uri-templates).
- **Percent-encoding**: what you register also matches in encoded form — "`books://café/{isbn}` serves both `books://café/978` and `books://caf%C3%A9/978`." The security corollary: "If you restrict access by comparing URIs, list the ones you allow. Blocking a URI doesn't block its percent-encoded form."
- **Parse-time rejections**: two variables with nothing between them (`{+path}{ext}`), more than one multi-segment variable, an unclosed brace, a variable used twice, unsupported RFC 6570 features like `{var:3}` — `UriTemplate.parse()` raises `InvalidUriTemplate` at decoration time, so "none of these ever reach a running server" (uri-templates).

### 4.3 What you return: MIME types and media

"Give each resource a `mime_type` and return whatever fits" (resources):

- `str` → sent as-is as `TextResourceContents`. The common case.
- `bytes` → `BlobResourceContents` with the bytes base64-encoded in `blob`.
- anything else JSON-serialisable (dict, list, Pydantic model, dataclass) → "the SDK serialises it to **JSON text** for you."

"`mime_type` is yours to declare, and it defaults to `text/plain`. The SDK never inspects what you return to guess it, so a `dict` resource you don't label is still advertised as plain text" (resources) — label your JSON resources `application/json` or clients will mis-render them.

**Binary and richer media in tool results** (`py/docs_servers_media.md`): the `Image` and `Audio` helpers (from `path=` or `data=` bytes, MIME guessed from suffix or explicit `format=`) become `ImageContent`/`AudioContent` blocks — "Media results carry no `structured_content` and no output schema." An `EmbeddedResource` (with `TextResourceContents` or `BlobResourceContents`) puts a document *with its URI and MIME type* into a result — "Use the URI the resource is registered under, so a client can tell that the attachment and `brand://guidelines` are the same document." A `ResourceLink(name=..., uri=...)` sends just the pointer for the client to `resources/read` later. One trap the docs flag: with `data=` and no `format=`, the SDK falls back to `image/png` / `audio/wav` — "Build an `Audio` from MP3 bytes that way and the client is told `mime_type="audio/wav"`, then faithfully fails to decode it. When you pass `data=`, pass `format=`."

**Ready-made resource classes** for when there's no function to write: `mcp.server.mcpserver.resources` ships `TextResource`, `BinaryResource`, `FileResource`, `HttpResource`, `DirectoryResource`, registered with `mcp.add_resource(...)`; "`HttpResource` assumes JSON, so declare the `mime_type` (`image/png`, say) when it fetches a binary file" (resources).

### 4.4 Path safety

"Template parameters come from the client. If they flow into filesystem or database operations unchecked, values like `../../etc/passwd` can resolve outside the directory you intended to serve" (uri-templates). Before your handler runs, the SDK rejects any parameter that: would escape via `..` components (component-based, not substring — `v1.0..v2.0` passes), looks like an absolute path (including a Windows drive-relative `C:foo`, which is why any single-letter-plus-colon value is rejected by default), or contains a null byte. "These checks apply to the decoded value, so they catch traversal regardless of how it was encoded (`../etc`, `..%2Fetc`, `%2E%2E/etc`, `..%5Cetc`, `%00` all get caught)."

The policy is configurable: `security=ResourceSecurity(exempt_params={"source"})` on one decorator, or `resource_security=` on the `MCPServer` constructor for the server-wide default (`reject_path_traversal`, `reject_absolute_paths`, `reject_null_bytes`, `exempt_params`). "These checks are a heuristic pre-filter; for filesystem access, `safe_join` remains the containment boundary" — `safe_join` resolves the path and verifies it stays inside your base directory, raising `PathEscapeError` (surfacing as a `ResourceError`) when it doesn't, and it "catches symlink escapes, `..` sequences, and absolute-path tricks that a simple string check would miss" (uri-templates).

### 4.5 Errors in resources

Resources draw the same tool/protocol line, with one named exception for the common case: "When [the book doesn't exist], raise `ResourceNotFoundError`. The SDK turns it into the protocol error the spec assigns to a missing resource: `-32602` with the requested URI in `data`, so the client knows *which* read failed" (handling-errors). `ResourceError` is the same thing for a failure that isn't "not found" (`-32603`, your message). Any other exception is a crash: the client gets `-32603` naming only the URI, the traceback goes to your log. "Notice there is no `is_error=True` half-result here. A resource read either returns contents or fails: resources have only the protocol path" — no model is in the loop to self-correct.

### 4.6 Subscriptions: the SDK serves `subscriptions/listen`

The 2026-07-28 contract you implemented in Season 02 — one long-lived request whose response *is* the stream — is built in: "`MCPServer` serves `subscriptions/listen` for you … The wire obligations (the acknowledgment as the first frame, per-stream filtering, the subscription id on every frame) are the SDK's job" (`py/docs_handlers_subscriptions.md`).

Your side is publishing: `await ctx.notify_resource_updated("board://sprint")` reaches every open stream that subscribed to that URI; `notify_tools_changed()`, `notify_prompts_changed()`, `notify_resources_changed()` are the siblings. "No subscribers, no work. Publishing to an idle server is a no-op, so you never check whether anyone is listening. You state what changed."

On the wire, the frames match your Season 02 implementation: the acknowledgment `notifications/subscriptions/acknowledged` first, then `notifications/resources/updated` — each carrying "the listen request's JSON-RPC id under `_meta`" as `io.modelcontextprotocol/subscriptionId`, and "Note what the update does *not* carry: the board. Every frame carries … [not] the payload." Events are **cues, not payloads**: "A dropped stream is gone, and events published while nobody was connected are not queued. Clients re-listen and refetch."

**Filtering is exact.** "`MCPServer` matches resource URIs as exact strings, so a stream that named `board://sprint` hears nothing about `board://sprint/tasks/1`." The filter is a contract: a stream that asked for tool-list changes and one URI receives those kinds and nothing else.

**The legacy pipe.** Clients that called `resources/subscribe` are served by `ctx.session.send_resource_updated(uri)`; the `notify_*` methods reach `subscriptions/listen` streams only. "Over HTTP, neither call reaches the other era's clients. To tell everyone, call both" — the two-line, no-`if` pattern (run/legacy-clients). On a modern connection the `send_*` call is quietly dropped; each does nothing when there is nobody to tell.

**Who may watch.** "By default every requested kind and URI is honored: any caller may watch any URI you publish … a caller your `files://{name}` handler would turn away can still open a stream on `files://payroll.csv` and learn that it changed, and when." The mitigation is a middleware on the `subscriptions/listen` request that validates the filter before the SDK acknowledges it, refusing with a uniform `MCPError` that names no URI. The decision holds for the stream's lifetime.

**Scaling and switching off.** Publishes travel over a `SubscriptionBus` (a Protocol — "two methods," `publish` and `subscribe`); the default is in-memory, per process. Behind a load balancer, a client's stream is pinned to one replica and "a publish on another replica has to reach it" — so you either give every replica the same bus (Redis pub/sub in ~20 lines, `MCPServer(subscriptions=RedisSubscriptionBus(redis))`), or turn notifications off: `MCPServer(subscriptions=False)` — a 2026 client "sees no change notifications advertised, and a `subscriptions/listen` request gets *Method not found*". To publish from outside a request, construct the bus yourself and hold the reference.

### 4.7 Season 02 design principles, carried into SDK ergonomics

The design rules you derived from the spec in lesson 02-06 do not change under the SDK; they change *where you enforce them*:

- **URI schemes are namespaces, not protocols.** `runbooks://`, `tenants://`, `board://` — the scheme is your naming layer; the SDK never resolves it. Choose it as deliberately as you chose your Season 02 URIs.
- **Concrete URIs in results, templates in listings.** The SDK enforces this for you now (the result's `uri` is the requested one), but you still design which URIs *exist*.
- **Reads must be cheap and side-effect free.** The application may attach a resource without asking the model; a resource handler that mutates state breaks the GET contract invisibly.
- **Change events are invalidations, not transports.** Design handlers so a refetch after `resources/updated` is always safe and idempotent — the cue/refetch loop is the contract, and both ends must honor it.

## 5. Fundamental Concepts

- **Application-controlled, addressed, read-only**: the resource split from tools; "Tools are for the model to act. Resources are for the application to read" (resources).
- **Two listings, one registry**: static URIs in `resources/list`, templates in `resources/templates/list`; read is dispatched by matching.
- **Content kinds are the return type**: `str` → text, `bytes` → blob, JSON-serialisable → JSON text; `mime_type` is a declaration, never a guess.
- **The filter is the contract** (subscriptions): deliver exactly what was asked, never more; the subscription id stamps every frame.
- **Cues, not payloads**: change events trigger refetches; the stream is not a replay log.
- **Era split lives in the publish call**: `notify_*` for 2026 streams, `session.send_*` for legacy sessions, both for everyone.

## 6. Technical Architecture

Mapping-table additions for this chapter:

| SDK abstraction | Wire messages | Season 02 proof |
|---|---|---|
| `@mcp.resource("config://app")` | `resources/list` entry + `resources/read` dispatch | 02-06 registry |
| `@mcp.resource("scheme://{param}")` | `resources/templates/list` entry (`uriTemplate`) + `resources/read` per match | 02-06 templates |
| RFC 6570 operators | The URI-matching layer you hand-rolled (regex-loose in your case; exact here) | 02-06 |
| `return "text"` / `return b"..."` | `TextResourceContents` / `BlobResourceContents` (base64 `blob`) | 02-06 |
| `mime_type=` | `mimeType` on the listing entry and contents | 02-06 |
| `ResourceNotFoundError` | `-32602` with URI in `data` | 02-06/02-12 |
| `ctx.notify_resource_updated(uri)` | `notifications/resources/updated` on `subscriptions/listen` streams | 02-10 |
| `ctx.session.send_resource_updated(uri)` | Legacy session's standalone stream | 02-06 |
| `MCPServer` built-in listen handler | `subscriptions/listen` + acknowledgment + id stamping + filtering | 02-10 |
| `MCPServer(subscriptions=bus)` | Cross-replica event delivery | — (new) |
| `MCPServer(subscriptions=False)` | No `listChanged` advertised; `Method not found` on listen | 02-10 capability gating |

## 7. Internal Execution Details

1. **Decoration time.** The URI is parsed with `UriTemplate.parse()`; malformed templates (`InvalidUriTemplate`) and placeholder/parameter mismatches (`ValueError`) fail here, before any client connects.
2. **`resources/list` / `resources/templates/list`.** The registry is enumerated; no handler runs. Static and templated registrations are partitioned into the two listings.
3. **`resources/read`.** The concrete URI is matched against static entries first, then templates; the match extracts variables (URL-decoded inside `match()`), converts them to annotated types, and runs the path-safety pre-filter — a rejected value stops matching entirely, so "no later (potentially more permissive) template is tried as a fallback. The client sees the same `-32602` 'Unknown resource' error it would for a URI that matches no template at all" (uri-templates).
4. **Return marshalling.** `str` → text contents; `bytes` → base64 blob; other JSON-serialisable values → JSON text. The `uri` on contents is the concrete requested URI.
5. **`subscriptions/listen`.** The built-in handler validates the filter, sends the acknowledgment as the first frame, stamps every subsequent frame with the request's id, and delivers only events inside the filter.
6. **Publishing.** `ctx.notify_*` calls `bus.publish(ServerEvent)`; the SDK does the stamping, filtering, and stream lifecycles — "a bus implementation cannot break the protocol. It can only move events between processes" (subscriptions). `ctx.session.send_*` writes to the calling client's connection, which for a legacy session is its standalone stream.

## 8. Diagrams

```text
resources/read dispatch:

 client: read orders://12345
   │
   ▼
 static registry ── no exact match
   │
   ▼
 templates, in registration order:
   orders://{order_id}  ── match! extract {"order_id": "12345"}
        │                     (URL-decode → "12345" → int 12345)
        ▼
 path-safety pre-filter (.. / absolute / null) ── reject ⇒ -32602, stop
        │ pass
        ▼
 get_order(order_id=12345) ── return value
        │
        ▼
 str → TextResourceContents / bytes → BlobResourceContents / else → JSON text

subscriptions, both eras:

 handler: await ctx.notify_resource_updated("board://sprint")
        │                                     └─ also: await ctx.session.send_resource_updated(...)
        ▼
   SubscriptionBus.publish(ResourceUpdated(uri=...))
        │
        ├── stream A (filter: board://sprint)  → notifications/resources/updated
        │      (every frame _meta.subscriptionId = listen request id)
        └── stream B (filter: toolsListChanged) → silent (filter is the contract)
```

## 9. Code Examples

### 9.1 A documentation server: static, templated, and binary resources

```python
# docs_server.py — mcp 2.4.0, Python 3.12
from pathlib import Path

from mcp.server import MCPServer
from mcp.server.mcpserver.exceptions import ResourceNotFoundError

mcp = MCPServer("Runbooks")

DOCS = Path(__file__).parent / "docs"


@mcp.resource("runbooks://index")
def index() -> str:
    """The list of available runbooks."""
    return "\n".join(f"- {p.stem}" for p in sorted(DOCS.glob("*.md")))


@mcp.resource("runbooks://{+path}")
def read_manual(path: str) -> str:
    """A runbook, addressed by its relative path (multi-segment)."""
    # {+path} keeps slashes: runbooks://ops/deploy.md → path="ops/deploy.md"
    file = DOCS / path
    if not file.exists():
        raise ResourceNotFoundError(f"No runbook at {path!r}.")
    return file.read_text(encoding="utf-8")


@mcp.resource("metrics://hosts/{host_id}{?window}")
def host_metrics(host_id: str, window: str = "1h") -> dict[str, float]:
    """CPU and memory series for one host, optionally windowed."""
    # {?window} is lenient: omitted ⇒ default; extras ignored; order free.
    return {"cpu_pct": 41.2, "mem_pct": 63.0, "window_h": float(window.rstrip("h"))}


@mcp.resource("brand://logo.png", mime_type="image/png")
def logo() -> bytes:
    """The deployment logo (binary → BlobResourceContents, base64 blob)."""
    return (DOCS.parent / "logo.png").read_bytes()
```

Note the four content behaviors: `index` is `str` text (default `text/plain`); `read_manual` uses `{+path}`; `host_metrics` returns a `dict` — JSON text, so a real deployment should add `mime_type="application/json"`; `logo` returns `bytes` and declares its MIME.

### 9.2 Filesystem resources with `safe_join` and path-safety configuration

```python
# safe_docs.py
from pathlib import Path

from mcp.server import MCPServer
from mcp.server.mcpserver import ResourceSecurity
from mcp.server.mcpserver.exceptions import ResourceError, ResourceNotFoundError
from mcp.shared.path_security import safe_join

mcp = MCPServer("Manuals")

MANUALS = Path(__file__).parent / "manuals"

@mcp.resource("manuals://{+path}")
def read_manual(path: str) -> str:
    """Serve a manual from a fixed root, with real containment."""
    try:
        file = safe_join(MANUALS, path)
    except Exception as exc:  # PathEscapeError → ResourceError on the wire
        raise ResourceError(f"Refusing to serve {path!r}.") from exc
    if not file.is_file():
        raise ResourceNotFoundError(f"No manual at {path!r}.")
    return file.read_text(encoding="utf-8")


@mcp.resource(
    "import://{source}",
    security=ResourceSecurity(exempt_params={"source"}),
)
def import_report(source: str) -> str:
    """Import a report from an operator-supplied absolute path (privileged)."""
    # The default checks would reject '/abs/path' — exempt deliberately,
    # then authorize the caller yourself before trusting the value.
    return Path(source).read_text(encoding="utf-8")
```

The exemption is the documented form from the uri-templates doc (`security=ResourceSecurity(exempt_params={"source"})` skips the checks for that one parameter on that one resource; the rest of the server keeps the default policy), and the handler pairs it with handler-level authorization — the two-layer rule: **pre-filter for the common attacks, `safe_join` for the boundary**.

### 9.3 Publishing changes to both eras, and a shared bus for replicas

```python
# board_server.py
from typing import Annotated

from pydantic import Field

from mcp.server import MCPServer
from mcp.server.mcpserver import Context
from mcp.server.mcpserver.exceptions import ToolError

mcp = MCPServer("Sprint Board")

TASKS: dict[str, str] = {"T-1": "open", "T-2": "done"}


@mcp.tool()
async def complete_task(
    task_id: Annotated[str, Field(description="Task to close, e.g. T-1.")],
    ctx: Context,
) -> str:
    """Mark a task done and notify every watcher that the board changed."""
    if task_id not in TASKS:
        raise ToolError(f"No task {task_id!r} on the board.")
    TASKS[task_id] = "done"
    # The entire both-eras notification story, per run/legacy-clients.md:
    await ctx.notify_resource_updated("board://sprint")   # 2026 listen streams
    await ctx.session.send_resource_updated("board://sprint")  # legacy sessions
    return f"{task_id} done."


@mcp.resource("board://sprint")
def sprint_board() -> dict[str, str]:
    """The live sprint board (JSON text)."""
    return dict(TASKS)
```

And the client half, per the subscriptions doc — the stream opens, typed events arrive, each is a cue to refetch:

```python
# watch.py
import asyncio

from mcp import Client


async def main() -> None:
    async with Client("http://localhost:8000/mcp") as client:
        async with client.listen(resource_subscriptions=["board://sprint"]) as sub:
            async for event in sub:
                print("changed:", event.uri)  # a cue — refetch board://sprint
                break  # demo: one event is enough


asyncio.run(main())
```

For a multi-replica deployment, swap the in-memory bus (subscriptions doc, abridged to the two methods that matter):

```python
# bus.py — your implementation; the SDK keeps stamping/filtering/streams
from collections.abc import Callable

from mcp.server.mcpserver import MCPServer
from mcp.server.subscriptions import ServerEvent  # a Protocol: no base class


class RedisSubscriptionBus:
    def __init__(self, redis) -> None:
        self._redis = redis
        self._listeners: dict[object, Callable[[ServerEvent], None]] = {}

    async def publish(self, event: ServerEvent) -> None:
        await self._redis.publish("mcp-events", encode(event))  # every replica

    def subscribe(self, listener: Callable[[ServerEvent], None]) -> Callable[[], None]:
        token = object()
        self._listeners[token] = listener

        def unsubscribe() -> None:
            self._listeners.pop(token, None)

        return unsubscribe


# mcp = MCPServer("Sprint Board", subscriptions=RedisSubscriptionBus(redis))
```

## 10. Practical Engineering Scenarios

- **Config and runbook exposure for an IDE host.** Static URIs for `config://app` and `runbooks://index`, a `{+path}` template for the tree — the application attaches what it needs; no tool is involved, nothing changes.
- **Tenant-scoped data plane.** URIs like `tenants://{tenant}/metrics`: the template extracts `tenant`, and the handler (or a middleware) authorizes it. Remember the subscription leakage rule — a middleware must gate the *listen* filter too, or a caller learns *that* `tenants://other/things` changed, when, and never what (§4.6).
- **Chart delivery from a monitoring tool.** A tool renders a PNG (bytes from a library, not a file) and returns `Image(data=chart_bytes, format="png")` — or embeds it as an `EmbeddedResource` with the URI of a resource the client can re-read.
- **Multi-replica fleet state.** Any server whose resources mutate under other replicas' requests: shared bus or `subscriptions=False`. The failure mode without either is quiet — "the call succeeds, and the stream stays silent" (subscriptions).
- **The catalog that outgrew hand-listing.** Your Season 02 registry enumerated static resources in code; the SDK's `DirectoryResource` and `FileResource` classes (registered with `mcp.add_resource(...)`) do the same job declaratively — reach for them when the resource *is* the filesystem and the handler would otherwise be a one-line `read_text`.

## 11. Common Mistakes

1. **Forgetting `mime_type` on JSON resources.** A `dict` return is advertised `text/plain` — the SDK "never inspects what you return to guess it" (resources).
2. **A query-template parameter without a default.** `{?limit,sort}` binds leniently; a parameter with no Python default is an import-time `ValueError`, not a runtime convenience (uri-templates).
3. **`{name}` where you meant `{+name}`.** Plain expansion stops at the first `/`; hierarchical paths silently 404 (`-32602`).
4. **Publishing only for one era.** `notify_*` alone strands legacy sessions; `send_*` alone strands 2026 clients. "To tell everyone, call both" (run/legacy-clients).
5. **Trusting the pre-filter as the sandbox.** "These checks are a heuristic pre-filter; for filesystem access, `safe_join` remains the containment boundary" (uri-templates). Also: blocking a URI by string comparison doesn't block its percent-encoded form.
6. **Returning the template URI in contents.** The result's `uri` is the concrete URI the client asked for — hand-building contents with the template string confuses clients that correlate by URI.
7. **`Image(data=...)` without `format=`.** MP3 bytes announced as `audio/wav` "faithfully fail to decode" (media).
8. **Assuming the stream replays.** Events published while nobody was connected are not queued; clients re-listen and refetch — don't design consumers that assume delivery guarantees.

## 12. Security Implications

- **Template parameters are client input**, full stop. The default rejection of `..`/absolute/null bytes happens before your handler runs, but the real boundary for filesystem access is `safe_join`; for non-filesystem handlers, validate per value.
- **The listen filter is an authorization surface.** Watching a URI reveals its existence, change timing, and nothing else — "Narrow but real, so gate it before you publish per-user URIs from a multi-tenant server" (subscriptions). Refusals must be uniform and name no URI, so a refusal never confirms which URIs are protected.
- **Percent-encoding bypasses naive URI allowlists** — "list the ones you allow" (uri-templates).
- **`exempt_params` widens the hole it opens.** Exempt a parameter only when the value is never filesystem-bound, and pair the exemption with handler-level authorization (as 9.2's comment insists).
- **Binary content is base64 on the wire** — size it: a 4 MiB `max_request_body_size` applies to *requests*; large resource *responses* still consume client memory and model context if attached as `EmbeddedResource`. Prefer `ResourceLink` for big documents.

## 13. Performance Considerations

- **Lazy reads**: functions run only on `resources/read`, per URI — listing a thousand resources costs enumeration, not execution (resources).
- **No replay queue**: the subscription stream is cheap precisely because it carries no payloads; refetch cost lands on clients, by design.
- **Exact-match filtering** (`MCPServer`) is O(1) per subscribed URI per publish — but publish to a stream whose filter doesn't match still costs the bus hop on a shared bus; keep event volume proportional to real changes.
- **`InMemorySubscriptionBus` is per-process**; the Redis pattern adds one network hop per publish — measure before adopting for high-frequency events, and coalesce (`notify_resources_changed()` for a whole-family change instead of N per-resource events).
- **Base64 inflates bytes ~33%** — for frequently-read binary resources, consider an `HttpResource` (the SDK fetches) or `ResourceLink` pointers instead of inline blobs.
- **Percent-encoding matching is cheap but doubles the match space.** A registered URI matches both its raw and encoded forms (uri-templates); with many templates, registration order still matters for dispatch — put the most specific template first, exactly as you did in Season 02's registry.

## 14. Engineering Trade-offs

- **Resource vs tool for read-only data.** Same data, two doors: a resource lets the *application* attach it deterministically (no model round trip, no token spend); a tool makes the *model* decide. Season 02's GET/POST analogy decides it — attach-by-policy → resource.
- **`{+path}` vs `{/path*}`.** Both capture hierarchies: `+` gives one string (natural for file paths), `/path*` gives a list (natural for category navigation). Pick by what the handler does with the value.
- **Static vs templated.** Static URIs are listable and cacheable as concrete entries; templates scale but force clients to compose URIs (and completions, lesson 03-04, become the UX rescue).
- **Shared bus vs `subscriptions=False`** behind a load balancer: correctness for connected watchers vs simplicity and no silently-missed promises. The docs frame it as a fork with no middle option; an open stream "is a request that never finishes, so this also matters on a host that bills by request duration" (subscriptions).
- **`ResourceError` vs `ResourceNotFoundError`.** The difference is just the error code the client sees (`-32603` vs `-32602` + URI in `data`) — but a missing URI is information a client can act on (fix the link, refetch the list); an internal failure is not. Match the semantics, not the convenience.
- **Inline document vs pointer.** `EmbeddedResource` in a tool result puts bytes in the conversation now (model sees it, tokens spent); `ResourceLink` sends a pointer the client reads later (no tokens until needed, but the client must cooperate). For large or optional attachments, the pointer wins; for the one document the model must reason about this turn, embed it.

## 15. Official References

Verified 2026-12-21. Convention: the documentation site (`py.sdk.modelcontextprotocol.io`) is built from the `modelcontextprotocol/python-sdk` repository's `docs/` tree; each page below was checked against the local copy of that tree (file names in parentheses), downloaded from the repo's `main` branch on the verification date. Where the site and repo could disagree, the repo is the source of truth.

- Resources: https://py.sdk.modelcontextprotocol.io/servers/resources/ (`py/docs_servers_resources.md`)
- URI templates and path safety: https://py.sdk.modelcontextprotocol.io/servers/uri-templates/ (`py/docs_servers_uri-templates.md`)
- Images, audio & icons (media): https://py.sdk.modelcontextprotocol.io/servers/media/ (`py/docs_servers_media.md`)
- Subscriptions: https://py.sdk.modelcontextprotocol.io/handlers/subscriptions/ (`py/docs_handlers_subscriptions.md`)
- Handling errors: https://py.sdk.modelcontextprotocol.io/servers/handling-errors/ (`py/docs_servers_handling-errors.md`)
- The Context: https://py.sdk.modelcontextprotocol.io/handlers/context/ (`py/docs_handlers_context.md`)
- Serving legacy clients: https://py.sdk.modelcontextprotocol.io/run/legacy-clients/ (`py/docs_run_legacy-clients.md`)
- RFC 6570 (URI templates): https://datatracker.ietf.org/doc/html/rfc6570
- Repository: https://github.com/modelcontextprotocol/python-sdk

## 16. Practical Exercises

Work `exercises/exercise-03-03.md` — template-operator drills against a real directory tree, a path-traversal attack lab, a dual-era notification integration test, and a design exercise for a multi-tenant subscription gateway. The attack lab is the one to take slowly: every bypass you find there is a bypass you will be asked about in a security review of any file-serving MCP server you ship.

## 17. Knowledge Review

1. **Q: What is the difference between `resources/list` and `resources/templates/list`, and what moves a registration from one to the other?**
   **A:** Static resources (fixed URIs) list in `resources/list`; a `{placeholder}` in the URI makes it a template, listed in `resources/templates/list` with a `uriTemplate`. One function then serves every concrete URI that matches.
2. **Q: Which template operator captures `docs/intro.md` intact, and what does `{name}` do with it?**
   **A:** `{+path}` keeps the slashes (`"docs/intro.md"`). A plain `{name}` stops at the first `/`, so `docs/intro.md` does not match a `books://{isbn}`-style template.
3. **Q: What does the SDK check before your resource handler runs, and what is still your job for filesystem access?**
   **A:** The default policy rejects `..` traversal, absolute paths (including Windows drive-relative and single-letter-colon values), and null bytes — on the decoded value, so encoding tricks don't help. For filesystem access, `safe_join` is the containment boundary: it catches symlink escapes and resolves against a fixed root, raising `PathEscapeError` → `ResourceError`.
4. **Q: A 2026 client and a legacy client both watch `board://sprint`. One publish call reaches one of them. Which, and what is the fix?**
   **A:** `ctx.notify_resource_updated(uri)` reaches `subscriptions/listen` streams (the 2026 client) only; `ctx.session.send_resource_updated(uri)` reaches legacy sessions only. Call both — two lines, no version check.
5. **Q: What does a `notifications/resources/updated` frame carry, and what must the client do?**
   **A:** The URI and the subscription id (the listen request's JSON-RPC id, in `_meta`) — never the content. The client refetches the resource. Events are cues, not payloads, and the stream is not a replay log.

## 18. Chapter Examination

The graded assessment is `assessments/season-03/quizzes/quiz-03-03.md`: template matching and operators, content marshalling, path-safety semantics, and the dual-era subscription contract.

Chapter 03-04 covers the user-controlled primitive — prompts — plus the completions capability that makes prompt and template arguments usable forms. Between the two sits the last row of the primitive table: the design discipline of putting each behavior behind the door the spec gives it — model-invoked, application-attached, or user-picked.
