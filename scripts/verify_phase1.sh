#!/usr/bin/env bash
set -euo pipefail

command -v uv >/dev/null 2>&1 || { echo "uv is required: https://docs.astral.sh/uv/" >&2; exit 1; }
python3 --version
uv lock
uv sync --extra dev --extra all
uv run pytest -q
uv run ruff check .
uv lock --check
