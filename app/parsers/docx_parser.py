"""Parse text tu DOCX bang python-docx (gom ca bang/table)."""
from __future__ import annotations

import io

from app.utils.errors import ParseError
from app.utils.logging_config import get_logger

logger = get_logger("parser")


def extract_text(data: bytes) -> str:
    try:
        import docx  # python-docx
    except Exception as exc:  # noqa: BLE001
        raise ParseError(f"Thieu thu vien python-docx: {exc}", reason="dependency_missing")

    try:
        document = docx.Document(io.BytesIO(data))
    except Exception as exc:  # noqa: BLE001
        raise ParseError(f"Khong the mo file DOCX: {exc}", reason="docx_open_failed")

    parts = [p.text for p in document.paragraphs if p.text and p.text.strip()]
    # lay them text trong cac bang
    for table in document.tables:
        for row in table.rows:
            cells = [c.text.strip() for c in row.cells if c.text and c.text.strip()]
            if cells:
                parts.append(" | ".join(cells))
    return "\n".join(parts).strip()
