"""Raw MCP — a from-scratch MCP server + client pair (Season 02 project).

No MCP SDKs are used anywhere in this package: every JSON-RPC envelope,
``_meta`` key, result shape, and error code is defined in
:mod:`raw_mcp.protocol` and was verified against the official MCP
specification revision ``2026-07-28`` (with legacy ``2025-11-25``
``initialize`` interop).

Module map::

    protocol.py      wire models: envelopes, _meta, results, errors, tasks
    transport.py     Transport ABC + InMemoryTransport pair + StdioTransport
    http_transport.py Streamable HTTP (asyncio server + httpx client)
    server.py       RawMCPServer: dual-era dispatch, tools, resources, prompts
    client.py       RawMCPClient: pending table, _meta injection, MRTR
    schemas.py      pydantic models for tool args/results
    cli.py          raw-mcp-server / raw-mcp-client entry points
"""

__version__ = "0.1.0"

from raw_mcp.protocol import (  # noqa: F401  (re-exported for convenience)
    LATEST_PROTOCOL_VERSION,
    LEGACY_PROTOCOL_VERSION,
    MCPError,
)
