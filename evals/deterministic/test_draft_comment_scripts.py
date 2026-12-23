"""Bộ đề cho gói khuôn "góp ý dự thảo văn bản của cấp trên" của skill write-document.

Dữ liệu trong bộ đề là dữ liệu tổng hợp (một dự thảo kế hoạch thư viện bịa ra);
câu chữ của dự thảo thật không đưa vào repo công khai.
"""

import copy
import json
import sys
import zipfile
from pathlib import Path

import pytest

SKILL = Path(__file__).resolve().parents[2] / "skills" / "write-document"
sys.path.insert(0, str(SKILL / "scripts"))

import check_draft  # noqa: E402
import check_proposals as cp  # noqa: E402
import count_slide_words as csw  # noqa: E402
import export_format  # noqa: E402
import export_talk_docx as etd  # noqa: E402
import load_type_package as ltp  # noqa: E402
import map_draft as md  # noqa: E402
import render_proposals as rp  # noqa: E402

NS = 'xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"'
LONG = ("Số hóa kho sách địa chí: hoàn thành 300 đầu sách trong sáu tháng đầu năm, "
        "phần còn lại hoàn thành trước ngày tổng kết.")
BREAK_AT = LONG.index("phần còn lại")

NUMBERING = f"""<w:numbering {NS}>
<w:abstractNum w:abstractNumId="1"><w:lvl w:ilvl="0"><w:start w:val="1"/>
<w:numFmt w:val="decimal"/><w:lvlText w:val="%1."/></w:lvl></w:abstractNum>
<w:abstractNum w:abstractNumId="2"><w:lvl w:ilvl="0"><w:start w:val="1"/>
<w:numFmt w:val="bullet"/><w:lvlText w:val="-"/></w:lvl></w:abstractNum>
<w:num w:numId="1"><w:abstractNumId w:val="1"/></w:num>
<w:num w:numId="2"><w:abstractNumId w:val="2"/></w:num>
<w:num w:numId="3"><w:abstractNumId w:val="1"/>
<w:lvlOverride w:ilvl="0"><w:startOverride w:val="1"/></w:lvlOverride></w:num>
</w:numbering>"""


def _p(text, num=None, break_at=None):
    ppr = (f'<w:pPr><w:numPr><w:ilvl w:val="0"/><w:numId w:val="{num}"/></w:numPr></w:pPr>'
           if num else "")
    if break_at is None:
        runs = f'<w:r><w:t xml:space="preserve">{text}</w:t></w:r>'
    else:
        runs = (f'<w:r><w:t xml:space="preserve">{text[:break_at]}</w:t></w:r>'
                f'<w:r><w:lastRenderedPageBreak/><w:t xml:space="preserve">{text[break_at:]}</w:t></w:r>')
    return f"<w:p>{ppr}{runs}</w:p>"


PARAS = [
    _p("Phần thứ nhất"),
    _p("KẾT QUẢ NĂM TRƯỚC"),
    _p("I. KẾT QUẢ CHUNG"),
    _p("Hoàn thành 12 lớp tập huấn cho cán bộ thư viện.", num=1),
    _p("Số hóa 500 đầu sách cũ.", num=1),
    _p("Phần thứ hai", break_at=0),
    _p("PHƯƠNG HƯỚNG NĂM TỚI"),
    _p("I. NHIỆM VỤ TRỌNG TÂM"),
    _p("Mở rộng phòng đọc: bổ sung 40 chỗ ngồi tại cơ sở chính.", num=3),
    _p(LONG, num=3, break_at=BREAK_AT),
    _p("Ưu tiên bạn đọc là học sinh và “bạn đọc nhỏ tuổi”.", num=2),
    _p("II. GIẢI PHÁP"),
    _p("1. Phân công rõ đầu mối: mỗi nhiệm vụ một tổ chịu trách nhiệm."),
    _p("2. Kiểm tra định kỳ hằng quý."),
]


@pytest.fixture()
def docx(tmp_path):
    path = tmp_path / "du-thao.docx"
    with zipfile.ZipFile(path, "w") as z:
        z.writestr("word/document.xml", f"<w:document {NS}><w:body>{''.join(PARAS)}</w:body></w:document>")
        z.writestr("word/numbering.xml", NUMBERING)
    return path


