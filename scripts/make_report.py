"""Tao bao cao do an .docx cho he thong Tro ly Nghe nghiep AI da tac tu.

Cau truc mo phong theo mau bao cao mon Nen tang Du lieu (DH Cong nghiep TPHCM).
Noi dung dua tren code THUC TE cua du an (app/), khong bia.
"""
from __future__ import annotations

from docx import Document
from docx.enum.section import WD_SECTION
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.shared import Pt, RGBColor
from docx.oxml.ns import qn
from docx.oxml import OxmlElement

ACCENT = RGBColor(0x1F, 0x49, 0x7D)


# ---------------- helpers ----------------
def set_base_style(doc: Document) -> None:
    st = doc.styles["Normal"]
    st.font.name = "Times New Roman"
    st.font.size = Pt(13)
    st.element.rPr.rFonts.set(qn("w:eastAsia"), "Times New Roman")
    pf = st.paragraph_format
    pf.line_spacing = 1.5
    pf.space_after = Pt(6)


def h1(doc, text):
    p = doc.add_heading(level=1)
    r = p.add_run(text)
    r.font.name = "Times New Roman"; r.font.size = Pt(16); r.font.color.rgb = ACCENT
    p.paragraph_format.space_before = Pt(12); p.paragraph_format.space_after = Pt(8)
    return p


def h2(doc, text):
    p = doc.add_heading(level=2)
    r = p.add_run(text)
    r.font.name = "Times New Roman"; r.font.size = Pt(14); r.font.color.rgb = ACCENT
    return p


def h3(doc, text):
    p = doc.add_heading(level=3)
    r = p.add_run(text)
    r.font.name = "Times New Roman"; r.font.size = Pt(13); r.font.color.rgb = ACCENT
    return p


def para(doc, text, justify=True, italic=False, bold=False, size=13, align=None):
    p = doc.add_paragraph()
    r = p.add_run(text)
    r.italic = italic; r.bold = bold; r.font.size = Pt(size)
    if align is not None:
        p.alignment = align
    elif justify:
        p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    return p


def bullet(doc, text):
    p = doc.add_paragraph(style="List Bullet")
    p.add_run(text)
    return p


def numbered(doc, text):
    p = doc.add_paragraph(style="List Number")
    p.add_run(text)
    return p


def caption(doc, text):
    p = doc.add_paragraph()
    r = p.add_run(text); r.italic = True; r.font.size = Pt(12)
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(4); p.paragraph_format.space_after = Pt(10)
    return p


def make_table(doc, headers, rows, widths=None):
    t = doc.add_table(rows=1, cols=len(headers))
    t.style = "Light Grid Accent 1"
    hdr = t.rows[0].cells
    for i, h in enumerate(headers):
        hdr[i].text = ""
        rp = hdr[i].paragraphs[0].add_run(h); rp.bold = True; rp.font.size = Pt(12)
    for row in rows:
        cells = t.add_row().cells
        for i, val in enumerate(row):
            cells[i].text = ""
            rp = cells[i].paragraphs[0].add_run(str(val)); rp.font.size = Pt(12)
    return t


def page_break(doc):
    doc.add_page_break()


def center_run(doc, text, bold=True, size=14, space_after=2):
    p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = p.add_run(text); r.bold = bold; r.font.size = Pt(size)
    p.paragraph_format.space_after = Pt(space_after)
    return p


# ---------------- build ----------------
doc = Document()
set_base_style(doc)
for s in doc.sections:
    s.top_margin = Pt(56); s.bottom_margin = Pt(56); s.left_margin = Pt(85); s.right_margin = Pt(56)


# ===== TRANG BÌA =====
def cover():
    center_run(doc, "TRƯỜNG ĐẠI HỌC CÔNG NGHIỆP TP HỒ CHÍ MINH", size=14)
    center_run(doc, "KHOA CÔNG NGHỆ THÔNG TIN", size=14, space_after=60)
    center_run(doc, "ĐỒ ÁN CUỐI KỲ", size=16, space_after=2)
    center_run(doc, "NỀN TẢNG DỮ LIỆU", size=16, space_after=40)
    center_run(doc, "XÂY DỰNG HỆ THỐNG TRỢ LÝ NGHỀ NGHIỆP AI ĐA TÁC TỬ "
                    "(MULTI-AGENT) PHÂN TÍCH CV/JD VÀ GỢI Ý VIỆC LÀM THEO NGỮ NGHĨA", size=14, space_after=50)
    for line, b in [("Người thực hiện:   NGUYỄN THỊ VIÊN – 22003025", False),
                    ("NGUYỄN HỮU PHÚC – 22676511", True),
                    ("Lớp        :   [Điền lớp]", False),
                    ("Khoá      :   [Điền khoá]", False),
                    ("Người hướng dẫn:   [Điền GVHD]", False)]:
        p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        r = p.add_run(line); r.bold = b; r.font.size = Pt(14); p.paragraph_format.space_after = Pt(2)
    doc.add_paragraph(); doc.add_paragraph()
    center_run(doc, "THÀNH PHỐ HỒ CHÍ MINH, NĂM 2026", size=14)


cover()
page_break(doc)

# ===== LỜI CẢM ƠN =====
h1(doc, "LỜI CẢM ƠN")
para(doc, "Nhóm chúng em xin gửi lời cảm ơn chân thành đến thầy/cô giảng viên hướng dẫn môn Nền Tảng Dữ Liệu "
          "đã tận tình giảng dạy, định hướng và hỗ trợ nhóm trong quá trình thực hiện đồ án. Những góp ý và "
          "hướng dẫn của thầy/cô đã giúp nhóm hiểu rõ hơn cách tiếp cận bài toán, cách tổ chức hệ thống, cũng "
          "như phương pháp trình bày một báo cáo đồ án theo hướng chuyên nghiệp và có cơ sở kỹ thuật.")
para(doc, "Nhóm chúng em cũng xin gửi lời cảm ơn đến Khoa Công nghệ Thông tin, Trường Đại học Công nghiệp "
          "Thành phố Hồ Chí Minh đã tạo điều kiện học tập, thực hành và nghiên cứu trong suốt quá trình học môn "
          "học. Thông qua đồ án này, nhóm có cơ hội vận dụng các kiến thức về xử lý dữ liệu, cơ sở dữ liệu, mô "
          "hình ngôn ngữ lớn, truy xuất thông tin và xây dựng hệ thống phần mềm vào một bài toán thực tế.")
para(doc, "Trong quá trình thực hiện, do thời gian và kinh nghiệm còn hạn chế, báo cáo và hệ thống không tránh "
          "khỏi những thiếu sót. Nhóm chúng em rất mong nhận được những nhận xét, góp ý từ thầy/cô để có thể "
          "tiếp tục hoàn thiện đề tài và cải thiện năng lực nghiên cứu, phát triển hệ thống trong các học phần "
          "và dự án tiếp theo.")
para(doc, "Nhóm chúng em xin chân thành cảm ơn.")
page_break(doc)

