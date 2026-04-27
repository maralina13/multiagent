from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path


ROOT_DIR = Path(__file__).resolve().parents[1]
OUTPUT_FILE = ROOT_DIR / "artifacts" / "model_benchmark_summary.md"


def run_eval_for_model(model: str) -> dict:
    env = os.environ.copy()
    env["LLM_MODE"] = "llama_cpp"
    env["LLAMA_CPP_MODEL"] = model

    completed = subprocess.run(
        [sys.executable, "evals/run_evals.py"],
        cwd=ROOT_DIR,
        env=env,
        text=True,
        capture_output=True,
        timeout=900,
        check=False,
    )

    expected_file = ROOT_DIR / "evals" / "results" / f"llama_cpp_{model.replace('/', '_').replace(' ', '_')}_eval_results.json"
    if expected_file.exists():
        data = json.loads(expected_file.read_text(encoding="utf-8"))
    else:
        data = {
            "llm_mode": "llama_cpp",
            "case_count": 0,
            "success_rate": 0,
            "average_latency_ms": "failed",
            "results": [],
        }

    return {
        "model": model,
        "returncode": completed.returncode,
        "stdout": completed.stdout.strip(),
        "stderr": completed.stderr.strip(),
        "data": data,
    }


def render(results: list[dict]) -> str:
    lines = [
        "# Model Benchmark Summary",
        "",
        "Сводка сравнения моделей через `evals/run_evals.py` в режиме `LLM_MODE=llama_cpp`.",
        "",
        "| Model | Return code | Success rate | Avg latency ms | Case count |",
        "| --- | ---: | ---: | ---: | ---: |",
    ]

    for result in results:
        data = result["data"]
        lines.append(
            f"| {result['model']} | {result['returncode']} | {data.get('success_rate')} | "
            f"{data.get('average_latency_ms')} | {data.get('case_count')} |"
        )

    lines.extend(
        [
            "",
            "## Notes",
            "",
            "Если llama.cpp server не запущен, benchmark завершится с ошибкой. "
            "Для защиты можно оставить этот файл как подготовленный инструмент сравнения моделей.",
            "",
        ]
    )
    return "\n".join(lines)


def main() -> None:
    models_env = os.getenv("BENCHMARK_MODELS", "Qwen3-4B-2507-GGUF,Ministral-3B,Small-2B-4B")
    models = [model.strip() for model in models_env.split(",") if model.strip()]

    OUTPUT_FILE.parent.mkdir(parents=True, exist_ok=True)
    results = [run_eval_for_model(model) for model in models]
    OUTPUT_FILE.write_text(render(results), encoding="utf-8")
    print(f"Saved model benchmark summary to {OUTPUT_FILE}")


if __name__ == "__main__":
    main()

