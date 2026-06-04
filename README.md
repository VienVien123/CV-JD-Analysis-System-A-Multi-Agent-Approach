# Multi-Agent AI Career Assistant

Hệ thống AI hỗ trợ nghề nghiệp đa tác tử (multi-agent): phân tích CV, phân tích JD,
so khớp CV ↔ việc làm theo ngữ nghĩa, và pipeline lý luận dựa trên LLM.

- **Backend:** FastAPI
- **Core orchestration:** LangGraph (StateGraph: prepare → produce → validate → retry → finalize)
- **LLM:** OpenRouter (key pool xoay vòng + model fallback chain) — lớp gọi mỏng, không chứa business logic
- **Embedding:** ONNX all-MiniLM-L6-v2 (384d) có sẵn trong ChromaDB — nhẹ, không cần torch
- **Vector DB:** ChromaDB (persistent)
- **OCR:** pytesseract + Pillow (fallback khi PDF là scan)
- **Parser:** pypdf, pymupdf, python-docx
- **Nguồn việc làm:** crawl VietnamWorks (API JSON, ổn định)

---

## 1. Kiến trúc & luồng xử lý

```
Input (CV / JD / CV+JD / Query)
        │
        ▼
   Parser  ──(text kém / scan)──►  OCR fallback ──(fail)──► Structured Error
        │ (text ok)                    │ (ok)
        └──────────────┬───────────────┘
                       ▼
            Chuẩn hóa + trích xuất
                       ▼
   Embedding ─► Vector Search (Top-K jobs)  [CHỈ retrieval]
                       ▼
              Tổng hợp context
                       ▼
   CORE = LangGraph StateGraph (app/agents/graph.py):

     START ─► prepare ─► produce ─► validate ─►(validator đạt?)
                           ▲                         │ chưa & còn lượt
                           └─────────────────────────┘ retry (≤ ORCHESTRATOR_MAX_RETRY)
                                                     │ đạt / hết lượt
                                                     ▼
                                                 finalize ─► END

   Node `produce` = 1 agent (gọi LLM JSON), dispatch theo task:
        ├─ cv_analysis   (ATS score, strengths, weaknesses, missing skills…)
        ├─ jd_analysis   (skills, tech, hidden requirements, difficulty…)
        ├─ cv_jd_match   (so khớp CV ↔ JD, match score)
        └─ job_matching  (reasoning + compatibility scoring trên Top-K)
   Node `validate` = Validator (hallucination, consistency, missing fields).

   status = ok | ok_unvalidated | best_effort | no_candidates
            (vẫn fail sau retry → best-effort output + limitations)
```

**LLM-first:** embedding chỉ dùng cho retrieval/Top-K; mọi reasoning/scoring/đánh giá do LLM đảm nhiệm.
Mỗi "agent" là **một node LangGraph** gọi `llm.chat_json` — không có class agent riêng, code gọn trong [app/agents/graph.py](app/agents/graph.py).

---

## 2. Cấu trúc thư mục

```
app/
├── api/            # FastAPI routes + DI + auth (session cookie) + io_utils
│   └── routes/     # health, auth, chat(SSE), files, cv, jd, jobs, agents, history
├── agents/         # graph.py (LangGraph core) + router.py (phân loại ý định) + orchestrator
│                   #   (orchestrator: facade + run_chat_stream generator cho SSE)
├── llm/            # OpenRouter client (thin: chat/chat_json) + key_pool (xoay vòng)
├── parsers/        # pdf/docx parser, ocr, quality check, service
├── embeddings/     # embedder (ONNX MiniLM) + vector_store (ChromaDB)
├── crawlers/       # crawler việc làm (VietnamWorks) + service điều phối
├── preprocessing/  # tiền xử lý ảnh cho OCR
├── services/       # job_service (crawl→index→search)
├── db/             # sqlite.py — lưu lịch sử phân tích (CV/JD/match)
├── web/            # UI: index.html + app.css + app.js (HTML/CSS/JS thuần)
├── schemas/        # pydantic models (job, parse, agents, api, common)
├── utils/          # config, logging (JSON + correlationId), errors (structured)
└── tests/          # unit + integration + e2e + auth + history
storage/            # vectors/ logs/ uploads/ jobs/ app.db  (runtime, có gitignore)
```

