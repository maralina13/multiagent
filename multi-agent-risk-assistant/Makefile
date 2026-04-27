PYTHON ?= .venv/bin/python

.PHONY: run run-llama demo evals test check check-offline artifacts prepare-defense web llama healthcheck benchmark docker-build docker-run compose-run compose-web

run:
	$(PYTHON) scripts/llama_cpp_healthcheck.py
	$(PYTHON) -m app.main --project-file examples/student_ai_project.md --llm-mode llama_cpp --strict-llm

run-llama:
	$(PYTHON) scripts/llama_cpp_healthcheck.py
	$(PYTHON) -m app.main --project-file examples/student_ai_project.md --llm-mode llama_cpp --llama-base-url "$${LLAMA_CPP_BASE_URL:-http://localhost:8080}" --llama-model "$${LLAMA_CPP_MODEL:-Qwen3-4B-2507-GGUF}" --strict-llm

demo:
	$(PYTHON) -m app.demo_agents

evals:
	LLM_MODE=llama_cpp LLM_STRICT=true $(PYTHON) evals/run_evals.py

test:
	$(PYTHON) -m pytest tests

check:
	bash scripts/check_project.sh

check-offline:
	LLM_MODE=mock LLM_STRICT=false $(PYTHON) -m pytest tests
	LLM_MODE=mock LLM_STRICT=false $(PYTHON) -m app.main --project-file examples/student_ai_project.md --llm-mode mock --allow-fallback

artifacts:
	$(PYTHON) scripts/generate_agent_cards.py
	$(PYTHON) scripts/summarize_agent_outputs.py
	$(PYTHON) scripts/summarize_llm_usage.py
	$(PYTHON) scripts/analyze_logs.py
	$(PYTHON) scripts/analyze_runs.py
	$(PYTHON) scripts/summarize_evals.py
	$(PYTHON) scripts/generate_trace_summary.py
	$(PYTHON) scripts/generate_trace_sequence.py
	$(PYTHON) scripts/generate_defense_index.py
	$(PYTHON) scripts/generate_dashboard.py

prepare-defense:
	bash scripts/prepare_defense.sh

web:
	$(PYTHON) -m app.web

llama:
	bash scripts/run_llama_cpp.sh

healthcheck:
	$(PYTHON) scripts/llama_cpp_healthcheck.py

benchmark:
	$(PYTHON) scripts/benchmark_models.py

docker-build:
	docker build -t multi-agent-risk-assistant .

docker-run:
	docker run --rm -v "$$(pwd)/reports:/app/reports" -v "$$(pwd)/logs:/app/logs" multi-agent-risk-assistant

compose-run:
	docker compose run --rm risk-assistant

compose-web:
	docker compose --profile web up risk-assistant-web
