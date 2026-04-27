from app.main import run_workflow


def test_workflow_generates_approved_report():
    result = run_workflow(
        "Команда из 3 студентов за 2 недели делает локальную AI-систему. "
        "Нужно использовать LangGraph, llama.cpp, отчёт, evals и logs."
    )

    assert result["validation"]["status"] == "approved"
    assert result["final_report"]
    assert "Матрица рисков" in result["final_report"]
    assert len(result["risks"]) >= 5


def test_critic_loop_can_revise_risks():
    result = run_workflow(
        "Один студент делает учебный IT-проект. Нужно подготовить прототип и отчёт."
    )

    assert result.get("revision_count", 0) >= 1
    categories = {risk["category"] for risk in result["risks"]}
    assert {"technical", "schedule", "organizational", "financial", "communication"} <= categories
    actions = [item["action"] for item in result["workflow_trace"]]
    assert "route_to_risk_analyst" in actions
    assert "route_to_report_writer" in actions


def test_max_revisions_can_disable_revision_loop():
    result = run_workflow(
        "Один студент делает учебный IT-проект. Нужно подготовить прототип и отчёт.",
        max_revisions=0,
    )

    assert result.get("revision_count", 0) == 0
    assert result["validation"]["status"] == "approved"


def test_workflow_trace_records_agent_steps():
    result = run_workflow(
        "Команда делает веб-приложение за месяц. Есть бюджет, роли и требования к отчёту."
    )

    trace = result["workflow_trace"]
    assert len(trace) >= 5
    assert trace[0]["agent"] == "Requirement Analyst Agent"
    assert trace[-1]["agent"] == "Report Writer Agent"
