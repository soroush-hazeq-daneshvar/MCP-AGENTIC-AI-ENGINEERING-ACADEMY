"""linux-ops-mcp — the Season 03 evolution of the Season 02 raw-mcp server.

Season 02 (``seasons/season-02/season-project/raw-mcp/``) built an MCP server
by hand: JSON-RPC envelopes, a dispatch table, per-method handlers, manual
schema publication. This package is the *same fleet-ops surface* rebuilt on
the official Python SDK (``mcp`` 2.4.0): the decorators are those hand-written
handlers, compiled.
"""

from __future__ import annotations

__version__ = "0.1.0"

__all__ = ["__version__"]
