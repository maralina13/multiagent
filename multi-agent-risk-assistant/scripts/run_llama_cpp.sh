#!/usr/bin/env bash
set -euo pipefail

export LLM_MODE=llama_cpp
export LLM_STRICT="${LLM_STRICT:-true}"
export LLAMA_CPP_BASE_URL="${LLAMA_CPP_BASE_URL:-http://localhost:8080}"
export LLAMA_CPP_MODEL="${LLAMA_CPP_MODEL:-Qwen3-4B-2507-GGUF}"
export LLAMA_CPP_TIMEOUT="${LLAMA_CPP_TIMEOUT:-300}"
export LLAMA_CPP_TEMPERATURE="${LLAMA_CPP_TEMPERATURE:-0.2}"
export LLAMA_CPP_MAX_TOKENS="${LLAMA_CPP_MAX_TOKENS:-2000}"

PYTHON_BIN="${PYTHON_BIN:-.venv/bin/python}"
"$PYTHON_BIN" scripts/llama_cpp_healthcheck.py
"$PYTHON_BIN" -m app.main --project-file examples/student_ai_project.md --llm-mode llama_cpp --strict-llm
