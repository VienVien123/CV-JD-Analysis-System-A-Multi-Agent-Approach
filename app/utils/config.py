"""Cau hinh tap trung — load tu .env, khong hard-code key/path.

Tat ca cac bien OPENROUTER1..N trong .env duoc gom thanh mot key-pool
(`openrouter_keys`) de xoay vong, tranh rate-limit cua OpenRouter.
"""
from __future__ import annotations

import os
from functools import lru_cache
from pathlib import Path
from typing import List

from dotenv import load_dotenv

# Goc du an = .../dataplatform  (file nay nam o app/utils/config.py)
PROJECT_ROOT = Path(__file__).resolve().parents[2]
ENV_FILE = PROJECT_ROOT / ".env"

load_dotenv(ENV_FILE)

# Tat telemetry cua ChromaDB (mac dinh no goi posthog, gay spam log ERROR vo hai).
# Phai set TRUOC khi chromadb duoc import o bat ky dau.
os.environ.setdefault("ANONYMIZED_TELEMETRY", "False")

# Model mac dinh: da verify tra 200 tren OpenRouter free tier (2026-05).
# llama-3.3-70b free hay bi 429 -> de lam fallback, khong lam primary.
DEFAULT_MODEL = "z-ai/glm-4.5-air:free"
DEFAULT_FALLBACKS = (
    "nvidia/nemotron-nano-9b-v2:free,"
    "meta-llama/llama-3.3-70b-instruct:free,"
    "qwen/qwen3-next-80b-a3b-instruct:free"
)


def _resolve_path(raw: str) -> Path:
    """Bien path tuong doi trong .env thanh path tuyet doi theo PROJECT_ROOT."""
    p = Path(raw)
    return p if p.is_absolute() else (PROJECT_ROOT / p).resolve()


def _collect_openrouter_keys() -> List[str]:
    """Gom moi bien moi truong dang OPENROUTER<N> va OPENROUTER_API_KEY."""
    keys: List[str] = []
    single = os.getenv("OPENROUTER_API_KEY", "").strip()
    if single:
        keys.append(single)
    for name, value in os.environ.items():
        if name.startswith("OPENROUTER") and name[len("OPENROUTER"):].isdigit():
            value = value.strip()
            if value:
                keys.append(value)
    # khu trung lap, giu thu tu
    seen, unique = set(), []
    for k in keys:
        if k not in seen:
            seen.add(k)
            unique.append(k)
    return unique


class Settings:
    """Singleton config. Truy cap qua get_settings()."""

    def __init__(self) -> None:
        self.project_root: Path = PROJECT_ROOT

        # --- App ---
        self.app_env: str = os.getenv("APP_ENV", "development")
        self.log_level: str = os.getenv("LOG_LEVEL", "INFO").upper()
        self.max_upload_mb: int = int(os.getenv("MAX_UPLOAD_MB", "10"))

        # --- Auth (1 tai khoan admin, cau hinh qua .env) ---
        self.admin_username: str = os.getenv("ADMIN_USERNAME", "admin")
        self.admin_password: str = os.getenv("ADMIN_PASSWORD", "admin123")
        self.session_secret: str = os.getenv("SESSION_SECRET", "dev-secret-doi-khi-deploy")
        self.session_ttl: int = int(os.getenv("SESSION_TTL", "28800"))  # 8 gio

        # --- OpenRouter / LLM ---
        self.openrouter_keys: List[str] = _collect_openrouter_keys()
        self.openrouter_base_url: str = os.getenv(
            "OPENROUTER_BASE_URL", "https://openrouter.ai/api/v1"
        )
        self.openrouter_timeout: int = int(os.getenv("OPENROUTER_TIMEOUT", "60"))
        self.model_cv_agent: str = os.getenv("MODEL_CV_AGENT", DEFAULT_MODEL)
        self.model_jd_agent: str = os.getenv("MODEL_JD_AGENT", DEFAULT_MODEL)
        self.model_job_agent: str = os.getenv("MODEL_JOB_AGENT", DEFAULT_MODEL)
        self.model_validator: str = os.getenv("MODEL_VALIDATOR", DEFAULT_MODEL)
        self.model_router: str = os.getenv("MODEL_ROUTER", DEFAULT_MODEL)
        # Chuoi model du phong: neu model chinh bi rate-limit (429) tren moi key -> doi model
        _fb = os.getenv("MODEL_FALLBACKS", DEFAULT_FALLBACKS)
        self.model_fallbacks: List[str] = [m.strip() for m in _fb.split(",") if m.strip()]

        # --- Embedding (ONNX MiniLM qua ChromaDB, 384 chieu — khong can torch) ---
        self.embedding_dim: int = 384

        # --- Vector DB / Storage ---
        self.vector_db_path: Path = _resolve_path(os.getenv("VECTOR_DB_PATH", "./storage/vectors"))
        self.vector_collection: str = os.getenv("VECTOR_COLLECTION", "jobs")
        self.log_path: Path = _resolve_path(os.getenv("LOG_PATH", "./storage/logs"))
        self.upload_path: Path = _resolve_path(os.getenv("UPLOAD_PATH", "./storage/uploads"))
        self.jobs_data_path: Path = _resolve_path(os.getenv("JOBS_DATA_PATH", "./storage/jobs"))
        self.sqlite_path: Path = _resolve_path(os.getenv("SQLITE_PATH", "./storage/app.db"))

        # --- Pipeline ---
        self.ocr_lang: str = os.getenv("OCR_LANG", "vie+eng")
        self.retrieval_top_k: int = int(os.getenv("RETRIEVAL_TOP_K", "15"))
        self.match_rank_k: int = int(os.getenv("MATCH_RANK_K", "3"))
        self.orchestrator_max_retry: int = int(os.getenv("ORCHESTRATOR_MAX_RETRY", "2"))

        self._ensure_dirs()

    def _ensure_dirs(self) -> None:
        for d in (self.vector_db_path, self.log_path, self.upload_path, self.jobs_data_path):
            d.mkdir(parents=True, exist_ok=True)

    @property
    def has_llm_keys(self) -> bool:
        return len(self.openrouter_keys) > 0


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    return Settings()
