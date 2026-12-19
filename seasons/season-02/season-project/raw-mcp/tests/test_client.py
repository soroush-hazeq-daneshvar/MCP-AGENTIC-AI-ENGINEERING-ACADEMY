"""Client tests: pending-table correlation, _meta injection, MRTR callback,
and the stdio subprocess smoke test (fully local: pipes only, no network).
"""

from __future__ import annotations

import asyncio
import sys
from pathlib import Path

import pytest

from raw_mcp.client import InputRequiredError, RawMCPClient
from raw_mcp.protocol import (
    LATEST_PROTOCOL_VERSION,
    MCPError,
    META_CLIENT_CAPABILITIES,
    META_PROTOCOL_VERSION,
    make_request,
)
from raw_mcp.transport import InMemoryTransport, StdioTransport, create_in_memory_pair


def _run(coro):
    return asyncio.run(coro)


class _ScriptedServer:
    """A minimal scripted peer for exercising the client's machinery.

    It records every incoming message and replies with canned responses in
    whatever order the test chooses — the point is to drive the client's
    pending-request table, not to be a real server.
    """

    def __init__(self) -> None:
        self.client_side, self.server_side = create_in_memory_pair()
        self.received: list[dict] = []
        self._task: asyncio.Task | None = None

    def start(self) -> None:
        self._task = asyncio.get_running_loop().create_task(self._loop())

    async def _loop(self) -> None:
        from raw_mcp.transport import TransportClosed

        try:
            while True:
                message = await self.server_side.receive()
                self.received.append(message)
        except TransportClosed:
            pass

    async def reply(self, response: dict) -> None:
        """Send a response TO the client (from the server side of the pair)."""
        await self.server_side.send(response)

    async def stop(self) -> None:
        await self.client_side.close()
        if self._task:
            self._task.cancel()
            try:
                await self._task
            except (asyncio.CancelledError, Exception):
                pass


def _discover_result(request_id, versions=(LATEST_PROTOCOL_VERSION,)):
    return {
        "jsonrpc": "2.0",
        "id": request_id,
        "result": {
            "resultType": "complete",
            "supportedVersions": list(versions),
            "capabilities": {"tools": {}},
            "_meta": {"io.modelcontextprotocol/serverInfo": {"name": "s", "version": "1"}},
        },
    }


class TestPendingTable:
    def test_out_of_order_responses(self):
        """Two requests in flight; the scripted server answers the second
        one FIRST. The client must resolve both correctly (the pending table
        correlates by id, not by arrival order)."""
        async def scenario():
            scripted = _ScriptedServer()
            scripted.start()
            client = RawMCPClient(scripted.client_side)
            client._reader_task = asyncio.get_running_loop().create_task(client._read_loop())
            client.era = "modern"

            fut1 = client._register(1)
            fut2 = client._register(2)
            await scripted.client_side.send(make_request(1, "tools/list", {"_meta": {META_PROTOCOL_VERSION: LATEST_PROTOCOL_VERSION, META_CLIENT_CAPABILITIES: {}}}))
            await scripted.client_side.send(make_request(2, "tools/list", {"_meta": {META_PROTOCOL_VERSION: LATEST_PROTOCOL_VERSION, META_CLIENT_CAPABILITIES: {}}}))
            # Answer id=2 first, then id=1.
            await scripted.reply({"jsonrpc": "2.0", "id": 2, "result": {"resultType": "complete", "tools": [{"name": "second"}]}})
            await scripted.reply({"jsonrpc": "2.0", "id": 1, "result": {"resultType": "complete", "tools": [{"name": "first"}]}})
            r2 = await fut2
            r1 = await fut1
            assert r2["result"]["tools"][0]["name"] == "second"
            assert r1["result"]["tools"][0]["name"] == "first"
            await scripted.stop()

        _run(scenario())

    def test_response_for_unknown_id_ignored(self):
        """A response whose id matches no pending request is dropped, not
        crashed on."""
        async def scenario():
            scripted = _ScriptedServer()
            scripted.start()
            client = RawMCPClient(scripted.client_side)
            client._reader_task = asyncio.get_running_loop().create_task(client._read_loop())
            client.era = "modern"
            await scripted.reply({"jsonrpc": "2.0", "id": 999, "result": {"resultType": "complete"}})
            await asyncio.sleep(0.05)
            assert not client._pending
            await scripted.stop()

        _run(scenario())


