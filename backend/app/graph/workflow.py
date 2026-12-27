from langgraph.checkpoint.memory import MemorySaver
from langgraph.graph import END, START, StateGraph

from app.graph.nodes import (
    classifier_node,
    export_report_node,
    financial_terms_node,
    human_review_node,
    ingest_split_node,
    legal_risk_node,
    missing_clauses_node,
    redline_generator_node,
)
from app.graph.state import AuditState


def _route_after_human_review(state: AuditState) -> str:
    """Route back to redline_generator if reviewer requests revision, else export_report."""
    if state.get("human_decision") == "revise":
        return "redline_generator"
    return "export_report"


def build_audit_graph(checkpointer=None):
    """Build and compile the multi-step LangGraph contract audit workflow."""
    builder = StateGraph(AuditState)

    builder.add_node("ingest_split", ingest_split_node)
    builder.add_node("classifier", classifier_node)
    builder.add_node("legal_risk", legal_risk_node)
    builder.add_node("financial_terms", financial_terms_node)
    builder.add_node("missing_clauses", missing_clauses_node)
    builder.add_node("redline_generator", redline_generator_node)
    builder.add_node("human_review", human_review_node)
    builder.add_node("export_report", export_report_node)

    # Sequential ingest -> classify
    builder.add_edge(START, "ingest_split")
    builder.add_edge("ingest_split", "classifier")

    # Parallel fan-out from classifier to 3 specialized analyzers
    builder.add_edge("classifier", "legal_risk")
    builder.add_edge("classifier", "financial_terms")
    builder.add_edge("classifier", "missing_clauses")

    # Fan-in to redline generator
    builder.add_edge("legal_risk", "redline_generator")
    builder.add_edge("financial_terms", "redline_generator")
    builder.add_edge("missing_clauses", "redline_generator")

    # Human-in-the-loop review checkpoint
    builder.add_edge("redline_generator", "human_review")
    builder.add_conditional_edges(
        "human_review",
        _route_after_human_review,
        {
            "redline_generator": "redline_generator",
            "export_report": "export_report",
        },
    )
    builder.add_edge("export_report", END)

    memory = checkpointer or MemorySaver()
    return builder.compile(
        checkpointer=memory,
        interrupt_before=["human_review"],
    )


# Singleton compiled graph with shared MemorySaver checkpointer
audit_graph = build_audit_graph()
