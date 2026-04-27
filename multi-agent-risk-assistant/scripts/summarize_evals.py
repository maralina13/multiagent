from __future__ import annotations

import json
from pathlib import Path
from typing import Any


ROOT_DIR = Path(__file__).resolve().parents[1]
RESULTS_DIR = ROOT_DIR / "evals" / "results"
OUTPUT_FILE = ROOT_DIR / "artifacts" / "evals_summary.md"


def load_result_files() -> list[Path]:
    return sorted(RESULTS_DIR.glob("*_eval_results.json"))


def load_json(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def normalize_eval_data(data: Any) -> dict[str, Any]:
    if isinstance(data, dict):
        return data

    if isinstance(data, list):
        results = data
        success_count = sum(1 for item in results if item.get("metrics", {}).get("has_validation"))
        return {
            "llm_mode": "legacy",
            "case_count": len(results),
            "success_rate": success_count / len(results) if results else 0,
            "average_latency_ms": "unknown",
            "results": results,
        }

    return {
        "llm_mode": "unknown",
        "case_count": 0,
        "success_rate": 0,
        "average_latency_ms": "unknown",
        "results": [],
    }


def render_summary(files: list[Path]) -> str:
    lines = [
        "# Evals Summary",
        "",
        "Сводка по eval-запускам из папки `evals/results/`.",
        "",
    ]

    if not files:
        lines.append("Файлы eval results пока не найдены.")
        return "\n".join(lines)

    for path in files:
        data = normalize_eval_data(load_json(path))
        lines.extend(
            [
                f"## {path.name}",
                "",
                f"- LLM mode: `{data.get('llm_mode', 'unknown')}`",
                f"- Case count: {data.get('case_count', 0)}",
                f"- Success rate: {data.get('success_rate', 0)}",
                f"- Average latency ms: {data.get('average_latency_ms', 'unknown')}",
                "",
                "| Case | Success | Risks | Categories | Missing categories | Latency ms | Revisions |",
                "| --- | --- | ---: | ---: | --- | ---: | ---: |",
            ]
        )
        for item in data.get("results", []):
            metrics = item.get("metrics", {})
            missing = ", ".join(metrics.get("missing_categories", [])) or "-"
            success = metrics.get("success")
            if success is None:
                success = metrics.get("has_validation", "-")
            latency = metrics.get("latency_ms")
            if latency is None:
                latency = "-"
            lines.append(
                f"| {item.get('case_id')} | {success} | {metrics.get('risk_count')} | "
                f"{metrics.get('category_count')} | {missing} | {latency} | {metrics.get('revision_count')} |"
            )
        lines.append("")

    lines.extend(
        [
            "## Как это использовать на защите",
            "",
            "Эта сводка показывает, что система проверяется не на одном ручном примере, "
            "а на наборе eval cases с простыми метриками качества.",
            "",
        ]
    )
    return "\n".join(lines)


def main() -> None:
    OUTPUT_FILE.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT_FILE.write_text(render_summary(load_result_files()), encoding="utf-8")
    print(f"Saved evals summary to {OUTPUT_FILE}")


if __name__ == "__main__":
    main()
