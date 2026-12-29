"""The Raw MCP server: dispatch, dual-era negotiation, tools, resources, prompts.

This is the heart of Season 02. One class, :class:`RawMCPServer`, implements
an MCP server against revision ``2026-07-28`` with legacy ``initialize``
interop, with **zero** SDK imports — every wire shape below was verified
against the local spec corpus (schema.ts revision 2026-07-28).

The dual-era contract (basic/versioning.mdx § Backward Compatibility,
revision 2026-07-28):

* **Modern era** — any request whose ``params._meta`` carries
  ``io.modelcontextprotocol/protocolVersion`` + ``clientCapabilities`` is
  served statelessly: per-request version check (``-32022`` on mismatch),
  per-request capability check (``-32021``), ``resultType`` on every result.
* **Legacy era** — an ``initialize`` request selects legacy semantics scoped
  to the connection (stdio) or session (HTTP): no ``_meta`` required, and
  results omit ``resultType``/``ttlMs``/``cacheScope`` (2025-11-25 shapes).
  Clients MUST treat an absent ``resultType`` as ``"complete"``.

Methods implemented (all verified against the corpus):

* ``server/discover``      — supportedVersions + capabilities + extensions.
* ``tools/list`` / ``tools/call`` — 6 tools, pydantic-validated args,
  ``readOnlyHint`` annotations, ``isError`` semantics, ``structuredContent``.
* ``resources/list`` / ``resources/read`` / ``resources/templates/list`` —
  two static resources + one RFC 6570 template.
* ``subscriptions/listen`` — resource update subscriptions (acknowledged
  first, ``io.modelcontextprotocol/subscriptionId`` on every notification).
* ``prompts/list`` / ``prompts/get`` — one incident-report prompt.
* ``tasks/get`` / ``tasks/update`` — the ``io.modelcontextprotocol/tasks``
  extension (SEP-2663): a tool returns a task handle; clients poll and
  supply input.
* ``initialize`` + ``notifications/initialized`` — the legacy handshake.

Notifications handled: ``notifications/cancelled`` (stdio cancellation),
``notifications/initialized`` (legacy). Notifications emitted:
``notifications/progress``, ``notifications/message`` (only when the request
opted in via ``_meta`` logLevel), ``notifications/subscriptions/acknowledged``,
``notifications/resources/updated``.
"""

from __future__ import annotations

import asyncio
import base64
import hashlib
import hmac
import json
import re
import secrets
import sqlite3
import sys
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Awaitable, Callable

from pydantic import ValidationError

from raw_mcp.protocol import (
    INTERNAL_ERROR,
    INVALID_PARAMS,
    LOG_LEVELS,
    LATEST_PROTOCOL_VERSION,
    LEGACY_PROTOCOL_VERSION,
    META_SERVER_INFO,
    META_SUBSCRIPTION_ID,
    MCPError,
    TASKS_EXTENSION,
    Annotations,
    CallToolResult,
    CancelledNotificationParams,
    DiscoverResult,
    ElicitRequestFormParams,
    GetPromptResult,
    InputRequest,
    InputRequiredResult,
    JSONRPCNotification,
    JSONRPCRequest,
    ListPromptsResult,
    ListResourceTemplatesResult,
    ListResourcesResult,
    ListToolsResult,
    LoggingLevel,
    ProgressNotificationParams,
    Prompt,
    PromptArgument,
    PromptMessage,
    ReadResourceResult,
    RequestId,
    RequestMeta,
    Resource,
    ResourceTemplate,
    ResourceUpdatedNotificationParams,
    ServerCapabilities,
    SubscriptionsAcknowledgedParams,
    SubscriptionFilter,
    TextContent,
    TextResourceContents,
    Tool,
    ToolAnnotations,
    TaskHandle,
    Result,
    make_notification,
    make_result_response,
    method_not_found,
    missing_client_capability,
    parse_jsonrpc_message,
    server_info_meta,
    unsupported_protocol_version,
)
from raw_mcp.schemas import (
    ConfirmIncidentArgs,
    ConfirmIncidentResult,
    HostMetric,
    HostMetricArgs,
    HostMetricsResult,
    IncidentScanArgs,
    IncidentScanResult,
    InvestigationReport,
    InvestigateArgs,
    LogArgs,
    LogEntry,
    LogParseResult,
    ServiceStatus,
    ServiceStatusArgs,
    ServiceStatusResult,
)
from raw_mcp.transport import Transport, TransportClosed

Notifier = Callable[[dict[str, Any]], Awaitable[None]]
"""Writes one notification dict to wherever the peer reads notifications.

For channel transports this is ``transport.send``; for the HTTP transport it
writes one SSE event on the response stream of the in-flight request.
"""

LOG_FILE = "app.log"
SERVICES_FILE = "services.json"
METRICS_DB = "metrics.db"

INSTRUCTIONS = (
    "Raw MCP demo server for the academy. Exposes three read-only ops tools "
    "over deterministic sample data (parse_log_file, service_status, "
    "host_metrics), plus teaching demos for progress, cancellation, MRTR "
    "(confirm_incident) and the tasks extension (investigate)."
)

PROMPT_NAME = "incident-report"


def _utcnow_iso() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


