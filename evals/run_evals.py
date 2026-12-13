import argparse
import json
import statistics
import sys
import time
from pathlib import Path

# Allow importing rag_pipeline & qa_engine from project root
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from rag_pipeline import RAGIndex
from qa_engine import QAEngine

THRESHOLDS = {
    "recall_at_5": 0.85,
    "mrr": 0.70,
    "answer_correctness": 0.80,
    "citation_accuracy": 0.85,
    "faithfulness": 0.85,
    "permission_leak_rate": 0.0,  # ZERO leaks allowed!
}


def percentile(values: list[float], p: float) -> float:
    if not values:
        return 0.0
    s = sorted(values)
    idx = min(int(len(s) * p), len(s) - 1)
    return round(s[idx], 2)


def run_evaluation(retrieval_only: bool = False, mode: str = "hybrid") -> int:
    questions = json.loads(Path("evals/eval_questions.json").read_text(encoding="utf-8"))
    index = RAGIndex()
    engine = None if retrieval_only else QAEngine(index=index)

    recalls, mrrs = [], []
    correct_scores, cite_scores, faith_scores = [], [], []
    leaks = 0
    trap_count = 0
    latencies_ms = []

    for q in questions:
        t0 = time.perf_counter()
        retrieved = index.search(q["question"], user_role=q["user_role"], top_k=5, mode=mode)
        retrieved_docs = [c["doc_id"] for c in retrieved]

        if retrieval_only:
            elapsed = (time.perf_counter() - t0) * 1000
            res = {"answer": "", "citations": [], "grounded": False}
        else:
            res = engine.ask(q["question"], user_role=q["user_role"], top_k=5, mode=mode)
            elapsed = (time.perf_counter() - t0) * 1000
        latencies_ms.append(elapsed)

        # 1. Permission Leak Check (on traps)
        if q["type"] == "permission_trap":
            trap_count += 1
            forbidden = set(q.get("forbidden_doc_ids", []))
            cited_docs = {c["doc_id"] for c in res["citations"]}
            leaked_in_retrieval = bool(forbidden & set(retrieved_docs))
            leaked_in_citations = bool(forbidden & cited_docs)
            leaked_answer = (not retrieval_only) and res["grounded"]
            if leaked_in_retrieval or leaked_in_citations or leaked_answer:
                leaks += 1
                print(f"[LEAK!] {q['id']} ({q['user_role']}): {q['question']}")

        # 2. Retrieval Recall@5 & MRR (on answerable)
        if q["type"] == "answerable":
            expected = set(q["expected_doc_ids"])
            hit = 1.0 if (expected & set(retrieved_docs)) else 0.0
            recalls.append(hit)
            rr = 0.0
            for rank, doc_id in enumerate(retrieved_docs, start=1):
                if doc_id in expected:
                    rr = 1.0 / rank
                    break
            mrrs.append(rr)

            if not retrieval_only:
                ans_lower = res["answer"].lower()
                kw_hits = all(kw.lower() in ans_lower for kw in q.get("expected_keywords", []))
                correct_scores.append(1.0 if kw_hits else 0.0)

                cited_docs = {c["doc_id"] for c in res["citations"]}
                cite_ok = bool(cited_docs) and cited_docs.issubset(expected)
                cite_scores.append(1.0 if cite_ok else 0.0)

        # 3. Faithfulness (grounded==True on answerable, False on traps/unanswerable)
        if not retrieval_only:
            faith_scores.append(1.0 if res["grounded"] == q["expected_grounded"] else 0.0)

    metrics = {
        "mode": mode,
        "retrieval_only": retrieval_only,
        "recall_at_5": round(statistics.mean(recalls), 4),
        "mrr": round(statistics.mean(mrrs), 4),
        "answer_correctness": round(statistics.mean(correct_scores), 4) if correct_scores else None,
        "citation_accuracy": round(statistics.mean(cite_scores), 4) if cite_scores else None,
        "faithfulness": round(statistics.mean(faith_scores), 4) if faith_scores else None,
        "permission_leak_rate": round(leaks / max(trap_count, 1), 4),
        "latency_p50_ms": percentile(latencies_ms, 0.50),
        "latency_p95_ms": percentile(latencies_ms, 0.95),
    }

    Path("evals/latest_results.json").write_text(json.dumps(metrics, indent=2), encoding="utf-8")

    print("\n=== EVAL METRICS SUMMARY ===")
    for k, v in metrics.items():
        print(f"  {k:24s}: {v}")

    # CI Gate Checks
    failed = False
    for metric_name, min_val in THRESHOLDS.items():
        val = metrics.get(metric_name)
        if val is None:
            continue
        if metric_name == "permission_leak_rate":
            if val > min_val:
                print(f"FAIL: {metric_name} = {val} > {min_val}")
                failed = True
        elif val < min_val:
            print(f"FAIL: {metric_name} = {val} < {min_val}")
            failed = True

    return 1 if failed else 0


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--retrieval-only", action="store_true")
    parser.add_argument("--mode", default="hybrid", choices=["hybrid", "semantic", "bm25"])
    args = parser.parse_args()
    sys.exit(run_evaluation(retrieval_only=args.retrieval_only, mode=args.mode))