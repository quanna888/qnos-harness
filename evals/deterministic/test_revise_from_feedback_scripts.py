"""Bộ đề cho hai script của skill revise-from-feedback.

`snapshot_claims.py` chụp số và đề mục của một văn bản trước khi sửa, rồi so với bản
sau khi sửa; `lessons_ledger.py` tra sổ bài học theo từ khóa và soát một mục sổ có đủ
nhãn bắt buộc. Dữ liệu tổng hợp; nội dung sổ thật không đưa vào repo công khai.
"""

import json
import sys
from pathlib import Path

SKILL = Path(__file__).resolve().parents[2] / "skills" / "revise-from-feedback"
sys.path.insert(0, str(SKILL / "scripts"))

import lessons_ledger as ll  # noqa: E402
import snapshot_claims as sc  # noqa: E402


BAN_TRUOC = """---
status: nháp
---
# Báo cáo tháng

## 1. Kết quả

Doanh thu đạt 1.234,5 tỷ đồng, bằng 87% kế hoạch.
Hạn bàn giao là 31/01/2027.

## 2. Vướng mắc

Ba dự án trễ hạn.
"""


def _ghi(tmp_path, ten, noi_dung):
    p = tmp_path / ten
    p.write_text(noi_dung, encoding="utf-8")
    return p


# ------------------------------------------------------------- snapshot_claims


def test_chup_bo_qua_frontmatter_va_lay_du_so_dinh_dang_viet():
    snap = sc.take(BAN_TRUOC)
    so = [c["token"] for c in snap["numbers"]]
    assert so == ["1", "1.234,5", "87%", "31/01/2027", "2"]
    assert snap["headings"] == ["# Báo cáo tháng", "## 1. Kết quả", "## 2. Vướng mắc"]


def test_so_trong_de_muc_mang_so_dong_va_ngu_canh():
    snap = sc.take(BAN_TRUOC)
    dong = {c["token"]: c["line"] for c in snap["numbers"]}
    assert dong["87%"] == 8
    assert "Doanh thu" in next(c["context"] for c in snap["numbers"] if c["token"] == "87%")


def test_viet_lai_van_giu_nguyen_so_thi_khong_lech():
    sau = BAN_TRUOC.replace("Doanh thu đạt", "Tháng này doanh thu lên")
    kq = sc.compare(sc.take(BAN_TRUOC), sc.take(sau))
    assert kq["removed"] == [] and kq["added"] == []
    assert kq["headings_removed"] == [] and kq["headings_added"] == []


def test_doi_mot_so_thi_bao_ca_so_mat_lan_so_moi():
    sau = BAN_TRUOC.replace("87%", "78%")
    kq = sc.compare(sc.take(BAN_TRUOC), sc.take(sau))
    assert [c["token"] for c in kq["removed"]] == ["87%"]
    assert [c["token"] for c in kq["added"]] == ["78%"]


def test_xoa_mot_lan_xuat_hien_cua_so_lap_van_bat_duoc():
    truoc = "A có 3 dự án.\nB có 3 dự án.\n"
    sau = "A có 3 dự án.\nB có nhiều dự án.\n"
    kq = sc.compare(sc.take(truoc), sc.take(sau))
    assert [c["token"] for c in kq["removed"]] == ["3"]


def test_doi_de_muc_bi_bat():
    sau = BAN_TRUOC.replace("## 2. Vướng mắc", "## 2. Rủi ro")
    kq = sc.compare(sc.take(BAN_TRUOC), sc.take(sau))
    assert kq["headings_removed"] == ["## 2. Vướng mắc"]
    assert kq["headings_added"] == ["## 2. Rủi ro"]


def test_so_trong_khoi_ma_va_wikilink_van_duoc_chup():
    snap = sc.take("Xem [[ADR-031]] và `Q4/2026`.\n")
    assert [c["token"] for c in snap["numbers"]] == ["031", "4/2026"]


