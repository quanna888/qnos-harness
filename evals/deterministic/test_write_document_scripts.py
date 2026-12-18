"""Bộ đề cho các script của skill write-document (pipeline chung viết báo cáo và tờ trình).

Dữ liệu trong bộ đề là dữ liệu tổng hợp; câu văn và số liệu thật của Trung tâm
không đưa vào repo công khai.
"""

import json
import re
import stat
import sys
from pathlib import Path

import pytest

SKILL = Path(__file__).resolve().parents[2] / "skills" / "write-document"
sys.path.insert(0, str(SKILL / "scripts"))

import check_draft  # noqa: E402
import dossier  # noqa: E402
import evidence as ev  # noqa: E402
import export_format  # noqa: E402
import load_type_package as ltp  # noqa: E402
import query_graph  # noqa: E402

GOAL = """# Bảng mục tiêu

## Người đọc và việc người đọc cần làm

Tổng Giám đốc đọc để ký duyệt kinh phí.

## Câu chốt

Xin duyệt kinh phí làm thử nghiệm với một đối tác.

## Mạch kể

| Số | Luận điểm | Bằng chứng cần |
|---|---|---|
| 1 | Phải làm trong quý này vì có mốc pháp lý. | Số hiệu văn bản và ngày hiệu lực |
| 2 | Chi phí nằm trong ngân sách năm. | Ngân sách còn lại |
"""


def _rows():
    return [
        {"id": "e1", "claim": "1", "relation": "supports", "content": "Ngày hiệu lực của văn bản",
         "value": "văn bản có hiệu lực", "source": "cổng văn bản pháp luật", "source_kind": "external",
         "status": "available", "owner": None},
        {"id": "e2", "claim": "2", "relation": "supports", "content": "Ngân sách năm còn lại",
         "value": "1.250.000.000", "source": "Phòng Tài chính Kế toán", "source_kind": "owner-held",
         "status": "available", "owner": "Phòng Tài chính Kế toán"},
    ]


# ---------- dossier.py ----------

def test_start_tao_thu_muc_ho_so_du_ba_file(tmp_path):
    d = dossier.start(tmp_path, "Tờ trình thử nghiệm", "investment-procurement", "Tổng Giám đốc", "run-1")
    assert d == tmp_path / "Tờ trình thử nghiệm"
    doc = json.loads((d / "document.json").read_text(encoding="utf-8"))
    assert doc["type"] == "investment-procurement" and doc["run_id"] == "run-1"
    assert doc["storyline_key"] is None and doc["edited_sentence_ratio"] is None
    assert (d / "goal.md").exists() and (d / "evidence.json").exists()


def test_start_khong_ghi_de_ho_so_da_co(tmp_path):
    dossier.start(tmp_path, "Báo cáo A", "ops-report", "Tổng Giám đốc", "run-1")
    with pytest.raises(dossier.DossierError):
        dossier.start(tmp_path, "Báo cáo A", "ops-report", "Tổng Giám đốc", "run-2")


def test_freeze_khoa_ban_agent_viet_va_khong_cho_ghi_de(tmp_path):
    d = dossier.start(tmp_path, "Báo cáo B", "ops-report", "Tổng Giám đốc", "run-1")
    draft = d / "(C) Báo cáo B.md"
    draft.write_text("Bản nháp lần một.", encoding="utf-8")
    frozen = dossier.freeze(d, draft)
    assert frozen.name == "agent-draft.md"
    assert frozen.read_text(encoding="utf-8") == "Bản nháp lần một."
    assert not frozen.stat().st_mode & stat.S_IWUSR
    with pytest.raises(dossier.DossierError):
        dossier.freeze(d, draft)


def test_set_fields_chi_nhan_truong_da_khai(tmp_path):
    d = dossier.start(tmp_path, "Báo cáo C", "ops-report", "Tổng Giám đốc", "run-1")
    dossier.set_fields(d, {"storyline_key": "risk-first", "outcome": "được duyệt"})
    doc = json.loads((d / "document.json").read_text(encoding="utf-8"))
    assert doc["storyline_key"] == "risk-first" and doc["outcome"] == "được duyệt"
    with pytest.raises(dossier.DossierError):
        dossier.set_fields(d, {"truong_la": "x"})


