"""
Embedding and Retrieval Service using ChromaDB + Local BGE Model.

Zero-setup, no API Key needed for embeddings.
"""

import os

# Use HuggingFace mirror for China
os.environ.setdefault("HF_ENDPOINT", "https://hf-mirror.com")

import uuid
from typing import Any
from sqlalchemy.orm import Session
from sqlalchemy import select
from app.config import get_settings
from app.models.chunk import PaperChunk
from app.services.chunker import SECTION_WEIGHTS

settings = get_settings()

# Lazy-init ChromaDB client
_chroma_client = None
_chroma_collection = None

# Lazy-init local embedding model
_embedding_model = None


def _get_chroma():
    global _chroma_client, _chroma_collection
    if _chroma_collection is None:
        import chromadb
        _chroma_client = chromadb.PersistentClient(path="./chroma_db")
        _chroma_collection = _chroma_client.get_or_create_collection(
            name="paper_chunks",
            metadata={"hnsw:space": "cosine"}
        )
    return _chroma_collection


def _get_embedding_model():
    """Lazy-load local BGE embedding model."""
    global _embedding_model
    if _embedding_model is None:
        from sentence_transformers import SentenceTransformer
        model_name = settings.EMBEDDING_MODEL or "BAAI/bge-large-en-v1.5"
        print(f"Loading embedding model: {model_name} (first time may take 1-2 min)...")
        _embedding_model = SentenceTransformer(model_name)
        print("Embedding model loaded.")
    return _embedding_model


class EmbeddingService:
    """Generate embeddings using local BGE model — no API key needed."""

    def get_embedding(self, text: str) -> list[float]:
        model = _get_embedding_model()
        instruction = "Represent this sentence for searching relevant passages:"
        embedding = model.encode(f"{instruction} {text}", normalize_embeddings=True)
        return embedding.tolist()

    def get_embeddings(self, texts: list[str]) -> list[list[float]]:
        model = _get_embedding_model()
        instruction = "Represent this sentence for searching relevant passages:"
        embeddings = model.encode([f"{instruction} {t}" for t in texts], normalize_embeddings=True)
        return embeddings.tolist()

    def store_chunks(self, db: Session, paper_id: str, chunks: list[dict[str, Any]]):
        collection = _get_chroma()
        ids = []
        embeddings = []
        documents = []
        metadatas = []

        texts = [chunk_dict["content"] for chunk_dict in chunks]
        all_embeddings = self.get_embeddings(texts)

        for i, chunk_dict in enumerate(chunks):
            chunk_id = chunk_dict.get("id", str(uuid.uuid4()))
            ids.append(chunk_id)
            embeddings.append(all_embeddings[i])
            documents.append(chunk_dict["content"])
            metadatas.append({
                "paper_id": paper_id,
                "section_path": chunk_dict.get("section_path", ""),
                "section_type": chunk_dict.get("section_type", "other"),
                "section_title": chunk_dict.get("section_title", ""),
                "page_number": chunk_dict.get("page_number"),
                "paragraph_index": chunk_dict.get("paragraph_index"),
                "section_weight": SECTION_WEIGHTS.get(chunk_dict.get("section_type", "other"), 0.7),
            })

        collection.add(
            ids=ids,
            embeddings=embeddings,
            documents=documents,
            metadatas=metadatas,
        )


