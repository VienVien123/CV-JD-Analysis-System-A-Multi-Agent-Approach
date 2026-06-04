"""Cap nhat bao cao _clean.docx: dong bo phan LangGraph (6 node) + chen so do that
+ thay tai lieu tham khao thanh 20 muc chuan IEEE. GIU phan user da sua tay.
"""
from __future__ import annotations

import os
from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.shared import Inches, Pt
from docx.text.paragraph import Paragraph

SRC = "docx/BaoCao_TroLyNgheNghiep_AI_DaTacTu_clean.docx"
d = Document(SRC)


def find(contains, start=0):
    for i in range(start, len(d.paragraphs)):
        if contains in d.paragraphs[i].text:
            return d.paragraphs[i]
    return None


def set_text(p, text, size=13, italic=False):
    for r in list(p.runs):
        r._element.getparent().remove(r._element)
    run = p.add_run(text)
    run.font.name = "Times New Roman"
    run.font.size = Pt(size)
    run.italic = italic
    return p


def set_image(p, path, width_in):
    for r in list(p.runs):
        r._element.getparent().remove(r._element)
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.add_run().add_picture(path, width=Inches(width_in))


def insert_after(p, text, size=12):
    new_p = OxmlElement("w:p")
    p._p.addnext(new_p)
    np = Paragraph(new_p, p._parent)
    np.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    r = np.add_run(text)
    r.font.name = "Times New Roman"
    r.font.size = Pt(size)
    return np


# ============ 1) TÓM TẮT: nêu rõ đồ thị 6 node ============
p = find("Phần lõi điều phối được xây dựng bằng LangGraph")
if p:
    set_text(p, "Phần lõi điều phối được xây dựng bằng LangGraph dưới dạng một đồ thị trạng thái "
                "(StateGraph) gồm sáu nút: parse → route → prepare → produce → validate → finalize, "
                "trong đó toàn bộ luồng hỏi-đáp — từ đọc tài liệu, phân loại ý định, chuẩn bị ngữ cảnh, "
                "sinh kết quả đến kiểm định — đều được điều phối thống nhất bên trong đồ thị, với một cạnh "
                "điều kiện cho phép thử lại khi kết quả chưa đạt. Việc gợi ý việc làm sử dụng tìm kiếm ngữ "
                "nghĩa trên cơ sở dữ liệu vector ChromaDB để truy xuất các vị trí ứng viên, sau đó dùng mô "
                "hình ngôn ngữ lớn để chấm điểm và xếp hạng mức độ phù hợp.")

# cập nhật số test 71 -> 80 trong tóm tắt
p = find("Bộ kiểm thử tự động gồm 71")
if p:
    set_text(p, p.text.replace("71 ca kiểm thử", "80 ca kiểm thử"))

# ============ 2) Hình 1: chèn sơ đồ tổng thể thật ============
p = find("[Chèn sơ đồ kiến trúc tổng quát")
img1 = "docx/system_overview.png"
if p and os.path.exists(img1):
    set_image(p, img1, 6.3)

# ============ 3) 3.2.1 parse: ghi rõ parse là NODE đầu graph ============
p = find("Thành phần tiền xử lý chịu trách nhiệm chuyển CV/JD")
if p:
    set_text(p, "Tiền xử lý tài liệu được hiện thực thành nút `parse` — nút đầu tiên của đồ thị LangGraph "
                "(không còn nằm ngoài đồ thị như cách làm thông thường). Nút này chuyển CV/JD ở nhiều định dạng "
                "thành văn bản chuẩn hóa. Với file PDF, hệ thống trích xuất văn bản trực tiếp bằng pypdf/pymupdf, "
                "sau đó đánh giá chất lượng văn bản theo các tiêu chí: độ dài, số từ, tỷ lệ ký tự chữ và sự xuất "
                "hiện của các từ khóa cơ bản. Nếu chất lượng không đạt — thường gặp với PDF dạng scan — hệ thống "
                "tự động chuyển sang OCR bằng tesseract (hỗ trợ tiếng Việt và tiếng Anh). Với file DOCX dùng "
                "python-docx; với ảnh, đưa thẳng qua OCR. Nếu đọc thất bại, nút parse đặt trạng thái parse_error "
                "và đồ thị rẽ thẳng tới finalize để trả lỗi có cấu trúc thay vì dừng đột ngột.")

