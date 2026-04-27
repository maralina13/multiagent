from __future__ import annotations

import json
from pathlib import Path
from typing import Any


ROOT_DIR = Path(__file__).resolve().parents[1]
AGENT_OUTPUTS_DIR = ROOT_DIR / "artifacts" / "agent_outputs"
SNAPSHOT_FILE = ROOT_DIR / "artifacts" / "last_state_snapshot.json"
OUTPUT_FILE = ROOT_DIR / "artifacts" / "agent_outputs_summary.md"


def load_last_run_id() -> str | None:
    if not SNAPSHOT_FILE.exists():
        return None
    snapshot = json.loads(SNAPSHOT_FILE.read_text(encoding="utf-8"))
    return snapshot.get("run_id")


def load_json(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def main() -> None:
    OUTPUT_FILE.parent.mkdir(parents=True, exist_ok=True)
    run_id = load_last_run_id()
    lines = [
        "# Agent Outputs Summary",
        "",
        f"- Last run_id: `{run_id or 'unknown'}`",
        "",
        "| Agent | File | LLM mode | LLM attempted | LLM used | Fallback reason |",
        "| --- | --- | --- | --- | --- | --- |",
    ]

    if run_id:
        run_dir = AGENT_OUTPUTS_DIR / run_id
        for path in sorted(run_dir.glob("*.json")):
            data = load_json(path)
            meta = data.get("meta", {})
            fallback = meta.get("fallback_reason") or "-"
            lines.append(
                f"| {data.get('agent')} | `{path.relative_to(ROOT_DIR)}` | `{meta.get('llm_mode')}` | "
                f"{meta.get('llm_attempted')} | {meta.get('llm_used')} | {fallback} |"
            )

    lines.extend(
        [
            "",
            "## Зачем это нужно",
            "",
            "Эти файлы показывают вход и выход каждого агента отдельно. "
            "Это удобно для отладки и для демонстрации, что workflow состоит из нескольких специализированных шагов.",
            "",
        ]
    )
    OUTPUT_FILE.write_text("\n".join(lines), encoding="utf-8")
    print(f"Saved agent outputs summary to {OUTPUT_FILE}")


if __name__ == "__main__":
    main()

