from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from app.agent_artifacts import relative_artifact_path, save_agent_output
from app.json_utils import extract_json
from app.llm_client import get_llm_client, get_llm_mode, is_strict_llm
from app.memory import load_memory, load_skill
from app.observability import AgentTimer
from app.prompts import (
    CRITIC_PROMPT,
    MITIGATION_PLANNER_PROMPT,
    REPORT_WRITER_PROMPT,
    REQUIREMENT_ANALYST_PROMPT,
    RISK_ANALYST_PROMPT,
)
from app.scoring import enrich_risks
from app.schema_loader import load_schema_text
from app.state import WorkflowState


ROOT_DIR = Path(__file__).resolve().parents[1]
RAW_LLM_DIR = ROOT_DIR / "logs" / "raw_llm"
REQUIRED_RISK_CATEGORIES = {"technical", "schedule", "organizational", "financial", "communication"}
VALID_PROBABILITY = {"low", "medium", "high"}
VALID_IMPACT = {"low", "medium", "high"}
CATEGORY_ALIASES = {
    "technical": "technical",
    "технический": "technical",
    "технические": "technical",
    "schedule": "schedule",
    "time": "schedule",
    "временной": "schedule",
    "временные": "schedule",
    "сроки": "schedule",
    "organizational": "organizational",
    "организационный": "organizational",
    "организационные": "organizational",
    "financial": "financial",
    "финансовый": "financial",
    "финансовые": "financial",
    "communication": "communication",
    "коммуникационный": "communication",
    "коммуникационные": "communication",
}
LEVEL_ALIASES = {
    "low": "low",
    "низкая": "low",
    "низкий": "low",
    "низкое": "low",
    "medium": "medium",
    "средняя": "medium",
    "средний": "medium",
    "среднее": "medium",
    "high": "high",
    "высокая": "high",
    "высокий": "high",
    "высокое": "high",
}


def _contains_any(text: str, keywords: list[str]) -> bool:
    lower = text.lower()
    return any(keyword in lower for keyword in keywords)


def _json_dumps(data: Any) -> str:
    return json.dumps(data, ensure_ascii=False, indent=2)


def _use_llm() -> bool:
    return get_llm_mode() == "llama_cpp"


def _handle_llm_error(error: Exception) -> str:
    if is_strict_llm():
        raise RuntimeError(f"LLM call failed in strict mode: {error}") from error
    return str(error)


def _save_raw_llm_response(label: str, text: str) -> str:
    RAW_LLM_DIR.mkdir(parents=True, exist_ok=True)
    existing = len(list(RAW_LLM_DIR.glob("*.txt")))
    path = RAW_LLM_DIR / f"{existing + 1:03d}_{label}.txt"
    path.write_text(text, encoding="utf-8")
    return str(path.relative_to(ROOT_DIR))


def _generate_json(system_prompt: str, user_prompt: str) -> Any:
    client = get_llm_client()
    response = client.generate(system_prompt, user_prompt)
    try:
        return extract_json(response.text)
    except ValueError as first_error:
        raw_path = _save_raw_llm_response("invalid_json", response.text)
        repair_prompt = f"""Преобразуй ответ модели в валидный JSON.

СТРОГИЕ ПРАВИЛА:
1. Ответ должен начинаться с {{ или [.
2. Ответ должен заканчиваться на }} или ].
3. Запрещены markdown, ```json, пояснения и обычный текст.
4. Если исходный ответ невозможно понять, верни {{"error": "invalid_model_output"}}.

Ответ, который нужно исправить:
{response.text[:3000]}
"""
        repaired = client.generate(
            "Верни только валидный JSON. Никакого текста вне JSON.",
            repair_prompt,
        )
        try:
            return extract_json(repaired.text)
        except ValueError as second_error:
            repaired_path = _save_raw_llm_response("invalid_json_repair", repaired.text)
            raise ValueError(
                "LLM response does not contain valid JSON after repair retry: "
                f"{second_error}. Raw saved to {raw_path}; repaired saved to {repaired_path}"
            ) from first_error


def _ensure_list(value: Any) -> list[Any]:
    return value if isinstance(value, list) else []


def _append_trace(state: WorkflowState, agent: str, action: str, details: dict[str, Any] | None = None) -> list[dict[str, Any]]:
    trace = list(state.get("workflow_trace", []))
    trace.append(
        {
            "step": len(trace) + 1,
            "agent": agent,
            "action": action,
            "details": details or {},
        }
    )
    return trace