# ===== LỜI CAM ĐOAN =====
center_run(doc, "ĐỒ ÁN ĐƯỢC HOÀN THÀNH", size=16, space_after=2)
center_run(doc, "TẠI TRƯỜNG ĐẠI HỌC CÔNG NGHIỆP TP HỒ CHÍ MINH", size=16, space_after=20)
para(doc, "Chúng tôi xin cam đoan đây là sản phẩm đồ án của riêng nhóm chúng tôi và được sự hướng dẫn của giảng "
          "viên hướng dẫn. Các nội dung nghiên cứu, kết quả trong đề tài này là trung thực và chưa công bố dưới "
          "bất kỳ hình thức nào trước đây. Những số liệu trong các bảng biểu phục vụ cho việc phân tích, nhận "
          "xét, đánh giá được chính nhóm tác giả thu thập từ các nguồn khác nhau có ghi rõ trong phần tài liệu "
          "tham khảo.")
para(doc, "Ngoài ra, trong đồ án còn sử dụng một số nhận xét, đánh giá cũng như số liệu của các tác giả khác, "
          "cơ quan tổ chức khác đều có trích dẫn và chú thích nguồn gốc.")
para(doc, "Nếu phát hiện có bất kỳ sự gian lận nào, nhóm xin hoàn toàn chịu trách nhiệm về nội dung đồ án của "
          "mình. Trường Đại học Công nghiệp TP Hồ Chí Minh không liên quan đến những vi phạm tác quyền, bản "
          "quyền do nhóm gây ra trong quá trình thực hiện (nếu có).")
para(doc, "TP. Hồ Chí Minh, ngày    tháng    năm 2026", align=WD_ALIGN_PARAGRAPH.RIGHT)
para(doc, "Nhóm tác giả", align=WD_ALIGN_PARAGRAPH.RIGHT)
para(doc, "(ký tên và ghi rõ họ tên)", align=WD_ALIGN_PARAGRAPH.RIGHT, italic=True)
para(doc, "Nguyễn Thị Viên          Nguyễn Hữu Phúc", align=WD_ALIGN_PARAGRAPH.RIGHT)
page_break(doc)

# ===== ĐÁNH GIÁ GV =====
h1(doc, "PHẦN ĐÁNH GIÁ CỦA GIẢNG VIÊN")
for _ in range(8):
    para(doc, "." * 110, justify=False)
para(doc, "TP. Hồ Chí Minh, ngày    tháng    năm 2026", align=WD_ALIGN_PARAGRAPH.RIGHT)
para(doc, "(ký và ghi họ tên)", align=WD_ALIGN_PARAGRAPH.RIGHT, italic=True)
page_break(doc)

# ===== TÓM TẮT =====
h1(doc, "TÓM TẮT")
para(doc, "Đề tài xây dựng hệ thống trợ lý nghề nghiệp đa tác tử (Multi-Agent) hỗ trợ phân tích hồ sơ ứng tuyển "
          "(CV), phân tích mô tả công việc (JD), so khớp CV với JD và gợi ý việc làm phù hợp theo ngữ nghĩa. Mục "
          "tiêu của hệ thống là giúp người dùng đánh giá nhanh mức độ phù hợp của hồ sơ, phát hiện kỹ năng còn "
          "thiếu và tìm được các vị trí công việc tương thích thay vì phải tự đọc và đối chiếu thủ công. Bài "
          "toán xuất phát từ nhu cầu khai thác thông tin trong hồ sơ và tin tuyển dụng, vốn có cấu trúc tự do và "
          "đa dạng định dạng (PDF, DOCX, ảnh scan).")
para(doc, "Hệ thống được thiết kế theo hai quy trình chính. Quy trình tiền xử lý tài liệu chịu trách nhiệm "
          "tiếp nhận file, trích xuất văn bản, tự động chuyển sang nhận dạng ký tự quang học (OCR) khi tài liệu "
          "là bản scan, kiểm tra chất lượng văn bản và chuẩn hóa nội dung. Quy trình phân tích đa tác tử chịu "
          "trách nhiệm phân loại ý định của người dùng, điều phối các tác vụ phân tích bằng mô hình ngôn ngữ "
          "lớn, kiểm định kết quả và truyền tiến trình về giao diện theo thời gian thực.")
para(doc, "Phần lõi điều phối được xây dựng bằng LangGraph dưới dạng một đồ thị trạng thái (StateGraph) gồm bốn "
          "nút prepare → produce → validate → finalize, trong đó có cơ chế thử lại có điều kiện khi kết quả "
          "chưa đạt. Việc gợi ý việc làm sử dụng tìm kiếm ngữ nghĩa trên cơ sở dữ liệu vector ChromaDB để truy "
          "xuất các vị trí ứng viên, sau đó dùng mô hình ngôn ngữ lớn để chấm điểm và xếp hạng mức độ phù hợp. "
          "Hệ thống được hiện thực bằng FastAPI, LangGraph, ChromaDB, OpenRouter và giao diện web thuần "
          "(HTML/CSS/JavaScript) có cơ chế streaming Server-Sent Events.")
para(doc, "Kết quả thực nghiệm cho thấy hệ thống thực hiện được đầy đủ luồng nghiệp vụ: tiếp nhận và phân tích "
          "CV/JD, tìm kiếm ngữ nghĩa trên dữ liệu việc làm thực tế thu thập từ VietnamWorks, gợi ý việc làm kèm "
          "lý do và kỹ năng còn thiếu. Bộ kiểm thử tự động gồm 71 ca kiểm thử (offline) đều đạt, xác nhận tính "
          "đúng đắn của các thành phần. Hệ thống cũng được verify chạy thực tế với mô hình ngôn ngữ lớn. Tuy "
          "nhiên hệ thống vẫn còn một số hạn chế như phụ thuộc tốc độ của mô hình miễn phí, bộ dữ liệu việc làm "
          "còn giới hạn và chưa có đánh giá định lượng quy mô lớn. Đây là các hướng cần tiếp tục cải thiện để "
          "đưa hệ thống từ mức prototype sang mức ứng dụng thực tế.")
page_break(doc)

# ===== MỤC LỤC =====
h1(doc, "MỤC LỤC")
para(doc, "Mục lục được sinh tự động. Trong Microsoft Word: chọn tab References → Table of Contents → Update "
          "Field để cập nhật số trang theo các heading.", italic=True)
toc_field = doc.add_paragraph()
run = toc_field.add_run()
fld1 = OxmlElement("w:fldSimple"); fld1.set(qn("w:instr"), r'TOC \o "1-3" \h \z \u')
run._r.addprevious(fld1)
page_break(doc)

# ===== DANH MỤC HÌNH =====
h1(doc, "DANH MỤC CÁC HÌNH VẼ")
for t in ["Hình 1. Kiến trúc tổng quát của hệ thống Trợ lý nghề nghiệp",
          "Hình 2. Luồng xử lý tiền xử lý tài liệu và OCR fallback",
          "Hình 3. Đồ thị trạng thái LangGraph (prepare → produce → validate → finalize)",
          "Hình 4. Luồng phân loại ý định và điều phối tác vụ chat",
          "Hình 5. Giao diện hai cột: khung chat và bảng việc làm",
          "Hình 6. Luồng streaming SSE: hiện việc trước, chấm điểm sau"]:
    para(doc, t, justify=False)
page_break(doc)