# ---------- load_type_package.py ----------

def test_loai_to_trinh_dau_tu_mua_sam_co_du_goi():
    pkg = ltp.load("investment-procurement", SKILL)
    assert pkg["status"] == "ready"
    assert pkg["missing_files"] == []
    assert Path(pkg["scripts"]["check"]).name == "check_memo.py"
    assert len(pkg["blocks"]) >= 10


def test_loai_chua_dang_ky_thi_dung(tmp_path):
    with pytest.raises(ltp.UnknownType) as e:
        ltp.load("thi-diem-phuong-thuc", SKILL)
    assert "investment-procurement" in str(e.value)


def test_loai_bao_cao_van_hanh_khai_ro_phan_con_thieu():
    pkg = ltp.load("ops-report", SKILL)
    assert pkg["status"] == "incomplete"
    assert pkg["missing_parts"], "gói chưa đủ thì phải nêu thiếu phần nào"


def test_moi_loai_tra_loi_du_nam_cau_hoi():
    reg = json.loads((SKILL / "references" / "report-types.json").read_text(encoding="utf-8"))
    for key, spec in reg["types"].items():
        assert set(spec["five_questions"]) == {"source", "director_position", "output_form",
                                               "machine_checks", "cadence"}, key


def test_loai_ghep_hai_lop_the_thuc_va_noi_dung():
    pkg = ltp.load("talk-strategy", SKILL)
    assert pkg["missing_files"] == []
    assert pkg["layers"] == {"format": "talk", "purpose": "strategy"}
    ids = [b["id"] for b in pkg["blocks"]]
    assert "greeting" in ids and "solutions" in ids, "khối của cả hai lớp phải gộp lại"
    assert Path(pkg["reference"]).name == "talk-format.md"
    assert Path(pkg["purpose_reference"]).name == "strategy-content.md"
    assert Path(pkg["scripts"]["export"]).name == "export_talk_docx.py"


def test_lop_khai_trong_loai_phai_co_that():
    reg = json.loads((SKILL / "references" / "report-types.json").read_text(encoding="utf-8"))
    for key, spec in reg["types"].items():
        if "format" in spec:
            assert spec["format"] in reg["formats"], key
        if "purpose" in spec:
            assert spec["purpose"] in reg["purposes"], key


def test_loai_chua_dang_ky_khong_doi_ba_ban_that():
    with pytest.raises(ltp.UnknownType) as e:
        ltp.load("thi-diem-phuong-thuc", SKILL)
    assert "ba bản thật" not in str(e.value)


def test_khuon_tham_luan_bat_duoc_bai_thieu_giai_phap():
    blocks = ltp.load("talk-strategy", SKILL)["blocks"]
    du = ("Kính thưa Hội nghị,\n\n## I. ĐẶT VẤN ĐỀ\n\n## II. GIẢI PHÁP NĂM 2027\n\n"
          "## III. LỘ TRÌNH NĂM 2027\n\n## PHẦN KẾT\n\nxin trân trọng cảm ơn.")
    assert check_draft.missing_blocks(du, blocks)["errors"] == []
    thieu = du.replace("## II. GIẢI PHÁP NĂM 2027", "## II. KẾT QUẢ")
    assert [b["id"] for b in check_draft.missing_blocks(thieu, blocks)["errors"]] == ["solutions"]


# ---------- evidence.py ----------

def test_doc_luan_diem_tu_bang_muc_tieu():
    claims = ev.goal_claims(GOAL)
    assert list(claims) == ["1", "2"]
    assert claims["2"].startswith("Chi phí nằm trong")


def test_file_du_lieu_dung_khuon_thi_khong_loi():
    rep = ev.validate(_rows(), ev.goal_claims(GOAL))
    assert rep["errors"] == [] and rep["claims_without_evidence"] == []


