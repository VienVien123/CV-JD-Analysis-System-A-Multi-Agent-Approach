"""Core multi-agent = LangGraph StateGraph.

Moi "agent" la mot node goi LLM (qua llm.chat_json) — khong co class agent rieng.
Flow (spec muc 2):

    START -> prepare -> produce -> validate -> (validator dat?)
                          ^                          | chua dat & con luot
                          |__________________________| retry (<= max_retry)
                                                     | dat / het luot
                                                     v
                                                 finalize -> END

llm & job_service duoc truyen qua config["configurable"] -> de test inject FakeLLM.
"""
from __future__ import annotations

import json
import operator
from typing import Annotated, Any, Dict, List, Optional, Tuple, TypedDict

from langgraph.graph import END, START, StateGraph
from pydantic import ValidationError

from app.schemas.agents import CVAnalysis, CVJDMatch, JDAnalysis, JobMatchResult, ValidationResult
from app.schemas.job import JobSearchHit
from app.utils.config import get_settings
from app.utils.errors import AppError, Stage
from app.utils.logging_config import get_logger

logger = get_logger("agent")


# ===================== Prompts (tieng Viet, tra JSON) =====================
CV_SYS = """Ban la chuyen gia ATS/tuyen dung. Phan tich CV, KHONG bia thong tin.
Tra ve DUY NHAT JSON: {"ats_score":0-100,"summary":"","seniority":"Intern|Junior|Mid|Senior|Lead",
"years_experience":so hoac null,"key_skills":[],"strengths":[],"weaknesses":[],
"missing_skills":[],"recommendations":[],"suitable_roles":[]}"""

JD_SYS = """Ban la chuyen gia phan tich Job Description. Trich xuat + suy luan yeu cau an.
Tra ve DUY NHAT JSON: {"title":"","seniority":"","required_skills":[],"technologies":[],
"responsibilities":[],"ats_keywords":[],"hidden_requirements":[],"difficulty":"Easy|Medium|Hard",
"difficulty_reason":""}"""

COMPARE_SYS = """Ban la chuyen gia ATS so khop CV voi JD. KHONG bia ky nang khong co trong CV.
Tra ve DUY NHAT JSON: {"match_score":0-100,"verdict":"","matched_skills":[],"missing_skills":[],
"gaps":[],"recommendations":[],"summary":""}"""

MATCH_SYS = """Ban la co van huong nghiep. Truoc danh sach viec lay tu semantic search (RAG), hay
REVIEW va danh gia: job nao THUC SU phu hop voi yeu cau nguoi dung va voi CV. CHI dung job_id co
trong danh sach, sap xep theo compatibility_score giam dan.
QUAN TRONG ve dia diem: moi job co truong "location". Neu nguoi dung yeu cau dia diem cu the (vd
"Ho Chi Minh"), CHI dua vao matches nhung job co location KHOP dia diem do (job ghi nhieu noi nhu
"Ho Chi Minh, Ha Noi" van tinh la khop neu chua dia diem yeu cau). TUYET DOI khong dua job sai dia
diem vao matches. Neu khong co job nao dung dia diem, tra matches = [] va noi ro trong summary.
Tra ve DUY NHAT JSON: {"summary":"","career_fit":"","matches":[{"job_id":"","title":"","company":"",
"compatibility_score":0-100,"reasons":[],"missing_skills":[],"link":""}]}"""

VALIDATOR_SYS = """Ban la Validator kiem dinh output cua agent khac. Kiem tra hallucination (bia thong
tin ngoai ngu canh), mau thuan, thieu field quan trong, do tin cay.
Tra ve DUY NHAT JSON: {"valid":true|false,"confidence":0.0-1.0,"issues":[],"missing_fields":[],
"hallucination_risk":"low|medium|high","notes":""}
Dat valid=false neu co hallucination ro/mau thuan nghiem trong/thieu field cot loi."""

COMPOSE_SYS = """Ban la tro ly nghe nghiep. Dua tren ket qua phan tich (JSON) ben duoi, hay viet MOT
doan tra loi NGAN GON, tu nhien, than thien bang tieng Viet cho nguoi dung (2-4 cau, khong markdown,
khong liet ke lai toan bo). Nhan manh diem quan trong nhat (vd diem ATS, ky nang manh/thieu, muc do
phu hop). Chi viet doan van, khong lap lai JSON."""


def _cut(t: str, n: int = 8000) -> str:
    t = t or ""
    return t if len(t) <= n else t[:n] + "\n...[cut]"


