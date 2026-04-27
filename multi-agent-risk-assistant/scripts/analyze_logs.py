from __future__ import annotations

import json
from collections import defaultdict
from pathlib import Path
from statistics import mean
from typing import Any


ROOT_DIR = Path(__file__).resolve().parents[1]
LOG_FILE = ROOT_DIR / "logs" / "events.jsonl"
OUTPUT_FILE = ROOT_DIR / "artifacts" / "observability_summary.md"


def load_events() -> list[dict[str, Any]]:
    if not LOG_FILE.exists():
        return []

    events = []
    for line in LOG_FILE.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        events.append(json.loads(line))
    return events


def render_summary(events: list[dict[str, Any]]) -> str:
    finish_events = [event for event in events if event.get("event_type") == "agent_finish"]
    by_agent: dict[str, list[dict[str, Any]]] = defaultdict(list)
    validation_statuses = []

    for event in finish_events:
        by_agent[event.get("agent", "unknown")].append(event)
        if event.get("validation_status"):
            validation_statuses.append(event["validation_status"])

    lines = [
        "# Observability Summary",
        "",
        "Сводка построена по файлу `logs/events.jsonl`.",
        "",
        f"- Всего событий: {len(events)}",
        f"- Завершённых agent steps: {len(finish_events)}",
        f"- Уникальных run_id: {len({event.get('run_id') for event in events if event.get('run_id')})}",
        f"- Validation statuses: {', '.join(validation_statuses[-10:]) if validation_statuses else 'нет'}",
        "",
        "## Agent Metrics",
        "",
        "| Agent | Runs | Avg latency ms | Avg input length | Avg output length |",
        "| --- | ---: | ---: | ---: | ---: |",
    ]

    for agent, agent_events in sorted(by_agent.items()):
        latencies = [int(event.get("latency_ms") or 0) for event in agent_events]
        input_lengths = [int(event.get("input_length") or 0) for event in agent_events]
        output_lengths = [int(event.get("output_length") or 0) for event in agent_events]
        lines.append(
            f"| {agent} | {len(agent_events)} | {int(mean(latencies))} | {int(mean(input_lengths))} | {int(mean(output_lengths))} |"
        )

    lines.extend(
        [
            "",
            "## Как это использовать на защите",
            "",
            "Этот файл показывает, что система реально проходит через несколько агентов. "
            "Каждый агент пишет `agent_start` и `agent_finish`, а Critic / Validator Agent пишет `validation_status`.",
            "",
        ]
    )
    return "\n".join(lines)


def main() -> None:
    OUTPUT_FILE.parent.mkdir(parents=True, exist_ok=True)
    events = load_events()
    OUTPUT_FILE.write_text(render_summary(events), encoding="utf-8")
    print(f"Saved observability summary to {OUTPUT_FILE}")


if __name__ == "__main__":
    main()

