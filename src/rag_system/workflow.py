from pathlib import Path
from typing import Any
from langgraph.graph import StateGraph, START, END
from src.rag_system.graph_state import RAGState
from src.rag_system.agents import DataRetrieverNode, ReportGeneratorNode
from src.rag_system.config import DEFAULT_KB_PATH


class RAGWorkflow:
    """
    Orchestrates the 2-agent RAG workflow using LangGraph's StateGraph.
    """

    def __init__(self, kb_path: Path | None = None, llm=None):
        self.kb_path = Path(kb_path) if kb_path else DEFAULT_KB_PATH
        self.retriever_node = DataRetrieverNode(kb_path=self.kb_path)
        self.generator_node = ReportGeneratorNode(llm=llm)
        self.graph = self._build_graph()

    def _build_graph(self):
        """Construct and compile the LangGraph StateGraph."""
        builder = StateGraph(RAGState)

        # Add Nodes
        builder.add_node("data_retriever", self.retriever_node)
        builder.add_node("report_generator", self.generator_node)

        # Add Edges (Sequential Handoff: START -> data_retriever -> report_generator -> END)
        builder.add_edge(START, "data_retriever")
        builder.add_edge("data_retriever", "report_generator")
        builder.add_edge("report_generator", END)

        return builder.compile()

    def run(self, query: str) -> RAGState:
        """
        Execute the multi-agent pipeline for a user query.
        """
        initial_state: RAGState = {
            "user_query": query,
            "retrieved_chunks": [],
            "final_report": "",
            "status": "init",
            "trace_logs": [f"[System] Initializing RAG pipeline for query: '{query}'"],
            "telemetry": {}
        }

        result = self.graph.invoke(initial_state)
        return result

    def export_graph_diagram(self, output_dir: Path) -> Path:
        """
        Export the LangGraph architecture diagram as an image or Mermaid file under docs/.
        """
        output_dir = Path(output_dir)
        output_dir.mkdir(parents=True, exist_ok=True)
        img_path = output_dir / "langgraph_workflow.png"
        mermaid_path = output_dir / "langgraph_workflow.mermaid"

        # Attempt to save PNG using LangGraph's draw_mermaid_png
        try:
            png_bytes = self.graph.get_graph().draw_mermaid_png()
            with open(img_path, "wb") as f:
                f.write(png_bytes)
            return img_path
        except Exception:
            # Fallback to saving Mermaid text representation if PNG renderer dependencies missing
            mermaid_str = self.graph.get_graph().draw_mermaid()
            with open(mermaid_path, "w", encoding="utf-8") as f:
                f.write(mermaid_str)
            return mermaid_path