def test_luan_diem_khong_co_bang_chung_thi_bao():
    rep = ev.validate(_rows()[:1], ev.goal_claims(GOAL))
    assert rep["claims_without_evidence"] == ["2"]


def test_bang_chung_dang_cho_khong_tinh_la_da_do():
    rows = _rows()
    rows[1]["status"] = "waiting"
    rows[1]["value"] = None
    rep = ev.validate(rows, ev.goal_claims(GOAL))
    assert rep["errors"] == [] and rep["claims_without_evidence"] == ["2"]


def test_gia_tri_ngoai_bo_tu_dong_la_loi():
    rows = _rows()
    rows[0]["source_kind"] = "tri-nho"
    rows[1]["claim"] = "9"
    rep = ev.validate(rows, ev.goal_claims(GOAL))
    assert len(rep["errors"]) == 2


def test_bang_chung_trai_duoc_bao_rieng():
    rows = _rows()
    rows.append({"id": "e3", "claim": "2", "relation": "contradicts", "content": "Khoản đã cam kết khác",
                 "value": "900.000.000", "source": "Phòng Tài chính Kế toán", "source_kind": "owner-held",
                 "status": "available", "owner": "Phòng Tài chính Kế toán"})
    rep = ev.validate(rows, ev.goal_claims(GOAL))
    assert rep["contradicted_claims"] == ["2"]


def test_gom_phan_con_thieu_theo_nguoi_giu():
    rows = _rows()
    rows[1]["status"] = "waiting"
    rows.append({"id": "e3", "claim": "2", "relation": "supports", "content": "Đã nghiệm thu",
                 "value": None, "source": None, "source_kind": "owner-held", "status": "waiting",
                 "owner": "Phòng Tài chính Kế toán"})
    grouped = ev.missing_by_owner(rows)
    assert list(grouped) == ["Phòng Tài chính Kế toán"]
    assert [r["id"] for r in grouped["Phòng Tài chính Kế toán"]] == ["e2", "e3"]


def test_tinh_so_dan_xuat_bang_script():
    rows = [
        {"id": "a", "value": "1.250.000.000"},
        {"id": "b", "value": "250.000.000"},
        {"id": "tong", "value": None, "formula": {"op": "sum", "of": ["a", "b"]}},
        {"id": "chenh", "value": None, "formula": {"op": "diff", "of": ["a", "b"]}},
        {"id": "ty-le", "value": None, "formula": {"op": "ratio", "of": ["b", "a"]}},
    ]
    out = {r["id"]: r["value"] for r in ev.derive(rows)}
    assert out["tong"] == "1.500.000.000"
    assert out["chenh"] == "1.000.000.000"
    assert out["ty-le"] == "20%"


def test_cong_thuc_tro_dong_khong_co_so_thi_bao_loi():
    rows = [{"id": "a", "value": None}, {"id": "t", "value": None, "formula": {"op": "sum", "of": ["a"]}}]
    with pytest.raises(ev.EvidenceError):
        ev.derive(rows)


# ---------- check_draft.py ----------

def test_so_co_trong_file_du_lieu_thi_dat():
    draft = "Ngân sách còn lại là 1.250.000.000 đồng, bằng 20% kế hoạch năm 2026."
    rows = _rows() + [{"id": "p", "value": "20%"}]
    assert check_draft.unknown_numbers(draft, rows) == []


def test_so_khong_co_trong_file_du_lieu_thi_bao():
    draft = "## 1. Sự cần thiết\n\nChi phí dự kiến 3.400.000.000 đồng, tăng 12,5% so với kỳ trước."
    found = check_draft.unknown_numbers(draft, _rows())
    assert [f["number"] for f in found] == ["3.400.000.000", "12,5%"]
    assert found[0]["line"] == 3


def test_so_muc_nam_va_ngay_khong_bi_bao():
    draft = "## 2. Mục tiêu\n\nNgày 15/08/2026, năm 2027, mục 3 và 12 người."
    assert check_draft.unknown_numbers(draft, []) == []


