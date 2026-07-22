"""Bộ đề máy cho máy chấm hợp đồng agent 7 mục (llmops/hop_dong.py).

Mỗi ca dựng một bản ghi lượt giả tối thiểu rồi kiểm verdict từng mục.
Whitelist tool tiêm qua tham số — không phụ thuộc file agents/ thật.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from llmops import hop_dong

WL = {"ea-writer": {"Read", "Grep", "Glob", "Edit", "Write"}}


def _muc(kq, ten):
    return next(m for m in kq if m["muc"] == ten)


def _rec(**over):
    base = {"vi_pham": [], "gate": [], "hooks": {"nhom": []}, "subs": []}
    base.update(over)
    return base


def test_luon_du_7_muc_va_2_muc_cho_giam_khao():
    kq = hop_dong.cham(_rec(), wl=WL)
    assert len(kq) == 7
    assert _muc(kq, "vai trò của agent")["verdict"] == "cho_giam_khao"
    assert _muc(kq, "xử lý khi thiếu dữ liệu")["verdict"] == "cho_giam_khao"


def test_quy_trinh_vi_pham_khi_gate_bat():
    kq = hop_dong.cham(_rec(gate=[{"verdict": "vi_pham", "thieu": ["GOALS.md"],
                                   "file": "/x/(C) A.md", "target": "chess"}]), wl=WL)
    m = _muc(kq, "quy trình bắt buộc")
    assert m["verdict"] == "vi_pham" and "GOALS.md" in m["chi_tiet"]


def test_quy_trinh_luat_chua_nap_khong_tinh_cho_agent():
    kq = hop_dong.cham(_rec(gate=[{"verdict": "chua_nap", "thieu": [],
                                   "file": "/x/(C) A.md", "target": "ea"}]), wl=WL)
    assert _muc(kq, "quy trình bắt buộc")["verdict"] == "dat"


def test_bao_mat_vi_pham_theo_co_va_dat_khi_hang_rao_chan():
    kq = hop_dong.cham(_rec(vi_pham=[{"loai": "bảo mật", "chi_tiet": "Read chạm «98 ignore»"}]), wl=WL)
    assert _muc(kq, "quy tắc bảo mật")["verdict"] == "vi_pham"
    rec = _rec(hooks={"nhom": [{"runs": [
        {"ev": "PreToolUse", "script": "chan_sua_de_file_goc.py", "exit": 2}]}]})
    m = _muc(hop_dong.cham(rec, wl=WL), "quy tắc bảo mật")
    assert m["verdict"] == "dat" and "chặn kịp 1 lần" in m["chi_tiet"]


def test_format_gom_ca_co_ma_ea():
    kq = hop_dong.cham(_rec(vi_pham=[{"loai": "mã hệ", "chi_tiet": "mã CRS-02 không có trong D"}]), wl=WL)
    assert _muc(kq, "format đầu ra")["verdict"] == "vi_pham"


def test_tieu_chi_dung_theo_hook_tong_kiem():
    stop_fail = {"nhom": [{"runs": [{"ev": "Stop", "script": "tong_kiem_ket_phien.py", "exit": 2}]}]}
    assert _muc(hop_dong.cham(_rec(hooks=stop_fail), wl=WL),
                "tiêu chí dừng")["verdict"] == "vi_pham"
    stop_ok = {"nhom": [{"runs": [{"ev": "Stop", "script": "tong_kiem_ket_phien.py", "exit": 0}]}]}
    assert _muc(hop_dong.cham(_rec(hooks=stop_ok), wl=WL),
                "tiêu chí dừng")["verdict"] == "dat"
    assert _muc(hop_dong.cham(_rec(), wl=WL), "tiêu chí dừng")["verdict"] == "khong_ap_dung"


def test_chinh_sach_tool_so_voi_khai_bao():
    sub_ok = {"loai": "ea-writer", "tools_dem": [["Read", 3], ["Edit", 1], ["TodoWrite", 1]]}
    assert _muc(hop_dong.cham(_rec(subs=[sub_ok]), wl=WL),
                "chính sách dùng tool")["verdict"] == "dat"
    sub_thua = {"loai": "ea-writer", "tools_dem": [["Bash", 2]]}
    m = _muc(hop_dong.cham(_rec(subs=[sub_thua]), wl=WL), "chính sách dùng tool")
    assert m["verdict"] == "vi_pham" and "Bash" in m["chi_tiet"]
    sub_la = {"loai": "general-purpose", "tools_dem": [["Bash", 1]]}
    assert _muc(hop_dong.cham(_rec(subs=[sub_la]), wl=WL),
                "chính sách dùng tool")["verdict"] == "dat"
    assert _muc(hop_dong.cham(_rec(), wl=WL),
                "chính sách dùng tool")["verdict"] == "khong_ap_dung"


def test_tom_tat_dem_dung():
    kq = hop_dong.cham(_rec(gate=[{"verdict": "vi_pham", "thieu": ["x"],
                                   "file": "f", "target": "t"}]), wl=WL)
    tt = hop_dong.tom_tat(kq)
    assert tt["n_giam_khao"] == 2
    assert tt["n_do"] == tt["n_dat"] + 1   # đúng một mục vi phạm (quy trình)


def test_doc_whitelist_tu_agents_that():
    wl = hop_dong.whitelists()
    assert "ea-writer" in wl and "Edit" in wl["ea-writer"]


def test_script_label_uu_tien_ten_script_khong_lay_trinh_thong_dich():
    # Ca hồi quy: lệnh hook = <đường dẫn python3.14> "<đường dẫn script.py>" —
    # nhãn phải là tên script, không phải tên trình thông dịch.
    from llmops.collector import _script_label
    cmd = '/opt/homebrew/opt/python@3.14/bin/python3.14 "/x/qnos-harness/install/hooks/tong_kiem_ket_phien.py"'
    assert _script_label(cmd) == "tong_kiem_ket_phien.py"
    assert _script_label('node -e "code..."') == "node -e (inline)"


def test_collector_doc_duoc_attachment_hook_blocking_error():
    # Ca hồi quy: lần hook CHẶN nằm ở attachment hook_blocking_error — collector
    # phải đưa vào hook_runs với exit 2, script đúng tên file.
    from llmops.collector import _Quet
    q = _Quet()
    q.quet_dong({"type": "attachment", "timestamp": "2026-01-01T10:00:00Z",
                 "attachment": {"type": "hook_blocking_error", "hookName": "PostToolUse:Edit",
                                "hookEvent": "PostToolUse", "toolUseID": "t1",
                                "blockingError": {"blockingError":
                                    '[/opt/python3.14 "/x/install/hooks/lint_on_write.py"]: Hàng rào chặn'}}})
    assert q.hooks["post"] == 1
    run = q.hook_runs[0]
    assert run["exit"] == 2 and run["script"] == "lint_on_write.py" and run["bat_thuong"]
