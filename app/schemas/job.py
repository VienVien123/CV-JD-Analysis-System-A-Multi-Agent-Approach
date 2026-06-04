"""Job schema chuan hoa — union cua 4 nguon crawl (CareerLink, ViecOi,
VietnamWorks, Glints). Moi crawler tra ve RawJob, normalizer dua ve Job.
"""
from __future__ import annotations

import hashlib

from pydantic import BaseModel, Field


class Job(BaseModel):
    """Job da chuan hoa, dung de index vao vector DB va matching."""

    job_id: str = Field(..., description="ID on dinh, hash tu link")
    source: str = ""
    title: str = ""
    company: str = ""
    location: str = ""
    salary: str = ""
    level: str = ""
    experience: str = ""
    skills: str = ""
    link: str = ""

    def to_embedding_text(self) -> str:
        """Gop cac truong co y nghia thanh 1 doan text de tao embedding."""
        parts = [
            self.title,
            f"Cong ty: {self.company}" if self.company else "",
            f"Dia diem: {self.location}" if self.location else "",
            f"Cap bac: {self.level}" if self.level else "",
            f"Kinh nghiem: {self.experience}" if self.experience else "",
            f"Ky nang: {self.skills}" if self.skills else "",
            f"Luong: {self.salary}" if self.salary else "",
        ]
        return "\n".join(p for p in parts if p)

    def to_metadata(self) -> dict:
        """Metadata luu kem trong ChromaDB (chi gia tri scalar)."""
        return {
            "job_id": self.job_id,
            "source": self.source,
            "title": self.title,
            "company": self.company,
            "location": self.location,
            "salary": self.salary,
            "level": self.level,
            "skills": self.skills,
            "link": self.link,
        }


def make_job_id(link: str, title: str = "") -> str:
    """ID on dinh tu link (fallback title) — de upsert idempotent."""
    seed = (link or title or "").strip().lower()
    return "job_" + hashlib.sha1(seed.encode("utf-8")).hexdigest()[:16]


class JobSearchHit(Job):
    """Job kem diem tuong dong tu vector search."""
    score: float = 0.0
