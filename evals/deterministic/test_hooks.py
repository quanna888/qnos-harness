"""Bộ đề máy cho bộ hook — chạy script thật qua subprocess với stdin JSON giả.

Mỗi hook kiểm cả hai vế: ca phải chặn/nhắc VÀ ca phải cho qua (ranh giới phạm vi
trong hooks/README.md). Hàm thuần (changed_files) kiểm trực tiếp bằng import.
"""

import json
import os
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from hooks import hook_switch
from hooks.check_session_end import changed_files

REPO = Path(__file__).resolve().parents[2]
HOOKS = REPO / "hooks"


def _run(script, payload, profile="standard", disabled=""):
    env = {**os.environ, "QNOS_HOOK_PROFILE": profile, "QNOS_DISABLED_HOOKS": disabled}
    return subprocess.run([sys.executable, str(HOOKS / script)],
                          input=json.dumps(payload), capture_output=True, text=True,
                          timeout=120, env=env)


def _edit(fp):
    return {"tool_name": "Edit", "tool_input": {"file_path": str(fp)}}


# ---- hook_switch: mức chạy và tắt chọn lọc ----------------------------------

def test_gate_profile_minimal_chi_bat_hook_an_toan(monkeypatch):
    monkeypatch.setenv("QNOS_HOOK_PROFILE", "minimal")
    monkeypatch.setenv("QNOS_DISABLED_HOOKS", "")
    assert hook_switch.enabled("block-generated-file-edit")
    assert not hook_switch.enabled("lint-on-write")
    assert not hook_switch.enabled("warn-no-read-zone")


def test_gate_standard_mac_dinh_chua_bat_hook_nhac(monkeypatch):
    monkeypatch.delenv("QNOS_HOOK_PROFILE", raising=False)
    monkeypatch.setenv("QNOS_DISABLED_HOOKS", "")
    assert hook_switch.enabled("check-session-end")
    assert not hook_switch.enabled("warn-no-read-zone")


def test_gate_disabled_thang_profile(monkeypatch):
    monkeypatch.setenv("QNOS_HOOK_PROFILE", "strict")
    monkeypatch.setenv("QNOS_DISABLED_HOOKS", "lint-on-write, warn-no-read-zone")
    assert not hook_switch.enabled("lint-on-write")
    assert not hook_switch.enabled("warn-no-read-zone")
    assert hook_switch.enabled("block-generated-file-edit")


# ---- block-generated-file-edit --------------------------------------------------

def test_chan_sua_de_template_goc(tmp_path):
    goc = tmp_path / "99 Templates" / "(C) Template — Mau.md"
    goc.parent.mkdir()
    goc.write_text("noi dung goc\n", encoding="utf-8")
    proc = _run("block_generated_file_edit.py", _edit(goc))
    assert proc.returncode == 2
    assert "template gốc" in proc.stderr


def test_cho_tao_file_moi_trong_templates(tmp_path):
    moi = tmp_path / "99 Templates" / "(C) Template — Chua Ton Tai.md"
    moi.parent.mkdir()
    proc = _run("block_generated_file_edit.py", _edit(moi))
    assert proc.returncode == 0


def test_chan_sua_de_file_may_sinh(tmp_path):
    f = tmp_path / "(C) Dashboard.md"
    f.write_text("---\ndo_not_edit: true\n---\nruot may sinh\n", encoding="utf-8")
    proc = _run("block_generated_file_edit.py", _edit(f))
    assert proc.returncode == 2
    assert "MÁY-SINH" in proc.stderr


def test_cho_sua_file_thuong(tmp_path):
    f = tmp_path / "(C) File thuong.md"
    f.write_text("---\nobjective: x\n---\nruot\n", encoding="utf-8")
    proc = _run("block_generated_file_edit.py", _edit(f))
    assert proc.returncode == 0


def test_chan_tat_duoc_bang_bien_moi_truong(tmp_path):
    goc = tmp_path / "99 Templates" / "(C) Template — Mau.md"
    goc.parent.mkdir()
    goc.write_text("noi dung goc\n", encoding="utf-8")
    proc = _run("block_generated_file_edit.py", _edit(goc), disabled="block-generated-file-edit")
    assert proc.returncode == 0


# ---- warn-no-read-zone -----------------------------------------------------

def test_nhac_khi_doc_98_ignore_o_muc_strict():
    payload = {"tool_name": "Read",
               "tool_input": {"file_path": "/x/QN OS/98 Ignore/cu.md"}}
    proc = _run("warn_no_read_zone.py", payload, profile="strict")
    assert proc.returncode == 0
    assert "98 Ignore" in proc.stderr