@pytest.fixture()
def outline(docx):
    return md.read_outline(docx)


def _row(**over):
    row = {
        "location": {"part": "Phần thứ hai", "section": "I", "section_title": "Nhiệm vụ trọng tâm",
                     "item": "1", "label": "nhiệm vụ 1", "pages": [2]},
        "current": {"quotes": ["bổ sung 40 chỗ ngồi tại cơ sở chính"], "note": None},
        "proposed": {"lead": None, "texts": ["bổ sung 40 chỗ ngồi tại cơ sở chính, ưu tiên bạn đọc là học sinh"]},
        "reason": "Nhiệm vụ chưa nói chỗ ngồi mới dành cho ai.",
        "allow_new": [],
        "approved": True,
    }
    row.update(over)
    return row


def _proposals(*rows):
    return {
        "draft": {"title": "dự thảo Kế hoạch hoạt động thư viện", "version": "bản ngày 01/02"},
        "scope": "phục vụ bạn đọc là học sinh",
        "sender": "Tổ Bạn đọc",
        "letter": {"recipient": None, "request_ref": None,
                   "general_remarks": ["Nhất trí với bố cục của dự thảo."],
                   "recommendations": ["Đề nghị Ban soạn thảo tiếp thu các nội dung trên."]},
        "remarks": {"greeting": "Kính thưa các đồng chí dự Hội nghị.",
                    "opening": "Tôi cơ bản nhất trí với dự thảo và xin tham gia một ý kiến.",
                    "closing": "Tôi xin hết ý kiến. Xin cảm ơn Hội nghị."},
        "opinions": [{"statement": "Phòng đọc mới cần ưu tiên học sinh",
                      "argument": "Học sinh là nhóm bạn đọc đông nhất.",
                      "summary": "Dự thảo chưa nêu đối tượng ưu tiên của phòng đọc mới.",
                      "proposals": list(rows) or [_row()]}],
    }


def _codes(report):
    return [f["code"] for f in report["errors"]]


# ---------- map_draft.py ----------

def test_bang_bo_cuc_ghi_phan_muc_va_so_trang(outline):
    assert outline["pages"] == 3
    p = outline["paragraphs"][8]
    assert (p["part"], p["part_title"]) == ("Phần thứ hai", "PHƯƠNG HƯỚNG NĂM TỚI")
    assert (p["section"], p["section_title"]) == ("I", "NHIỆM VỤ TRỌNG TÂM")
    assert (p["label"], p["item"], p["page_start"], p["page_end"]) == ("1.", "1", 2, 2)


def test_so_tu_dong_khong_nam_trong_chu_van_duoc_tinh_ra(outline):
    labels = [outline["paragraphs"][i]["label"] for i in (3, 4, 8, 9)]
    assert labels == ["1.", "2.", "1.", "2."], "danh sách mới có startOverride phải đếm lại từ 1"


def test_doan_vat_qua_trang_ghi_ca_hai_trang(outline):
    p = outline["paragraphs"][9]
    assert (p["page_start"], p["page_end"]) == (2, 3)
    assert p["breaks"] == [BREAK_AT]


def test_ngat_trang_dau_doan_thi_ca_doan_sang_trang_moi(outline):
    p = outline["paragraphs"][5]
    assert (p["page_start"], p["page_end"], p["breaks"]) == (2, 2, [])


def test_gach_dau_dong_khong_co_so_va_thuoc_diem_dung_truoc(outline):
    p = outline["paragraphs"][10]
    assert (p["label"], p["item"]) == ("", "2")


def test_so_go_tay_duoc_tach_khoi_chu_van(outline):
    p = outline["paragraphs"][12]
    assert (p["label"], p["item"], p["section"]) == ("1.", "1", "II")
    assert p["text"].startswith("Phân công rõ đầu mối")


def test_file_khong_phai_docx_thi_bao_ro(tmp_path):
    bad = tmp_path / "x.docx"
    bad.write_text("không phải zip", encoding="utf-8")
    with pytest.raises(md.DraftError) as e:
        md.read_outline(bad)
    assert "docx" in str(e.value)