@dataclass
class RequestContext:
    """Everything one in-flight request can see."""

    request_id: RequestId
    method: str
    params: dict[str, Any]
    meta: RequestMeta | None  # None in legacy era
    era: str  # "modern" | "legacy"
    notifier: Notifier
    server: "RawMCPServer"

    async def notify_progress(self, progress: float, total: float | None, message: str) -> None:
        """Emit notifications/progress iff the request carried a progressToken."""
        if self.meta is None or self.meta.progress_token is None:
            return
        params = ProgressNotificationParams(
            progressToken=self.meta.progress_token,
            progress=progress,
            total=total,
            message=message,
        ).model_dump(mode="json", exclude_none=True)
        await self.notifier(make_notification("notifications/progress", params))

    async def log(self, level: LoggingLevel, data: Any, logger: str = "raw-mcp-server") -> None:
        """Log to stderr always; emit notifications/message only when opted in.

        server/utilities/logging.mdx (revision 2026-07-28): the server MUST
        NOT emit ``notifications/message`` for a request that does not carry
        ``_meta['io.modelcontextprotocol/logLevel']``; when present, only
        messages at or above the requested severity are sent. Logging to
        stderr is the migration path for stdio transports.
        """
        print(f"[{level}] {logger}: {data!s}", file=sys.stderr)
        if self.meta is None or self.meta.log_level is None:
            return
        if LOG_LEVELS.index(level) >= LOG_LEVELS.index(self.meta.log_level):
            params = {
                "level": level,
                "logger": logger,
                "data": data,
            }
            await self.notifier(make_notification("notifications/message", params))


@dataclass
class _TaskRecord:
    """Server-side state for one task (io.modelcontextprotocol/tasks)."""

    handle: TaskHandle
    service: str
    stage: int = 0
    operator: str | None = None
    report: dict[str, Any] | None = None

    STATUS_MESSAGES = {
        1: "collecting evidence",
        2: "operator confirmation required",
        3: "assembling report",
    }

    def advance(self, now: str) -> None:
        """Advance the scripted state machine one step per tasks/get poll.

        Tasks MUST begin in ``working`` and may only transition along
        working → input_required → working → completed (tasks-2025-11-25.mdx
        § Task Status Lifecycle). Terminal states never transition.
        """
        if self.handle.status in ("completed", "failed", "cancelled"):
            return
        if self.stage == 0:
            self.stage = 1
            self.handle.status = "working"
            self.handle.statusMessage = f"{self.STATUS_MESSAGES[1]} for {self.service}"
        elif self.stage == 1:
            self.stage = 2
            self.handle.status = "input_required"
            self.handle.statusMessage = f"{self.STATUS_MESSAGES[2]} for {self.service}"
        elif self.stage == 2:
            if self.operator is None:
                # stay in input_required until tasks/update supplies input
                return
            self.stage = 3
            self.handle.status = "working"
            self.handle.statusMessage = f"{self.STATUS_MESSAGES[3]} for {self.service}"
        elif self.stage == 3:
            self.stage = 4
            self.handle.status = "completed"
            self.handle.statusMessage = "investigation complete"
        self.handle.lastUpdatedAt = now


@dataclass
class _Subscription:
    """One live subscriptions/listen stream."""

    subscription_id: RequestId
    filter: SubscriptionFilter
    notifier: Notifier
    ended: asyncio.Event = field(default_factory=asyncio.Event)


