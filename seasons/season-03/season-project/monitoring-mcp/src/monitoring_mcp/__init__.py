"""monitoring-mcp — the DB-backed member of the Season 03 fleet.

Season 02 built the protocol by hand; this package is the same idea rebuilt
on the official Python SDK (``mcp`` 2.4.0), with the parts a monitoring
server really needs: a lifespan-held database connection, parameterized
SQL, progress and cancellation, and server-minted scan handles.
"""

from __future__ import annotations

__version__ = "0.1.0"

__all__ = ["__version__"]
