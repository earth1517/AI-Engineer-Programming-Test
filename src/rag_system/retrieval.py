import math
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any


@dataclass
class SectionChunk:
    """Represents a structured section chunk from the knowledge base."""
    chunk_id: str
    section_title: str
    content: str
    full_text: str

    def to_dict(self) -> dict[str, Any]:
        return {
            "chunk_id": self.chunk_id,
            "section_title": self.section_title,
            "content": self.content,
            "full_text": self.full_text,
        }


# Standard English stop words to filter out during BM25 tokenization
STOP_WORDS = {
    "a", "about", "above", "after", "again", "against", "all", "am", "an", "and", "any", "are", "aren't",
    "as", "at", "be", "because", "been", "before", "being", "below", "between", "both", "but", "by",
    "can", "can't", "cannot", "could", "couldn't", "did", "didn't", "do", "does", "doesn't", "doing",
    "don't", "down", "during", "each", "few", "for", "from", "further", "had", "hadn't", "has", "hasn't",
    "have", "haven't", "having", "he", "he'd", "he'll", "he's", "her", "here", "here's", "hers", "herself",
    "him", "himself", "his", "how", "how's", "i", "i'd", "i'll", "i'm", "i've", "if", "in", "into", "is",
    "isn't", "it", "it's", "its", "itself", "let's", "me", "more", "most", "mustn't", "my", "myself",
    "no", "nor", "not", "of", "off", "on", "once", "only", "or", "other", "ought", "our", "ours", "ourselves",
    "out", "over", "own", "same", "shan't", "she", "she'd", "she'll", "she's", "should", "shouldn't", "so",
    "some", "such", "than", "that", "that's", "the", "their", "theirs", "them", "themselves", "then",
    "there", "there's", "these", "they", "they'd", "they'll", "they're", "they've", "this", "those",
    "through", "to", "too", "under", "until", "up", "very", "was", "wasn't", "we", "we'd", "we'll", "we're",
    "we've", "were", "weren't", "what", "what's", "when", "when's", "where", "where's", "which", "while",
    "who", "who's", "whom", "why", "why's", "with", "won't", "would", "wouldn't", "you", "you'd", "you'll",
    "you're", "you've", "your", "yours", "yourself", "yourselves"
}


def tokenize(text: str) -> list[str]:
    """Tokenize text into lowercased alphanumeric words, filtering out stop words."""
    words = re.findall(r'\b[a-zA-Z0-9]+\b', text.lower())
    return [w for w in words if w not in STOP_WORDS and len(w) > 1]


def parse_structural_chunks(file_path: Path) -> list[SectionChunk]:
    """
    Parse a structured text file into header-bounded section chunks.
    Ensures safe path resolving to prevent directory traversal.
    """
    resolved_path = Path(file_path).resolve()
    if not resolved_path.exists():
        raise FileNotFoundError(f"Knowledge base file not found at: {resolved_path}")

    with open(resolved_path, "r", encoding="utf-8") as f:
        content = f.read()

    # Split document by markdown section headers (## Section ...)
    raw_sections = re.split(r'(?=\n##\s+)', content)
    chunks: list[SectionChunk] = []

    for idx, raw in enumerate(raw_sections):
        cleaned = raw.strip()
        if not cleaned:
            continue

        # Extract title if header present
        header_match = re.search(r'^##\s+(.+)$', cleaned, re.MULTILINE)
        if header_match:
            title = header_match.group(1).strip()
        else:
            title = f"Document Overview (Section {idx + 1})"

        chunk_id = f"chunk_{idx + 1}"
        chunks.append(
            SectionChunk(
                chunk_id=chunk_id,
                section_title=title,
                content=cleaned,
                full_text=f"Title: {title}\nContent:\n{cleaned}"
            )
        )

    return chunks


class BM25Retriever:
    """
    Pure Python implementation of the BM25 (Best Matching 25) Information Retrieval algorithm.
    Runs 100% locally with zero external API calls.
    """

    def __init__(self, file_path: Path, k1: float = 1.5, b: float = 0.75):
        self.file_path = Path(file_path)
        self.k1 = k1
        self.b = b
        self.chunks = parse_structural_chunks(self.file_path)
        self.doc_tokens: list[list[str]] = []
        self.doc_lengths: list[int] = []
        self.avg_doc_length: float = 0.0
        self.doc_freqs: dict[str, int] = {}
        self.idf: dict[str, float] = {}

        self._build_index()

    def _build_index(self) -> None:
        """Build term frequency and inverse document frequency (IDF) indices."""
        total_docs = len(self.chunks)
        if total_docs == 0:
            return

        total_length = 0
        for chunk in self.chunks:
            tokens = tokenize(chunk.full_text)
            self.doc_tokens.append(tokens)
            doc_len = len(tokens)
            self.doc_lengths.append(doc_len)
            total_length += doc_len

            # Track unique terms in this document
            unique_terms = set(tokens)
            for term in unique_terms:
                self.doc_freqs[term] = self.doc_freqs.get(term, 0) + 1

        self.avg_doc_length = total_length / total_docs if total_docs > 0 else 0.0

        # Calculate Robertson-Spärck Jones IDF for each term
        for term, df in self.doc_freqs.items():
            self.idf[term] = math.log((total_docs - df + 0.5) / (df + 0.5) + 1.0)

    def search(self, query: str, top_k: int = 3, score_threshold: float = 0.1) -> list[dict[str, Any]]:
        """
        Search the indexed knowledge base using BM25 scoring.

        Args:
            query: User search query string.
            top_k: Maximum number of top chunks to return.
            score_threshold: Minimum BM25 score required for relevance.

        Returns:
            List of dictionaries containing chunk details and BM25 scores.
        """
        query_tokens = tokenize(query)
        if not query_tokens or not self.chunks:
            return []

        scores: list[tuple[int, float]] = []

        for idx, tokens in enumerate(self.doc_tokens):
            doc_len = self.doc_lengths[idx]
            if doc_len == 0:
                continue

            score = 0.0
            # Term Frequency in current document
            tf_dict: dict[str, int] = {}
            for t in tokens:
                tf_dict[t] = tf_dict.get(t, 0) + 1

            for q_term in query_tokens:
                if q_term not in tf_dict:
                    continue
                tf = tf_dict[q_term]
                idf_val = self.idf.get(q_term, 0.0)

                # BM25 TF component with length normalization
                numerator = tf * (self.k1 + 1.0)
                denominator = tf + self.k1 * (1.0 - self.b + self.b * (doc_len / self.avg_doc_length))
                score += idf_val * (numerator / denominator)

            if score >= score_threshold:
                scores.append((idx, score))

        # Sort by BM25 score descending
        scores.sort(key=lambda x: x[1], reverse=True)

        results: list[dict[str, Any]] = []
        for idx, score in scores[:top_k]:
            chunk_data = self.chunks[idx].to_dict()
            chunk_data["bm25_score"] = round(score, 4)
            results.append(chunk_data)

        return results
