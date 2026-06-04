"""CrawlerService — dieu phoi crawl da nguon, khu trung lap, luu xuong storage/jobs.

Ket qua crawl la nguon du lieu jobs de index vao vector DB (Module embeddings).
"""
from __future__ import annotations

import json
import time
from typing import Callable, Dict, List

from app.crawlers import vietnamworks
from app.schemas.job import Job
from app.utils.config import get_settings
from app.utils.logging_config import get_logger

logger = get_logger("crawler")

# Registry: ten nguon -> ham crawl(keyword, pages) -> List[Job]
SOURCES: Dict[str, Callable[..., List[Job]]] = {
    "vietnamworks": vietnamworks.crawl,
}


class CrawlerService:
    def __init__(self) -> None:
        self.settings = get_settings()

    def crawl(
        self,
        keyword: str = "thuc tap sinh",
        sources: List[str] | None = None,
        pages: int = 1,
        delay: float = 1.0,
    ) -> List[Job]:
        """Crawl cac nguon duoc chon, gop va khu trung lap theo job_id."""
        selected = sources or list(SOURCES.keys())
        merged: Dict[str, Job] = {}

        for name in selected:
            fn = SOURCES.get(name)
            if not fn:
                logger.warning("unknown crawler source", extra={"context": {"source": name}})
                continue
            try:
                jobs = fn(keyword=keyword, pages=pages)
                for job in jobs:
                    merged[job.job_id] = job
                logger.info("source crawled", extra={"context": {"source": name, "count": len(jobs)}})
            except Exception as exc:  # noqa: BLE001 — 1 nguon loi khong duoc lam hong ca pipeline
                logger.error("source crawl error", extra={"context": {"source": name, "error": str(exc)}})
            if delay:
                time.sleep(delay)

        result = list(merged.values())
        logger.info("crawl done", extra={"context": {"total_unique": len(result), "sources": selected}})
        return result

    def save(self, jobs: List[Job], filename: str = "jobs.json") -> str:
        """Luu danh sach job ra JSON (UTF-8) trong storage/jobs. Tra ve path."""
        path = self.settings.jobs_data_path / filename
        with open(path, "w", encoding="utf-8") as f:
            json.dump([j.model_dump() for j in jobs], f, ensure_ascii=False, indent=2)
        logger.info("jobs saved", extra={"context": {"path": str(path), "count": len(jobs)}})
        return str(path)

    def load(self, filename: str = "jobs.json") -> List[Job]:
        """Doc lai jobs da luu. Tra ve [] neu chua co."""
        path = self.settings.jobs_data_path / filename
        if not path.exists():
            return []
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)
        return [Job(**item) for item in data]
