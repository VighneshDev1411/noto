from typing import Any

from langgraph.constants import END, START
from langgraph.graph import StateGraph
from langgraph.graph.state import CompiledStateGraph
from langgraph.types import Send

from src.services.agent.nodes.judge import judge_node
from src.services.agent.nodes.merge import merge_node
from src.services.agent.nodes.planner import planner_node
from src.services.agent.nodes.rag import rag_node
from src.services.agent.nodes.specialists import (
    bug_specialist,
    performance_specialist,
    security_specialist,
    style_specialist,
)
from src.services.agent.nodes.synthesizer import synthesizer_node
from src.services.agent.state import AgentState


def _route_to_specialists(state: AgentState) -> list[Send]:
    return [Send(f"{domain}_specialist", state) for domain in state["active_domains"]]


def build_graph() -> CompiledStateGraph:  # type: ignore[type-arg]
    builder: StateGraph[Any, Any, Any, Any] = StateGraph(AgentState)

    builder.add_node("rag", rag_node)
    builder.add_node("planner", planner_node)
    builder.add_node("security_specialist", security_specialist)
    builder.add_node("bug_specialist", bug_specialist)
    builder.add_node("style_specialist", style_specialist)
    builder.add_node("performance_specialist", performance_specialist)
    builder.add_node("merge", merge_node)
    builder.add_node("judge", judge_node)
    builder.add_node("synthesizer", synthesizer_node)

    builder.add_edge(START, "rag")
    builder.add_edge("rag", "planner")
    builder.add_conditional_edges("planner", _route_to_specialists)
    for domain in ("security", "bug", "style", "performance"):
        builder.add_edge(f"{domain}_specialist", "merge")
    builder.add_edge("merge", "judge")
    builder.add_edge("judge", "synthesizer")
    builder.add_edge("synthesizer", END)

    return builder.compile()


_compiled_graph: CompiledStateGraph | None = None  # type: ignore[type-arg]


def get_compiled_graph() -> CompiledStateGraph:  # type: ignore[type-arg]
    global _compiled_graph
    if _compiled_graph is None:
        _compiled_graph = build_graph()
    return _compiled_graph
