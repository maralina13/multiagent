from typing import Any, Literal, TypedDict


ValidationStatus = Literal["approved", "needs_risk_revision", "needs_mitigation_revision"]


class WorkflowState(TypedDict, total=False):
    project_description: str
    requirements: dict[str, Any]
    risks: list[dict[str, Any]]
    mitigation_plan: list[dict[str, Any]]
    validation: dict[str, Any]
    final_report: str
    revision_count: int
    max_revisions: int
    next_step: str
    run_id: str
    workflow_trace: list[dict[str, Any]]
