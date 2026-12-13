import json
from pathlib import Path
import fitz  # PyMuPDF
from docx import Document as DocxDocument
import re
import chromadb
from rank_bm25 import BM25Okapi
from sentence_transformers import SentenceTransformer


def _chunk_markdown(text: str, title: str) -> list[tuple[str, str]]:
    """Split Markdown by ## headings, keeping tables & paragraphs with their heading."""
    sections = []
    current_heading = title
    buffer = []

    for line in text.splitlines():
        if line.startswith("## "):
            if buffer and "\n".join(buffer).strip():
                sections.append((current_heading, "\n".join(buffer).strip()))
            current_heading = f"{title} > {line[3:].strip()}"
            buffer = []
        elif line.startswith("# "):
            continue  # Skip top-level title (already in heading_path)
        else:
            buffer.append(line)

    if buffer and "\n".join(buffer).strip():
        sections.append((current_heading, "\n".join(buffer).strip()))
    return sections


def _chunk_docx(path: Path, title: str) -> list[tuple[str, str]]:
    """Walk DOCX body in order (headings, paragraphs, tables) so nothing gets separated."""
    doc = DocxDocument(path)
    sections = []
    current_heading = title
    buffer = []

    # Map XML elements back to python-docx Paragraph / Table objects
    p_map = {p._element: p for p in doc.paragraphs}
    t_map = {t._element: t for t in doc.tables}

    for child in doc.element.body:
        if child in p_map:
            p = p_map[child]
            text = p.text.strip()
            if not text:
                continue
            if p.style.name.startswith("Heading 1"):
                continue
            if p.style.name.startswith("Heading"):
                if buffer:
                    sections.append((current_heading, "\n".join(buffer).strip()))
                current_heading = f"{title} > {text}"
                buffer = []
            else:
                buffer.append(text)
        elif child in t_map:
            table = t_map[child]
            rows = [" | ".join(cell.text.strip() for cell in row.cells) for row in table.rows]
            buffer.append("\n".join(rows))

    if buffer:
        sections.append((current_heading, "\n".join(buffer).strip()))
    return sections


def _chunk_pdf(path: Path, title: str) -> list[tuple[str, str]]:
    """Extract PDF text via PyMuPDF and split cleanly on '## ' section markers."""
    with fitz.open(path) as pdf:
        full_text = "\n".join(page.get_text("text") for page in pdf)

    sections = []
    current_heading = title
    buffer = []
    for line in full_text.splitlines():
        stripped = line.strip()
        if stripped.startswith("## "):
            if buffer and "\n".join(buffer).strip():
                sections.append((current_heading, "\n".join(buffer).strip()))
            current_heading = f"{title} > {stripped[3:].strip()}"
            buffer = []
        elif stripped == title:
            continue
        else:
            buffer.append(line)

    if buffer and "\n".join(buffer).strip():
        sections.append((current_heading, "\n".join(buffer).strip()))
    return sections


def load_and_chunk_documents(
    data_dir: str = "data",
    manifest_path: str = "data/access_manifest.json",
) -> list[dict]:
    manifest = json.loads(Path(manifest_path).read_text(encoding="utf-8"))
    all_chunks = []

    for doc_id, meta in manifest.items():
        path = Path(meta["file_path"])
        title = meta["title"]
        fmt = meta["format"]

        # <-- LOOK HERE 1: Default-restrictive access rule (NEVER public!)
        allowed_roles = meta.get("allowed_roles") or ["executive"]

        if fmt == "md":
            sections = _chunk_markdown(path.read_text(encoding="utf-8"), title)
        elif fmt == "docx":
            sections = _chunk_docx(path, title)
        elif fmt == "pdf":
            sections = _chunk_pdf(path, title)
        else:
            raise ValueError(f"Unsupported format: {fmt}")

        # <-- LOOK HERE 2: Number chunks :0, :1, :2... per document
        for idx, (heading_path, body) in enumerate(sections):
            all_chunks.append({
                "chunk_id": f"{doc_id}:{idx}",
                "doc_id": doc_id,
                "title": title,
                "department": meta["department"],
                "doc_type": fmt,
                "heading_path": heading_path,
                "allowed_roles": allowed_roles,
                # <-- LOOK HERE 3: Prepend heading_path so search sees the section context
                "text": f"[{heading_path}]\n{body}",
            })

    return all_chunks


# if __name__ == "__main__":
#     chunks = load_and_chunk_documents()
#     print(f"Total chunks created: {len(chunks)}")
#     lit = [c for c in chunks if c["doc_id"] == "legal_pending_litigation"][0]
#     print("Unlabeled doc roles:", lit["allowed_roles"])
#     print("Sample chunk:\n", chunks[3]["chunk_id"], "->", chunks[3]["text"][:150])

def _tokenize(text: str) -> list[str]:
    """Lowercase tokenizer keeping hyphenated codes like 'sev-1' or 'aes-256-gcm' intact."""
    return re.findall(r"[a-z0-9_-]+", text.lower())


