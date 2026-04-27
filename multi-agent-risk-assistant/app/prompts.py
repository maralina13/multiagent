from pathlib import Path


ROOT_DIR = Path(__file__).resolve().parents[1]
PROMPTS_DIR = ROOT_DIR / "prompts"


def load_prompt(file_name: str, fallback: str) -> str:
    path = PROMPTS_DIR / file_name
    if path.exists():
        return path.read_text(encoding="utf-8").strip()
    return fallback


REQUIREMENT_ANALYST_PROMPT = load_prompt(
    "requirement_analyst.md",
    "Ты Requirement Analyst Agent. Выдели цель проекта, требования, ограничения и неясные места.",
)

RISK_ANALYST_PROMPT = load_prompt(
    "risk_analyst.md",
    "Ты Risk Analyst Agent. Найди технические, временные, организационные, финансовые и коммуникационные риски.",
)

MITIGATION_PLANNER_PROMPT = load_prompt(
    "mitigation_planner.md",
    "Ты Mitigation Planner Agent. Составь конкретный план снижения рисков.",
)

CRITIC_PROMPT = load_prompt(
    "critic_validator.md",
    "Ты Critic / Validator Agent. Проверь полноту, обоснованность и качество результата.",
)

REPORT_WRITER_PROMPT = load_prompt(
    "report_writer.md",
    "Ты Report Writer Agent. Напиши понятный markdown-отчёт на русском языке.",
)