class TestMetaInjection:
    def test_every_request_carries_meta(self):
        """Every modern request must carry protocolVersion + clientCapabilities
        (+ clientInfo) in params._meta (basic/index.mdx)."""
        async def scenario():
            scripted = _ScriptedServer()
            scripted.start()
            client = RawMCPClient(scripted.client_side)
            client._reader_task = asyncio.get_running_loop().create_task(client._read_loop())
            client.era = "modern"

            async def answer_with_echo():
                await asyncio.sleep(0.02)
                for msg in list(scripted.received):
                    if "id" in msg:
                        await scripted.reply(
                            {"jsonrpc": "2.0", "id": msg["id"], "result": {"resultType": "complete"}}
                        )
                        break

            task = asyncio.get_running_loop().create_task(answer_with_echo())
            await client.request("tools/list")
            await task
            sent = scripted.received[0]
            meta = sent["params"]["_meta"]
            assert meta[META_PROTOCOL_VERSION] == LATEST_PROTOCOL_VERSION
            assert META_CLIENT_CAPABILITIES in meta
            assert meta["io.modelcontextprotocol/clientInfo"]["name"] == "raw-mcp-client"
            await scripted.stop()

        _run(scenario())

    def test_legacy_requests_have_no_meta(self):
        """In legacy era, params pass through without _meta injection."""
        async def scenario():
            scripted = _ScriptedServer()
            scripted.start()
            client = RawMCPClient(scripted.client_side)
            client._reader_task = asyncio.get_running_loop().create_task(client._read_loop())
            client.era = "legacy"

            async def answer():
                await asyncio.sleep(0.02)
                for msg in list(scripted.received):
                    if "id" in msg:
                        await scripted.reply(
                            {"jsonrpc": "2.0", "id": msg["id"], "result": {}}
                        )
                        break

            task = asyncio.get_running_loop().create_task(answer())
            await client.request("tools/list", {"cursor": None})
            await task
            sent = scripted.received[0]
            assert "_meta" not in sent["params"]
            assert sent["params"]["cursor"] is None
            await scripted.stop()

        _run(scenario())


class TestMRTRCallback:
    def test_call_tool_surfaces_input_and_retries(self):
        """call_tool with an on_input callback: first response is
        input_required → callback receives inputRequests → retry carries
        inputResponses + echoed requestState + a NEW id."""
        async def scenario():
            scripted = _ScriptedServer()
            scripted.start()
            client = RawMCPClient(scripted.client_side)
            client._reader_task = asyncio.get_running_loop().create_task(client._read_loop())
            client.era = "modern"

            async def server_playbook():
                # Wait for the first tools/call.
                while not any(m.get("method") == "tools/call" for m in scripted.received):
                    await asyncio.sleep(0.01)
                first = next(m for m in scripted.received if m.get("method") == "tools/call")
                await scripted.reply({
                    "jsonrpc": "2.0", "id": first["id"],
                    "result": {
                        "resultType": "input_required",
                        "inputRequests": {"confirmation": {"method": "elicitation/create", "params": {"message": "confirm?"}}},
                        "requestState": "sealed-state",
                    },
                })
                # Wait for the retry (a second tools/call with a different id).
                while True:
                    calls = [m for m in scripted.received if m.get("method") == "tools/call"]
                    if len(calls) >= 2:
                        break
                    await asyncio.sleep(0.01)
                retry = calls[1]
                assert retry["id"] != first["id"], "retry MUST use a new JSON-RPC id"
                assert retry["params"]["inputResponses"]["confirmation"]["action"] == "accept"
                assert retry["params"]["requestState"] == "sealed-state"
                await scripted.reply({
                    "jsonrpc": "2.0", "id": retry["id"],
                    "result": {"resultType": "complete", "content": [], "isError": False},
                })

            playbook = asyncio.get_running_loop().create_task(server_playbook())
            seen_requests: dict = {}

            def on_input(requests: dict) -> dict:
                seen_requests.update(requests)
                return {"confirmation": {"action": "accept", "content": {"operator": "alice"}}}

            response = await client.call_tool(
                "confirm_incident", {"service": "payment-service"}, on_input=on_input
            )
            await playbook
            assert response["result"]["resultType"] == "complete"
            assert seen_requests["confirmation"]["params"]["message"] == "confirm?"
            await scripted.stop()

        _run(scenario())

    def test_input_required_without_callback_raises(self):
        async def scenario():
            scripted = _ScriptedServer()
            scripted.start()
            client = RawMCPClient(scripted.client_side)
            client._reader_task = asyncio.get_running_loop().create_task(client._read_loop())
            client.era = "modern"

            async def server_playbook():
                while not any(m.get("method") == "tools/call" for m in scripted.received):
                    await asyncio.sleep(0.01)
                first = next(m for m in scripted.received if m.get("method") == "tools/call")
                await scripted.reply({
                    "jsonrpc": "2.0", "id": first["id"],
                    "result": {"resultType": "input_required", "inputRequests": {"x": {"method": "elicitation/create", "params": {}}}},
                })

            playbook = asyncio.get_running_loop().create_task(server_playbook())
            with pytest.raises(InputRequiredError):
                await client.call_tool("confirm_incident", {"service": "s"})
            await playbook
            await scripted.stop()

        _run(scenario())


