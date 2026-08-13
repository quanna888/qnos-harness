"""Bộ đề máy cho hồ sơ soát — thu hẹp phạm vi theo diff, đối chiếu phán xử cũ."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from llmops import review_scope as R

FILE_MAU = """---
objective: "x"
---
# (C) D — Applications Map

Mở đầu ba câu.

## 1. Cách đọc bảng

Khai format từng cột.

## 2. Danh mục hệ thống

| Mã | Tên |
|---|---|
| PAY-01 | Core Payment |

## 3. Quy tắc cấp mã

Nội dung.
"""


def test_boc_ten_muc_kem_so_dong():
    muc = R.sections_of(FILE_MAU)
    ten = [t for _, t in muc]
    assert ten == ["1. Cách đọc bảng", "2. Danh mục hệ thống", "3. Quy tắc cấp mã"]
    assert muc[0][0] == 8          # dòng 1-based của tiêu đề đầu tiên


def test_doc_so_dong_da_doi_tu_hunk_header():
    diff = (
        "diff --git a/f.md b/f.md\n"
        "@@ -12,0 +13,2 @@\n"
        "+dòng mới\n"
        "+dòng mới nữa\n"
        "@@ -30 +32 @@\n"
        "-cũ\n"
        "+mới\n"
    )
    assert R.changed_line_numbers(diff) == {13, 14, 32}


def test_hunk_xoa_sach_van_tinh_la_cham_vao_muc():
    """`+20,0` = xoá hết, không còn dòng mới nào — vẫn phải quy về mục chứa dòng 20."""
    assert R.changed_line_numbers("@@ -20,3 +20,0 @@\n") == {20}


def test_quy_dong_da_doi_ve_dung_muc():
    assert R.sections_touched(FILE_MAU, {13}) == ["2. Danh mục hệ thống"]
    assert R.sections_touched(FILE_MAU, {9, 18}) == ["1. Cách đọc bảng", "3. Quy tắc cấp mã"]


def test_doi_o_phan_dau_file_thi_bao_dau_file():
    assert R.sections_touched(FILE_MAU, {5}) == [R.HEAD_SECTION]


def test_chuan_hoa_trich_bo_dinh_dang_va_hoa_thuong():
    a = R.normalize_quote('ô **"Deposit Core"**   ở   mục 2')
    b = R.normalize_quote('ô "deposit core" ở mục 2')
    assert a == b


def test_boc_khoa_tu_dong_finding():
    dong = ('[luật 4 / trục 1] | (C) D — Applications Map.md | mục "2. Danh mục hệ thống", '
            'ô "Deposit Core" | người mới không đoán được | ghi kèm tên hệ')
    k = R.finding_key(dong)
    assert k["rule"] == "4"
    assert "deposit core" in k["where"]
    assert R.finding_key("dòng rác không theo khuôn") is None


def test_boc_khoa_tu_dang_thuc_te_agent_viet():
    """Ca hồi quy từ lượt soát thật đầu tiên: 20/20 finding rơi vào `unparsed`.

    Prompt đọc lạnh gọi bốn trục bằng TÊN (phần tử · ngang · dọc · toàn cục) ở
    phần hướng dẫn quét, nên agent viết «trục dọc» chứ không viết «trục 3». Nó
    cũng gộp nhiều luật («luật 2 + 6») và có finding không mang số luật nào
    («loai ↔ khung mục»). Máy đọc phải nhận đủ các dạng đó.
    """
    ca = [
        ('[luật 4 + khuôn-trước-dữ-liệu / trục dọc] | f.md | dòng 37 khuôn cột | a | b', "4"),
        ('[luật 2 + 6 / trục dọc] | f.md | dòng 137 quy tắc tên bộ | a | b', "2,6"),
        ('[luật 2 / trục dọc + toàn cục] | f.md | dòng 195 gap | a | b', "2"),
        ('[loai ↔ khung mục / trục dọc] | f.md | mục 4 đặt giữa | a | b', "loai khung mục"),
    ]
    for dong, mong in ca:
        k = R.finding_key(dong)
        assert k is not None, f"không đọc được: {dong[:45]}"
        assert k["rule"] == mong, f"{dong[:30]} → rule={k['rule']!r}, mong {mong!r}"


def test_van_bo_dong_khong_phai_finding():
    assert R.finding_key("dòng rác không có ngoặc vuông") is None
    assert R.finding_key("[thiếu gạch chéo] | f.md | x | a | b") is None


def test_khop_phan_xu_cu_theo_do_giong():
    rulings = [{"rule": "4", "where": R.normalize_quote('mục "2. Danh mục hệ thống", ô "Deposit Core"'),
                "verdict": "bac_bo"}]
    gan = R.finding_key('[luật 4 / trục 1] | f.md | mục "2. Danh mục hệ thống", ô "Deposit Core" | a | b')
    assert R.match_ruling(gan, rulings) is not None


def test_khac_so_luat_thi_khong_khop():
    rulings = [{"rule": "4", "where": R.normalize_quote('ô "Deposit Core"'), "verdict": "bac_bo"}]
    khac = R.finding_key('[luật 2 / trục 1] | f.md | ô "Deposit Core" | a | b')
    assert R.match_ruling(khac, rulings) is None


def test_van_ban_doi_thi_phan_xu_cu_het_hieu_luc():
    """Neo bám vào đoạn trích: viết lại đoạn đó là phán xử cũ tự chết."""
    rulings = [{"rule": "4", "where": R.normalize_quote('ô "Deposit Core" chưa kèm tên hệ'),
                "verdict": "bac_bo"}]
    moi = R.finding_key('[luật 4 / trục 1] | f.md | ô "Ngân hàng lõi tiền gửi" thiếu mã | a | b')
    assert R.match_ruling(moi, rulings) is None


def test_chua_chung_nhan_lan_nao_thi_soat_toan_van():
    pv = R.scope_for(FILE_MAU, {"certified_commit": None}, changed=set())
    assert pv["kind"] == "toan_van"


def test_doi_qua_nua_so_muc_thi_soat_toan_van():
    pv = R.scope_for(FILE_MAU, {"certified_commit": "abc"}, changed={9, 13, 18})
    assert pv["kind"] == "toan_van"


def test_doi_it_thi_soat_delta_va_keo_theo_muc_khai_khuon():
    pv = R.scope_for(FILE_MAU, {"certified_commit": "abc", "frame_sections": ["1. Cách đọc bảng"]},
                     changed={13})
    assert pv["kind"] == "delta"
    assert pv["sections"] == ["1. Cách đọc bảng", "2. Danh mục hệ thống"]


def test_chia_ba_nhom_moi_da_phan_xu_tai_phat():
    rulings = [
        {"rule": "4", "where": R.normalize_quote('ô "Deposit Core"'), "verdict": "bac_bo"},
        {"rule": "6", "where": R.normalize_quote('mục 5 trộn hai tầng'), "verdict": "da_sua"},
    ]
    findings = [
        '[luật 4 / trục 1] | f.md | ô "Deposit Core" | a | b',      # đã phân xử
        '[luật 6 / trục 2] | f.md | mục 5 trộn hai tầng | a | b',   # tái phát
        '[luật 7 / trục 4] | f.md | mục 3 lặp ý mục 1 | a | b',     # mới
    ]
    nhom = R.split_findings(findings, rulings)
    assert len(nhom["new"]) == 1 and len(nhom["adjudicated"]) == 1 and len(nhom["regression"]) == 1
    assert "luật 7" in nhom["new"][0]["line"]
