"""Modern-era server tests: discover, versions, tools, resources, prompts,
progress, cancellation, MRTR, tasks — all over InMemoryTransport.
"""

from __future__ import annotations

import asyncio
import json

import pytest

from raw_mcp.protocol import (
    INVALID_PARAMS,
    LATEST_PROTOCOL_VERSION,
    LEGACY_PROTOCOL_VERSION,
    MCPError,
    META_CLIENT_CAPABILITIES,
    META_PROTOCOL_VERSION,
    MISSING_REQUIRED_CLIENT_CAPABILITY,
    UNSUPPORTED_PROTOCOL_VERSION,
    make_request,
)
from raw_mcp.transport import TransportClosed


def _meta(**overrides) -> dict:
    base = {
        META_PROTOCOL_VERSION: LATEST_PROTOCOL_VERSION,
        META_CLIENT_CAPABILITIES: {},
    }
    base.update(overrides)
    return base


async def _round_trip(pair, method: str, params: dict | None = None, **meta_overrides):
    """Send one request through the pair's client side; return the response."""
    params = dict(params or {})
    params["_meta"] = _meta(**meta_overrides)
    await pair.client_side.send(make_request(_next_id(), method, params))
    return await pair.client_side.receive()


_counter = 0


def _next_id() -> int:
    global _counter
    _counter += 1
    return _counter


def _run(coro):
    return asyncio.run(coro)

class TestDiscover:
    def test_discover_round_trip(self, make_pair):
        async def scenario():
            pair = make_pair()
            pair.start()
            response = await _round_trip(pair, "server/discover")
            result = response["result"]
            assert result["resultType"] == "complete"
            assert LATEST_PROTOCOL_VERSION in result["supportedVersions"]
            assert LEGACY_PROTOCOL_VERSION in result["supportedVersions"]
            caps = result["capabilities"]
            assert "tools" in caps
            assert "resources" in caps
            assert "prompts" in caps
            assert "io.modelcontextprotocol/tasks" in caps.get("extensions", {})
            assert result["_meta"]["io.modelcontextprotocol/serverInfo"]["name"] == "raw-mcp-server"
            assert result["ttlMs"] > 0
            assert result["cacheScope"] in ("public", "private")
            await pair.stop()

        _run(scenario())

    def test_discover_missing_meta_rejected(self, make_pair):
        async def scenario():
            pair = make_pair()
            pair.start()
            await pair.client_side.send(make_request(_next_id(), "server/discover", {}))
            response = await pair.client_side.receive()
            assert response["error"]["code"] == INVALID_PARAMS
            await pair.stop()

        _run(scenario())


class TestVersionMatrix:
    def test_unsupported_version_returns_32022(self, make_pair):
        async def scenario():
            pair = make_pair()
            pair.start()
            response = await _round_trip(
                pair, "tools/list", **{META_PROTOCOL_VERSION: "1900-01-01"}
            )
            error = response["error"]
            assert error["code"] == UNSUPPORTED_PROTOCOL_VERSION
            assert error["data"]["requested"] == "1900-01-01"
            assert LATEST_PROTOCOL_VERSION in error["data"]["supported"]
            await pair.stop()

        _run(scenario())

    def test_supported_legacy_version_in_meta_accepted(self, make_pair):
        """A request declaring the legacy version in modern _meta is served
        statelessly with modern semantics (per-request _meta selects the
        modern path; the version string just has to be supported)."""
        async def scenario():
            pair = make_pair()
            pair.start()
            response = await _round_trip(
                pair, "tools/list", **{META_PROTOCOL_VERSION: LEGACY_PROTOCOL_VERSION}
            )
            assert "result" in response
            assert response["result"]["resultType"] == "complete"
            await pair.stop()

        _run(scenario())