class TestEraDetection:
    def test_discover_result_selects_modern(self):
        async def scenario():
            scripted = _ScriptedServer()
            scripted.start()

            async def playbook():
                while not any(m.get("method") == "server/discover" for m in scripted.received):
                    await asyncio.sleep(0.01)
                probe = next(m for m in scripted.received if m.get("method") == "server/discover")
                await scripted.reply(_discover_result(probe["id"]))

            task = asyncio.get_running_loop().create_task(playbook())
            client = RawMCPClient(scripted.client_side)
            await client.connect()
            await task
            assert client.era == "modern"
            await scripted.stop()

        _run(scenario())

    def test_legacy_fallback_on_error(self):
        """A legacy server rejects the discover probe with an
        implementation-defined error (-32601); the client falls back to
        initialize + notifications/initialized."""
        async def scenario():
            scripted = _ScriptedServer()
            scripted.start()

            async def playbook():
                # Answer the discover probe with -32601 (legacy behavior).
                while not any(m.get("method") == "server/discover" for m in scripted.received):
                    await asyncio.sleep(0.01)
                probe = next(m for m in scripted.received if m.get("method") == "server/discover")
                await scripted.reply({
                    "jsonrpc": "2.0", "id": probe["id"],
                    "error": {"code": -32601, "message": "unknown method"},
                })
                # Answer the initialize.
                while not any(m.get("method") == "initialize" for m in scripted.received):
                    await asyncio.sleep(0.01)
                init = next(m for m in scripted.received if m.get("method") == "initialize")
                await scripted.reply({
                    "jsonrpc": "2.0", "id": init["id"],
                    "result": {"protocolVersion": "2025-11-25", "capabilities": {},
                               "serverInfo": {"name": "s", "version": "1"}},
                })

            task = asyncio.get_running_loop().create_task(playbook())
            client = RawMCPClient(scripted.client_side)
            await client.connect()
            await task
            assert client.era == "legacy"
            # Give the scripted server's reader loop a beat to consume the
            # notifications/initialized message the client sent after initialize.
            await asyncio.sleep(0.05)
            assert any(m.get("method") == "notifications/initialized" for m in scripted.received)
            await scripted.stop()

        _run(scenario())

    def test_unsupported_version_retry(self):
        """-32022 on the probe → pick a version from data.supported and
        retry the probe with it (modern era)."""
        async def scenario():
            scripted = _ScriptedServer()
            scripted.start()

            async def playbook():
                while not any(m.get("method") == "server/discover" for m in scripted.received):
                    await asyncio.sleep(0.01)
                probe = next(m for m in scripted.received if m.get("method") == "server/discover")
                await scripted.reply({
                    "jsonrpc": "2.0", "id": probe["id"],
                    "error": {"code": -32022, "message": "unsupported",
                              "data": {"supported": ["2026-07-28"], "requested": probe["params"]["_meta"][META_PROTOCOL_VERSION]}},
                })
                # The retry: answer with a discover result.
                while True:
                    probes = [m for m in scripted.received if m.get("method") == "server/discover"]
                    if len(probes) >= 2:
                        break
                    await asyncio.sleep(0.01)
                await scripted.reply(_discover_result(probes[1]["id"]))

            task = asyncio.get_running_loop().create_task(playbook())
            client = RawMCPClient(scripted.client_side, protocol_version="2099-01-01")
            await client.connect()
            await task
            assert client.era == "modern"
            assert client.protocol_version == "2026-07-28"
            await scripted.stop()

        _run(scenario())


class TestStdioSmoke:
    def test_stdio_subprocess_round_trip(self, sample_data):
        """End-to-end over real pipes: spawn the server as a subprocess,
        connect (era detection), call a tool, close. Fully local."""

        async def scenario():
            command = [
                sys.executable, "-m", "raw_mcp", "server",
                "--transport", "stdio", "--data-dir", str(sample_data),
            ]
            transport = StdioTransport(command=command)
            await transport.start()
            client = RawMCPClient(transport)
            try:
                await client.connect()
                assert client.era == "modern"
                response = await client.request(
                    "tools/call",
                    {"name": "service_status", "arguments": {}},
                )
                services = response["result"]["structuredContent"]["services"]
                assert any(s["name"] == "payment-service" for s in services)
            finally:
                await client.close()

        _run(scenario())
