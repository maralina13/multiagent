#!/usr/bin/env bash
set -euo pipefail

PYTHON_BIN="${PYTHON_BIN:-.venv/bin/python}"

"$PYTHON_BIN" -m compileall app evals tests scripts
"$PYTHON_BIN" -m pytest tests
"$PYTHON_BIN" scripts/llama_cpp_healthcheck.py
"$PYTHON_BIN" -m app.main --project-file examples/student_ai_project.md --llm-mode llama_cpp --strict-llm
LLM_MODE=llama_cpp LLM_STRICT=true "$PYTHON_BIN" evals/run_evals.py
"$PYTHON_BIN" scripts/generate_agent_cards.py
"$PYTHON_BIN" scripts/summarize_agent_outputs.py
"$PYTHON_BIN" scripts/summarize_llm_usage.py
"$PYTHON_BIN" scripts/analyze_logs.py
"$PYTHON_BIN" scripts/analyze_runs.py
"$PYTHON_BIN" scripts/summarize_evals.py
"$PYTHON_BIN" scripts/generate_trace_summary.py
"$PYTHON_BIN" scripts/generate_trace_sequence.py
"$PYTHON_BIN" scripts/generate_defense_index.py
"$PYTHON_BIN" scripts/generate_dashboard.py
"$PYTHON_BIN" scripts/export_defense_package.py

echo "Defense package is ready: artifacts/defense_package"
