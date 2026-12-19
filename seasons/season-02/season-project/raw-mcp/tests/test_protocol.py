"""Envelope validation tests: _meta, resultType, -32022, error taxonomy.

Covers raw_mcp/protocol.py — the models that guard the wire boundary.
"""

from __future__ import annotations

import asyncio
import json

import pytest

from raw_mcp.protocol import (
    HEADER_MISMATCH,
    INVALID_PARAMS,
    INVALID_REQUEST,
    JSONRPC_VERSION,
    LATEST_PROTOCOL_VERSION,
    LEGACY_PROTOCOL_VERSION,
    METHOD_NOT_FOUND,
    MCPError,
    META_CLIENT_CAPABILITIES,
    META_PROTOCOL_VERSION,
    PARSE_ERROR,
    UNSUPPORTED_PROTOCOL_VERSION,
    CallToolResult,
    ClientCapabilities,
    DiscoverResult,
    Implementation,
    InputRequiredResult,
    InputRequest,
    JSONRPCErrorResponse,
    JSONRPCNotification,
    JSONRPCRequest,
    JSONRPCResultResponse,
    RequestMeta,
    Result,
    ServerCapabilities,
    TaskHandle,
    TextContent,
    make_request,
    missing_client_capability,
    parse_jsonrpc_message,
    parse_jsonrpc_text,
    server_info_meta,
    unsupported_protocol_version,
)


def _meta(**overrides) -> dict:
    base = {
        META_PROTOCOL_VERSION: LATEST_PROTOCOL_VERSION,
        META_CLIENT_CAPABILITIES: {},
    }
    base.update(overrides)
    return base


# ---------------------------------------------------------------------------
# _meta validation (basic/index.mdx § Per-request protocol fields)
# ---------------------------------------------------------------------------


class TestRequestMetaValidation:
    def test_valid_meta_passes(self):
        meta = RequestMeta.from_params({"_meta": _meta()})
        assert meta.protocol_version == LATEST_PROTOCOL_VERSION
        assert meta.client_capabilities.client_capabilities if hasattr(meta.client_capabilities, "client_capabilities") else True

    def test_missing_protocol_version_rejected(self):
        with pytest.raises(MCPError) as excinfo:
            RequestMeta.from_params({"_meta": {META_CLIENT_CAPABILITIES: {}}})
        assert excinfo.value.code == INVALID_PARAMS

    def test_missing_client_capabilities_rejected(self):
        with pytest.raises(MCPError) as excinfo:
            RequestMeta.from_params({"_meta": {META_PROTOCOL_VERSION: LATEST_PROTOCOL_VERSION}})
        assert excinfo.value.code == INVALID_PARAMS

    def test_missing_meta_entirely_rejected(self):
        with pytest.raises(MCPError) as excinfo:
            RequestMeta.from_params({})
        assert excinfo.value.code == INVALID_PARAMS

    def test_invalid_log_level_rejected(self):
        with pytest.raises(MCPError) as excinfo:
            RequestMeta.from_params({"_meta": _meta(**{"io.modelcontextprotocol/logLevel": "verbose"})})
        assert excinfo.value.code == INVALID_PARAMS

    def test_valid_log_level_accepted(self):
        meta = RequestMeta.from_params({"_meta": _meta(**{"io.modelcontextprotocol/logLevel": "info"})})
        assert meta.log_level == "info"

    def test_progress_token_string_and_int_accepted(self):
        meta = RequestMeta.from_params({"_meta": _meta(progressToken="tok-1")})
        assert meta.progress_token == "tok-1"
        meta = RequestMeta.from_params({"_meta": _meta(progressToken=42)})
        assert meta.progress_token == 42

    def test_progress_token_bool_rejected(self):
        with pytest.raises(MCPError) as excinfo:
            RequestMeta.from_params({"_meta": _meta(progressToken=True)})
        assert excinfo.value.code == INVALID_PARAMS

    def test_client_info_parsed_when_present(self):
        meta = RequestMeta.from_params(
            {"_meta": _meta(**{"io.modelcontextprotocol/clientInfo": {"name": "c", "version": "1"}})}
        )
        assert meta.client_info is not None
        assert meta.client_info.name == "c"


# ---------------------------------------------------------------------------
# Result models: resultType required (basic/index.mdx § ResultType)
# ---------------------------------------------------------------------------


class TestResultType:
    def test_result_defaults_to_complete(self):
        result = Result()
        data = result.model_dump()
        assert data["resultType"] == "complete"

    def test_call_tool_result_carries_result_type(self):
        result = CallToolResult(content=[TextContent(text="hi")], structuredContent={"a": 1})
        data = result.model_dump(mode="json", exclude_none=True)
        assert data["resultType"] == "complete"
        assert data["content"][0]["type"] == "text"
        assert data["structuredContent"] == {"a": 1}

    def test_input_required_result_has_input_required_type(self):
        request = InputRequest(method="elicitation/create", params={"message": "m"})
        result = InputRequiredResult(
            inputRequests={"k": request.model_dump(mode="json")},
            requestState="opaque",
        )
        data = result.model_dump(mode="json", exclude_none=True)
        assert data["resultType"] == "input_required"
        assert data["requestState"] == "opaque"
        assert data["inputRequests"]["k"]["method"] == "elicitation/create"

    def test_discover_result_round_trips(self):
        result = DiscoverResult(
            supportedVersions=[LATEST_PROTOCOL_VERSION, LEGACY_PROTOCOL_VERSION],
            capabilities=ServerCapabilities(tools={}),
            instructions="hello",
            ttlMs=3600000,
            cacheScope="public",
            _meta=server_info_meta("s", "1.0"),
        )
        data = result.model_dump(mode="json", exclude_none=True)
        assert data["supportedVersions"] == [LATEST_PROTOCOL_VERSION, LEGACY_PROTOCOL_VERSION]
        assert data["ttlMs"] == 3600000
        assert data["cacheScope"] == "public"
        assert data["_meta"]["io.modelcontextprotocol/serverInfo"]["name"] == "s"

    def test_task_handle_requires_task_fields(self):
        with pytest.raises(Exception):
            TaskHandle()  # missing everything
        handle = TaskHandle(taskId="t-1", status="working", createdAt="x", lastUpdatedAt="y")
        assert handle.status == "working"


