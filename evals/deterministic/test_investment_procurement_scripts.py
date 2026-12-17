"""Bộ đề cho ba script của gói khuôn tờ trình đầu tư mua sắm trong skill write-document.

Dữ liệu tổng hợp, tái hiện đúng các mẫu lỗi đã gặp trong tờ trình thật (số và chữ
lệch nhau, mục trùng số, ngày không có thật, viện luật đã bị thay); số liệu thật
của mẫu không đưa vào repo công khai.
"""

import json
import sys
from pathlib import Path

import pytest

SKILL = Path(__file__).resolve().parents[2] / "skills" / "write-document"
sys.path.insert(0, str(SKILL / "scripts"))

import check_memo  # noqa: E402
import compute_budget as cb  # noqa: E402
import export_memo_docx as export_docx  # noqa: E402


@pytest.mark.parametrize("n, words", [
    (0, "Không đồng"),
    (21, "Hai mươi mốt đồng"),
    (25, "Hai mươi lăm đồng"),
    (15, "Mười lăm đồng"),
    (14, "Mười bốn đồng"),
    (24, "Hai mươi tư đồng"),
    (105, "Một trăm linh năm đồng"),
    (1015, "Một nghìn, không trăm mười lăm đồng"),
    (2_000_005, "Hai triệu, không trăm linh năm đồng"),
    (12_030_000_162, "Mười hai tỷ, không trăm ba mươi triệu, một trăm sáu mươi hai đồng"),
    (1_000_000_000_000, "Một nghìn tỷ đồng"),
])
def test_doc_so_thanh_chu_theo_khuon_quyet_dinh(n, words):
    assert cb.vnd_words(n) == words


def test_dinh_dang_so_ngan_nghin_bang_dau_cham():
    assert cb.fmt(1234567890) == "1.234.567.890"


def _capital():
    return {
        "funding": "capital", "vat_status": "included",
        "rules": {"vat_rate_default": 0.1, "supervision_rate_of_management": 0.2, "contingency_rate": 0.05},
        "items": [
            {"name": "Phần mềm", "group": "equipment", "amount": 1_000_000_000, "vat_rate": 0, "basis": "b"},
            {"name": "Quản lý dự án", "group": "management", "amount": 10_000_000, "vat_rate": 0, "basis": "b"},
            {"name": "Tư vấn", "group": "consulting", "amount": 20_000_001.4, "basis": "b"},
            {"name": "Kiểm toán", "group": "other", "amount": 3_000_000, "basis": "b"},
        ],
        "allocation": {"periods": ["Q1", "Q2", "Q3"],
                       "shares": {k: [0.3, 0.3, 0.4] for k in
                                  ("equipment", "management", "consulting", "other", "contingency")}},
    }