# ===== DANH MỤC BẢNG =====
h1(doc, "DANH MỤC CÁC BẢNG")
for t in ["Bảng 1. Yêu cầu chức năng của hệ thống",
          "Bảng 2. Yêu cầu phi chức năng của hệ thống",
          "Bảng 3. So sánh các phương pháp phân tích CV và gợi ý việc làm",
          "Bảng 4. Công nghệ sử dụng trong hệ thống",
          "Bảng 5. Danh sách API endpoint chính",
          "Bảng 6. Kết quả kiểm thử và thực nghiệm"]:
    para(doc, t, justify=False)
page_break(doc)

# ===== KÝ HIỆU & VIẾT TẮT =====
center_run(doc, "DANH MỤC KÍ HIỆU VÀ CHỮ VIẾT TẮT", size=16, space_after=10)
center_run(doc, "CÁC CHỮ VIẾT TẮT", size=14, space_after=6)
make_table(doc, ["Viết tắt", "Diễn giải"], [
    ["AI", "Artificial Intelligence – Trí tuệ nhân tạo"],
    ["LLM", "Large Language Model – Mô hình ngôn ngữ lớn"],
    ["CV", "Curriculum Vitae – Hồ sơ ứng tuyển"],
    ["JD", "Job Description – Mô tả công việc"],
    ["ATS", "Applicant Tracking System – Hệ thống sàng lọc hồ sơ"],
    ["RAG", "Retrieval-Augmented Generation – Sinh tăng cường bằng truy xuất"],
    ["OCR", "Optical Character Recognition – Nhận dạng ký tự quang học"],
    ["SSE", "Server-Sent Events – Cơ chế đẩy sự kiện từ máy chủ"],
    ["API", "Application Programming Interface – Giao diện lập trình ứng dụng"],
    ["ONNX", "Open Neural Network Exchange – Định dạng mô hình mở"],
    ["JSON", "JavaScript Object Notation – Định dạng dữ liệu trao đổi"],
    ["Top-K", "Số lượng kết quả gần nhất lấy ra khi tìm kiếm vector"],
])
page_break(doc)

# =======================================================================
# CHƯƠNG 1
# =======================================================================
h1(doc, "CHƯƠNG 1: GIỚI THIỆU VỀ BÀI TOÁN")
h2(doc, "1.1 Giới thiệu về bài toán")
para(doc, "Trong quá trình tìm việc và tuyển dụng, hồ sơ ứng tuyển (CV) và mô tả công việc (JD) là hai loại tài "
          "liệu trung tâm. Ứng viên cần biết hồ sơ của mình mạnh, yếu ở đâu, còn thiếu kỹ năng gì và phù hợp "
          "với những vị trí nào. Tuy nhiên việc tự đọc, đối chiếu CV với hàng loạt tin tuyển dụng là công việc "
          "tốn thời gian, dễ bỏ sót và mang tính chủ quan. Mặt khác, CV và JD thường có cấu trúc tự do, đa dạng "
          "định dạng (PDF, DOCX, thậm chí ảnh scan), khiến việc trích xuất và phân tích tự động trở nên khó "
          "khăn nếu chỉ dùng các phương pháp xử lý văn bản thông thường.")
para(doc, "Bài toán đặt ra là xây dựng một hệ thống cho phép người dùng tải lên CV hoặc dán nội dung CV/JD, sau "
          "đó hệ thống tự động phân tích và đưa ra đánh giá: điểm phù hợp với hệ thống sàng lọc hồ sơ (ATS), "
          "các kỹ năng nổi bật, kỹ năng còn thiếu, gợi ý cải thiện, và đặc biệt là danh sách việc làm phù hợp "
          "được xếp hạng theo ngữ nghĩa. Hệ thống cần hiểu được ý định của người dùng từ ngôn ngữ tự nhiên và "
          "tự điều phối tới đúng tác vụ tương ứng.")
para(doc, "Về bản chất, đây là bài toán phân tích tài liệu kết hợp truy xuất ngữ nghĩa và sinh ngôn ngữ. Hệ "
          "thống không chỉ gọi một mô hình ngôn ngữ lớn để trả lời, mà tổ chức mô hình như một thành phần trong "
          "một pipeline lớn hơn, bao gồm bộ phân tích tài liệu, bộ tạo embedding, cơ sở dữ liệu vector, tầng "
          "điều phối đa tác tử và giao diện người dùng. Đây là cách tiếp cận phù hợp với định hướng xây dựng các "
          "hệ thống AI ứng dụng hiện đại.")
h2(doc, "1.2 Ý nghĩa của bài toán")
para(doc, "Về mặt thực tiễn, hệ thống giúp ứng viên rút ngắn thời gian đánh giá hồ sơ và tìm việc. Thay vì đọc "
          "thủ công, người dùng có thể hỏi trực tiếp: “Phân tích CV này giúp tôi”, “Tìm việc phù hợp với hồ sơ "
          "của tôi”, hoặc “So khớp CV của tôi với JD này”. Hệ thống trả về kết quả có cấu trúc, kèm lý do và "
          "nguồn việc làm để người dùng kiểm chứng.")
para(doc, "Về mặt kỹ thuật, bài toán thể hiện đầy đủ quy trình xây dựng một hệ thống AI ứng dụng có tích hợp dữ "
          "liệu ngoài: từ thu thập dữ liệu việc làm bằng crawler, tiền xử lý tài liệu và OCR, tạo embedding, "
          "lưu trữ và truy vấn vector, điều phối nhiều tác tử bằng đồ thị trạng thái, kiểm định kết quả, cho "
          "đến truyền tiến trình theo thời gian thực về giao diện. Đây là một bài toán phù hợp với hướng AI "
          "Engineering vì có đầy đủ các thành phần từ dữ liệu, mô hình, hệ thống backend đến giao diện.")
para(doc, "Về mặt hệ thống, đề tài đề cao nguyên tắc tổ chức mã nguồn mô-đun và tách bạch trách nhiệm: tầng gọi "
          "mô hình ngôn ngữ lớn được giữ ở mức mỏng, toàn bộ logic nghiệp vụ tập trung trong đồ thị LangGraph, "
          "embedding chỉ phục vụ truy xuất còn mọi suy luận và chấm điểm do mô hình ngôn ngữ lớn đảm nhiệm. "
          "Cách tổ chức này giúp hệ thống dễ bảo trì, dễ kiểm thử và dễ mở rộng.")
page_break(doc)

