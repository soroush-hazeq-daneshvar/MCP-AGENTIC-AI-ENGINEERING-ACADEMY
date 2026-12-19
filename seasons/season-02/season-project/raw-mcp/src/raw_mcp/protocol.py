"""Core wire-protocol models for MCP 2026-07-28, implemented with zero SDKs.

This module defines every JSON-RPC envelope and MCP-shaped object we put on
the wire, as pydantic v2 models. Each model docstring cites the spec page it
was verified against (specification revision ``2026-07-28``, the canonical
TypeScript schema downloaded from the official repository).

The big picture (``basic/index.mdx`` § Messages, revision 2026-07-28)::

    JSONRPCRequest      {"jsonrpc":"2.0","id":1,"method":"...","params":{...}}
    JSONRPCNotification {"jsonrpc":"2.0","method":"...","params":{...}}     # no id
    JSONRPCResponse     {"jsonrpc":"2.0","id":1,"result":{...}} or {...,"error":{...}}

MCP adds one pervasive convention: request parameters carry a ``_meta``
object whose ``io.modelcontextprotocol/*`` keys replace what the 2025-11-25
``initialize`` handshake used to establish once per connection
(``basic/index.mdx`` § General fields / Per-request protocol fields)::

    params._meta["io.modelcontextprotocol/protocolVersion"]     REQUIRED
    params._meta["io.modelcontextprotocol/clientCapabilities"]  REQUIRED
    params._meta["io.modelcontextprotocol/clientInfo"]          optional
    params._meta["progressToken"]                                optional
    params._meta["io.modelcontextprotocol/logLevel"]             optional

Every result object MUST carry ``resultType: "complete" | "input_required"``
(``basic/index.mdx`` § ResultType). The special ``input_required`` value is
the MRTR (Multi Round-Trip Requests, SEP-2322) interim result — see
:class:`InputRequiredResult`. A result from an older server with the field
absent MUST be treated as ``"complete"`` (same page).

Design note — why pydantic models instead of raw dicts: the Season 01
"validate at the boundary" lesson applies here too. A message that fails
:func:`parse_jsonrpc_message` never reaches dispatch; a result that fails
:class:`JSONRPCResultResponse` validation never leaves the server.
"""

from __future__ import annotations

import json
from typing import Any, Literal, TypeAlias, Union

from pydantic import BaseModel, ConfigDict, Field, TypeAdapter

JSONRPC_VERSION: Literal["2.0"] = "2.0"
LATEST_PROTOCOL_VERSION = "2026-07-28"
"""The current stable protocol revision (schema.ts: LATEST_PROTOCOL_VERSION)."""

LEGACY_PROTOCOL_VERSION = "2025-11-25"
"""The last initialize-handshake revision, supported here for interop."""

# ---------------------------------------------------------------------------
# Error codes (basic/index.mdx § Error Codes, revision 2026-07-28)
#
# JSON-RPC 2.0 reserves -32000..-32099 for implementation-defined server
# errors. MCP partitions it: -32000..-32019 stays implementation-defined,
# -32020..-32099 is reserved for spec-defined codes. Servers MUST NOT emit
# a spec-range code the specification has not defined.
# ---------------------------------------------------------------------------

PARSE_ERROR = -32700
INVALID_REQUEST = -32600
METHOD_NOT_FOUND = -32601
INVALID_PARAMS = -32602
INTERNAL_ERROR = -32603
"""Standard JSON-RPC 2.0 error codes."""

HEADER_MISMATCH = -32020
MISSING_REQUIRED_CLIENT_CAPABILITY = -32021
UNSUPPORTED_PROTOCOL_VERSION = -32022
"""MCP-defined codes in the spec-reserved -32020..-32099 range.

``-32022`` (UnsupportedProtocolVersion) carries ``data.supported`` (the
versions the server supports) and ``data.requested`` (the version the client
asked for); see ``basic/versioning.mdx`` § Protocol Version Negotiation.
"""

# ---------------------------------------------------------------------------
# _meta keys (basic/index.mdx § General fields, revision 2026-07-28)
# ---------------------------------------------------------------------------

