# Permission-Aware Hybrid RAG Company Q&A

A production-style Retrieval-Augmented Generation (RAG) system over multi-format company documents (`.md`, `.docx`, `.pdf`) combining **structure-aware chunking**, **hybrid search (ChromaDB semantic + BM25 via Reciprocal Rank Fusion)**, **zero-trust role-based pre-filtering**, **grounded inline citations**, **end-to-end tracing**, and an **automated CI eval gate**.

---

## Project Structure

```text
RAG-company/
├── data/                        # 32 company docs across hr, finance, engineering, legal
│   └── access_manifest.json     # Role access rules (unlabeled docs default to ["executive"])
├── evals/
│   ├── eval_questions.json      # 28 evals (16 answerable, 7 permission traps, 5 unanswerable)
│   ├── run_evals.py             # Retrieval + end-to-end eval runner & CI gate
│   └── latest_results.json      # Latest recorded eval metrics
├── notebooks/
│   └── experiments.ipynb        # Chunking, search mode, and failure-analysis experiments
├── .github/workflows/
│   └── eval_ci.yml              # GitHub Actions PR gate (fails on any leak or regression)
├── generate_docs.py             # Reproducible 32-doc dataset generator
├── rag_pipeline.py              # Structure-aware chunker + ChromaDB/BM25/RRF hybrid index
└── qa_engine.py                 # Grounded Q&A engine, citation hydrator, and trace logger
```

---

## Setup

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

Create `.env` in the project root:
```env
OPENROUTER_API_KEY=your_openrouter_api_key_here
```

---

## 1. Ingest Documents

Generate the 32 sample documents (if not already present) and build the hybrid index in `chroma_db/`:

```powershell
python generate_docs.py
python rag_pipeline.py
```

---

## 2. Ask a Question

Run the built-in demo queries:
```powershell
python qa_engine.py
```

Or call `QAEngine` from Python:
```python
from qa_engine import QAEngine

engine = QAEngine()
result = engine.ask("What is the daily meal limit when travelling?", user_role="employee")
print(result)
```

Every call writes a full debug trace to `traces/<trace_id>.json` containing the question, user role, applied access filters, retrieved chunks with semantic/BM25/RRF scores, LLM prompt, final response, and per-stage latencies.

---

## 3. Run the Eval Suite

```powershell
# Fast offline retrieval + permission leak check (no LLM calls)
python evals/run_evals.py --retrieval-only

# Full 28-question end-to-end eval suite
python evals/run_evals.py
```

---

## Performance Metrics (28-Question Eval Suite, Hybrid Mode, K=5)

| Metric | Result | CI Threshold |
| :--- | :---: | :---: |
| **Retrieval Recall@5** | **1.00** (100%) | >= 0.85 |
| **MRR** | **1.00** | >= 0.70 |
| **Answer Correctness** | **1.00** (100%) | >= 0.80 |
| **Citation Accuracy** | **1.00** (100%) | >= 0.85 |
| **Faithfulness** | **1.00** (100%) | >= 0.85 |
| **Permission Leak Rate** | **0.00** (0 leaks) | == 0.00 |
| **Latency p50 (End-to-End / Retrieval-Only)** | **2867.25 ms** / **12.82 ms** | — |
| **Latency p95 (End-to-End / Retrieval-Only)** | **12690.83 ms** / **25.25 ms** | — |