# =======================================================================
# CHƯƠNG 2
# =======================================================================
h1(doc, "CHƯƠNG 2: PHÂN TÍCH YÊU CẦU CỦA BÀI TOÁN")
h2(doc, "2.1 Yêu cầu của bài toán")
para(doc, "Hệ thống cần đáp ứng hai nhóm yêu cầu: yêu cầu chức năng và yêu cầu phi chức năng.")
caption(doc, "Bảng 1. Yêu cầu chức năng của hệ thống")
make_table(doc, ["Mã", "Yêu cầu", "Mô tả cụ thể"], [
    ["F1", "Tải lên tài liệu", "Người dùng tải lên CV/JD ở định dạng PDF, DOCX hoặc ảnh, hoặc dán trực tiếp nội dung văn bản."],
    ["F2", "Kiểm tra & tiền xử lý", "Hệ thống kiểm tra định dạng, kích thước file, trích xuất văn bản và đánh giá chất lượng."],
    ["F3", "OCR fallback", "Khi tài liệu là bản scan/ảnh hoặc văn bản trích xuất kém, hệ thống tự chuyển sang OCR (tesseract)."],
    ["F4", "Phân tích CV", "Đánh giá CV: điểm ATS, cấp độ, kỹ năng chính, điểm mạnh, điểm yếu, kỹ năng thiếu, gợi ý."],
    ["F5", "Phân tích JD", "Trích xuất kỹ năng yêu cầu, công nghệ, trách nhiệm, yêu cầu ẩn và đánh giá độ khó."],
    ["F6", "So khớp CV ↔ JD", "Tính điểm phù hợp giữa một CV và một JD, chỉ ra kỹ năng khớp và còn thiếu."],
    ["F7", "Tìm việc theo ngữ nghĩa", "Truy xuất các vị trí việc làm gần nhất theo nghĩa và xếp hạng mức độ phù hợp."],
    ["F8", "Phân loại ý định (router)", "Tự xác định người dùng muốn phân tích CV, JD, tìm việc, so khớp hay chỉ trò chuyện."],
    ["F9", "Thu thập dữ liệu việc làm", "Crawl tin tuyển dụng từ VietnamWorks và lập chỉ mục vào cơ sở dữ liệu vector."],
    ["F10", "Kiểm định kết quả", "Một tác tử kiểm định phát hiện thông tin bịa, mâu thuẫn, thiếu trường và đánh giá độ tin cậy."],
    ["F11", "Streaming tiến trình", "Đẩy từng bước xử lý về giao diện theo thời gian thực để giảm cảm giác chờ."],
    ["F12", "Đăng nhập quản trị", "Xác thực một tài khoản quản trị bằng phiên đăng nhập trước khi dùng các chức năng."],
    ["F13", "Lưu lịch sử", "Lưu lại các lần phân tích CV/JD/so khớp vào SQLite để xem lại."],
])
caption(doc, "Bảng 2. Yêu cầu phi chức năng của hệ thống")
make_table(doc, ["Nhóm yêu cầu", "Mô tả"], [
    ["Độ chính xác", "Kết quả phân tích bám sát nội dung tài liệu, hạn chế bịa thông tin; có tác tử kiểm định."],
    ["Khả năng kiểm chứng", "Kết quả tìm việc kèm nguồn (đường dẫn tin tuyển dụng) và lý do để người dùng kiểm tra lại."],
    ["Khả năng mở rộng", "Các tham số như Top-K, số việc chấm điểm, model, nhà cung cấp embedding đều cấu hình qua .env."],
    ["Trải nghiệm người dùng", "Giao diện phản hồi rõ trạng thái xử lý; streaming hiển thị tiến trình theo thời gian thực."],
    ["Hiệu năng", "Giới hạn số việc đưa vào mô hình ngôn ngữ lớn; hiện kết quả truy xuất sớm trước khi chấm điểm."],
    ["Bảo mật", "API key chỉ dùng phía máy chủ; không ghi log dữ liệu nhạy cảm; không lộ stack trace ra client."],
    ["Khả năng đánh giá", "Có bộ kiểm thử tự động cho parser, embedding, router, agent, API và luồng end-to-end."],
    ["Khả năng bảo trì", "Mã nguồn tách rõ các tầng: api, agents (graph/router/orchestrator), parsers, embeddings, crawlers."],
])
h2(doc, "2.2 Các phương pháp giải quyết bài toán")
para(doc, "Bài toán phân tích CV/JD và gợi ý việc làm có thể tiếp cận theo nhiều hướng, mỗi hướng có ưu nhược "
          "điểm khác nhau tùy theo độ phức tạp tài liệu, yêu cầu suy luận và khả năng mở rộng dữ liệu.")
para(doc, "Phương pháp thứ nhất là so khớp từ khóa. Hệ thống trích xuất kỹ năng từ CV và JD rồi đối chiếu theo "
          "danh sách từ khóa. Ưu điểm là nhanh, dễ triển khai, không cần mô hình ngôn ngữ lớn. Tuy nhiên phương "
          "pháp này không hiểu được các cách diễn đạt khác nhau của cùng một kỹ năng, không suy luận được mức "
          "độ phù hợp tổng thể và dễ bỏ sót khi từ ngữ trong CV và tin tuyển dụng không trùng nhau.")
para(doc, "Phương pháp thứ hai là đưa toàn bộ CV và danh sách việc làm vào mô hình ngôn ngữ lớn trong một lần "
          "gọi. Cách này hoạt động với dữ liệu nhỏ nhưng gặp giới hạn cửa sổ ngữ cảnh, chi phí cao và thời gian "
          "phản hồi lâu khi số lượng việc làm tăng, đồng thời khó kiểm soát phần dữ liệu nào đã được mô hình sử "
          "dụng.")
para(doc, "Phương pháp thứ ba là huấn luyện lại (fine-tune) mô hình trên dữ liệu việc làm. Cách này phù hợp khi "
          "miền tri thức cố định, nhưng với dữ liệu việc làm thay đổi liên tục theo từng lần crawl thì chi phí "
          "huấn luyện lại lớn và kém linh hoạt.")
para(doc, "Phương pháp thứ tư là kết hợp tìm kiếm ngữ nghĩa với sinh ngôn ngữ (theo hướng RAG) và điều phối "
          "bằng nhiều tác tử. Dữ liệu việc làm được biểu diễn thành vector embedding và lưu trong cơ sở dữ liệu "
          "vector; khi cần gợi ý, hệ thống truy xuất các việc gần nhất theo nghĩa rồi dùng mô hình ngôn ngữ lớn "
          "để chấm điểm và giải thích. Hướng này cho phép thêm/bớt dữ liệu việc làm mà không cần huấn luyện "
          "lại, đồng thời cung cấp nguồn tham chiếu để kiểm chứng.")
caption(doc, "Bảng 3. So sánh các phương pháp phân tích CV và gợi ý việc làm")
make_table(doc, ["Phương pháp", "Ưu điểm", "Hạn chế"], [
    ["So khớp từ khóa", "Nhanh, đơn giản, không cần LLM", "Không hiểu ngữ nghĩa, dễ bỏ sót, không suy luận"],
    ["Nhồi toàn bộ vào LLM", "Triển khai nhanh với dữ liệu nhỏ", "Vượt cửa sổ ngữ cảnh, chậm, chi phí cao"],
    ["Fine-tune mô hình", "Phù hợp miền tri thức cố định", "Tốn chi phí huấn luyện lại, kém linh hoạt"],
    ["Tìm kiếm ngữ nghĩa + đa tác tử", "Linh hoạt, có nguồn, dễ mở rộng dữ liệu", "Cần hạ tầng vector và điều phối phức tạp hơn"],
])
h2(doc, "2.3 Phương pháp đề xuất giải quyết bài toán")
para(doc, "Phương pháp đề xuất của nhóm là xây dựng hệ thống trợ lý nghề nghiệp theo kiến trúc đa tác tử "
          "(Multi-Agent) kết hợp tìm kiếm ngữ nghĩa. Trong phạm vi đồ án, Multi-Agent được hiểu là cách tổ chức "
          "hệ thống thành nhiều thành phần xử lý chuyên trách, mỗi thành phần đảm nhiệm một vai trò trong "
          "pipeline tổng thể và phối hợp theo một luồng xử lý có trạng thái.")