META_PROGRESS_TOKEN = "progressToken"
META_PROTOCOL_VERSION = "io.modelcontextprotocol/protocolVersion"
META_CLIENT_INFO = "io.modelcontextprotocol/clientInfo"
META_CLIENT_CAPABILITIES = "io.modelcontextprotocol/clientCapabilities"
META_LOG_LEVEL = "io.modelcontextprotocol/logLevel"
META_SERVER_INFO = "io.modelcontextprotocol/serverInfo"
META_SUBSCRIPTION_ID = "io.modelcontextprotocol/subscriptionId"

LOG_LEVELS: tuple[str, ...] = (
    "debug", "info", "notice", "warning", "error",
    "critical", "alert", "emergency",
)
"""RFC 5424 syslog severities (server/utilities/logging.mdx; the feature is
deprecated as of 2026-07-28 but per-request logLevel in ``_meta`` still uses
these values, and we teach it because the season targets interop)."""

LoggingLevel: TypeAlias = Literal[
    "debug", "info", "notice", "warning", "error",
    "critical", "alert", "emergency",
]

ResultType: TypeAlias = Literal["complete", "input_required"]
"""schema.ts: ResultType — "complete" | "input_required" (open to extensions)."""

ProgressToken: TypeAlias = Union[str, int]
RequestId: TypeAlias = Union[str, int]
Role: TypeAlias = Literal["user", "assistant"]

TASKS_EXTENSION = "io.modelcontextprotocol/tasks"
"""The tasks extension id (tasks-2025-11-25.mdx; became an extension in 2026-07-28)."""

TaskStatus: TypeAlias = Literal[
    "working", "input_required", "completed", "failed", "cancelled"
]
"""Task statuses (tasks-2025-11-25.mdx § Task Status Lifecycle)."""


# ---------------------------------------------------------------------------
# Errors as exceptions
# ---------------------------------------------------------------------------


class MCPError(Exception):
    """A JSON-RPC error the dispatcher knows how to serialize.

    Carries the standard ``code``/``message``/``data`` members; ``data``
    shapes the spec defines (e.g. -32022's ``supported``/``requested``) are
    built by the helper constructors below so the wire shape is made in
    exactly one place.
    """

    def __init__(self, code: int, message: str, data: Any = None) -> None:
        super().__init__(message)
        self.code = code
        self.message = message
        self.data = data

    def to_dict(self) -> dict[str, Any]:
        error: dict[str, Any] = {"code": self.code, "message": self.message}
        if self.data is not None:
            error["data"] = self.data
        return error

    def to_response(self, request_id: RequestId | None) -> dict[str, Any]:
        return {
            "jsonrpc": JSONRPC_VERSION,
            "id": request_id,
            "error": self.to_dict(),
        }


def unsupported_protocol_version(requested: str, supported: list[str]) -> MCPError:
    """The -32022 error (basic/versioning.mdx, revision 2026-07-28).

    Wire shape::

        {"code": -32022, "message": "...",
         "data": {"supported": ["2026-07-28", ...], "requested": "1900-01-01"}}
    """
    return MCPError(
        UNSUPPORTED_PROTOCOL_VERSION,
        f"Unsupported protocol version: {requested}",
        {"supported": list(supported), "requested": requested},
    )


def missing_client_capability(required: dict[str, Any]) -> MCPError:
    """The -32021 error (schema.ts: MissingRequiredClientCapabilityError).

    Wire shape::

        {"code": -32021, "message": "...",
         "data": {"requiredCapabilities": {...}}}
    """
    return MCPError(
        MISSING_REQUIRED_CLIENT_CAPABILITY,
        "Request requires a client capability that was not declared",
        {"requiredCapabilities": required},
    )


def invalid_params(message: str, data: Any = None) -> MCPError:
    return MCPError(INVALID_PARAMS, message, data)


def method_not_found(method: str) -> MCPError:
    return MCPError(METHOD_NOT_FOUND, f"Unknown method: {method}")


def internal_error(message: str) -> MCPError:
    return MCPError(INTERNAL_ERROR, message)


# ---------------------------------------------------------------------------
# Shared objects (schema.ts, revision 2026-07-28)
# ---------------------------------------------------------------------------


class Implementation(BaseModel):
    """schema.ts: Implementation — name, title, version, optional extras."""

    model_config = ConfigDict(extra="allow")
    name: str
    title: str | None = None
    version: str


