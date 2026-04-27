from __future__ import annotations

from typing import Any


LEVEL_SCORES = {
    "low": 1,
    "medium": 2,
    "high": 3,
}


def calculate_risk_score(probability: str, impact: str) -> int:
    return LEVEL_SCORES.get(probability, 2) * LEVEL_SCORES.get(impact, 2)


def priority_from_score(score: int) -> str:
    if score >= 6:
        return "high"
    if score >= 3:
        return "medium"
    return "low"


def enrich_risk(risk: dict[str, Any]) -> dict[str, Any]:
    score = calculate_risk_score(str(risk.get("probability", "medium")), str(risk.get("impact", "medium")))
    return {
        **risk,
        "score": score,
        "priority": priority_from_score(score),
    }


def enrich_risks(risks: list[dict[str, Any]]) -> list[dict[str, Any]]:
    return [enrich_risk(risk) for risk in risks]