def test_thieu_khoi_bat_buoc_thi_bao():
    blocks = [
        {"id": "conclusion", "label": "Mục Kết luận trước", "pattern": r"^#{1,3}\s*Kết luận trước", "level": "error"},
        {"id": "glossary", "label": "Bảng thuật ngữ", "pattern": r"^#{1,3}\s*Bảng thuật ngữ", "level": "warning"},
    ]
    rep = check_draft.missing_blocks("# Báo cáo\n\n## Thân bài\n\nNội dung.", blocks)
    assert [b["id"] for b in rep["errors"]] == ["conclusion"]
    assert [b["id"] for b in rep["warnings"]] == ["glossary"]
    rep = check_draft.missing_blocks("## Kết luận trước\n\nCâu chốt.\n\n## Bảng thuật ngữ\n", blocks)
    assert rep["errors"] == [] and rep["warnings"] == []


def test_ghi_loi_vao_file_ket_qua_cham_kem_nut_quay_ve(tmp_path):
    path = tmp_path / "findings.json"
    check_draft.record(path, "numbers", [{"code": "unknown-number", "where": "dòng 3", "detail": "3.400.000.000"}])
    check_draft.record(path, "form", [{"code": "missing-block", "where": "cả bài", "detail": "conclusion"}])
    data = json.loads(path.read_text(encoding="utf-8"))
    assert [f["layer"] for f in data] == ["numbers", "form"]
    assert data[0]["back_to"] == "compute-derived" and data[1]["back_to"] == "draft-document"


# ---------- export_format.py ----------

def test_lenh_xuat_dung_script_rieng_cua_loai(tmp_path):
    draft = tmp_path / "(C) Tờ trình.md"
    draft.write_text("Nội dung.", encoding="utf-8")
    out = tmp_path / "to-trinh.docx"
    cmd = export_format.command(ltp.load("investment-procurement", SKILL), draft, out)
    assert cmd[-3].endswith("export_memo_docx.py")
    assert cmd[-2] == str(draft.resolve()) and cmd[-1] == str(out.resolve())


def test_loai_chua_co_duong_xuat_thi_bao_ro(tmp_path):
    draft = tmp_path / "a.md"
    draft.write_text("Nội dung.", encoding="utf-8")
    with pytest.raises(export_format.ExportError) as e:
        export_format.command({"key": "x", "scripts": {}, "export_format": None}, draft, tmp_path / "a.docx")
    assert e.value.code == 2


# ---------- query_graph.py ----------

def test_hoi_do_thi_tra_danh_sach_rong_khi_chua_bat():
    assert query_graph.past_documents("investment-procurement", "Tổng Giám đốc") == []
    assert query_graph.evidence_candidates(["Chi phí nằm trong ngân sách năm."]) == []


# ---------- SKILL.md ----------

def _steps():
    yaml = pytest.importorskip("yaml")
    text = (SKILL / "SKILL.md").read_text(encoding="utf-8")
    body = re.search(r"```yaml\n(.*?)\n```", text, re.DOTALL).group(1)
    return yaml.safe_load(body)["steps"]


def test_skill_co_27_nut_va_canh_tro_dung_nut():
    steps = _steps()
    names = [s["name"] for s in steps]
    assert len(names) == 27 and len(set(names)) == 27
    assert names[0] == "start-run" and names[-1] == "end-run"
    for s in steps:
        for dep in s.get("depends_on", []):
            assert dep in names, f"{s['name']} trỏ nút không có: {dep}"


def test_moi_nut_script_tro_file_co_that():
    for s in _steps():
        if "script" in s:
            assert (SKILL / s["script"]).exists(), f"{s['name']}: thiếu {s['script']}"


# ---------- Ca hồi quy từ lượt review mã ----------

def test_so_dan_xuat_giu_phan_thap_phan():
    rows = [{"id": "a", "value": "2,5"}, {"id": "b", "value": "1"},
            {"id": "c", "value": None, "formula": {"op": "sum", "of": ["a", "b"]}},
            {"id": "d", "value": None, "formula": {"op": "diff", "of": ["a", "b"]}}]
    out = {r["id"]: r["value"] for r in ev.derive(rows)}
    assert out["c"] == "3,5" and out["d"] == "1,5"


