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


def errors(tmp_path, than, item_name="(C) Thử.md", quet_viet_tat=False):
    """Ghi file thử vào một vault giả có sổ mã, trả danh sách thông báo lỗi."""
    ledger = tmp_path / "07 EA Artifacts" / "(C) D — Applications Map.md"
    ledger.parent.mkdir(parents=True, exist_ok=True)
    ledger.write_text("\n".join(f"| {ma} | **{ten_he}** — mô tả | NTUD |"
                            for ma, ten_he in MA_HE.items()), encoding="utf-8")
    L._SO_MA_CACHE.clear()
    f = tmp_path / item_name
    f.write_text(FM + than, encoding="utf-8")
    return [m for _, m in (L.lint(str(f), quet_viet_tat=quet_viet_tat) or [])]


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


# --- Ba phép kiểm chưng từ hồ sơ soát artifact D (loại lỗi tái diễn ≥ 2 lần) ---

def test_o_dung_gia_tri_ngoai_bo_tu_dong_da_khai(tmp_path):
    """File khai bộ từ đóng cho một cột thì mọi ô phải nằm trong bộ đó.

    Ca gốc: artifact D khai «— kèm chữ = (dùng chung · hỗ trợ · bán thẳng)» rồi
    đổ vào 11 giá trị khác. Người đọc legend xong gặp ô lạ thì không biết nghĩa gì.
    """
    than = ("| Giá trị | Nghĩa |\n|---|---|\n"
            "| `— (dùng chung)` | phục vụ nhiều bộ |\n"
            "| `— (hỗ trợ)` | công cụ bên trong |\n\n"
            "| ID | Bộ |\n|---|---|\n"
            "| PAY-02 | — (dùng chung) |\n"
            "| CHN-01 | — (tạm gác) |\n")
    errs = errors(tmp_path, than)
    assert any("tạm gác" in e and "bộ từ đóng" in e for e in errs)


def test_bo_qua_khi_moi_o_deu_trong_bo_tu_dong(tmp_path):
    than = ("| Giá trị | Nghĩa |\n|---|---|\n"
            "| `— (dùng chung)` | phục vụ nhiều bộ |\n"
            "| `— (sẽ vào GP-XXX khi xây xong)` | đã định bộ đích |\n\n"
            "| ID | Bộ |\n|---|---|\n"
            "| PAY-02 | — (dùng chung) |\n"
            "| CHN-01 | — (sẽ vào GP-ADM khi xây xong) |\n")
    assert not any("bộ từ đóng" in e for e in errors(tmp_path, than))


def test_bo_qua_khi_file_khong_khai_bo_tu_dong(tmp_path):
    than = "| ID | Bộ |\n|---|---|\n| PAY-02 | — (gì đó) |\n"
    assert not any("bộ từ đóng" in e for e in errors(tmp_path, than))


def test_hang_tieu_de_lan_tieng_anh_giua_tieng_viet(tmp_path):
    """Bảy tiêu đề tiếng Việt, một tiêu đề tiếng Anh chen vào — đọc hàng tiêu đề
    không biết chúng cùng loại hay khác loại (ca gốc: cột «Status» của artifact D)."""
    than = ("| Đơn vị | Năng lực | Nguồn cung | Status |\n|---|---|---|---|\n"
            "| NTUD | thử | Build | 🟢 |\n")
    errs = errors(tmp_path, than)
    assert any("Status" in e and "tiêu đề" in e for e in errs)


def test_tieu_de_viet_tat_da_dang_ky_thi_tha(tmp_path):
    than = ("| ID | Đơn vị | Năng lực nghiệp vụ | Nguồn cung |\n|---|---|---|---|\n"
            "| PAY-02 | NTUD | thử | Build |\n")
    assert not any("tiêu đề" in e for e in errors(tmp_path, than))


def test_viet_tat_chua_bung_nghia_o_lan_dau(tmp_path):
    than = "Hệ này đấu nối ESB của đối tác rồi đẩy sang RPA.\n"
    errs = errors(tmp_path, than, quet_viet_tat=True)
    assert any("ESB" in e and "bung nghĩa" in e for e in errs)


