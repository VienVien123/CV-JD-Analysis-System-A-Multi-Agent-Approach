"""Test LangGraph orchestrator voi FakeLLM (tat dinh, khong network).

1 FakeLLM phuc vu ca produce + validate theo thu tu: [produce, validate, ...].
Bao gom CASE 5 (JD thieu du lieu -> validator warning) va retry/best-effort.
"""
from __future__ import annotations

from app.agents.orchestrator import Orchestrator
from app.schemas.job import JobSearchHit
from app.tests.fakes import FakeJobService, FakeLLM
from app.utils.errors import LLMError


def _cv(score=75):
    return {"ats_score": score, "summary": "s", "seniority": "Mid", "key_skills": ["Python"],
            "strengths": ["a"], "weaknesses": [], "missing_skills": [], "recommendations": [],
            "suitable_roles": []}


def _jd(empty=False):
    if empty:
        return {"title": "", "required_skills": [], "responsibilities": []}
    return {"title": "MLE", "seniority": "Senior", "required_skills": ["Python"],
            "technologies": ["PyTorch"], "responsibilities": ["build"], "difficulty": "Medium"}


def _val(valid=True, issues=None):
    return {"valid": valid, "confidence": 0.9 if valid else 0.3, "issues": issues or [],
            "missing_fields": [], "hallucination_risk": "low", "notes": ""}


def _orch(responses, job_service=None):
    return Orchestrator(llm=FakeLLM(responses), job_service=job_service or FakeJobService())


# ---- produce + validate ----
def test_cv_analysis_ok_first_try():
    env = _orch([_cv(80), _val(True)]).analyze_cv("cv python")
    assert env["status"] == "ok"
    assert env["attempts"] == 1
    assert env["result"]["ats_score"] == 80


def test_jd_analysis_ok():
    env = _orch([_jd(), _val(True)]).analyze_jd("jd")
    assert env["status"] == "ok"
    assert env["result"]["difficulty"] == "Medium"


def test_compare_cv_jd_ok():
    cmp = {"match_score": 70, "verdict": "phu hop", "matched_skills": ["Python"],
           "missing_skills": ["AWS"], "gaps": [], "recommendations": [], "summary": "ok"}
    env = _orch([cmp, _val(True)]).compare_cv_jd("cv", "jd")
    assert env["status"] == "ok"
    assert env["result"]["match_score"] == 70


# ---- retry / best-effort ----
def test_retry_then_ok():
    env = _orch([_cv(70), _val(False, ["issue"]), _cv(75), _val(True)]).analyze_cv("cv")
    assert env["status"] == "ok"
    assert env["attempts"] == 2


def test_best_effort_after_max_retry():
    env = _orch([_cv(), _val(False, ["i1"]), _cv(), _val(False, ["i2"]),
                 _cv(), _val(False, ["i3"])]).analyze_cv("cv")
    assert env["status"] == "best_effort"
    assert env["attempts"] == 3
    assert len(env["limitations"]) >= 3


def test_schema_invalid_then_retry_ok():
    # ats_score=150 vi pham schema -> produce fail -> retry
    env = _orch([{"ats_score": 150}, _cv(80), _val(True)]).analyze_cv("cv")
    assert env["status"] == "ok"
    assert env["attempts"] == 2


def test_validator_down_does_not_crash():
    env = _orch([_cv(), LLMError("down")]).analyze_cv("cv")
    assert env["status"] == "ok_unvalidated"
    assert any("validator_down" in x for x in env["limitations"])


# ---- CASE 5: JD thieu du lieu -> validator warning ----
def test_case5_jd_missing_data_validator_warning():
    env = _orch([_jd(empty=True), _val(True, ["JD thieu required_skills va responsibilities"])]).analyze_jd("Tuyen NV")
    assert env["validation"]["issues"]
    assert env["status"] in ("ok", "best_effort")


# ---- job matching (retrieval + reasoning) ----
def test_job_matching_with_candidates():
    hit = JobSearchHit(job_id="j1", title="AI Engineer", company="X", skills="Python", link="l", score=0.5)
    match_out = {"summary": "ok", "career_fit": "AI", "matches": [
        {"job_id": "j1", "title": "AI Engineer", "company": "X", "compatibility_score": 88,
         "reasons": ["match python"], "missing_skills": [], "link": "l"}]}
    env = _orch([match_out, _val(True)], job_service=FakeJobService([hit])).match_cv_to_jobs("cv python")
    assert env["status"] == "ok"
    assert env["result"]["matches"][0]["compatibility_score"] == 88
    assert len(env["retrieved"]) == 1


def test_job_matching_no_candidates():
    env = _orch([], job_service=FakeJobService([])).match_cv_to_jobs("cv")
    assert env["status"] == "no_candidates"
    assert env["result"]["matches"] == []
