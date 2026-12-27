"""``python -m infrastructure_agent`` — the same entry point as the
``infrastructure-agent`` console script."""

from __future__ import annotations

from infrastructure_agent.cli import main

if __name__ == "__main__":
    raise SystemExit(main())
