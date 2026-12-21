"""Shared fixtures for the monitoring-mcp test suite.

Same offline pattern as linux-ops-mcp: every test talks to an in-process
``Client(server)`` (docs: get-started/testing.md) against a per-test
sqlite DB seeded deterministically by ``monitoring_mcp.db.init_db``.
"""

from __future__ import annotations

from collections.abc import AsyncIterator
from pathlib import Path

import pytest
from mcp import Client

from monitoring_mcp.db import init_db
from monitoring_mcp.server import build_server


@pytest.fixture
def anyio_backend() -> str:
    return "asyncio"


@pytest.fixture
def db_path(tmp_path: Path) -> Path:
    """A per-test sqlite DB, freshly seeded."""
    path = tmp_path / "metrics.db"
    init_db(path)
    return path


@pytest.fixture
def server(db_path: Path):
    """An isolated monitoring-mcp server bound to the test DB."""
    return build_server(db_path=db_path, log_level=None)


@pytest.fixture
async def client(server) -> AsyncIterator[Client]:
    """A connected in-process client (raise_exceptions: see linux-ops tests)."""
    async with Client(server, raise_exceptions=True) as c:
        yield c
