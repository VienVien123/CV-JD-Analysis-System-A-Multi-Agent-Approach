"""Crawler VietnamWorks — goi truc tiep search API (JSON), on dinh nhat."""
from __future__ import annotations

from typing import List

from app.crawlers.base import clean_text, http_post_json, logger
from app.schemas.job import Job, make_job_id

API_URL = "https://ms.vietnamworks.com/job-search/v1.0/search"
SOURCE = "VietnamWorks"

_HEADERS = {
    "Accept-Language": "vi",
    "X-Source": "Page-Container",
    "Origin": "https://www.vietnamworks.com",
    "Referer": "https://www.vietnamworks.com/",
}


def _parse(data: dict) -> List[Job]:
    jobs = []
    for item in data.get("data", []):
        locations = item.get("workingLocations") or []
        location_text = clean_text(", ".join(
            loc.get("cityName") or loc.get("address") or ""
            for loc in locations if isinstance(loc, dict)
        ))
        skills = item.get("skills") or []
        skill_text = ", ".join(
            skill.get("skillName") if isinstance(skill, dict) else str(skill) for skill in skills
        )
        link = item.get("jobUrl", "")
        jobs.append(Job(
            job_id=make_job_id(link, item.get("jobTitle", "")),
            source=SOURCE,
            title=item.get("jobTitle", ""),
            company=item.get("companyName", ""),
            location=location_text,
            salary=item.get("prettySalary") or str(item.get("salary", "")),
            level=item.get("jobLevelVI") or item.get("jobLevel", ""),
            skills=skill_text,
            link=link,
        ))
    return jobs


def crawl(keyword: str = "thuc tap sinh", pages: int = 1, hits_per_page: int = 50) -> List[Job]:
    results, seen = [], set()
    for page in range(pages):
        logger.info("crawl vietnamworks", extra={"context": {"page": page + 1}})
        body = {"query": keyword, "page": page, "hitsPerPage": hits_per_page, "indexName": "vnw_job_v2"}
        try:
            data = http_post_json(API_URL, body, headers=_HEADERS)
        except Exception as exc:  # noqa: BLE001
            logger.warning("vietnamworks page failed", extra={"context": {"page": page + 1, "error": str(exc)}})
            continue
        for job in _parse(data):
            if job.link and job.link not in seen:
                seen.add(job.link)
                results.append(job)
    return results
