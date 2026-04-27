from __future__ import annotations

from langgraph.graph import END, StateGraph

from app.agents import (
    critic_validator,
    mitigation_planner,
    report_writer,
    requirement_analyst,
    risk_analyst,
)
from app.state import WorkflowState


def route_after_critic(state: WorkflowState) -> str:
    return state.get("next_step", "report_writer")


def build_graph():
    graph = StateGraph(WorkflowState)

    graph.add_node("requirement_analyst", requirement_analyst)
    graph.add_node("risk_analyst", risk_analyst)
    graph.add_node("mitigation_planner", mitigation_planner)
    graph.add_node("critic_validator", critic_validator)
    graph.add_node("report_writer", report_writer)

    graph.set_entry_point("requirement_analyst")
    graph.add_edge("requirement_analyst", "risk_analyst")
    graph.add_edge("risk_analyst", "mitigation_planner")
    graph.add_edge("mitigation_planner", "critic_validator")
    graph.add_conditional_edges(
        "critic_validator",
        route_after_critic,
        {
            "risk_analyst": "risk_analyst",
            "mitigation_planner": "mitigation_planner",
            "report_writer": "report_writer",
        },
    )
    graph.add_edge("report_writer", END)

    return graph.compile()