# ===================== State =====================
class S(TypedDict, total=False):
    task: str                       # cv_analysis | jd_analysis | cv_jd_match | job_matching | chitchat
    # dau vao che do chat (node parse + route se xu ly)
    message: str                    # tin nhan goc tu nguoi dung
    file_bytes: Optional[bytes]     # raw file dinh kem (CV) — node parse se doc
    file_name: str
    jd_bytes: Optional[bytes]       # raw file JD (cho so khop)
    jd_name: str
    file_text: str                  # noi dung file dinh kem (CV) da parse
    reply: str                      # cau tra loi khi chitchat
    answer: str                     # cau tra loi tu nhien (node compose viet tu result)
    location: str                   # dia diem loc viec (router trich tu cau)
    cv_text: str
    jd_text: str
    query: Optional[str]
    top_k: Optional[int]
    max_retry: int

    candidates: List[dict]
    retrieved: List[dict]
    context: str                    # ngu canh cho validator
    no_candidates: bool

    attempts: int
    raw: Optional[dict]             # JSON tho tu LLM vong nay
    output: Optional[dict]          # output da validate schema vong nay
    last_output: Optional[dict]     # output thanh cong gan nhat
    validation: Optional[dict]
    validator_down: bool
    limitations: Annotated[List[str], operator.add]

    status: str
    result: Optional[dict]


def _llm(config):
    return config["configurable"]["llm"]


def _job_service(config):
    return config["configurable"]["job_service"]


# ===================== Produce: 1 ham/agent, dispatch theo task =====================
def _produce_by_task(task: str, state: S, llm) -> Tuple[dict, dict]:
    """Goi LLM + validate schema. Tra (output_dict, raw_dict). Raise AppError neu loi."""
    s = get_settings()
    if task == "cv_analysis":
        raw = llm.chat_json([{"role": "system", "content": CV_SYS},
                             {"role": "user", "content": "CV:\n" + _cut(state["cv_text"])}],
                            model=s.model_cv_agent)
        return _to_model(CVAnalysis, raw, task), raw
    if task == "jd_analysis":
        raw = llm.chat_json([{"role": "system", "content": JD_SYS},
                             {"role": "user", "content": "JD:\n" + _cut(state["jd_text"])}],
                            model=s.model_jd_agent)
        return _to_model(JDAnalysis, raw, task), raw
    if task == "cv_jd_match":
        raw = llm.chat_json([{"role": "system", "content": COMPARE_SYS},
                             {"role": "user", "content": f"CV:\n{_cut(state['cv_text'],6000)}\n\nJD:\n{_cut(state['jd_text'],4000)}"}],
                            model=s.model_cv_agent)
        return _to_model(CVJDMatch, raw, task), raw
    if task == "job_matching":
        jobs = json.dumps(state.get("candidates", []), ensure_ascii=False)
        loc = state.get("location", "")
        req = "Yeu cau: tim viec phu hop voi CV duoi day"
        if loc:
            req += f". CHI lay viec o dia diem: {loc} (loai bo job sai dia diem)"
        raw = llm.chat_json([{"role": "system", "content": MATCH_SYS},
                             {"role": "user", "content": f"{req}.\n\nCV:\n{_cut(state['cv_text'],5000)}\n\nDanh sach viec (moi job co truong location):\n{jobs}"}],
                            model=s.model_job_agent, max_tokens=2500)
        return _to_model(JobMatchResult, raw, task), raw
    raise AppError(Stage.ORCHESTRATOR, "unknown_task", f"Task khong ho tro: {task}")


def _to_model(model_cls, raw, task) -> dict:
    if not isinstance(raw, dict):
        raise AppError(Stage.AGENT, "bad_output_type", f"{task}: LLM khong tra object JSON")
    try:
        return model_cls.model_validate(raw).model_dump()
    except ValidationError as exc:
        raise AppError(Stage.AGENT, "schema_validation_failed", f"{task}: output sai schema",
                       details={"errors": exc.errors()[:3]})


# ===================== Nodes =====================
def _parser(config):
    """Parser tu config (test inject duoc); mac dinh tao ParserService."""
    p = config["configurable"].get("parser")
    if p is None:
        from app.parsers.service import ParserService
        p = ParserService()
    return p


