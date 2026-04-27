from app.scoring import calculate_risk_score, enrich_risk, priority_from_score


def test_calculate_risk_score():
    assert calculate_risk_score("high", "high") == 9
    assert calculate_risk_score("medium", "high") == 6
    assert calculate_risk_score("low", "medium") == 2


def test_priority_from_score():
    assert priority_from_score(9) == "high"
    assert priority_from_score(4) == "medium"
    assert priority_from_score(1) == "low"


def test_enrich_risk_adds_score_and_priority():
    risk = enrich_risk({"probability": "high", "impact": "medium"})

    assert risk["score"] == 6
    assert risk["priority"] == "high"