def test_viet_tat_co_bung_nghia_thi_tha(tmp_path):
    than = ("Hệ này đấu nối trục tích hợp doanh nghiệp (ESB — Enterprise Service Bus) "
            "của đối tác. Phần ESB đó do đối tác vận hành.\n")
    assert not any("bung nghĩa" in e for e in errors(tmp_path, than, quet_viet_tat=True))


def test_viet_tat_trong_danh_sach_cho_phep_thi_tha(tmp_path):
    than = "TTCN thuộc VDS; hệ do NTUD chủ quản, mã ID cấp tại đây.\n"
    assert not any("bung nghĩa" in e for e in errors(tmp_path, than, quet_viet_tat=True))


def test_ma_he_thong_khong_bi_coi_la_viet_tat(tmp_path):
    than = "Hệ PAY-02 Core Payment gọi sang CHN-01 Mini App Open Platform.\n"
    assert not any("bung nghĩa" in e for e in errors(tmp_path, than, quet_viet_tat=True))


def test_mac_dinh_khong_chan_cong_vi_viet_tat(tmp_path):
    """Lớp lỗi viết tắt chưa kiểm sạch được bằng máy nên KHÔNG chặn cổng.

    Chạy mặc định phải im; muốn quét thì gọi có chủ đích `--quet-viet-tat`.
    Ship làm cổng chặn thì 133 lỗi tồn đọng khoá mọi việc sửa EA, và cổng hay
    báo nhầm thì người ta thôi tin cổng.
    """
    than = "Hệ này đấu nối ESB của đối tác rồi đẩy sang RPA.\n"
    assert not any("bung nghĩa" in e for e in errors(tmp_path, than))


# --------------------------------------------- phép kiểm 5: ngày và cụm cấm chỉ bắt trong thân bài

def test_ngay_iso_trong_url_khong_tinh_la_ngay_than_bai(tmp_path):
    """Ca gốc: bài nghiên cứu dẫn https://metr.org/blog/2026-02-24-uplift-update/ bị bắt là
    «ngày tháng trong thân bài». Ngày trong đường dẫn không phải câu lịch sử."""
    errs = errors(tmp_path, "Nguồn: https://metr.org/blog/2026-02-24-uplift-update/ nói vậy.")
    assert not any("ngày tháng trong thân bài" in e for e in errs)
    errs = errors(tmp_path, "Mốc 2026-02-24 là ngày phát hành.")
    assert any("ngày tháng trong thân bài" in e for e in errs)


def test_cum_cam_re_based_khong_bat_giua_chu_ghep(tmp_path):
    """Ca gốc: «software-based PIN entry» bị bắt là cụm lịch sử «re-based»."""
    errs = errors(tmp_path, "Chuẩn software-based PIN entry của PCI.")
    assert not any("re-based" in e for e in errs)
    errs = errors(tmp_path, "Bảng này re-based theo bản mới.")
    assert any("re-based" in e for e in errs)


def test_cot_so_ngan_nghin_bang_dau_cham_khong_bi_coi_la_so_co_chu(tmp_path):
    """Ca hồi quy: bảng do compute_budget.py của gói khuôn tờ trình trong skill write-document sinh có
    cột thuế với ô 0 cạnh ô 40.000.000; trước đây dấu chấm ngăn nghìn bị đọc là thập phân."""
    than = ("| Khoản | Thuế GTGT (đồng) |\n|---|---|\n"
            "| Phần mềm | 0 |\n| Tư vấn | 40.000.000 |\n| Khác | 6.000.000 |\n")
    assert not [e for e in errors(tmp_path, than) if "cùng cột" in e]


def test_o_cho_chot_khong_dem_so_format_cot(tmp_path):
    than = ("| Hạng mục | Khối lượng (MM) |\n|---|---|\n"
            "| Lô 1 | 30 |\n| Lô 2 | ⟨chờ chốt: khối lượng⟩ |\n| Lô 3 | 12 |\n")
    assert not [e for e in errors(tmp_path, than) if "cùng cột" in e]


def test_cot_lan_so_tran_va_so_kem_ten_van_bi_bat(tmp_path):
    than = "| Hạng mục | Số hệ |\n|---|---|\n| A | 3 |\n| B | 4 hệ |\n"
    assert [e for e in errors(tmp_path, than) if "cùng cột" in e]
