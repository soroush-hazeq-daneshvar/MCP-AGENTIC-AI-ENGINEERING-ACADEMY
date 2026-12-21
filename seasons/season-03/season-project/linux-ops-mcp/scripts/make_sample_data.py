#!/usr/bin/env python3
"""Generate the deterministic sample data for linux-ops-mcp.

Creates (idempotently) inside the target directory:

* ``app.log`` — 60 plain-text log lines (10:00Z-10:59Z) telling one
  coherent incident story; byte-identical to Season 01/02's app.log.
* ``services.json`` — 5 services, exactly one failed (payment-service).
* ``metrics.db`` — SQLite ``metrics`` table: 8 hosts x 4 metrics;
  host-7's disk reads 96.4 percent.

Everything is deterministic — no randomness, no clock, no network — so
generated data is byte-identical on every machine and tool behavior is
reproducible in demos and tests.

Usage::

    python scripts/make_sample_data.py [--data-dir DIR]
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

# Allow running as a plain script (python scripts/make_sample_data.py) as
# well as an installed package: put src/ on sys.path if needed.
_SRC = Path(__file__).resolve().parents[1] / "src"
if str(_SRC) not in sys.path and (_SRC / "linux_ops_mcp").is_dir():
    sys.path.insert(0, str(_SRC))

from linux_ops_mcp.sample_data import DEFAULT_DATA_DIR, write_all  # noqa: E402


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Generate deterministic sample data for linux-ops-mcp.")
    parser.add_argument("--data-dir", type=Path, default=DEFAULT_DATA_DIR)
    args = parser.parse_args(argv)
    write_all(args.data_dir.expanduser().resolve())
    return 0


if __name__ == "__main__":
    sys.exit(main())
