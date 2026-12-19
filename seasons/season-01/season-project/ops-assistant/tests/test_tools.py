"""Tests for the tool registry and the three builtin, read-only tools.

All tests run fully offline against a hermetic sample-data directory in
``tmp_path`` (built by :mod:`tests` helpers), never against the
repository's committed ``sample_data/``.

Async handlers are exercised with ``asyncio.run`` inside ordinary sync
test functions — the project deliberately does not depend on
pytest-asyncio.
"""

from __future__ import annotations

import asyncio
import json
import sqlite3
import subprocess
import sys
from pathlib import Path
from typing import Any

import pytest

from ops_assistant.tools import (
    EmptyArgs,
    LogArgs,
    MetricArgs,
    Tool,
    ToolInputError,
    ToolRegistry,
    make_builtin_tools,
    schema_for_model,
)
from tests import (
    HOST_7_DISK_METRIC,
    SAMPLE_SERVICES,
    build_sample_data_dir,
)

PROJECT_ROOT = Path(__file__).resolve().parents[1]
MAKE_SAMPLE_DATA_SCRIPT = PROJECT_ROOT / "scripts" / "make_sample_data.py"

TOOL_NAMES = ["parse_log_file", "get_service_status", "host_metrics"]


@pytest.fixture()
def data_dir(tmp_path: Path) -> Path:
    return build_sample_data_dir(tmp_path)


@pytest.fixture()
def registry(data_dir: Path) -> ToolRegistry:
    registry = ToolRegistry()
    for tool in make_builtin_tools(data_dir):
        registry.register(tool)
    return registry


# --- Registry -------------------------------------------------------------


def test_registry_renders_the_exact_chat_api_shape(registry: ToolRegistry) -> None:
    """The tools payload must match Ollama's documented shape exactly."""
    tools = registry.to_chat_api()
    assert [entry["function"]["name"] for entry in tools] == TOOL_NAMES
    for entry in tools:
        assert set(entry) == {"type", "function"}
        assert entry["type"] == "function"
        function = entry["function"]
        assert set(function) == {"name", "description", "parameters"}
        assert function["description"]
        parameters = function["parameters"]
        assert parameters["type"] == "object"
        assert isinstance(parameters.get("properties"), dict)
        # pydantic's "title" noise is stripped everywhere in tool schemas
        assert "title" not in parameters
        for prop in parameters["properties"].values():
            assert "title" not in prop


def test_registry_lookup_semantics(registry: ToolRegistry) -> None:
    assert len(registry) == 3
    assert registry.get("host_metrics") is not None
    assert registry.get("rm_rf") is None
    assert "rm_rf" not in registry
    assert "host_metrics" in registry
    assert registry.names() == TOOL_NAMES


def test_registry_rejects_duplicate_names(data_dir: Path) -> None:
    registry = ToolRegistry()
    tool = make_builtin_tools(data_dir)[0]
    registry.register(tool)
    with pytest.raises(ValueError, match="already registered"):
        registry.register(tool)


def test_registry_refuses_non_read_only_tools() -> None:
    """The read-only rule is enforced, not just documented."""

    async def handler(args: EmptyArgs) -> dict[str, Any]:
        return {}

    tool = Tool(
        name="deploy",
        description="writes things",
        parameters=schema_for_model(EmptyArgs),
        handler=handler,
        model=EmptyArgs,
        read_only=False,
    )
    with pytest.raises(ValueError, match="read-only"):
        ToolRegistry().register(tool)


# --- parse_log_file -------------------------------------------------------


def test_parse_log_file_parses_lines_and_skips_malformed(
    registry: ToolRegistry,
) -> None:
    tool = registry.get("parse_log_file")
    assert tool is not None
    result = asyncio.run(tool.handler(LogArgs(path="app.log")))
    assert result["count"] == 4
    assert result["entries"][0] == {
        "timestamp": "2026-12-19T10:15:00Z",
        "level": "ERROR",
        "service": "api-gateway",
        "message": "upstream payment-service connection refused",
    }
    assert result["entries"][1]["level"] == "WARN"
    assert result["entries"][1]["message"] == "disk usage 96.4 percent on host-7"


