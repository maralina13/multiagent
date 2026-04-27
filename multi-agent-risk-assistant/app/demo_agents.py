from __future__ import annotations

import argparse
import os
import uuid
from pathlib import Path
from typing import Any

from app.agents import (
    critic_validator,
    mitigation_planner,
    report_writer,
    requirement_analyst,
    risk_analyst,
)
from app.exporters import save_report, save_risk_register, save_state_snapshot
from app.llm_client import get_llm_mode, is_strict_llm
from app.state import WorkflowState


DEFAULT_DEMO_TEXT = """Команда из 3 студентов за 2 недели делает Telegram-бота для записи на консультации преподавателей. Нужно показать рабочий прототип, отчет и диаграммы. Опыта с ботами мало."""


def print_block(title: str) -> None:
    print("\n" + "=" * 80)
    print(title)
    print("=" * 80)


def print_list(items: list[str]) -> None:
    if not items:
        print("- не указано")
        return
    for item in items:
        print(f"- {item}")


def show_requirements(data: dict[str, Any]) -> None:
    print(f"Цель: {data.get('goal', 'не указано')}\n")
    print("Требования:")
    print_list(data.get("requirements", []))
    print("\nОграничения:")
    print_list(data.get("constraints", []))
    print("\nНеясные места:")
    print_list(data.get("unclear_points", []))


def show_risks(risks: list[dict[str, Any]]) -> None:
    for risk in risks:
        print(
            f"- {risk.get('id')}: [{risk.get('category')}] {risk.get('title')}\n"
            f"  probability={risk.get('probability')}, impact={risk.get('impact')}, "
            f"priority={risk.get('priority')}\n"
            f"  evidence: {risk.get('evidence')}"
        )


def show_plan(plan: list[dict[str, Any]]) -> None:
    for item in plan:
        print(
            f"- Risk {item.get('risk_id')}\n"
            f"  owner: {item.get('owner')}\n"
            f"  trigger: {item.get('trigger')}\n"
            f"  prevention: {item.get('prevention')}\n"
            f"  contingency: {item.get('contingency')}\n"
            f"  success_metric: {item.get('success_metric')}"
        )


def show_validation(validation: dict[str, Any], next_step: str | None) -> None:
    print(f"Статус: {validation.get('status')}")
    print(f"Причина: {validation.get('reason')}")
    print(f"Следующий шаг: {next_step or 'не указан'}")
    if validation.get("weak_points"):
        print("Слабые места:")
        print_list(validation["weak_points"])


def show_report_preview(report: str) -> None:
    lines = report.strip().splitlines()
    preview = "\n".join(lines[:80])
    print(preview)
    if len(lines) > 80:
        print("\n... отчет длинный, полный текст сохранен в reports/runs/ и последняя копия в reports/final_report.md")


def read_project_from_stdin() -> str:
    print("Введите идею проекта. Можно написать несколько строк.")
    print("Когда закончите, нажмите Enter на пустой строке.")
    print("\nПример: Команда из 3 студентов за 2 недели делает ...\n")
    lines: list[str] = []
    while True:
        try:
            line = input("> ")
        except EOFError:
            break
        if not line.strip():
            break
        lines.append(line)
    return "\n".join(lines).strip() or DEFAULT_DEMO_TEXT


def apply_llm_args(args: argparse.Namespace) -> None:
    os.environ["LLM_MODE"] = args.llm_mode
    os.environ["LLM_STRICT"] = "false" if args.allow_fallback else "true"
    os.environ.setdefault("LLAMA_CPP_TIMEOUT", str(args.llama_timeout))
    os.environ.setdefault("LLAMA_CPP_MAX_TOKENS", str(args.llama_max_tokens))
    os.environ.setdefault("LLAMA_CPP_JSON_MODE", "true")
    if args.llama_base_url:
        os.environ["LLAMA_CPP_BASE_URL"] = args.llama_base_url
    if args.llama_model:
        os.environ["LLAMA_CPP_MODEL"] = args.llama_model


def run_demo(project_description: str, max_revisions: int) -> WorkflowState:
    state: WorkflowState = {
        "project_description": project_description,
        "revision_count": 0,
        "max_revisions": max_revisions,
        "run_id": str(uuid.uuid4()),
        "workflow_trace": [],
    }

    print_block("Вход пользователя")
    print(project_description)
    print(f"\nLLM mode: {get_llm_mode()}")
    print(f"LLM strict: {is_strict_llm()}")

    print_block("1. Requirement Analyst Agent думает над требованиями")
    state = requirement_analyst(state)
    show_requirements(state.get("requirements", {}))

    print_block("2. Risk Analyst Agent ищет риски")
    state = risk_analyst(state)
    show_risks(state.get("risks", []))

    print_block("3. Mitigation Planner Agent составляет план")
    state = mitigation_planner(state)
    show_plan(state.get("mitigation_plan", []))

    while True:
        print_block("4. Critic / Validator Agent проверяет результат")
        state = critic_validator(state)
        next_step = state.get("next_step")
        show_validation(state.get("validation", {}), next_step)

        if next_step == "risk_analyst":
            print_block("Critic вернул workflow на Risk Analyst Agent")
            state = risk_analyst(state)
            show_risks(state.get("risks", []))
            continue
        if next_step == "mitigation_planner":
            print_block("Critic вернул workflow на Mitigation Planner Agent")
            state = mitigation_planner(state)
            show_plan(state.get("mitigation_plan", []))
            continue
        break

    print_block("5. Report Writer Agent собирает финальный отчет")
    state = report_writer(state)
    show_report_preview(state.get("final_report", ""))

    report_path = save_report(state["final_report"], state.get("run_id"))
    risk_register_path = save_risk_register(state.get("risks", []), state.get("run_id"))
    snapshot_path = save_state_snapshot(state)

    print_block("Готово")
    print(f"Новый финальный отчет: {report_path}")
    print(f"Последняя копия отчета: {report_path.parent.parent / 'final_report.md'}")
    print(f"Risk register: {risk_register_path}")
    print(f"State snapshot: {snapshot_path}")
    print(f"Run ID: {state['run_id']}")
    return state


def main() -> None:
    parser = argparse.ArgumentParser(description="Interactive agent demo.")
    parser.add_argument("--project", type=str, default=None)
    parser.add_argument("--project-file", type=Path, default=None)
    parser.add_argument("--max-revisions", type=int, default=2)
    parser.add_argument("--llm-mode", choices=["mock", "llama_cpp"], default="llama_cpp")
    parser.add_argument("--llama-base-url", type=str, default=None)
    parser.add_argument("--llama-model", type=str, default=None)
    parser.add_argument("--llama-timeout", type=int, default=300)
    parser.add_argument("--llama-max-tokens", type=int, default=2000)
    parser.add_argument("--allow-fallback", action="store_true")
    args = parser.parse_args()

    apply_llm_args(args)

    if args.project_file:
        project_description = args.project_file.read_text(encoding="utf-8").strip()
    elif args.project:
        project_description = args.project.strip()
    else:
        project_description = read_project_from_stdin()

    try:
        run_demo(project_description, args.max_revisions)
    except Exception as error:
        print_block("Ошибка")
        print(f"{error}")
        print("Проверьте, что llama.cpp server запущен и make healthcheck проходит.")
        raise SystemExit(1) from error


if __name__ == "__main__":
    main()