para(doc, "Mỗi tác tử trong hệ thống được hiện thực như một nút (node) trong đồ thị LangGraph, mà về bản chất "
          "là một lần gọi mô hình ngôn ngữ lớn với prompt chuyên biệt và lược đồ đầu ra ràng buộc bằng "
          "Pydantic. Hệ thống gồm các tác tử: tác tử phân loại ý định (router), tác tử phân tích CV, tác tử "
          "phân tích JD, tác tử so khớp CV–JD, tác tử gợi ý việc làm và tác tử kiểm định. Cách tổ chức này giúp "
          "hệ thống có tính mô-đun cao: khi cần đổi bộ phân tích tài liệu chỉ chỉnh ở tầng parser; khi cần cải "
          "thiện chất lượng gợi ý chỉ tối ưu bước truy xuất và chấm điểm; việc tổ chức bằng đồ thị giúp dễ quan "
          "sát trạng thái, dễ kiểm thử từng bước và dễ mở rộng.")
page_break(doc)

# =======================================================================
# CHƯƠNG 3
# =======================================================================
h1(doc, "CHƯƠNG 3: PHƯƠNG PHÁP ĐỀ XUẤT")
h2(doc, "3.1 Mô hình tổng quát")
para(doc, "Hệ thống được thiết kế theo kiến trúc nhiều tầng, gồm tầng giao diện người dùng, tầng API, tầng "
          "điều phối đa tác tử, tầng mô hình và tầng dữ liệu.")
para(doc, "Tầng giao diện người dùng là một ứng dụng web thuần (HTML/CSS/JavaScript) bố cục hai cột: khung chat "
          "bên trái để người dùng nhắn tin và đính kèm tài liệu, bảng việc làm bên phải để hiển thị kết quả gợi "
          "ý. Tầng API được xây dựng bằng FastAPI, tiếp nhận yêu cầu, xác thực phiên đăng nhập, đọc và tiền xử "
          "lý tài liệu rồi chuyển tới tầng điều phối. Tầng điều phối là phần lõi của hệ thống, được xây dựng "
          "bằng LangGraph dưới dạng một đồ thị trạng thái và một bộ định tuyến ý định. Tầng mô hình gồm mô hình "
          "ngôn ngữ lớn (qua OpenRouter) cho phân tích/chấm điểm và mô hình embedding (ONNX MiniLM) cho truy "
          "xuất. Tầng dữ liệu gồm cơ sở dữ liệu vector ChromaDB lưu embedding việc làm và cơ sở dữ liệu SQLite "
          "lưu lịch sử phân tích.")
caption(doc, "Hình 1. Kiến trúc tổng quát của hệ thống Trợ lý nghề nghiệp")
para(doc, "[Chèn sơ đồ kiến trúc tổng quát: Giao diện Web → FastAPI → (Router + LangGraph StateGraph) → "
          "LLM/Embedding → ChromaDB/SQLite].", italic=True)
para(doc, "Một nguyên tắc thiết kế quan trọng là “LLM-first nhưng tầng gọi mỏng”: lớp gọi mô hình ngôn ngữ lớn "
          "chỉ chịu trách nhiệm gửi yêu cầu, xoay vòng nhiều API key để tránh giới hạn tần suất và tự đổi sang "
          "mô hình dự phòng khi gặp lỗi; còn toàn bộ logic nghiệp vụ nằm trong đồ thị LangGraph. Embedding chỉ "
          "dùng cho truy xuất Top-K, mọi suy luận và chấm điểm đều do mô hình ngôn ngữ lớn đảm nhiệm.")

h2(doc, "3.2 Đặc trưng của mô hình đề xuất")
h3(doc, "3.2.1 Tiền xử lý tài liệu và OCR fallback")
para(doc, "Thành phần tiền xử lý chịu trách nhiệm chuyển CV/JD ở nhiều định dạng thành văn bản chuẩn hóa. Với "
          "file PDF, hệ thống trích xuất văn bản trực tiếp bằng pypdf/pymupdf, sau đó đánh giá chất lượng văn "
          "bản theo các tiêu chí: độ dài, số từ, tỷ lệ ký tự chữ và sự xuất hiện của các từ khóa cơ bản. Nếu "
          "chất lượng không đạt — thường gặp với PDF dạng scan — hệ thống tự động chuyển sang OCR bằng "
          "tesseract (hỗ trợ tiếng Việt và tiếng Anh) để đọc nội dung từ ảnh. Với file DOCX, hệ thống dùng "
          "python-docx; với ảnh, hệ thống đưa thẳng qua OCR. Nếu OCR không trích được nội dung, hệ thống trả về "
          "lỗi có cấu trúc thay vì để chương trình dừng đột ngột.")
caption(doc, "Hình 2. Luồng xử lý tiền xử lý tài liệu và OCR fallback")
para(doc, "[Chèn sơ đồ: File → Trích xuất text → Kiểm tra chất lượng → (đạt) trả text / (không đạt) OCR → "
          "(OCR đạt) trả text / (thất bại) lỗi có cấu trúc].", italic=True)

h3(doc, "3.2.2 Đồ thị trạng thái LangGraph (lõi điều phối)")
para(doc, "Phần lõi của hệ thống là một đồ thị trạng thái (StateGraph) gồm bốn nút, thực thi tuần tự với một "
          "cạnh điều kiện cho phép thử lại:")
bullet(doc, "Nút prepare: chuẩn bị ngữ cảnh cho tác vụ. Riêng với tác vụ gợi ý việc làm, nút này gọi tìm kiếm "
            "ngữ nghĩa để lấy danh sách việc làm ứng viên (Top-K).")
bullet(doc, "Nút produce: là tác tử thực thi, gọi mô hình ngôn ngữ lớn theo từng tác vụ (phân tích CV, phân "
            "tích JD, so khớp CV–JD, gợi ý việc làm) và ràng buộc đầu ra theo lược đồ Pydantic.")
bullet(doc, "Nút validate: là tác tử kiểm định, dùng mô hình ngôn ngữ lớn để phát hiện thông tin bịa, mâu "
            "thuẫn, thiếu trường quan trọng và đánh giá độ tin cậy của kết quả.")
bullet(doc, "Nút finalize: tổng hợp kết quả và quyết định trạng thái cuối (ok, ok_unvalidated, best_effort, "
            "no_candidates).")
para(doc, "Cạnh điều kiện sau nút validate cho phép quay lại nút produce để thử lại khi kết quả chưa đạt, tối "
          "đa theo số lần cấu hình. Nhờ cơ chế này, hệ thống vẫn trả về kết quả nỗ lực tốt nhất kèm cảnh báo "
          "thay vì thất bại hoàn toàn khi mô hình ngôn ngữ lớn trả lời chưa chuẩn.")
caption(doc, "Hình 3. Đồ thị trạng thái LangGraph (prepare → produce → validate → finalize)")
para(doc, "[Chèn sơ đồ: START → prepare → produce → validate → (đạt/hết lượt) finalize → END; "
          "(chưa đạt & còn lượt) validate → produce].", italic=True)

