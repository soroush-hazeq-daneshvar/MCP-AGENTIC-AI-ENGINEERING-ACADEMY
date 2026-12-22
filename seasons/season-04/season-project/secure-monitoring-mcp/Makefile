install:
	uv venv --quiet .venv
	uv pip install --python .venv/bin/python -e ".[dev]"

test:
	.venv/bin/python -m pytest -q

demo:
	.venv/bin/python -m secure_monitoring_mcp --demo

run:
	.venv/bin/python -m secure_monitoring_mcp

lint:
	.venv/bin/python -m compileall src -q

.PHONY: install test demo run lint
