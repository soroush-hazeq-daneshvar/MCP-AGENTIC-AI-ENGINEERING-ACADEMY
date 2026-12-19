# Raw MCP — Season 02 project Makefile
#
# Standard workflow (fully offline):
#     make install && make data && make test
#
# Optional: run the server on stdin/stdout or HTTP:
#     make run-stdio
#     make run-http

.DEFAULT_GOAL := help
.PHONY: help install data test run-stdio run-http lint clean

help: ## Show available targets
	@awk 'BEGIN {FS = ":.*?## "} /^[a-zA-Z_-]+:.*?## / {printf "  make %-8s %s\n", $$1, $$2}' $(MAKEFILE_LIST)

install: ## Create .venv and install the package (editable) + dev deps
	python3.12 -m venv .venv
	.venv/bin/pip install -e ".[dev]"
	# If you use uv: uv venv && uv pip install -e ".[dev]"

data: ## Generate deterministic sample data (app.log, services.json, metrics.db)
	.venv/bin/python scripts/make_sample_data.py

test: ## Run the offline test suite (no Ollama, no network required)
	.venv/bin/pytest -q

run-stdio: ## Start the MCP server on stdin/stdout (for MCP Inspector or pipe clients)
	.venv/bin/python -m raw_mcp --transport stdio

run-http: ## Start the MCP server on HTTP (localhost:8000)
	.venv/bin/python -m raw_mcp --transport http --port 8000

demo: ## Run the scripted end-to-end client demo against a local HTTP server
	.venv/bin/python -m raw_mcp --demo

lint: ## Byte-compile all sources as a cheap syntax check
	.venv/bin/python -m compileall -q src

clean: ## Remove caches and build artifacts
	rm -rf .pytest_cache src/raw_mcp.egg-info dist build
	find . -type d -name __pycache__ -prune -exec rm -rf {} +