class ClientCapabilities(BaseModel):
    """schema.ts: ClientCapabilities.

    ``roots``/``sampling`` are deprecated as of 2026-07-28 (SEP-2577);
    ``elicitation`` remains the capability a server needs before it may put
    an ``elicitation/create`` request into ``inputRequests`` (MRTR server
    requirement); ``extensions`` is the map negotiated per basic/versioning.mdx.
    """

    model_config = ConfigDict(extra="allow")
    experimental: dict[str, Any] | None = None
    roots: dict[str, Any] | None = None
    sampling: dict[str, Any] | None = None
    elicitation: dict[str, Any] | None = None
    extensions: dict[str, Any] | None = None


class ServerCapabilities(BaseModel):
    """schema.ts: ServerCapabilities — declared in ``server/discover`` results."""

    model_config = ConfigDict(extra="allow")
    experimental: dict[str, Any] | None = None
    logging: dict[str, Any] | None = None
    completions: dict[str, Any] | None = None
    prompts: dict[str, Any] | None = None
    resources: dict[str, Any] | None = None
    tools: dict[str, Any] | None = None
    extensions: dict[str, Any] | None = None


class Annotations(BaseModel):
    """schema.ts: Annotations — audience, priority [0,1], lastModified."""

    model_config = ConfigDict(extra="allow")
    audience: list[Role] | None = None
    priority: float | None = Field(default=None, ge=0.0, le=1.0)
    lastModified: str | None = None


# ---------------------------------------------------------------------------
# Content blocks (schema.ts § Content, revision 2026-07-28)
# ---------------------------------------------------------------------------


class TextContent(BaseModel):
    """schema.ts: TextContent — the content block we produce most."""

    model_config = ConfigDict(extra="allow")
    type: Literal["text"] = "text"
    text: str
    annotations: Annotations | None = None
    _meta: dict[str, Any] | None = None


class ImageContent(BaseModel):
    """schema.ts: ImageContent — base64 data + mimeType (not used by our tools)."""

    model_config = ConfigDict(extra="allow")
    type: Literal["image"] = "image"
    data: str
    mimeType: str
    annotations: Annotations | None = None


class AudioContent(BaseModel):
    """schema.ts: AudioContent — base64 data + mimeType (not used by our tools)."""

    model_config = ConfigDict(extra="allow")
    type: Literal["audio"] = "audio"
    data: str
    mimeType: str
    annotations: Annotations | None = None


class TextResourceContents(BaseModel):
    """schema.ts: TextResourceContents — uri, mimeType, text."""

    model_config = ConfigDict(extra="allow")
    uri: str
    mimeType: str | None = None
    text: str


class BlobResourceContents(BaseModel):
    """schema.ts: BlobResourceContents — uri, mimeType, base64 blob."""

    model_config = ConfigDict(extra="allow")
    uri: str
    mimeType: str | None = None
    blob: str


class ResourceLink(BaseModel):
    """schema.ts: ResourceLink — a Resource with type "resource_link"."""

    model_config = ConfigDict(extra="allow")
    type: Literal["resource_link"] = "resource_link"
    uri: str
    name: str
    title: str | None = None
    description: str | None = None
    mimeType: str | None = None
    annotations: Annotations | None = None


class EmbeddedResource(BaseModel):
    """schema.ts: EmbeddedResource — type "resource" wrapping ResourceContents."""

    model_config = ConfigDict(extra="allow")
    type: Literal["resource"] = "resource"
    resource: TextResourceContents | BlobResourceContents
    annotations: Annotations | None = None


ContentBlock = TextContent | ImageContent | AudioContent | ResourceLink | EmbeddedResource
_content_block_adapter: TypeAdapter[ContentBlock] = TypeAdapter(ContentBlock)


def parse_content_block(data: dict[str, Any]) -> ContentBlock:
    """Parse one content block, discriminated by its ``type`` member."""
    return _content_block_adapter.validate_python(data)


# ---------------------------------------------------------------------------
# Tool / Prompt / Resource shapes (schema.ts, revision 2026-07-28)
# ---------------------------------------------------------------------------


class ToolAnnotations(BaseModel):
    """schema.ts: ToolAnnotations — all fields are HINTS, not guarantees."""

    model_config = ConfigDict(extra="allow")
    title: str | None = None
    readOnlyHint: bool | None = None
    destructiveHint: bool | None = None
    idempotentHint: bool | None = None
    openWorldHint: bool | None = None


