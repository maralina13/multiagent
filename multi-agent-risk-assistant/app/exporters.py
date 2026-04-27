from __future__ import annotations

import csv
import json
from datetime import datetime
from pathlib import Path
from typing import Any

from app.state import WorkflowState


ROOT_DIR = Path(__file__).resolve().parents[1]
REPORTS_DIR = ROOT_DIR / "reports"
ARTIFACTS_DIR = ROOT_DIR / "artifacts"


def _safe_run_id(run_id: str | None) -> str:
    return (run_id or "manual").replace("/", "_").replace("\\", "_")[:12]


def _timestamp() -> str:
    return datetime.now().strftime("%Y%m%d_%H%M%S")


def save_report(report: str, run_id: str | None = None) -> Path:
    REPORTS_DIR.mkdir(parents=True, exist_ok=True)
    runs_dir = REPORTS_DIR / "runs"
    runs_dir.mkdir(parents=True, exist_ok=True)
    unique_path = runs_dir / f"final_report_{_timestamp()}_{_safe_run_id(run_id)}.md"
    unique_path.write_text(report, encoding="utf-8")

    latest_path = REPORTS_DIR / "final_report.md"
    latest_path.write_text(report, encoding="utf-8")
    return unique_path


def save_state_snapshot(state: WorkflowState) -> Path:
    ARTIFACTS_DIR.mkdir(parents=True, exist_ok=True)
    path = ARTIFACTS_DIR / "last_state_snapshot.json"
    path.write_text(json.dumps(state, ensure_ascii=False, indent=2), encoding="utf-8")
    return path


def save_risk_register(risks: list[dict[str, Any]], run_id: str | None = None) -> Path:
    REPORTS_DIR.mkdir(parents=True, exist_ok=True)
    runs_dir = REPORTS_DIR / "runs"
    runs_dir.mkdir(parents=True, exist_ok=True)
    path = runs_dir / f"risk_register_{_timestamp()}_{_safe_run_id(run_id)}.csv"
    fieldnames = [
        "id",
        "category",
        "title",
        "probability",
        "impact",
        "score",
        "priority",
        "affected_area",
        "evidence",
    ]
    with path.open("w", encoding="utf-8", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=fieldnames)
        writer.writeheader()
        for risk in risks:
            writer.writerow({field: risk.get(field, "") for field in fieldnames})

    latest_path = REPORTS_DIR / "risk_register.csv"
    latest_path.write_text(path.read_text(encoding="utf-8"), encoding="utf-8")
    return path
