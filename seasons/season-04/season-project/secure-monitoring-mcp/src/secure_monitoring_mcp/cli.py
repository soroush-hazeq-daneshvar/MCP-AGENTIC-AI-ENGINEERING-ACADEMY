"""The CLI entry: serve (stdio) or run the offline demo transcript."""
from __future__ import annotations

import argparse
import json

from . import server


def main() -> None:
    parser = argparse.ArgumentParser(prog="secure-monitoring-mcp")
    parser.add_argument("--demo", action="store_true",
                        help="run the offline demo transcript (no server)")
    args = parser.parse_args()

    if args.demo:
        demo()
    else:
        server.mcp.run()  # stdio (the default transport)


def demo() -> None:
    """The offline transcript: the controls, demonstrated deterministically."""
    print("=== secure-monitoring-mcp demo (offline) ===")

    # The read-only path
    print("service_status:", json.dumps(server.service_status())[:80])
    print("host_metrics(host-7):",
          json.dumps(server.host_metrics("host-7"))[:80])

    # The containment refusal
    try:
        server.parse_log_file("../../etc/passwd")
    except Exception as exc:
        print("traversal refused:", exc)

    # The limiter: the hammer vs the bystander
    from .fixtures import READ_ONLY_TOKEN, VALID_TOKEN, verify_fixture_token
    claims = verify_fixture_token(VALID_TOKEN)
    print("valid token verifies:", claims is not None)
    claims_ro = verify_fixture_token(READ_ONLY_TOKEN)
    print("read-only token verifies:", claims_ro is not None)

    # The reconciliation
    result = server.reconcile(metric_ok=1400, trail_count=1100)
    print("reconciliation:", result, "| alert:", bool(server.ALERTS_FIRED))

    print("=== demo complete (see tests/ for the full battery) ===")


if __name__ == "__main__":
    main()