def test_cli_chup_roi_so_exit_1_khi_lech(tmp_path, capsys):
    f = _ghi(tmp_path, "bao-cao.md", BAN_TRUOC)
    snap = tmp_path / "snap.json"
    assert sc.main(["take", str(f), "-o", str(snap)]) == 0
    assert json.loads(snap.read_text(encoding="utf-8"))["numbers"]
    assert sc.main(["compare", str(snap), str(f)]) == 0
    f.write_text(BAN_TRUOC.replace("87%", "78%"), encoding="utf-8")
    capsys.readouterr()
    assert sc.main(["compare", str(snap), str(f)]) == 1
    out = json.loads(capsys.readouterr().out)
    assert out["changed"] is True


def test_so_them_moi_duoc_gan_dung_dong_da_sua():
    truoc = "## 3. Mục ba\nTỷ lệ tăng.\n\n## 4. Mục bốn\nĐạt 75% kế hoạch.\n"
    sau = "## 3. Mục ba\nTỷ lệ tăng lên 75%.\n\n## 4. Mục bốn\nĐạt 75% kế hoạch.\n"
    kq = sc.compare(sc.take(truoc), sc.take(sau))
    assert [(c["token"], c["line"]) for c in kq["added"]] == [("75%", 2)]
    assert kq["removed"] == []


def test_so_mat_mang_so_dong_ban_truoc_so_moi_mang_so_dong_ban_sau():
    truoc = "Dòng một.\nCó 3 bước.\nDòng ba.\n"
    sau = "Dòng chèn thêm.\nDòng một.\nCó ba bước.\nDòng ba.\n"
    kq = sc.compare(sc.take(truoc), sc.take(sau))
    assert [(c["token"], c["line"]) for c in kq["removed"]] == [("3", 2)]


def test_anh_chup_cu_khong_co_dong_van_so_duoc():
    truoc = sc.take(BAN_TRUOC)
    truoc.pop("lines")
    kq = sc.compare(truoc, sc.take(BAN_TRUOC.replace("87%", "78%")))
    assert [c["token"] for c in kq["removed"]] == ["87%"]


def test_cli_file_khong_ton_tai_exit_2(tmp_path):
    assert sc.main(["take", str(tmp_path / "khong-co.md"), "-o", str(tmp_path / "s.json")]) == 2


# ------------------------------------------------------------- lessons_ledger


SO = """# Sổ bài học

Phần mở đầu không phải mục.

## 2026-12-01 — Bảng khối mã quá rộng bị gãy dòng
- **Chuyện xảy ra:** dựng bảng bằng khoảng trắng trong khối mã, dòng dài bị gãy.
- **Root cause:** không kiểm độ rộng dòng.
- **Suy ra:** vừa dựng bảng nhiều cột thì DỪNG, dùng bảng markdown.
- **Từ khóa kích hoạt:** bảng · khối mã
- **Nhóm công việc:** trả lời và giải thích trong chat
- **Cấu phần phải sửa:** Hành động — thêm phép kiểm độ rộng vào `lint_prose.py`

## 2026-12-05 — Đổi giọng câu mà giữ nguyên nội dung bị chê
- **Lỗi:** bốn ô mục tiêu quý đổi động từ đầu câu nhưng vẫn là danh sách tên năng lực.
- **Root cause:** sửa câu chữ thay vì sửa nội dung.
- **Luật rút ra:** vừa sửa theo góp ý thì DỪNG, hỏi nội dung bị chê đã đổi chưa.
- **Từ khóa kích hoạt:** góp ý · mục tiêu quý
- **TÁI PHẠM 2026-12-08:** lặp lại ở ô thứ năm.

## 2026-12-09 — Mục thiếu nhãn
- **Chuyện xảy ra:** một ca.
"""


def test_doc_so_thanh_tung_muc_co_truong():
    muc = ll.parse(SO)
    assert [m["date"] for m in muc] == ["2026-12-01", "2026-12-05", "2026-12-09"]
    assert muc[0]["cue"] == ["bảng", "khối mã"]
    assert muc[0]["fix_target"].startswith("Hành động")
    assert muc[1]["evidence"].startswith("bốn ô")
    assert muc[1]["has_repeat_marker"] is True and muc[0]["has_repeat_marker"] is False