class Tool(BaseModel):
    """schema.ts: Tool — name, inputSchema (JSON Schema 2020-12), annotations."""

    model_config = ConfigDict(extra="allow")
    name: str
    title: str | None = None
    description: str | None = None
    inputSchema: dict[str, Any] = Field(..., description="JSON Schema 2020-12, type: object")
    outputSchema: dict[str, Any] | None = None
    annotations: ToolAnnotations | None = None
    _meta: dict[str, Any] | None = None


class PromptArgument(BaseModel):
    """schema.ts: PromptArgument — name, description, required."""

    model_config = ConfigDict(extra="allow")
    name: str
    title: str | None = None
    description: str | None = None
    required: bool | None = None


class Prompt(BaseModel):
    """schema.ts: Prompt — name, description, arguments."""

    model_config = ConfigDict(extra="allow")
    name: str
    title: str | None = None
    description: str | None = None
    arguments: list[PromptArgument] | None = None


class PromptMessage(BaseModel):
    """schema.ts: PromptMessage — role + one content block."""

    model_config = ConfigDict(extra="allow")
    role: Role
    content: TextContent | ImageContent | AudioContent | ResourceLink | EmbeddedResource


class Resource(BaseModel):
    """schema.ts: Resource — uri, name, title, mimeType, annotations, size."""

    model_config = ConfigDict(extra="allow")
    uri: str
    name: str
    title: str | None = None
    description: str | None = None
    mimeType: str | None = None
    annotations: Annotations | None = None
    size: int | None = None


class ResourceTemplate(BaseModel):
    """schema.ts: ResourceTemplate — uriTemplate per RFC 6570."""

    model_config = ConfigDict(extra="allow")
    uriTemplate: str
    name: str
    title: str | None = None
    description: str | None = None
    mimeType: str | None = None
    annotations: Annotations | None = None


# ---------------------------------------------------------------------------
# MRTR: InputRequiredResult and friends (basic/patterns/mrtr.mdx,
# revision 2026-07-28; schema.ts lines ~536-610)
# ---------------------------------------------------------------------------


class ElicitRequestFormParams(BaseModel):
    """schema.ts: ElicitRequestFormParams — mode "form", message, requestedSchema.

    ``requestedSchema`` is a restricted JSON Schema subset: top-level
    properties only, no nesting (schema.ts § PrimitiveSchemaDefinition).
    """

    model_config = ConfigDict(extra="allow")
    mode: Literal["form"] = "form"
    message: str
    requestedSchema: dict[str, Any]


class InputRequest(BaseModel):
    """schema.ts: InputRequests map values — a server-initiated request object.

    Values MUST be one of ElicitRequest, CreateMessageRequest, or
    ListRootsRequest (basic/patterns/mrtr.mdx § Server Requirements). We
    model the envelope (method + params) generically; :class:`ElicitRequestFormParams`
    is the fully-typed elicitation form shape our server emits.
    """

    model_config = ConfigDict(extra="allow")
    method: Literal["elicitation/create", "sampling/createMessage", "roots/list"]
    params: dict[str, Any]


class ElicitResult(BaseModel):
    """schema.ts: ElicitResult — action accept/decline/cancel + form content."""

    model_config = ConfigDict(extra="allow")
    action: Literal["accept", "decline", "cancel"]
    content: dict[str, Any] | None = None


class InputRequiredResult(BaseModel):
    """schema.ts: InputRequiredResult — the MRTR interim result.

    Wire shape (resultType is "input_required")::

        {"resultType": "input_required",
         "inputRequests": {"id": {"method": "elicitation/create", "params": {...}}},
         "requestState": "<opaque blob>"}

    At least one of ``inputRequests`` / ``requestState`` MUST be present
    (schema.ts doc comment). The client retries the ORIGINAL request with
    ``inputResponses`` (+ the exact ``requestState`` echoed back) and a NEW
    JSON-RPC id, because the retry is an independent request.
    """

    model_config = ConfigDict(extra="allow")
    resultType: Literal["input_required"] = "input_required"
    _meta: dict[str, Any] | None = None
    inputRequests: dict[str, InputRequest] | None = None
    requestState: str | None = None


class InputResponses(BaseModel):
    """schema.ts: InputResponses — keys mirror inputRequests; values are results."""

    model_config = ConfigDict(extra="allow")
    responses: dict[str, Any] = Field(default_factory=dict)


