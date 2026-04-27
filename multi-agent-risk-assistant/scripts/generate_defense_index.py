from __future__ import annotations

from pathlib import Path


ROOT_DIR = Path(__file__).resolve().parents[1]
OUTPUT_FILE = ROOT_DIR / "artifacts" / "defense_index.md"


ITEMS = [
    ("README", "README.md", "Главная документация, запуск, диаграммы, понятия для защиты."),
    ("Финальный отчет", "reports/final_report.md", "Готовый отчет, который собрала система."),
    ("Risk register", "reports/risk_register.csv", "Та же таблица рисков, но в CSV."),
    ("State snapshot", "artifacts/last_state_snapshot.json", "Общий state после последнего запуска."),
    ("Agent cards", "artifacts/agent_cards.md", "Кратко: какие агенты есть и за что отвечают."),
    ("Agent outputs", "artifacts/agent_outputs_summary.md", "Что получил и что выдал каждый агент."),
    ("LLM usage", "artifacts/llm_usage_summary.md", "Где реально использовалась локальная LLM."),
    ("Prompt files", "prompts/requirement_analyst.md", "Отдельные system prompts агентов."),
    ("Output schemas", "schemas/requirements.schema.json", "Формат JSON-ответов от агентов."),
    ("Observability summary", "artifacts/observability_summary.md", "Краткая сводка по логам."),
    ("Run metrics", "artifacts/run_metrics.md", "Сколько времени занимали запуски."),
    ("Evals summary", "artifacts/evals_summary.md", "Результаты простых тестовых прогонов."),
    ("Workflow trace", "artifacts/workflow_trace.md", "Фактический путь по агентам."),
    ("Trace sequence", "artifacts/workflow_trace_sequence.mmd", "Sequence diagram по реальному trace."),
    ("Dashboard", "artifacts/dashboard.html", "Простой HTML-обзор проекта."),
    ("Architecture", "docs/architecture.md", "Как устроен проект."),
    ("Teacher mapping", "docs/teacher_requirements_mapping.md", "Где закрыты требования преподавателя."),
    ("Runbook", "docs/runbook.md", "Что запускать и что делать при ошибках."),
    ("Model comparison", "docs/model_comparison.md", "Почему выбрана эта модель."),
    ("Eval methodology", "docs/eval_methodology.md", "Как я проверяю качество."),
    ("Workflow graph", "docs/workflow_graph.mmd", "Отдельный Mermaid-граф workflow."),
    ("Glossary", "docs/glossary.md", "Краткий словарь понятий для защиты."),
    ("State schema", "docs/state_schema.json", "JSON Schema общего WorkflowState."),
    ("Eval cases", "evals/cases/project_cases.json", "Набор eval cases с ожидаемыми категориями."),
]


def main() -> None:
    OUTPUT_FILE.parent.mkdir(parents=True, exist_ok=True)
    lines = [
        "# Defense Index",
        "",
        "Это короткое оглавление: какие файлы лучше открыть на защите и зачем.",
        "",
        "| Артефакт | Файл | Зачем нужен | Статус |",
        "| --- | --- | --- | --- |",
    ]
    for title, relative_path, description in ITEMS:
        exists = "OK" if (ROOT_DIR / relative_path).exists() else "missing"
        lines.append(f"| {title} | `{relative_path}` | {description} | {exists} |")

    lines.extend(
        [
            "",
            "## Минимальная последовательность демонстрации",
            "",
            "1. Показать, что real run уже был: `reports/final_report.md` и `artifacts/llm_usage_summary.md`.",
            "2. Открыть `README.md` и показать общий workflow.",
            "3. Открыть `app/graph.py`, если преподаватель спросит про LangGraph.",
            "4. Открыть `artifacts/workflow_trace.md`, чтобы показать порядок агентов.",
            "5. Открыть `artifacts/observability_summary.md`, чтобы показать логи.",
            "6. При вопросах открыть `docs/teacher_requirements_mapping.md`.",
            "",
        ]
    )
    OUTPUT_FILE.write_text("\n".join(lines), encoding="utf-8")
    print(f"Saved defense index to {OUTPUT_FILE}")


if __name__ == "__main__":
    main()