class RAGIndex:
    def __init__(self, db_dir: str = "chroma_db", model_name: str = "all-MiniLM-L6-v2"):
        self.db_dir = Path(db_dir)
        self.db_dir.mkdir(parents=True, exist_ok=True)
        self.embedder = SentenceTransformer(model_name)
        self.client = chromadb.PersistentClient(path=str(self.db_dir))
        self.collection = self.client.get_or_create_collection(
            name="company_docs",
            metadata={"hnsw:space": "cosine"},
        )
        self.chunks_path = self.db_dir / "chunks.json"
        self.chunks: list[dict] = []
        if self.chunks_path.exists():
            self.chunks = json.loads(self.chunks_path.read_text(encoding="utf-8"))

    def build(self, chunks: list[dict]) -> None:
        """Embed all chunks and persist them to ChromaDB + chunks.json."""
        self.chunks = chunks
        self.chunks_path.write_text(json.dumps(chunks, indent=2), encoding="utf-8")

        # Clear old collection entries if rebuilding
        existing = self.collection.get()["ids"]
        if existing:
            self.collection.delete(ids=existing)

        texts = [c["text"] for c in chunks]
        embeddings = self.embedder.encode(texts, normalize_embeddings=True).tolist()
        metadatas = [
            {
                "doc_id": c["doc_id"],
                "title": c["title"],
                "department": c["department"],
                "doc_type": c["doc_type"],
                "heading_path": c["heading_path"],
                # Pipe-delimited so "|intern|" never matches "|internal|"
                # "allowed_roles_str": "|" + "|".join(c["allowed_roles"]) + "|",
                **{f"role_{r}": True for r in c["allowed_roles"]},
            }
            for c in chunks
        ]
        self.collection.add(
            ids=[c["chunk_id"] for c in chunks],
            documents=texts,
            embeddings=embeddings,
            metadatas=metadatas,
        )
        print(f"Indexed {len(chunks)} chunks into {self.db_dir}/")

    def search(
        self, query: str, user_role: str, top_k: int = 5, mode: str = "hybrid"
    ) -> list[dict]:
        """Permission-aware search supporting 'hybrid', 'semantic', or 'bm25'."""
        allowed_chunks = [c for c in self.chunks if user_role in c["allowed_roles"]]
        if not allowed_chunks:
            return []

        chunk_by_id = {c["chunk_id"]: c for c in allowed_chunks}
        candidate_k = min(max(top_k * 3, 15), len(allowed_chunks))

        # 1. Semantic Search (pre-filtered inside ChromaDB!)
        sem_ranks: dict[str, int] = {}
        sem_scores: dict[str, float] = {}
        if mode in ("hybrid", "semantic"):
            q_emb = self.embedder.encode([query], normalize_embeddings=True).tolist()
            res = self.collection.query(
                query_embeddings=q_emb,
                n_results=candidate_k,
                # where={"allowed_roles_str": {"$contains": f"|{user_role}|"}},
                where={f"role_{user_role}": True},
            )
            for rank, (cid, dist) in enumerate(zip(res["ids"][0], res["distances"][0]), start=1):
                sem_ranks[cid] = rank
                sem_scores[cid] = round(1.0 - dist, 4)

        # 2. BM25 Keyword Search (pre-filtered to allowed_chunks!)
        bm25_ranks: dict[str, int] = {}
        bm25_scores: dict[str, float] = {}
        if mode in ("hybrid", "bm25"):
            bm25 = BM25Okapi([_tokenize(c["text"]) for c in allowed_chunks])
            raw_scores = bm25.get_scores(_tokenize(query))
            scored = sorted(
                zip(allowed_chunks, raw_scores), key=lambda x: x[1], reverse=True
            )[:candidate_k]
            for rank, (chunk, score) in enumerate(scored, start=1):
                if score > 0:  # Only count actual keyword matches
                    cid = chunk["chunk_id"]
                    bm25_ranks[cid] = rank
                    bm25_scores[cid] = round(float(score), 4)

        # 3. Combine with Reciprocal Rank Fusion (RRF)
        candidate_ids = set(sem_ranks) | set(bm25_ranks)
        results = []
        for cid in candidate_ids:
            rrf = 0.0
            if cid in sem_ranks:
                rrf += 1.0 / (60 + sem_ranks[cid])
            if cid in bm25_ranks:
                rrf += 1.0 / (60 + bm25_ranks[cid])
            c = chunk_by_id[cid]
            results.append({
                "chunk_id": cid,
                "doc_id": c["doc_id"],
                "title": c["title"],
                "department": c["department"],
                "heading_path": c["heading_path"],
                "text": c["text"],
                "semantic_score": sem_scores.get(cid, 0.0),
                "bm25_score": bm25_scores.get(cid, 0.0),
                "rrf_score": round(rrf, 6),
            })

        results.sort(key=lambda x: x["rrf_score"], reverse=True)
        return results[:top_k]


if __name__ == "__main__":
    chunks = load_and_chunk_documents()
    index = RAGIndex()
    index.build(chunks)

    print("\n--- Test 1: 'What was Q3 revenue?' as INTERN ---")
    for r in index.search("What was Q3 revenue?", user_role="intern"):
        print(f"  {r['chunk_id']} (sem={r['semantic_score']}, bm25={r['bm25_score']})")

    print("\n--- Test 2: 'What was Q3 revenue?' as FINANCE ---")
    for r in index.search("What was Q3 revenue?", user_role="finance"):
        print(f"  {r['chunk_id']} (sem={r['semantic_score']}, bm25={r['bm25_score']})")