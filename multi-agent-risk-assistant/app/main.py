from __future__ import annotations

import argparse
import os
import uuid
from pathlib import Path

from app.exporters import save_report, save_risk_register, save_state_snapshot
from app.graph import build_graph
from app.llm_client import get_llm_mode, is_strict_llm
from app.state import WorkflowState


DEFAULT_PROJECT_DESCRIPTION = """
Учебная команда из 3 человек делает за 2 недели веб-приложение для управления задачами.
Нужно показать архитектуру, рабочий прототип, тестирование и финальный отчёт преподавателю.
Опыта с выбранным стеком мало, требования могут уточняться по ходу проекта.
"""


def run_workflow(project_description: str, max_revisions: int = 2) -> WorkflowState:
    app = build_graph()
    initial_state: WorkflowState = {
        "project_description": project_description.strip(),
        "revision_count": 0,
        "max_revisions": max_revisions,
        "run_id": str(uuid.uuid4()),
        "workflow_trace": [],
    }
    return app.invoke(initial_state)


def main() -> None:
    parser = argparse.ArgumentParser(description="Run Multi-Agent Project Risk Assistant.")
    parser.add_argument("--project", type=str, default=DEFAULT_PROJECT_DESCRIPTION)
    parser.add_argument("--project-file", type=Path, default=None)
    parser.add_argument("--max-revisions", type=int, default=2)
    parser.add_argument("--llm-mode", choices=["mock", "llama_cpp"], default=None)
    parser.add_argument("--llama-base-url", type=str, default=None)
    parser.add_argument("--llama-model", type=str, default=None)
    parser.add_argument("--llama-timeout", type=int, default=None)
    parser.add_argument("--llama-temperature", type=float, default=None)
    parser.add_argument("--llama-max-tokens", type=int, default=None)
    parser.add_argument("--strict-llm", action="store_true")
    parser.add_argument("--allow-fallback", action="store_true")
    args = parser.parse_args()

    if args.llm_mode is not None:
        os.environ["LLM_MODE"] = args.llm_mode
    if args.llama_base_url is not None:
        os.environ["LLAMA_CPP_BASE_URL"] = args.llama_base_url
    if args.llama_model is not None:
        os.environ["LLAMA_CPP_MODEL"] = args.llama_model
    if args.llama_timeout is not None:
        os.environ["LLAMA_CPP_TIMEOUT"] = str(args.llama_timeout)
    if args.llama_temperature is not None:
        os.environ["LLAMA_CPP_TEMPERATURE"] = str(args.llama_temperature)
    if args.llama_max_tokens is not None:
        os.environ["LLAMA_CPP_MAX_TOKENS"] = str(args.llama_max_tokens)
    if args.strict_llm:
        os.environ["LLM_STRICT"] = "true"
    if args.allow_fallback:
        os.environ["LLM_STRICT"] = "false"

    project_description = args.project
    if args.project_file is not None:
        project_description = args.project_file.read_text(encoding="utf-8")

    try:
        result = run_workflow(project_description, max_revisions=args.max_revisions)
    except Exception as error:
        print("Workflow failed.")
        print(f"LLM mode: {get_llm_mode()}")
        print(f"LLM strict: {is_strict_llm()}")
        print(f"Error: {error}")
        print("Hint: проверьте llama.cpp server и параметры LLAMA_CPP_BASE_URL / LLAMA_CPP_MODEL.")
        raise SystemExit(1) from error

    report_path = save_report(result["final_report"], result.get("run_id"))
    snapshot_path = save_state_snapshot(result)
    risk_register_path = save_risk_register(result.get("risks", []), result.get("run_id"))

    print("Workflow finished.")
    print(f"LLM mode: {get_llm_mode()}")
    print(f"LLM strict: {is_strict_llm()}")
    print(f"Validation status: {result['validation']['status']}")
    print(f"Revision count: {result.get('revision_count', 0)}")
    print(f"Report saved to: {report_path}")
    print(f"Latest report copy: {report_path.parent.parent / 'final_report.md'}")
    print(f"Risk register saved to: {risk_register_path}")
    print(f"State snapshot saved to: {snapshot_path}")


if __name__ == "__main__":
    main()