# ============ 4) 3.2.2: 4 nút -> 6 nút ============
p = find("Phần lõi của hệ thống là một đồ thị trạng thái (StateGraph) gồm bốn nút")
if p:
    set_text(p, "Phần lõi của hệ thống là một đồ thị trạng thái (StateGraph) gồm sáu nút, thực thi tuần tự "
                "với các cạnh điều kiện cho phép rẽ nhánh và thử lại. Mỗi nút là một bước xử lý chuyên trách; "
                "các nút gọi mô hình ngôn ngữ lớn đóng vai trò các tác tử (agent):")
    # chèn mô tả node parse + route TRƯỚC mô tả prepare
    p_prepare = find("Nút prepare: chuẩn bị ngữ cảnh")
    if p_prepare:
        # chèn theo thứ tự: parse, route (đứng trước prepare) -> insert_after lần lượt vào p (đoạn mở đầu)
        n_route = insert_after(p, "Nút route: bộ định tuyến — dùng mô hình ngôn ngữ lớn phân loại ý định "
                                  "người dùng thành một trong năm nhóm (phân tích CV, phân tích JD, gợi ý việc "
                                  "làm, so khớp CV–JD, trò chuyện), gán dữ liệu đầu vào đúng tác vụ, và hậu kiểm "
                                  "thiếu CV. Nếu là trò chuyện hoặc thiếu CV, đồ thị rẽ thẳng tới finalize.", 13)
        insert_after(p, "Nút parse: đọc tài liệu đính kèm (CV/JD) thành văn bản, kèm OCR fallback (mô tả ở "
                        "mục 3.2.1). Đây là nút vào của đồ thị.", 13)

# cập nhật mô tả finalize: thêm các status mới
p = find("Nút finalize: tổng hợp kết quả và quyết định trạng thái cuối")
if p:
    set_text(p, "Nút finalize: tổng hợp kết quả và quyết định trạng thái cuối — ok (đã kiểm định), "
                "ok_unvalidated (validator lỗi), best_effort (hết lượt thử vẫn chưa đạt), no_candidates "
                "(không có việc phù hợp), parse_error (đọc tài liệu lỗi), missing_cv (thiếu CV), chitchat "
                "(trò chuyện).", 13)

# Hình 3 caption + chèn ảnh
p = find("Hình 3. Đồ thị trạng thái LangGraph")
if p:
    set_text(p, "Hình 3. Đồ thị trạng thái LangGraph (parse → route → prepare → produce → validate → "
                "finalize, kèm vòng thử lại validate → produce)", 12, italic=True)
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
p = find("[Chèn sơ đồ: START → prepare → produce")
img3 = "docx/langgraph_core.png"
if p and os.path.exists(img3):
    set_image(p, img3, 2.6)

# ============ 5) 3.2.3 router là NODE ============
p = find("Trên đầu vào là một bộ định tuyến ý định (router)")
if p:
    set_text(p, "Khác với cách đặt bộ định tuyến bên ngoài, ở hệ thống này việc định tuyến được hiện thực "
                "thành nút `route` ngay bên trong đồ thị LangGraph (xem mục 3.2.2). Mỗi tin nhắn của người dùng "
                "(kèm thông tin có đính kèm tài liệu hay không) được mô hình ngôn ngữ lớn phân loại thành một "
                "trong năm nhóm: phân tích CV, phân tích JD, gợi ý việc làm, so khớp CV–JD hoặc trò chuyện. "
                "Ngay trong nút route, hệ thống còn hậu kiểm: nếu người dùng nhắc tới “CV của tôi” nhưng chưa "
                "đính kèm CV, đồ thị đặt trạng thái thiếu CV và báo lại thay vì chạy nhầm. Nhờ đưa định tuyến "
                "vào đồ thị, toàn bộ luồng điều phối nằm gọn trong một đồ thị trạng thái duy nhất, dễ quan sát "
                "và kiểm thử.")

# ============ 6) CH5: cập nhật chuỗi node + số test ============
p = find("điều phối tác vụ bằng đồ thị LangGraph (prepare → produce → validate → finalize)")
if p:
    set_text(p, p.text.replace("(prepare → produce → validate → finalize)",
                               "(parse → route → prepare → produce → validate → finalize)"))
p = find("dễ kiểm thử (71 ca kiểm thử tự động đạt)")
if p:
    set_text(p, p.text.replace("71 ca kiểm thử tự động đạt", "80 ca kiểm thử tự động đạt"))

