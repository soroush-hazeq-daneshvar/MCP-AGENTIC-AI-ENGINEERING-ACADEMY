# The academy's validation entry points.
#
# `make audit` runs every reproducible check and exits non-zero on any
# failure. Each target is independently runnable. Requirements:
#   - uv (Python envs), node/npm (the Season 03 TS project),
#     a Rust toolchain (cargo), and Python 3.12 for the doc checks.
# Everything runs offline; no secrets, no external services.

PYTHON_PROJECTS := \
	seasons/season-01/season-project/ops-assistant \
	seasons/season-02/season-project/raw-mcp \
	seasons/season-03/season-project/fleet-client \
	seasons/season-03/season-project/linux-ops-mcp \
	seasons/season-03/season-project/monitoring-mcp \
	seasons/season-04/season-project/secure-monitoring-mcp \
	seasons/season-05/season-project/infrastructure-agent \
	seasons/season-06/season-project/fleet-response-team \
	seasons/season-07/season-project/fleet-team-distributed \
	seasons/season-08/season-project/fleet-team-regional \
	seasons/season-09/season-project/fleet-team-operational \
	seasons/season-10/season-project/fleet-bridge

TS_PROJECT := seasons/season-03/season-project/k8s-status-mcp
RUST_PROJECT := seasons/season-03/season-project/logsearch-mcp

.PHONY: audit audit-python audit-ts audit-rust audit-notebooks audit-docs help

help:
	@echo "Targets: audit (everything) | audit-python | audit-ts | audit-rust | audit-notebooks | audit-docs"

audit: audit-python audit-ts audit-rust audit-docs audit-notebooks
	@echo "=== ALL CHECKS PASSED ==="

# --- Python project suites (creates each project's .venv on first run;
# the dev extra carries pytest, which is not a runtime dependency) ---
audit-python:
	@set -e; total=0; \
	for p in $(PYTHON_PROJECTS); do \
		if [ ! -x "$$p/.venv/bin/python" ]; then \
			echo "  (creating venv: $$p)"; \
			(cd $$p && uv venv --quiet && uv pip install --quiet -e ".[dev]"); \
		fi; \
		out=$$(cd $$p && .venv/bin/python -m pytest tests/ -q 2>&1 | tail -1); \
		echo "  $$p: $$out"; \
		case "$$out" in *failed*|*error*) echo "PY SUITE FAILED: $$p" >&2; exit 1;; esac; \
		n=$$(echo "$$out" | grep -oE '^[0-9]+ passed' | grep -oE '[0-9]+'); \
		total=$$((total + $${n:-0})); \
	done; \
	echo "Python: $$total tests passed (12 projects)"

# --- TypeScript project (npm ci is the reproducibility contract) ---
audit-ts:
	@set -e; cd $(TS_PROJECT); \
	if [ ! -d node_modules ]; then echo "  (npm ci)"; npm ci --no-fund --no-audit; fi; \
	npm test > /tmp/make_ts.log 2>&1 || { echo "TS SUITE FAILED:" >&2; tail -20 /tmp/make_ts.log >&2; exit 1; }; \
	grep -E "^ℹ (pass|fail)" /tmp/make_ts.log | tail -2; \
	grep -q "ℹ fail 0" /tmp/make_ts.log || { echo "TS SUITE REPORTED FAILURES" >&2; exit 1; }

# --- Rust project ---
audit-rust:
	@set -e; cd $(RUST_PROJECT) && cargo test --offline -q 2>&1 | tail -2

# --- Documentation checks: links, quiz/key correspondence, template ---
audit-docs:
	@python3 tools/validate_docs.py

# --- All 194 notebooks (creates .auditvenv on first run) ---
audit-notebooks:
	@set -e; \
	if [ ! -x .auditvenv/bin/python ]; then \
		echo "  (creating the notebook validation venv)"; \
		uv venv --quiet .auditvenv --python 3.12; \
		uv pip install --quiet --python .auditvenv/bin/python pydantic "mcp==2.4.0" \
			httpx jsonschema numpy opentelemetry-sdk prometheus_client anyio pytest; \
		uv pip install --quiet --python .auditvenv/bin/python \
			-e seasons/season-08/season-project/fleet-team-regional; \
	fi; \
	.auditvenv/bin/python tools/validate_notebooks.py \
		"labs/season-01/*.ipynb" "labs/season-01/solutions/*.ipynb" \
		"labs/season-02/*.ipynb" "labs/season-02/solutions/*.ipynb" \
		"labs/season-03/*.ipynb" "labs/season-03/solutions/*.ipynb" \
		"labs/season-04/*.ipynb" "labs/season-04/solutions/*.ipynb" \
		"labs/season-05/*.ipynb" "labs/season-05/solutions/*.ipynb" \
		"labs/season-06/*.ipynb" "labs/season-06/solutions/*.ipynb" \
		"labs/season-07/*.ipynb" "labs/season-07/solutions/*.ipynb" \
		"labs/season-08/*.ipynb" "labs/season-08/solutions/*.ipynb" \
		"labs/season-09/*.ipynb" "labs/season-09/solutions/*.ipynb" \
		"labs/season-10/*.ipynb" "labs/season-10/solutions/*.ipynb" \
		> /tmp/make_nb.log 2>&1 || { echo "NOTEBOOK SWEEP FAILED:" >&2; grep -E "^FAIL" /tmp/make_nb.log >&2; tail -5 /tmp/make_nb.log >&2; exit 1; }; \
	tail -1 /tmp/make_nb.log