def test_von_dau_tu_tinh_giam_sat_va_du_phong_lam_tron_len():
    out = cb.compute(_capital())
    g = out["capital_groups"]
    assert out["errors"] == []
    assert g["management"]["supervision"] == 2_000_000
    assert g["management"]["total"] == 12_000_000
    assert g["consulting"]["total"] == 20_000_001 + 2_000_000  # thuế tính trên số chưa làm tròn
    base = 1_000_000_000 + 12_000_000 + 22_000_001 + 3_300_000
    assert g["contingency"]["total"] == -(-base * 5 // 100)  # làm tròn LÊN
    assert out["grand_total"] == base + g["contingency"]["total"]


def test_phan_bo_theo_ky_tong_khop_tuyet_doi():
    out = cb.compute(_capital())
    a = out["allocation"]
    assert sum(a["per_period"]) == out["grand_total"]
    for key, vals in a["rows"].items():
        assert sum(vals) == out["capital_groups"][key]["total"], key


def test_phan_bo_ty_le_khong_cong_ra_mot_la_loi():
    data = _capital()
    data["allocation"]["shares"]["equipment"] = [0.3, 0.3, 0.3]
    assert any("cộng lại" in e for e in cb.compute(data)["errors"])


def _operating(**budget):
    return {
        "funding": "operating", "vat_status": "not_subject", "rules": {"vat_rate_default": 0},
        "items": [{"name": "Thuê ngoài", "unit": "MM", "qty": 10, "unit_price": 40_000_000, "basis": "b"}],
        "annual_budget": {"plan": 1_000_000_000, "accepted": 300_000_000, "open_contracts": 100_000_000, **budget},
    }


def test_ngan_sach_con_lai_bang_ke_hoach_tru_da_dung_tru_de_xuat():
    b = cb.compute(_operating())["annual_budget"]
    assert (b["used"], b["remaining"]) == (400_000_000, 200_000_000)


def test_da_dung_lech_tong_hai_phan_la_loi():
    out = cb.compute(_operating(used=450_000_000))
    assert any("đã dùng" in e for e in out["errors"])


def test_vuot_ngan_sach_nam_la_loi():
    data = _operating()
    data["items"][0]["qty"] = 20
    assert any("vượt" in e for e in cb.compute(data)["errors"])


def test_hang_muc_thieu_so_cu_la_loi():
    data = _operating()
    del data["items"][0]["basis"]
    assert any("basis" in e for e in cb.compute(data)["errors"])


def test_ngoai_te_quy_doi_theo_ty_gia():
    data = {"funding": "operating", "vat_status": "not_subject", "rules": {"vat_rate_default": 0},
            "fx": {"currency": "RMB", "rate_vnd": 3000},
            "items": [{"name": "Đối tác", "qty": 10, "unit_price": 2000, "currency": "RMB", "basis": "b"}]}
    out = cb.compute(data)
    assert out["grand_total"] == 60_000_000
    assert out["fx_total"]["amount"] == 20000


def test_npv_irr_hoan_von_co_chiet_khau():
    data = _operating()
    data["cash_flow"] = {"discount_rate": 0.1, "net": [-100, 60, 60]}
    c = cb.compute(data)["cash_flow"]
    assert c["npv"] == 4
    assert c["irr"] == pytest.approx(0.1307, abs=1e-4)
    assert c["discounted_payback_years"] == pytest.approx(1 + (100 - 60 / 1.1) / (60 / 1.21), abs=1e-9)


MEMO = """---
objective: "Tờ trình mẫu cho bộ đề"
status: "nháp"
loai: "bao-cao"
---
# (C) Tờ trình — mẫu

**File này là gì:** mẫu.

**Dùng khi nào:** chạy bộ đề.

**Đứng đâu:** không.

> [!note]- Luật vận hành (cho Claude)
> Dòng cho máy, có số 999.999.999 không được tính.

## Kết luận trước

Tóm tắt có số 888.888.888 không được tính.

| TRUNG TÂM CÔNG NGHỆ<br>Số: /TTr-VDF-TTCN | **CỘNG HÒA XÃ HỘI CHỦ NGHĨA VIỆT NAM** |
|---|---|

**TỜ TRÌNH**

**Về việc phê duyệt kinh phí thuê ngoài**

Kính gửi: Tổng Giám đốc Tổng Công ty.

Căn cứ kế hoạch năm 2027 đã được phê duyệt;

Căn cứ chức năng, nhiệm vụ của Trung tâm Công nghệ,

Trung tâm Công nghệ kính trình Tổng Giám đốc xem xét, phê duyệt kinh phí thuê ngoài, cụ thể như sau:

## I. SỰ CẦN THIẾT

Thực trạng có số đo.

## II. MỤC TIÊU VÀ PHẠM VI

**Phạm vi phê duyệt:** chỉ phần thuê ngoài năm 2027.

## III. NỘI DUNG VÀ KINH PHÍ ĐỀ XUẤT

### 1. Hạng mục và kinh phí

Tổng kinh phí: 400.000.000 đồng.
(Bằng chữ: Bốn trăm triệu đồng).

### 2. Nguồn kinh phí

Nguồn kinh phí: chi phí sản xuất kinh doanh năm 2027. Ngân sách còn lại: 200.000.000 đồng.

Thời gian thực hiện: 12 tháng, thanh toán theo nghiệm thu, mốc tổng kết 31/12/2027.

## IV. HIỆU QUẢ

Tiết kiệm có số đo gốc.

## V. TỔ CHỨC THỰC HIỆN

### 1. Phân công

- Trung tâm Công nghệ chủ trì.

## VI. ĐỀ XUẤT, KIẾN NGHỊ

Không.

Trung tâm Công nghệ kính trình Tổng Giám đốc xem xét, phê duyệt./.

| ***Nơi nhận:***<br>- Như trên; | **GIÁM ĐỐC** |
|---|---|

## Bảng thuật ngữ

| Thuật ngữ | Nghĩa |
|---|---|
| MM | người-tháng, 777.777.777 không được tính |

## Căn cứ

Bảng căn cứ.
"""


@pytest.fixture()
def computed(tmp_path):
    out = cb.compute(_operating())
    p = tmp_path / "computed.json"
    p.write_text(json.dumps(out, ensure_ascii=False), encoding="utf-8")
    return out


def _run(tmp_path, text, computed):
    memo = tmp_path / "memo.md"
    memo.write_text(text, encoding="utf-8")
    return check_memo.run(memo, computed, "investment-procurement", computed["funding"])


def _errors(rep, check):
    return [i for i in rep.items if i["level"] == "error" and i["check"] == check]


def test_to_trinh_du_khoi_va_khop_so_thi_dat(tmp_path, computed):
    rep = _run(tmp_path, MEMO, computed)
    assert rep.count("error") == 0, rep.items
    # callout và Bảng thuật ngữ không bị soát; Kết luận trước thì có, vì Giám đốc đọc số ở đó
    assert not any("999" in i["message"] or "777" in i["message"] for i in rep.items)
    assert any("888.888.888" in i["message"] for i in rep.items if i["level"] == "warning")


def test_bang_chu_lay_tu_ban_tinh_cu_bi_bat(tmp_path, computed):
    bad = MEMO.replace("Bốn trăm triệu đồng", "Ba trăm tám mươi triệu đồng")
    assert _errors(_run(tmp_path, bad, computed), "words")


def test_bang_chu_viet_bien_the_vung_mien_van_khop(tmp_path, computed):
    ok = MEMO.replace("Bốn trăm triệu đồng", "bốn trăm triệu đồng chẵn")
    assert not _errors(_run(tmp_path, ok, computed), "words")


def test_thieu_tong_kinh_phi_bi_bat(tmp_path, computed):
    bad = MEMO.replace("Tổng kinh phí: 400.000.000 đồng.", "Tổng kinh phí: xem bảng.")
    assert _errors(_run(tmp_path, bad, computed), "money")


def test_so_tien_la_bi_canh_bao(tmp_path, computed):
    rep = _run(tmp_path, MEMO.replace("Thực trạng có số đo.", "Năm trước chi 123.456.789 đồng."), computed)
    assert any(i["check"] == "money" and "123.456.789" in i["message"] for i in rep.items)


def test_hai_muc_cung_so_la_ma_bi_bat(tmp_path, computed):
    bad = MEMO.replace("## III. NỘI DUNG", "## II. NỘI DUNG")
    assert _errors(_run(tmp_path, bad, computed), "numbering")


def test_muc_con_trung_so_bi_bat(tmp_path, computed):
    bad = MEMO.replace("### 2. Nguồn kinh phí", "### 1. Nguồn kinh phí")
    assert _errors(_run(tmp_path, bad, computed), "numbering")


def test_ngay_khong_co_that_bi_bat(tmp_path, computed):
    assert _errors(_run(tmp_path, MEMO.replace("31/12/2027", "30/02/2027"), computed), "date")


def test_vien_luat_da_bi_thay_bi_bat(tmp_path, computed):
    bad = MEMO.replace("Căn cứ kế hoạch năm 2027", "Căn cứ Luật Đầu tư số 67/2014/QH13;\n\nCăn cứ kế hoạch năm 2027")
    assert _errors(_run(tmp_path, bad, computed), "legal")


def test_o_chua_dien_la_loi_the_html_thi_khong(tmp_path, computed):
    rep = _run(tmp_path, MEMO.replace("Thực trạng có số đo.", "<thực trạng bằng số> và <br> xuống dòng"), computed)
    slots = _errors(rep, "slot")
    assert len(slots) == 1 and "thực trạng" in slots[0]["message"]


def test_o_cho_chot_chi_la_canh_bao(tmp_path, computed):
    rep = _run(tmp_path, MEMO.replace("12 tháng", "⟨chờ chốt: thời gian⟩"), computed)
    assert rep.count("error") == 0
    assert any(i["check"] == "pending" for i in rep.items)


def test_thieu_noi_nhan_va_cau_ket_bi_bat(tmp_path, computed):
    bad = MEMO.replace("xem xét, phê duyệt./.", "xem xét.").replace("Nơi nhận", "Gửi")
    msgs = [i["message"] for i in _errors(_run(tmp_path, bad, computed), "block")]
    assert any("Câu kết" in m for m in msgs) and any("Nơi nhận" in m for m in msgs)


def test_nhanh_von_dau_tu_doi_khoi_thong_tin_chung_du_an(tmp_path):
    memo = tmp_path / "memo.md"
    memo.write_text(MEMO, encoding="utf-8")
    rep = check_memo.run(memo, None, "investment-procurement", "capital")
    msgs = [i["message"] for i in rep.items if i["check"] == "block"]
    assert any("Thông tin chung dự án" in m for m in msgs)
    assert any("Tổng mức đầu tư" in m for m in msgs)


def test_ban_docx_bo_phan_danh_cho_vault():
    kept = export_docx.strip_vault_parts(MEMO)
    for gone in ("File này là gì", "Luật vận hành", "Kết luận trước", "Bảng thuật ngữ", "## Căn cứ", "(C) Tờ trình"):
        assert gone not in kept, gone
    assert "TỜ TRÌNH" in kept and "Căn cứ kế hoạch năm 2027" in kept and "./." in kept


def test_docx_can_giua_dong_to_trinh_va_trich_yeu():
    xml = ('<w:body><w:p><w:r><w:t>TỜ TRÌNH</w:t></w:r></w:p>'
           '<w:p><w:pPr><w:pStyle w:val="x"/></w:pPr><w:r><w:t>Về việc A</w:t></w:r></w:p>'
           '<w:p><w:r><w:t>Căn cứ B</w:t></w:r></w:p></w:body>')
    out = export_docx.center_titles(xml)
    assert out.count('<w:jc w:val="center"/>') == 2
    assert "Căn cứ B" in out.split('<w:jc w:val="center"/>')[-1]


def test_thieu_trang_thai_thue_la_loi():
    data = _operating()
    del data["vat_status"]
    assert any("vat_status" in e for e in cb.compute(data)["errors"])


def test_khong_chiu_thue_ma_co_thue_la_loi():
    data = _operating()
    data["items"][0]["vat_rate"] = 0.1
    assert any("not_subject" in e for e in cb.compute(data)["errors"])


def test_hang_muc_thieu_thue_suat_khi_khong_co_mac_dinh_la_loi():
    data = _operating()
    del data["rules"]["vat_rate_default"]
    assert any("vat_rate" in e for e in cb.compute(data)["errors"])


def test_ghi_chu_thue_khong_lot_cau_dan_agent():
    out = cb.compute(_operating())
    assert out["vat_note"] == "không chịu thuế GTGT"
    assert "ghi rõ trong tờ trình" not in out["markdown"]


def test_ngan_sach_thieu_ke_hoach_bao_loi_khong_van_python():
    data = _operating()
    del data["annual_budget"]["plan"]
    out = cb.compute(data)
    assert out["annual_budget"] is None and any("plan" in e for e in out["errors"])


def test_ngan_sach_chi_co_ke_hoach_khong_bia_so_da_dung():
    data = _operating()
    data["annual_budget"] = {"plan": 1_000_000_000}
    out = cb.compute(data)
    assert out["annual_budget"] is None and any("used" in e for e in out["errors"])


def test_von_dau_tu_bat_buoc_ghi_nhom_chi_phi():
    data = _capital()
    del data["items"][0]["group"]
    assert any("group" in e for e in cb.compute(data)["errors"])


def test_bang_hang_muc_von_dau_tu_cong_ra_tong():
    out = cb.compute(_capital())
    table = out["markdown"].split("\n\n")[0].splitlines()[2:-1]
    total = sum(int(r.split("|")[6].strip().replace(".", "")) for r in table)
    assert total == out["grand_total"]
    assert any("dự phòng" in r for r in table) and any("giám sát" in r for r in table)


def test_so_ngoai_te_in_kieu_viet_nam():
    data = {"funding": "operating", "vat_status": "not_subject",
            "fx": {"currency": "USD", "rate_vnd": 25400},
            "items": [{"name": "Đối tác", "qty": 120, "unit_price": 1500, "currency": "USD",
                       "vat_rate": 0, "basis": "b"}]}
    md = cb.compute(data)["markdown"]
    assert "180.000 USD" in md and "1.500 USD" in md and "180,000" not in md and ".0 " not in md


def test_dong_tong_kinh_phi_ghi_sai_so_la_loi(tmp_path, computed):
    bad = MEMO.replace("(Bằng chữ: Bốn trăm triệu đồng).", "(Bằng chữ: Bốn trăm triệu đồng).\n\n| 1 | 400.000.000 |") \
              .replace("Tổng kinh phí: 400.000.000 đồng.", "Tổng kinh phí: 300.000.000 đồng.")
    assert [i for i in _errors(_run(tmp_path, bad, computed), "money") if "Tổng kinh phí" in i["message"]]


def test_so_viet_gon_lech_bi_canh_bao(tmp_path, computed):
    ok = _run(tmp_path, MEMO.replace("Thực trạng có số đo.", "Khoản chi 0,4 tỷ đồng."), computed)
    assert not [i for i in ok.items if "viết gọn" in i["message"]]
    bad = _run(tmp_path, MEMO.replace("Thực trạng có số đo.", "Khoản chi 4,57 tỷ đồng."), computed)
    assert [i for i in bad.items if "viết gọn" in i["message"]]


def test_so_ngoai_te_go_tay_bi_canh_bao(tmp_path):
    data = {"funding": "operating", "vat_status": "not_subject", "fx": {"currency": "USD", "rate_vnd": 25000},
            "items": [{"name": "Đối tác", "qty": 10, "unit_price": 1000, "currency": "USD", "vat_rate": 0, "basis": "b"}]}
    c = cb.compute(data)
    memo = MEMO.replace("400.000.000", "250.000.000").replace("Bốn trăm triệu", "Hai trăm năm mươi triệu") \
               .replace("Ngân sách còn lại: 200.000.000 đồng.", "") \
               .replace("Thực trạng có số đo.", "Báo giá 10.000 USD, đơn giá 1.000 USD, sai là 12.000 USD.")
    msgs = [i["message"] for i in _run(tmp_path, memo, c).items if "ngoại tệ" in i["message"]]
    assert len(msgs) == 1 and "12.000 USD" in msgs[0]


def test_muc_trung_khong_keo_loi_day_chuyen(tmp_path, computed):
    """Một mục trùng số chỉ báo ở chỗ trùng và chỗ nối tiếp, mục đánh số đúng phía sau không bị báo."""
    bad = MEMO.replace("## IV. HIỆU QUẢ", "## III. HIỆU QUẢ")
    msgs = [i["message"] for i in _errors(_run(tmp_path, bad, computed), "numbering")]
    assert msgs[0].startswith("mục La Mã III đứng ngay sau mục III")
    assert not any(m.startswith("mục La Mã VI") for m in msgs)


def test_nhanh_von_truyen_vao_khac_computed_la_loi(tmp_path, computed):
    memo = tmp_path / "memo.md"
    memo.write_text(MEMO, encoding="utf-8")
    rep = check_memo.run(memo, computed, "investment-procurement", "capital")
    assert [i for i in rep.items if i["check"] == "funding" and i["level"] == "error"]


def test_tieu_de_con_trong_ket_luan_truoc_khong_lot_vao_than(tmp_path, computed):
    memo = MEMO.replace("Tóm tắt có số 888.888.888 không được tính.",
                        "Tóm tắt.\n\n### Bảng thông số\n\n| Thông số | Giá trị |\n|---|---|\n| Kính gửi | Tổng Giám đốc |")
    rep = _run(tmp_path, memo, computed)
    assert not _errors(rep, "order"), rep.items
    kept = export_docx.strip_vault_parts(memo)
    assert "Bảng thông số" not in kept


def test_dong_can_cu_sai_dau_bi_canh_bao(tmp_path, computed):
    bad = MEMO.replace("của Trung tâm Công nghệ,\n", "của Trung tâm Công nghệ.\n")
    assert [i for i in _run(tmp_path, bad, computed).items if i["check"] == "legal-basis"]


def test_docx_doi_moc_ngat_dong_va_dat_le_a4():
    xml = "<w:body><w:p><w:r><w:t>A@@BR@@B</w:t></w:r></w:p></w:body>"
    out = export_docx.set_page(export_docx.restore_breaks(xml))
    assert "<w:br/>" in out and "@@BR@@" not in out
    assert '<w:pgSz w:w="11906" w:h="16838"/>' in out and 'w:left="1701"' in out
    again = export_docx.set_page(out)
    assert again.count("<w:pgMar ") == 1


def test_gach_dau_dong_can_cu_trong_than_bai_khong_tinh_la_dong_can_cu(tmp_path, computed):
    memo = MEMO.replace("Thực trạng có số đo.", "- **Căn cứ quyết định:** báo cáo so sánh hai phương án.")
    assert not [i for i in _run(tmp_path, memo, computed).items if i["check"] == "legal-basis"]


def test_bang_nguon_theo_khoi_tro_dung_cho_co_that_trong_vault():
    """Mục 8 của khuôn trỏ đường dẫn trong vault; vault đổi chỗ thì ca này đỏ để sửa bảng."""
    import re
    from llmops.config import VAULT_QN_OS
    if not VAULT_QN_OS.exists():
        pytest.skip("máy không có vault")
    text = (SKILL / "references" / "investment-procurement.md").read_text(encoding="utf-8")
    section = text[text.index("## 8. Nguồn theo khối"):].split("\n## 9.")[0]
    paths = {p for p in re.findall(r"`([^`]+)`", section)
             if "/" in p and not p.startswith(("references/", "QN OS/"))}
    assert paths
    missing = sorted(p for p in paths if not (VAULT_QN_OS / p).exists())
    assert not missing, missing


def test_thue_chua_ro_sinh_o_cho_chot_khong_bia():
    data = _operating()
    data["vat_status"] = "unknown"
    out = cb.compute(data)
    assert out["errors"] == [] and out["vat_note"].startswith("⟨chờ chốt")


def test_so_viet_gon_bang_ngoai_te_khong_bi_doc_la_tien_dong(tmp_path, computed):
    memo = MEMO.replace("Thực trạng có số đo.", "Giá trị AI ước tính 1,5 tỷ USD, khoảng 750 triệu SGD.")
    assert not [i for i in _run(tmp_path, memo, computed).items if "viết gọn" in i["message"]]