def test_khong_nhac_o_muc_standard():
    payload = {"tool_name": "Read",
               "tool_input": {"file_path": "/x/QN OS/98 Ignore/cu.md"}}
    proc = _run("warn_no_read_zone.py", payload, profile="standard")
    assert proc.returncode == 0
    assert proc.stderr == ""


def test_khong_nhac_file_ngoai_vung(tmp_path):
    payload = {"tool_name": "Read", "tool_input": {"file_path": "/x/QN OS/GOALS.md"}}
    proc = _run("warn_no_read_zone.py", payload, profile="strict")
    assert proc.returncode == 0
    assert proc.stderr == ""


# ---- check-session-end ---------------------------------------------------

def _transcript_line(tool, fp):
    return json.dumps({"type": "assistant", "message": {"content": [
        {"type": "tool_use", "name": tool, "input": {"file_path": fp}}]}})


def test_changed_files_boc_dung_va_khong_trung(tmp_path):
    tp = tmp_path / "phien.jsonl"
    tp.write_text("\n".join([
        _transcript_line("Write", "/v/QN OS/(C) A.md"),
        _transcript_line("Read", "/v/QN OS/(C) B.md"),      # tool đọc — bỏ
        _transcript_line("Edit", "/v/QN OS/(C) A.md"),      # trùng — bỏ
        "dong rac khong phai json",
        _transcript_line("Edit", "/v/QN OS/(C) C.md"),
    ]) + "\n", encoding="utf-8")
    assert changed_files(str(tp)) == ["/v/QN OS/(C) A.md", "/v/QN OS/(C) C.md"]


def test_tong_kiem_cho_qua_khi_khong_co_file_thuoc_dien(tmp_path):
    tp = tmp_path / "phien.jsonl"
    tp.write_text(_transcript_line("Write", str(tmp_path / "ngoai-vault.md")) + "\n",
                  encoding="utf-8")
    proc = _run("check_session_end.py", {"transcript_path": str(tp)})
    assert proc.returncode == 0


def test_tong_kiem_khong_transcript_thi_cho_qua():
    proc = _run("check_session_end.py", {})
    assert proc.returncode == 0


def test_tong_kiem_tat_duoc_bang_bien_moi_truong(tmp_path):
    tp = tmp_path / "phien.jsonl"
    tp.write_text("", encoding="utf-8")
    proc = _run("check_session_end.py", {"transcript_path": str(tp)},
                disabled="check-session-end")
    assert proc.returncode == 0


# ---- bộ cài: hook phải phủ MỌI điểm vào phiên của vault ---------------------
# Ca hồi quy từ nghiệm thu Đợt 2: hook cài ở một chỗ nhưng phiên mở từ cwd khác
# không đọc settings đó → bộ hook không nổ. SETTINGS_TARGETS phải khớp điểm vào
# phiên chuẩn hiện hành của vault: QN OS (.claude ở gốc AI Brain đã giải thể).

def test_install_phu_diem_vao_phien():
    from install.install import SETTINGS_TARGETS, STATE, FILES
    from llmops.config import VAULT_QN_OS
    assert [str(p) for p in SETTINGS_TARGETS] \
        == [str(VAULT_QN_OS / ".claude" / "settings.json")]
    assert str(STATE).startswith(str(VAULT_QN_OS / ".claude") + "/")
    # Ngoài .claude chỉ được vật hóa file NỘI DUNG máy-sinh có dấu generated_from,
    # kiểm kê từng tên: hub · chuẩn văn bản · bản đồ quy trình (sinh từ khai báo skill).
    for _, dst in FILES:
        assert "/QN OS/.claude/" in str(dst) or str(dst) == str(Path.home() / ".claude" / "rules") \
            or str(dst).startswith(str(Path.home() / ".claude" / "skills") + "/") \
            or dst.name in {"CLAUDE.md", "(C) Chuẩn văn bản.md",
                            "(C) Bản đồ quy trình làm việc.md"}, \
            f"đích lạ ngoài .claude và không trong kiểm kê nội dung máy-sinh: {dst}"


# ---- lint-on-write: cổng bật/tắt (thân kiểm đã có bộ đề riêng ở test_turn_checks) --

def test_lint_khi_ghi_tat_duoc_bang_bien_moi_truong(tmp_path):
    f = tmp_path / "QN OS" / "(C) X.md"
    f.parent.mkdir()
    f.write_text("khong frontmatter\n", encoding="utf-8")
    proc = _run("lint_on_write.py", _edit(f), disabled="lint-on-write")
    assert proc.returncode == 0
