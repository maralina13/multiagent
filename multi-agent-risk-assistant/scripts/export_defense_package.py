from __future__ import annotations

import shutil
from pathlib import Path


ROOT_DIR = Path(__file__).resolve().parents[1]
PACKAGE_DIR = ROOT_DIR / "artifacts" / "defense_package"


FILES = [
    "README.md",
    "reports/final_report.md",
    "reports/risk_register.csv",
    "artifacts/last_state_snapshot.json",
    "artifacts/agent_cards.md",
    "artifacts/agent_outputs_summary.md",
    "artifacts/llm_usage_summary.md",
    "artifacts/observability_summary.md",
    "artifacts/run_metrics.md",
    "artifacts/evals_summary.md",
    "artifacts/workflow_trace.md",
    "artifacts/workflow_trace_sequence.mmd",
    "artifacts/defense_index.md",
    "artifacts/dashboard.html",
    "docs/architecture.md",
    "docs/teacher_requirements_mapping.md",
    "docs/runbook.md",
    "docs/model_comparison.md",
    "docs/eval_methodology.md",
    "docs/workflow_graph.mmd",
    "docs/glossary.md",
    "docs/state_schema.json",
    "evals/cases/project_cases.json",
    "prompts/requirement_analyst.md",
    "prompts/risk_analyst.md",
    "prompts/mitigation_planner.md",
    "prompts/critic_validator.md",
    "prompts/report_writer.md",
    "schemas/requirements.schema.json",
    "schemas/risks.schema.json",
    "schemas/mitigation_plan.schema.json",
    "schemas/validation.schema.json",
]


def main() -> None:
    if PACKAGE_DIR.exists():
        shutil.rmtree(PACKAGE_DIR)
    PACKAGE_DIR.mkdir(parents=True, exist_ok=True)

    copied = 0
    for relative_path in FILES:
        source = ROOT_DIR / relative_path
        if not source.exists():
            continue
        destination = PACKAGE_DIR / relative_path
        destination.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(source, destination)
        copied += 1

    print(f"Exported {copied} files to {PACKAGE_DIR}")


if __name__ == "__main__":
    main()