def test_tra_theo_tu_khoa_xep_theo_so_tu_trung():
    kq = ll.find(ll.parse(SO), ["góp ý", "mục tiêu quý", "bảng"])
    assert [k["title"] for k in kq][:2] == [
        "Đổi giọng câu mà giữ nguyên nội dung bị chê",
        "Bảng khối mã quá rộng bị gãy dòng",
    ]
    assert kq[0]["hits"] == ["góp ý", "mục tiêu quý"]


def test_tra_so_nguyen_tu_khong_bat_chuoi_con():
    assert ll.find(ll.parse(SO), ["bản"]) == []


def test_tra_khong_trung_tra_rong():
    assert ll.find(ll.parse(SO), ["tuyển dụng"]) == []


def test_soat_muc_du_nhan_thi_khong_loi():
    assert ll.check(ll.parse(SO)[0]) == []


def test_soat_muc_thieu_nhan_liet_ke_tung_nhan():
    loi = ll.check(ll.parse(SO)[2])
    assert any("Root cause" in x for x in loi)
    assert any("Suy ra" in x for x in loi)
    assert any("Nhóm công việc" in x for x in loi)
    assert any("Cấu phần phải sửa" in x for x in loi)


def test_soat_cau_phan_phai_mo_bang_mot_trong_bon_chieu():
    so = SO.replace("Hành động — thêm", "Sửa skill — thêm")
    loi = ll.check(ll.parse(so)[0])
    assert any("bốn chiều" in x for x in loi)


def test_dong_tai_pham_thieu_in_dam_hoac_ngay_bi_bat():
    so = SO.replace("- **TÁI PHẠM 2026-12-08:** lặp lại", "- TÁI PHẠM: lặp lại")
    loi = ll.check_repeat(ll.parse(so)[1])
    assert loi and "TÁI PHẠM" in loi[0]


def test_dong_tai_pham_dung_khuon_ca_hai_dang():
    assert ll.check_repeat(ll.parse(SO)[1]) == []
    so = SO.replace("**TÁI PHẠM 2026-12-08:**", "**TÁI PHẠM 2026-12-08**")
    assert ll.check_repeat(ll.parse(so)[1]) == []


def test_muc_chua_tai_pham_thi_check_repeat_bao_thieu():
    assert ll.check_repeat(ll.parse(SO)[0]) != []


def test_cli_check_repeat_khong_doi_nhan_cu(tmp_path):
    so = SO + "- **TÁI PHẠM 2026-12-11:** lặp thêm.\n"
    f = _ghi(tmp_path, "lessons.md", so)
    assert ll.main(["check", "--ledger", str(f), "--title", "Mục thiếu nhãn"]) == 1
    assert ll.main(["check", "--ledger", str(f), "--title", "Mục thiếu nhãn", "--repeat"]) == 0


def test_cli_check_muc_cuoi_exit_1_khi_thieu(tmp_path, capsys):
    f = _ghi(tmp_path, "lessons.md", SO)
    assert ll.main(["check", "--ledger", str(f)]) == 1
    out = json.loads(capsys.readouterr().out)
    assert out["title"] == "Mục thiếu nhãn"
    assert ll.main(["check", "--ledger", str(f), "--title", "Bảng khối mã"]) == 0


def test_cli_find_in_json(tmp_path, capsys):
    f = _ghi(tmp_path, "lessons.md", SO)
    assert ll.main(["find", "--ledger", str(f), "--keywords", "khối mã"]) == 0
    out = json.loads(capsys.readouterr().out)
    assert out[0]["date"] == "2026-12-01"


def test_cli_so_khong_ton_tai_exit_2(tmp_path):
    assert ll.main(["find", "--ledger", str(tmp_path / "x.md"), "--keywords", "a"]) == 2
