"""Pydantic v2 models shared across the Ops Assistant.

These models do two jobs at once:

1. **Internal data types.** The tools validate everything they read
   through these models before returning it, and the agent validates the
   model's final answer against :class:`IncidentReport`.
2. **Model-facing documentation.** Their JSON Schemas are sent to Ollama:
   the tool argument schemas ride along in the ``tools`` payload, and the
   final answer is requested with ``format=IncidentReport.model_json_schema()``.
   Every ``description`` below is therefore read by the local model, so
   they are written for the model first: short, literal, and unambiguous.

Design note — ``Literal`` instead of ``Enum``:
the "enums" below are ``Literal`` type aliases on purpose. They produce
*flat* JSON Schemas (an inline ``"enum": [...]``) with no ``$defs`` /
``$ref`` indirection. That keeps request payloads small and stays well
inside the JSON Schema subset that Ollama's structured outputs support
reliably across versions.
"""

from __future__ import annotations

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field

Severity = Literal["critical", "high", "medium", "low"]
"""Incident severity, from most to least urgent."""

ServiceState = Literal["running", "stopped", "failed"]
"""Lifecycle state of a service, as reported by the status file."""

MetricKind = Literal["cpu", "memory", "disk", "error_rate"]
"""Host metric kinds available in the sample metrics database."""

ToolErrorCode = Literal["invalid_arguments", "unknown_tool", "tool_failed"]
"""Failure codes the agent loop reports back to the model in tool results.

* ``invalid_arguments`` — the arguments did not validate against the
  tool's argument schema.
* ``unknown_tool`` — the model asked for a tool that is not registered.
* ``tool_failed`` — the tool ran but raised an exception (including
  timeouts and policy violations such as paths outside the data dir).
"""


class LogEntry(BaseModel):
    """One parsed line of a plain-text operations log file.

    Log lines look like::

        2026-12-19T10:15:00Z ERROR api-gateway "upstream payment-service connection refused"

    ``timestamp`` accepts either an ISO-8601 string (kept as a string) or
    a ``datetime`` object, so both the log parser and test code can feed
    it without conversion gymnastics.
    """

    timestamp: datetime | str = Field(
        ...,
        description="ISO-8601 timestamp of the log line, e.g. '2026-12-19T10:15:00Z'.",
    )
    level: str = Field(
        ...,
        description="Log level of the line, e.g. 'ERROR', 'WARN', 'INFO'.",
    )
    service: str = Field(
        ...,
        description="Name of the service that emitted the line, e.g. 'api-gateway'.",
    )
    message: str = Field(
        ...,
        description="Free-text message; surrounding double quotes are stripped during parsing.",
    )


class ServiceStatus(BaseModel):
    """Point-in-time lifecycle state of one service."""

    name: str = Field(
        ...,
        description="Service name, e.g. 'payment-service'.",
    )
    state: ServiceState = Field(
        ...,
        description="One of 'running', 'stopped', or 'failed'.",
    )
    details: str = Field(
        ...,
        description="Short human-readable explanation of the current state.",
    )


class HostMetric(BaseModel):
    """One metric reading for one host."""

    host: str = Field(
        ...,
        description="Host name, e.g. 'host-7'.",
    )
    metric: MetricKind = Field(
        ...,
        description="One of 'cpu', 'memory', 'disk', or 'error_rate'.",
    )
    value: float = Field(
        ...,
        description="Numeric value of the reading.",
    )
    unit: str = Field(
        ...,
        description="Unit of the value, e.g. 'percent' or 'ratio'.",
    )
    recorded_at: str = Field(
        ...,
        description="ISO-8601 timestamp of when the reading was taken, e.g. '2026-12-19T11:00:00Z'.",
    )


class IncidentReport(BaseModel):
    """The structured final answer produced by every agent run.

    This is the contract between the assistant and its caller. The agent
    asks Ollama for this exact shape (via ``format`` with the model's JSON
    Schema) and validates the reply against this class before returning
    it, so downstream code never sees an unvalidated blob.
    """

    title: str = Field(
        ...,
        description="One-line title naming the incident and its most likely cause.",
    )
    severity: Severity = Field(
        ...,
        description="One of 'critical', 'high', 'medium', or 'low'.",
    )
    affected_services: list[str] = Field(
        ...,
        description="Names of the services affected by the incident; empty list if none.",
    )
    summary: str = Field(
        ...,
        description="What happened, grounded ONLY in tool results; mention the evidence used.",
    )
    recommended_action: str = Field(
        ...,
        description="The next concrete action for the on-call engineer.",
    )
    confidence: float = Field(
        ...,
        ge=0.0,
        le=1.0,
        description="Confidence in the diagnosis, between 0.0 and 1.0 inclusive.",
    )


class ToolError(BaseModel):
    """Failure payload appended as a tool result when a call does not succeed.

    Successful tool results are the tool's own JSON payload; failed calls
    return this shape instead. The system prompt tells the model how to
    recognize and react to the ``code`` field.
    """

    code: ToolErrorCode = Field(
        ...,
        description="Failure kind: 'invalid_arguments', 'unknown_tool', or 'tool_failed'.",
    )
    message: str = Field(
        ...,
        description="Human-readable explanation, including how to fix the arguments when relevant.",
    )
