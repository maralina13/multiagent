from pathlib import Path


ROOT_DIR = Path(__file__).resolve().parents[1]
MEMORY_DIR = ROOT_DIR / "memory"
SKILLS_DIR = ROOT_DIR / "skills"


def read_markdown(path: Path) -> str:
    if not path.exists():
        return ""
    return path.read_text(encoding="utf-8").strip()


def load_memory() -> dict[str, str]:
    return {
        "agent_profile": read_markdown(MEMORY_DIR / "agent_profile.md"),
        "project_history": read_markdown(MEMORY_DIR / "project_history.md"),
        "risk_patterns": read_markdown(MEMORY_DIR / "risk_patterns.md"),
        "evaluation_log": read_markdown(MEMORY_DIR / "evaluation_log.md"),
    }


def load_skill(name: str) -> str:
    return read_markdown(SKILLS_DIR / name)

