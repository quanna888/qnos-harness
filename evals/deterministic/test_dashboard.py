"""Bộ đề cho dashboard — hàng rào cho phần JavaScript nhúng.

JS nhúng không có trình biên dịch nào soi, nên lỗi lệch khóa im lặng: đợt đổi
khóa nội bộ sang tiếng Anh (CLAUDE.md điều 8) đổi NAV_SORTS thành new/old/turns
nhưng bỏ sót bảng so sánh vẫn mang khóa moi/cu/luot. Kết quả: list.sort(undefined)
giữ nguyên thứ tự cũ nhất-trước trong khi nút vẫn ghi "mới nhất", nên phiên mới
nằm tận đáy danh sách 35 mục và Giám đốc tưởng vết không được cập nhật.
"""

import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from llmops import dashboard_server
from llmops.dashboard import JS, _load_sessions


def _sort_comparator_keys() -> set[str]:
    """Khóa của bảng so sánh truyền vào list.sort(…)[navSt.sort]."""
    block = re.search(r"list\.sort\((\{.*?\})\[navSt\.sort\]\)", JS, re.S)
    assert block, "không tìm thấy bảng so sánh của list.sort"
    return set(re.findall(r"(\w+):\(a,b\)", block.group(1)))


def test_khoa_sap_xep_trung_khoa_trong_nav_sorts():
    declared = set(re.findall(r"\['(\w+)','[^']+'\]", re.search(
        r"const NAV_SORTS=\[(.*?)\];", JS).group(1)))
    assert declared, "không đọc được NAV_SORTS"
    missing = declared - _sort_comparator_keys()
    assert not missing, f"nút sắp xếp không có hàm so sánh: {sorted(missing)}"


def test_moi_khoa_navst_deu_duoc_khai_khi_khoi_tao():
    """navSt.X đọc một khóa chưa khai thì luôn undefined — bộ lọc chết âm thầm."""
    declared = set(re.findall(r"(\w+):", re.search(r"let navSt=\{(.*?)\};", JS).group(1)))
    used = set(re.findall(r"navSt\.(\w+)", JS))
    assert not (used - declared), f"navSt dùng khóa chưa khai: {sorted(used - declared)}"


def test_sap_xep_moi_nhat_tinh_theo_luot_cuoi():
    """Phiên mở hôm kia mà sáng nay gõ tiếp phải lên đầu, nên mốc là lượt CUỐI."""
    assert "ts:lastTs(s)" in JS
    assert "function lastTs(s)" in JS


def test_danh_sach_phien_hien_ngay_hoat_dong_cuoi_khi_khac_ngay_mo():
    assert "ts.slice(0,10)!==s.date" in JS


def test_load_sessions_doc_duoc_vet_that():
    """Điểm vào thật: vết hiện có phải nạp được thành phiên có lượt."""
    sessions = _load_sessions()
    assert all(s["turns"] and s["id8"] for s in sessions)


# --------------------------------- dựng lại mỗi lần tải trang (dashboard_server)
#
# Ca đêm dựng trang lúc 02:17 rồi thôi, nên việc làm trong ngày không vào trang
# cho tới đêm sau. Máy phục vụ dựng lại ngay trên đường tải trang để bịt chỗ đó.


class _KetQua:
    def __init__(self, returncode=0, stdout="ok", stderr=""):
        self.returncode, self.stdout, self.stderr = returncode, stdout, stderr


def _bat_subprocess(monkeypatch, returncode=0):
    """Chặn subprocess.run, trả về danh sách (mod_args, env) đã gọi."""
    calls: list[tuple[list[str], dict]] = []

    def fake_run(cmd, **kw):
        calls.append((cmd[2:], kw.get("env") or {}))
        return _KetQua(returncode=returncode, stderr="dòng lỗi cuối")

    monkeypatch.setattr(dashboard_server.subprocess, "run", fake_run)
    monkeypatch.setattr(dashboard_server, "_last_build", 0.0)
    return calls


def test_tai_trang_thi_gom_vet_roi_dung_lai():
    """Thứ tự bắt buộc: gom vết TRƯỚC, dựng HTML SAU — ngược lại thì trang mới
    vẫn đọc vết cũ."""
    assert [m[0] for m in dashboard_server.BUILD_STEPS] == \
        ["llmops.turn_traces", "llmops.dashboard"]


def test_dung_tren_duong_tai_trang_khong_goi_model(monkeypatch):
    """Recap và giám khảo gọi model — cấm nằm trên đường tải trang."""
    calls = _bat_subprocess(monkeypatch)
    assert dashboard_server.rebuild(now=1000.0) == "đã dựng lại"
    assert len(calls) == 2
    for _, env in calls:
        assert env.get("QNOS_RECAP") == "0" and env.get("QNOS_JUDGE") == "0"


def test_tai_lai_don_dap_khong_dung_chong_nhau(monkeypatch):
    calls = _bat_subprocess(monkeypatch)
    dashboard_server.rebuild(now=1000.0)
    dashboard_server.rebuild(now=1000.5)          # bấm F5 lần nữa ngay sau đó
    assert len(calls) == 2, "lần tải thứ hai đã dựng chồng lên lần đầu"


def test_buoc_dung_hong_thi_van_phuc_vu_trang_cu(monkeypatch):
    """Lỗi trả về thành chuỗi cho log, không ném ra ngoài — người xem thà thấy
    trang cũ còn hơn màn hình lỗi."""
    _bat_subprocess(monkeypatch, returncode=1)
    ket_qua = dashboard_server.rebuild(now=2000.0)
    assert ket_qua.startswith("lỗi llmops.turn_traces")


def test_chi_dung_lai_khi_tai_trang_chinh():
    assert dashboard_server.is_page("/") and dashboard_server.is_page("/index.html")
    assert dashboard_server.is_page("/index.html?v=2")
    assert not dashboard_server.is_page("/favicon.ico")
