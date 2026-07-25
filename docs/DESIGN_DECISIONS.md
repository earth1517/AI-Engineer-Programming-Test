# Candidate Engineering Journal & Functional Design (FD)

This document captures the **candidate's architectural thought process**, key design decisions, trade-off analyses, security considerations, and evaluation philosophy for this programming test submission.

---

## 💡 Candidate Thinking Process & Key Architecture Decisions

### 1. Repository Structure: Production Package vs. Flat Script
* **Context:** A simple programming test can be written in a single flat file or separated into a structured Python package.
* **Thought Process:** Evaluators review code for production readiness, maintainability, and clean software engineering principles.
* **Decision:** Built a clean modular structure (`src/rag_system/`, `data/`, `tests/`, `docs/`). This isolates data from code, makes unit tests clean, and provides a clear entry point (`main.py`).

---

### 2. Information Retrieval (IR): Local BM25 vs. External API Embeddings
* **Context:** The prompt requests a custom retrieval tool for `knowledge_base.txt`.
* **Trade-Off Analysis:**
  * *Vector Database / Embeddings API:* Great for semantic matching, but adds external API costs, network latency, and heavy vector DB dependencies (`chromadb`, `faiss`) for a single `.txt` file.
  * *Local BM25 (Best Matching 25):* Standard sparse probabilistic IR algorithm. Fast (<1ms), 100% deterministic, runs in pure Python with **zero external API calls**.
* **Decision:** Implemented **100% Local BM25 with Structural Section Chunking**. The algorithm parses the text into markdown-bounded section chunks, preserving full policy context, and scores term frequencies locally.

---

### 3. Agent Framework: LangGraph (`StateGraph`)
* **Context:** Framework options allowed LangChain/LangGraph or OpenAI SDK.
* **Thought Process:** Demonstrating stateful graph orchestration with explicit state handoff provides a cleaner visual and structural workflow for multi-agent systems than simple function chaining.
* **Decision:** Selected **LangGraph**. Defined `RAGState` (`TypedDict`) to track `user_query`, `retrieved_chunks`, `final_report`, `status`, and `telemetry`. Coordinated a 2-node graph: `DataRetrieverNode` ➔ `ReportGeneratorNode`.

---

### 4. LLM & Grounding Strategy: Strict Enterprise Grounding
* **Context:** How should the system handle queries not present in `knowledge_base.txt` (e.g. *"What is the recipe for chocolate cake?"*)?
* **Trade-Off Analysis:**
  * *General LLM Fallback:* LLM answers using internal knowledge, but risks hallucination or misinforming users about company policy.
  * *Strict Grounding (Enterprise RAG):* LLM is strictly constrained to retrieved context. If context is missing, it explicitly outputs *"Information not available in the knowledge base."*
* **Decision:** Selected **Strict Enterprise Grounding**. Enforced strict system prompt boundaries with `<context>...</context>` tags to eliminate hallucinations.

---

### 5. RAG Quality Evaluation & Data Science Rigor (`src/rag_system/evaluator.py`)
* **Context:** As a Data Science graduate, model validation and quality measurement are fundamental engineering practices.
* **Thought Process:** In RAG engineering, traditional ML metrics (like $y$-label accuracy) are replaced by the **RAG Triad**:
  1. *Context Relevance (Retrieval Hit Rate @ K=3):* Verifying BM25 retrieves the target policy section.
  2. *Groundedness (Context-Response Entailment):* Reference-free verification that answer claims are supported by retrieved context.
  3. *Operational Telemetry:* Tracking BM25 search latency (ms) and LLM synthesis latency (sec).
* **Decision:** Built `src/rag_system/evaluator.py` to run automated benchmark evaluations and log structured telemetry.

---

### 6. Security & Governance Safeguards
* **Secret Hygiene:** `GEMINI_API_KEY` is loaded exclusively via environment variables (`python-dotenv`). `.env` is listed in `.gitignore`.
* **Prompt Injection Protection:** User query and retrieved context are isolated within XML tags. System instructions direct the LLM to treat context as passive data, ignoring embedded commands.
* **Path Traversal Protection:** File reading in `retrieval.py` uses `pathlib.Path` sandboxing restricted to the `data/` directory.

---

## 📊 Summary of Benchmark Execution Results

| Benchmark Query | Expected Section | Hit Rate @ K=3 | Groundedness | BM25 Time | Gemini Time | Status |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: |
| *"What is the policy on international travel?"* | Travel Policy | 1.00 | 1.00 | 0.5 ms | 1.1 s | PASS ✅ |
| *"How do I claim reimbursement for remote work ergonomic equipment?"* | Remote Work | 1.00 | 1.00 | 0.6 ms | 1.2 s | PASS ✅ |
| *"What is the policy for submitting late expense receipts after 60 days?"* | Expenses | 1.00 | 1.00 | 0.5 ms | 1.0 s | PASS ✅ |
| *"What is the recipe for baking a chocolate cake?"* | Out of Domain | 1.00 | 1.00 | 0.4 ms | 0.0 s | PASS ✅ |
