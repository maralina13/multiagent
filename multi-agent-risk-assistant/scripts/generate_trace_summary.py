from __future__ import annotations

import json
from pathlib import Path
from typing import Any


ROOT_DIR = Path(__file__).resolve().parents[1]
SNAPSHOT_FILE = ROOT_DIR / "artifacts" / "last_state_snapshot.json"
OUTPUT_FILE = ROOT_DIR / "artifacts" / "workflow_trace.md"


def load_snapshot() -> dict[str, Any]:
    if not SNAPSHOT_FILE.exists():
        return {}
    return json.loads(SNAPSHOT_FILE.read_text(encoding="utf-8"))


def render(snapshot: dict[str, Any]) -> str:
    trace = snapshot.get("workflow_trace", [])
    lines = [
        "# Workflow Trace",
        "",
        "Эта сводка показывает, как общий `WorkflowState` проходил через агентов.",
        "",
        f"- Run ID: `{snapshot.get('run_id', 'unknown')}`",
        f"- Revision count: {snapshot.get('revision_count', 0)}",
        f"- Validation status: `{snapshot.get('validation', {}).get('status', 'unknown')}`",
        "",
        "| Step | Agent | Action | Details |",
        "| ---: | --- | --- | --- |",
    ]

    for item in trace:
        details = json.dumps(item.get("details", {}), ensure_ascii=False)
        lines.append(f"| {item.get('step')} | {item.get('agent')} | {item.get('action')} | `{details}` |")

    lines.extend(
        [
            "",
            "## Почему это важно",
            "",
            "Trace показывает не только финальный текст, но и маршрут выполнения workflow. "
            "По нему видно, что Critic Agent принимал routing decision, а состояние дорабатывалось несколькими агентами.",
            "",
        ]
    )
    return "\n".join(lines)


def main() -> None:
    OUTPUT_FILE.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT_FILE.write_text(render(load_snapshot()), encoding="utf-8")
    print(f"Saved workflow trace summary to {OUTPUT_FILE}")


if __name__ == "__main__":
    main()