def _agent_meta(llm_used: bool = False, fallback_reason: str | None = None) -> dict[str, Any]:
    return {
        "llm_mode": get_llm_mode(),
        "llm_attempted": _use_llm(),
        "llm_used": llm_used,
        "fallback_reason": fallback_reason,
    }


def _normalize_requirements(data: dict[str, Any]) -> dict[str, Any]:
    return {
        "goal": str(data.get("goal") or "Цель проекта не определена."),
        "requirements": [str(item) for item in _ensure_list(data.get("requirements"))],
        "constraints": [str(item) for item in _ensure_list(data.get("constraints"))],
        "unclear_points": [str(item) for item in _ensure_list(data.get("unclear_points"))],
    }


def _normalize_risks(data: Any) -> list[dict[str, Any]]:
    raw_risks = data.get("risks") if isinstance(data, dict) else data
    risks = []
    for index, item in enumerate(_ensure_list(raw_risks), start=1):
        if not isinstance(item, dict):
            continue
        category = CATEGORY_ALIASES.get(str(item.get("category", "")).strip().lower(), "technical")
        probability = LEVEL_ALIASES.get(str(item.get("probability", "medium")).strip().lower(), "medium")
        impact = LEVEL_ALIASES.get(str(item.get("impact", "medium")).strip().lower(), "medium")
        risks.append(
            {
                "id": str(item.get("id") or f"R{index}"),
                "category": category if category in REQUIRED_RISK_CATEGORIES else "technical",
                "title": str(item.get("title") or "Безымянный риск"),
                "probability": probability if probability in VALID_PROBABILITY else "medium",
                "impact": impact if impact in VALID_IMPACT else "medium",
                "evidence": str(item.get("evidence") or "Обоснование не указано."),
                "affected_area": str(item.get("affected_area") or "Область проекта не указана."),
            }
        )
    return enrich_risks(risks)


def _normalize_mitigation_plan(data: Any, risks: list[dict[str, Any]]) -> list[dict[str, Any]]:
    raw_plan = data.get("mitigation_plan") if isinstance(data, dict) else data
    plan = []
    known_risk_ids = {risk["id"] for risk in risks}
    for item in _ensure_list(raw_plan):
        if not isinstance(item, dict):
            continue
        risk_id = str(item.get("risk_id") or "")
        if risk_id not in known_risk_ids and risks:
            risk_id = risks[min(len(plan), len(risks) - 1)]["id"]
        plan.append(
            {
                "risk_id": risk_id,
                "owner": str(item.get("owner") or "руководитель проекта / проектная команда"),
                "trigger": str(item.get("trigger") or "Появляются признаки реализации риска."),
                "prevention": str(item.get("prevention") or "Заранее проверить проблемную область."),
                "contingency": str(item.get("contingency") or "Согласовать изменение плана и scope."),
                "success_metric": str(item.get("success_metric") or "Статус риска регулярно обновляется."),
            }
        )
    return plan


def _normalize_validation(data: Any, default: dict[str, Any], allowed_statuses: set[str]) -> dict[str, Any]:
    if not isinstance(data, dict):
        return default

    status = str(data.get("status") or default.get("status"))
    if status not in allowed_statuses:
        status = default["status"]

    return {
        **default,
        "status": status,
        "reason": str(data.get("reason") or default.get("reason")),
        "weak_points": [str(item) for item in _ensure_list(data.get("weak_points"))],
        "hallucination_notes": [str(item) for item in _ensure_list(data.get("hallucination_notes"))],
        "llm_review_used": True,
    }


def _high_risks(risks: list[dict[str, Any]]) -> list[dict[str, Any]]:
    return [
        risk
        for risk in risks
        if risk.get("priority") == "high" or int(risk.get("score") or 0) >= 6
    ]


def _risk_based_decision(risks: list[dict[str, Any]]) -> dict[str, Any]:
    high_count = len(_high_risks(risks))
    max_score = max((int(risk.get("score") or 0) for risk in risks), default=0)

    if high_count >= 3 or max_score >= 8:
        return {
            "decision": "продолжать только через маленький MVP",
            "why": "в проекте много сильных рисков, поэтому опасно сразу делать полную версию",
            "next_step": "выбрать одну главную функцию и проверить её на реальных пользователях",
        }
    if high_count == 1 or high_count == 2:
        return {
            "decision": "продолжать, но держать scope маленьким",
            "why": "риски заметные, но их можно контролировать поэтапной разработкой",
            "next_step": "сделать MVP и отдельно проверить самые рискованные функции",
        }
    return {
        "decision": "можно продолжать в обычном учебном режиме",
        "why": "критичных рисков немного, но всё равно нужен короткий MVP",
        "next_step": "собрать первую версию и проверить её с несколькими пользователями",
    }


