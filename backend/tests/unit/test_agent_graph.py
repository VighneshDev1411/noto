from src.services.agent.graph import build_graph


def test_judge_runs_before_synthesizer() -> None:
    edges = build_graph().builder.edges

    assert ("bug_specialist", "merge") in edges
    assert ("merge", "judge") in edges
    assert ("judge", "synthesizer") in edges
    assert ("synthesizer", "__end__") in edges
    assert ("synthesizer", "judge") not in edges
