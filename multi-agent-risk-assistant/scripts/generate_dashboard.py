from __future__ import annotations

import html
import json
from pathlib import Path


ROOT_DIR = Path(__file__).resolve().parents[1]
OUTPUT_FILE = ROOT_DIR / "artifacts" / "dashboard.html"


def read_text(path: Path, default: str = "") -> str:
    if not path.exists():
        return default
    return path.read_text(encoding="utf-8")


def load_snapshot() -> dict:
    path = ROOT_DIR / "artifacts" / "last_state_snapshot.json"
    if not path.exists():
        return {}
    return json.loads(path.read_text(encoding="utf-8"))


def render() -> str:
    snapshot = load_snapshot()
    validation = snapshot.get("validation", {})
    risks = snapshot.get("risks", [])
    trace = snapshot.get("workflow_trace", [])
    revision_count = snapshot.get("revision_count", 0)

    report = read_text(ROOT_DIR / "reports" / "final_report.md", "Отчёт ещё не создан.")
    observability = read_text(ROOT_DIR / "artifacts" / "observability_summary.md", "Observability summary ещё не создан.")
    evals = read_text(ROOT_DIR / "artifacts" / "evals_summary.md", "Evals summary ещё не создан.")

    risk_rows = "\n".join(
        f"<tr><td>{html.escape(str(risk.get('id', '')))}</td>"
        f"<td>{html.escape(str(risk.get('category', '')))}</td>"
        f"<td>{html.escape(str(risk.get('title', '')))}</td>"
        f"<td>{html.escape(str(risk.get('score', '')))}</td>"
        f"<td>{html.escape(str(risk.get('priority', '')))}</td></tr>"
        for risk in risks
    )
    trace_rows = "\n".join(
        f"<tr><td>{html.escape(str(item.get('step', '')))}</td>"
        f"<td>{html.escape(str(item.get('agent', '')))}</td>"
        f"<td>{html.escape(str(item.get('action', '')))}</td></tr>"
        for item in trace
    )

    return f"""<!doctype html>
<html lang="ru">
<head>
  <meta charset="utf-8">
  <title>Multi-Agent Risk Assistant Dashboard</title>
  <style>
    body {{
      font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif;
      margin: 0;
      color: #172026;
      background: #f6f7f9;
    }}
    header {{
      background: #103c5a;
      color: white;
      padding: 24px 32px;
    }}
    main {{
      max-width: 1120px;
      margin: 0 auto;
      padding: 24px;
    }}
    section {{
      background: white;
      border: 1px solid #d9e0e7;
      border-radius: 8px;
      padding: 20px;
      margin-bottom: 18px;
    }}
    h1, h2 {{
      margin-top: 0;
    }}
    .grid {{
      display: grid;
      grid-template-columns: repeat(auto-fit, minmax(220px, 1fr));
      gap: 12px;
    }}
    .metric {{
      border: 1px solid #d9e0e7;
      border-radius: 8px;
      padding: 14px;
      background: #fbfcfd;
    }}
    .metric strong {{
      display: block;
      font-size: 22px;
      margin-top: 6px;
    }}
    table {{
      width: 100%;
      border-collapse: collapse;
    }}
    th, td {{
      border-bottom: 1px solid #d9e0e7;
      padding: 8px;
      text-align: left;
      vertical-align: top;
    }}
    pre {{
      white-space: pre-wrap;
      background: #f1f4f7;
      padding: 12px;
      border-radius: 8px;
      overflow-x: auto;
    }}
    a {{
      color: #0b5cad;
    }}
  </style>
</head>
<body>
  <header>
    <h1>Multi-Agent Project Risk Assistant</h1>
    <p>Dashboard для демонстрации workflow, рисков, evals и observability.</p>
  </header>
  <main>
    <section>
      <h2>Статус последнего запуска</h2>
      <div class="grid">
        <div class="metric">Validation status<strong>{html.escape(str(validation.get("status", "unknown")))}</strong></div>
        <div class="metric">Revision count<strong>{html.escape(str(revision_count))}</strong></div>
        <div class="metric">Risk count<strong>{len(risks)}</strong></div>
        <div class="metric">Trace steps<strong>{len(trace)}</strong></div>
        <div class="metric">Run ID<strong>{html.escape(str(snapshot.get("run_id", "unknown")))}</strong></div>
      </div>
    </section>

    <section>
      <h2>Risk Register</h2>
      <table>
        <thead><tr><th>ID</th><th>Category</th><th>Risk</th><th>Score</th><th>Priority</th></tr></thead>
        <tbody>{risk_rows}</tbody>
      </table>
    </section>

    <section>
      <h2>Workflow Trace</h2>
      <table>
        <thead><tr><th>Step</th><th>Agent</th><th>Action</th></tr></thead>
        <tbody>{trace_rows}</tbody>
      </table>
    </section>

    <section>
      <h2>Ключевые файлы</h2>
      <ul>
        <li><a href="../README.md">README.md</a></li>
        <li><a href="../reports/final_report.md">reports/final_report.md</a></li>
        <li><a href="../reports/risk_register.csv">reports/risk_register.csv</a></li>
        <li><a href="observability_summary.md">artifacts/observability_summary.md</a></li>
        <li><a href="evals_summary.md">artifacts/evals_summary.md</a></li>
        <li><a href="../docs/teacher_requirements_mapping.md">docs/teacher_requirements_mapping.md</a></li>
      </ul>
    </section>

    <section>
      <h2>Observability Summary</h2>
      <pre>{html.escape(observability[:5000])}</pre>
    </section>

    <section>
      <h2>Evals Summary</h2>
      <pre>{html.escape(evals[:5000])}</pre>
    </section>

    <section>
      <h2>Фрагмент финального отчёта</h2>
      <pre>{html.escape(report[:5000])}</pre>
    </section>
  </main>
</body>
</html>
"""


def main() -> None:
    OUTPUT_FILE.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT_FILE.write_text(render(), encoding="utf-8")
    print(f"Saved dashboard to {OUTPUT_FILE}")


if __name__ == "__main__":
    main()
