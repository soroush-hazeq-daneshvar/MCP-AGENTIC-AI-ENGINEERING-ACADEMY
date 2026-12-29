"""The hardened server: the season's controls as one runnable service.

Every tool is read-only except restart_service, which is the write
path the doctrine governs: action-matched scope + approval gate +
an audit record (04-08 §4.9). The four PRACTICAL-GAP markers are
closed by the practical assessment.
"""
from __future__ import annotations

import json
from typing import Any

from mcp.server import MCPServer
from mcp.server.mcpserver import Context
from mcp.server.mcpserver.exceptions import ToolError

from .fixtures import (AUDIT, HOST_METRICS, SERVICES, TokenBucket,
                       args_digest, clock)

# ---------------------------------------------------------------------------
# The limiter (04-08 §4.5): pre-auth per-IP, post-auth per-identity
# ---------------------------------------------------------------------------
_pre_auth: dict[str, TokenBucket] = {}
_post_auth: dict[str, TokenBucket] = {}


def _bucket(store: dict[str, TokenBucket], key: str,
            cap: int, refill: float) -> TokenBucket:
    if key not in store:
        store[key] = TokenBucket(cap, refill)
    return store[key]


def pre_auth_allow(ip: str) -> bool:
    return _bucket(_pre_auth, ip, 50, 25.0).allow()


def post_auth_allow(subject: str) -> bool:
    return _bucket(_post_auth, subject, 10, 5.0).allow()


# ---------------------------------------------------------------------------
# The approval store (04-08 §4.9: writes need scope AND approval)
# ---------------------------------------------------------------------------
APPROVALS: dict[str, set[str]] = {}     # subject -> approved actions


def approved_for(subject: str, action: str) -> bool:
    return action in APPROVALS.get(subject, set())


# ---------------------------------------------------------------------------
# The server + tools
# ---------------------------------------------------------------------------
mcp = MCPServer(
    "secure-monitoring-mcp",
    instructions=(
        "Infrastructure monitoring. All tools are read-only except "
        "restart_service, which requires the metrics:admin scope and "
        "a human approval."
    ),
)


@mcp.tool()
def service_status() -> dict[str, Any]:
    """Current status of all monitored services."""
    return {"services": SERVICES}


@mcp.tool()
def host_metrics(host: str) -> dict[str, Any]:
    """Metrics for one host (cpu/memory/disk/error_rate)."""
    if host not in HOST_METRICS:
        raise ToolError(f"unknown host: {host}")   # tool error, not protocol
    return {"host": host, **HOST_METRICS[host]}


@mcp.tool()
def parse_log_file(path: str, level: str | None = None) -> dict[str, Any]:
    """Parse a log file under the data directory (path containment, 04-06)."""
    from .fixtures import DNS_TABLE  # noqa: F401 — the fixture import anchor
    # Path containment: resolve and verify inside DATA_ROOT (03-03's
    # logsearch discipline; the traversal test asserts this refusal).
    DATA_ROOT = "/srv/mcp-data"
    from pathlib import Path
    resolved = Path(path).resolve()
    try:
        resolved.relative_to(DATA_ROOT)
    except ValueError:
        raise ToolError("path escapes the data directory") from None
    # (fixture mode: the sample data is in-memory; the containment check
    #  is the behavior under test)
    return {"path": str(resolved), "level": level, "entries": []}


@mcp.tool()
async def fetch_dashboard(url: str) -> dict[str, Any]:
    """Fetch a dashboard summary from an allowlisted internal host.

    PRACTICAL-GAP (Part 3): the egress guard — check_destination()
    per 04-06 (exact allowlist + resolved range denial + redirects
    refused + size cap) — runs HERE, in the handler (moment of use).
    """
    # PRACTICAL-GAP: wire check_destination(url) here.
    # Until the guard is wired (the practical's Part 3), this tool
    # FAILS CLOSED: an ungated egress fetch is the SSRF path 04-06
    # exists to close, so the skeleton refuses rather than fetch.
    raise ToolError(
        "fetch_dashboard is not yet guarded — close PRACTICAL-GAP "
        "Part 3 (wire check_destination) before fetching")


@mcp.tool()
def restart_service(service: str, ctx: Context) -> dict[str, str]:
    """Restart a service — the write path: scope + approval + audit.

    PRACTICAL-GAP (Part 1): the refusal must carry a machine-readable
    scope challenge (the 403-shaped JSON the step-up client parses).
    """
    from mcp.server.auth.middleware.auth_context import get_access_token
    token = get_access_token()
    if token is None or "metrics:admin" not in token.scopes:
        # PRACTICAL-GAP: the structured scope challenge here.
        raise ToolError("restart_service requires the metrics:admin scope")
    if not approved_for(token.subject or "", "restart"):
        raise ToolError("restart requires human approval")
    # write-before-commit: the pending record precedes the effect (04-08)
    AUDIT.append(request_id="pending", subject=token.subject or "?",
                  method="restart_service",
                  args_digest=args_digest({"service": service}),
                  status="succeeded", duration_ms=0.0)
    return {"restarted": service, "by": token.subject or "?"}


# ---------------------------------------------------------------------------
# The catalog fingerprint (04-05's rug-pull control)
# PRACTICAL-GAP (Part 2): catalog_fingerprint() + verify_catalog()
# ---------------------------------------------------------------------------
def catalog_fingerprint(tools: list[dict[str, Any]]) -> str:
    """PRACTICAL-GAP: the order-independent, canonical catalog hash."""
    raise NotImplementedError("PRACTICAL-GAP Part 2")


def verify_catalog(tools: list[dict[str, Any]],
                   approved: str) -> tuple[bool, str | None]:
    """PRACTICAL-GAP: drift detection that NAMES the drifted tool."""
    raise NotImplementedError("PRACTICAL-GAP Part 2")


# ---------------------------------------------------------------------------
# The reconciliation (04-12 §4.9: trail vs telemetry)
# ---------------------------------------------------------------------------
ALERTS_FIRED: list[str] = []


def reconcile(metric_ok: int, trail_count: int,
              threshold: int = 50) -> dict[str, int]:
    """The two records of the same events must agree; divergence is
    an incident signal (04-12's closing discipline)."""
    gap = metric_ok - trail_count
    if abs(gap) > threshold:
        ALERTS_FIRED.append(
            f"trail_telemetry_divergence gap={gap} -> runbook R-14")
    return {"metric": metric_ok, "trail": trail_count, "gap": gap}