def test_map_draft_cli_ghi_file_bang_bo_cuc(docx, tmp_path, capsys):
    out = tmp_path / "outline.json"
    assert md.main([str(docx), "-o", str(out)]) == 0
    data = json.loads(out.read_text(encoding="utf-8"))
    assert data["pages"] == 3 and len(data["paragraphs"]) == len(PARAS)
    assert "Phần thứ hai" in capsys.readouterr().out


# ---------- check_proposals.py ----------

def test_bang_de_nghi_dung_thi_khong_loi(outline):
    report = cp.check(_proposals(), outline)
    assert report["errors"] == []
    assert report["rows"][0]["pages"] == [2]


def test_cau_hien_tai_sai_mot_chu_thi_bao(outline):
    row = _row(current={"quotes": ["bổ sung 40 ghế ngồi tại cơ sở chính"], "note": None})
    assert "quote-not-found" in _codes(cp.check(_proposals(row), outline))


def test_cau_hien_tai_nam_o_muc_khac_thi_chi_ra_muc_do(outline):
    row = _row(current={"quotes": ["Kiểm tra định kỳ hằng quý"], "note": None})
    report = cp.check(_proposals(row), outline)
    assert "quote-not-found" in _codes(report)
    assert "mục II" in report["errors"][0]["message"]


def test_so_trang_khai_lech_thi_bao(outline):
    row = _row()
    row["location"]["pages"] = [3]
    assert "page-mismatch" in _codes(cp.check(_proposals(row), outline))


def test_cau_trich_vat_qua_trang_phai_khai_ca_hai_trang(outline):
    row = _row(current={"quotes": ["trong sáu tháng đầu năm, phần còn lại hoàn thành"], "note": None},
               proposed={"lead": None, "texts": ["trong sáu tháng đầu năm"]})
    row["location"].update(item="2", label="nhiệm vụ 2", pages=[2])
    assert "page-mismatch" in _codes(cp.check(_proposals(row), outline))
    row["location"]["pages"] = [2, 3]
    assert cp.check(_proposals(row), outline)["errors"] == []


def test_o_vi_tri_thieu_muc_hoac_phan_thi_bao(outline):
    row = _row()
    del row["location"]["section"]
    assert "location-incomplete" in _codes(cp.check(_proposals(row), outline))
    row = _row()
    row["location"]["part"] = None
    assert "location-incomplete" in _codes(cp.check(_proposals(row), outline))


def test_ten_muc_khai_khac_du_thao_thi_bao(outline):
    row = _row()
    row["location"]["section_title"] = "Nhiệm vụ chính"
    assert "section-not-found" in _codes(cp.check(_proposals(row), outline))


def test_cau_de_nghi_co_so_la_voi_du_thao_thi_bao(outline):
    row = _row(proposed={"lead": None, "texts": ["bổ sung 60 chỗ ngồi tại cơ sở chính"]})
    report = cp.check(_proposals(row), outline)
    assert "foreign-number" in _codes(report)
    assert "60" in report["errors"][0]["message"]


def test_cau_de_nghi_co_ten_la_voi_du_thao_thi_bao_tru_khi_duoc_cho_phep(outline):
    row = _row(proposed={"lead": None, "texts": ["bổ sung 40 chỗ ngồi, gắn thẻ RFID cho sách"]})
    assert "foreign-name" in _codes(cp.check(_proposals(row), outline))
    row["allow_new"] = ["RFID"]
    assert cp.check(_proposals(row), outline)["errors"] == []


def test_dau_nhay_cong_va_nhay_thang_coi_la_mot(outline):
    row = _row(current={"quotes": ['học sinh và "bạn đọc nhỏ tuổi"'], "note": None},
               proposed={"lead": None, "texts": ["học sinh"]})
    row["location"].update(item="2", label="nhiệm vụ 2", pages=[3])
    assert cp.check(_proposals(row), outline)["errors"] == []


