
from langgraph.graph import StateGraph, START, END

from src.ai.schemas import AgentState

from src.ai.nodes import (
    route_question,
    make_retrieve_kb_node,
    grade_kb_evidence,
    search_web,
    grade_web_evidence,
    rewrite_query,
    generate_from_kb,
    generate_from_web,
    direct_answer,
    answer_insufficient,
    route_after_router,
    decide_after_kb_grade,
    decide_after_web_grade,
)


def build_graph(retriever):

    workflow = StateGraph(AgentState)

    # Register nodes
    workflow.add_node("route_question", route_question)

    workflow.add_node(
        "retrieve_kb",
        make_retrieve_kb_node(retriever)
    )

    workflow.add_node("grade_kb_evidence", grade_kb_evidence)
    workflow.add_node("search_web", search_web)
    workflow.add_node("grade_web_evidence", grade_web_evidence)
    workflow.add_node("rewrite_query", rewrite_query)

    workflow.add_node("generate_from_kb", generate_from_kb)
    workflow.add_node("generate_from_web", generate_from_web)

    workflow.add_node("direct_answer", direct_answer)
    workflow.add_node("answer_insufficient", answer_insufficient)

    # Starting point
    workflow.add_edge(START, "route_question")

    # Router
    workflow.add_conditional_edges(
        "route_question",
        route_after_router,
        {
            "retrieve_kb": "retrieve_kb",
            "direct_answer": "direct_answer",
        }
    )

    # Private KB
    workflow.add_edge(
        "retrieve_kb",
        "grade_kb_evidence"
    )

    workflow.add_conditional_edges(
        "grade_kb_evidence",
        decide_after_kb_grade,
        {
            "generate_from_kb": "generate_from_kb",
            "search_web": "search_web",
        }
    )

    # Web search
    workflow.add_edge(
        "search_web",
        "grade_web_evidence"
    )

    workflow.add_conditional_edges(
        "grade_web_evidence",
        decide_after_web_grade,
        {
            "generate_from_web": "generate_from_web",
            "rewrite_query": "rewrite_query",
            "answer_insufficient": "answer_insufficient",
        }
    )

    # Retry loop
    workflow.add_edge(
        "rewrite_query",
        "retrieve_kb"
    )

    # Terminal nodes
    workflow.add_edge("generate_from_kb", END)
    workflow.add_edge("generate_from_web", END)
    workflow.add_edge("direct_answer", END)
    workflow.add_edge("answer_insufficient", END)

    return workflow.compile()
