from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class AgentSpec:
    name: str
    node_name: str
    prompt_file: str
    skill_file: str
    schema_file: str
    reads_state: tuple[str, ...]
    writes_state: tuple[str, ...]
    purpose: str


AGENTS = [
    AgentSpec(
        name="Requirement Analyst Agent",
        node_name="requirement_analyst",
        prompt_file="prompts/requirement_analyst.md",
        skill_file="skills/extract_requirements.md",
        schema_file="schemas/requirements.schema.json",
        reads_state=("project_description",),
        writes_state=("requirements", "workflow_trace"),
        purpose="Выделяет цель, требования, ограничения и неясные места.",
    ),
    AgentSpec(
        name="Risk Analyst Agent",
        node_name="risk_analyst",
        prompt_file="prompts/risk_analyst.md",
        skill_file="skills/identify_risks.md",
        schema_file="schemas/risks.schema.json",
        reads_state=("project_description", "requirements", "validation"),
        writes_state=("risks", "workflow_trace"),
        purpose="Находит технические, временные, организационные, финансовые и коммуникационные риски.",
    ),
    AgentSpec(
        name="Mitigation Planner Agent",
        node_name="mitigation_planner",
        prompt_file="prompts/mitigation_planner.md",
        skill_file="skills/create_mitigation_plan.md",
        schema_file="schemas/mitigation_plan.schema.json",
        reads_state=("project_description", "risks"),
        writes_state=("mitigation_plan", "workflow_trace"),
        purpose="Создаёт prevention, contingency, trigger, owner и success metric для каждого риска.",
    ),
    AgentSpec(
        name="Critic / Validator Agent",
        node_name="critic_validator",
        prompt_file="prompts/critic_validator.md",
        skill_file="skills/validate_report.md",
        schema_file="schemas/validation.schema.json",
        reads_state=("requirements", "risks", "mitigation_plan", "revision_count"),
        writes_state=("validation", "next_step", "revision_count", "workflow_trace"),
        purpose="Проверяет покрытие рисков и управляет routing decision.",
    ),
    AgentSpec(
        name="Report Writer Agent",
        node_name="report_writer",
        prompt_file="prompts/report_writer.md",
        skill_file="skills/build_risk_matrix.md",
        schema_file="markdown report",
        reads_state=("project_description", "requirements", "risks", "mitigation_plan", "validation", "workflow_trace"),
        writes_state=("final_report", "workflow_trace"),
        purpose="Собирает финальный markdown-отчёт.",
    ),
]
