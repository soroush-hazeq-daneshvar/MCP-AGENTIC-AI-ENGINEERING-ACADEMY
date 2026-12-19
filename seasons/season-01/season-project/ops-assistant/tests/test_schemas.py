"""Tests for the pydantic schemas in ``ops_assistant.schemas``.

The schemas carry double duty — runtime validation AND model-facing
JSON Schema — so these tests pin both behaviors: valid/invalid data and
the exact schema shapes sent to Ollama.
"""

from __future__ import annotations

from datetime import datetime

import pytest
from pydantic import ValidationError

from ops_assistant.schemas import (
    HostMetric,
    IncidentReport,
    LogEntry,
    ServiceStatus,
    ToolError,
)

VALID_REPORT = {
    "title": "payment-service failure with host-7 disk saturation",
    "severity": "high",
    "affected_services": ["payment-service", "api-gateway"],
    "summary": "payment-service is failed; host-7 disk is at 96.4 percent.",
    "recommended_action": "Restart payment-service; free disk on host-7.",
    "confidence": 0.8,
}


# --- IncidentReport: data validation -------------------------------------


def test_incident_report_accepts_valid_data() -> None:
    report = IncidentReport.model_validate(VALID_REPORT)
    assert report.title == VALID_REPORT["title"]
    assert report.severity == "high"
    assert report.affected_services == ["payment-service", "api-gateway"]
    assert report.confidence == 0.8


@pytest.mark.parametrize("severity", ["critical", "high", "medium", "low"])
def test_incident_report_accepts_every_severity(severity: str) -> None:
    report = IncidentReport.model_validate({**VALID_REPORT, "severity": severity})
    assert report.severity == severity


@pytest.mark.parametrize("severity", ["catastrophic", "", "HIGH", None, 1])
def test_incident_report_rejects_unknown_severity(
    severity: object,
) -> None:
    with pytest.raises(ValidationError):
        IncidentReport.model_validate({**VALID_REPORT, "severity": severity})


@pytest.mark.parametrize("confidence", [-0.01, 1.0001, 1.5, 42])
def test_incident_report_rejects_out_of_bounds_confidence(
    confidence: float,
) -> None:
    with pytest.raises(ValidationError):
        IncidentReport.model_validate({**VALID_REPORT, "confidence": confidence})


def test_incident_report_requires_every_field() -> None:
    with pytest.raises(ValidationError):
        IncidentReport.model_validate({"title": "incomplete report"})


# --- IncidentReport: JSON Schema shape -----------------------------------


def test_incident_report_json_schema_shape() -> None:
    schema = IncidentReport.model_json_schema()
    assert schema["type"] == "object"

    properties = schema["properties"]
    assert set(properties) == {
        "title",
        "severity",
        "affected_services",
        "summary",
        "recommended_action",
        "confidence",
    }
    assert set(schema["required"]) == set(properties)

    assert properties["severity"]["enum"] == [
        "critical",
        "high",
        "medium",
        "low",
    ]
    assert properties["confidence"]["minimum"] == 0.0
    assert properties["confidence"]["maximum"] == 1.0
    assert properties["affected_services"]["items"] == {"type": "string"}
    assert properties["title"]["type"] == "string"

    # Every field documents itself for the model.
    for prop in properties.values():
        assert prop.get("description")

    # Flat schema: no $defs / $ref indirection (friendlier to Ollama's
    # structured outputs and smaller on the wire).
    assert "$defs" not in schema
    for prop in properties.values():
        assert "$ref" not in prop


# --- The supporting models ------------------------------------------------


def test_log_entry_accepts_string_and_datetime_timestamps() -> None:
    as_text = LogEntry(
        timestamp="2026-12-19T10:15:00Z",
        level="ERROR",
        service="api-gateway",
        message="upstream connection refused",
    )
    assert as_text.timestamp == "2026-12-19T10:15:00Z"

    as_datetime = LogEntry(
        timestamp=datetime(2026, 12, 19, 10, 15),
        level="ERROR",
        service="api-gateway",
        message="upstream connection refused",
    )
    assert isinstance(as_datetime.timestamp, datetime)


def test_log_entry_dumps_to_plain_json() -> None:
    entry = LogEntry(
        timestamp="2026-12-19T10:15:00Z",
        level="ERROR",
        service="api-gateway",
        message="upstream connection refused",
    )
    assert entry.model_dump(mode="json") == {
        "timestamp": "2026-12-19T10:15:00Z",
        "level": "ERROR",
        "service": "api-gateway",
        "message": "upstream connection refused",
    }


def test_service_status_state_is_constrained() -> None:
    status = ServiceStatus(
        name="payment-service", state="failed", details="crash-looping"
    )
    assert status.state == "failed"
    with pytest.raises(ValidationError):
        ServiceStatus(name="canary", state="restarting", details="nope")


def test_host_metric_metric_is_constrained() -> None:
    metric = HostMetric(
        host="host-7",
        metric="disk",
        value=96.4,
        unit="percent",
        recorded_at="2026-12-19T11:00:00Z",
    )
    assert metric.value == 96.4
    with pytest.raises(ValidationError):
        HostMetric(
            host="host-7",
            metric="load",
            value=1.0,
            unit="ratio",
            recorded_at="2026-12-19T11:00:00Z",
        )


def test_tool_error_code_is_constrained() -> None:
    error = ToolError(code="invalid_arguments", message="bad arguments")
    assert error.code == "invalid_arguments"
    with pytest.raises(ValidationError):
        ToolError(code="kaboom", message="not a documented failure code")