h3(doc, "3.2.3 Bộ định tuyến ý định và điều phối chat")
para(doc, "Trên đầu vào là một bộ định tuyến ý định (router): mỗi tin nhắn của người dùng (kèm thông tin có "
          "đính kèm tài liệu hay không) được mô hình ngôn ngữ lớn phân loại thành một trong năm nhóm: phân "
          "tích CV, phân tích JD, gợi ý việc làm, so khớp CV–JD hoặc trò chuyện. Sau khi xác định tác vụ, bộ "
          "điều phối còn thực hiện hậu kiểm: nếu người dùng nhắc tới “CV của tôi” nhưng chưa đính kèm CV, hệ "
          "thống báo thiếu CV thay vì chạy nhầm.")
caption(doc, "Hình 4. Luồng phân loại ý định và điều phối tác vụ chat")
para(doc, "[Chèn sơ đồ: Tin nhắn + file → Router (LLM) → {CV / JD / tìm việc / so khớp / trò chuyện} → "
          "kiểm tra thiếu CV → chạy đồ thị tương ứng].", italic=True)

h3(doc, "3.2.4 Gợi ý việc làm: hiện trước, chấm sau")
para(doc, "Để cải thiện trải nghiệm khi gợi ý việc làm, hệ thống tách hai bước. Trước hết, tìm kiếm ngữ nghĩa "
          "trên ChromaDB trả về một số lượng lớn việc làm ứng viên (mặc định 15) và đẩy ngay danh sách này về "
          "giao diện. Sau đó, mô hình ngôn ngữ lớn chỉ chấm điểm kỹ một số ít việc phù hợp nhất (mặc định 3) "
          "rồi cập nhật để làm nổi bật. Nhờ vậy người dùng nhìn thấy kết quả gần như tức thì thay vì phải chờ "
          "toàn bộ quá trình chấm điểm hoàn tất.")
caption(doc, "Hình 5. Giao diện hai cột: khung chat và bảng việc làm")
para(doc, "[Chèn ảnh chụp giao diện hai cột].", italic=True)
caption(doc, "Hình 6. Luồng streaming SSE: hiện việc trước, chấm điểm sau")
para(doc, "[Chèn sơ đồ chuỗi sự kiện SSE: step → candidates (hiện việc) → step (đang chấm) → result (nổi bật)].",
     italic=True)
page_break(doc)

# =======================================================================
# CHƯƠNG 4
# =======================================================================
h1(doc, "CHƯƠNG 4: THỰC NGHIỆM")
h2(doc, "4.1 Dữ liệu")
para(doc, "Dữ liệu việc làm được thu thập tự động (crawl) từ trang tuyển dụng VietnamWorks thông qua API trả "
          "về JSON. Mỗi tin tuyển dụng sau khi chuẩn hóa gồm các trường: mã việc làm (sinh từ hàm băm của "
          "đường dẫn để bảo đảm tính duy nhất), nguồn, tiêu đề, công ty, địa điểm, mức lương, cấp bậc, kinh "
          "nghiệm, kỹ năng và đường dẫn. Trong thực nghiệm, hệ thống thu thập và lập chỉ mục 50 tin tuyển dụng "
          "mẫu. Dữ liệu CV/JD đầu vào do người dùng cung cấp dưới dạng file PDF/DOCX/ảnh hoặc văn bản dán trực "
          "tiếp.")
para(doc, "Mỗi tin tuyển dụng được biểu diễn thành một đoạn văn bản gộp (tiêu đề, công ty, địa điểm, cấp bậc, "
          "kinh nghiệm, kỹ năng, lương) rồi chuyển thành vector embedding 384 chiều bằng mô hình ONNX "
          "all-MiniLM-L6-v2 và lưu vào ChromaDB với độ đo cosine. Việc lập chỉ mục là idempotent theo mã việc "
          "làm, tránh trùng lặp khi nạp lại.")
h2(doc, "4.2 Xử lý dữ liệu")
para(doc, "Quy trình xử lý dữ liệu gồm các bước chính:")
numbered(doc, "Người dùng tải CV/JD từ giao diện hoặc dán nội dung văn bản.")
numbered(doc, "Backend kiểm tra định dạng, kích thước và đọc nội dung file.")
numbered(doc, "Trích xuất văn bản; nếu chất lượng kém thì tự động chuyển sang OCR (tesseract).")
numbered(doc, "Bộ định tuyến ý định phân loại yêu cầu của người dùng.")
numbered(doc, "Đồ thị LangGraph thực thi tác vụ tương ứng (chuẩn bị → sinh kết quả → kiểm định → tổng hợp).")
numbered(doc, "Với tác vụ gợi ý việc làm: tìm kiếm ngữ nghĩa trên ChromaDB lấy Top-K việc, mô hình ngôn ngữ "
              "lớn chấm điểm và xếp hạng.")
numbered(doc, "Lưu kết quả phân tích vào SQLite và truyền tiến trình về giao diện theo thời gian thực.")
h2(doc, "4.3 Công nghệ sử dụng")
caption(doc, "Bảng 4. Công nghệ sử dụng trong hệ thống")
make_table(doc, ["Nhóm", "Công nghệ", "Vai trò"], [
    ["Backend / API", "Python 3.12, FastAPI, Uvicorn", "Xây dựng API, middleware, xử lý request"],
    ["Điều phối đa tác tử", "LangGraph", "Đồ thị trạng thái: prepare → produce → validate → finalize"],
    ["Mô hình ngôn ngữ lớn", "OpenRouter (GLM-4.5-air và fallback)", "Phân loại ý định, phân tích, chấm điểm, kiểm định"],
    ["Embedding", "ONNX all-MiniLM-L6-v2 (384 chiều)", "Tạo vector biểu diễn việc làm và truy vấn"],
    ["CSDL vector", "ChromaDB (persistent, cosine)", "Lưu trữ và tìm kiếm ngữ nghĩa việc làm"],
    ["CSDL quan hệ", "SQLite", "Lưu lịch sử phân tích CV/JD/so khớp"],
    ["Tiền xử lý / OCR", "pypdf, pymupdf, python-docx, pytesseract", "Trích xuất văn bản và OCR tài liệu scan"],
    ["Thu thập dữ liệu", "requests, BeautifulSoup4", "Crawl tin tuyển dụng VietnamWorks"],
    ["Giao diện", "HTML, CSS, JavaScript thuần", "Giao diện chat hai cột, không cần build"],
    ["Streaming", "Server-Sent Events (SSE)", "Đẩy tiến trình theo thời gian thực về giao diện"],
    ["Kiểm thử", "pytest", "Kiểm thử đơn vị, tích hợp và end-to-end"],
])
caption(doc, "Bảng 5. Danh sách API endpoint chính")
make_table(doc, ["Phương thức", "Endpoint", "Chức năng"], [
    ["GET", "/health", "Trạng thái hệ thống (số key, embedder, số việc đã nạp)"],
    ["POST", "/auth/login", "Đăng nhập quản trị, cấp phiên"],
    ["POST", "/chat/stream", "Trợ lý chat: định tuyến ý định + streaming SSE"],
    ["POST", "/cv/analyze", "Phân tích CV"],
    ["POST", "/jd/analyze", "Phân tích JD"],
    ["POST", "/cv/compare-jd", "So khớp CV với JD"],
    ["POST", "/jobs/match-cv", "Gợi ý việc làm theo CV"],
    ["POST", "/jobs/search", "Tìm kiếm ngữ nghĩa việc làm"],
    ["POST", "/jobs/refresh", "Crawl và lập chỉ mục việc làm mới"],
    ["GET", "/history, /history/{id}", "Xem lịch sử phân tích"],
])
h2(doc, "4.4 Cách đánh giá")
para(doc, "Hệ thống được đánh giá theo hai khía cạnh: tính đúng đắn của các thành phần (qua kiểm thử tự động) "
          "và khả năng hoạt động end-to-end (qua chạy thực tế với mô hình ngôn ngữ lớn).")
