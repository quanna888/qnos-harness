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
