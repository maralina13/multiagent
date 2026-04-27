from __future__ import annotations

import sys
from pathlib import Path


ROOT_DIR = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT_DIR))

from app.agent_registry import AGENTS

OUTPUT_FILE = ROOT_DIR / "artifacts" / "agent_cards.md"


def main() -> None:
    OUTPUT_FILE.parent.mkdir(parents=True, exist_ok=True)
    lines = [
        "# Agent Cards",
        "",
        "Этот файл кратко описывает агентов, их prompt/skill-файлы и работу с общим state.",
        "",
    ]
    for agent in AGENTS:
        lines.extend(
            [
                f"## {agent.name}",
                "",
                f"- Node name: `{agent.node_name}`",
                f"- Prompt: `{agent.prompt_file}`",
                f"- Skill: `{agent.skill_file}`",
                f"- Output schema: `{agent.schema_file}`",
                f"- Reads state: {', '.join(f'`{item}`' for item in agent.reads_state)}",
                f"- Writes state: {', '.join(f'`{item}`' for item in agent.writes_state)}",
                f"- Purpose: {agent.purpose}",
                "",
            ]
        )
    OUTPUT_FILE.write_text("\n".join(lines), encoding="utf-8")
    print(f"Saved agent cards to {OUTPUT_FILE}")


if __name__ == "__main__":
    main()
