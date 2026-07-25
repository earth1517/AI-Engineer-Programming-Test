# Architecture & Design Rationale

I designed this multi-agent RAG system to demonstrate production-grade software engineering, deterministic retrieval, and rigorous system evaluation. Below is my rationale for the key architectural choices made in this project.

---

### 1. Modular Package Architecture (`src/`, `data/`, `tests/`, `docs/`)
* **Choice:** Structured the codebase as a modular Python package instead of a flat script.
* **Rationale:** Establishes clear separation of concerns between raw data, core agent logic, automated tests, and submission documentation.

### 2. 100% Local BM25 Information Retrieval
* **Choice:** Built a custom, pure-Python BM25 (Best Matching 25) retriever with structural section chunking.
* **Rationale:** Eliminates external API dependencies and vector database overhead for a single policy file. It runs deterministically in sub-milliseconds (<1ms) and parses section headers (`# Policy Name`) to keep context blocks intact.

### 3. LangGraph Multi-Agent Orchestration
* **Choice:** Orchestrated the 2-agent workflow using LangGraph (`StateGraph`).
* **Rationale:** Provides explicit, stateful node handoffs between `DataRetrieverNode` and `ReportGeneratorNode`, maintaining a structured `RAGState` across the pipeline.

### 4. Strict Enterprise Grounding & Anti-Hallucination Fallback
* **Choice:** Enforced strict prompt scoping (`<context>` tags) and a low-relevance fallback (*"Information not available in the knowledge base."*).
* **Rationale:** Ensures the Report Generator Agent never invents policy rules or answers out-of-domain queries, meeting enterprise compliance standards.

### 5. RAG Quality Evaluation & Data Science Rigor
* **Choice:** Built an automated evaluator (`src/rag_system/evaluator.py`) tracking Retrieval Hit Rate @ K=3, Reference-Free Groundedness (Context-Response Entailment), and latency metrics.
* **Rationale:** Leveraging my Data Science background, I believe LLM applications must be measured quantitatively. I evaluate retrieval precision and factual consistency alongside system performance.

### 6. Security Safeguards
* **Secret Hygiene:** `GEMINI_API_KEY` loaded via environment variables (`.env` ignored in Git).
* **Prompt Injection Defense:** Context isolated inside XML tags with system instructions requiring the LLM to treat context strictly as passive data.
* **Path Traversal Protection:** File reading sandboxed using `pathlib.Path`.
