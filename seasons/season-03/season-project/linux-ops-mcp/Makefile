# linux-ops-mcp — Season 03 project Makefile
#
# Standard workflow (fully offline):
#     make install && make data && make test
#
# Optional: run the server, or open it in the MCP Inspector:
#     make run-stdio
#     make run-http
#     make inspect

.DEFAULT_GOAL := help
.PHONY: help install data test run-stdio run-http inspect lint clean

help: ## Show available targets
	@awk 'BEGIN {FS = ":.*?## "} /^[a-zA-Z_-]+:.*?## / {printf "  make %-10s %s\n", $$1, $$2}' $(MAKEFILE_LIST)

install: ## Create .venv and install the package (editable) + dev deps
	python3.12 -m venv .venv
	.venv/bin/pip install -e ".[dev]"
	# If you use uv: uv venv && uv pip install -e ".[dev]"

data: ## Generate deterministic sample data (app.log, services.json, metrics.db)
	.venv/bin/python scripts/make_sample_data.py

test: ## Run the offline test suite (in-process Client(mcp); no network)
	.venv/bin/pytest -q

run-stdio: ## Start the MCP server on stdin/stdout (for a host or the Inspector)
	.venv/bin/python -m linux_ops_mcp --transport stdio

run-http: ## Start the MCP server on streamable HTTP (127.0.0.1:8100/mcp)
	.venv/bin/python -m linux_ops_mcp --transport streamable-http --host 127.0.0.1 --port 8100

inspect: ## Open the server in the MCP Inspector (needs npx on PATH)
	.venv/bin/mcp dev src/linux_ops_mcp/server.py --with-editable .

lint: ## Byte-compile all sources as a cheap syntax check
	.venv/bin/python -m compileall -q src

clean: ## Remove caches and build artifacts
	rm -rf .pytest_cache src/linux_ops_mcp.egg-info dist build
	find . -type d -name __pycache__ -prune -exec rm -rf {} +