class TestToolCalls:
    def test_tools_list(self, make_pair):
        async def scenario():
            pair = make_pair()
            pair.start()
            response = await _round_trip(pair, "tools/list")
            tools = response["result"]["tools"]
            names = [t["name"] for t in tools]
            assert "parse_log_file" in names
            assert "service_status" in names
            assert "host_metrics" in names
            assert all(t["inputSchema"]["type"] == "object" for t in tools)
            # annotations carry the readOnlyHint (server/tools.mdx § ToolAnnotations)
            assert all(t["annotations"]["readOnlyHint"] for t in tools)
            await pair.stop()

        _run(scenario())

    def test_parse_log_file_happy_path(self, make_pair):
        async def scenario():
            pair = make_pair()
            pair.start()
            response = await _round_trip(
                pair, "tools/call",
                {"name": "parse_log_file", "arguments": {"path": "app.log", "level": "ERROR", "tail": 3}},
            )
            result = response["result"]
            assert result["isError"] is False
            assert result["resultType"] == "complete"
            sc = result["structuredContent"]
            assert sc["count"] == 3
            assert all(e["level"] == "ERROR" for e in sc["entries"])
            assert result["content"][0]["type"] == "text"
            await pair.stop()

        _run(scenario())

    def test_tool_execution_error_is_isError(self, make_pair):
        """Invalid args → isError result, NOT a protocol error (tools.mdx)."""
        async def scenario():
            pair = make_pair()
            pair.start()
            response = await _round_trip(
                pair, "tools/call",
                {"name": "parse_log_file", "arguments": {"path": "missing.log"}},
            )
            result = response["result"]
            assert result["isError"] is True
            assert result["resultType"] == "complete"
            await pair.stop()

        _run(scenario())

    def test_unknown_tool_is_protocol_error(self, make_pair):
        """Unknown tool name → -32602 protocol error (tools.mdx § Error
        Handling: "Unknown tool" is a protocol error, not isError)."""
        async def scenario():
            pair = make_pair()
            pair.start()
            response = await _round_trip(
                pair, "tools/call", {"name": "no_such_tool", "arguments": {}}
            )
            assert response["error"]["code"] == INVALID_PARAMS
            assert "no_such_tool" in response["error"]["message"]
            await pair.stop()

        _run(scenario())

    def test_host_metrics(self, make_pair):
        async def scenario():
            pair = make_pair()
            pair.start()
            response = await _round_trip(
                pair, "tools/call",
                {"name": "host_metrics", "arguments": {"host": "host-7", "metric": "disk"}},
            )
            sc = response["result"]["structuredContent"]
            assert len(sc["metrics"]) == 1
            assert sc["metrics"][0]["value"] == 96.4
            await pair.stop()

        _run(scenario())


class TestResources:
    def test_resources_list(self, make_pair):
        async def scenario():
            pair = make_pair()
            pair.start()
            response = await _round_trip(pair, "resources/list")
            uris = [r["uri"] for r in response["result"]["resources"]]
            assert "ops://services/status" in uris
            assert "ops://logs/app" in uris
            await pair.stop()

        _run(scenario())

    def test_resource_read(self, make_pair):
        async def scenario():
            pair = make_pair()
            pair.start()
            response = await _round_trip(pair, "resources/read", {"uri": "ops://services/status"})
            contents = response["result"]["contents"]
            assert len(contents) == 1
            data = json.loads(contents[0]["text"])
            assert any(s["name"] == "payment-service" for s in data["services"])
            await pair.stop()

        _run(scenario())

    def test_resource_template(self, make_pair):
        """RFC 6570 template listed + expandable (server/resources.mdx)."""
        async def scenario():
            pair = make_pair()
            pair.start()
            response = await _round_trip(pair, "resources/templates/list")
            templates = response["result"]["resourceTemplates"]
            assert templates[0]["uriTemplate"] == "ops://metrics/{host}"
            response = await _round_trip(pair, "resources/read", {"uri": "ops://metrics/host-7"})
            sc = json.loads(response["result"]["contents"][0]["text"])
            assert sc["metrics"]
            await pair.stop()

        _run(scenario())

    def test_unknown_resource_is_32602(self, make_pair):
        """Resource not found → -32602 (changed from -32002 in 2026-07-28)."""
        async def scenario():
            pair = make_pair()
            pair.start()
            response = await _round_trip(pair, "resources/read", {"uri": "ops://nope"})
            assert response["error"]["code"] == INVALID_PARAMS
            await pair.stop()

        _run(scenario())

    def test_subscription_round_trip(self, make_pair):
        """subscriptions/listen → acknowledged → updated → cancel."""
        async def scenario():
            pair = make_pair()
            pair.start()
            listen_id = _next_id()
            await pair.client_side.send(
                make_request(
                    listen_id, "subscriptions/listen",
                    {"_meta": _meta(), "notifications": {"resourceSubscriptions": ["ops://logs/app"]}},
                )
            )
            # First message MUST be the acknowledged notification.
            ack = await pair.client_side.receive()
            assert ack["method"] == "notifications/subscriptions/acknowledged"
            assert ack["params"]["_meta"]["io.modelcontextprotocol/subscriptionId"] == listen_id
            assert ack["params"]["notifications"]["resourceSubscriptions"] == ["ops://logs/app"]
            # Trigger the update (a production server would use a file watcher).
            await pair.server.notify_resource_updated("ops://logs/app")
            update = await pair.client_side.receive()
            assert update["method"] == "notifications/resources/updated"
            assert update["params"]["uri"] == "ops://logs/app"
            assert update["params"]["_meta"]["io.modelcontextprotocol/subscriptionId"] == listen_id
            # Cancel the listen request (stdio cancellation path).
            await pair.client_side.send(
                {"jsonrpc": "2.0", "method": "notifications/cancelled",
                 "params": {"requestId": listen_id, "reason": "test done"}}
            )
            await asyncio.sleep(0.05)
            await pair.stop()

        _run(scenario())


