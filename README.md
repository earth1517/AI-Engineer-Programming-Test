# Multi-Agent RAG System (LangGraph + Google Gemini)

A production-grade, 2-agent Retrieval-Augmented Generation (RAG) system built with **LangGraph** and **Google Gemini**, featuring **100% local BM25 information retrieval** and strict enterprise grounding.

> 📌 **NOTE FOR EVALUATORS:**
> To review the candidate's thought process, architectural trade-offs, security considerations, and evaluation approach, please see:
> * 📄 **[Candidate Thinking Process & Functional Design (FD)](docs/DESIGN_DECISIONS.md)**
> * 📄 **[Technical Implementation Plan](docs/implementation_plan.md)**

---

## 📸 Final Output Screenshots (Test Deliverables)

Below are the terminal screenshots capturing the live execution of the Data Retriever Agent (BM25 Engine) and Report Generator Agent (Gemini LLM) across sample queries:

### Sample 1: International Travel Policy Query
![Sample 1: International Travel Policy](docs/screenshots/sample_run_1_travel_policy.svg)

### Sample 2: Remote Work & Ergonomic Allowance Query
![Sample 2: Remote Work Allowance](docs/screenshots/sample_run_2_remote_work_allowance.svg)

### Sample 3: Expense Reimbursement Query
![Sample 3: Expense Reimbursement](docs/screenshots/sample_run_3_expense_reimbursement.svg)

---

## ⚡ 1-Minute Quickstart

```bash
# 1. Install dependencies
pip install -r requirements.txt

# 2. Configure Gemini API Key (copy template)
copy .env.example .env
# Edit .env and set GEMINI_API_KEY=your_key_here

# 3. Run automated tests (runs offline in <2s)
pytest -v

# 4. Launch interactive CLI or generate submission artifacts
python main.py
python main.py --generate-artifacts
```

---

## 🏗️ System Architecture

```mermaid
graph TD
    A[User Query] --> B[START Node]
    B --> C[DataRetriever Node - Agent 1]
    C -->|Executes Local BM25 Search| D[(data/knowledge_base.txt)]
    D -->|Extracts Top-K Chunks| C
    C -->|Passes RAGState with Context| E[ReportGenerator Node - Agent 2]
    E -->|Invokes Google Gemini LLM| F[Gemini 2.5 Flash / 1.5 Flash]
    F -->|Synthesizes Grounded Markdown Report| E
    E --> G[END Node]
    G --> H[Rich Terminal CLI Output]
```

### Core Components:
1. **Data Retriever Agent (Local BM25):** Pure-Python BM25 search engine with structural section chunking. **Zero external API calls** for retrieval.
2. **Report Generator Agent (Google Gemini):** Synthesizes grounded Markdown reports. Returns explicit fallback (*"Information not available in the knowledge base."*) for out-of-domain queries.
3. **Unified Evaluator (`src/rag_system/evaluator.py`):** Measures Retrieval Hit Rate @ K=3, reference-free Groundedness scores, and latency telemetry (ms/sec).

---

## 📄 Documentation Index for Evaluators

* **[Candidate Functional Design & Thinking Process](docs/DESIGN_DECISIONS.md):** Deep-dive into architectural rationale, trade-off analysis, security safeguards, and data science evaluation philosophy.
* **[Technical Implementation Plan](docs/implementation_plan.md):** Complete technical specifications, component contracts, and package design.
* **[Sample Benchmark Trace Log](docs/sample_runs.md):** Auto-generated execution traces and evaluation metrics across benchmark test queries.