para(doc, "Về kiểm thử tự động, nhóm xây dựng bộ kiểm thử bằng pytest gồm 12 tệp kiểm thử, bao phủ: tiền xử lý "
          "và OCR fallback, đánh giá chất lượng văn bản, embedding và tìm kiếm vector, bộ định tuyến ý định, "
          "các tác tử trong đồ thị, tầng API, xác thực, lịch sử, luồng chat streaming và kiểm tra thiếu CV. "
          "Các ca kiểm thử dùng đối tượng giả lập (FakeLLM, FakeJobService) để chạy offline, không tốn chi phí "
          "gọi mô hình và không phụ thuộc mạng.")
para(doc, "Về tìm kiếm ngữ nghĩa, nhóm kiểm tra định tính: với truy vấn liên quan AI/Dữ liệu, hệ thống trả về "
          "đúng các vị trí AI Engineer, Data Scientist, Data Engineer ở các thứ hạng đầu, cho thấy embedding "
          "nắm bắt được ngữ nghĩa dù từ ngữ truy vấn không trùng khớp tuyệt đối với tiêu đề việc làm. Về luồng "
          "streaming, nhóm kiểm tra thứ tự sự kiện gửi về giao diện để bảo đảm danh sách việc làm được hiển thị "
          "trước khi mô hình ngôn ngữ lớn hoàn tất chấm điểm.")
h2(doc, "4.5 Kết quả đạt được")
para(doc, "Hệ thống đã hiện thực đầy đủ luồng nghiệp vụ của một trợ lý nghề nghiệp: tiếp nhận và tiền xử lý "
          "CV/JD (kèm OCR fallback), phân loại ý định người dùng, phân tích CV (điểm ATS, kỹ năng, điểm "
          "mạnh/yếu), phân tích JD, so khớp CV–JD, và gợi ý việc làm theo ngữ nghĩa kèm lý do và nguồn tham "
          "chiếu. Toàn bộ tiến trình được truyền về giao diện theo thời gian thực.")
caption(doc, "Bảng 6. Kết quả kiểm thử và thực nghiệm")
make_table(doc, ["Hạng mục", "Kết quả", "Ghi chú"], [
    ["Kiểm thử tự động (offline)", "71 đạt / 4 bỏ qua", "4 ca bỏ qua là e2e cần khóa LLM thật và ca OCR có điều kiện"],
    ["Số tệp kiểm thử", "12 tệp", "Bao phủ parser, embedding, router, agent, API, auth, history, chat"],
    ["Phân tích CV (LLM thật)", "Đạt (status = ok)", "Điểm ATS, cấp độ, kỹ năng; kiểm định valid, độ tin cậy ~0.9"],
    ["Tìm kiếm ngữ nghĩa", "Đúng nhóm ngành", "Truy vấn AI/Data trả đúng việc AI/Data ở thứ hạng đầu"],
    ["Streaming SSE", "Đúng thứ tự", "Danh sách việc hiện trước, kết quả chấm điểm cập nhật sau"],
    ["Dữ liệu việc làm", "50 tin (VietnamWorks)", "Lập chỉ mục vào ChromaDB, idempotent theo mã việc làm"],
])
para(doc, "Về trải nghiệm, cơ chế “hiện việc trước, chấm điểm sau” giúp giảm đáng kể cảm giác chờ: thay vì đợi "
          "toàn bộ quá trình chấm điểm của mô hình ngôn ngữ lớn (vốn chậm với mô hình miễn phí), người dùng "
          "thấy danh sách việc làm gần như ngay lập tức, sau đó các vị trí phù hợp nhất được làm nổi bật dần. "
          "Việc giảm số việc đưa vào chấm điểm cũng rút ngắn thời gian phản hồi.")
para(doc, "Tuy nhiên, hệ thống vẫn còn một số hạn chế. Thời gian phản hồi của các tác vụ suy luận phụ thuộc vào "
          "tốc độ của mô hình ngôn ngữ lớn miễn phí trên OpenRouter, đôi khi bị giới hạn tần suất. Bộ dữ liệu "
          "việc làm và bộ đánh giá còn nhỏ, chủ yếu dùng để kiểm tra khả năng hoạt động của pipeline. Hệ thống "
          "hiện chỉ hỗ trợ một tài khoản quản trị và chưa phân tách dữ liệu theo nhiều người dùng.")
page_break(doc)

# =======================================================================
# CHƯƠNG 5
# =======================================================================
h1(doc, "CHƯƠNG 5: KẾT LUẬN")
h2(doc, "5.1 Kết luận")
para(doc, "Đề tài đã xây dựng được hệ thống trợ lý nghề nghiệp đa tác tử cho phép phân tích CV, phân tích JD, "
          "so khớp CV–JD và gợi ý việc làm theo ngữ nghĩa. Pipeline xử lý gồm các bước: tiếp nhận và tiền xử lý "
          "tài liệu (kèm OCR fallback), phân loại ý định, điều phối tác vụ bằng đồ thị LangGraph "
          "(prepare → produce → validate → finalize), tìm kiếm ngữ nghĩa trên ChromaDB, chấm điểm và xếp hạng "
          "bằng mô hình ngôn ngữ lớn, kiểm định kết quả và truyền tiến trình theo thời gian thực.")
para(doc, "Về mặt kiến trúc, hệ thống được tổ chức thành các thành phần có trách nhiệm rõ ràng và tách bạch: "
          "tầng gọi mô hình ngôn ngữ lớn giữ ở mức mỏng, logic nghiệp vụ tập trung trong đồ thị, embedding chỉ "
          "phục vụ truy xuất. Cách tổ chức này giúp hệ thống dễ bảo trì, dễ kiểm thử (71 ca kiểm thử tự động "
          "đạt) và dễ mở rộng. Hệ thống cũng được verify chạy thực tế với mô hình ngôn ngữ lớn và dữ liệu việc "
          "làm thật.")
para(doc, "Kết quả thực nghiệm cho thấy hệ thống hoạt động đúng theo thiết kế, tìm kiếm ngữ nghĩa trả về đúng "
          "nhóm ngành, và cơ chế streaming “hiện trước, chấm sau” cải thiện rõ rệt trải nghiệm chờ đợi. Tuy "
          "vậy, hệ thống vẫn ở mức prototype và còn các hạn chế về tốc độ mô hình miễn phí, quy mô dữ liệu và "
          "phạm vi đánh giá.")
h2(doc, "5.2 Hướng phát triển")
para(doc, "Trong tương lai, hệ thống có thể được phát triển theo các hướng sau:")
numbered(doc, "Bổ sung xác thực và phân quyền nhiều người dùng để mỗi người chỉ truy cập dữ liệu của mình.")
numbered(doc, "Thay mô hình ngôn ngữ lớn miễn phí bằng mô hình trả phí hoặc mô hình tự triển khai để tăng tốc "
              "độ và độ ổn định.")
