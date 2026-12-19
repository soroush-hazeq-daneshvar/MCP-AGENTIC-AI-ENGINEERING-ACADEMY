"""Legacy-era server tests: initialize handshake, dual-mode, notifications/initialized.

The dual-era contract (basic/versioning.mdx § Backward Compatibility,
revision 2026-07-28): a dual-era server selects its behavior from how the
client opens — an ``initialize`` request selects legacy semantics scoped to
the connection; anything else is served statelessly per 2026-07-28.
"""

from __future__ import annotations

import asyncio

from raw_mcp.protocol import (
    LATEST_PROTOCOL_VERSION,
    LEGACY_PROTOCOL_VERSION,
    META_CLIENT_CAPABILITIES,
    META_PROTOCOL_VERSION,
    METHOD_NOT_FOUND,
    make_request,
)

_counter = 0


def _next_id() -> int:
    global _counter
    _counter += 1
    return _counter


def _meta(**overrides) -> dict:
    base = {
        META_PROTOCOL_VERSION: LATEST_PROTOCOL_VERSION,
        META_CLIENT_CAPABILITIES: {},
    }
    base.update(overrides)
    return base


async def _round_trip(pair, method: str, params: dict | None = None, **meta_overrides):
    params = dict(params or {})
    params["_meta"] = _meta(**meta_overrides)
    await pair.client_side.send(make_request(_next_id(), method, params))
    return await pair.client_side.receive()


def _run(coro):
    return asyncio.run(coro)


class TestInitializeHandshake:
    def test_initialize_returns_legacy_shape(self, make_pair):
        """initialize → 2025-11-25 InitializeResult: protocolVersion,
        capabilities, serverInfo at the TOP level, instructions — and NO
        resultType (2025-11-25 did not have it; clients treat absent as
        "complete")."""
        async def scenario():
            pair = make_pair()
            pair.start()
            params = {
                "protocolVersion": LEGACY_PROTOCOL_VERSION,
                "capabilities": {},
                "clientInfo": {"name": "legacy-client", "version": "1.0"},
            }
            await pair.client_side.send(make_request(_next_id(), "initialize", params))
            response = await pair.client_side.receive()
            result = response["result"]
            assert result["protocolVersion"] == LEGACY_PROTOCOL_VERSION
            assert "capabilities" in result
            assert result["serverInfo"]["name"] == "raw-mcp-server"
            assert "instructions" in result
            assert "resultType" not in result  # legacy shape!
            assert "ttlMs" not in result
            assert "cacheScope" not in result
            await pair.stop()

        _run(scenario())

    def test_notifications_initialized_accepted(self, make_pair):
        """After initialize, the client sends notifications/initialized; the
        server must not respond to a notification."""
        async def scenario():
            pair = make_pair()
            pair.start()
            await pair.client_side.send(
                make_request(
                    _next_id(), "initialize",
                    {"protocolVersion": LEGACY_PROTOCOL_VERSION, "capabilities": {},
                     "clientInfo": {"name": "c", "version": "1"}},
                )
            )
            await pair.client_side.receive()  # initialize result
            await pair.client_side.send(
                {"jsonrpc": "2.0", "method": "notifications/initialized"}
            )
            # The server must not respond; prove it by issuing a follow-up
            # request and checking the FIRST response we get is for it.
            await pair.client_side.send(
                make_request(_next_id(), "tools/list", {})  # no _meta: legacy era
            )
            response = await pair.client_side.receive()
            assert response["result"]["tools"]
            await pair.stop()

        _run(scenario())

    def test_legacy_tools_call_without_meta(self, make_pair):
        """After initialize, tools/call works with NO _meta (legacy era),
        and the result omits resultType (2025-11-25 shape)."""
        async def scenario():
            pair = make_pair()
            pair.start()
            await pair.client_side.send(
                make_request(
                    _next_id(), "initialize",
                    {"protocolVersion": LEGACY_PROTOCOL_VERSION, "capabilities": {},
                     "clientInfo": {"name": "c", "version": "1"}},
                )
            )
            await pair.client_side.receive()
            await pair.client_side.send(
                make_request(
                    _next_id(), "tools/call",
                    {"name": "service_status", "arguments": {}},
                )
            )
            response = await pair.client_side.receive()
            result = response["result"]
            assert result["structuredContent"]["services"]
            assert "resultType" not in result
            assert "isError" not in result or result["isError"] is False
            await pair.stop()

        _run(scenario())

    def test_initialize_with_unknown_version_negotiates_down(self, make_pair):
        """A legacy client asking for an unknown version gets the server's
        legacy version in the result (2025-11-25 negotiation: the server
        responds with a version it supports)."""
        async def scenario():
            pair = make_pair()
            pair.start()
            await pair.client_side.send(
                make_request(
                    _next_id(), "initialize",
                    {"protocolVersion": "2024-11-05", "capabilities": {},
                     "clientInfo": {"name": "c", "version": "1"}},
                )
            )
            response = await pair.client_side.receive()
            assert response["result"]["protocolVersion"] == LEGACY_PROTOCOL_VERSION
            await pair.stop()

        _run(scenario())


