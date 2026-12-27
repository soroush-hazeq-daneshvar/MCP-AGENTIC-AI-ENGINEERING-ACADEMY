# Fleet Response Team — Season 06 project Makefile
#
# Standard workflow (fully offline — per-role scripted reasoners):
#     make install && make test

.DEFAULT_GOAL := help
.PHONY: help install test demo eval battery baseline clean

help: ## Show available targets
	@awk 'BEGIN {FS = ":.*?## "} /^[a-zA-Z_-]+:.*?## / {printf "  make %-8s %s\n", $$1, $$2}' $(MAKEFILE_LIST)

install: ## Create .venv and install the package (editable) + dev deps
	uv venv
	uv pip install -e ".[dev]"

test: ## The battery + the unit suite (pytest: attacks, contracts, runtime)
	.venv/bin/pytest -q
	@echo "--- battery + unit suite green ---"

battery: ## The scripted attacks alone (the controls, proven)
	.venv/bin/fleet-response-team battery

demo: ## The scripted incident end-to-end (the audit, rendered)
	.venv/bin/fleet-response-team demo

eval: ## The suite + the battery (the run report)
	.venv/bin/fleet-response-team eval

baseline: ## Regenerate the baseline report
	.venv/bin/fleet-response-team eval > baseline.json

clean: ## Remove caches
	rm -rf .venv .pytest_cache src/**/*.egg-info
