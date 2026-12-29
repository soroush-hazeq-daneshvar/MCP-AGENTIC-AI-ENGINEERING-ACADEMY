# Fleet Team Regional — Season 08 project Makefile
#
# Fully offline: the simulated regions (the deterministic matrix), the
# logical clock (never the sleep), the scripted adversaries, the tiny
# pure-Python weights. No broker, no cloud, no SDK, no PyTorch.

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

battery: ## The scenarios alone (the honest scope stated)
	.venv/bin/fleet-team-regional battery

demo: ## The composed incident (the records' derivation)
	.venv/bin/fleet-team-regional demo

eval: ## The report (the families + the four blocks + the doctrine's lines)
	.venv/bin/fleet-team-regional eval

clean: ## Remove caches
	rm -rf .venv .pytest_cache src/**/*.egg-info