# ---------------------------------------------------------------------------
# Results (schema.ts, revision 2026-07-28)
#
# Every result carries resultType (required in 2026-07-28). Results from
# list/read operations also carry ttlMs + cacheScope (CacheableResult,
# schema.ts lines ~1082-1111). We model the cache fields with defaults so
# legacy-mode results can simply omit them.
# ---------------------------------------------------------------------------


class Result(BaseModel):
    """schema.ts: Result — resultType required; _meta carries serverInfo."""

    model_config = ConfigDict(extra="allow")
    resultType: ResultType = "complete"
    _meta: dict[str, Any] | None = None


class CacheableResult(Result):
    """schema.ts: CacheableResult — ttlMs (ms, >=0) + cacheScope public/private."""

    ttlMs: int = Field(default=0, ge=0)
    cacheScope: Literal["public", "private"] = "public"


class DiscoverResult(CacheableResult):
    """schema.ts: DiscoverResult — supportedVersions, capabilities, instructions.

    Returned by ``server/discover`` (server/discover.mdx, revision
    2026-07-28). ``_meta['io.modelcontextprotocol/serverInfo']`` SHOULD be
    included by the server.
    """

    supportedVersions: list[str]
    capabilities: ServerCapabilities
    instructions: str | None = None


class ListToolsResult(CacheableResult):
    """schema.ts: ListToolsResult — tools + optional nextCursor."""

    tools: list[Tool]
    nextCursor: str | None = None


class CallToolResult(Result):
    """schema.ts: CallToolResult — content, structuredContent, isError.

    Tool execution errors go here with ``isError: true`` (server/tools.mdx §
    Error Handling) — NOT as protocol errors — so the model can see and
    self-correct. Unknown tool / malformed request are protocol errors
    (-32602) instead.
    """

    content: list[ContentBlock] = Field(default_factory=list)
    structuredContent: Any = None
    isError: bool | None = None


class ReadResourceResult(CacheableResult):
    """schema.ts: ReadResourceResult — contents (Text | Blob)."""

    contents: list[TextResourceContents | BlobResourceContents] = Field(default_factory=list)


class ListResourcesResult(CacheableResult):
    """schema.ts: ListResourcesResult — resources + nextCursor."""

    resources: list[Resource]
    nextCursor: str | None = None


class ListResourceTemplatesResult(CacheableResult):
    """schema.ts: ListResourceTemplatesResult — resourceTemplates + nextCursor."""

    resourceTemplates: list[ResourceTemplate]
    nextCursor: str | None = None


class ListPromptsResult(CacheableResult):
    """schema.ts: ListPromptsResult — prompts + nextCursor."""

    prompts: list[Prompt]
    nextCursor: str | None = None


class GetPromptResult(Result):
    """schema.ts: GetPromptResult — description + messages."""

    description: str | None = None
    messages: list[PromptMessage] = Field(default_factory=list)


class TaskHandle(Result):
    """The task object (tasks-2025-11-25.mdx § Task).

    In the 2026-07-28 tasks extension, ``tools/call`` returns this handle
    unsolicited; the client polls with ``tasks/get`` and provides input via
    ``tasks/update`` (changelog.mdx item 6). Field meanings:
    ``taskId`` (receiver-generated, unique), ``status``, ``statusMessage``,
    ``createdAt``/``lastUpdatedAt`` (ISO 8601, REQUIRED), ``ttl`` (ms or
    null = unlimited), ``pollInterval`` (ms, suggested).
    """

    taskId: str
    status: TaskStatus
    statusMessage: str | None = None
    createdAt: str
    lastUpdatedAt: str
    ttl: int | None = None
    pollInterval: int | None = None


# ---------------------------------------------------------------------------
# Notification params (schema.ts, revision 2026-07-28)
# ---------------------------------------------------------------------------


class ProgressNotificationParams(BaseModel):
    """schema.ts: ProgressNotificationParams — progressToken, progress, total?, message?."""

    model_config = ConfigDict(extra="allow")
    progressToken: ProgressToken
    progress: float
    total: float | None = None
    message: str | None = None


class CancelledNotificationParams(BaseModel):
    """schema.ts: CancelledNotificationParams — requestId + optional reason.

    On stdio the client MUST send ``notifications/cancelled`` to cancel
    (basic/transports/stdio.mdx § Cancellation); on HTTP closing the SSE
    response stream is the signal instead.
    """

    model_config = ConfigDict(extra="allow")
    requestId: RequestId
    reason: str | None = None