def test_dong_khong_trich_cau_phai_co_ghi_chu_va_trang_nam_trong_diem(outline):
    row = _row(current={"quotes": [], "note": "Chưa có nội dung về giờ mở cửa."},
               proposed={"lead": "Bổ sung:", "texts": ["mở cửa buổi tối cho học sinh"]})
    assert cp.check(_proposals(row), outline)["errors"] == []
    row["current"]["note"] = ""
    assert "no-current" in _codes(cp.check(_proposals(row), outline))
    row["current"]["note"] = "Chưa có nội dung về giờ mở cửa."
    row["location"]["pages"] = [1]
    assert "page-mismatch" in _codes(cp.check(_proposals(row), outline))


def test_dong_thieu_ly_do_hoac_thieu_cau_de_nghi_thi_bao(outline):
    assert "no-reason" in _codes(cp.check(_proposals(_row(reason=" ")), outline))
    assert "no-proposed" in _codes(cp.check(_proposals(_row(proposed={"lead": None, "texts": []})), outline))


def test_cau_de_nghi_trung_cau_hien_tai_thi_bao(outline):
    row = _row(proposed={"lead": None, "texts": ["bổ sung 40 chỗ ngồi tại cơ sở chính"]})
    assert "same-text" in _codes(cp.check(_proposals(row), outline))


def test_dong_chua_duyet_la_canh_bao(outline):
    report = cp.check(_proposals(_row(approved=False)), outline)
    assert report["errors"] == []
    assert [w["code"] for w in report["warnings"]] == ["unapproved"]


def test_check_proposals_cli_thoat_ma_4_khi_co_loi(outline, tmp_path, capsys):
    o = tmp_path / "outline.json"
    o.write_text(json.dumps(outline, ensure_ascii=False), encoding="utf-8")
    good = tmp_path / "ok.json"
    good.write_text(json.dumps(_proposals(), ensure_ascii=False), encoding="utf-8")
    assert cp.main([str(good), "--outline", str(o)]) == 0
    bad = tmp_path / "bad.json"
    bad.write_text(json.dumps(_proposals(_row(reason="")), ensure_ascii=False), encoding="utf-8")
    assert cp.main([str(bad), "--outline", str(o)]) == 4
    assert "no-reason" in capsys.readouterr().out
    assert cp.main([str(tmp_path / "khong-co.json"), "--outline", str(o)]) == 3


# ---------- render_proposals.py ----------

def test_bai_phat_bieu_co_loi_chao_bang_doi_chieu_va_o_vi_tri_du_phan_muc(outline):
    text = rp.render_remarks(_proposals(), outline)
    assert text.startswith("# Phát biểu góp ý dự thảo Kế hoạch hoạt động thư viện")
    assert "Kính thưa các đồng chí dự Hội nghị." in text
    assert "## Phòng đọc mới cần ưu tiên học sinh" in text, "một ý kiến thì không đánh thứ tự"
    assert "| Vị trí trong dự thảo | Nội dung hiện tại | Đề nghị sửa |" in text
    assert '| Phần thứ hai, mục I "Nhiệm vụ trọng tâm", nhiệm vụ 1 (trang 2) |' in text
    assert '"bổ sung 40 chỗ ngồi tại cơ sở chính"' in text
    assert "Thời lượng khoảng 1 phút" in text
    assert text.rstrip().endswith("Xin cảm ơn Hội nghị.")


def test_nhieu_y_kien_thi_danh_thu_tu_bang_chu(outline):
    data = _proposals()
    second = copy.deepcopy(data["opinions"][0])
    second["statement"] = "Giải pháp cần nêu người kiểm tra"
    second["proposals"] = [_row(
        location={"part": "Phần thứ hai", "section": "II", "section_title": "Giải pháp",
                  "item": "2", "label": "giải pháp 2", "pages": [3]},
        current={"quotes": ["Kiểm tra định kỳ hằng quý"], "note": None},
        proposed={"lead": None, "texts": ["Kiểm tra định kỳ hằng quý, mỗi nhiệm vụ một tổ chịu trách nhiệm"]})]
    data["opinions"].append(second)
    text = rp.render_remarks(data, outline)
    assert "## Thứ nhất, phòng đọc mới cần ưu tiên học sinh" in text
    assert "## Thứ hai, giải pháp cần nêu người kiểm tra" in text