# ---------------------------------------------------------------------------
# -32022 shape (basic/versioning.mdx § Protocol Version Negotiation)
# ---------------------------------------------------------------------------


class TestUnsupportedProtocolVersion:
    def test_error_shape(self):
        error = unsupported_protocol_version("1900-01-01", [LATEST_PROTOCOL_VERSION])
        data = error.to_dict()
        assert data["code"] == UNSUPPORTED_PROTOCOL_VERSION
        assert data["data"]["requested"] == "1900-01-01"
        assert data["data"]["supported"] == [LATEST_PROTOCOL_VERSION]

    def test_error_response_serialization(self):
        error = unsupported_protocol_version("1999-09-09", ["a", "b"])
        response = error.to_response(7)
        assert response["jsonrpc"] == JSONRPC_VERSION
        assert response["id"] == 7
        assert response["error"]["data"]["requested"] == "1999-09-09"
        assert response["error"]["data"]["supported"] == ["a", "b"]

    def test_missing_client_capability_shape(self):
        error = missing_client_capability({"elicitation": {}})
        data = error.to_dict()
        assert data["data"]["requiredCapabilities"] == {"elicitation": {}}


# ---------------------------------------------------------------------------
# Error taxonomy (basic/index.mdx § Error Codes)
# ---------------------------------------------------------------------------


class TestErrorTaxonomy:
    def test_jsonrpc_standard_codes(self):
        assert PARSE_ERROR == -32700
        assert INVALID_REQUEST == -32600
        assert METHOD_NOT_FOUND == -32601
        assert INVALID_PARAMS == -32602

    def test_mcp_reserved_codes(self):
        assert HEADER_MISMATCH == -32020
        assert UNSUPPORTED_PROTOCOL_VERSION == -32022

    def test_error_without_data_omits_field(self):
        error = MCPError(INVALID_PARAMS, "no data")
        assert "data" not in error.to_dict()


# ---------------------------------------------------------------------------
# Envelope classification (basic/index.mdx § Messages)
# ---------------------------------------------------------------------------


class TestEnvelopeParsing:
    def test_request_classified(self):
        msg = make_request(1, "tools/list", {"_meta": _meta()})
        parsed = parse_jsonrpc_message(msg)
        assert isinstance(parsed, JSONRPCRequest)
        assert parsed.id == 1

    def test_notification_classified(self):
        msg = {"jsonrpc": JSONRPC_VERSION, "method": "notifications/initialized"}
        parsed = parse_jsonrpc_message(msg)
        assert isinstance(parsed, JSONRPCNotification)

    def test_result_response_classified(self):
        parsed = parse_jsonrpc_message(
            {"jsonrpc": JSONRPC_VERSION, "id": 2, "result": {"resultType": "complete"}}
        )
        assert isinstance(parsed, JSONRPCResultResponse)

    def test_error_response_classified(self):
        parsed = parse_jsonrpc_message(
            {"jsonrpc": JSONRPC_VERSION, "id": 3, "error": {"code": -32601, "message": "x"}}
        )
        assert isinstance(parsed, JSONRPCErrorResponse)

    def test_null_request_id_rejected(self):
        with pytest.raises(MCPError) as excinfo:
            parse_jsonrpc_message(
                {"jsonrpc": JSONRPC_VERSION, "id": None, "method": "tools/list"}
            )
        assert excinfo.value.code == INVALID_REQUEST

    def test_wrong_jsonrpc_version_rejected(self):
        with pytest.raises(MCPError):
            parse_jsonrpc_message({"jsonrpc": "1.0", "id": 1, "method": "x"})

    def test_non_dict_rejected(self):
        with pytest.raises(MCPError) as excinfo:
            parse_jsonrpc_message([1, 2, 3])
        assert excinfo.value.code == INVALID_REQUEST

    def test_parse_jsonrpc_text_invalid_json(self):
        with pytest.raises(MCPError) as excinfo:
            parse_jsonrpc_text("{not valid json")
        assert excinfo.value.code == PARSE_ERROR

    def test_parse_jsonrpc_text_valid(self):
        parsed = parse_jsonrpc_text(json.dumps({"jsonrpc": "2.0", "id": 1, "method": "m", "params": {}}))
        assert isinstance(parsed, JSONRPCRequest)

    def test_notification_with_id_is_request(self):
        # A "notification" that carries an id is a request (spec: the id
        # field's presence is what distinguishes them).
        parsed = parse_jsonrpc_message(
            {"jsonrpc": JSONRPC_VERSION, "id": 5, "method": "notifications/initialized"}
        )
        assert isinstance(parsed, JSONRPCRequest)

    def test_response_without_id_rejected(self):
        with pytest.raises(MCPError):
            parse_jsonrpc_message({"jsonrpc": JSONRPC_VERSION, "result": {}})

    def test_message_with_neither_result_error_nor_method_rejected(self):
        with pytest.raises(MCPError):
            parse_jsonrpc_message({"jsonrpc": JSONRPC_VERSION, "id": 1})