class LoggingMessageNotificationParams(BaseModel):
    """schema.ts: LoggingMessageNotificationParams — level, logger?, data."""

    model_config = ConfigDict(extra="allow")
    level: LoggingLevel
    logger: str | None = None
    data: Any = None


class ResourceUpdatedNotificationParams(BaseModel):
    """schema.ts: ResourceUpdatedNotificationParams — uri; subscriptionId rides in _meta."""

    model_config = ConfigDict(extra="allow")
    uri: str


class SubscriptionFilter(BaseModel):
    """schema.ts: SubscriptionFilter — the opt-in set for subscriptions/listen.

    Each notification type is opt-in; the server MUST NOT send types the
    client did not request (basic/patterns/subscriptions.mdx § Opening a Stream).
    """

    model_config = ConfigDict(extra="allow")
    toolsListChanged: bool | None = None
    promptsListChanged: bool | None = None
    resourcesListChanged: bool | None = None
    resourceSubscriptions: list[str] | None = None


class SubscriptionsAcknowledgedParams(BaseModel):
    """schema.ts: SubscriptionsAcknowledgedParams — the honored subset."""

    model_config = ConfigDict(extra="allow")
    notifications: SubscriptionFilter


class TaskStatusNotificationParams(BaseModel):
    """tasks-2025-11-25.mdx § Task Status Notification — full task state, optional."""

    model_config = ConfigDict(extra="allow")
    taskId: str
    status: TaskStatus
    statusMessage: str | None = None
    createdAt: str
    lastUpdatedAt: str
    ttl: int | None = None
    pollInterval: int | None = None


# ---------------------------------------------------------------------------
# JSON-RPC envelopes (basic/index.mdx § Messages; JSON-RPC 2.0)
# ---------------------------------------------------------------------------


class JSONRPCRequest(BaseModel):
    """A request: has an id (string|int, NEVER null), method, optional params.

    params._meta MUST exist and carry the required per-request fields on the
    modern path (validated by :func:`validate_request_meta`). Legacy
    ``initialize`` requests are the exception: their metadata is in the
    params body, not ``_meta`` (basic/versioning.mdx § Backward Compatibility).
    """

    model_config = ConfigDict(extra="allow")
    jsonrpc: Literal["2.0"]
    id: RequestId
    method: str
    params: dict[str, Any] | None = None


class JSONRPCNotification(BaseModel):
    """A notification: NO id field at all (its presence makes it a request)."""

    model_config = ConfigDict(extra="allow")
    jsonrpc: Literal["2.0"]
    method: str
    params: dict[str, Any] | None = None


class JSONRPCResultResponse(BaseModel):
    """A successful response: same id as the request, result object with resultType."""

    model_config = ConfigDict(extra="allow")
    jsonrpc: Literal["2.0"]
    id: RequestId
    result: dict[str, Any]


class JSONRPCErrorResponse(BaseModel):
    """An error response: id may be null/absent only when the request id was unreadable."""

    model_config = ConfigDict(extra="allow")
    jsonrpc: Literal["2.0"]
    id: RequestId | None = None
    error: dict[str, Any]


def make_request(request_id: RequestId, method: str, params: dict[str, Any]) -> dict[str, Any]:
    """Serialize a JSON-RPC request dict (compact; wire-ready)."""
    return {"jsonrpc": JSONRPC_VERSION, "id": request_id, "method": method, "params": params}


def make_notification(method: str, params: dict[str, Any] | None = None) -> dict[str, Any]:
    msg: dict[str, Any] = {"jsonrpc": JSONRPC_VERSION, "method": method}
    if params is not None:
        msg["params"] = params
    return msg


def make_result_response(request_id: RequestId, result: dict[str, Any]) -> dict[str, Any]:
    return {"jsonrpc": JSONRPC_VERSION, "id": request_id, "result": result}


def make_error_response(request_id: RequestId | None, error: MCPError) -> dict[str, Any]:
    return error.to_response(request_id)