numbered(doc, "Mở rộng nguồn dữ liệu việc làm và bổ sung crawler chịu được các trang chống bot hoặc render bằng "
              "JavaScript.")
numbered(doc, "Nâng cấp embedding lên mô hình mạnh hơn (ví dụ BGE/E5) để cải thiện chất lượng truy xuất ngữ "
              "nghĩa, đặc biệt với tiếng Việt.")
numbered(doc, "Xây dựng bộ đánh giá định lượng quy mô lớn cho chất lượng phân tích và gợi ý việc làm.")
numbered(doc, "Bổ sung kiểm thử tự động đầy đủ và quy trình CI để bảo đảm hệ thống ổn định khi thay đổi mô "
              "hình, prompt hoặc cấu hình.")
page_break(doc)

# =======================================================================
# TÀI LIỆU THAM KHẢO
# =======================================================================
h1(doc, "TÀI LIỆU THAM KHẢO")
refs = [
    "Lewis, P., Perez, E., Piktus, A., et al. (2020). Retrieval-Augmented Generation for Knowledge-Intensive "
    "NLP Tasks. Advances in Neural Information Processing Systems.",
    "Vaswani, A., Shazeer, N., Parmar, N., et al. (2017). Attention Is All You Need. Advances in Neural "
    "Information Processing Systems.",
    "Reimers, N., & Gurevych, I. (2019). Sentence-BERT: Sentence Embeddings using Siamese BERT-Networks. "
    "Proceedings of EMNLP-IJCNLP.",
    "Wang, L., Yang, N., Huang, X., et al. (2022). Text Embeddings by Weakly-Supervised Contrastive "
    "Pre-training (E5). arXiv preprint arXiv:2212.03533.",
    "LangChain. (2026). LangGraph Documentation. https://langchain-ai.github.io/langgraph/",
    "Chroma. (2026). ChromaDB Documentation. https://docs.trychroma.com/",
    "FastAPI. (2026). FastAPI Documentation. https://fastapi.tiangolo.com/",
    "OpenRouter. (2026). OpenRouter API Documentation. https://openrouter.ai/docs",
]
for i, r in enumerate(refs, 1):
    p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    p.add_run(f"[{i}] {r}").font.size = Pt(12)
page_break(doc)

# =======================================================================
# PHỤ LỤC
# =======================================================================
h1(doc, "PHỤ LỤC")
h2(doc, "Phụ lục A. Cấu trúc thư mục mã nguồn")
mono = ("app/\n"
        "├── api/            # FastAPI routes + DI + auth + io_utils\n"
        "│   └── routes/     # health, auth, chat(SSE), files, cv, jd, jobs, agents, history\n"
        "├── agents/         # graph.py (LangGraph core) + router.py + orchestrator.py\n"
        "├── llm/            # client OpenRouter (mỏng) + key_pool (xoay vòng key)\n"
        "├── parsers/        # pdf/docx parser, ocr, quality, service\n"
        "├── embeddings/     # embedder (ONNX MiniLM) + vector_store (ChromaDB)\n"
        "├── crawlers/       # crawler VietnamWorks + service điều phối\n"
        "├── services/       # job_service (crawl → index → search)\n"
        "├── db/             # sqlite.py (lịch sử phân tích)\n"
        "├── web/            # index.html + app.css + app.js (giao diện chat)\n"
        "├── schemas/        # pydantic models (job, parse, agents, api, common)\n"
        "└── utils/          # config, logging (JSON + correlationId), errors")
p = doc.add_paragraph(); r = p.add_run(mono)
r.font.name = "Consolas"; r.font.size = Pt(10)
h2(doc, "Phụ lục B. Một số tham số cấu hình chính")
make_table(doc, ["Tham số", "Giá trị mặc định", "Ý nghĩa"], [
    ["RETRIEVAL_TOP_K", "15", "Số việc làm lấy ra khi tìm kiếm ngữ nghĩa (hiển thị hết)"],
    ["MATCH_RANK_K", "3", "Số việc làm phù hợp nhất đưa cho LLM chấm điểm kỹ"],
    ["ORCHESTRATOR_MAX_RETRY", "2", "Số lần thử lại tối đa khi kết quả chưa đạt kiểm định"],
    ["EMBEDDING (chiều)", "384", "Số chiều vector embedding (ONNX MiniLM)"],
    ["SESSION_TTL", "28800", "Thời gian sống của phiên đăng nhập (giây, 8 giờ)"],
])
page_break(doc)

# =======================================================================
# LÀM VIỆC NHÓM
# =======================================================================
h1(doc, "LÀM VIỆC NHÓM")
para(doc, "Nhóm trao đổi và phối hợp qua GitHub và Zalo. Các nội dung triển khai theo bảng bên dưới, tính từ "
          "thời điểm nhận đề tài.")
make_table(doc, ["Tuần", "Nguyễn Thị Viên", "Nguyễn Hữu Phúc"], [
    ["1", "Lựa chọn đề tài dựa trên kiến thức môn học", "Lựa chọn đề tài dựa trên kiến thức môn học"],
    ["2", "Tìm kiếm hệ thống và tài liệu tham khảo", "Tìm kiếm hệ thống và tài liệu tham khảo"],
    ["3", "Thu thập dữ liệu việc làm, thiết kế giao diện", "Xây dựng backend FastAPI và lõi LangGraph"],
    ["4", "Xây dựng giao diện chat hai cột", "Hoàn thiện tìm kiếm ngữ nghĩa, OCR và streaming"],
    ["5", "Kiểm thử chức năng và giao diện", "Bổ sung router, kiểm định và bộ kiểm thử tự động"],
    ["6", "Hoàn thiện báo cáo cuối môn", "Hoàn thiện báo cáo cuối môn"],
])
para(doc, "Tổng số buổi gặp nhau: 1 lần / 1 tuần.")
para(doc, "Tổng số thời gian làm việc nhóm: khoảng 30 giờ.")
page_break(doc)

# =======================================================================
# TỰ ĐÁNH GIÁ
# =======================================================================
h1(doc, "TỰ ĐÁNH GIÁ")
make_table(doc, ["Mục", "Nội dung", "Điểm chuẩn", "Tự chấm", "Ghi chú"], [
    ["1", "Giới thiệu về bài toán", "0.5", "0.5", ""],
    ["2", "Phân tích yêu cầu của bài toán", "1", "1", ""],
    ["3", "Phương pháp giải quyết bài toán", "2", "2", ""],
    ["4", "Thực nghiệm", "3.5", "3.5", ""],
    ["5", "Kết luận", "0.5", "0.5", ""],
    ["6", "Điểm bài báo", "2.0", "2.0", ""],
    ["7", "Điểm nhóm", "0.5", "0.5", ""],
    ["Tổng điểm", "", "10", "10", ""],
])

out = "docx/BaoCao_TroLyNgheNghiep_AI_DaTacTu.docx"
doc.save(out)
print("SAVED:", out)
print("paragraphs:", len(doc.paragraphs), "tables:", len(doc.tables))
