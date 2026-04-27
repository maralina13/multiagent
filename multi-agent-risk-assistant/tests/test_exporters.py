import csv

import app.exporters as exporters


def test_save_report_creates_unique_report_and_latest_copy(tmp_path, monkeypatch):
    monkeypatch.setattr(exporters, "REPORTS_DIR", tmp_path / "reports")
    path = exporters.save_report("# Test report", run_id="test-run")

    assert path.name.startswith("final_report_")
    assert path.parent.name == "runs"
    assert path.read_text(encoding="utf-8") == "# Test report"
    assert (tmp_path / "reports" / "final_report.md").read_text(encoding="utf-8") == "# Test report"


def test_save_risk_register_creates_csv(tmp_path, monkeypatch):
    monkeypatch.setattr(exporters, "REPORTS_DIR", tmp_path / "reports")
    path = exporters.save_risk_register(
        [
            {
                "id": "R1",
                "category": "technical",
                "title": "Test risk",
                "probability": "high",
                "impact": "medium",
                "score": 6,
                "priority": "high",
                "affected_area": "Demo",
                "evidence": "Test evidence",
            }
        ]
    )

    with path.open(encoding="utf-8") as file:
        rows = list(csv.DictReader(file))

    assert rows[0]["id"] == "R1"
    assert rows[0]["priority"] == "high"
