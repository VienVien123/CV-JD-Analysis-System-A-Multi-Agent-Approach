"""SQLite — luu lich su phan tich (CV/JD/match) de admin xem lai.

Tach bach voi ChromaDB: ChromaDB lo jobs + vector search (core);
SQLite chi lo du lieu quan he (lich su phan tich cua nguoi dung).

Dung sqlite3 chuan thu vien — KHONG ORM. Moi thao tac mo/dong connection ngan
(du an 1 admin, tai thap nen don gian & an toan).
"""
from __future__ import annotations

import json
import sqlite3
from datetime import datetime
from typing import Any, Dict, List, Optional

from app.utils.config import get_settings
from app.utils.logging_config import get_logger

logger = get_logger("db")

# Nhan hien thi cho tung loai tac vu (dung khi list lich su)
KIND_LABELS = {
    "cv": "Phan tich CV",
    "jd": "Phan tich JD",
    "cv_jd_match": "So khop CV-JD",
    "job_matching": "Tim viec hop CV",
}

_MAX_INPUT = 20000  # cat input_text de DB khong phinh


def _connect() -> sqlite3.Connection:
    conn = sqlite3.connect(str(get_settings().sqlite_path))
    conn.row_factory = sqlite3.Row
    return conn


def init_db() -> None:
    """Tao bang neu chua co. Goi 1 lan luc app startup."""
    with _connect() as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS analyses (
                id          INTEGER PRIMARY KEY AUTOINCREMENT,
                kind        TEXT NOT NULL,
                created_at  TEXT NOT NULL,
                title       TEXT NOT NULL DEFAULT '',
                input_text  TEXT NOT NULL DEFAULT '',
                status      TEXT NOT NULL DEFAULT '',
                result_json TEXT NOT NULL DEFAULT '{}'
            )
            """
        )
        conn.execute("CREATE INDEX IF NOT EXISTS idx_analyses_kind ON analyses(kind)")
    logger.info("sqlite ready", extra={"context": {"path": str(get_settings().sqlite_path)}})


def _make_title(kind: str, envelope: Dict[str, Any]) -> str:
    """Nhan ngan gon de hien o danh sach lich su."""
    result = envelope.get("result") or {}
    if kind == "cv":
        return f"CV - {result.get('seniority') or '?'}, ATS {result.get('ats_score', 0)}"
    if kind == "jd":
        return f"JD - {result.get('title') or '?'} ({result.get('difficulty') or '?'})"
    if kind == "cv_jd_match":
        return f"So khop - {result.get('match_score', 0)}%"
    if kind == "job_matching":
        return f"Tim viec - {len(result.get('matches') or [])} ket qua"
    return KIND_LABELS.get(kind, kind)


def save_history(kind: str, input_text: str, envelope: Dict[str, Any]) -> int:
    """Luu 1 ket qua phan tich. Tra ve id. Loi DB -> log & bo qua (khong lam hong API)."""
    try:
        payload = {"result": envelope.get("result"), "validation": envelope.get("validation")}
        with _connect() as conn:
            cur = conn.execute(
                "INSERT INTO analyses (kind, created_at, title, input_text, status, result_json) "
                "VALUES (?, ?, ?, ?, ?, ?)",
                (
                    kind,
                    datetime.now().isoformat(timespec="seconds"),
                    _make_title(kind, envelope),
                    (input_text or "")[:_MAX_INPUT],
                    envelope.get("status", ""),
                    json.dumps(payload, ensure_ascii=False),
                ),
            )
            return int(cur.lastrowid or 0)
    except Exception as exc:  # noqa: BLE001 — lich su loi khong duoc lam fail nghiep vu
        logger.warning("save_history failed", extra={"context": {"kind": kind, "error": str(exc)}})
        return 0


def list_analyses(kind: Optional[str] = None, limit: int = 50) -> List[Dict[str, Any]]:
    """Danh sach lich su (moi nhat truoc), khong kem result_json cho nhe."""
    limit = max(1, min(limit, 200))
    with _connect() as conn:
        if kind:
            rows = conn.execute(
                "SELECT id, kind, created_at, title, status FROM analyses "
                "WHERE kind = ? ORDER BY id DESC LIMIT ?",
                (kind, limit),
            ).fetchall()
        else:
            rows = conn.execute(
                "SELECT id, kind, created_at, title, status FROM analyses "
                "ORDER BY id DESC LIMIT ?",
                (limit,),
            ).fetchall()
    return [{**dict(r), "kind_label": KIND_LABELS.get(r["kind"], r["kind"])} for r in rows]


def get_analysis(analysis_id: int) -> Optional[Dict[str, Any]]:
    """Chi tiet 1 ban ghi (kem result_json da parse)."""
    with _connect() as conn:
        row = conn.execute("SELECT * FROM analyses WHERE id = ?", (analysis_id,)).fetchone()
    if not row:
        return None
    item = dict(row)
    item["kind_label"] = KIND_LABELS.get(item["kind"], item["kind"])
    try:
        item["result_json"] = json.loads(item["result_json"])
    except (json.JSONDecodeError, TypeError):
        item["result_json"] = {}
    return item
