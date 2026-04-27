from pathlib import Path

from scripts.generate_dashboard import main as generate_dashboard
from scripts.generate_trace_summary import render as render_trace_summary
from scripts.generate_trace_sequence import render as render_trace_sequence
from scripts.analyze_runs import render as render_run_metrics
from app.agent_registry import AGENTS


ROOT_DIR = Path(__file__).resolve().parents[1]


def test_system_prompt_files_exist():
    expected_files = [
        "requirement_analyst.md",
        "risk_analyst.md",
        "mitigation_planner.md",
        "critic_validator.md",
        "report_writer.md",
    ]

    for file_name in expected_files:
        path = ROOT_DIR / "prompts" / file_name
        assert path.exists()
        assert len(path.read_text(encoding="utf-8")) > 100


def test_agent_registry_has_five_agents_and_schemas():
    assert len(AGENTS) == 5
    for agent in AGENTS:
        assert agent.prompt_file
        assert agent.skill_file
        assert agent.schema_file


def test_output_schema_files_exist():
    expected_files = [
        "requirements.schema.json",
        "risks.schema.json",
        "mitigation_plan.schema.json",
        "validation.schema.json",
    ]

    for file_name in expected_files:
        path = ROOT_DIR / "schemas" / file_name
        assert path.exists()
        assert '"type": "object"' in path.read_text(encoding="utf-8")


def test_dashboard_generation():
    generate_dashboard()
    dashboard = ROOT_DIR / "artifacts" / "dashboard.html"

    assert dashboard.exists()
    assert "Multi-Agent Project Risk Assistant" in dashboard.read_text(encoding="utf-8")


def test_trace_summary_rendering():
    markdown = render_trace_summary(
        {
            "run_id": "test-run",
            "revision_count": 1,
            "validation": {"status": "approved"},
            "workflow_trace": [
                {
                    "step": 1,
                    "agent": "Requirement Analyst Agent",
                    "action": "requirements_extracted",
                    "details": {"requirements_count": 3},
                }
            ],
        }
    )

    assert "Workflow Trace" in markdown
    assert "Requirement Analyst Agent" in markdown


def test_trace_sequence_rendering():
    mermaid = render_trace_sequence(
        {
            "workflow_trace": [
                {
                    "step": 1,
                    "agent": "Critic / Validator Agent",
                    "action": "route_to_risk_analyst",
                    "details": {"next_step": "risk_analyst"},
                }
            ]
        }
    )

    assert "sequenceDiagram" in mermaid
    assert "next_step = risk_analyst" in mermaid


def test_run_metrics_rendering():
    markdown = render_run_metrics(
        [
            {
                "run_id": "run-1",
                "event_type": "agent_finish",
                "latency_ms": 10,
                "validation_status": "approved",
            }
        ]
    )

    assert "Run Metrics" in markdown
    assert "run-1" in markdown
