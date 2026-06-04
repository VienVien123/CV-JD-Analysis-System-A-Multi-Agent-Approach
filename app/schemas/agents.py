"""Schema output cho cac agent. Dat default rong de output thieu field van
validate duoc (ValidatorAgent + orchestrator chiu trach nhiem chat luong).
"""
from __future__ import annotations

from typing import Any, List, Optional

from pydantic import BaseModel, Field, model_validator


class _Tolerant(BaseModel):
    """Base chiu loi: bo field co gia tri null (nhieu LLM nhu Gemini tra null thay vi
    bo trong) -> pydantic dung default. Tranh ValidationError lam fail produce/route.
    """
    @model_validator(mode="before")
    @classmethod
    def _drop_none(cls, data: Any) -> Any:
        if isinstance(data, dict):
            return {k: v for k, v in data.items() if v is not None}
        return data


class CVAnalysis(_Tolerant):
    ats_score: int = Field(0, ge=0, le=100)
    summary: str = ""
    seniority: str = ""
    years_experience: Optional[float] = None
    key_skills: List[str] = []
    strengths: List[str] = []
    weaknesses: List[str] = []
    missing_skills: List[str] = []
    recommendations: List[str] = []
    suitable_roles: List[str] = []


class JDAnalysis(_Tolerant):
    title: str = ""
    seniority: str = ""
    required_skills: List[str] = []
    technologies: List[str] = []
    responsibilities: List[str] = []
    ats_keywords: List[str] = []
    hidden_requirements: List[str] = []
    difficulty: str = ""
    difficulty_reason: str = ""


class CVJDMatch(_Tolerant):
    match_score: int = Field(0, ge=0, le=100)
    verdict: str = ""
    matched_skills: List[str] = []
    missing_skills: List[str] = []
    gaps: List[str] = []
    recommendations: List[str] = []
    summary: str = ""


class JobMatchItem(_Tolerant):
    job_id: str = ""
    title: str = ""
    company: str = ""
    compatibility_score: int = Field(0, ge=0, le=100)
    reasons: List[str] = []
    missing_skills: List[str] = []
    link: str = ""


class JobMatchResult(_Tolerant):
    summary: str = ""
    career_fit: str = ""
    matches: List[JobMatchItem] = []


class ValidationResult(_Tolerant):
    valid: bool = True
    confidence: float = Field(0.0, ge=0.0, le=1.0)
    issues: List[str] = []
    missing_fields: List[str] = []
    hallucination_risk: str = ""   # low | medium | high
    notes: str = ""


class RouteDecision(_Tolerant):
    """Ket qua phan loai y dinh tu tin nhan chat (router node)."""
    task: str = "chitchat"   # cv_analysis | jd_analysis | job_matching | cv_jd_match | chitchat
    reason: str = ""
    reply: str = ""          # chi dung khi task == chitchat
    location: str = ""       # dia diem loc viec (vd "Ho Chi Minh"), rong neu khong nhac