def test_van_ban_gop_y_du_ba_phan_va_xep_theo_thu_tu_du_thao(outline):
    late = _row(
        location={"part": "Phần thứ hai", "section": "II", "section_title": "Giải pháp",
                  "item": "2", "label": "giải pháp 2", "pages": [3]},
        current={"quotes": ["Kiểm tra định kỳ hằng quý"], "note": None},
        proposed={"lead": None, "texts": ["Kiểm tra định kỳ hằng quý, mỗi nhiệm vụ một tổ chịu trách nhiệm"]})
    text = rp.render_letter(_proposals(late, _row()), outline)
    for head in ("## I. NHẬN XÉT CHUNG", "## II. GÓP Ý CỤ THỂ", "## III. ĐỀ XUẤT, KIẾN NGHỊ"):
        assert head in text
    assert text.index('mục I "Nhiệm vụ trọng tâm"') < text.index('mục II "Giải pháp"')
    assert "**Kính gửi:** ⟨chờ chốt" in text, "chưa biết nơi nhận thì để ô chờ, không bịa"
    assert "Dự thảo chưa nêu đối tượng ưu tiên của phòng đọc mới." in text


def test_dong_chua_duyet_khong_vao_van_ban(outline):
    data = _proposals(_row(), _row(approved=False, reason="Dòng nháp chưa duyệt."))
    assert "Dòng nháp chưa duyệt." not in rp.render_letter(data, outline)
    assert rp.render_remarks(data, outline).count("| Phần thứ hai, mục I") == 1


def test_render_cli_dung_khi_bang_con_loi(outline, tmp_path):
    o = tmp_path / "outline.json"
    o.write_text(json.dumps(outline, ensure_ascii=False), encoding="utf-8")
    bad = tmp_path / "bad.json"
    bad.write_text(json.dumps(_proposals(_row(reason="")), ensure_ascii=False), encoding="utf-8")
    remarks = tmp_path / "phat-bieu.md"
    assert rp.main([str(bad), "--outline", str(o), "--remarks", str(remarks)]) == 4
    assert not remarks.exists()
    good = tmp_path / "ok.json"
    good.write_text(json.dumps(_proposals(), ensure_ascii=False), encoding="utf-8")
    letter = tmp_path / "gop-y.md"
    assert rp.main([str(good), "--outline", str(o), "--remarks", str(remarks), "--letter", str(letter)]) == 0
    assert remarks.exists() and letter.exists()


# ---------- hai chương trình dùng lại ----------

def test_dem_ca_bai_bo_bang_va_dong_thong_so():
    text = ("# Tên bài\n\n**Nội dung:** ba ý. Thời lượng khoảng 3 phút.\n\n"
            "Kính thưa Hội nghị.\n\n## Thứ nhất, một ý\n\nBốn từ được nói.\n\n"
            "| Vị trí | Nội dung |\n|---|---|\n| a | b |\n")
    assert csw.count_spoken_words(text) == 4 + 4 + 4


def test_bai_co_slide_van_dem_theo_khoi_nhu_cu():
    text = "**Slide 1 – Mở đầu**\n\nMột hai ba.\n\n**Slide 2 – Kết**\n\nBốn năm.\n"
    assert [w for _, _, w in csw.count_blocks(text)] == [3, 2]


def test_ke_vien_cho_moi_bang_trong_file_word(tmp_path):
    path = tmp_path / "a.docx"
    body = "<w:tbl><w:tblPr><w:tblW w:w=\"0\"/></w:tblPr></w:tbl>" * 2
    with zipfile.ZipFile(path, "w") as z:
        z.writestr("word/document.xml", f"<w:document {NS}><w:body>{body}</w:body></w:document>")
        z.writestr("word/styles.xml", "<x/>")
    assert etd.add_table_borders(path) == 2
    with zipfile.ZipFile(path) as z:
        xml = z.read("word/document.xml").decode("utf-8")
        assert xml.count("<w:tblBorders>") == 2
        assert z.read("word/styles.xml") == b"<x/>"


def test_duong_xuat_truyen_tham_so_cua_lop_the_thuc(tmp_path):
    draft = tmp_path / "bai.md"
    draft.write_text("x", encoding="utf-8")
    cmd = export_format.command(ltp.load("draft-comment-remarks", SKILL), draft, tmp_path / "bai.docx")
    assert cmd[-1] == "--table-borders"
    talk = export_format.command(ltp.load("talk-strategy", SKILL), draft, tmp_path / "bai.docx")
    assert "--table-borders" not in talk, "cách xuất Tham luận giữ nguyên"


