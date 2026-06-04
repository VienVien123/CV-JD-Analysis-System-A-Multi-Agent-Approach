"""Fixtures dung chung cho test."""
from __future__ import annotations

import os
from pathlib import Path

import pytest

FIXTURES = Path(__file__).parent / "fixtures"


def run_llm_tests() -> bool:
    return os.getenv("RUN_LLM_TESTS") == "1"


@pytest.fixture
def fixtures_dir() -> Path:
    return FIXTURES


@pytest.fixture
def cv_pdf_bytes() -> bytes:
    return (FIXTURES / "cv_normal.pdf").read_bytes()


@pytest.fixture
def cv_docx_bytes() -> bytes:
    return (FIXTURES / "cv.docx").read_bytes()


@pytest.fixture
def scanned_pdf_bytes() -> bytes:
    return (FIXTURES / "cv_scanned.pdf").read_bytes()


@pytest.fixture
def sample_cv_text() -> str:
    return (
        "Nguyen Van A. Email: a@gmail.com. Phone: 0901234567. "
        "AI Engineer 3 nam kinh nghiem. Skills: Python, PyTorch, LLM, RAG, Docker, ChromaDB. "
        "Experience: ML Engineer tai ACME. Education: DH Bach Khoa Computer Science."
    )


@pytest.fixture
def sample_jd_text() -> str:
    return (
        "Tuyen Machine Learning Engineer. Yeu cau Python, PyTorch, kinh nghiem LLM, "
        "Docker, MLOps. Trach nhiem xay dung pipeline ML va deploy production."
    )
