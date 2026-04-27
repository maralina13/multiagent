from __future__ import annotations

import html
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs

from app.exporters import save_report, save_risk_register, save_state_snapshot
from app.main import DEFAULT_PROJECT_DESCRIPTION, run_workflow


HOST = "127.0.0.1"
PORT = 8000
ROOT_DIR = Path(__file__).resolve().parents[1]


def page(title: str, body: str) -> str:
    return f"""<!doctype html>
<html lang="ru">
<head>
  <meta charset="utf-8">
  <title>{html.escape(title)}</title>
  <style>
    body {{
      font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif;
      margin: 0;
      background: #f5f7fa;
      color: #172026;
    }}
    header {{
      background: #174863;
      color: white;
      padding: 22px 32px;
    }}
    main {{
      max-width: 1100px;
      margin: 0 auto;
      padding: 24px;
    }}
    section {{
      background: white;
      border: 1px solid #d8e0e8;
      border-radius: 8px;
      padding: 18px;
      margin-bottom: 16px;
    }}
    textarea {{
      width: 100%;
      min-height: 240px;
      font: 14px/1.45 ui-monospace, SFMono-Regular, Menlo, monospace;
      box-sizing: border-box;
      padding: 12px;
      border: 1px solid #bdc8d3;
      border-radius: 6px;
    }}
    button {{
      background: #0b5cad;
      color: white;
      border: 0;
      border-radius: 6px;
      padding: 10px 14px;
      font-weight: 600;
      cursor: pointer;
    }}
    input {{
      padding: 8px;
      border: 1px solid #bdc8d3;
      border-radius: 6px;
    }}
    pre {{
      white-space: pre-wrap;
      overflow-x: auto;
      background: #f0f3f7;
      padding: 12px;
      border-radius: 6px;
    }}
    .links a {{
      display: inline-block;
      margin-right: 12px;
    }}
  </style>
</head>
<body>
  <header>
    <h1>{html.escape(title)}</h1>
    <p>Локальный web UI для запуска multi-agent workflow.</p>
  </header>
  <main>{body}</main>
</body>
</html>
"""


def render_form(project_description: str = DEFAULT_PROJECT_DESCRIPTION) -> str:
    escaped_project = html.escape(project_description.strip())
    return page(
        "Multi-Agent Project Risk Assistant",
        f"""
<section>
  <h2>Описание проекта</h2>
  <form method="post" action="/run">
    <textarea name="project_description">{escaped_project}</textarea>
    <p>
      <label>Max revisions:
        <input name="max_revisions" type="number" min="0" max="5" value="2">
      </label>
    </p>
    <button type="submit">Запустить workflow</button>
  </form>
</section>
<section>
  <h2>Артефакты</h2>
  <p class="links">
    <a href="/report">Финальный отчёт</a>
    <a href="/dashboard">Dashboard</a>
    <a href="/state">State snapshot</a>
  </p>
</section>
""",
    )


def render_result(project_description: str, max_revisions: int) -> str:
    result = run_workflow(project_description, max_revisions=max_revisions)
    report_path = save_report(result["final_report"])
    state_path = save_state_snapshot(result)
    register_path = save_risk_register(result.get("risks", []))

    return page(
        "Workflow завершён",
        f"""
<section>
  <h2>Статус</h2>
  <ul>
    <li>Validation status: <strong>{html.escape(result["validation"]["status"])}</strong></li>
    <li>Revision count: <strong>{result.get("revision_count", 0)}</strong></li>
    <li>Risks: <strong>{len(result.get("risks", []))}</strong></li>
  </ul>
  <p>Report: <code>{html.escape(str(report_path))}</code></p>
  <p>Risk register: <code>{html.escape(str(register_path))}</code></p>
  <p>State snapshot: <code>{html.escape(str(state_path))}</code></p>
  <p class="links">
    <a href="/">Новый запуск</a>
    <a href="/report">Открыть отчёт</a>
    <a href="/state">Открыть state snapshot</a>
  </p>
</section>
<section>
  <h2>Фрагмент отчёта</h2>
  <pre>{html.escape(result["final_report"][:6000])}</pre>
</section>
""",
    )


def read_artifact(relative_path: str, content_type: str = "text/plain; charset=utf-8") -> tuple[int, str, str]:
    path = ROOT_DIR / relative_path
    if not path.exists():
        return 404, "text/plain; charset=utf-8", "Файл ещё не создан. Сначала запустите workflow."
    return 200, content_type, path.read_text(encoding="utf-8")


class RiskAssistantHandler(BaseHTTPRequestHandler):
    def _send(self, status: int, content_type: str, body: str) -> None:
        payload = body.encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(payload)))
        self.end_headers()
        self.wfile.write(payload)

    def do_GET(self) -> None:
        if self.path == "/":
            self._send(200, "text/html; charset=utf-8", render_form())
            return
        if self.path == "/report":
            status, content_type, body = read_artifact("reports/final_report.md", "text/markdown; charset=utf-8")
            self._send(status, content_type, body)
            return
        if self.path == "/state":
            status, content_type, body = read_artifact("artifacts/last_state_snapshot.json", "application/json; charset=utf-8")
            self._send(status, content_type, body)
            return
        if self.path == "/dashboard":
            status, content_type, body = read_artifact("artifacts/dashboard.html", "text/html; charset=utf-8")
            self._send(status, content_type, body)
            return
        self._send(404, "text/plain; charset=utf-8", "Not found")

    def do_POST(self) -> None:
        if self.path != "/run":
            self._send(404, "text/plain; charset=utf-8", "Not found")
            return

        content_length = int(self.headers.get("Content-Length", "0"))
        raw_body = self.rfile.read(content_length).decode("utf-8")
        data = parse_qs(raw_body)
        project_description = data.get("project_description", [DEFAULT_PROJECT_DESCRIPTION])[0]
        try:
            max_revisions = int(data.get("max_revisions", ["2"])[0])
        except ValueError:
            max_revisions = 2

        self._send(200, "text/html; charset=utf-8", render_result(project_description, max_revisions))


def main() -> None:
    server = ThreadingHTTPServer((HOST, PORT), RiskAssistantHandler)
    print(f"Web UI: http://{HOST}:{PORT}")
    print("Press Ctrl+C to stop.")
    server.serve_forever()


if __name__ == "__main__":
    main()

