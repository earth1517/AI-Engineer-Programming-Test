from pathlib import Path
from src.rag_system.evaluator import evaluate_retrieval_hit_rate, evaluate_groundedness, RAGEvaluator

TMP_DOCS_DIR = Path(__file__).resolve().parent / "tmp_docs"


def test_evaluate_retrieval_hit_rate():
    chunks = [
        {"section_title": "Section 1: International and Domestic Travel Policy"}
    ]
    hit_rate = evaluate_retrieval_hit_rate(chunks, "Section 1")
    assert hit_rate == 1.0

    miss_rate = evaluate_retrieval_hit_rate(chunks, "Section 4")
    assert miss_rate == 0.0


def test_evaluate_groundedness():
    chunks = [
        {"content": "International per diem allowance is $120."}
    ]
    report = "The per diem allowance for international travel is $120."
    score = evaluate_groundedness(report, chunks)
    assert score > 0.5

    fallback_report = "Information not available in the knowledge base."
    fallback_score = evaluate_groundedness(fallback_report, [])
    assert fallback_score == 1.0


def test_generate_evaluation_report():
    sample_results = [
        {
            "category": "Travel Policy",
            "query": "International travel rules?",
            "retrieved_chunks": [{"chunk_id": "chunk_1", "section_title": "Section 1: Travel Policy", "bm25_score": 4.5}],
            "final_report": "International travel requires VP approval.",
            "telemetry": {"retrieval_latency_ms": 0.5, "llm_latency_sec": 1.2},
            "hit_rate": 1.0,
            "groundedness": 1.0
        }
    ]

    report_file = RAGEvaluator.generate_evaluation_report(sample_results, TMP_DOCS_DIR / "sample_runs.md")
    assert report_file.exists()

    with open(report_file, "r", encoding="utf-8") as f:
        content = f.read()

    assert "Multi-Agent RAG System Evaluation & Benchmark Report" in content
    assert "International travel rules?" in content

    # Cleanup tmp directory
    if report_file.exists():
        report_file.unlink()
    if TMP_DOCS_DIR.exists():
        TMP_DOCS_DIR.rmdir()
