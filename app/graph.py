from langgraph.graph import END, START, StateGraph

from app import config, nodes
from app.state import State


def _next_step(state: State) -> str:
    if state["quality_score"] < 6 and state.get("improvements", 0) < config.MAX_IMPROVEMENTS:
        return "improve"
    return "end"


def build_workflow():
    g = StateGraph(State)
    g.add_node("basic", nodes.generate_basic_description)
    g.add_node("features", nodes.add_features)
    g.add_node("audience", nodes.identify_audience)
    g.add_node("seo", nodes.generate_seo_keywords)
    g.add_node("marketing", nodes.create_marketing_message)
    g.add_node("final", nodes.polish_final_description)
    g.add_node("evaluate", nodes.evaluate_quality)
    g.add_node("improve", nodes.improve_description)

    g.add_edge(START, "basic")
    for name in ("features", "audience", "seo"):  # parallel fan-out
        g.add_edge("basic", name)
    g.add_edge(["features", "audience", "seo"], "marketing")  # fan-in
    g.add_edge("marketing", "final")
    g.add_edge("final", "evaluate")
    g.add_conditional_edges("evaluate", _next_step, {"improve": "improve", "end": END})
    g.add_edge("improve", "evaluate")
    return g.compile()
