from __future__ import annotations

import json
from collections import defaultdict
from pathlib import Path
from typing import Any


ROOT_DIR = Path(__file__).resolve().parents[1]
AGENT_OUTPUTS_DIR = ROOT_DIR / "artifacts" / "agent_outputs"
SNAPSHOT_FILE = ROOT_DIR / "artifacts" / "last_state_snapshot.json"
OUTPUT_FILE = ROOT_DIR / "artifacts" / "llm_usage_summary.md"


def load_json(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def last_run_id() -> str | None:
    if not SNAPSHOT_FILE.exists():
        return None
    return load_json(SNAPSHOT_FILE).get("run_id")


def main() -> None:
    OUTPUT_FILE.parent.mkdir(parents=True, exist_ok=True)
    run_id = last_run_id()
    rows = []
    totals = defaultdict(int)

    if run_id:
        for path in sorted((AGENT_OUTPUTS_DIR / run_id).glob("*.json")):
            data = load_json(path)
            meta = data.get("meta", {})
            agent = data.get("agent", path.stem)
            attempted = bool(meta.get("llm_attempted"))
            used = bool(meta.get("llm_used"))
            fallback = meta.get("fallback_reason") or "-"
            totals["calls"] += 1
            totals["attempted"] += int(attempted)
            totals["used"] += int(used)
            totals["fallback"] += int(fallback != "-")
            rows.append(
                f"| {agent} | `{path.relative_to(ROOT_DIR)}` | {attempted} | {used} | {fallback} |"
            )

    lines = [
        "# LLM Usage Summary",
        "",
        f"- Run ID: `{run_id or 'unknown'}`",
        f"- Agent output files: {totals['calls']}",
        f"- LLM attempted: {totals['attempted']}",
        f"- LLM used: {totals['used']}",
        f"- Fallbacks: {totals['fallback']}",
        "",
        "| Agent | Artifact | LLM attempted | LLM used | Fallback reason |",
        "| --- | --- | --- | --- | --- |",
        *rows,
        "",
        "## Как читать",
        "",
        "`LLM attempted=true` означает, что агент был запущен в `LLM_MODE=llama_cpp` и пытался вызвать модель. "
        "`LLM used=true` означает, что структурированный ответ модели прошёл проверки и был принят.",
        "",
    ]
    OUTPUT_FILE.write_text("\n".join(lines), encoding="utf-8")
    print(f"Saved LLM usage summary to {OUTPUT_FILE}")


if __name__ == "__main__":
    main()

