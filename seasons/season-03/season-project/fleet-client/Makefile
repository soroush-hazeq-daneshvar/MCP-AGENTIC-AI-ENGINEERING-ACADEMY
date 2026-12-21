# fleet-client — Season 03 project Makefile
#
# Standard workflow (fully offline):
#     make install && make test
#     make demo
#
# The fleet is three sibling projects; `install` makes all three editable
# in one venv so the client can import both servers for in-process mode.

.DEFAULT_GOAL := help
.PHONY: help install test demo registry lint clean

help: ## Show available targets
	@awk 'BEGIN {FS = ":.*?## "} /^[a-zA-Z_-]+:.*?## / {printf "  make %-10s %s\n", $$1, $$2}' $(MAKEFILE_LIST)

install: ## Create .venv and install fleet-client + both sibling servers (editable) + dev deps
	python3.12 -m venv .venv
	.venv/bin/pip install -e "../linux-ops-mcp" -e "../monitoring-mcp" -e ".[dev]"
	# If you use uv: uv venv && uv pip install -e "../linux-ops-mcp" -e "../monitoring-mcp" -e ".[dev]"

test: ## Run the offline test suite (in-process servers; no network)
	.venv/bin/pytest -q

demo: ## Run the scripted multi-server transcript (in-process, offline)
	.venv/bin/python -m fleet_client demo

demo-http: ## Run the same transcript over streamable HTTP (start both servers' run-http first)
	.venv/bin/python -m fleet_client demo \
		--http linux-ops=http://127.0.0.1:8100/mcp \
		--http monitoring=http://127.0.0.1:8200/mcp

registry: ## Connect in-process and print the namespaced tool registry
	.venv/bin/python -m fleet_client registry

lint: ## Byte-compile all sources as a cheap syntax check
	.venv/bin/python -m compileall -q src

clean: ## Remove caches and build artifacts
	rm -rf .pytest_cache src/fleet_client.egg-info dist build sample_data
	find . -type d -name __pycache__ -prune -exec rm -rf {} +