class TestPrompts:
    def test_prompts_list(self, make_pair):
        async def scenario():
            pair = make_pair()
            pair.start()
            response = await _round_trip(pair, "prompts/list")
            prompts = response["result"]["prompts"]
            assert prompts[0]["name"] == "incident-report"
            args = prompts[0]["arguments"]
            assert any(a["name"] == "service" and a["required"] for a in args)
            await pair.stop()

        _run(scenario())

    def test_prompt_get(self, make_pair):
        async def scenario():
            pair = make_pair()
            pair.start()
            response = await _round_trip(
                pair, "prompts/get",
                {"name": "incident-report", "arguments": {"service": "payment-service"}},
            )
            messages = response["result"]["messages"]
            assert messages[0]["role"] == "user"
            assert "payment-service" in messages[0]["content"]["text"]
            await pair.stop()

        _run(scenario())

    def test_missing_required_argument(self, make_pair):
        async def scenario():
            pair = make_pair()
            pair.start()
            response = await _round_trip(
                pair, "prompts/get", {"name": "incident-report", "arguments": {}}
            )
            assert response["error"]["code"] == INVALID_PARAMS
            await pair.stop()

        _run(scenario())


class TestLogging:
    def test_log_level_emits_messages(self, make_pair):
        """A request with _meta logLevel gets notifications/message before
        the response (server/utilities/logging.mdx)."""
        async def scenario():
            pair = make_pair()
            pair.start()
            params = {"name": "service_status", "arguments": {}}
            params["_meta"] = _meta(**{"io.modelcontextprotocol/logLevel": "info"})
            await pair.client_side.send(make_request(_next_id(), "tools/call", params))
            first = await pair.client_side.receive()
            assert first["method"] == "notifications/message"
            assert first["params"]["level"] == "info"
            second = await pair.client_side.receive()
            assert "result" in second
            await pair.stop()

        _run(scenario())

    def test_no_log_level_no_messages(self, make_pair):
        """Without _meta logLevel the server MUST NOT emit notifications/
        message (spec: "the server MUST NOT send any notifications/message
        notifications for this request")."""
        async def scenario():
            pair = make_pair()
            pair.start()
            response = await _round_trip(
                pair, "tools/call", {"name": "service_status", "arguments": {}}
            )
            assert "result" in response  # first message received was the result
            await pair.stop()

        _run(scenario())


