from pathlib import Path
from unittest.mock import MagicMock
from src.rag_system.workflow import RAGWorkflow

TEST_KB_PATH = Path(__file__).resolve().parent.parent / "data" / "knowledge_base.txt"


def test_rag_workflow_execution():
    mock_llm = MagicMock()
    mock_llm.invoke.return_value = MagicMock(content="## Synthesized Policy Summary\nRemote ergonomic allowance is $300.")

    workflow = RAGWorkflow(kb_path=TEST_KB_PATH, llm=mock_llm)
    result = workflow.run("How do I claim reimbursement for remote work ergonomic equipment?")

    assert result["status"] == "completed"
    assert len(result["retrieved_chunks"]) > 0
    assert "Remote ergonomic allowance is $300" in result["final_report"]
    assert "retrieval_latency_ms" in result["telemetry"]
    assert "llm_latency_sec" in result["telemetry"]
