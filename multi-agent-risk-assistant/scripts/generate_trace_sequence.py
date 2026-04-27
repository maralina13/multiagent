from __future__ import annotations

import json
from pathlib import Path
from typing import Any


ROOT_DIR = Path(__file__).resolve().parents[1]
SNAPSHOT_FILE = ROOT_DIR / "artifacts" / "last_state_snapshot.json"
OUTPUT_FILE = ROOT_DIR / "artifacts" / "workflow_trace_sequence.mmd"


AGENT_ALIASES = {
    "Requirement Analyst Agent": "Req",
    "Risk Analyst Agent": "Risk",
    "Mitigation Planner Agent": "Mit",
    "Critic / Validator Agent": "Critic",
    "Report Writer Agent": "Writer",
}


def load_snapshot() -> dict[str, Any]:
    if not SNAPSHOT_FILE.exists():
        return {}
    return json.loads(SNAPSHOT_FILE.read_text(encoding="utf-8"))


def render(snapshot: dict[str, Any]) -> str:
    trace = snapshot.get("workflow_trace", [])
    lines = [
        "sequenceDiagram",
        "    autonumber",
        "    participant Graph as LangGraph",
        "    participant State as WorkflowState",
        "    participant Req as Requirement Analyst",
        "    participant Risk as Risk Analyst",
        "    participant Mit as Mitigation Planner",
        "    participant Critic as Critic / Validator",
        "    participant Writer as Report Writer",
    ]

    for item in trace:
        alias = AGENT_ALIASES.get(item.get("agent"), "State")
        action = item.get("action", "step")
        lines.append(f"    Graph->>{alias}: {action}")
        lines.append(f"    {alias}->>State: update state")
        if action.startswith("route_to_"):
            next_step = item.get("details", {}).get("next_step", "unknown")
            lines.append(f"    Critic-->>Graph: next_step = {next_step}")

    return "\n".join(lines) + "\n"


def main() -> None:
    OUTPUT_FILE.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT_FILE.write_text(render(load_snapshot()), encoding="utf-8")
    print(f"Saved workflow trace sequence to {OUTPUT_FILE}")


if __name__ == "__main__":
    main()

