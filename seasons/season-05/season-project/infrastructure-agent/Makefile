# Infrastructure Agent — Season 05 project Makefile
#
# Standard workflow (fully offline — the scripted reasoner, no Ollama):
#     make install && make test
#
# Offline demo (no Ollama, no network — the in-process fleet simulator):
#     make demo
#
# Optional live run (the real Ollama drives the loop; the controls still
# gate every action):
#     ollama serve           # in another terminal (or the desktop app)
#     ollama pull llama3.2   # ~2 GB, one-time download
#     .venv/bin/infrastructure-agent --goal "Investigate payment-service." --live

.DEFAULT_GOAL := help
.PHONY: help install test demo lint clean

help: ## Show available targets
	@awk 'BEGIN {FS = ":.*?## "} /^[a-zA-Z_-]+:.*?## / {printf "  make %-8s %s\n", $$1, $$2}' $(MAKEFILE_LIST)

install: ## Create .venv and install the package (editable) + dev deps
	uv venv
	uv pip install -e ".[dev]"
	# No uv? Plain pip works just as well:
	#   python3.12 -m venv .venv
	#   .venv/bin/pip install -e ".[dev]"

test: ## Run the offline test suite (scripted reasoner, in-process fleet)
	.venv/bin/pytest -q

demo: ## Run the scripted end-to-end demo (fully offline)
	.venv/bin/infrastructure-agent --goal "Investigate the payment-service incident on host-7." --scripted

lint: ## Byte-compile all sources as a cheap syntax check
	.venv/bin/python -m compileall -q src

clean: ## Remove caches and build artifacts
	rm -rf .pytest_cache src/infrastructure_agent.egg-info dist build
	find . -type d -name __pycache__ -prune -exec rm -rf {} +
