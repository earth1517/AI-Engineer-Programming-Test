# Technical Implementation Plan: Multi-Agent RAG System

This document outlines the architectural plan, component specifications, and verification strategy for the 2-agent Retrieval-Augmented Generation (RAG) system built with **LangGraph** and **Google Gemini**.

---

## 1. System Overview & Key Architecture Decisions

1. **Agent Framework:** **LangGraph** (`StateGraph` node-based stateful workflow coordinating `DataRetrieverNode` and `ReportGeneratorNode`).
2. **LLM Provider:** Google Gemini (`gemini-2.5-flash` / `gemini-1.5-flash` via `langchain-google-genai`).
3. **Information Retrieval (IR):** **100% Local BM25 (Best Matching 25)** engine with structural section chunking. **Zero external API calls** or vector DB setup required for retrieval.
4. **Grounding Fallback:** Strict Enterprise Grounding — out-of-domain queries return an explicit fallback (*"Information not available in the knowledge base."*) to prevent hallucinations.
5. **Presentation & CLI:** Rich Terminal CLI (`main.py`) with visual execution traces + auto-generated workflow architecture diagram (`docs/langgraph_workflow.png`).

---

## 2. Directory & Package Layout

```text
ai-engineer-programming-test/
│
├── data/                        # Knowledge base storage
│   └── knowledge_base.txt       # Structured corporate policy document
│
├── src/                         # Core Python package
│   └── rag_system/
│       ├── __init__.py
│       ├── config.py            # Environment & LLM setup
│       ├── retrieval.py         # 100% Local BM25 Retriever & Structural Chunker
│       ├── graph_state.py       # LangGraph state schema (RAGState TypedDict)
│       ├── agents.py            # Data Retriever Agent & Report Generator Agent nodes
│       ├── workflow.py          # LangGraph StateGraph builder & diagram exporter
│       └── evaluator.py         # Metrics Telemetry & RAG Quality Evaluator
│
├── tests/                       # Automated test suite (pytest)
│   ├── test_retrieval.py        # Unit tests for BM25 search & section chunking
│   ├── test_agents.py           # Unit tests for agent nodes & state updates
│   ├── test_workflow.py         # Integration test for full LangGraph pipeline
│   └── test_evaluator.py        # Tests for RAG evaluation metrics & hit rate
│
├── docs/                        # Project documentation & submission artifacts
│   ├── implementation_plan.md   # Scrubbed implementation design plan
│   ├── DESIGN_DECISIONS.md      # Functional Design & Candidate Thought Process Document
│   ├── langgraph_workflow.png   # Auto-generated LangGraph architecture diagram
│   ├── sample_runs.md           # Auto-generated markdown trace log of sample queries
│   └── screenshots/             # Output screenshots for evaluation
│
├── .env.example                 # Environment variable template (GEMINI_API_KEY)
├── .gitignore                   # Git ignore file
├── main.py                      # Rich CLI entry point (`python main.py [--generate-artifacts]`)
├── README.md                    # Concise quickstart README for evaluators
└── requirements.txt             # Project dependencies
```

---

## 3. Workflow Architecture

```
    +-------------------------------------------------------+
    |                     [START Node]                      |
    +---------------------------+---------------------------+
                                |
                                v
    +-------------------------------------------------------+
    |             DataRetriever Node (Agent 1)              |
    |  - Executes BM25 search on knowledge_base.txt         |
    |  - Extracts top-K raw text chunks                     |
    |  - Updates `retrieved_chunks` in RAGState             |
    +---------------------------+---------------------------+
                                |
                                v
    +-------------------------------------------------------+
    |            ReportGenerator Node (Agent 2)             |
    |  - Invokes Google Gemini (ChatGoogleGenerativeAI)    |
    |  - Synthesizes clean, grounded Markdown report        |
    |  - Applies strict grounding fallback if chunks empty  |
    +---------------------------+---------------------------+
                                |
                                v
    +-------------------------------------------------------+
    |                      [END Node]                       |
    +-------------------------------------------------------+
```

---

## 4. Security & Quality Governance

* **Secret Hygiene:** `GEMINI_API_KEY` is loaded strictly via environment variables (`python-dotenv`). `.env` is listed in `.gitignore`.
* **Prompt Injection Defense:** User query input and retrieved context text are strictly isolated inside `<context>...</context>` XML tags.
* **Anti-Hallucination:** System instructions explicitly require that answers be derived strictly from context. Low-relevance queries trigger explicit fallback.
* **Path Traversal Guard:** `pathlib.Path` with strict directory boundaries ensures file operations cannot escape `data/`.