def _risk_matrix_explanation(risks: list[dict[str, Any]]) -> str:
    high = _high_risks(risks)
    if not risks:
        return "Рисков пока нет, поэтому итоговое решение нельзя обосновать матрицей."

    if high:
        titles = "; ".join(risk.get("title", "без названия") for risk in high[:3])
        return (
            f"Матрица рисков влияет на итог так: найдено сильных рисков: {len(high)}. "
            f"Самые важные: {titles}. Поэтому рекомендация не делать полный продукт сразу, "
            "а начинать с маленького MVP."
        )

    return (
        "Матрица рисков не показывает критичных угроз. Поэтому проект можно продолжать, "
        "но всё равно лучше идти через MVP, чтобы не тратить время на лишние функции."
    )


def _mitigation_is_too_generic(plan: list[dict[str, Any]]) -> bool:
    generic_words = {
        "следить",
        "контролировать",
        "обсудить",
        "согласовать",
        "проверять",
        "улучшить",
    }
    weak_count = 0
    for item in plan:
        text = " ".join(
            str(item.get(key, ""))
            for key in ("prevention", "contingency", "success_metric")
        ).lower()
        if any(word in text for word in generic_words) and len(text) < 180:
            weak_count += 1
    return bool(plan) and weak_count >= max(2, len(plan) // 2)


def _llm_critic_review(state: WorkflowState, default: dict[str, Any], allowed_statuses: set[str]) -> dict[str, Any]:
    if not _use_llm():
        return default

    try:
        skill = load_skill("validate_report.md")
        llm_data = _generate_json(
            CRITIC_PROMPT,
            f"""Проверь результат multi-agent workflow и верни только JSON без markdown.

Описание проекта:
{state["project_description"]}

Requirements:
{_json_dumps(state.get("requirements", {}))}

Risks:
{_json_dumps(state.get("risks", []))}

Mitigation plan:
{_json_dumps(state.get("mitigation_plan", []))}

Текущий deterministic validation:
{_json_dumps(default)}

Skill:
{skill}

Разрешённые status values для этого шага: {sorted(allowed_statuses)}

JSON Schema:
{load_schema_text("validation.schema.json")}
""",
        )
        return _normalize_validation(llm_data, default, allowed_statuses)
    except Exception as error:
        return {**default, "llm_fallback_reason": _handle_llm_error(error)}


def _mock_requirement_analysis(project: str, skill: str, memory: dict[str, str]) -> dict[str, Any]:
    goal = "Создать и завершить описанный учебный/IT-проект с приемлемыми сроками, качеством и управляемыми рисками."
    requirements = [
        "Определить заинтересованные стороны и ожидаемый результат проекта.",
        "Сформировать план работ, критерии готовности и ограничения.",
        "Контролировать риски по срокам, качеству, коммуникациям и ресурсам.",
    ]
    constraints = []
    unclear_points = []

    if _contains_any(project, ["дедлайн", "срок", "недел", "месяц"]):
        constraints.append("В описании есть ограничение по времени.")
    else:
        unclear_points.append("Не указан точный срок или дедлайн проекта.")

    if _contains_any(project, ["бюджет", "стоимость", "деньги"]):
        constraints.append("В описании есть финансовое ограничение.")
    else:
        unclear_points.append("Не указан бюджет и доступные ресурсы.")

    return {
        "goal": goal,
        "requirements": requirements,
        "constraints": constraints,
        "unclear_points": unclear_points,
        "skill_used": skill.splitlines()[0] if skill else "extract_requirements.md",
        "memory_used": list(memory.keys()),
        "llm_mode": get_llm_mode(),
    }


def _mock_risk_analysis(project: str, revision_count: int) -> list[dict[str, Any]]:
    risks = [
        {
            "id": "R1",
            "category": "schedule",
            "title": "Срыв сроков из-за недооценки объёма работ",
            "probability": "high" if _contains_any(project, ["быстро", "короткий", "2 недели", "неделя"]) else "medium",
            "impact": "high",
            "evidence": "В учебных и IT-проектах часто недооценивают анализ, интеграцию, тестирование и исправления.",
            "affected_area": "Планирование и сдача проекта",
        },
        {
            "id": "R2",
            "category": "technical",
            "title": "Технические сложности интеграции или запуска окружения",
            "probability": "medium",
            "impact": "medium",
            "evidence": "Проект зависит от локального запуска, библиотек, модели или внешнего сервера.",
            "affected_area": "Разработка и демонстрация",
        },
        {
            "id": "R3",
            "category": "communication",
            "title": "Неясные ожидания преподавателя или заказчика",
            "probability": "medium",
            "impact": "high",
            "evidence": "В описании есть требования к архитектуре, агентам, evals и отчётности, которые нужно явно подтвердить.",
            "affected_area": "Приёмка результата",
        },
    ]

    if revision_count > 0 or _contains_any(project, ["команда", "участник", "роль"]):
        risks.append(
            {
                "id": "R4",
                "category": "organizational",
                "title": "Размытые роли и ответственность в команде",
                "probability": "medium",
                "impact": "medium",
                "evidence": "Если несколько участников работают без распределения ролей, задачи могут дублироваться или теряться.",
                "affected_area": "Организация работ",
            }
        )

    if revision_count > 0 or _contains_any(project, ["бюджет", "платн", "api", "сервер"]):
        risks.append(
            {
                "id": "R5",
                "category": "financial",
                "title": "Ограничение бюджета на инфраструктуру или платные API",
                "probability": "low",
                "impact": "medium",
                "evidence": "Даже локальные решения могут требовать времени, вычислительных ресурсов или альтернативных моделей.",
                "affected_area": "Инфраструктура",
            }
        )
    return enrich_risks(risks)


def _mock_mitigation_plan(risks: list[dict[str, Any]], revision_count: int) -> list[dict[str, Any]]:
    plan = []
    for risk in risks:
        plan.append(
            {
                "risk_id": risk["id"],
                "owner": "руководитель проекта / проектная команда",
                "trigger": f"Вероятность риска '{risk['title']}' становится заметной.",
                "prevention": f"Заранее проверить область: {risk['affected_area']}.",
                "contingency": "Сократить scope, зафиксировать проблему и согласовать изменение плана.",
                "success_metric": "Риск отслеживается, есть ответственный и понятное действие при наступлении.",
            }
        )

    if revision_count > 0:
        for item in plan:
            item["prevention"] += " Добавить контрольную точку каждые 2-3 дня."
            item["success_metric"] = "Есть измеримый статус: открыт / наблюдается / снижен / принят."
    return plan


def requirement_analyst(state: WorkflowState) -> WorkflowState:
    project = state["project_description"]
    run_id = state["run_id"]
    skill = load_skill("extract_requirements.md")
    memory = load_memory()

    with AgentTimer("Requirement Analyst Agent", run_id, project) as timer:
        output = _mock_requirement_analysis(project, skill, memory)
        llm_used = False
        fallback_reason = None
        if _use_llm():
            try:
                llm_data = _generate_json(
                    REQUIREMENT_ANALYST_PROMPT,
                    f"""Проанализируй описание проекта и верни только JSON без markdown.

Описание проекта:
{project}

Skill:
{skill}

Memory:
{memory["agent_profile"]}

JSON Schema:
{load_schema_text("requirements.schema.json")}
""",
                )
                output = {
                    **_normalize_requirements(llm_data),
                    "skill_used": skill.splitlines()[0] if skill else "extract_requirements.md",
                    "memory_used": list(memory.keys()),
                    "llm_mode": get_llm_mode(),
                }
                llm_used = True
            except Exception as error:
                fallback_reason = _handle_llm_error(error)
                output["llm_fallback_reason"] = fallback_reason
        timer.finish(output)
        artifact_path = save_agent_output(
            run_id,
            "Requirement Analyst Agent",
            {
                "agent": "Requirement Analyst Agent",
                "input": {"project_description": project},
                "output": output,
                "meta": _agent_meta(llm_used, fallback_reason),
            },
        )
        return {
            **state,
            "requirements": output,
            "workflow_trace": _append_trace(
                state,
                "Requirement Analyst Agent",
                "requirements_extracted",
                {
                    "requirements_count": len(output.get("requirements", [])),
                    "unclear_points_count": len(output.get("unclear_points", [])),
                    "llm_attempted": _use_llm(),
                    "llm_used": llm_used,
                    "fallback_reason": fallback_reason,
                    "artifact": relative_artifact_path(artifact_path),
                },
            ),
        }


def risk_analyst(state: WorkflowState) -> WorkflowState:
    project = state["project_description"]
    run_id = state["run_id"]
    revision_count = state.get("revision_count", 0)

    with AgentTimer("Risk Analyst Agent", run_id, project) as timer:
        risks = _mock_risk_analysis(project, revision_count)
        llm_used = False
        fallback_reason = None
        if _use_llm():
            try:
                skill = load_skill("identify_risks.md")
                memory = load_memory()
                llm_data = _generate_json(
                    RISK_ANALYST_PROMPT,
                    f"""Найди риски проекта и верни только JSON без markdown.

Строгий формат:
- Верни объект с ключом "risks".
- В массиве "risks" должно быть ровно 5 рисков.
- Должен быть ровно 1 риск на каждую категорию: technical, schedule, organizational, financial, communication.
- Поля title, evidence и affected_area пиши кратко: не больше 12 слов каждое.
- Не добавляй дополнительные ключи.

Описание проекта:
{project}

Текущий анализ требований:
{_json_dumps(state.get("requirements", {}))}

Предыдущая проверка Critic Agent:
{_json_dumps(state.get("validation", {}))}

Skill:
{skill}

Risk pattern memory:
{memory["risk_patterns"]}

JSON Schema:
{load_schema_text("risks.schema.json")}
""",
                )
                llm_risks = _normalize_risks(llm_data)
                if llm_risks:
                    risks = llm_risks
                    llm_used = True
            except Exception as error:
                fallback_reason = _handle_llm_error(error)
                risks = _mock_risk_analysis(project, revision_count)

        timer.finish(risks)
        artifact_path = save_agent_output(
            run_id,
            "Risk Analyst Agent",
            {
                "agent": "Risk Analyst Agent",
                "input": {
                    "project_description": project,
                    "requirements": state.get("requirements", {}),
                    "previous_validation": state.get("validation", {}),
                    "revision_count": revision_count,
                },
                "output": risks,
                "meta": _agent_meta(llm_used, fallback_reason),
            },
        )
        return {
            **state,
            "risks": risks,
            "workflow_trace": _append_trace(
                state,
                "Risk Analyst Agent",
                "risks_identified",
                {
                    "risk_count": len(risks),
                    "categories": sorted({risk.get("category") for risk in risks}),
                    "llm_attempted": _use_llm(),
                    "llm_used": llm_used,
                    "fallback_reason": fallback_reason,
                    "artifact": relative_artifact_path(artifact_path),
                },
            ),
        }


def mitigation_planner(state: WorkflowState) -> WorkflowState:
    run_id = state["run_id"]
    risks = state.get("risks", [])
    revision_count = state.get("revision_count", 0)

    with AgentTimer("Mitigation Planner Agent", run_id, str(risks)) as timer:
        plan = _mock_mitigation_plan(risks, revision_count)
        llm_used = False
        fallback_reason = None
        if _use_llm():
            try:
                skill = load_skill("create_mitigation_plan.md")
                llm_data = _generate_json(
                    MITIGATION_PLANNER_PROMPT,
                    f"""Составь план снижения рисков и верни только JSON без markdown.

Строгий формат:
- Верни объект с ключом "mitigation_plan".
- Для каждого риска верни ровно один пункт плана.
- Все поля пиши кратко: не больше 12 слов каждое.
- Не добавляй дополнительные ключи.

Описание проекта:
{state["project_description"]}

Риски:
{_json_dumps(risks)}

Skill:
{skill}

JSON Schema:
{load_schema_text("mitigation_plan.schema.json")}
""",
                )
                llm_plan = _normalize_mitigation_plan(llm_data, risks)
                if llm_plan:
                    plan = llm_plan
                    llm_used = True
            except Exception as error:
                fallback_reason = _handle_llm_error(error)
                plan = _mock_mitigation_plan(risks, revision_count)

        timer.finish(plan)
        artifact_path = save_agent_output(
            run_id,
            "Mitigation Planner Agent",
            {
                "agent": "Mitigation Planner Agent",
                "input": {"risks": risks, "revision_count": revision_count},
                "output": plan,
                "meta": _agent_meta(llm_used, fallback_reason),
            },
        )
        return {
            **state,
            "mitigation_plan": plan,
            "workflow_trace": _append_trace(
                state,
                "Mitigation Planner Agent",
                "mitigation_plan_created",
                {
                    "mitigation_items": len(plan),
                    "llm_attempted": _use_llm(),
                    "llm_used": llm_used,
                    "fallback_reason": fallback_reason,
                    "artifact": relative_artifact_path(artifact_path),
                },
            ),
        }


def critic_validator(state: WorkflowState) -> WorkflowState:
    run_id = state["run_id"]
    risks = state.get("risks", [])
    mitigation_plan = state.get("mitigation_plan", [])
    revision_count = state.get("revision_count", 0)
    max_revisions = state.get("max_revisions", 2)

    with AgentTimer("Critic / Validator Agent", run_id, str(state)) as timer:
        categories = {risk.get("category") for risk in risks}
        required_categories = {"technical", "schedule", "organizational", "financial", "communication"}
        missing = sorted(required_categories - categories)

        if missing and revision_count < max_revisions:
            validation = {
                "status": "needs_risk_revision",
                "reason": f"Не хватает категорий риска: {', '.join(missing)}.",
                "missing_categories": missing,
            }
            validation = _llm_critic_review(state, validation, {"needs_risk_revision"})
            timer.finish(validation, validation["status"])
            artifact_path = save_agent_output(
                run_id,
                "Critic / Validator Agent",
                {
                    "agent": "Critic / Validator Agent",
                    "input": {
                        "requirements": state.get("requirements", {}),
                        "risks": risks,
                        "mitigation_plan": mitigation_plan,
                        "revision_count": revision_count,
                    },
                    "output": validation,
                    "meta": _agent_meta(validation.get("llm_review_used", False), validation.get("llm_fallback_reason")),
                },
            )
            return {
                **state,
                "validation": validation,
                "revision_count": revision_count + 1,
                "next_step": "risk_analyst",
                "workflow_trace": _append_trace(
                    state,
                    "Critic / Validator Agent",
                    "route_to_risk_analyst",
                    {
                        "validation_status": validation["status"],
                        "missing_categories": missing,
                        "next_step": "risk_analyst",
                        "llm_attempted": _use_llm(),
                        "llm_used": validation.get("llm_review_used", False),
                        "fallback_reason": validation.get("llm_fallback_reason"),
                        "artifact": relative_artifact_path(artifact_path),
                    },
                ),
            }

        weak_items = [item for item in mitigation_plan if "success_metric" not in item or "trigger" not in item]
        high_risks = _high_risks(risks)
        generic_plan = _mitigation_is_too_generic(mitigation_plan)
        if weak_items and revision_count < max_revisions:
            validation = {
                "status": "needs_mitigation_revision",
                "reason": "Для части рисков слабый mitigation plan: нет trigger или success_metric.",
            }
            validation = _llm_critic_review(state, validation, {"needs_mitigation_revision"})
            timer.finish(validation, validation["status"])
            artifact_path = save_agent_output(
                run_id,
                "Critic / Validator Agent",
                {
                    "agent": "Critic / Validator Agent",
                    "input": {
                        "requirements": state.get("requirements", {}),
                        "risks": risks,
                        "mitigation_plan": mitigation_plan,
                        "revision_count": revision_count,
                    },
                    "output": validation,
                    "meta": _agent_meta(validation.get("llm_review_used", False), validation.get("llm_fallback_reason")),
                },
            )
            return {
                **state,
                "validation": validation,
                "revision_count": revision_count + 1,
                "next_step": "mitigation_planner",
                "workflow_trace": _append_trace(
                    state,
                    "Critic / Validator Agent",
                    "route_to_mitigation_planner",
                    {
                        "validation_status": validation["status"],
                        "next_step": "mitigation_planner",
                        "llm_attempted": _use_llm(),
                        "llm_used": validation.get("llm_review_used", False),
                        "fallback_reason": validation.get("llm_fallback_reason"),
                        "artifact": relative_artifact_path(artifact_path),
                    },
                ),
            }

        if high_risks and generic_plan and revision_count < max_revisions:
            validation = {
                "status": "needs_mitigation_revision",
                "reason": (
                    "Матрица показывает высокие риски, но план действий слишком общий. "
                    "Нужно предложить конкретный MVP, ограничение scope или проверку гипотезы."
                ),
                "high_risk_count": len(high_risks),
            }
            validation = _llm_critic_review(state, validation, {"needs_mitigation_revision"})
            timer.finish(validation, validation["status"])
            artifact_path = save_agent_output(
                run_id,
                "Critic / Validator Agent",
                {
                    "agent": "Critic / Validator Agent",
                    "input": {
                        "requirements": state.get("requirements", {}),
                        "risks": risks,
                        "mitigation_plan": mitigation_plan,
                        "revision_count": revision_count,
                    },
                    "output": validation,
                    "meta": _agent_meta(validation.get("llm_review_used", False), validation.get("llm_fallback_reason")),
                },
            )
            return {
                **state,
                "validation": validation,
                "revision_count": revision_count + 1,
                "next_step": "mitigation_planner",
                "workflow_trace": _append_trace(
                    state,
                    "Critic / Validator Agent",
                    "route_to_mitigation_planner",
                    {
                        "validation_status": validation["status"],
                        "next_step": "mitigation_planner",
                        "high_risk_count": len(high_risks),
                        "llm_attempted": _use_llm(),
                        "llm_used": validation.get("llm_review_used", False),
                        "fallback_reason": validation.get("llm_fallback_reason"),
                        "artifact": relative_artifact_path(artifact_path),
                    },
                ),
            }

        validation = {
            "status": "approved",
            "reason": (
                "Внутренняя проверка прошла: список рисков содержит разные типы проблем, "
                "а план действий содержит ответственных, триггеры и метрики. "
                f"Сильных рисков по матрице: {len(high_risks)}."
            ),
            "revision_count": revision_count,
            "high_risk_count": len(high_risks),
        }
        validation = _llm_critic_review(state, validation, {"approved"})
        timer.finish(validation, validation["status"])
        artifact_path = save_agent_output(
            run_id,
            "Critic / Validator Agent",
            {
                "agent": "Critic / Validator Agent",
                "input": {
                    "requirements": state.get("requirements", {}),
                    "risks": risks,
                    "mitigation_plan": mitigation_plan,
                    "revision_count": revision_count,
                },
                "output": validation,
                "meta": _agent_meta(validation.get("llm_review_used", False), validation.get("llm_fallback_reason")),
            },
        )
        return {
            **state,
            "validation": validation,
            "next_step": "report_writer",
            "workflow_trace": _append_trace(
                state,
                "Critic / Validator Agent",
                "route_to_report_writer",
                {
                    "validation_status": validation["status"],
                    "next_step": "report_writer",
                    "revision_count": revision_count,
                    "llm_attempted": _use_llm(),
                    "llm_used": validation.get("llm_review_used", False),
                    "fallback_reason": validation.get("llm_fallback_reason"),
                    "artifact": relative_artifact_path(artifact_path),
                },
            ),
        }


def report_writer(state: WorkflowState) -> WorkflowState:
    run_id = state["run_id"]

    with AgentTimer("Report Writer Agent", run_id, str(state)) as timer:
        requirements = state.get("requirements", {})
        risks = state.get("risks", [])
        mitigation_plan = state.get("mitigation_plan", [])
        validation = state.get("validation", {})
        category_labels = {
            "schedule": "временной",
            "technical": "технический",
            "communication": "коммуникационный",
            "organizational": "организационный",
            "financial": "финансовый",
        }
        level_labels = {
            "low": "низкая",
            "medium": "средняя",
            "high": "высокая",
        }
        impact_labels = {
            "low": "низкое",
            "medium": "среднее",
            "high": "высокое",
        }
        status_labels = {
            "approved": "одобрено",
            "needs_risk_revision": "нужна доработка рисков",
            "needs_mitigation_revision": "нужна доработка плана снижения рисков",
        }
        priority_labels = {
            "low": "низкий",
            "medium": "средний",
            "high": "высокий",
        }

        risk_lines = "\n".join(
            f"| {risk['id']} | {category_labels.get(risk['category'], risk['category'])} | {risk['title']} | {level_labels.get(risk['probability'], risk['probability'])} | {impact_labels.get(risk['impact'], risk['impact'])} | {risk.get('score', '')} | {priority_labels.get(risk.get('priority'), risk.get('priority', ''))} |"
            for risk in risks
        )
        mitigation_lines = "\n".join(
            f"- **{item['risk_id']}**: ответственный: {item['owner']}; профилактика: {item['prevention']}; запасной план: {item['contingency']}; метрика: {item['success_metric']}"
            for item in mitigation_plan
        )
        trace_lines = "\n".join(
            f"| {item.get('step')} | {item.get('agent')} | {item.get('action')} |"
            for item in state.get("workflow_trace", [])
        )
        decision = _risk_based_decision(risks)
        matrix_explanation = _risk_matrix_explanation(risks)
        high_risk_lines = "\n".join(
            f"- **{risk['id']}**: {risk['title']} (score={risk.get('score')}, priority={risk.get('priority')})"
            for risk in _high_risks(risks)
        ) or "- Высоких рисков по матрице нет."

        report = f"""# Отчёт Multi-Agent Project Risk Assistant

## 1. Описание проекта

{state["project_description"]}

## 2. Итоговое решение по проекту

**Решение:** {decision["decision"]}.

**Почему:** {decision["why"]}.

**Следующий шаг:** {decision["next_step"]}.

## 3. Что понял Requirement Analyst

**Цель:** {requirements.get("goal", "")}

**Требования:**
{chr(10).join("- " + item for item in requirements.get("requirements", []))}

**Ограничения:**
{chr(10).join("- " + item for item in requirements.get("constraints", [])) or "- Не указаны"}

**Неясные места:**
{chr(10).join("- " + item for item in requirements.get("unclear_points", [])) or "- Существенных неясностей нет"}

## 4. Матрица рисков

| ID | Категория | Риск | Вероятность | Влияние | Score | Приоритет |
| --- | --- | --- | --- | --- | ---: | --- |
{risk_lines}

## 5. Как матрица рисков влияет на итог

{matrix_explanation}

Сильные риски:

{high_risk_lines}

## 6. Что предлагает Mitigation Planner

{mitigation_lines}

## 7. Проверка Critic / Validator Agent

**Статус:** {status_labels.get(validation.get("status"), validation.get("status"))}

**Причина:** {validation.get("reason")}

**Количество доработок:** {state.get("revision_count", 0)}

## 8. Финальный вывод по идее

Итоговое решение строится не на общем впечатлении, а на матрице рисков. Если высоких рисков много, проект не нужно бросать автоматически, но нельзя начинать с полной версии. Нужно сузить scope, проверить самый рискованный сценарий и только потом расширять функциональность.

## 9. Что проверить дальше

- поговорить с несколькими реальными пользователями;
- выбрать одну главную функцию для MVP;
- проверить, готовы ли пользователи пользоваться первой версией;
- отдельно проверить самый высокий риск из матрицы;
- после проверки решить, расширять проект или менять идею.

## 10. Как работали агенты

Пользователь -> Router/Orchestrator -> Requirement Analyst -> Risk Analyst -> Mitigation Planner -> Critic/Validator -> Report Writer -> Финальный отчёт

**Режим LLM:** {get_llm_mode()}

Workflow trace:

| Step | Agent | Action |
| ---: | --- | --- |
{trace_lines}

## 11. Ограничения анализа

- Это предварительный анализ по описанию пользователя, а не полноценное исследование рынка.
- Категории technical, schedule, organizational, financial и communication — это внутренняя методика анализа рисков, а не слова пользователя.
- Чтобы принять окончательное решение, нужно проверить идею на реальных пользователях.
"""
        llm_used = False
        fallback_reason = None
        if _use_llm():
            try:
                response = get_llm_client().generate(
                    REPORT_WRITER_PROMPT,
                    f"""Собери финальный markdown-отчёт на русском языке.

Обязательно сохрани разделы:
1. Описание проекта
2. Итоговое решение по проекту
3. Что понял Requirement Analyst
4. Матрица рисков
5. Как матрица рисков влияет на итог
6. Что предлагает Mitigation Planner
7. Проверка Critic / Validator Agent
8. Финальный вывод по идее
9. Что проверить дальше
10. Как работали агенты
11. Ограничения анализа

В разделе "Итоговое решение по проекту" дай прямой ответ:
- стоит ли продолжать проект;
- какой MVP сделать первым;
- какие условия должны выполниться, чтобы тратить на проект больше времени.

В разделе "Как матрица рисков влияет на итог" обязательно объясни, какие высокие риски меняют рекомендацию. Не делай вывод отдельно от risk score и priority.

Не вставляй универсальные выводы, которые не относятся к описанию пользователя. Не пиши детали из прошлых запусков. Категории риска называй внутренней методикой анализа, а не требованиями пользователя.

Описание проекта:
{state["project_description"]}

Requirements:
{_json_dumps(requirements)}

Risks:
{_json_dumps(risks)}

Mitigation plan:
{_json_dumps(mitigation_plan)}

Validation:
{_json_dumps(validation)}

Workflow trace:
{_json_dumps(state.get("workflow_trace", []))}
""",
                )
                llm_report = response.text.strip()
                if (
                    len(llm_report) > 500
                    and "Матрица" in llm_report
                    and "Workflow" in llm_report
                    and ("Итоговое решение" in llm_report or "Финальный вывод" in llm_report)
                ):
                    report = llm_report
                    llm_used = True
            except Exception as error:
                fallback_reason = _handle_llm_error(error)
        timer.finish(report, validation.get("status"))
        artifact_path = save_agent_output(
            run_id,
            "Report Writer Agent",
            {
                "agent": "Report Writer Agent",
                "input": {
                    "project_description": state["project_description"],
                    "requirements": requirements,
                    "risks": risks,
                    "mitigation_plan": mitigation_plan,
                    "validation": validation,
                    "workflow_trace": state.get("workflow_trace", []),
                },
                "output": {"final_report": report},
                "meta": _agent_meta(llm_used, fallback_reason),
            },
        )
        return {
            **state,
            "final_report": report,
            "workflow_trace": _append_trace(
                state,
                "Report Writer Agent",
                "final_report_written",
                {
                    "report_length": len(report),
                    "llm_attempted": _use_llm(),
                    "llm_used": llm_used,
                    "fallback_reason": fallback_reason,
                    "artifact": relative_artifact_path(artifact_path),
                },
            ),
        }