# ---------- bảng đăng ký ----------

@pytest.mark.parametrize("key,fmt", [("draft-comment-remarks", "meeting-remarks"),
                                     ("draft-comment-letter", "comment-letter")])
def test_hai_loai_gop_y_ghep_mot_lop_noi_dung_voi_hai_lop_the_thuc(key, fmt):
    pkg = ltp.load(key, SKILL)
    assert pkg["missing_files"] == []
    assert pkg["layers"] == {"format": fmt, "purpose": "draft-comment"}
    assert Path(pkg["purpose_reference"]).name == "draft-comment-content.md"
    names = {k: Path(v).name for k, v in pkg["scripts"].items()}
    assert names == {"compute": "map_draft.py", "check": "check_proposals.py",
                     "render": "render_proposals.py", "export": "export_talk_docx.py"}
    assert pkg["status"] == "incomplete" and pkg["missing_parts"]


def test_khuon_phat_bieu_bat_duoc_bai_thieu_bang_doi_chieu(outline):
    blocks = ltp.load("draft-comment-remarks", SKILL)["blocks"]
    text = rp.render_remarks(_proposals(), outline)
    assert check_draft.missing_blocks(text, blocks)["errors"] == []
    cut = "\n".join(line for line in text.splitlines() if not line.startswith("|"))
    assert [b["id"] for b in check_draft.missing_blocks(cut, blocks)["errors"]] == ["comparison-table"]


def test_khuon_van_ban_gop_y_bat_duoc_bai_thieu_phan_kien_nghi(outline):
    blocks = ltp.load("draft-comment-letter", SKILL)["blocks"]
    text = rp.render_letter(_proposals(), outline)
    assert check_draft.missing_blocks(text, blocks)["errors"] == []
    cut = text.replace("## III. ĐỀ XUẤT, KIẾN NGHỊ", "## III. KHÁC")
    assert [b["id"] for b in check_draft.missing_blocks(cut, blocks)["errors"]] == ["recommendations"]


def test_khuon_bang_de_nghi_sua_co_du_truong():
    tpl = json.loads((SKILL / "templates" / "draft-comment" / "proposals.json").read_text(encoding="utf-8"))
    row = tpl["opinions"][0]["proposals"][0]
    assert set(row) == {"location", "current", "proposed", "reason", "allow_new", "approved"}
    assert set(row["location"]) == {"part", "section", "section_title", "item", "label", "pages"}
    assert row["approved"] is False, "khuôn để sẵn chưa duyệt: Giám đốc duyệt từng dòng"


def test_cau_de_nghi_co_loi_dan_truoc_va_chi_dan_sau(outline):
    row = _row(proposed={"lead": "Bổ sung:", "texts": ["ưu tiên bạn đọc là học sinh"],
                         "tail": "Chuyển câu về RFID xuống cuối mục."})
    assert rp.proposed_text(row) == 'Bổ sung: "ưu tiên bạn đọc là học sinh" Chuyển câu về RFID xuống cuối mục.'
    assert "foreign-name" in _codes(cp.check(_proposals(row), outline)), "chỉ dẫn sau cũng bị soát tên lạ"


def test_trang_khai_duoc_rong_bang_ca_diem_nhung_khong_vuot_ra_ngoai(outline):
    row = _row(current={"quotes": ["Số hóa kho sách địa chí"], "note": "Cả nhiệm vụ nói về số hóa."},
               proposed={"lead": None, "texts": ["Số hóa kho sách"]})
    row["location"].update(item="2", label="nhiệm vụ 2", pages=[2, 3])
    assert cp.check(_proposals(row), outline)["errors"] == [], "nhiệm vụ 2 nằm trên trang 2 và 3"
    row["location"]["pages"] = [1, 2]
    report = cp.check(_proposals(row), outline)
    assert _codes(report) == ["page-mismatch"] and "chỉ nằm ở trang [2, 3]" in report["errors"][0]["message"]


# ---------- ca hồi quy từ lượt đọc soát mã ----------

