"""Vector store dua tren ChromaDB (persistent). Luu embedding cua jobs,
truy van Top-K theo cosine similarity.
"""
from __future__ import annotations

from typing import List, Optional

from app.embeddings.embedder import Embedder
from app.schemas.job import Job, JobSearchHit
from app.utils.config import get_settings
from app.utils.errors import VectorSearchError
from app.utils.logging_config import get_logger

logger = get_logger("embedding")


class VectorStore:
    def __init__(self, embedder: Optional[Embedder] = None) -> None:
        self.settings = get_settings()
        self.embedder = embedder or Embedder()
        self._client = None
        self._collection = None

    def _ensure(self) -> None:
        if self._collection is not None:
            return
        import chromadb

        self._client = chromadb.PersistentClient(path=str(self.settings.vector_db_path))
        self._collection = self._client.get_or_create_collection(
            name=self.settings.vector_collection,
            metadata={"hnsw:space": "cosine"},
        )

    def count(self) -> int:
        self._ensure()
        return self._collection.count()

    def index_jobs(self, jobs: List[Job], batch_size: int = 128) -> int:
        """Upsert jobs vao collection. Idempotent theo job_id."""
        self._ensure()
        if not jobs:
            return 0
        total = 0
        for i in range(0, len(jobs), batch_size):
            batch = jobs[i:i + batch_size]
            ids = [j.job_id for j in batch]
            docs = [j.to_embedding_text() for j in batch]
            metas = [j.to_metadata() for j in batch]
            embeddings = self.embedder.embed_texts(docs)
            self._collection.upsert(ids=ids, embeddings=embeddings, documents=docs, metadatas=metas)
            total += len(batch)
        logger.info("jobs indexed", extra={"context": {"count": total, "embedder": self.embedder.kind}})
        return total

    def search(self, query: str, top_k: Optional[int] = None) -> List[JobSearchHit]:
        """Tra ve Top-K job gan nhat voi query (kem score = 1 - cosine_distance).
        RAG thuan: lay ung vien theo ngu nghia. Viec danh gia job nao "chuan" (dung
        dia diem/yeu cau) do LLM o buoc sau (node produce) dam nhiem.
        """
        self._ensure()
        top_k = top_k or self.settings.retrieval_top_k
        if self._collection.count() == 0:
            logger.warning("vector search on empty collection")
            return []
        try:
            q_emb = self.embedder.embed_query(query)
            res = self._collection.query(
                query_embeddings=[q_emb],
                n_results=min(top_k, self._collection.count()),
                include=["metadatas", "distances"],
            )
        except Exception as exc:  # noqa: BLE001
            raise VectorSearchError(f"Loi truy van vector: {exc}")

        hits: List[JobSearchHit] = []
        metadatas = (res.get("metadatas") or [[]])[0]
        distances = (res.get("distances") or [[]])[0]
        for meta, dist in zip(metadatas, distances):
            meta = meta or {}
            hits.append(JobSearchHit(
                job_id=meta.get("job_id", ""), source=meta.get("source", ""),
                title=meta.get("title", ""), company=meta.get("company", ""),
                location=meta.get("location", ""), salary=meta.get("salary", ""),
                level=meta.get("level", ""), skills=meta.get("skills", ""),
                link=meta.get("link", ""), score=round(1.0 - float(dist), 4),
            ))
        return hits

    def reset(self) -> None:
        """Xoa toan bo collection (dung cho test / reindex)."""
        self._ensure()
        self._client.delete_collection(self.settings.vector_collection)
        self._collection = None
        self._ensure()