def test_phep_chia_lay_thuong_lam_tron_mot_chu_so():
    rows = [{"id": "nguoi", "value": "58"}, {"id": "tk", "value": "36"},
            {"id": "moi-tk", "value": None, "formula": {"op": "quotient", "of": ["nguoi", "tk"]}}]
    assert ev.derive(rows)[2]["value"] == "1,6"
    rows[1]["value"] = "0"
    with pytest.raises(ev.EvidenceError):
        ev.derive(rows)


def test_phep_nhan_nhieu_dong():
    rows = [{"id": "gia", "value": "1.200"}, {"id": "ty-gia", "value": "25.920"},
            {"id": "thue", "value": "1,1"}, {"id": "phi", "value": "1,03"},
            {"id": "mot-tk", "value": None, "formula": {"op": "product", "of": ["gia", "ty-gia", "thue", "phi"]}}]
    assert ev.derive(rows)[4]["value"] == "35.240.832"


def test_cong_thuc_bac_cau_dung_so_vua_tinh():
    rows = [{"id": "d", "value": "999", "formula": {"op": "diff", "of": ["c", "a"]}},
            {"id": "a", "value": "1.000"}, {"id": "b", "value": "500"},
            {"id": "c", "value": None, "formula": {"op": "sum", "of": ["a", "b"]}}]
    out = {r["id"]: r["value"] for r in ev.derive(rows)}
    assert out["c"] == "1.500" and out["d"] == "500"


@pytest.mark.parametrize("rows", [
    [{"id": "a", "value": "1"}, {"id": "b", "value": "0"},
     {"id": "r", "value": None, "formula": {"op": "ratio", "of": ["a", "b"]}}],
    [{"id": "s", "value": None, "formula": {"op": "sum", "of": []}}],
    [{"id": "x", "value": None, "formula": {"op": "sum", "of": ["y"]}},
     {"id": "y", "value": None, "formula": {"op": "sum", "of": ["x"]}}],
    [{"id": "k", "value": None, "formula": "sum"}],
])
def test_cong_thuc_hong_thi_bao_loi_doc_duoc(rows):
    with pytest.raises(ev.EvidenceError):
        ev.derive(rows)


@pytest.mark.parametrize("text, expected", [
    ("1.250.000.000", "1250000000"), ("12,5%", "12.5"), ("-1.200", "-1200"), ("0,25", "0.25"), ("42", "42"),
])
def test_doc_so_viet_kieu_viet_nam(text, expected):
    assert str(ev.to_number(text)) == expected


@pytest.mark.parametrize("text", ["1.5", "1.234.5", "1e5", "NaN", "Infinity", "", "mười"])
def test_so_viet_sai_kieu_thi_tu_choi(text):
    with pytest.raises(ev.EvidenceError):
        ev.to_number(text)


def test_mot_dong_nhieu_loi_thi_bao_het():
    rows = [{"id": "e1", "claim": "9", "relation": "x", "content": "c", "source_kind": "bad", "status": "zzz"}]
    rep = ev.validate(rows, {"1": "a"})
    assert len(rep["errors"]) == 4


def test_dong_dang_cho_phai_co_nguoi_giu_va_ma_dong_khong_trung():
    rows = _rows()
    rows[1].update(status="waiting", value=None, owner=None)
    rows.append(dict(rows[0]))
    rep = ev.validate(rows, ev.goal_claims(GOAL))
    assert any("owner" in e for e in rep["errors"])
    assert any("trùng" in e for e in rep["errors"])


def test_bang_luan_diem_hai_cot_van_doc_duoc():
    claims = ev.goal_claims("## Mạch kể\n| Số | Luận điểm |\n|---|---|\n| 1 | Câu a |\n| 2 | Câu b | c |\n")
    assert claims == {"1": "Câu a", "2": "Câu b"}