class TestDualMode:
    def test_same_server_answers_both_eras(self, make_pair):
        """One server instance serves a modern connection (discover with
        _meta) and a legacy connection (initialize) — concurrently."""
        async def scenario():
            pair = make_pair()
            pair.start()
            # Modern client: discover.
            modern_response = await _round_trip(pair, "server/discover")
            assert modern_response["result"]["supportedVersions"]
            # Legacy client on a SECOND connection (fresh in-memory pair side).
            legacy_client, legacy_server_side = None, None
            from raw_mcp.transport import create_in_memory_pair

            legacy_client, legacy_server_side = create_in_memory_pair()
            serve_task = asyncio.get_running_loop().create_task(
                pair.server.serve(legacy_server_side)
            )
            await legacy_client.send(
                make_request(
                    100, "initialize",
                    {"protocolVersion": LEGACY_PROTOCOL_VERSION, "capabilities": {},
                     "clientInfo": {"name": "legacy", "version": "1"}},
                )
            )
            legacy_response = await legacy_client.receive()
            assert legacy_response["result"]["protocolVersion"] == LEGACY_PROTOCOL_VERSION
            # The modern connection still works.
            modern_again = await _round_trip(pair, "tools/list")
            assert modern_again["result"]["tools"]
            await legacy_client.close()
            serve_task.cancel()
            await pair.stop()

        _run(scenario())

    def test_legacy_connection_still_works_for_known_methods(self, make_pair):
        """After initialize, the connection stays in legacy mode (sticky
        era) and continues to answer methods that existed in 2025-11-25."""
        async def scenario():
            pair = make_pair()
            pair.start()
            await pair.client_side.send(
                make_request(
                    _next_id(), "initialize",
                    {"protocolVersion": LEGACY_PROTOCOL_VERSION, "capabilities": {},
                     "clientInfo": {"name": "c", "version": "1"}},
                )
            )
            await pair.client_side.receive()
            # tools/list exists in both eras and works without _meta.
            await pair.client_side.send(
                make_request(_next_id(), "tools/list", {})
            )
            response = await pair.client_side.receive()
            assert response["result"]["tools"]
            # The result carries the legacy shape (no resultType).
            assert "resultType" not in response["result"]
            await pair.stop()

        _run(scenario())

    def test_modern_first_request_without_initialize(self, make_pair):
        """A modern client can invoke any RPC inline (no discover, no
        initialize) — per-request _meta is all the server needs."""
        async def scenario():
            pair = make_pair()
            pair.start()
            response = await _round_trip(pair, "tools/list")
            assert response["result"]["resultType"] == "complete"
            await pair.stop()

        _run(scenario())
