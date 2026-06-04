"""JobService — lop dieu phoi giua crawler, vector store cho domain "jobs".

Trach nhiem:
  - refresh(): crawl jobs moi -> luu -> index vao vector DB
  - ensure_index(): neu collection rong, nap tu file jobs da luu (hoac crawl)
  - search(query): Top-K semantic retrieval
"""
from __future__ import annotations

from typing import List, Optional

from app.crawlers.service import CrawlerService
from app.embeddings.vector_store import VectorStore
from app.schemas.job import JobSearchHit
from app.utils.logging_config import get_logger

logger = get_logger("embedding")


class JobService:
    def __init__(self, vector_store: Optional[VectorStore] = None,
                 crawler: Optional[CrawlerService] = None) -> None:
        self.store = vector_store or VectorStore()
        self.crawler = crawler or CrawlerService()

    def refresh(self, keyword: str = "thuc tap sinh", sources: Optional[List[str]] = None,
                pages: int = 1) -> int:
        """Crawl -> save -> index. Tra ve so job da index."""
        jobs = self.crawler.crawl(keyword=keyword, sources=sources, pages=pages)
        if jobs:
            self.crawler.save(jobs, "jobs.json")
            self.store.index_jobs(jobs)
        return len(jobs)

    def ensure_index(self, fallback_keyword: str = "developer") -> int:
        """Bao dam vector DB co du lieu. Uu tien nap tu jobs.json da luu."""
        if self.store.count() > 0:
            return self.store.count()
        jobs = self.crawler.load("jobs.json")
        if not jobs:
            logger.info("no saved jobs, crawling fresh", extra={"context": {"keyword": fallback_keyword}})
            jobs = self.crawler.crawl(keyword=fallback_keyword, sources=["vietnamworks"], pages=1)
            if jobs:
                self.crawler.save(jobs, "jobs.json")
        if jobs:
            self.store.index_jobs(jobs)
        return self.store.count()

    def index_existing(self, filename: str = "jobs.json") -> int:
        jobs = self.crawler.load(filename)
        return self.store.index_jobs(jobs)

    def search(self, query: str, top_k: Optional[int] = None) -> List[JobSearchHit]:
        return self.store.search(query, top_k=top_k)