class TestProgress:
    def test_progress_notifications_flow(self, make_pair):
        async def scenario():
            pair = make_pair()
            pair.start()
            params = {"name": "incident_scan", "arguments": {"steps": 3}}
            params["_meta"] = _meta(progressToken="tok-42")
            await pair.client_side.send(make_request(_next_id(), "tools/call", params))
            progresses = []
            while True:
                message = await pair.client_side.receive()
                if "method" in message and message["method"] == "notifications/progress":
                    progresses.append(message["params"])
                    assert message["params"]["progressToken"] == "tok-42"
                else:
                    break
            assert len(progresses) == 3
            assert [p["progress"] for p in progresses] == [1.0, 2.0, 3.0]
            assert progresses[0]["total"] == 3.0
            await pair.stop()

        _run(scenario())

    def test_no_progress_token_no_notifications(self, make_pair):
        async def scenario():
            pair = make_pair()
            pair.start()
            response = await _round_trip(
                pair, "tools/call", {"name": "incident_scan", "arguments": {"steps": 2}}
            )
            assert "result" in response  # no progress notifications came first
            await pair.stop()

        _run(scenario())


class TestCancellation:
    def test_cancelled_request_gets_no_response(self, make_pair):
        """Send a slow request, cancel it, verify no response arrives for
        it (spec: servers SHOULD NOT send a response for cancelled requests),
        then verify the server still answers a follow-up request."""
        async def scenario():
            pair = make_pair()
            pair.start()
            slow_id = _next_id()
            params = {"name": "incident_scan", "arguments": {"steps": 20}}
            params["_meta"] = _meta()
            await pair.client_side.send(make_request(slow_id, "tools/call", params))
            await pair.client_side.send(
                {"jsonrpc": "2.0", "method": "notifications/cancelled",
                 "params": {"requestId": slow_id, "reason": "user changed mind"}}
            )
            # Give the server a moment to process the cancellation, then
            # confirm the server is still alive and responsive.
            await asyncio.sleep(0.15)
            response = await _round_trip(pair, "tools/list")
            assert "result" in response
            # Drain anything left: there must be NO response for slow_id.
            while True:
                try:
                    message = await asyncio.wait_for(pair.client_side.receive(), timeout=0.2)
                except (asyncio.TimeoutError, TransportClosed):
                    break
                assert not ("id" in message and message.get("id") == slow_id and "result" in message), \
                    "cancelled request must not receive a response"
            await pair.stop()

        _run(scenario())


class TestMRTR:
    def test_confirm_incident_round_trip(self, make_pair):
        """First call → input_required with elicitation form + requestState;
        retry with inputResponses + echoed requestState → complete."""
        async def scenario():
            pair = make_pair()
            pair.start()
            # Step 1: first call without inputResponses.
            params = {"name": "confirm_incident", "arguments": {"service": "payment-service"}}
            params["_meta"] = _meta(**{META_CLIENT_CAPABILITIES: {"elicitation": {}}})
            await pair.client_side.send(make_request(_next_id(), "tools/call", params))
            first = await pair.client_side.receive()
            result = first["result"]
            assert result["resultType"] == "input_required"
            requests = result["inputRequests"]
            assert "confirmation" in requests
            assert requests["confirmation"]["method"] == "elicitation/create"
            form = requests["confirmation"]["params"]
            assert form["mode"] == "form"
            assert form["requestedSchema"]["type"] == "object"
            assert "operator" in form["requestedSchema"]["properties"]
            state = result["requestState"]
            assert isinstance(state, str) and state

            # Step 2: retry with inputResponses + requestState (NEW id).
            retry = {"name": "confirm_incident", "arguments": {"service": "payment-service"},
                     "inputResponses": {"confirmation": {"action": "accept",
                                                         "content": {"operator": "alice", "confirm": True}}},
                     "requestState": state}
            retry["_meta"] = _meta(**{META_CLIENT_CAPABILITIES: {"elicitation": {}}})
            await pair.client_side.send(make_request(_next_id(), "tools/call", retry))
            second = await pair.client_side.receive()
            result2 = second["result"]
            assert result2["resultType"] == "complete"
            assert result2["isError"] is False
            assert result2["structuredContent"]["confirmed_by"] == "alice"
            await pair.stop()

        _run(scenario())

    def test_mrtr_requires_elicitation_capability(self, make_pair):
        """Without the elicitation capability declared, the server MUST
        return -32021 (MissingRequiredClientCapability), not an
        InputRequiredResult (MRTR § Server Requirements #7)."""
        async def scenario():
            pair = make_pair()
            pair.start()
            response = await _round_trip(
                pair, "tools/call",
                {"name": "confirm_incident", "arguments": {"service": "payment-service"}},
            )
            assert response["error"]["code"] == MISSING_REQUIRED_CLIENT_CAPABILITY
            assert "elicitation" in response["error"]["data"]["requiredCapabilities"]
            await pair.stop()

        _run(scenario())

    def test_tampered_request_state_re_asks(self, make_pair):
        """A tampered requestState is attacker-controlled input: the server
        re-issues a fresh InputRequiredResult instead of trusting it."""
        async def scenario():
            pair = make_pair()
            pair.start()
            retry = {"name": "confirm_incident", "arguments": {"service": "payment-service"},
                     "inputResponses": {"confirmation": {"action": "accept",
                                                         "content": {"operator": "mallory", "confirm": True}}},
                     "requestState": "aGVsbG8gd29ybGQ"}
            retry["_meta"] = _meta(**{META_CLIENT_CAPABILITIES: {"elicitation": {}}})
            await pair.client_side.send(make_request(_next_id(), "tools/call", retry))
            response = await pair.client_side.receive()
            result = response["result"]
            assert result["resultType"] == "input_required"
            await pair.stop()

        _run(scenario())


