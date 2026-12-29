# Fleet Bridge — Season 10 project Makefile
#
# Fully offline: the fixture targets (never the real services), the
# synthesized traces (honestly labeled), the fixture training. No broker,
# no cloud, no SDK, no PyTorch. NO REAL EVENTS — the bridge is built
# from the tested side.

.DEFAULT_GOAL := help
.PHONY: help install test battery demo eval clean

help: ## Show available targets
	@awk 'BEGIN {FS = ":.*?## "} /^[a-zA-Z_-]+:.*?## / {printf "  make %-8s %s\n", $$1, $$2}' $(MAKEFILE_LIST)

install: ## Create .venv and install the package (editable) + dev deps
	uv venv
	uv pip install -e ".[dev]"

test: ## The battery + the unit suite (pytest)
	.venv/bin/pytest -q
	@echo "--- battery + unit suite green ---"

battery: ## The bridge branch alone (the honest state displayed)
	.venv/bin/fleet-bridge battery

demo: ## The bridged game-day (the records' derivation + the preamble)
	.venv/bin/fleet-bridge demo

eval: ## The report (the bridge's block + the doctrine's lines)
	.venv/bin/fleet-bridge eval

clean: ## Remove caches
	rm -rf .venv .pytest_cache src/**/*.egg-info
