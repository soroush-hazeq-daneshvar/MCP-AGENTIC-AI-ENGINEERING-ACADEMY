"""Shared fixtures for the Raw MCP test suite.

Every test runs offline: the sample data is generated into ``tmp_path`` and
the server/client pair talks over an in-memory transport. No Ollama, no
network, no subprocesses (except the stdio smoke test, which spawns the
server as a child process over pipes — still fully local).
"""

from __future__ import annotations

import asyncio
import importlib.util
import sys
from pathlib import Path

import pytest

SRC = Path(__file__).resolve().parents[1] / "src"
SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"
for p in (str(SRC), str(SCRIPTS)):
    if p not in sys.path:
        sys.path.insert(0, p)

# Import the sample-data generator as a module (it lives outside src/).
_spec = importlib.util.spec_from_file_location(
    "make_sample_data", SCRIPTS / "make_sample_data.py"
)
_mod = importlib.util.module_from_spec(_spec)
assert _spec.loader is not None
_spec.loader.exec_module(_mod)
write_all = _mod.write_all

from raw_mcp.server import RawMCPServer  # noqa: E402
from raw_mcp.transport import create_in_memory_pair  # noqa: E402


@pytest.fixture()
def sample_data(tmp_path: Path) -> Path:
    """Deterministic sample data (app.log, services.json, metrics.db)."""
    data_dir = tmp_path / "sample_data"
    write_all(data_dir)
    return data_dir


@pytest.fixture()
def fixed_clock() -> object:
    """A deterministic clock: every call returns the same instant."""

    class FixedClock:
        def __call__(self) -> str:
            return "2026-12-19T12:00:00Z"

    return FixedClock()


@pytest.fixture()
def make_server(sample_data: Path, fixed_clock) -> object:
    """Factory: build a RawMCPServer bound to the generated sample data."""

    class Factory:
        def __call__(self, **kwargs) -> RawMCPServer:
            return RawMCPServer(data_dir=sample_data, clock=fixed_clock, **kwargs)

    return Factory()


@pytest.fixture()
def make_pair(make_server) -> object:
    """Factory: build (server, client_side, server_side) with the server's
    channel loop already running as a background task.

    Returns an object with .server, .client_side, .server_side, .stop().
    """

    class Pair:
        def __init__(self, **server_kwargs) -> None:
            self.server = make_server(**server_kwargs)
            self.client_side, self.server_side = create_in_memory_pair()
            self._task: asyncio.Task | None = None

        def start(self) -> None:
            self._task = asyncio.get_running_loop().create_task(
                self.server.serve(self.server_side)
            )

        async def stop(self) -> None:
            await self.client_side.close()
            if self._task is not None:
                await asyncio.sleep(0)
                self._task.cancel()
                try:
                    await self._task
                except (asyncio.CancelledError, Exception):
                    pass

    return Pair
