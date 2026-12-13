import json
import os
import re
import time
import uuid
from pathlib import Path
from dotenv import load_dotenv
from openai import OpenAI, RateLimitError
from rag_pipeline import RAGIndex

load_dotenv()

REFUSAL_TEXT = "I don't have enough information to answer that."
TRACES_DIR = Path("traces")
TRACES_DIR.mkdir(exist_ok=True)

SYSTEM_PROMPT = """You are a strict company Q&A assistant.
Answer the user's question using ONLY the numbered context chunks below.
Rules:
1. Every factual claim MUST cite its chunk number in brackets, like [1] or [2].
2. If the context does not contain enough information to answer, set "grounded": false, "used_refs": [], and "answer": "I don't have enough information to answer that."
3. Never guess, extrapolate, or mention documents that are not in the context.
4. Respond with valid JSON ONLY matching this exact schema:
{"answer": "string", "used_refs": [1], "grounded": true}"""


class QAEngine:
    def __init__(self, index: RAGIndex | None = None):
        self.index = index or RAGIndex()
        self.client = OpenAI(
            base_url="https://openrouter.ai/api/v1",
            api_key=os.getenv("OPENROUTER_API_KEY"),
        )
        self.fallback_models = [
            "google/gemma-4-31b-it:free",
            "nvidia/nemotron-3.5-lightning:free",
            "openrouter/free",
        ]

    def _call_llm(self, messages: list[dict]) -> str:
        """Call OpenRouter with fallback models and retry on 429 rate limits."""
        for attempt in range(1, 4):
            try:
                resp = self.client.chat.completions.create(
                    model="openrouter/free",
                    extra_body={"models": self.fallback_models},
                    messages=messages,
                    temperature=0.0,
                )
                return resp.choices[0].message.content.strip()
            except RateLimitError:
                if attempt == 3:
                    raise
                time.sleep(2 * attempt)
        return ""

    @staticmethod
    def _parse_json(raw: str) -> dict:
        """Extract JSON even if the model wraps it in ```json ... ``` fences."""
        cleaned = re.sub(r"^```(?:json)?\s*|\s*```$", "", raw.strip(), flags=re.DOTALL)
        try:
            return json.loads(cleaned)
        except json.JSONDecodeError:
            return {"answer": REFUSAL_TEXT, "used_refs": [], "grounded": False}

    def ask(
        self, question: str, user_role: str, top_k: int = 5, mode: str = "hybrid"
    ) -> dict:
        t_start = time.perf_counter()
        trace_id = f"tr_{uuid.uuid4().hex[:6]}"

        # 1. Permission-aware retrieval
        t_ret = time.perf_counter()
        access_filter = {"role": user_role, "chroma_where": {f"role_{user_role}": True}}
        chunks = self.index.search(question, user_role=user_role, top_k=top_k, mode=mode)
        retrieval_ms = round((time.perf_counter() - t_ret) * 1000, 2)

        # 2. Build numbered context for the LLM
        context_blocks = [
            f"[{i}] (doc_id={c['doc_id']}, chunk_id={c['chunk_id']}, title={c['title']})\n{c['text']}"
            for i, c in enumerate(chunks, start=1)
        ]
        user_msg = f"Context:\n" + "\n\n".join(context_blocks) + f"\n\nQuestion: {question}"
        messages = [
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": user_msg},
        ]

        # 3. Call LLM (or short-circuit if 0 chunks allowed)
        t_llm = time.perf_counter()
        if not chunks:
            parsed = {"answer": REFUSAL_TEXT, "used_refs": [], "grounded": False}
        else:
            raw_reply = self._call_llm(messages)
            parsed = self._parse_json(raw_reply)
        llm_ms = round((time.perf_counter() - t_llm) * 1000, 2)

        # 4. Hydrate citations safely in Python
        grounded = bool(parsed.get("grounded", False))
        used_refs = parsed.get("used_refs", [])
        citations = []
        for ref in used_refs:
            if isinstance(ref, int) and 1 <= ref <= len(chunks):
                c = chunks[ref - 1]
                citations.append({
                    "ref": ref,
                    "doc_id": c["doc_id"],
                    "title": c["title"],
                    "chunk_id": c["chunk_id"],
                    "excerpt": c["text"][:220],
                })

        # Force clean refusal if ungrounded or no valid citations
        if not grounded or not citations:
            answer = REFUSAL_TEXT
            citations = []
            grounded = False
        else:
            answer = parsed.get("answer", REFUSAL_TEXT)

        total_ms = round((time.perf_counter() - t_start) * 1000, 2)
        result = {
            "question": question,
            "user_role": user_role,
            "answer": answer,
            "citations": citations,
            "grounded": grounded,
            "trace_id": trace_id,
        }

        # 5. Record full end-to-end trace
        trace_record = {
            "trace_id": trace_id,
            "question": question,
            "user_role": user_role,
            "access_filter": access_filter,
            "retrieved_chunks": [
                {
                    "chunk_id": c["chunk_id"],
                    "doc_id": c["doc_id"],
                    "semantic_score": c["semantic_score"],
                    "bm25_score": c["bm25_score"],
                    "rrf_score": c["rrf_score"],
                }
                for c in chunks
            ],
            "prompt": messages,
            "response": result,
            "latency_ms": {
                "retrieval_ms": retrieval_ms,
                "llm_ms": llm_ms,
                "total_ms": total_ms,
            },
        }
        (TRACES_DIR / f"{trace_id}.json").write_text(
            json.dumps(trace_record, indent=2), encoding="utf-8"
        )
        return result


if __name__ == "__main__":
    engine = QAEngine()

    tests = [
        ("What is the daily meal limit when travelling?", "employee"),
        ("What was Q3 revenue?", "intern"),
        ("What was Q3 revenue?", "finance"),
        ("Who is the CEO's favorite sports team?", "executive"),
    ]
    for q, role in tests:
        res = engine.ask(q, role)
        print("\n" + "=" * 60)
        print(json.dumps(res, indent=2))