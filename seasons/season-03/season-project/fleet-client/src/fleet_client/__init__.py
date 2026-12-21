"""fleet-client — one client, a fleet of MCP servers.

Season 02 built a raw client (pending-request table, era detection) by
hand. This package is its Season 03 evolution on the official SDK: one
``Client`` per server, a namespaced tool registry, a rule-based router,
per-server timeout policies, and era-safe connections.
"""

from __future__ import annotations

__version__ = "0.1.0"

__all__ = ["__version__"]
