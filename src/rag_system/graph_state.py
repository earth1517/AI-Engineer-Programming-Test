from typing import Any, TypedDict


class RAGState(TypedDict):
    """
    LangGraph state dictionary passed between nodes in the multi-agent RAG workflow.
    """
    user_query: str
    retrieved_chunks: list[dict[str, Any]]
    final_report: str
    status: str
    trace_logs: list[str]
    telemetry: dict[str, Any]