def test_parse_log_file_level_filter_is_case_insensitive(
    registry: ToolRegistry,
) -> None:
    tool = registry.get("parse_log_file")
    assert tool is not None
    result = asyncio.run(tool.handler(LogArgs(path="app.log", level="error")))
    assert result["count"] == 2
    assert {entry["level"] for entry in result["entries"]} == {"ERROR"}


def test_parse_log_file_tail_returns_last_entries(
    registry: ToolRegistry,
) -> None:
    tool = registry.get("parse_log_file")
    assert tool is not None
    result = asyncio.run(tool.handler(LogArgs(path="app.log", tail=2)))
    assert result["count"] == 2
    assert result["entries"][-1]["service"] == "payment-service"
    assert result["entries"][-1]["level"] == "ERROR"


@pytest.mark.parametrize(
    "bad_path",
    ["../etc/passwd", "/etc/passwd", "app.log/../../secrets.txt", ""],
)
def test_parse_log_file_rejects_paths_outside_the_data_dir(
    registry: ToolRegistry, bad_path: str
) -> None:
    """Path traversal protection: the handler refuses to open anything
    that resolves outside the injected data directory."""
    tool = registry.get("parse_log_file")
    assert tool is not None
    with pytest.raises(ToolInputError):
        asyncio.run(tool.handler(LogArgs(path=bad_path)))


def test_parse_log_file_missing_file_raises_input_error(
    registry: ToolRegistry,
) -> None:
    tool = registry.get("parse_log_file")
    assert tool is not None
    with pytest.raises(ToolInputError, match="not found"):
        asyncio.run(tool.handler(LogArgs(path="nonexistent.log")))


# --- get_service_status ---------------------------------------------------


def test_get_service_status_returns_validated_services(
    registry: ToolRegistry,
) -> None:
    tool = registry.get("get_service_status")
    assert tool is not None
    result = asyncio.run(tool.handler(EmptyArgs()))
    assert result["services"] == [
        {
            "name": "api-gateway",
            "state": "running",
            "details": "ok",
        },
        {
            "name": "payment-service",
            "state": "failed",
            "details": "crash-looping",
        },
    ]
    assert result["services"] == SAMPLE_SERVICES["services"]


def test_get_service_status_missing_file_raises_input_error(
    tmp_path: Path,
) -> None:
    registry = ToolRegistry()
    for tool in make_builtin_tools(tmp_path):  # empty dir: no services.json
        registry.register(tool)
    status_tool = registry.get("get_service_status")
    assert status_tool is not None
    with pytest.raises(ToolInputError, match="services file not found"):
        asyncio.run(status_tool.handler(EmptyArgs()))


# --- host_metrics ---------------------------------------------------------


def test_host_metrics_returns_all_metrics_for_a_host(
    registry: ToolRegistry,
) -> None:
    tool = registry.get("host_metrics")
    assert tool is not None
    result = asyncio.run(tool.handler(MetricArgs(host="host-7")))
    assert len(result["metrics"]) == 4
    assert {m["metric"] for m in result["metrics"]} == {
        "cpu",
        "memory",
        "disk",
        "error_rate",
    }


def test_host_metrics_filters_by_host_and_metric(
    registry: ToolRegistry,
) -> None:
    tool = registry.get("host_metrics")
    assert tool is not None
    result = asyncio.run(
        tool.handler(MetricArgs(host="host-7", metric="disk"))
    )
    assert result["metrics"] == [HOST_7_DISK_METRIC]


def test_host_metrics_unknown_host_returns_empty_list(
    registry: ToolRegistry,
) -> None:
    """An unknown host is a (valid) empty answer, not an error."""
    tool = registry.get("host_metrics")
    assert tool is not None
    result = asyncio.run(tool.handler(MetricArgs(host="host-999")))
    assert result["metrics"] == []


