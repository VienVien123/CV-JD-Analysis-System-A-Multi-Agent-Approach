"""Router — phan loai y dinh tu tin nhan chat cua nguoi dung.

Mot node = mot LLM call (cung triet ly voi graph.py): doc tin nhan + co/khong
file dinh kem -> chon 1 trong 5 tac vu. Neu chitchat thi kem cau tra loi ngan.
"""
from __future__ import annotations

import re

from pydantic import ValidationError

from app.schemas.agents import RouteDecision
from app.utils.config import get_settings
from app.utils.logging_config import get_logger

logger = get_logger("agent")

VALID_TASKS = {"cv_analysis", "jd_analysis", "job_matching", "cv_jd_match", "chitchat"}

# tu ngu cho thay user dang noi ve CV cua ho (de bao thieu CV neu chua dinh kem)
_CV_MENTION = re.compile(r"\bcv\b|hồ sơ|ho so|resume|cv của tôi|cv cua toi", re.IGNORECASE)


def _needs_cv(task: str, message: str) -> bool:
    """True neu tac vu BAT BUOC co CV ma user dang am chi CV (can dinh kem)."""
    if task in ("cv_analysis", "cv_jd_match"):
        return True
    if task == "job_matching":
        # "tim viec data engineer" -> khong can; "tim viec hop CV cua toi" -> can
        return bool(_CV_MENTION.search(message or ""))
    return False

ROUTER_SYS = """Ban la bo dinh tuyen cua tro ly nghe nghiep. Doc tin nhan nguoi dung
(va biet ho co dinh kem file CV/JD hay khong) roi phan loai thanh DUNG 1 tac vu:

- "cv_analysis": muon phan tich/danh gia CV cua ho (vd "phan tich CV nay", "CV cua toi the nao").
- "jd_analysis": muon phan tich mot Job Description/tin tuyen dung (vd "JD nay yeu cau gi", "phan tich tin nay").
- "job_matching": muon TIM viec lam phu hop (vd "tim viec cho toi", "co job nao hop CV nay khong").
- "cv_jd_match": muon SO KHOP CV cua ho voi mot JD cu the (can ca hai).
- "chitchat": chao hoi, hoi nang luc he thong, hoac khong ro -> tra loi ngan + goi y cac viec lam duoc.

Neu nguoi dung co nhac DIA DIEM lam viec (vd "hcm", "sai gon", "tp hcm", "ha noi", "hn", "da nang"...),
dien truong "location" = ten thanh pho CHUAN khong dau khop du lieu: "Ho Chi Minh" | "Ha Noi" | "Da Nang" |
"Hai Phong" | "Can Tho" ... Neu khong nhac dia diem -> location = "".

Tra ve DUY NHAT JSON:
{"task":"cv_analysis|jd_analysis|job_matching|cv_jd_match|chitchat","reason":"ngan gon","reply":"chi dien khi chitchat, tieng Viet, <=3 cau","location":"ten thanh pho hoac rong"}

Quy tac: co file dinh kem + khong noi ro -> uu tien cv_analysis. Noi "tim viec"/"viec lam" -> job_matching.
Chi tra JSON, khong giai thich them."""


def route_intent(message: str, has_file: bool, llm) -> RouteDecision:
    """Phan loai y dinh. Loi LLM -> fallback chitchat (an toan, khong crash)."""
    user = f"Tin nhan: {message or '(trong)'}\nCo file dinh kem: {'co' if has_file else 'khong'}"
    try:
        raw = llm.chat_json(
            [{"role": "system", "content": ROUTER_SYS}, {"role": "user", "content": user}],
            model=get_settings().model_router, temperature=0.0, max_tokens=400)
        decision = RouteDecision.model_validate(raw)
        if decision.task not in VALID_TASKS:
            decision.task = "chitchat"
        return decision
    except (Exception, ValidationError) as exc:  # noqa: BLE001
        logger.warning("router fallback to chitchat", extra={"context": {"error": str(exc)}})
        return RouteDecision(task="chitchat", reason="router_error",
                             reply="Mình có thể giúp phân tích CV, phân tích JD, tìm việc phù hợp, hoặc so khớp CV với JD. Bạn muốn làm gì?")
