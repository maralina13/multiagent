from __future__ import annotations

import json
from pathlib import Path
from typing import Any


ROOT_DIR = Path(__file__).resolve().parents[1]
AGENT_OUTPUTS_DIR = ROOT_DIR / "artifacts" / "agent_outputs"


def safe_name(value: str) -> str:
    return (
        value.lower()
        .replace("/", "_")
        .replace(" ", "_")
        .replace("-", "_")
        .replace("__", "_")
    )


def save_agent_output(run_id: str, agent_name: str, payload: dict[str, Any]) -> Path:
    run_dir = AGENT_OUTPUTS_DIR / run_id
    run_dir.mkdir(parents=True, exist_ok=True)
    base_name = safe_name(agent_name)
    index = len(sorted(run_dir.glob(f"*_{base_name}.json"))) + 1
    path = run_dir / f"{index:02d}_{base_name}.json"
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    return path


def relative_artifact_path(path: Path) -> str:
    return str(path.relative_to(ROOT_DIR))