def parse(state: S, config) -> dict:
    """Node dau graph: doc tai lieu dinh kem (CV/JD) -> text (kem OCR fallback).

    - Co file_bytes -> ParserService.parse (tu xu ly OCR). Loi -> status=parse_error.
    - Khong co bytes (endpoint cu / dan text) -> pass-through (dung text co san).
    """
    file_bytes = state.get("file_bytes")
    jd_bytes = state.get("jd_bytes")
    if not file_bytes and not jd_bytes:
        return {}

    parser = _parser(config)
    out: dict = {}
    try:
        if file_bytes:
            out["file_text"] = parser.parse(file_bytes, state.get("file_name", "cv")).text
        if jd_bytes:
            out["jd_text"] = parser.parse(jd_bytes, state.get("jd_name", "jd")).text
    except AppError as exc:
        logger.warning("parse failed", extra={"context": {"reason": exc.reason}})
        return {"status": "parse_error", "limitations": [f"parse_failed:{exc.reason}"]}
    return out


def route(state: S, config) -> dict:
    """Node dinh tuyen: phan loai y dinh tu tin nhan chat va gan input dung tac vu.

    - Neu state['task'] da co san (goi tu endpoint cu qua run_task) -> pass-through.
    - Che do chat: dung router LLM -> chon task; xu ly chitchat va thieu CV ngay tai day.
    """
    from app.agents.router import _needs_cv, _CV_MENTION, route_intent

    if state.get("task"):                       # endpoint cu da set task -> khong dinh tuyen
        return {}

    msg = state.get("message", "") or ""
    file_text = state.get("file_text", "") or ""
    jd_text = state.get("jd_text", "") or ""

    # co ca CV (file) lan JD -> so khop, khong can router
    loc = ""
    if file_text and jd_text:
        task, reply = "cv_jd_match", ""
    else:
        decision = route_intent(msg, has_file=bool(file_text), llm=_llm(config))
        task, reply, loc = decision.task, decision.reply, decision.location

    # chitchat: tra loi ngan; nhung neu am chi CV ma chua dinh kem -> bao thieu CV
    if task == "chitchat":
        if not file_text and _CV_MENTION.search(msg):
            return {"task": "cv_analysis", "status": "missing_cv"}
        return {"task": "chitchat", "status": "chitchat",
                "result": {"reply": reply or "Mình có thể giúp phân tích CV, JD, tìm việc, so khớp CV–JD."}}

    # tac vu nghiep vu can CV nhung chua dinh kem -> bao thieu CV
    if not file_text and _needs_cv(task, msg):
        return {"task": task, "status": "missing_cv"}

    # gan input dung field theo tac vu
    if task == "cv_analysis":
        return {"task": task, "cv_text": file_text or msg}
    if task == "jd_analysis":
        return {"task": task, "jd_text": file_text or msg}
    if task == "job_matching":
        return {"task": task, "cv_text": file_text or msg, "location": loc}
    if task == "cv_jd_match":
        return {"task": task, "cv_text": file_text or msg, "jd_text": jd_text}
    return {"task": "chitchat", "status": "chitchat",
            "result": {"reply": "Mình chưa hiểu yêu cầu. Bạn muốn phân tích CV, JD, tìm việc hay so khớp?"}}


def prepare(state: S, config) -> dict:
    task = state["task"]
    if task == "job_matching":
        s = get_settings()
        js = _job_service(config)
        js.ensure_index()
        q = state.get("query") or state.get("cv_text", "")[:1500]
        # RAG: lay nhieu ung vien theo ngu nghia. LLM (node produce) se REVIEW ca pool
        # de chon job dung yeu cau (gom dia diem) -> dua TAT CA candidates cho LLM.
        cands: List[JobSearchHit] = js.search(q, top_k=state.get("top_k") or s.retrieval_top_k)
        if not cands:
            return {"no_candidates": True, "candidates": [], "retrieved": []}
        retrieved = [c.model_dump() for c in cands]            # hien thi het tren UI + dua het cho LLM review
        ctx = "CV:\n" + _cut(state.get("cv_text", "")) + "\nJobs:\n" + "\n".join(
            f"- {c['job_id']} {c['title']} @ {c['company']} ({c.get('location','')})" for c in retrieved)
        return {"candidates": retrieved, "retrieved": retrieved, "context": ctx, "no_candidates": False}

    ctx = (state.get("cv_text", "") if task == "cv_analysis"
           else state.get("jd_text", "") if task == "jd_analysis"
           else f"CV:\n{state.get('cv_text','')}\n\nJD:\n{state.get('jd_text','')}")
    return {"context": ctx, "no_candidates": False}