def _make(tmp_path, body, numbering=NUMBERING, name="khac.docx"):
    path = tmp_path / name
    with zipfile.ZipFile(path, "w") as z:
        z.writestr("word/document.xml", f"<w:document {NS}><w:body>{body}</w:body></w:document>")
        z.writestr("word/numbering.xml", numbering)
    return path


def test_ten_phan_viet_cung_dong_voi_tieu_de_van_la_phan(tmp_path):
    body = "".join([_p("Phần thứ nhất: KẾT QUẢ"), _p("I. CHUNG"), _p("Đã mở 2 phòng đọc."),
                    _p("Phần thứ hai. PHƯƠNG HƯỚNG"), _p("I. NHIỆM VỤ"), _p("Mở thêm phòng đọc lưu động.")])
    rows = md.read_outline(_make(tmp_path, body))["paragraphs"]
    assert (rows[2]["part"], rows[2]["part_title"], rows[2]["section_title"]) == ("Phần thứ nhất", "KẾT QUẢ", "CHUNG")
    assert (rows[5]["part"], rows[5]["part_title"], rows[5]["section_title"]) == ("Phần thứ hai", "PHƯƠNG HƯỚNG", "NHIỆM VỤ")


def test_hang_bang_sang_trang_moi_chi_tinh_mot_trang(tmp_path):
    cell = '<w:tc><w:p><w:r><w:lastRenderedPageBreak/><w:t>{}</w:t></w:r></w:p></w:tc>'
    body = _p("Bảng chỉ tiêu") + "<w:tbl><w:tr>" + "".join(cell.format(t) for t in ("Chỉ tiêu", "Đơn vị", "Mức")) \
        + "</w:tr></w:tbl>" + _p("Hết bảng.")
    out = md.read_outline(_make(tmp_path, body))
    assert out["pages"] == 2
    assert [p["page_start"] for p in out["paragraphs"]] == [1, 2, 2, 2, 2]


def test_chu_trong_hop_van_ban_khong_bi_doc_hai_lan(tmp_path):
    box = ('<w:p><w:r><w:t>Ngoài hộp</w:t></w:r><w:r><w:pict><w:txbxContent>'
           '<w:p><w:r><w:lastRenderedPageBreak/><w:t>trong hộp</w:t></w:r></w:p></w:txbxContent></w:pict></w:r></w:p>')
    out = md.read_outline(_make(tmp_path, box + _p("Đoạn sau.")))
    assert [p["text"] for p in out["paragraphs"]] == ["Ngoài hộp", "Đoạn sau."]
    assert out["pages"] == 1


def test_gach_noi_khong_ngat_van_la_gach_noi(tmp_path):
    body = '<w:p><w:r><w:t>Quý I</w:t><w:noBreakHyphen/><w:t>2030</w:t></w:r></w:p>'
    assert md.read_outline(_make(tmp_path, body))["paragraphs"][0]["text"] == "Quý I-2030"


def test_danh_sach_chu_cai_toi_chu_I_khong_thanh_muc(tmp_path):
    numbering = f"""<w:numbering {NS}><w:abstractNum w:abstractNumId="1"><w:lvl w:ilvl="0"><w:start w:val="9"/>
<w:numFmt w:val="upperLetter"/><w:lvlText w:val="%1."/></w:lvl></w:abstractNum>
<w:num w:numId="1"><w:abstractNumId w:val="1"/></w:num></w:numbering>"""
    rows = md.read_outline(_make(tmp_path, _p("I. MỤC THẬT") + _p("Ý thứ chín.", num=1), numbering))["paragraphs"]
    assert (rows[1]["label"], rows[1]["section"], rows[1]["section_title"]) == ("I.", "I", "MỤC THẬT")


def test_ngat_trang_o_cuoi_doan_khong_tinh_vao_trang_cua_doan(tmp_path):
    text = "Đoạn nằm trọn trang một."
    out = md.read_outline(_make(tmp_path, _p(text, break_at=len(text)) + _p("Đoạn trang hai.")))
    assert [(p["page_start"], p["page_end"]) for p in out["paragraphs"]] == [(1, 1), (2, 2)]