def test_file_du_lieu_hong_thi_bao_loi_khong_vang(tmp_path, capsys):
    d = dossier.start(tmp_path, "Hồ sơ hỏng", "ops-report", "Tổng Giám đốc", "run-1")
    (d / "evidence.json").write_text("{không phải json", encoding="utf-8")
    assert ev.main(["validate", "--dossier", str(d)]) == 1
    assert "LỖI" in capsys.readouterr().err
    (d / "evidence.json").write_text('{"a": 1}', encoding="utf-8")
    assert ev.main(["derive", "--dossier", str(d)]) == 1
    assert check_draft.main(["numbers", "--dossier", str(d), "--draft", str(d / "khong-co.md")]) == 1


def test_so_am_va_so_tron_nam_van_bi_soat():
    rows = [{"id": "a", "value": "1.200"}]
    assert [f["number"] for f in check_draft.unknown_numbers("Chênh lệch -1.200 việc.", rows)] == ["-1.200"]
    assert [f["number"] for f in check_draft.unknown_numbers("Có 2000 người tham gia.", [])] == ["2000"]
    assert check_draft.unknown_numbers("Kế hoạch năm 2027 và Quý 3/2026.", []) == []


def test_so_sanh_theo_gia_tri_khong_theo_chuoi():
    rows = [{"id": "a", "value": "12,5"}, {"id": "b", "value": "Tổng 3.400.000.000 đồng"}]
    assert check_draft.unknown_numbers("Tăng 12,5% lên 3.400.000.000 đồng.", rows) == []


def test_so_trong_de_muc_cung_bi_soat():
    found = check_draft.unknown_numbers("## Chi 5.600.000 đồng\n", [])
    assert [f["number"] for f in found] == ["5.600.000"]


def test_so_viet_kieu_anh_duoc_bao_la_sai_kieu():
    found = check_draft.unknown_numbers("Tăng 12.5% và đạt 1,234,567 lượt.", [])
    assert {f["number"] for f in found} == {"12.5%", "1,234,567"}
    assert all(f["code"] == "malformed-number" for f in found)


def test_cham_lai_mot_lop_thi_thay_ket_qua_cu(tmp_path):
    path = tmp_path / "findings.json"
    check_draft.record(path, "numbers", [{"code": "unknown-number", "where": "dòng 3", "detail": "1"}])
    check_draft.record(path, "form", [{"code": "missing-block", "where": "cả bài", "detail": "x"}])
    check_draft.record(path, "numbers", [])
    assert [f["layer"] for f in json.loads(path.read_text(encoding="utf-8"))] == ["form"]


def test_goi_khuon_thieu_file_thi_lop_hinh_thuc_khong_bao_dat(tmp_path, monkeypatch):
    draft = tmp_path / "d.md"
    draft.write_text("Nội dung.", encoding="utf-8")
    assert check_draft.main(["form", "--dossier", str(tmp_path), "--draft", str(draft),
                             "--type", "loai-khong-co"]) == 2
    monkeypatch.setattr(check_draft.load_type_package, "load",
                        lambda key: {"key": key, "blocks": [], "missing_files": ["/khong/co.json"]})
    assert check_draft.main(["form", "--dossier", str(tmp_path), "--draft", str(draft), "--type", "x"]) == 3


@pytest.mark.parametrize("title", ["../ngoai", "/tmp/x", "Báo cáo Q3/2026", "", "a\\b"])
def test_ten_van_ban_khong_duoc_thoat_khoi_thu_muc_cha(tmp_path, title):
    with pytest.raises(dossier.DossierError):
        dossier.start(tmp_path, title, "ops-report", "Tổng Giám đốc", "run-1")


def test_doc_cap_gia_tri_tu_dong_lenh():
    assert dossier.parse_pairs(["frameworks=a, b", "edited_sentence_ratio=0,25", "outcome=được duyệt"]) == {
        "frameworks": ["a", "b"], "edited_sentence_ratio": 0.25, "outcome": "được duyệt"}
    for bad in (["period"], ["edited_sentence_ratio=2"], ["edited_sentence_ratio=x"]):
        with pytest.raises(dossier.DossierError):
            dossier.parse_pairs(bad)