def produce(state: S, config) -> dict:
    n = state.get("attempts", 0) + 1
    try:
        output, raw = _produce_by_task(state["task"], state, _llm(config))
        logger.info("produce ok", extra={"context": {"task": state["task"], "attempt": n}})
        return {"attempts": n, "output": output, "raw": raw, "last_output": output}
    except AppError as exc:
        logger.warning("produce failed", extra={"context": {"task": state["task"], "attempt": n, "reason": exc.reason}})
        return {"attempts": n, "output": None, "raw": None,
                "limitations": [f"attempt{n}_produce_failed:{exc.reason}"]}


def validate(state: S, config) -> dict:
    n = state.get("attempts", 1)
    if state.get("raw") is None:                      # produce that bai -> de retry
        return {"validation": None}
    try:
        raw_out = json.dumps(state["raw"], ensure_ascii=False)
        vraw = _llm(config).chat_json(
            [{"role": "system", "content": VALIDATOR_SYS},
             {"role": "user", "content": f"Ngu canh:\n{_cut(state.get('context',''),4000)}\n\nOutput:\n{_cut(raw_out,4000)}"}],
            model=get_settings().model_validator, temperature=0.0, max_tokens=2000)
        v = ValidationResult.model_validate(vraw).model_dump()
        if not v["valid"]:
            issues = ",".join(v.get("issues", [])[:2]) or "low_confidence"
            return {"validation": v, "limitations": [f"attempt{n}_invalid:{issues}"]}
        return {"validation": v}
    except (AppError, ValidationError):
        logger.warning("validator down", extra={"context": {"attempt": n}})
        return {"validation": None, "validator_down": True,
                "limitations": [f"attempt{n}_validator_down"]}


def finalize(state: S) -> dict:
    # ket qua da quyet o node truoc (parse loi / chitchat / thieu CV) -> giu nguyen
    if state.get("status") in ("chitchat", "missing_cv", "parse_error"):
        return {}
    if state.get("no_candidates"):
        return {"status": "no_candidates",
                "result": {"summary": "Khong tim thay cong viec phu hop.", "career_fit": "", "matches": []},
                "validation": None}
    last, v = state.get("last_output"), state.get("validation")
    if state.get("validator_down") and last is not None:
        return {"status": "ok_unvalidated", "result": last, "validation": None}
    if v and v.get("valid"):
        return {"status": "ok", "result": state.get("output") or last}
    if last is not None:
        return {"status": "best_effort", "result": last}
    return {"status": "failed", "result": None}


def compose(state: S, config) -> dict:
    """Node cuoi: goi LLM viet cau tra loi tu nhien tu ket qua JSON.
    An toan: chi chay khi co ket qua that; loi LLM -> bo qua (khong lam hong luong).
    """
    if state.get("status") not in ("ok", "ok_unvalidated", "best_effort"):
        return {}
    result = state.get("result")
    if not result:
        return {}
    try:
        ctx = json.dumps({"task": state.get("task"), "result": result}, ensure_ascii=False)
        text = _llm(config).chat(
            [{"role": "system", "content": COMPOSE_SYS},
             {"role": "user", "content": _cut(ctx, 4000)}],
            model=get_settings().model_cv_agent, temperature=0.5, max_tokens=400)
        if text and text.strip():
            return {"answer": text.strip()}
    except Exception as exc:  # noqa: BLE001 — compose chi la lop "lam dep", loi thi bo qua
        logger.warning("compose skipped", extra={"context": {"error": str(exc)}})
    return {}


# ===================== Conditional edges =====================
def _after_parse(state: S) -> str:
    # parse loi -> ket thuc luon; con lai -> dinh tuyen
    return "finalize" if state.get("status") == "parse_error" else "route"


def _after_route(state: S) -> str:
    # chitchat / thieu CV -> ket thuc luon; con lai -> chay tac vu
    return "finalize" if state.get("status") in ("chitchat", "missing_cv") else "prepare"


def _after_prepare(state: S) -> str:
    return "finalize" if state.get("no_candidates") else "produce"


def _after_validate(state: S) -> str:
    if state.get("validator_down"):
        return "finalize"
    v = state.get("validation")
    if v and v.get("valid"):
        return "finalize"
    return "produce" if state.get("attempts", 1) < state.get("max_retry", 2) + 1 else "finalize"


