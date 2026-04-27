import json

from app.agent_artifacts import save_agent_output
from scripts.summarize_agent_outputs import load_json


def test_save_agent_output_creates_json_file():
    path = save_agent_output(
        "test-run",
        "Test Agent",
        {
            "agent": "Test Agent",
            "input": {"x": 1},
            "output": {"y": 2},
            "meta": {"llm_mode": "mock"},
        },
    )

    data = json.loads(path.read_text(encoding="utf-8"))

    assert data["agent"] == "Test Agent"
    assert load_json(path)["meta"]["llm_mode"] == "mock"

