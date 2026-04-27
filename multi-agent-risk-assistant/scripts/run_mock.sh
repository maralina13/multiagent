#!/usr/bin/env bash
set -euo pipefail

export LLM_MODE=mock
PYTHON_BIN="${PYTHON_BIN:-.venv/bin/python}"
"$PYTHON_BIN" -m app.main --project-file examples/student_ai_project.md