# ===================== Build (compile 1 lan) =====================
def build_graph():
    g = StateGraph(S)
    g.add_node("parse", parse)
    g.add_node("route", route)
    g.add_node("prepare", prepare)
    g.add_node("produce", produce)
    g.add_node("validate", validate)
    g.add_node("finalize", finalize)
    g.add_node("compose", compose)
    g.add_edge(START, "parse")
    g.add_conditional_edges("parse", _after_parse, {"route": "route", "finalize": "finalize"})
    g.add_conditional_edges("route", _after_route, {"prepare": "prepare", "finalize": "finalize"})
    g.add_conditional_edges("prepare", _after_prepare, {"produce": "produce", "finalize": "finalize"})
    g.add_edge("produce", "validate")
    g.add_conditional_edges("validate", _after_validate, {"produce": "produce", "finalize": "finalize"})
    g.add_edge("finalize", "compose")
    g.add_edge("compose", END)
    return g.compile()


GRAPH = build_graph()


def _envelope(final: dict) -> Dict[str, Any]:
    """Dung envelope chuan tu state cuoi cua graph. task doc tu state (route da set)."""
    task = final.get("task", "")
    env: Dict[str, Any] = {
        "task": task,
        "status": final.get("status", "failed"),
        "attempts": final.get("attempts", 0),
        "result": final.get("result"),
        "validation": final.get("validation"),
        "limitations": final.get("limitations", []),
        "answer": final.get("answer", ""),     # cau tra loi tu nhien (node compose)
        # text dau vao (de luu lich su) — khong lo ra client cho cac task khac
        "input_text": final.get("cv_text") or final.get("jd_text") or final.get("message", ""),
    }
    if task == "job_matching":
        env["retrieved"] = final.get("retrieved", [])
    return env


def _init_state(task: str, max_retry: int, **inputs) -> S:
    # task="" -> che do chat (node route tu phan loai); nguoc lai endpoint cu set san task
    st: S = {"max_retry": max_retry, "attempts": 0,
             "limitations": [], "validator_down": False, **inputs}
    if task:
        st["task"] = task
    return st


def _config(llm, job_service, parser=None) -> dict:
    return {"configurable": {"llm": llm, "job_service": job_service, "parser": parser}}


def run_task(task: str, llm, job_service, max_retry: int, parser=None, **inputs) -> Dict[str, Any]:
    """Chay 1 task qua graph. Tra envelope: status/attempts/result/validation/limitations."""
    final = GRAPH.invoke(_init_state(task, max_retry, **inputs),
                         config=_config(llm, job_service, parser))
    return _envelope(final)


# Map node -> nhan tien trinh tieng Viet (cho streaming SSE)
_NODE_STEP = {
    "parse": "Đang đọc tài liệu...",
    "route": "Đang phân tích yêu cầu của bạn...",
    "prepare": "Đang chuẩn bị dữ liệu...",
    "produce": "Đang phân tích bằng AI...",
    "validate": "Đang kiểm định kết quả...",
    "finalize": "Đang tổng hợp...",
    "compose": "Đang soạn câu trả lời...",
}


def stream_task(task: str, llm, job_service, max_retry: int, parser=None, **inputs):
    """Chay task qua graph theo kieu STREAM: yield ('step', label) sau moi node,
    cuoi cung yield ('result', envelope). task="" -> che do chat (route tu phan loai).
    """
    config = _config(llm, job_service, parser)
    accumulated: dict = {}
    for chunk in GRAPH.stream(_init_state(task, max_retry, **inputs), config=config, stream_mode="updates"):
        for node, update in chunk.items():
            if isinstance(update, dict):
                accumulated.update(update)
            cur_task = accumulated.get("task", "")
            if node == "prepare" and cur_task == "job_matching":
                retrieved = accumulated.get("retrieved", []) or []
                yield ("step", f"Đã tìm thấy {len(retrieved)} việc làm" if retrieved else "Chưa có việc làm phù hợp trong kho")
                # day NGAY danh sach viec ra ngoai (truoc khi LLM cham) -> UI hien som
                if retrieved:
                    yield ("candidates", retrieved)
                    yield ("step", "Đang chấm điểm mức độ phù hợp...")
            else:
                # job_matching da phat "Dang cham diem..." o tren -> bo qua label produce de khong lap
                if cur_task == "job_matching" and node == "produce":
                    continue
                label = _NODE_STEP.get(node)
                if label:
                    yield ("step", label)
    yield ("result", _envelope(accumulated))
