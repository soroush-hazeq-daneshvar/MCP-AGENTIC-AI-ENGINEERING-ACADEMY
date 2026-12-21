"""Pydantic models for linux-ops-mcp results.

Season 02 bridge
================
In the raw server (``raw_mcp/schemas.py``) these models did three jobs by
hand: they validated tool arguments before the handler ran, their JSON
Schemas were published in ``tools/list`` entries, and they were serialized
into ``structuredContent`` by the ``tools/call`` handler.

With the SDK the argument models are gone entirely — the SDK derives each
tool's ``inputSchema`` from the *function's type hints*
(docs: servers/tools.md, "Type hints aren't documentation here. They are
**the contract**."). The result models survive with one annotation instead
of three jobs: a model used as a tool's **return annotation** *is* the
tool's ``output_schema`` in ``tools/list`` and the shape of
``structuredContent`` in ``tools/call`` results
(docs: servers/structured-output.md, "the return type annotation is the
output schema. You already wrote it.").

Every result below is therefore a wire artifact, not just a dataclass:
publish it, and the SDK validates what you return against it before the
result leaves the server.
"""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

MetricName = Literal["cpu", "memory", "disk", "error_rate"]
ServiceState = Literal["running", "stopped", "failed"]


class StrictModel(BaseModel):
    """Base for result models — ``extra="forbid"``.

    The SDK validates tool results against the declared output schema
    before they leave the server (docs: servers/structured-output.md,
    "Whatever your function returns is **validated against it**"). Forbid
    extras so a stray field fails loudly in the server log instead of
    leaking a schema-drifted result to clients.
    """

    model_config = ConfigDict(extra="forbid")


# ---------------------------------------------------------------------------
# Data models (same shapes as Season 01/02 — the sample data is generated
# by the same deterministic script, so results are comparable across seasons)
# ---------------------------------------------------------------------------


class LogEntry(StrictModel):
    """One parsed log line: timestamp, level, service, message."""

    timestamp: str = Field(description="ISO-8601 UTC, e.g. '2026-12-19T10:01:00Z'.")
    level: Literal["INFO", "WARN", "ERROR"] = Field(description="Severity level.")
    service: str = Field(description="Service that emitted the line.")
    message: str = Field(description="The log message.")


class ServiceStatus(StrictModel):
    """One service: name, lifecycle state, human details."""

    name: str = Field(description="Service name, e.g. 'payment-service'.")
    state: ServiceState = Field(description="'running', 'stopped' or 'failed'.")
    details: str = Field(description="Operator-facing detail line.")


class HostMetric(StrictModel):
    """One metric reading from the sqlite metrics DB."""

    host: str = Field(description="Host name, e.g. 'host-7'.")
    metric: MetricName = Field(description="Metric name.")
    value: float = Field(description="Reading.")
    unit: str = Field(description="'percent' or 'ratio'.")
    recorded_at: str = Field(description="ISO-8601 UTC recording time.")


class HostSummary(StrictModel):
    """One host as listed by ``list_hosts`` (linux-ops shape).

    Note the deliberate difference from monitoring-mcp's identically named
    tool: this one summarizes the hosts the ops box knows about, without
    the DB's ``latest_recorded_at`` column. The fleet-client's namespacing
    tests use the two shapes to prove which server answered.
    """

    host: str = Field(description="Host name, e.g. 'host-7'.")
    metric_count: int = Field(description="How many metric readings exist for the host.")


# ---------------------------------------------------------------------------
# Tool result models (return annotations → output_schema → structuredContent)
# ---------------------------------------------------------------------------


class LogParseResult(StrictModel):
    """Result of ``parse_log_file``."""

    entries: list[LogEntry] = Field(description="Matching entries, oldest first.")
    count: int = Field(description="Number of returned entries (after the tail cut).")


class ServiceStatusResult(StrictModel):
    """Result of ``service_status``."""

    services: list[ServiceStatus] = Field(description="Matching services.")


class HostMetricsResult(StrictModel):
    """Result of ``host_metrics``."""

    metrics: list[HostMetric] = Field(description="Readings for the requested host.")


class HostListResult(StrictModel):
    """Result of ``list_hosts``."""

    hosts: list[HostSummary] = Field(description="Known hosts, sorted by name.")


class LogScanResult(StrictModel):
    """Result of ``scan_log_for_errors`` (the slow, progress-reporting scan)."""

    level: Literal["ERROR", "WARN", "ALL"] = Field(description="Level the scan matched.")
    error_lines: int = Field(description="ERROR lines found.")
    warn_lines: int = Field(description="WARN lines found.")
    scanned_lines: int = Field(description="Total lines scanned.")
    steps_completed: int = Field(description="Progress steps the scan completed.")