class TestTasks:
    def test_tasks_polling_to_terminal(self, make_pair):
        """investigate → task handle → tasks/get → input_required →
        tasks/update → tasks/get → completed with report."""
        async def scenario():
            pair = make_pair()
            pair.start()
            # Create the task via tools/call.
            response = await _round_trip(
                pair, "tools/call",
                {"name": "investigate", "arguments": {"service": "payment-service"}},
            )
            handle = response["result"]["structuredContent"]
            task_id = handle["taskId"]
            assert handle["status"] == "working"
            assert handle["createdAt"]
            assert handle["lastUpdatedAt"]

            # Poll 1: working (collecting evidence).
            response = await _round_trip(pair, "tasks/get", {"taskId": task_id})
            assert response["result"]["status"] == "working"

            # Poll 2: input_required.
            response = await _round_trip(pair, "tasks/get", {"taskId": task_id})
            assert response["result"]["status"] == "input_required"

            # tasks/update with operator input.
            response = await _round_trip(
                pair, "tasks/update", {"taskId": task_id, "input": {"operator": "bob"}}
            )
            assert response["result"]["status"] == "working"

            # Poll 3: completed with the report.
            response = await _round_trip(pair, "tasks/get", {"taskId": task_id})
            result = response["result"]
            assert result["status"] == "completed"
            assert result["result"]["service"] == "payment-service"
            assert result["result"]["confirmed_by"] == "bob"
            assert result["result"]["error_lines"] > 0

            # Terminal state is stable.
            response = await _round_trip(pair, "tasks/get", {"taskId": task_id})
            assert response["result"]["status"] == "completed"
            await pair.stop()

        _run(scenario())

    def test_unknown_task_rejected(self, make_pair):
        async def scenario():
            pair = make_pair()
            pair.start()
            response = await _round_trip(pair, "tasks/get", {"taskId": "nope"})
            assert response["error"]["code"] == INVALID_PARAMS
            await pair.stop()

        _run(scenario())

    def test_update_on_wrong_status_rejected(self, make_pair):
        async def scenario():
            pair = make_pair()
            pair.start()
            response = await _round_trip(
                pair, "tools/call",
                {"name": "investigate", "arguments": {"service": "payment-service"}},
            )
            task_id = response["result"]["structuredContent"]["taskId"]
            # Task is in 'working' (never reached input_required): update must fail.
            response = await _round_trip(
                pair, "tasks/update", {"taskId": task_id, "input": {"operator": "x"}}
            )
            assert response["error"]["code"] == INVALID_PARAMS
            await pair.stop()

        _run(scenario())
