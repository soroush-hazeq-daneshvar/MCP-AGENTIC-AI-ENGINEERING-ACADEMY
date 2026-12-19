# Ops Assistant — Season 01 project Makefile
#
# Standard workflow (fully offline):
#     make install && make data && make test
#
# Optional live run:
#     ollama serve           # in another terminal (or start the desktop app)
#     ollama pull llama3.2   # ~2 GB, one-time download
#     make run
#
# Offline demo (no Ollama needed):
#     OPS_ASSISTANT_FAKE=1 make run

.DEFAULT_GOAL := help
.PHONY: help install data test run lint clean

help: ## Show available targets
	@awk 'BEGIN {FS = ":.*?## "} /^[a-zA-Z_-]+:.*?## / {printf "  make %-8s %s\n", $$1, $$2}' $(MAKEFILE_LIST)

install: ## Create .venv and install the package (editable) + dev deps
	uv venv
	uv pip install -e ".[dev]"
	# No uv? Plain pip works just as well:
	#   python3.12 -m venv .venv
	#   .venv/bin/pip install -e ".[dev]"

data: ## Generate deterministic sample data (app.log, services.json, metrics.db)
	.venv/bin/python scripts/make_sample_data.py

test: ## Run the offline test suite (no Ollama required)
	.venv/bin/pytest -q

run: ## Start the interactive CLI (needs `ollama serve` + `ollama pull llama3.2`)
	.venv/bin/python -m ops_assistant.cli

lint: ## Byte-compile all sources as a cheap syntax check
	.venv/bin/python -m compileall -q src

clean: ## Remove caches and build artifacts
	rm -rf .pytest_cache src/ops_assistant.egg-info dist build
	find . -type d -name __pycache__ -prune -exec rm -rf {} +