def test_host_metrics_reads_the_database_read_only(
    data_dir: Path, registry: ToolRegistry
) -> None:
    """The sqlite connection is opened with mode=ro: it still works when
    the database file itself is read-only, proving no write-capable
    connection is ever opened."""
    db_path = data_dir / "metrics.db"
    db_path.chmod(0o444)
    try:
        tool = registry.get("host_metrics")
        assert tool is not None
        result = asyncio.run(
            tool.handler(MetricArgs(host="host-7", metric="disk"))
        )
        assert result["metrics"] == [HOST_7_DISK_METRIC]
    finally:
        db_path.chmod(0o644)


def test_host_metrics_missing_database_raises_input_error(
    tmp_path: Path,
) -> None:
    registry = ToolRegistry()
    for tool in make_builtin_tools(tmp_path):  # empty dir: no metrics.db
        registry.register(tool)
    metrics_tool = registry.get("host_metrics")
    assert metrics_tool is not None
    with pytest.raises(ToolInputError, match="metrics database not found"):
        asyncio.run(metrics_tool.handler(MetricArgs(host="host-7")))


def test_host_metrics_cannot_write_even_if_asked(data_dir: Path) -> None:
    """Independent proof of the read-only connection pattern the handler
    uses: a mode=ro connection rejects writes."""
    uri = f"{(data_dir / 'metrics.db').resolve().as_uri()}?mode=ro"
    connection = sqlite3.connect(uri, uri=True)
    try:
        with pytest.raises(sqlite3.OperationalError):
            connection.execute("DELETE FROM metrics")
    finally:
        connection.close()


# --- make_sample_data script ----------------------------------------------


def test_make_sample_data_script_generates_expected_files(
    tmp_path: Path,
) -> None:
    result = subprocess.run(
        [sys.executable, str(MAKE_SAMPLE_DATA_SCRIPT), "--data-dir", str(tmp_path)],
        capture_output=True,
        text=True,
        check=True,
    )
    assert "wrote" in result.stdout
    assert (tmp_path / "app.log").is_file()
    assert (tmp_path / "services.json").is_file()
    assert (tmp_path / "metrics.db").is_file()
    assert (tmp_path / ".gitkeep").is_file()

    lines = (tmp_path / "app.log").read_text(encoding="utf-8").splitlines()
    assert len(lines) == 60
    assert lines[0] == '2026-12-19T10:00:00Z INFO api-gateway "healthcheck ok"'

    services = json.loads(
        (tmp_path / "services.json").read_text(encoding="utf-8")
    )["services"]
    assert len(services) == 5
    assert [s["name"] for s in services if s["state"] == "failed"] == [
        "payment-service"
    ]

    # host-7 disk is the incident story's number: 96.4 percent.
    connection = sqlite3.connect(tmp_path / "metrics.db")
    try:
        row = connection.execute(
            "SELECT value, unit FROM metrics WHERE host = 'host-7' AND metric = 'disk'"
        ).fetchone()
    finally:
        connection.close()
    assert row == (96.4, "percent")


def test_make_sample_data_script_is_deterministic(tmp_path: Path) -> None:
    """Two runs produce identical data — byte-identical text files and
    identical database contents."""
    first, second = tmp_path / "first", tmp_path / "second"
    for target in (first, second):
        subprocess.run(
            [sys.executable, str(MAKE_SAMPLE_DATA_SCRIPT), "--data-dir", str(target)],
            capture_output=True,
            check=True,
        )

    assert (first / "app.log").read_bytes() == (second / "app.log").read_bytes()
    assert (first / "services.json").read_bytes() == (
        second / "services.json"
    ).read_bytes()

    def dump_rows(path: Path) -> list[tuple[Any, ...]]:
        connection = sqlite3.connect(path)
        try:
            return connection.execute(
                "SELECT host, metric, value, unit, recorded_at FROM metrics "
                "ORDER BY host, metric"
            ).fetchall()
        finally:
            connection.close()

    assert dump_rows(first / "metrics.db") == dump_rows(second / "metrics.db")