def test_file_docx_hong_bao_loi_doc_duoc(tmp_path):
    bad = tmp_path / "hong.docx"
    with zipfile.ZipFile(bad, "w") as z:
        z.writestr("word/document.xml", "<w:document")
    with pytest.raises(md.DraftError):
        md.read_outline(bad)


def test_cau_trich_phai_trung_tron_tu(outline):
    row = _row(current={"quotes": ["0 chỗ ngồi tại cơ sở chính"], "note": None})
    assert "quote-not-found" in _codes(cp.check(_proposals(row), outline))


def test_cau_trich_lap_lai_o_hai_trang_thi_nhan_trang_da_khai(tmp_path):
    body = "".join([_p("I. NHIỆM VỤ"), _p("1. Mở phòng đọc mới tại cơ sở chính."),
                    _p("Các phòng đọc mới ưu tiên học sinh.", break_at=0), _p("II. GIẢI PHÁP"),
                    _p("1. Phòng đọc mới mở cả ngày nghỉ.")])
    outline = md.read_outline(_make(tmp_path, body.replace("1. Mở phòng đọc mới", "1. Mở phòng đọc mới và phòng đọc mới")))
    row = _row(current={"quotes": ["phòng đọc mới"], "note": None},
               proposed={"lead": None, "texts": ["phòng đọc mới cho học sinh"]})
    row["location"] = {"part": None, "section": "I", "section_title": "Nhiệm vụ", "item": "1",
                       "label": "nhiệm vụ 1", "pages": [2]}
    assert cp.check(_proposals(row), outline)["errors"] == []


@pytest.mark.parametrize("broken", [[], {"opinions": "x"}, {"draft": {}, "opinions": [{"proposals": [{"location": []}]}]},
                                    {"draft": {}, "opinions": [{"statement": "a", "proposals": [
                                        {"location": {"section": "I", "section_title": "x", "pages": ["2"]}}]}]}])
def test_bang_sai_khuon_dung_voi_ma_3(tmp_path, outline, broken, capsys):
    (tmp_path / "outline.json").write_text(json.dumps(outline, ensure_ascii=False), encoding="utf-8")
    path = tmp_path / "proposals.json"
    path.write_text(json.dumps(broken, ensure_ascii=False), encoding="utf-8")
    assert cp.main([str(path), "--outline", str(tmp_path / "outline.json")]) == 3
    assert rp.main([str(path), "--outline", str(tmp_path / "outline.json"), "--letter", str(tmp_path / "l.md")]) == 3
    assert "sai khuôn" in capsys.readouterr().err


def test_vien_bang_dat_dung_thu_tu_va_ca_bang_khong_co_thuoc_tinh(tmp_path):
    body = ('<w:tbl><w:tblPr><w:tblW w:w="0" w:type="auto"/><w:tblLook w:val="04A0"/></w:tblPr><w:tr><w:tc>'
            + _p("a") + '</w:tc></w:tr></w:tbl><w:tbl><w:tblPr/><w:tr><w:tc>' + _p("b") + "</w:tc></w:tr></w:tbl>")
    path = _make(tmp_path, body)
    assert etd.add_table_borders(path) == 2
    xml = zipfile.ZipFile(path).read("word/document.xml").decode("utf-8")
    assert xml.count("<w:tblBorders>") == 2
    assert xml.index("<w:tblW") < xml.index("<w:tblBorders>") < xml.index("<w:tblLook")
    assert etd.add_table_borders(path) == 0, "bảng đã có viền thì không kẻ lần hai"


def test_dem_ca_bai_bo_qua_phan_dau_file():
    assert csw.count_spoken_words("---\nobjective: bài nói thử\nstatus: nháp\n---\n\nKính thưa Hội nghị.\n") == 4


def test_van_ban_gop_y_gom_mot_muc_du_ten_muc_viet_khac_hoa_thuong(outline):
    second = _row(current={"quotes": ["Số hóa kho sách địa chí"], "note": None},
                  proposed={"lead": None, "texts": ["Số hóa kho sách"]})
    second["location"].update(item="2", label="nhiệm vụ 2", pages=[2], section_title="NHIỆM VỤ TRỌNG TÂM")
    letter = rp.render_letter(_proposals(_row(), second), outline)
    assert letter.count("### ") == 1
