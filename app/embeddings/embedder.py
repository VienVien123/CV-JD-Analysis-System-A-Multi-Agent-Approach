"""Embedder — tao vector embedding cho retrieval/semantic search.

Dung ChromaDB DefaultEmbeddingFunction (ONNX all-MiniLM-L6-v2, 384 chieu):
nhe, khong can torch, chay ngay khong tai model nang. Embedding CHI dung cho
retrieval/Top-K (spec muc 3 & 9), khong thay reasoning cua LLM.
"""
from __future__ import annotations

from typing import List

from app.utils.logging_config import get_logger

logger = get_logger("embedding")


class Embedder:
    """Mot embedder duy nhat (ONNX MiniLM qua ChromaDB). Load lazy 1 lan."""

    def __init__(self) -> None:
        self._backend = None

    def _load(self) -> None:
        if self._backend is not None:
            return
        from chromadb.utils import embedding_functions

        self._backend = embedding_functions.DefaultEmbeddingFunction()
        logger.info("embedder loaded", extra={"context": {"kind": self.kind}})

    @property
    def kind(self) -> str:
        return "onnx_minilm"

    def embed_texts(self, texts: List[str]) -> List[List[float]]:
        self._load()
        if not texts:
            return []
        # ChromaDB EF: callable(list[str]) -> list[np.ndarray]; ep ve float Python
        return [[float(x) for x in v] for v in self._backend(texts)]

    def embed_query(self, text: str) -> List[float]:
        return self.embed_texts([text])[0]