---

## 3. Cài đặt & chạy

### 3.1. Cấu hình `.env`

API key OpenRouter để dạng `OPENROUTER1`, `OPENROUTER2`, … (hoặc `OPENROUTER_API_KEY`).
Tất cả được gom thành **key pool** và xoay vòng tự động để tránh rate-limit.

```env
OPENROUTER1=sk-or-v1-...
OPENROUTER2=sk-or-v1-...
MODEL_CV_AGENT=meta-llama/llama-3.3-70b-instruct:free
MODEL_JD_AGENT=meta-llama/llama-3.3-70b-instruct:free
MODEL_JOB_AGENT=meta-llama/llama-3.3-70b-instruct:free
MODEL_VALIDATOR=meta-llama/llama-3.3-70b-instruct:free
# Embedding: ONNX MiniLM (384d) có sẵn trong ChromaDB — không cần cấu hình, không cần torch
VECTOR_DB_PATH=./storage/vectors
LOG_PATH=./storage/logs
```

### 3.2. Chạy bằng Docker (khuyến nghị — đã kèm tesseract OCR)

```bash
docker compose up --build
# API: http://localhost:8000   |  Swagger: http://localhost:8000/docs
```

### 3.3. Chạy local (dev)

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt

# OCR (tuỳ chọn — chỉ cần cho CV scan):
sudo apt-get install -y tesseract-ocr tesseract-ocr-vie

uvicorn app.main:app --reload --port 8000
```

### 3.3b. Giao diện Web (UI) — Trợ lý Chat

Mở trình duyệt vào **http://localhost:8000/** → hiện màn hình đăng nhập.

- **Tài khoản admin** cấu hình trong `.env`: `ADMIN_USERNAME` / `ADMIN_PASSWORD` (mặc định `admin` / `admin123` — **đổi khi deploy**).
- UI là **2 cột**: khung chat bên trái (trợ lý ảo) + bảng **Việc làm** bên phải. Người dùng nhắn tin tự nhiên + đính kèm CV/JD, hệ thống **tự phân loại ý định** (router LLM) rồi chạy đúng tác vụ:
  - "Phân tích CV này" + đính kèm → **phân tích CV** (ATS, kỹ năng, điểm mạnh/yếu).
  - "Tìm việc cho tôi" → **tìm việc phù hợp** (compatibility score).
  - "Phân tích JD này: ..." → **phân tích JD**.
  - Chào hỏi/linh tinh → trả lời ngắn + gợi ý.
- **Tiến trình hiển thị real-time** (streaming SSE): làm xong bước nào hiện ngay bước đó ("Đã đọc CV" → "Đã tìm N việc làm" → "Đang chấm điểm"...) để giảm cảm giác chờ.
- **Tìm việc nhanh — hiện trước, chấm sau**: vector search xong (~2s) là danh sách việc đổ ngay ra bảng phải; LLM chấm điểm chạy tiếp, xong thì **tô nổi bật** top phù hợp nhất (★ + lý do AI). Người dùng thấy kết quả ngay thay vì chờ ~60s.
- **Báo thiếu CV**: nếu nhắn "tìm việc với CV của tôi" / "phân tích CV" mà chưa đính kèm CV → hệ thống nhắc gửi CV (không chạy nhầm). Còn "tìm việc data engineer" (mô tả kỹ năng) thì vẫn tìm bình thường.
- Nút **So khớp CV ↔ JD** (drawer 2 ô riêng) và **Lịch sử** (xem lại các lần phân tích, lưu SQLite `storage/app.db`).

UI là HTML/CSS/JS thuần (FastAPI serve tại `/`, static ở `/static`) — không cần Node/build.

### 3.4. Nạp dữ liệu việc làm (crawl + index)

```bash
curl -X POST http://localhost:8000/jobs/refresh \
  -H 'Content-Type: application/json' \
  -d '{"keyword":"data engineer","sources":["vietnamworks"],"pages":1}'
