from __future__ import annotations

import json
import os
import sys
import time
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT_DIR))

from app.main import run_workflow


EXPECTED_CATEGORIES = {"technical", "schedule", "organizational", "financial", "communication"}
CASES_FILE = ROOT_DIR / "evals" / "cases" / "project_cases.json"


def load_eval_cases() -> list[dict]:
    return json.loads(CASES_FILE.read_text(encoding="utf-8"))


def score_result(result: dict, latency_ms: int, expected_categories: set[str] | None = None) -> dict:
    expected = expected_categories or EXPECTED_CATEGORIES
    risks = result.get("risks", [])
    categories = {risk.get("category") for risk in risks}
    missing_categories = sorted(expected - categories)
    has_validation = result.get("validation", {}).get("status") == "approved"
    has_report = bool(result.get("final_report"))
    has_trace = bool(result.get("workflow_trace"))
    category_coverage = (len(expected) - len(missing_categories)) / len(expected) if expected else 0
    success = has_validation and has_report and len(missing_categories) == 0
    return {
        "risk_count": len(risks),
        "category_count": len(categories),
        "category_coverage": category_coverage,
        "missing_categories": missing_categories,
        "has_validation": has_validation,
        "has_report": has_report,
        "has_trace": has_trace,
        "revision_count": result.get("revision_count", 0),
        "latency_ms": latency_ms,
        "success": success,
    }


def main() -> None:
    output_dir = ROOT_DIR / "evals" / "results"
    output_dir.mkdir(parents=True, exist_ok=True)
    results = []
    cases = load_eval_cases()

    for case in cases:
        started_at = time.perf_counter()
        result = run_workflow(case["description"])
        latency_ms = int((time.perf_counter() - started_at) * 1000)
        expected = set(case.get("expected_categories") or EXPECTED_CATEGORIES)
        metrics = score_result(result, latency_ms, expected)
        results.append({"case_id": case["id"], "metrics": metrics})

    summary = {
        "llm_mode": os.getenv("LLM_MODE", "mock"),
        "case_count": len(results),
        "success_rate": sum(1 for item in results if item["metrics"]["success"]) / len(results),
        "average_category_coverage": sum(item["metrics"]["category_coverage"] for item in results) / len(results),
        "average_latency_ms": int(sum(item["metrics"]["latency_ms"] for item in results) / len(results)),
        "results": results,
    }

    mode = os.getenv("LLM_MODE", "mock").lower()
    model_name = os.getenv("LLAMA_CPP_MODEL", "mock-model").replace("/", "_").replace(" ", "_")
    output_path = output_dir / f"{mode}_{model_name}_eval_results.json"
    output_path.write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Saved eval results to {output_path}")


if __name__ == "__main__":
    main()
