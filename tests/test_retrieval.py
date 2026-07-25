import pytest
from pathlib import Path
from src.rag_system.retrieval import BM25Retriever, parse_structural_chunks, tokenize

TEST_KB_PATH = Path(__file__).resolve().parent.parent / "data" / "knowledge_base.txt"


def test_tokenize():
    text = "The International Travel policy requires VP-level approval!"
    tokens = tokenize(text)
    assert "international" in tokens
    assert "travel" in tokens
    assert "policy" in tokens
    assert "requires" in tokens
    assert "approval" in tokens
    # Stop words like "the" should be filtered
    assert "the" not in tokens


def test_parse_structural_chunks():
    chunks = parse_structural_chunks(TEST_KB_PATH)
    assert len(chunks) >= 4
    section_titles = [c.section_title for c in chunks]
    assert any("Travel Policy" in title for title in section_titles)
    assert any("Remote Work" in title for title in section_titles)
    assert any("Equipment Request" in title for title in section_titles)
    assert any("Expense Reimbursement" in title for title in section_titles)


def test_bm25_retrieval_travel_query():
    retriever = BM25Retriever(file_path=TEST_KB_PATH)
    results = retriever.search("What is the policy on international travel?", top_k=3)

    assert len(results) > 0
    top_chunk = results[0]
    assert "Travel Policy" in top_chunk["section_title"]
    assert top_chunk["bm25_score"] > 0.0


def test_bm25_retrieval_out_of_domain():
    retriever = BM25Retriever(file_path=TEST_KB_PATH)
    # Search for something completely absent from corporate policy KB
    results = retriever.search("How do I bake a chocolate cake with frosting?", top_k=3)

    assert len(results) == 0


def test_invalid_kb_file_path():
    invalid_path = Path(__file__).resolve().parent / "non_existent_file.txt"
    with pytest.raises(FileNotFoundError):
        BM25Retriever(file_path=invalid_path)
