"""Test embeddings + vector search (CASE 4: semantic matching AI->AI jobs).

Dung embedder fallback (ONNX) — offline sau khi model da tai. Danh dau slow.
"""
from __future__ import annotations

import pytest

from app.embeddings.vector_store import VectorStore
from app.schemas.job import Job, make_job_id

pytestmark = pytest.mark.slow


def _job(title, skills, src="test"):
    link = f"https://x/{title}".replace(" ", "-")
    return Job(job_id=make_job_id(link, title), source=src, title=title, skills=skills, link=link)


@pytest.fixture(scope="module")
def store_with_jobs():
    store = VectorStore()
    store.reset()
    jobs = [
        _job("AI Engineer", "Python, Machine Learning, PyTorch, LLM, RAG"),
        _job("Data Scientist", "Python, Statistics, Pandas, Machine Learning"),
        _job("Ke Toan Tong Hop", "Accounting, Excel, Tax, Financial Statements"),
        _job("Nhan Vien Ban Hang", "Sales, Communication, CRM, Negotiation"),
        _job("Backend Developer", "Java, Spring Boot, MySQL, Microservices"),
    ]
    store.index_jobs(jobs)
    return store


def test_index_count(store_with_jobs):
    assert store_with_jobs.count() == 5


def test_case4_semantic_matching_ai(store_with_jobs):
    """CASE 4: query AI/ML -> job AI/Data dung dau bang (khong trung tu khoa cung)."""
    hits = store_with_jobs.search("artificial intelligence deep learning neural network", top_k=3)
    assert len(hits) >= 1
    top_titles = [h.title for h in hits[:2]]
    assert any(t in ("AI Engineer", "Data Scientist") for t in top_titles)
    # job ke toan KHONG duoc dung dau
    assert hits[0].title not in ("Ke Toan Tong Hop", "Nhan Vien Ban Hang")


def test_search_accounting(store_with_jobs):
    hits = store_with_jobs.search("accounting tax financial report", top_k=3)
    assert hits[0].title == "Ke Toan Tong Hop"


def test_search_empty_collection_returns_empty():
    store = VectorStore()
    store.reset()
    assert store.search("anything") == []
