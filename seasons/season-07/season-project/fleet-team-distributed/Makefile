# Fleet Team Distributed — Season 07 project Makefile
#
# Fully offline: stdlib transports (loopback), the scripted reasoners,
# the seeded scenarios. No broker, no cloud, no SDK.

.DEFAULT_GOAL := help
.PHONY: help install test battery demo eval clean

help: ## Show available targets
	@awk 'BEGIN {FS = ":.*?## "} /^[a-zA-Z_-]+:.*?## / {printf "  make %-8s %s\n", $$1, $$2}' $(MAKEFILE_LIST)

install: ## Create .venv and install the package (editable) + dev deps
	uv venv
	uv pip install -e ".[dev]"

test: ## The battery + the unit suite (pytest: the scenarios, the contracts)
	.venv/bin/pytest -q
	@echo "--- battery + unit suite green ---"

battery: ## The scenarios alone (the controls, proven; the honest scope)
	.venv/bin/fleet-team-distributed battery

demo: ## The composed incident (the merged chain, rendered)
	.venv/bin/fleet-team-distributed demo

eval: ## The report (the families + the boundary's block)
	.venv/bin/fleet-team-distributed eval

clean: ## Remove caches
	rm -rf .venv .pytest_cache src/**/*.egg-info
