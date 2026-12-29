# Fleet Team Operational — Season 09 project Makefile
#
# Fully offline: the seeded weather (the logical clock), the scripted
# adversaries, the fixture contracts, the lab-scale serving. No broker,
# no cloud, no SDK, no PyTorch.

.DEFAULT_GOAL := help
.PHONY: help install test battery demo eval clean

help: ## Show available targets
	@awk 'BEGIN {FS = ":.*?## "} /^[a-zA-Z_-]+:.*?## / {printf "  make %-8s %s\n", $$1, $$2}' $(MAKEFILE_LIST)

install: ## Create .venv and install the package (editable) + the S08 substrate + dev deps
	uv venv
	uv pip install -e ".[dev]" \
	  -e ../season-08/season-project/fleet-team-regional

test: ## The battery + the unit suite (pytest)
	.venv/bin/pytest -q
	@echo "--- battery + unit suite green ---"

battery: ## The scenarios alone (the honest scope stated)
	.venv/bin/fleet-team-operational battery

demo: ## The game-day (the four phases, the records' derivation)
	.venv/bin/fleet-team-operational demo

eval: ## The report (the four blocks + the doctrine's lines)
	.venv/bin/fleet-team-operational eval

clean: ## Remove caches
	rm -rf .venv .pytest_cache src/**/*.egg-info
