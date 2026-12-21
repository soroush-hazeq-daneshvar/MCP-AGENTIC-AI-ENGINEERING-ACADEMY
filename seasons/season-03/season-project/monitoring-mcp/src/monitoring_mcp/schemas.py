"""Pydantic models for monitoring-mcp results.

Same deal as linux-ops-mcp's schemas: with the SDK, a model used as a
tool's **return annotation** *is* the tool's ``output_schema`` (published
in ``tools/list``) and the shape of ``structuredContent`` (returned by
``tools/call``), and the SDK validates what you return against it before
the result leaves the server (docs: servers/structured-output.md). The
argument models from Season 02 are gone — type hints on the handler
functions are the input schema now (docs: servers/tools.md).
"""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

MetricName = Literal["cpu", "memory", "disk", "error_rate"]
ScanStatusName = Literal["running", "complete", "failed"]


class StrictModel(BaseModel):
    """Base for result models — ``extra="forbid"`` (see linux-ops-mcp)."""

    model_config = ConfigDict(extra="forbid")


class MetricRow(StrictModel):
    """One row from the metrics table."""

    host: str = Field(description="Host name, e.g. 'host-7'.")
    metric: MetricName = Field(description="Metric name.")
    value: float = Field(description="Reading.")
    unit: str = Field(description="'percent' or 'ratio'.")
    recorded_at: str = Field(description="ISO-8601 UTC recording time.")


class MetricsQueryResult(StrictModel):
    """Result of ``query_metrics`` — includes the SQL that ran, as proof.

    ``sql`` and ``parameters`` echo the parameterized statement the server
    executed, so a client (or a suspicious operator) can see that values
    traveled as bound parameters, never as interpolated SQL text.
    """

    rows: list[MetricRow] = Field(description="Matching rows.")
    row_count: int = Field(description="Number of returned rows.")
    sql: str = Field(description="The parameterized SQL the server executed.")
    parameters: list[str | float | int] = Field(description="The bound parameter values, in order.")


class HostSummary(StrictModel):
    """One host as listed by ``list_hosts`` (monitoring shape).

    Deliberately different from linux-ops-mcp's identically named tool:
    this one carries the DB's ``latest_recorded_at`` column. The
    fleet-client's namespacing tests use the two shapes to prove which
    server answered a namespaced call.
    """

    host: str = Field(description="Host name, e.g. 'host-7'.")
    metric_count: int = Field(description="How many metric readings exist for the host.")
    latest_recorded_at: str = Field(description="Recording time of the newest reading.")


class HostListResult(StrictModel):
    """Result of ``list_hosts``."""

    hosts: list[HostSummary] = Field(description="Known hosts, sorted by name.")


class ServiceSloResult(StrictModel):
    """Result of ``service_slo`` — error-rate budget check for one service."""

    service: str = Field(description="Service name.")
    hosts: list[str] = Field(description="Hosts the service runs on.")
    target_error_rate: float = Field(description="SLO target from slo_targets.")
    observed_error_rate: float = Field(description="Mean error_rate across the service's hosts.")
    breached: bool = Field(description="True when observed exceeds target.")
    headroom: float = Field(description="target - observed (negative when breached).")


class Breach(StrictModel):
    """One metric reading above the scan threshold."""

    host: str = Field(description="Host that breached.")
    value: float = Field(description="The reading that breached.")
    threshold: float = Field(description="The threshold that was exceeded.")


class DeepScanResult(StrictModel):
    """Result of ``deep_scan`` (the long-running, in-request scan)."""

    metric: MetricName = Field(description="Metric scanned.")
    threshold: float = Field(description="Breach threshold used.")
    hosts_scanned: int = Field(description="Hosts examined.")
    breaches: list[Breach] = Field(description="Readings above the threshold.")
    steps_completed: int = Field(description="Progress steps completed.")


class ScanHandle(StrictModel):
    """Handle minted by ``start_deep_scan`` (the SEP-2567-era pattern).

    2026-07-28 serving is stateless (no sessions to park a task in), and
    the SDK does not implement the tasks extension yet — so the modern
    shape for "work that outlives a call" is exactly this: one tool mints
    an opaque handle as structured output, another tool consumes it. The
    handle is data, so it survives load balancers and retries as long as
    the registry behind it does (in-memory here; Redis or the DB in a real
    fleet).
    """

    handle: str = Field(description="Opaque handle; pass to scan_status / scan_report.")
    metric: MetricName = Field(description="Metric being scanned.")
    threshold: float = Field(description="Breach threshold used.")
    total_steps: int = Field(description="Steps the scan will report.")


class ScanStatus(StrictModel):
    """Result of ``scan_status`` — poll a running scan."""

    handle: str = Field(description="The handle queried.")
    status: ScanStatusName = Field(description="'running', 'complete' or 'failed'.")
    steps_done: int = Field(description="Steps completed so far.")
    total_steps: int = Field(description="Steps the scan will report.")
    breaches_found: int = Field(description="Breaches found so far.")


class DeepScanReport(StrictModel):
    """Result of ``scan_report`` — the consumed final report."""

    handle: str = Field(description="The handle this report was minted for.")
    metric: MetricName = Field(description="Metric scanned.")
    threshold: float = Field(description="Breach threshold used.")
    hosts_scanned: int = Field(description="Hosts examined.")
    breaches: list[Breach] = Field(description="Readings above the threshold.")
