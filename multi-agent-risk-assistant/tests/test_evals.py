from evals.run_evals import load_eval_cases, score_result


def test_score_result_success_when_all_categories_present():
    result = {
        "risks": [
            {"category": "technical"},
            {"category": "schedule"},
            {"category": "organizational"},
            {"category": "financial"},
            {"category": "communication"},
        ],
        "validation": {"status": "approved"},
        "final_report": "# report",
        "revision_count": 1,
    }

    metrics = score_result(result, latency_ms=123)

    assert metrics["success"] is True
    assert metrics["missing_categories"] == []
    assert metrics["latency_ms"] == 123
    assert metrics["category_coverage"] == 1.0


def test_eval_cases_loaded_from_json_file():
    cases = load_eval_cases()

    assert len(cases) >= 3
    assert "description" in cases[0]
    assert "expected_categories" in cases[0]
