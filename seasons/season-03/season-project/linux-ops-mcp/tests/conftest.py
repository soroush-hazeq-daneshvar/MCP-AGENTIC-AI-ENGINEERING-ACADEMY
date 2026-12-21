"""Shared fixtures for the linux-ops-mcp test suite.

The whole suite runs offline against in-process connections: ``Client(mcp)``
talks to the server object directly — no subprocess, no port, no wire
(docs: get-started/testing.md). This is the SDK's own test pattern, and it
is why every test here is deterministic and fast.
"""

from __future__ import annotations

from collections.abc import AsyncIterator
from pathlib import Path

import pytest
from mcp import Client

from linux_ops_mcp.sample_data import write_all
from linux_ops_mcp.server import build_server


@pytest.fixture
def anyio_backend() -> str:
    """Run all async tests on asyncio (the SDK's default backend)."""
    return "asyncio"


@pytest.fixture
def data_dir(tmp_path: Path) -> Path:
    """A per-test data directory with freshly generated sample data."""
    write_all(tmp_path)
    return tmp_path


@pytest.fixture
def server(data_dir: Path):
    """An isolated linux-ops-mcp server bound to the test data dir."""
    return build_server(data_dir=data_dir, log_level=None)


@pytest.fixture
async def client(server) -> AsyncIterator[Client]:
    """A connected in-process client.

    ``raise_exceptions=True`` is the testing flag: an unexpected crash in
    the server surfaces in the test with its real message instead of the
    sanitized "Internal server error" a remote caller would see
    (docs: get-started/testing.md). Tool errors (``ToolError``) still come
    back as ``is_error=True`` results either way.
    """
    async with Client(server, raise_exceptions=True) as c:
        yield c