class RetrieverService:
    """Retrieve relevant chunks using ChromaDB + BM25 hybrid."""

    def __init__(self, db: Session):
        self.db = db
        self.embedding_service = EmbeddingService()
        self.collection = _get_chroma()

    def search(
        self,
        query: str,
        paper_ids: list[str] | None = None,
        top_k: int = None,
        use_hybrid: bool = True,
    ) -> list[dict[str, Any]]:
        top_k = top_k or settings.TOP_K_RETRIEVAL

        # Dense retrieval via ChromaDB
        query_embedding = self.embedding_service.get_embedding(query)

        where_filter = {"paper_id": {"$in": paper_ids}} if paper_ids else None

        results = self.collection.query(
            query_embeddings=[query_embedding],
            n_results=top_k * 2,
            where=where_filter,
            include=["documents", "metadatas", "distances"],
        )

        dense_results = []
        if results["ids"] and results["ids"][0]:
            for i in range(len(results["ids"][0])):
                metadata = results["metadatas"][0][i] or {}
                distance = results["distances"][0][i]
                similarity = 1.0 - distance  # cosine distance -> similarity

                dense_results.append({
                    "id": results["ids"][0][i],
                    "content": results["documents"][0][i],
                    "paper_id": metadata.get("paper_id"),
                    "section_path": metadata.get("section_path"),
                    "section_type": metadata.get("section_type"),
                    "section_title": metadata.get("section_title"),
                    "page_number": metadata.get("page_number"),
                    "paragraph_index": metadata.get("paragraph_index"),
                    "similarity": similarity,
                })

        if not use_hybrid or not dense_results:
            return self._format_results(dense_results)

        # BM25 scoring for re-ranking
        bm25_scores = self._compute_bm25_scores(query, [r["id"] for r in dense_results])

        combined_results = []
        for result in dense_results:
            chunk_id = result["id"]
            semantic_score = result.get("similarity", 0)
            bm25_score = bm25_scores.get(chunk_id, 0)
            section_weight = SECTION_WEIGHTS.get(result.get("section_type", "other"), 0.7)

            confidence = (
                0.4 * semantic_score +
                0.3 * bm25_score +
                0.2 * section_weight +
                0.1 * (1.0 if result.get("page_number") else 0.5)
            )

            result["confidence"] = round(min(confidence, 1.0), 3)
            result["semantic_score"] = round(semantic_score, 3)
            result["bm25_score"] = round(bm25_score, 3)
            combined_results.append(result)

        combined_results.sort(key=lambda x: x["confidence"], reverse=True)
        return combined_results[:top_k]

    def _compute_bm25_scores(self, query: str, chunk_ids: list[str]) -> dict[str, float]:
        query_tokens = set(query.lower().split())
        scores = {}

        result = self.db.execute(
            select(PaperChunk.id, PaperChunk.content).where(PaperChunk.id.in_(chunk_ids))
        )
        rows = result.fetchall()

        for row in rows:
            chunk_tokens = set(row.content.lower().split())
            overlap = len(query_tokens & chunk_tokens)
            total = len(query_tokens)
            scores[str(row.id)] = overlap / total if total > 0 else 0.0

        if scores:
            max_score = max(scores.values())
            if max_score > 0:
                scores = {k: v / max_score for k, v in scores.items()}

        return scores

    def get_context_with_neighbors(self, chunk_id: str, expand: int = 1) -> list[dict[str, Any]]:
        chunks = []
        result = self.db.execute(select(PaperChunk).where(PaperChunk.id == chunk_id))
        target = result.scalar_one_or_none()
        if not target:
            return chunks

        chunks.append(self._chunk_to_dict(target))

        # Expand backwards
        current = target
        for _ in range(expand):
            if current.prev_chunk_id:
                result = self.db.execute(select(PaperChunk).where(PaperChunk.id == current.prev_chunk_id))
                current = result.scalar_one_or_none()
                if current:
                    chunks.insert(0, self._chunk_to_dict(current))
                else:
                    break
            else:
                break

        # Expand forwards from original
        result = self.db.execute(select(PaperChunk).where(PaperChunk.id == chunk_id))
        current = result.scalar_one_or_none()
        for _ in range(expand):
            if current and current.next_chunk_id:
                result = self.db.execute(select(PaperChunk).where(PaperChunk.id == current.next_chunk_id))
                current = result.scalar_one_or_none()
                if current:
                    chunks.append(self._chunk_to_dict(current))
                else:
                    break
            else:
                break

        return chunks

    def _chunk_to_dict(self, chunk: PaperChunk) -> dict[str, Any]:
        return {
            "id": str(chunk.id),
            "paper_id": str(chunk.paper_id),
            "section_path": chunk.section_path,
            "section_type": chunk.section_type,
            "section_title": chunk.section_title,
            "content": chunk.content,
            "page_number": chunk.page_number,
            "paragraph_index": chunk.paragraph_index,
        }

    def _format_results(self, results: list[dict[str, Any]]) -> list[dict[str, Any]]:
        for r in results:
            r["confidence"] = round(r.get("similarity", 0), 3)
            r["semantic_score"] = round(r.get("similarity", 0), 3)
            r["bm25_score"] = 0.0
        return results