```

---

## 4. API Endpoints

Các endpoint nghiệp vụ **yêu cầu đăng nhập** (session cookie từ `/auth/login`). `/health`, `/`, `/auth/login` mở công khai.

| Method | Endpoint | Auth | Mô tả |
|--------|----------|:----:|-------|
| GET  | `/`               | —  | Giao diện Web (UI) |
| GET  | `/health`         | —  | Trạng thái hệ thống (LLM keys, vector DB, số job) |
| POST | `/auth/login`     | —  | Đăng nhập admin → set session cookie |
| POST | `/chat/stream`    | ✓  | **Trợ lý chat** — router phân loại + stream tiến trình (SSE) |
| POST | `/auth/logout`    | ✓  | Đăng xuất |
| GET  | `/auth/me`        | ✓  | Thông tin tài khoản đang đăng nhập |
| POST | `/files/upload`   | ✓  | Upload file → trả `file_id` |
| POST | `/parser/parse`   | ✓  | Parse text từ file (PDF/DOCX/ảnh) + OCR fallback |
| POST | `/cv/analyze`     | ✓  | Phân tích CV (file hoặc form `text`) |
| POST | `/cv/compare-jd`  | ✓  | So khớp CV với JD |
| POST | `/jd/analyze`     | ✓  | Phân tích JD |
| POST | `/jobs/match-cv`  | ✓  | Match CV ↔ jobs (retrieval + reasoning) |
| POST | `/jobs/search`    | ✓  | Semantic search thuần (chỉ embedding, không LLM) |
| POST | `/jobs/refresh`   | ✓  | Crawl jobs mới → index vào vector DB |
| POST | `/agents/run`     | ✓  | Điều phối tổng (cv_text / jd_text / query) |
| GET  | `/history`        | ✓  | Danh sách lịch sử phân tích (SQLite) |
| GET  | `/history/{id}`   | ✓  | Chi tiết 1 lần phân tích |

### Response format

```jsonc
// Success
{ "success": true, "data": { ... }, "meta": { ... } }

// Error (structured — spec mục 7)
{ "status": "error", "stage": "ocr", "reason": "ocr_failed",
  "message": "Unable to extract text", "correlationId": "...",
  "success": false, "error": { "code": "ocr.ocr_failed", "message": "..." } }
```

### Ví dụ

```bash
# Phân tích CV bằng text
curl -X POST http://localhost:8000/cv/analyze \
  -F 'text=AI Engineer, Python, PyTorch, LLM, RAG, 3 nam kinh nghiem'

# Phân tích CV bằng file PDF
curl -X POST http://localhost:8000/cv/analyze \
  -F 'file=@cv.pdf'

# Semantic search
curl -X POST http://localhost:8000/jobs/search \
  -H 'Content-Type: application/json' \
  -d '{"query":"machine learning engineer python","top_k":5}'
```

---

## 5. Testing

```bash
# Offline (không tốn token, không cần network) — 63 pass / 4 skip
pytest

# Bao gồm e2e gọi LLM thật
RUN_LLM_TESTS=1 pytest
```

**5 test case theo spec:**
| Case | Mô tả | Kỳ vọng |
|------|-------|---------|
| 1 | CV PDF bình thường | parse text, không OCR |
| 2 | CV scan | OCR fallback thành công *(cần tesseract)* |
| 3 | OCR fail | structured error, không crash |
| 4 | Semantic matching | query AI → job AI/Data đứng đầu |
| 5 | JD thiếu dữ liệu | validator cảnh báo (issues) |

---

## 6. Logging & Observability

- Log **JSON** ra `storage/logs/{app,error}.log` + stdout.
- Mỗi request có `correlationId` (header `x-correlation-id`) trace xuyên suốt FE→BE.
- Tự động **redact** dữ liệu nhạy cảm (api_key, token, password).
- Log các mốc: upload, parse, OCR fallback, semantic search, **LLM latency**, retry, validator fail.

---

## 7. Ghi chú vận hành

- **OCR:** cần binary `tesseract`. Docker image đã cài sẵn (`tesseract-ocr-vie`). Local thì `apt-get install`.
- **Embedding:** dùng ONNX all-MiniLM-L6-v2 (384 chiều) có sẵn trong ChromaDB — nhẹ, không cần torch, chạy ngay. Embedding chỉ phục vụ retrieval/Top-K.
- **Key pool:** key lỗi 401/429 bị cooldown tạm thời, tự xoay sang key khác.
- **Không hard-code** key/path — tất cả qua `.env`.
