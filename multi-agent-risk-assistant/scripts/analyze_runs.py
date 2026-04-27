from __future__ import annotations

import json
from collections import defaultdict
from pathlib import Path
from statistics import mean
from typing import Any


ROOT_DIR = Path(__file__).resolve().parents[1]
LOG_FILE = ROOT_DIR / "logs" / "events.jsonl"
OUTPUT_FILE = ROOT_DIR / "artifacts" / "run_metrics.md"


def load_events() -> list[dict[str, Any]]:
    if not LOG_FILE.exists():
        return []
    return [json.loads(line) for line in LOG_FILE.read_text(encoding="utf-8").splitlines() if line.strip()]


def render(events: list[dict[str, Any]]) -> str:
    by_run: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for event in events:
        run_id = event.get("run_id")
        if run_id:
            by_run[run_id].append(event)

    lines = [
        "# Run Metrics",
        "",
        "Сводка по отдельным workflow runs из `logs/events.jsonl`.",
        "",
        "| Run ID | Agent finishes | Total latency ms | Validation statuses |",
        "| --- | ---: | ---: | --- |",
    ]

    for run_id, run_events in list(by_run.items())[-20:]:
        finishes = [event for event in run_events if event.get("event_type") == "agent_finish"]
        total_latency = sum(int(event.get("latency_ms") or 0) for event in finishes)
        statuses = [event.get("validation_status") for event in finishes if event.get("validation_status")]
        lines.append(
            f"| `{run_id}` | {len(finishes)} | {total_latency} | {', '.join(statuses) or '-'} |"
        )

    if by_run:
        finish_counts = [
            len([event for event in run_events if event.get("event_type") == "agent_finish"])
            for run_events in by_run.values()
        ]
        lines.extend(
            [
                "",
                "## Aggregate",
                "",
                f"- Runs: {len(by_run)}",
                f"- Average agent finishes per run: {mean(finish_counts):.2f}",
                "",
            ]
        )

    return "\n".join(lines)


def main() -> None:
    OUTPUT_FILE.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT_FILE.write_text(render(load_events()), encoding="utf-8")
    print(f"Saved run metrics to {OUTPUT_FILE}")


if __name__ == "__main__":
    main()

