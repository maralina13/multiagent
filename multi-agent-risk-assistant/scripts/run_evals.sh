#!/usr/bin/env bash
set -euo pipefail

export LLM_MODE="${LLM_MODE:-mock}"
PYTHON_BIN="${PYTHON_BIN:-.venv/bin/python}"
"$PYTHON_BIN" evals/run_evals.py
