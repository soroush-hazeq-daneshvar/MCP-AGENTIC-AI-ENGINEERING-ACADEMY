# monitoring-mcp — Season 03 project Makefile
#
# Standard workflow (fully offline):
#     make install && make data && make test
#
# Optional: run the server, or open it in the MCP Inspector:
#     make run-stdio
#     make run-http
#     make inspect
#
# Production path (documented, not required for the lab): PostgreSQL via
# container — see README.md ("From sqlite to PostgreSQL").

.DEFAULT_GOAL := help
.PHONY: help install data test run-stdio run-http inspect lint clean

help: ## Show available targets
	@awk 'BEGIN {FS = ":.*?## "} /^[a-zA-Z_-]+:.*?## / {printf "  make %-10s %s\n", $$1, $$2}' $(MAKEFILE_LIST)

install: ## Create .venv and install the package (editable) + dev deps
	python3.12 -m venv .venv
	.venv/bin/pip install -e ".[dev]"
	# If you use uv: uv venv && uv pip install -e ".[dev]"

data: ## Create + deterministically seed sample_data/metrics.db
	.venv/bin/python -m monitoring_mcp.db --db-path sample_data/metrics.db

test: ## Run the offline test suite (in-process Client(mcp); no network)
	.venv/bin/pytest -q

run-stdio: ## Start the MCP server on stdin/stdout (for a host or the Inspector)
	.venv/bin/python -m monitoring_mcp --transport stdio

run-http: ## Start the MCP server on streamable HTTP (127.0.0.1:8200/mcp)
	.venv/bin/python -m monitoring_mcp --transport streamable-http --host 127.0.0.1 --port 8200

inspect: ## Open the server in the MCP Inspector (needs npx on PATH)
	.venv/bin/mcp dev src/monitoring_mcp/server.py --with-editable .

lint: ## Byte-compile all sources as a cheap syntax check
	.venv/bin/python -m compileall -q src

clean: ## Remove caches and build artifacts
	rm -rf .pytest_cache src/monitoring_mcp.egg-info dist build
	find . -type d -name __pycache__ -prune -exec rm -rf {} +