class RawMCPServer:
    """A dual-era MCP server over any :class:`~raw_mcp.transport.Transport`."""

    def __init__(
        self,
        *,
        data_dir: Path,
        name: str = "raw-mcp-server",
        version: str = "0.1.0",
        supported_versions: tuple[str, ...] = (LATEST_PROTOCOL_VERSION, LEGACY_PROTOCOL_VERSION),
        instructions: str = INSTRUCTIONS,
        clock: Callable[[], str] = _utcnow_iso,
    ) -> None:
        self.data_dir = Path(data_dir)
        self.name = name
        self.version = version
        self.supported_versions = list(supported_versions)
        self.instructions = instructions
        self._clock = clock
        self._state_key = secrets.token_bytes(32)  # requestState HMAC key
        self._tasks: dict[str, _TaskRecord] = {}
        self._subscriptions: dict[RequestId, _Subscription] = {}
        self._max_tasks = 1024  # the registry cap: a client must not be
        #   able to mint unbounded task records (the 04-08 bounding
        #   doctrine, applied to the server's own state)
        self.capabilities = ServerCapabilities(
            tools={"listChanged": False},
            resources={"subscribe": True, "listChanged": False},
            prompts={"listChanged": False},
            extensions={TASKS_EXTENSION: {}},
        )
        self._tools = self._build_tools()

    # ------------------------------------------------------------------
    # Public helpers
    # ------------------------------------------------------------------

    async def notify_resource_updated(self, uri: str) -> None:
        """Tell every subscription watching ``uri`` that it changed.

        This stands in for a file watcher in a production server: when the
        resource behind a URI changes, the server emits
        ``notifications/resources/updated`` on each stream that opted in to
        that URI, each tagged with ``io.modelcontextprotocol/subscriptionId``
        (basic/patterns/subscriptions.mdx § Receiving Notifications).
        """
        for sub in list(self._subscriptions.values()):
            watching = sub.filter.resourceSubscriptions or []
            if uri not in watching:
                continue
            params = ResourceUpdatedNotificationParams(uri=uri).model_dump(mode="json")
            params["_meta"] = {META_SUBSCRIPTION_ID: sub.subscription_id}
            await sub.notifier(make_notification("notifications/resources/updated", params))

    async def close(self) -> None:
        """Gracefully end all subscriptions (server-initiated closure)."""
        for sub in list(self._subscriptions.values()):
            sub.ended.set()

    # ------------------------------------------------------------------
    # Channel serve loop (stdio / in-memory)
    # ------------------------------------------------------------------

    async def serve(self, transport: Transport) -> None:
        """Serve one channel connection until it closes.

        Each request runs in its own asyncio task so a slow tool (progress,
        cancellation demos) never blocks the loop; notifications are handled
        inline. Era is sticky per connection: an ``initialize`` request
        selects legacy semantics for everything that follows on this
        channel (basic/versioning.mdx § Backward Compatibility).
        """
        era: dict[str, str | None] = {"era": None}
        inflight: dict[RequestId, asyncio.Task[None]] = {}
        try:
            while True:
                message = await transport.receive()
                parsed = parse_jsonrpc_message(message)
                if isinstance(parsed, JSONRPCNotification):
                    await self._handle_notification(parsed, inflight, era)
                    continue
                if not isinstance(parsed, JSONRPCRequest):
                    continue  # a response on a server channel is a protocol violation; ignore
                request = parsed
                task = asyncio.create_task(
                    self._serve_one(request, transport, era, inflight)
                )
                inflight[request.id] = task
        except TransportClosed:
            pass
        finally:
            for task in inflight.values():
                task.cancel()
            await self.close()

    async def _handle_notification(
        self,
        notification: JSONRPCNotification,
        inflight: dict[RequestId, asyncio.Task[None]],
        era: dict[str, str | None],
    ) -> None:
        if notification.method == "notifications/initialized":
            # Legacy handshake step 2 (2025-11-25): client confirms init.
            era["era"] = "legacy"
            return
        if notification.method == "notifications/cancelled":
            params = CancelledNotificationParams.model_validate(notification.params or {})
            task = inflight.pop(params.requestId, None)
            if task is not None and not task.done():
                # basic/patterns/cancellation.mdx: stop processing, free
                # resources, do not send a response for the cancelled request.
                task.cancel()
            return
        # Unknown notifications are ignored (JSON-RPC: no response exists
        # for notifications, so there is nothing to reject with).

    async def _serve_one(
        self,
        request: JSONRPCRequest,
        transport: Transport,
        era: dict[str, str | None],
        inflight: dict[RequestId, asyncio.Task[None]],
    ) -> None:
        try:
            response = await self.handle_request(
                request.model_dump(),
                era_holder=era,
                notifier=transport.send,
            )
        except asyncio.CancelledError:
            # The request was cancelled: no response is sent (spec).
            inflight.pop(request.id, None)
            return
        except MCPError as exc:
            response = exc.to_response(request.id)
        except Exception as exc:  # noqa: BLE001 - last-resort guard
            response = MCPError(-32603, f"internal error: {exc}").to_response(request.id)
        inflight.pop(request.id, None)
        if response is not None:
            await transport.send(response)

    # ------------------------------------------------------------------
    # Request handling (shared by channel + HTTP transports)
    # ------------------------------------------------------------------

    async def handle_request(
        self,
        message: dict[str, Any],
        *,
        era_holder: dict[str, str | None] | None = None,
        notifier: Notifier | None = None,
    ) -> dict[str, Any] | None:
        """Handle one request dict; returns the response dict (or None for
        notifications, which never get a response).

        Raises :class:`MCPError` for protocol-level failures; the caller
        serializes it. ``era_holder`` carries per-connection era state
        (channel transports); HTTP passes a fresh holder per request unless
        a legacy session is in play.
        """
        parsed = parse_jsonrpc_message(message)
        if isinstance(parsed, JSONRPCNotification):
            return None
        request: JSONRPCRequest = parsed  # type: ignore[assignment]
        notifier = notifier or (lambda msg: asyncio.sleep(0))  # no-op sink
        era_holder = era_holder if era_holder is not None else {"era": None}

        # Era selection: initialize selects legacy; anything else is modern
        # (or continues the connection's established era).
        if request.method == "initialize":
            era_holder["era"] = "legacy"
        elif era_holder["era"] is None:
            era_holder["era"] = "modern"

        era: str = era_holder["era"]  # type: ignore[assignment]

        if era == "legacy":
            meta = None
        else:
            meta = RequestMeta.from_params(request.params)  # raises -32602 if malformed
            if meta.protocol_version not in self.supported_versions:
                raise unsupported_protocol_version(
                    meta.protocol_version, self.supported_versions
                )

        ctx = RequestContext(
            request_id=request.id,
            method=request.method,
            params=request.params or {},
            meta=meta,
            era=era,
            notifier=notifier,
            server=self,
        )
        handler = self._handlers().get(request.method)
        if handler is None:
            raise method_not_found(request.method)
        result = await handler(ctx)
        if result is None:
            return None  # handler already responded (subscriptions/listen)
        if era == "legacy":
            payload = self._legacy_result_payload(result)
        else:
            payload = self._modern_result_payload(result)
        return make_result_response(request.id, payload)

    def _modern_result_payload(self, result: Any) -> dict[str, Any]:
        if isinstance(result, dict):
            return result  # handler produced a wire-ready payload (tasks/get)
        data = result.model_dump(mode="json", exclude_none=True)
        if isinstance(result, CallToolResult):
            data.setdefault("isError", False)
        if not isinstance(result, InputRequiredResult):
            data.setdefault("_meta", server_info_meta(self.name, self.version))
        return data

    def _legacy_result_payload(self, result: Any) -> dict[str, Any]:
        """2025-11-25 shapes: no resultType / ttlMs / cacheScope / _meta."""
        if isinstance(result, dict):
            return result  # legacy initialize builds its own payload
        data = result.model_dump(mode="json", exclude_none=True)
        for key in ("resultType", "ttlMs", "cacheScope", "_meta"):
            data.pop(key, None)
        return data

    # ------------------------------------------------------------------
    # Dispatch table
    # ------------------------------------------------------------------

    def _handlers(self) -> dict[str, Callable[[RequestContext], Awaitable[Any]]]:
        return {
            "server/discover": self._h_discover,
            "tools/list": self._h_tools_list,
            "tools/call": self._h_tools_call,
            "resources/list": self._h_resources_list,
            "resources/templates/list": self._h_templates_list,
            "resources/read": self._h_resources_read,
            "subscriptions/listen": self._h_subscriptions_listen,
            "prompts/list": self._h_prompts_list,
            "prompts/get": self._h_prompts_get,
            "tasks/get": self._h_tasks_get,
            "tasks/update": self._h_tasks_update,
            "initialize": self._h_initialize,
        }

    # -- server/discover -------------------------------------------------

    async def _h_discover(self, ctx: RequestContext) -> DiscoverResult:
        """server/discover (server/discover.mdx, revision 2026-07-28).

        The one RPC every server MUST implement: supportedVersions,
        capabilities (with the tasks extension advertised under
        ``extensions``), instructions, and the SHOULD-included serverInfo
        in result ``_meta``.
        """
        return DiscoverResult(
            supportedVersions=list(self.supported_versions),
            capabilities=self.capabilities,
            instructions=self.instructions,
            ttlMs=3600000,
            cacheScope="public",
            _meta=server_info_meta(self.name, self.version),
        )

    # -- legacy initialize -----------------------------------------------

    async def _h_initialize(self, ctx: RequestContext) -> dict[str, Any]:
        """Legacy 2025-11-25 initialize (basic/versioning.mdx § Backward
        Compatibility: "An initialize request selects legacy semantics").

        Request params carry the metadata directly (no _meta)::

            {"protocolVersion": "2025-11-25",
             "capabilities": {...}, "clientInfo": {"name": ..., "version": ...}}

        The result is the 2025-11-25 InitializeResult shape — serverInfo at
        the TOP level, no resultType (clients treat absent as "complete").
        """
        params = ctx.params
        requested = params.get("protocolVersion", LEGACY_PROTOCOL_VERSION)
        negotiated = (
            requested if requested in self.supported_versions else LEGACY_PROTOCOL_VERSION
        )
        return {
            "protocolVersion": negotiated,
            "capabilities": self.capabilities.model_dump(mode="json", exclude_none=True),
            "serverInfo": {"name": self.name, "version": self.version},
            "instructions": self.instructions,
        }

    # -- tools -----------------------------------------------------------

    async def _h_tools_list(self, ctx: RequestContext) -> ListToolsResult:
        """tools/list — deterministic order (server/tools.mdx: servers SHOULD
        return tools in a deterministic order for client caching)."""
        return ListToolsResult(
            tools=[t for t in self._tools],
            ttlMs=300000,
            cacheScope="public",
        )

    async def _h_tools_call(self, ctx: RequestContext) -> CallToolResult | InputRequiredResult:
        """tools/call — the two-tier error model (server/tools.mdx § Error
        Handling):

        * unknown tool name → protocol error -32602 (raised);
        * invalid arguments / tool failure → CallToolResult with
          ``isError: true`` (the model can see and self-correct).
        """
        name = ctx.params.get("name")
        if not isinstance(name, str) or not name:
            raise MCPError(INVALID_PARAMS, "tools/call requires params.name")
        tool = next((t for t in self._tools if t.name == name), None)
        if tool is None:
            raise MCPError(INVALID_PARAMS, f"Unknown tool: {name}")
        handler = self._tool_handlers[name]
        raw_args = ctx.params.get("arguments") or {}
        if not isinstance(raw_args, dict):
            raise MCPError(INVALID_PARAMS, "tools/call arguments must be an object")
        await ctx.log("info", f"tools/call {name}")
        return await handler(ctx, raw_args)

    # -- resources --------------------------------------------------------

    def _static_resources(self) -> list[Resource]:
        return [
            Resource(
                uri=f"ops://services/status",
                name="services-status",
                title="Platform service status",
                description="Lifecycle status of every platform service (services.json).",
                mimeType="application/json",
                annotations=Annotations(audience=["user", "assistant"], priority=0.8),
            ),
            Resource(
                uri="ops://logs/app",
                name="application-log",
                title="Application log",
                description="The full application log (app.log).",
                mimeType="text/plain",
                annotations=Annotations(audience=["assistant"], priority=0.5),
            ),
        ]

    def _resource_templates(self) -> list[ResourceTemplate]:
        # RFC 6570 URI template (server/resources.mdx § Resource Templates).
        return [
            ResourceTemplate(
                uriTemplate="ops://metrics/{host}",
                name="host-metrics",
                title="Host metrics",
                description="Metric readings for one host, e.g. ops://metrics/host-7.",
                mimeType="application/json",
            )
        ]

    async def _h_resources_list(self, ctx: RequestContext) -> ListResourcesResult:
        return ListResourcesResult(
            resources=self._static_resources(), ttlMs=300000, cacheScope="public"
        )

    async def _h_templates_list(self, ctx: RequestContext) -> ListResourceTemplatesResult:
        return ListResourceTemplatesResult(
            resourceTemplates=self._resource_templates(), ttlMs=300000, cacheScope="public"
        )

    async def _h_resources_read(self, ctx: RequestContext) -> ReadResourceResult:
        """resources/read — unknown URI is -32602 (server/resources.mdx §
        Error Handling: resource-not-found moved from -32002 to -32602 in
        2026-07-28; an empty contents array MUST NOT be returned for a
        missing resource)."""
        uri = ctx.params.get("uri")
        if not isinstance(uri, str) or not uri:
            raise MCPError(INVALID_PARAMS, "resources/read requires params.uri")
        if uri == "ops://services/status":
            text = (self.data_dir / SERVICES_FILE).read_text(encoding="utf-8")
            content = TextResourceContents(uri=uri, mimeType="application/json", text=text)
        elif uri == "ops://logs/app":
            text = (self.data_dir / LOG_FILE).read_text(encoding="utf-8")
            content = TextResourceContents(uri=uri, mimeType="text/plain", text=text)
        elif uri.startswith("ops://metrics/"):
            host = uri.removeprefix("ops://metrics/")
            rows = self._query_metrics(host=host, metric=None)
            payload = HostMetricsResult(metrics=rows).model_dump(mode="json")
            content = TextResourceContents(
                uri=uri, mimeType="application/json", text=json.dumps(payload)
            )
        else:
            raise MCPError(INVALID_PARAMS, f"Resource not found: {uri}", data={"uri": uri})
        return ReadResourceResult(
            contents=[content], ttlMs=60000, cacheScope="private"
        )

    # -- subscriptions -----------------------------------------------------

    async def _h_subscriptions_listen(self, ctx: RequestContext) -> Any:
        """subscriptions/listen — the long-lived notification stream
        (basic/patterns/subscriptions.mdx, revision 2026-07-28).

        1. Emit ``notifications/subscriptions/acknowledged`` FIRST, tagged
           with the subscription id (the request's JSON-RPC id), carrying
           the honored subset of the requested filter.
        2. Block until the subscription ends (client cancel = task
           cancelled, no response; server close = graceful response with
           ``_meta['io.modelcontextprotocol/subscriptionId']``).
        """
        raw_filter = ctx.params.get("notifications") or {}
        requested = SubscriptionFilter.model_validate(raw_filter)
        honored = SubscriptionFilter(
            resourceSubscriptions=requested.resourceSubscriptions or []
        )
        sub = _Subscription(
            subscription_id=ctx.request_id,
            filter=honored,
            notifier=ctx.notifier,
        )
        self._subscriptions[ctx.request_id] = sub
        ack = SubscriptionsAcknowledgedParams(notifications=honored).model_dump(mode="json")
        ack["_meta"] = {META_SUBSCRIPTION_ID: ctx.request_id}
        await ctx.notifier(make_notification("notifications/subscriptions/acknowledged", ack))
        # Block while the stream is open. CancelledError (client cancel)
        # removes the subscription below; the ended event is the graceful path.
        try:
            await sub.ended.wait()
        finally:
            self._subscriptions.pop(ctx.request_id, None)
        # Graceful closure (server-side close()): the spec's completion result.
        from raw_mcp.protocol import Result as _Result

        return _Result(_meta={META_SUBSCRIPTION_ID: ctx.request_id})

    # -- prompts ------------------------------------------------------------

    def _prompts(self) -> list[Prompt]:
        return [
            Prompt(
                name=PROMPT_NAME,
                title="Incident report",
                description="Ask the model to investigate one service and write an incident report.",
                arguments=[
                    PromptArgument(
                        name="service",
                        description="The service to investigate, e.g. 'payment-service'.",
                        required=True,
                    ),
                    PromptArgument(
                        name="window",
                        description="Optional time window hint, e.g. '1h'.",
                        required=False,
                    ),
                ],
            )
        ]

    async def _h_prompts_list(self, ctx: RequestContext) -> ListPromptsResult:
        return ListPromptsResult(prompts=self._prompts(), ttlMs=600000, cacheScope="public")

    async def _h_prompts_get(self, ctx: RequestContext) -> GetPromptResult:
        name = ctx.params.get("name")
        if name != PROMPT_NAME:
            raise MCPError(INVALID_PARAMS, f"Unknown prompt: {name}")
        arguments = ctx.params.get("arguments") or {}
        service = arguments.get("service")
        if not service:
            raise MCPError(INVALID_PARAMS, f"Missing required argument: service")
        window = arguments.get("window") or "the last hour"
        text = (
            f"Investigate the service '{service}' over {window}. Use the "
            "parse_log_file, service_status and host_metrics tools to gather "
            "evidence, then write a structured incident report with severity, "
            "affected services, a summary grounded in the evidence, and a "
            "recommended action."
        )
        return GetPromptResult(
            description=f"Investigate {service}",
            messages=[
                PromptMessage(role="user", content=TextContent(text=text)),
            ],
        )

    # -- tasks extension ------------------------------------------------------

    async def _h_tasks_get(self, ctx: RequestContext) -> dict[str, Any]:
        """tasks/get — poll one task (io.modelcontextprotocol/tasks).

        The 2026-07-28 extension replaced the blocking ``tasks/result`` with
        polling via ``tasks/get`` (changelog.mdx item 6); the final result
        rides on the completed task itself.
        """
        task_id = ctx.params.get("taskId")
        record = self._tasks.get(task_id) if isinstance(task_id, str) else None
        if record is None:
            raise MCPError(INVALID_PARAMS, f"Unknown task: {task_id}")
        record.advance(self._clock())
        data = record.handle.model_dump(mode="json", exclude_none=True)
        if record.handle.status == "completed" and record.report is None:
            record.report = self._build_report(record)
        if record.report is not None:
            data["result"] = record.report
        return data

    def _build_report(self, record: _TaskRecord) -> dict[str, Any]:
        """Assemble the final InvestigationReport for a completed task."""
        path = self._resolve_within(LOG_FILE)
        error_lines = 0
        if path is not None and path.is_file():
            for line in path.read_text(encoding="utf-8").splitlines():
                parsed = _parse_log_line(line)
                if parsed is not None and parsed.level == "ERROR":
                    error_lines += 1
        state = "unknown"
        services_file = self.data_dir / SERVICES_FILE
        if services_file.is_file():
            data = json.loads(services_file.read_text(encoding="utf-8"))
            for item in data.get("services", []):
                if item.get("name") == record.service:
                    state = item.get("state", "unknown")
                    break
        report = InvestigationReport(
            service=record.service,
            severity="high",
            error_lines=error_lines,
            service_state=state,
            confirmed_by=record.operator or "",
        )
        return report.model_dump(mode="json")

    async def _h_tasks_update(self, ctx: RequestContext) -> TaskHandle:
        """tasks/update — client-to-server input for an input_required task
        (changelog.mdx item 6: "a new tasks/update for client-to-server
        input"). Params: ``{"taskId": ..., "input": {...}}``."""
        task_id = ctx.params.get("taskId")
        record = self._tasks.get(task_id) if isinstance(task_id, str) else None
        if record is None:
            raise MCPError(INVALID_PARAMS, f"Unknown task: {task_id}")
        if record.handle.status != "input_required":
            raise MCPError(
                INVALID_PARAMS, f"Task {task_id} is not awaiting input (status={record.handle.status})"
            )
        supplied = ctx.params.get("input") or {}
        operator = supplied.get("operator")
        if not isinstance(operator, str) or not operator:
            raise MCPError(INVALID_PARAMS, "tasks/update input requires 'operator'")
        record.operator = operator
        record.advance(self._clock())
        return record.handle.model_copy(deep=True)

    # ------------------------------------------------------------------
    # Tool implementations
    # ------------------------------------------------------------------

    def _build_tools(self) -> list[Tool]:
        read_only = ToolAnnotations(readOnlyHint=True, destructiveHint=False, openWorldHint=False)
        return [
            Tool(
                name="parse_log_file",
                title="Parse log file",
                description=(
                    "Read and parse a plain-text operations log file stored in "
                    "the sample data directory. Returns the LAST matching "
                    "entries (newest last). Read-only."
                ),
                inputSchema=LogArgs.model_json_schema(),
                outputSchema=LogParseResult.model_json_schema(),
                annotations=read_only,
            ),
            Tool(
                name="service_status",
                title="Service status",
                description=(
                    "Get the current lifecycle status (running, stopped, failed) "
                    "of every platform service. Read-only; takes no arguments."
                ),
                inputSchema=ServiceStatusArgs.model_json_schema(),
                outputSchema=ServiceStatusResult.model_json_schema(),
                annotations=read_only,
            ),
            Tool(
                name="host_metrics",
                title="Host metrics",
                description=(
                    "Query recorded host metrics (cpu, memory, disk, error_rate) "
                    "for one host, e.g. host-7. Read-only."
                ),
                inputSchema=HostMetricArgs.model_json_schema(),
                outputSchema=HostMetricsResult.model_json_schema(),
                annotations=read_only,
            ),
            Tool(
                name="incident_scan",
                title="Incident scan (slow, cancellable)",
                description=(
                    "Scan the application log in slow motion (one step per "
                    "progress notification). Send a progressToken to watch "
                    "progress; cancel mid-scan to see cancellation work."
                ),
                inputSchema=IncidentScanArgs.model_json_schema(),
                outputSchema=IncidentScanResult.model_json_schema(),
                annotations=read_only,
            ),
            Tool(
                name="confirm_incident",
                title="Confirm incident (MRTR demo)",
                description=(
                    "Confirm an incident for a service. The first call returns "
                    "an InputRequiredResult asking the operator to confirm via "
                    "an elicitation form; the retry carries inputResponses."
                ),
                inputSchema=ConfirmIncidentArgs.model_json_schema(),
                annotations=read_only,
            ),
            Tool(
                name="investigate",
                title="Investigate (tasks extension demo)",
                description=(
                    "Start a long-running investigation as a task. Returns a "
                    "task handle immediately; poll tasks/get and supply the "
                    "operator via tasks/update when the task needs input."
                ),
                inputSchema=InvestigateArgs.model_json_schema(),
                annotations=read_only,
            ),
        ]

    def _tool_result(
        self, structured: Any, text: str, *, is_error: bool = False
    ) -> CallToolResult:
        """Build a CallToolResult: structuredContent + mirrored text content
        (server/tools.mdx § Structured Content: a tool returning structured
        content SHOULD also return the serialized JSON in a TextContent)."""
        return CallToolResult(
            content=[TextContent(text=text)],
            structuredContent=structured,
            isError=is_error if is_error else None,
        )

    async def _t_parse_log_file(self, ctx: RequestContext, raw: dict) -> CallToolResult:
        try:
            args = LogArgs.model_validate(raw)
        except ValidationError as exc:
            return self._tool_result(
                {"errors": exc.errors(include_url=False)},
                f"Invalid arguments for parse_log_file: {exc.error_count()} error(s)",
                is_error=True,
            )
        path = self._resolve_within(args.path)
        if path is None or not path.is_file():
            return self._tool_result(
                {"path": args.path},
                f"log file not found: {args.path!r} (expected a file inside {self.data_dir})",
                is_error=True,
            )
        entries: list[LogEntry] = []
        for line in path.read_text(encoding="utf-8").splitlines():
            parsed = _parse_log_line(line)
            if parsed is None:
                continue
            if args.level is not None and parsed.level.upper() != args.level.upper():
                continue
            entries.append(parsed)
        tail = entries[-args.tail :]
        payload = LogParseResult(entries=tail, count=len(tail))
        return self._tool_result(
            payload.model_dump(mode="json"),
            f"parsed {len(tail)} matching log entries (of {len(entries)})",
        )

    async def _t_service_status(self, ctx: RequestContext, raw: dict) -> CallToolResult:
        try:
            ServiceStatusArgs.model_validate(raw)
        except ValidationError as exc:
            return self._tool_result(
                {"errors": exc.errors(include_url=False)},
                f"Invalid arguments for service_status: {exc.error_count()} error(s)",
                is_error=True,
            )
        path = self.data_dir / SERVICES_FILE
        if not path.is_file():
            return self._tool_result({}, f"services file not found: {path}", is_error=True)
        data = json.loads(path.read_text(encoding="utf-8"))
        statuses = [ServiceStatus.model_validate(item) for item in data.get("services", [])]
        payload = ServiceStatusResult(services=statuses)
        return self._tool_result(
            payload.model_dump(mode="json"),
            f"{len(statuses)} services; failed: "
            + ", ".join(s.name for s in statuses if s.state == "failed"),
        )

    async def _t_host_metrics(self, ctx: RequestContext, raw: dict) -> CallToolResult:
        try:
            args = HostMetricArgs.model_validate(raw)
        except ValidationError as exc:
            return self._tool_result(
                {"errors": exc.errors(include_url=False)},
                f"Invalid arguments for host_metrics: {exc.error_count()} error(s)",
                is_error=True,
            )
        db = self.data_dir / METRICS_DB
        if not db.is_file():
            return self._tool_result({}, f"metrics database not found: {db}", is_error=True)
        rows = self._query_metrics(host=args.host, metric=args.metric)
        payload = HostMetricsResult(metrics=rows)
        return self._tool_result(
            payload.model_dump(mode="json"),
            f"{len(rows)} metric readings for {args.host}",
        )

    async def _t_incident_scan(self, ctx: RequestContext, raw: dict) -> CallToolResult:
        """Slow tool: emits progress per step (only when a progressToken was
        supplied) and sleeps between steps so cancellation has a window."""
        try:
            args = IncidentScanArgs.model_validate(raw)
        except ValidationError as exc:
            return self._tool_result(
                {"errors": exc.errors(include_url=False)},
                f"Invalid arguments for incident_scan: {exc.error_count()} error(s)",
                is_error=True,
            )
        path = self._resolve_within(LOG_FILE)
        error_lines = warn_lines = 0
        if path is not None and path.is_file():
            for line in path.read_text(encoding="utf-8").splitlines():
                parsed = _parse_log_line(line)
                if parsed is None:
                    continue
                if parsed.level == "ERROR":
                    error_lines += 1
                elif parsed.level == "WARN":
                    warn_lines += 1
        for step in range(1, args.steps + 1):
            await asyncio.sleep(0.05)  # cancellation lands here
            await ctx.notify_progress(
                progress=float(step), total=float(args.steps), message=f"scan step {step}/{args.steps}"
            )
            await ctx.log("debug", f"scan step {step}")
        payload = IncidentScanResult(
            steps_completed=args.steps, error_lines=error_lines, warn_lines=warn_lines
        )
        return self._tool_result(
            payload.model_dump(mode="json"),
            f"scan complete: {error_lines} error lines, {warn_lines} warn lines",
        )

    async def _t_confirm_incident(
        self, ctx: RequestContext, raw: dict
    ) -> CallToolResult | InputRequiredResult:
        """MRTR demo (basic/patterns/mrtr.mdx, revision 2026-07-28).

        First call → InputRequiredResult with an elicitation form and a
        sealed requestState. Retry with inputResponses + the echoed
        requestState → final CallToolResult. The requestState is
        HMAC-protected because the spec REQUIRES servers to treat it as
        attacker-controlled input (§ Server Requirements).
        """
        try:
            args = ConfirmIncidentArgs.model_validate(raw)
        except ValidationError as exc:
            return self._tool_result(
                {"errors": exc.errors(include_url=False)},
                f"Invalid arguments for confirm_incident: {exc.error_count()} error(s)",
                is_error=True,
            )
        input_responses = ctx.params.get("inputResponses")
        if not input_responses:
            # MRTR server requirement: MUST NOT include an inputRequests the
            # client has not declared support for (elicitation capability).
            if ctx.meta is not None and ctx.meta.client_capabilities.elicitation is None:
                raise missing_client_capability({"elicitation": {}})
            form = ElicitRequestFormParams(
                message=(
                    f"Confirm the incident for '{args.service}'. "
                    "Provide your operator name and confirm."
                ),
                requestedSchema={
                    "type": "object",
                    "properties": {
                        "operator": {"type": "string", "title": "Operator name"},
                        "confirm": {"type": "boolean", "title": "Confirm the incident"},
                    },
                    "required": ["operator", "confirm"],
                },
            )
            request = InputRequest(method="elicitation/create", params=form.model_dump())
            state = self._seal_state({"service": args.service})
            return InputRequiredResult(
                inputRequests={"confirmation": request.model_dump(mode="json")},
                requestState=state,
            )
        # Retry: verify the echoed requestState, then read the response.
        state = ctx.params.get("requestState")
        payload = self._open_state(state) if isinstance(state, str) else None
        if payload is None or payload.get("service") != args.service:
            # Tampered/absent state: re-ask rather than erroring (MRTR §
            # Error Handling: respond with a new InputRequiredResult).
            form = ElicitRequestFormParams(
                message="The confirmation state was invalid; please re-confirm.",
                requestedSchema={
                    "type": "object",
                    "properties": {
                        "operator": {"type": "string", "title": "Operator name"},
                        "confirm": {"type": "boolean", "title": "Confirm the incident"},
                    },
                    "required": ["operator", "confirm"],
                },
            )
            request = InputRequest(method="elicitation/create", params=form.model_dump())
            return InputRequiredResult(
                inputRequests={"confirmation": request.model_dump(mode="json")},
                requestState=self._seal_state({"service": args.service}),
            )
        response = (input_responses.get("confirmation") or {})
        action = response.get("action")
        if action != "accept":
            return self._tool_result(
                {"service": args.service, "action": action},
                f"Incident confirmation for {args.service} was {action or 'not accepted'}",
                is_error=True,
            )
        content = response.get("content") or {}
        operator = content.get("operator")
        if not isinstance(operator, str) or not operator:
            return self._tool_result(
                {"service": args.service},
                "Elicitation response missing 'operator'",
                is_error=True,
            )
        result = ConfirmIncidentResult(service=args.service, confirmed_by=operator)
        return self._tool_result(
            result.model_dump(mode="json"),
            f"Incident for {args.service} confirmed by {operator}",
        )

    async def _t_investigate(self, ctx: RequestContext, raw: dict) -> CallToolResult:
        """Tasks extension demo: return a task handle unsolicited (changelog
        item 6: servers may return task handles without per-request opt-in)."""
        try:
            args = InvestigateArgs.model_validate(raw)
        except ValidationError as exc:
            return self._tool_result(
                {"errors": exc.errors(include_url=False)},
                f"Invalid arguments for investigate: {exc.error_count()} error(s)",
                is_error=True,
            )
        now = self._clock()
        task_id = f"task-{secrets.token_hex(8)}"
        handle = TaskHandle(
            taskId=task_id,
            status="working",
            statusMessage=f"queued investigation for {args.service}",
            createdAt=now,
            lastUpdatedAt=now,
            ttl=600000,
            pollInterval=100,
        )
        if len(self._tasks) >= self._max_tasks:
            # bounding (04-08): evict the oldest terminal task; refuse if
            # every record is still live (the registry is full of work)
            terminal = [tid for tid, rec in self._tasks.items()
                        if rec.handle.status in ("completed", "failed", "cancelled")]
            if terminal:
                oldest = min(terminal, key=lambda tid: self._tasks[tid].handle.createdAt)
                del self._tasks[oldest]
            else:
                raise MCPError(INTERNAL_ERROR,
                               "task registry full; retry after tasks complete")
        self._tasks[task_id] = _TaskRecord(handle=handle, service=args.service)
        return self._tool_result(
            handle.model_dump(mode="json", exclude_none=True),
            f"investigation started; poll tasks/get with taskId {task_id}",
        )

    # ------------------------------------------------------------------
    # requestState sealing (MRTR § Server Requirements: integrity-protect)
    # ------------------------------------------------------------------

    def _seal_state(self, payload: dict[str, Any]) -> str:
        body = json.dumps(payload, sort_keys=True, separators=(",", ":")).encode()
        tag = hmac.new(self._state_key, body, hashlib.sha256).digest()[:16]
        return base64.urlsafe_b64encode(body + tag).decode("ascii").rstrip("=")

    def _open_state(self, sealed: str) -> dict[str, Any] | None:
        try:
            padded = sealed + "=" * (-len(sealed) % 4)
            raw = base64.urlsafe_b64decode(padded.encode("ascii"))
            body, tag = raw[:-16], raw[-16:]
            expected = hmac.new(self._state_key, body, hashlib.sha256).digest()[:16]
            if not hmac.compare_digest(tag, expected):
                return None
            return json.loads(body)
        except Exception:  # noqa: BLE001 - attacker-controlled input
            return None

    # ------------------------------------------------------------------
    # Data access (Season 01 patterns, read-only)
    # ------------------------------------------------------------------

    def _resolve_within(self, relative: str) -> Path | None:
        """Path-traversal protection: resolve inside data_dir or refuse."""
        root = self.data_dir.resolve()
        try:
            candidate = (root / relative).resolve()
            candidate.relative_to(root)
        except (ValueError, OSError):
            return None
        return candidate

    def _query_metrics(self, *, host: str, metric: str | None) -> list[HostMetric]:
        db = self.data_dir / METRICS_DB
        if not db.is_file():
            return []
        uri = f"{db.resolve().as_uri()}?mode=ro"
        connection = sqlite3.connect(uri, uri=True)
        try:
            if metric is None:
                cursor = connection.execute(
                    "SELECT host, metric, value, unit, recorded_at FROM metrics "
                    "WHERE host = ? ORDER BY recorded_at, metric",
                    (host,),
                )
            else:
                cursor = connection.execute(
                    "SELECT host, metric, value, unit, recorded_at FROM metrics "
                    "WHERE host = ? AND metric = ? ORDER BY recorded_at",
                    (host, metric),
                )
            return [
                HostMetric(
                    host=row[0], metric=row[1], value=row[2], unit=row[3], recorded_at=row[4]
                )
                for row in cursor.fetchall()
            ]
        finally:
            connection.close()

    # Wire the tool name → handler map after all methods exist.
    @property
    def _tool_handlers(
        self,
    ) -> dict[str, Callable[[RequestContext, dict], Awaitable[CallToolResult | InputRequiredResult]]]:
        return {
            "parse_log_file": self._t_parse_log_file,
            "service_status": self._t_service_status,
            "host_metrics": self._t_host_metrics,
            "incident_scan": self._t_incident_scan,
            "confirm_incident": self._t_confirm_incident,
            "investigate": self._t_investigate,
        }


# ---------------------------------------------------------------------------
# Log line parsing (Season 01 format)
# ---------------------------------------------------------------------------

_LEVEL_RE = re.compile(r"^(DEBUG|INFO|WARN|WARNING|ERROR|CRITICAL)$", re.IGNORECASE)


def _parse_log_line(line: str) -> LogEntry | None:
    """Parse ``<ts> <LEVEL> <service> "<message>"`` lines; None if malformed."""
    parts = line.split(maxsplit=3)
    if len(parts) != 4:
        return None
    timestamp, level, service, message = parts
    try:
        datetime.fromisoformat(timestamp)
    except ValueError:
        return None
    if not _LEVEL_RE.match(level):
        return None
    if len(message) >= 2 and message.startswith('"') and message.endswith('"'):
        message = message[1:-1]
    return LogEntry(
        timestamp=timestamp, level=level.upper(), service=service, message=message
    )
