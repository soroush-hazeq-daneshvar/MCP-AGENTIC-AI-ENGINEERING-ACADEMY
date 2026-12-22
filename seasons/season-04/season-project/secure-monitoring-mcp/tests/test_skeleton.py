"""The shipped skeleton's proof: verifier, limiter, chain, containment,
reconciliation — all offline, all deterministic (frozen clocks)."""
from __future__ import annotations

import pytest

from secure_monitoring_mcp import server
from secure_monitoring_mcp.fixtures import (AUDIT, AuditChain, AuditRecord,
                                            EXPIRED_TOKEN, READ_ONLY_TOKEN,
                                            VALID_TOKEN, WRONG_AUDIENCE_TOKEN,
                                            WRONG_ISSUER_TOKEN,
                                            verify_fixture_token)


# --- the verifier: 04-03's checklist, executed ------------------------------

def test_valid_token_verifies() -> None:
    claims = verify_fixture_token(VALID_TOKEN)
    assert claims is not None and claims["sub"] == "ci-user"
    assert "metrics:read" in claims["scope"]


def test_expired_token_rejected() -> None:
    assert verify_fixture_token(EXPIRED_TOKEN) is None


def test_wrong_issuer_rejected() -> None:
    assert verify_fixture_token(WRONG_ISSUER_TOKEN) is None


def test_wrong_audience_rejected() -> None:
    assert verify_fixture_token(WRONG_AUDIENCE_TOKEN) is None


def test_garbage_token_rejected() -> None:
    with pytest.raises(Exception):
        verify_fixture_token("not.a.jwt")  # base64 decode fails: rejected


# --- the tools: the read path and the containment refusal -------------------

def test_service_status_shape() -> None:
    result = server.service_status()
    assert any(s["state"] == "failed" for s in result["services"])


def test_host_metrics_unknown_is_tool_error() -> None:
    from mcp.server.mcpserver.exceptions import ToolError
    with pytest.raises(ToolError):
        server.host_metrics("no-such-host")


def test_traversal_refused() -> None:
    from mcp.server.mcpserver.exceptions import ToolError
    with pytest.raises(ToolError, match="escapes"):
        server.parse_log_file("../../etc/passwd")


# --- the limiter: pre-auth / post-auth layers --------------------------------

def test_pre_auth_burst_then_refuse() -> None:
    results = [server.pre_auth_allow("203.0.113.7") for _ in range(100)]
    assert sum(results) == 50  # the burst capacity; the rest refused


def test_post_auth_isolation() -> None:
    # identity A hammers; identity B is unaffected
    a = [server.post_auth_allow("user-a") for _ in range(50)]
    b = server.post_auth_allow("user-b")
    assert sum(a) <= 15  # 10 burst + refill on the frozen clock
    assert b is True


# --- the audit chain ----------------------------------------------------------

def test_chain_intact_and_args_free() -> None:
    AUDIT.append(request_id="t1", subject="u", method="m",
                 args_digest="d", status="ok", duration_ms=1.0)
    assert AUDIT.verify() is None
    # the digest doctrine: raw args appear nowhere
    assert not any("secret" in r.canonical() for r in AUDIT.records)


def test_chain_tamper_detected() -> None:
    chain = AuditChain()
    chain.append(request_id="a", subject="u", method="m",
                 args_digest="d", status="ok", duration_ms=1.0)
    chain.append(request_id="b", subject="u", method="m",
                 args_digest="d", status="ok", duration_ms=1.0)
    chain.records[0] = AuditRecord(**{**chain.records[0].__dict__,
                                      "status": "TAMPERED"})
    # the break localizes at the SUCCESSOR (the edited record still
    # matches its own prev; the next one does not)
    assert chain.verify() == 1


# --- the reconciliation (04-12's closing discipline) --------------------------

def test_reconciliation_both_divergences_alert() -> None:
    server.ALERTS_FIRED.clear()
    server.reconcile(metric_ok=1400, trail_count=1100)  # gap: +300
    server.reconcile(metric_ok=1100, trail_count=1400)  # gap: -300
    assert len(server.ALERTS_FIRED) == 2
    server.reconcile(metric_ok=1400, trail_count=1398)  # agreement
    assert len(server.ALERTS_FIRED) == 2  # no new alert


# --- the demo runs ------------------------------------------------------------

def test_demo_runs() -> None:
    from secure_monitoring_mcp.cli import demo
    demo()  # no exception = pass (the transcript prints to stdout)
