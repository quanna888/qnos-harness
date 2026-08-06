"""Bộ đề cho phép kiểm «dãy mã hệ trần» của lint máy chuẩn văn bản.

Ca gốc: báo cáo quy hoạch viết "nằm ngoài bốn tài sản CHN-02, CHN-01, CHN-03,
MSG-01" — người đọc không tra được mã nào là hệ nào. Luật 4 (Người đọc lạnh) đòi
mã phải kèm tên hệ; đây là phần máy kiểm được của luật đó.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from gates import lint_document as L

MA_HE = {"CHN-01": "Mini App Open Platform", "CHN-02": "Core nền tảng super app",
         "MSG-01": "SMS Banking", "PAY-02": "Core Payment"}

FM = ('---\nobjective: "một câu"\nstatus: "đã chốt"\nloai: "bao-cao"\n---\n'
      "**File này là gì:** thử.\n\n**Dùng khi nào:** thử.\n\n**Đứng đâu:** thử.\n\n"
      "> [!note]- Luật vận hành (cho Claude)\n> thử.\n\n")


def errors(tmp_path, than, item_name="(C) Thử.md"):
    """Ghi file thử vào một vault giả có sổ mã, trả danh sách thông báo lỗi."""
    ledger = tmp_path / "07 EA Artifacts" / "(C) D — Applications Map.md"
    ledger.parent.mkdir(parents=True, exist_ok=True)
    ledger.write_text("\n".join(f"| {ma} | **{ten_he}** — mô tả | NTUD |"
                            for ma, ten_he in MA_HE.items()), encoding="utf-8")
    L._SO_MA_CACHE.clear()
    f = tmp_path / item_name
    f.write_text(FM + than, encoding="utf-8")
    return [m for _, m in (L.lint(str(f)) or [])]


# --------------------------------------------- hàm thuần: sổ mã và regex dãy

def test_so_ma_he_doc_duoc_ma_va_ten(tmp_path):
    errors(tmp_path, "thân bài.")
    _, ma = L.count_system_codes(str(tmp_path / "(C) Thử.md"))
    assert ma["CHN-02"] == "Core nền tảng super app"


def test_so_ma_he_khong_thay_so_thi_tat_checks(tmp_path):
    paths, ma = L.count_system_codes(str(tmp_path / "le-loi.md"))
    assert paths == "" and ma == {}
    assert L.day_ma_tran(ma) is None


def test_day_ma_tran_bat_dau_phay_va_dau_cham_giua():
    r = L.day_ma_tran(MA_HE)
    assert r.search("bốn tài sản CHN-02, CHN-01, CHN-03, MSG-01")
    assert r.search("Reuse nền super app (CHN-02 · CHN-01 · MSG-01)")
    assert not r.search("CHN-02 Core nền tảng super app · CHN-01 Mini App Open Platform")
    assert not r.search("chỉ một mã CHN-02 đứng lẻ")
    assert not r.search("mã ngoài sổ ABC-01 · XYZ-99")


# --------------------------------------------- chạy thật qua lint()

def test_lint_bat_day_ma_tran_trong_than_bai(tmp_path):
    errs = errors(tmp_path, "Ba năng lực mới nằm ngoài bốn tài sản CHN-02, CHN-01, MSG-01.")
    assert any("dãy mã hệ trần" in e for e in errs)


def test_lint_bo_qua_khi_moi_ma_deu_kem_ten(tmp_path):
    errs = errors(tmp_path, "Reuse CHN-02 Core nền tảng super app · CHN-01 Mini App "
                         "Open Platform · MSG-01 SMS Banking.")
    assert not any("dãy mã hệ trần" in e for e in errs)


def test_lint_mien_dong_trich_dan_va_callout(tmp_path):
    errs = errors(tmp_path, "Mã dạng `CHN-02, CHN-01` là mã hệ thống.\n"
                         "> [!note]- ghi chú\n> gom CHN-02 · CHN-01 cho máy đọc\n")
    assert not any("dãy mã hệ trần" in e for e in errs)


def test_lint_mien_chinh_so_ma(tmp_path):
    """Artifact D liệt kê mã thành viên ngay dưới bảng định nghĩa từng mã — tra
    được trong cùng file nên không tính là mã trần."""
    ledger = tmp_path / "07 EA Artifacts" / "(C) D — Applications Map.md"
    ledger.parent.mkdir(parents=True, exist_ok=True)
    ledger.write_text(FM + "\n".join(f"| {ma} | **{item_name}** — mô tả |" for ma, item_name in MA_HE.items())
                  + "\n\n| GP-CHN | **Siêu ứng dụng** | CHN-02 · CHN-01 |\n", encoding="utf-8")
    L._SO_MA_CACHE.clear()
    errs = [m for _, m in (L.lint(str(ledger)) or [])]
    assert not any("dãy mã hệ trần" in e for e in errs)