def parse_jsonrpc_message(data: Any) -> JSONRPCRequest | JSONRPCNotification | JSONRPCResultResponse | JSONRPCErrorResponse:
    """Parse + classify one wire message, raising MCPError on malformed input.

    Classification rules (basic/index.mdx § Messages):
      * has "id" + "method"        → request
      * no "id", has "method"      → notification
      * has "id" + "result"        → result response
      * has "error"                → error response
    """
    if not isinstance(data, dict):
        raise MCPError(INVALID_REQUEST, "Message must be a JSON object")
    if data.get("jsonrpc") != JSONRPC_VERSION:
        raise MCPError(INVALID_REQUEST, "jsonrpc must be exactly '2.0'")
    if "method" in data:
        if "id" in data:
            if data["id"] is None:
                raise MCPError(INVALID_REQUEST, "Request id MUST NOT be null")
            return JSONRPCRequest.model_validate(data)
        return JSONRPCNotification.model_validate(data)
    if "result" in data:
        if "id" not in data or data["id"] is None:
            raise MCPError(INVALID_REQUEST, "Result response must carry the request id")
        return JSONRPCResultResponse.model_validate(data)
    if "error" in data:
        return JSONRPCErrorResponse.model_validate(data)
    raise MCPError(INVALID_REQUEST, "Message is neither request, notification, nor response")


def parse_jsonrpc_text(text: str) -> JSONRPCRequest | JSONRPCNotification | JSONRPCResultResponse | JSONRPCErrorResponse:
    """Parse one line/one HTTP body of JSON text into a classified message."""
    try:
        data = json.loads(text)
    except json.JSONDecodeError as exc:
        raise MCPError(PARSE_ERROR, f"Invalid JSON: {exc}") from exc
    return parse_jsonrpc_message(data)


# ---------------------------------------------------------------------------
# _meta request validation (basic/index.mdx § Per-request protocol fields)
# ---------------------------------------------------------------------------


class RequestMeta(BaseModel):
    """The validated view of a request's ``params._meta``.

    ``protocolVersion`` and ``clientCapabilities`` are required on the modern
    path; a request missing either is malformed and the server MUST reject
    it with -32602 (basic/index.mdx: "A request missing any required field
    is malformed; the server MUST reject it with JSON-RPC error code -32602").
    """

    protocol_version: str
    client_info: Implementation | None = None
    client_capabilities: ClientCapabilities
    log_level: LoggingLevel | None = None
    progress_token: ProgressToken | None = None

    @classmethod
    def from_params(cls, params: dict[str, Any] | None) -> RequestMeta:
        return cls.from_meta((params or {}).get("_meta"))

    @classmethod
    def from_meta(cls, meta: dict[str, Any] | None) -> RequestMeta:
        if not isinstance(meta, dict):
            raise invalid_params("Request params._meta is required on the modern path")
        version = meta.get(META_PROTOCOL_VERSION)
        if not isinstance(version, str) or not version:
            raise invalid_params(
                f"params._meta.{META_PROTOCOL_VERSION} is required"
            )
        caps = meta.get(META_CLIENT_CAPABILITIES)
        if not isinstance(caps, dict):
            raise invalid_params(
                f"params._meta.{META_CLIENT_CAPABILITIES} is required and must be an object"
            )
        client_info = meta.get(META_CLIENT_INFO)
        if client_info is not None and not isinstance(client_info, dict):
            raise invalid_params(f"params._meta.{META_CLIENT_INFO} must be an Implementation object")
        log_level = meta.get(META_LOG_LEVEL)
        if log_level is not None and log_level not in LOG_LEVELS:
            raise invalid_params(
                f"params._meta.{META_LOG_LEVEL} must be one of {LOG_LEVELS}"
            )
        progress_token = meta.get(META_PROGRESS_TOKEN)
        if progress_token is not None and (
            isinstance(progress_token, bool) or not isinstance(progress_token, (str, int))
        ):
            raise invalid_params(f"params._meta.{META_PROGRESS_TOKEN} must be a string or integer")
        return cls(
            protocol_version=version,
            client_info=Implementation.model_validate(client_info) if client_info else None,
            client_capabilities=ClientCapabilities.model_validate(caps),
            log_level=log_level,
            progress_token=progress_token,
        )


def server_info_meta(name: str, version: str, **extra: Any) -> dict[str, Any]:
    """Build result ``_meta`` with the SHOULD-included serverInfo member."""
    info: dict[str, Any] = {"name": name, "version": version}
    info.update(extra)
    return {META_SERVER_INFO: info}


def dumps(message: dict[str, Any]) -> str:
    """Serialize one message to compact JSON (stdio: no embedded newlines)."""
    return json.dumps(message, separators=(",", ":"), ensure_ascii=False)
