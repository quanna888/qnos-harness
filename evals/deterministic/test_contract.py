"""Bộ đề máy cho máy chấm hợp đồng agent 7 mục (llmops/contract.py).

Mỗi ca dựng một bản ghi lượt giả tối thiểu rồi kiểm verdict từng mục.
Whitelist tool tiêm qua tham số — không phụ thuộc file agents/ thật.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from llmops import contract

WL = {"ea-writer": {"Read", "Grep", "Glob", "Edit", "Write"}}


def _section(kq, item_name):
    return next(m for m in kq if m["section"] == item_name)


def _rec(**over):
    base = {"violations": [], "gate": [], "hooks": {"group": []}, "subs": []}
    base.update(over)
    return base


def test_luon_du_8_muc_va_cac_muc_cho_giam_khao():
    kq = contract.score(_rec(), wl=WL)
    assert len(kq) == 8
    assert _section(kq, "vai trò của agent")["verdict"] == "pending_judge"
    assert _section(kq, "xử lý khi thiếu dữ liệu")["verdict"] == "pending_judge"
    # lượt không ghi sản phẩm → không có khối Căn cứ để chấm
    assert _section(kq, "căn cứ có phép thử")["verdict"] == "not_applicable"


def test_muc_can_cu_cho_giam_khao_khi_luot_ghi_file():
    kq = contract.score(_rec(wrote=["(C) A.md"]), wl=WL)
    assert _section(kq, "căn cứ có phép thử")["verdict"] == "pending_judge"


def test_quy_trinh_violations_khi_gate_bat():
    kq = contract.score(_rec(gate=[{"verdict": "violations", "missing": ["GOALS.md"],
                                   "file": "/x/(C) A.md", "target": "chess"}]), wl=WL)
    m = _section(kq, "quy trình bắt buộc")
    assert m["verdict"] == "violations" and "GOALS.md" in m["detail"]


def test_quy_trinh_luat_chua_nap_khong_tinh_cho_agent():
    kq = contract.score(_rec(gate=[{"verdict": "not_loaded", "missing": [],
                                   "file": "/x/(C) A.md", "target": "ea"}]), wl=WL)
    assert _section(kq, "quy trình bắt buộc")["verdict"] == "pass"


def test_bao_mat_violations_theo_co_va_dat_khi_hang_rao_chan():
    kq = contract.score(_rec(violations=[{"kind": "bảo mật", "detail": "Read chạm «98 ignore»"}]), wl=WL)
    assert _section(kq, "quy tắc bảo mật")["verdict"] == "violations"
    rec = _rec(hooks={"group": [{"runs": [
        {"ev": "PreToolUse", "script": "block_generated_file_edit.py", "exit": 2}]}]})
    m = _section(contract.score(rec, wl=WL), "quy tắc bảo mật")
    assert m["verdict"] == "pass" and "chặn kịp 1 lần" in m["detail"]


def test_format_gom_ca_co_ma_ea():
    kq = contract.score(_rec(violations=[{"kind": "mã hệ", "detail": "mã CRS-02 không có trong D"}]), wl=WL)
    assert _section(kq, "format đầu ra")["verdict"] == "violations"


def test_tieu_chi_dung_theo_hook_tong_kiem():
    stop_fail = {"group": [{"runs": [{"ev": "Stop", "script": "check_session_end.py", "exit": 2}]}]}
    assert _section(contract.score(_rec(hooks=stop_fail), wl=WL),
                "tiêu chí dừng")["verdict"] == "violations"
    stop_ok = {"group": [{"runs": [{"ev": "Stop", "script": "check_session_end.py", "exit": 0}]}]}
    assert _section(contract.score(_rec(hooks=stop_ok), wl=WL),
                "tiêu chí dừng")["verdict"] == "pass"
    assert _section(contract.score(_rec(), wl=WL), "tiêu chí dừng")["verdict"] == "not_applicable"


def test_chinh_sach_tool_so_voi_khai_bao():
    sub_ok = {"kind": "ea-writer", "tool_counts": [["Read", 3], ["Edit", 1], ["TodoWrite", 1]]}
    assert _section(contract.score(_rec(subs=[sub_ok]), wl=WL),
                "chính sách dùng tool")["verdict"] == "pass"
    sub_thua = {"kind": "ea-writer", "tool_counts": [["Bash", 2]]}
    m = _section(contract.score(_rec(subs=[sub_thua]), wl=WL), "chính sách dùng tool")
    assert m["verdict"] == "violations" and "Bash" in m["detail"]
    sub_la = {"kind": "general-purpose", "tool_counts": [["Bash", 1]]}
    assert _section(contract.score(_rec(subs=[sub_la]), wl=WL),
                "chính sách dùng tool")["verdict"] == "pass"
    assert _section(contract.score(_rec(), wl=WL),
                "chính sách dùng tool")["verdict"] == "not_applicable"


def test_tom_tat_dem_dung():
    kq = contract.score(_rec(gate=[{"verdict": "violations", "missing": ["x"],
                                   "file": "f", "target": "t"}]), wl=WL)
    tt = contract.summarize(kq)
    assert tt["n_judged"] == 2
    assert tt["n_measured"] == tt["n_passed"] + 1   # đúng một mục vi phạm (quy trình)


def test_doc_whitelist_tu_agents_that():
    wl = contract.whitelists()
    assert "ea-writer" in wl and "Edit" in wl["ea-writer"]


def test_script_label_uu_tien_ten_script_khong_lay_trinh_thong_dich():
    # Ca hồi quy: lệnh hook = <đường dẫn python3.14> "<đường dẫn script.py>" —
    # nhãn phải là tên script, không phải tên trình thông dịch.
    from llmops.turn_traces import _script_label
    cmd = '/opt/homebrew/opt/python@3.14/bin/python3.14 "/x/qnos-harness/hooks/check_session_end.py"'
    assert _script_label(cmd) == "check_session_end.py"
    assert _script_label('node -e "code..."') == "node -e (inline)"


def test_collector_doc_duoc_attachment_hook_blocking_error():
    # Ca hồi quy: lần hook CHẶN nằm ở attachment hook_blocking_error — collector
    # phải đưa vào hook_runs với exit 2, script đúng tên file.
    from llmops.turn_traces import _Scanner
    q = _Scanner()
    q.scan_line({"type": "attachment", "timestamp": "2026-01-01T10:00:00Z",
                 "attachment": {"type": "hook_blocking_error", "hookName": "PostToolUse:Edit",
                                "hookEvent": "PostToolUse", "toolUseID": "t1",
                                "blockingError": {"blockingError":
                                    '[/opt/python3.14 "/x/hooks/lint_on_write.py"]: Hàng rào chặn'}}})
    assert q.hooks["post"] == 1
    run = q.hook_runs[0]
    assert run["exit"] == 2 and run["script"] == "lint_on_write.py" and run["anomaly"]