def test_xuat_khi_thieu_ban_nhap_hoac_thieu_script_thi_bao_ro(tmp_path):
    pkg = {"key": "x", "scripts": {"export": str(tmp_path / "khong-co.py")}, "export_format": "docx"}
    draft = tmp_path / "a.md"
    draft.write_text("x", encoding="utf-8")
    with pytest.raises(export_format.ExportError):
        export_format.command(pkg, draft, tmp_path / "a.docx")
    with pytest.raises(export_format.ExportError):
        export_format.command(ltp.load("investment-procurement", SKILL), tmp_path / "thieu.md", tmp_path / "a.docx")


# ---------- ghi loại văn bản đã chọn vào sổ chạy (mắt xích khuôn sản phẩm) ----------

def _so_chay(path):
    return [json.loads(l) for l in path.read_text(encoding="utf-8").splitlines()]


def test_nap_goi_ghi_loai_da_chon_vao_so_chay(tmp_path, monkeypatch):
    so = tmp_path / "runs.jsonl"
    monkeypatch.setenv("QNOS_SKILL_RUNS", str(so))
    assert ltp.main(["investment-procurement", "--run", "R1"]) == 0
    rec = _so_chay(so)[-1]
    assert (rec["event"], rec["run_id"], rec["node"], rec["branch"], rec["status"]) == \
        ("step", "R1", "load-type-package", "investment-procurement", "ok")


def test_nap_goi_loai_chua_dang_ky_van_ghi_so_chay(tmp_path, monkeypatch):
    so = tmp_path / "runs.jsonl"
    monkeypatch.setenv("QNOS_SKILL_RUNS", str(so))
    assert ltp.main(["thi-diem-phuong-thuc", "--run", "R2"]) == 2
    rec = _so_chay(so)[-1]
    assert (rec["branch"], rec["status"]) == ("thi-diem-phuong-thuc", "fail")


def test_nap_goi_khong_co_run_thi_khong_ghi(tmp_path, monkeypatch):
    so = tmp_path / "runs.jsonl"
    monkeypatch.setenv("QNOS_SKILL_RUNS", str(so))
    ltp.main(["investment-procurement"])
    assert not so.exists()


# ---------- tên giải pháp theo dạng "Tên: Nghĩa" (phiếu đề xuất duyệt 18/12/2026) ----------

def test_ten_giai_phap_thieu_phan_nghia_bi_bat():
    draft = ("Giải pháp thứ nhất là **Chuẩn hóa dữ liệu khách hàng**, trả lời vấn đề thứ hai.\n"
             "**Slide 9: Giải pháp hai: Dọn quy trình duyệt**\n")
    found = check_draft.unnamed_solutions(draft)
    assert [f["where"] for f in found] == ["dòng 1", "dòng 2"]
    assert found[0]["code"] == "solution-name-without-meaning"


def test_ten_giai_phap_co_phan_nghia_thi_dat():
    draft = ("Giải pháp thứ nhất là **Chuẩn hóa dữ liệu khách hàng: gom hồ sơ khách từ năm hệ về "
             "một kho và chốt một mã khách dùng chung**.\n"
             "**Slide 9: Giải pháp một: Chuẩn hóa dữ liệu khách hàng**\n")
    assert check_draft.unnamed_solutions(draft) == []


def test_phan_nghia_qua_ngan_van_bi_bat():
    draft = "Giải pháp ba: Một nền tảng chung: dùng chung.\n"
    assert len(check_draft.unnamed_solutions(draft)) == 1


def test_cau_nhac_giai_phap_khong_co_ten_thi_bo_qua():
    draft = ("Giải pháp một đảm nhận thiết kế lại cách làm.\n"
             "Giải pháp 1 (khuyến nghị): duyệt.\n")
    assert check_draft.unnamed_solutions(draft) == []