# ============ 7) TÀI LIỆU THAM KHẢO: 20 mục IEEE ============
IEEE = [
    '[1] P. Lewis et al., "Retrieval-augmented generation for knowledge-intensive NLP tasks," in Proc. Adv. Neural Inf. Process. Syst. (NeurIPS), 2020, pp. 9459–9474.',
    '[2] A. Vaswani et al., "Attention is all you need," in Proc. Adv. Neural Inf. Process. Syst. (NeurIPS), 2017, pp. 5998–6008.',
    '[3] J. Devlin, M.-W. Chang, K. Lee, and K. Toutanova, "BERT: Pre-training of deep bidirectional transformers for language understanding," in Proc. NAACL-HLT, 2019, pp. 4171–4186.',
    '[4] N. Reimers and I. Gurevych, "Sentence-BERT: Sentence embeddings using Siamese BERT-networks," in Proc. EMNLP-IJCNLP, 2019, pp. 3982–3992.',
    '[5] V. Karpukhin et al., "Dense passage retrieval for open-domain question answering," in Proc. EMNLP, 2020, pp. 6769–6781.',
    '[6] W. Wang, F. Wei, L. Dong, H. Bao, N. Yang, and M. Zhou, "MiniLM: Deep self-attention distillation for task-agnostic compression of pre-trained transformers," in Proc. NeurIPS, 2020, pp. 5776–5788.',
    '[7] L. Wang et al., "Text embeddings by weakly-supervised contrastive pre-training," arXiv:2212.03533, 2022.',
    '[8] T. B. Brown et al., "Language models are few-shot learners," in Proc. NeurIPS, 2020, pp. 1877–1901.',
    '[9] J. Wei et al., "Chain-of-thought prompting elicits reasoning in large language models," in Proc. NeurIPS, 2022, pp. 24824–24837.',
    '[10] S. Yao et al., "ReAct: Synergizing reasoning and acting in language models," in Proc. Int. Conf. Learn. Represent. (ICLR), 2023.',
    '[11] A. Asai, Z. Wu, Y. Wang, A. Sil, and H. Hajishirzi, "Self-RAG: Learning to retrieve, generate, and critique through self-reflection," in Proc. ICLR, 2024.',
    '[12] Y. Gao et al., "Retrieval-augmented generation for large language models: A survey," arXiv:2312.10997, 2023.',
    '[13] S. Es, J. James, L. Espinosa-Anke, and S. Schockaert, "RAGAS: Automated evaluation of retrieval augmented generation," arXiv:2309.15217, 2023.',
    '[14] P. Liu et al., "Pre-train, prompt, and predict: A systematic survey of prompting methods in natural language processing," ACM Comput. Surv., vol. 55, no. 9, pp. 1–35, 2023.',
    '[15] J. Johnson, M. Douze, and H. Jégou, "Billion-scale similarity search with GPUs," IEEE Trans. Big Data, vol. 7, no. 3, pp. 535–547, 2021.',
    '[16] Q. Le and T. Mikolov, "Distributed representations of sentences and documents," in Proc. Int. Conf. Mach. Learn. (ICML), 2014, pp. 1188–1196.',
    '[17] R. Smith, "An overview of the Tesseract OCR engine," in Proc. Int. Conf. Document Anal. Recognit. (ICDAR), 2007, pp. 629–633.',
    '[18] T. Wolf et al., "Transformers: State-of-the-art natural language processing," in Proc. EMNLP (Syst. Demonstrations), 2020, pp. 38–45.',
    '[19] LangChain Inc., "LangGraph: Low-level orchestration framework for stateful, multi-agent applications," 2024. [Online]. Available: https://langchain-ai.github.io/langgraph/',
    '[20] Chroma, "Chroma: The open-source AI application embedding database," 2024. [Online]. Available: https://docs.trychroma.com/',
]

# tìm tất cả paragraph ref hiện có ([1]..[8]) trong vùng TÀI LIỆU THAM KHẢO
ref_paras = [p for p in d.paragraphs if p.text.strip().startswith("[") and "]" in p.text[:6]
             and any(k in p.text for k in ("Lewis", "Vaswani", "Reimers", "Wang", "LangGraph",
                                           "ChromaDB", "FastAPI", "OpenRouter", "Chroma"))]
if ref_paras:
    # sửa các ref cũ thành IEEE (theo thứ tự), thừa thì xóa, thiếu thì chèn thêm
    n_old = len(ref_paras)
    for i, p in enumerate(ref_paras):
        if i < len(IEEE):
            set_text(p, IEEE[i], 12)
    # xóa ref cũ dư (nếu old > 20 — không xảy ra)
    for p in ref_paras[len(IEEE):]:
        p._p.getparent().remove(p._p)
    # chèn các ref còn lại (từ n_old trở đi) sau ref cuối cùng
    anchor = ref_paras[min(n_old, len(IEEE)) - 1]
    for ref in IEEE[n_old:]:
        anchor = insert_after(anchor, ref, 12)

out = "docx/BaoCao_TroLyNgheNghiep_AI_DaTacTu_clean.docx"
d.save(out)
print("SAVED:", out)
print("paragraphs:", len(d.paragraphs), "tables:", len(d.tables))
