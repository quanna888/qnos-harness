"""Bộ đề máy cho hook check-reply — một model rẻ đọc lại câu trả lời cuối lượt.

Lời gọi model được thay bằng hàm giả: bộ đề chỉ kiểm phần tất định (bóc câu trả
lời từ transcript, dựng lời dặn, đọc kết quả, quyết chặn hay cho qua, ghi sổ).
"""

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from hooks import hook_switch, check_reply as R

import pytest

REPO = Path(__file__).resolve().parents[2]


@pytest.fixture(autouse=True)
def _moi_truong_sach(monkeypatch):
    """Bộ đề phải cho cùng kết quả dù chạy trong phiên có người, phiên tự động hay
    cửa sổ lệnh thường: gỡ mọi biến môi trường mà hook đọc."""
    for name in ("CLAUDE_CODE_SESSION_ATTENDED", R.CHILD_ENV, R.MODE_ENV,
                 "QNOS_DISABLED_HOOKS", "QNOS_HOOK_PROFILE"):
        monkeypatch.delenv(name, raising=False)
LONG = "Câu trả lời đủ dài để hook phải đọc lại. " * 20


def _transcript(tmp_path, *entries):
    tp = tmp_path / "t.jsonl"
    tp.write_text("\n".join(json.dumps(e, ensure_ascii=False) for e in entries),
                  encoding="utf-8")
    return tp


def _user(text):
    return {"type": "user", "message": {"role": "user", "content": text}}


def _assistant(*blocks, sidechain=False):
    return {"isSidechain": sidechain,
            "message": {"role": "assistant", "content": list(blocks)}}


def _text(t):
    return {"type": "text", "text": t}


def _flags(*pairs):
    return json.dumps({"flags": [{"severity": s, "kind": "a", "quote": q, "reason": "lý do"}
                                 for s, q in pairs]}, ensure_ascii=False)


def _run(tmp_path, reply=LONG, llm_out=None, **data):
    tp = _transcript(tmp_path, _user("hỏi"), _assistant(_text(reply)))
    calls = []

    def fake(prompt):
        calls.append(prompt)
        return llm_out

    code, msg = R.run({"transcript_path": str(tp), "session_id": "s1", **data},
                      call_llm=fake, log_path=tmp_path / "log.jsonl")
    return code, msg, calls


# ------------------------------------------------- bóc câu trả lời cuối lượt

def test_lay_doan_van_cuoi_cung_cua_tro_ly(tmp_path):
    tp = _transcript(tmp_path, _user("hỏi"), _assistant(_text("đoạn giữa lượt")),
                     _assistant({"type": "tool_use", "name": "Bash", "input": {}}),
                     _assistant(_text("câu trả lời cuối")))
    assert R.last_reply(str(tp)) == "câu trả lời cuối"


def test_bo_qua_van_cua_agent_con(tmp_path):
    tp = _transcript(tmp_path, _user("hỏi"), _assistant(_text("của phiên chính")),
                     _assistant(_text("của agent con"), sidechain=True))
    assert R.last_reply(str(tp)) == "của phiên chính"


def test_khong_lay_cau_tra_loi_cua_luot_truoc(tmp_path):
    tp = _transcript(tmp_path, _user("hỏi 1"), _assistant(_text("trả lời lượt trước")),
                     _user("hỏi 2"))
    assert R.last_reply(str(tp)) == ""


def test_transcript_hong_thi_tra_rong(tmp_path):
    assert R.last_reply(str(tmp_path / "khong-co.jsonl")) == ""


# ----------------------------------------------------- đọc kết quả của model

def test_doc_ket_qua_co_rao_ma():
    out = "```json\n" + _flags(("NANG", "token một run")) + "\n```"
    assert R.parse_flags(out) == [{"severity": "NANG", "kind": "a",
                                   "quote": "token một run", "reason": "lý do"}]


def test_ket_qua_rac_thi_khong_co_co():
    assert R.parse_flags("xin lỗi tôi không đọc được") == []
    assert R.parse_flags(None) == []
    assert R.parse_flags('{"flags": "sai kiểu"}') == []


def test_bo_co_khong_co_muc_hop_le():
    out = json.dumps({"flags": [{"severity": "VUA", "quote": "x"}, {"severity": "NHE"}]})
    assert R.parse_flags(out) == []


# ------------------------------------------------------------ dựng lời dặn

def test_loi_dan_mang_cau_tra_loi_va_tu_da_quen():
    p = R.build_prompt("Đây là câu trả lời.", frozenset({"vsaf", "ontology"}))
    assert "Đây là câu trả lời." in p
    assert "ontology" in p and "vsaf" in p
    assert "NANG" in p and "NHE" in p


# -------------------------------------------------------- quyết chặn / cho qua

def test_co_nang_thi_chan_va_neu_doan_trich(tmp_path):
    code, msg, _ = _run(tmp_path, llm_out=_flags(("NANG", "node giữ cả hai thuộc tính"),
                                                 ("NHE", "khớp mềm")))
    assert code == 2
    assert "node giữ cả hai thuộc tính" in msg
    assert "khớp mềm" not in msg          # cờ nhẹ chỉ ghi sổ, không bắt viết lại


def test_chi_co_co_nhe_thi_cho_qua_va_ghi_so(tmp_path):
    code, _, _ = _run(tmp_path, llm_out=_flags(("NHE", "khớp mềm")))
    assert code == 0
    row = json.loads((tmp_path / "log.jsonl").read_text(encoding="utf-8").splitlines()[-1])
    assert row["n_light"] == 1 and row["n_heavy"] == 0 and row["blocked"] is False
    assert row["flags"][0]["quote"] == "khớp mềm"


def test_cau_tra_loi_ngan_thi_khong_goi_model(tmp_path):
    code, _, calls = _run(tmp_path, reply="Xong rồi.", llm_out=_flags(("NANG", "x")))
    assert code == 0 and calls == []


def test_da_qua_mot_vong_viet_lai_thi_khong_chan_nua(tmp_path):
    code, _, calls = _run(tmp_path, llm_out=_flags(("NANG", "x")), stop_hook_active=True)
    assert code == 0 and calls == []


def test_model_khong_tra_loi_thi_cho_qua(tmp_path):
    code, _, calls = _run(tmp_path, llm_out=None)
    assert code == 0 and len(calls) == 1


def test_phien_con_cua_chinh_hook_thi_khong_chay(tmp_path, monkeypatch):
    monkeypatch.setenv(R.CHILD_ENV, "1")
    code, _, calls = _run(tmp_path, llm_out=_flags(("NANG", "x")))
    assert code == 0 and calls == []


def test_tat_duoc_bang_bien_moi_truong(tmp_path, monkeypatch):
    monkeypatch.setenv("QNOS_DISABLED_HOOKS", "check-reply")
    code, _, calls = _run(tmp_path, llm_out=_flags(("NANG", "x")))
    assert code == 0 and calls == []


def test_che_do_dem_khong_chan(tmp_path, monkeypatch):
    monkeypatch.setenv("QNOS_CHECK_REPLY_MODE", "count")
    code, _, calls = _run(tmp_path, llm_out=_flags(("NANG", "x")))
    assert code == 0 and len(calls) == 1
    row = json.loads((tmp_path / "log.jsonl").read_text(encoding="utf-8").splitlines()[-1])
    assert row["n_heavy"] == 1 and row["blocked"] is False


# ------------------------------------------------------------- đăng ký hook

def test_hook_co_trong_ban_ke_va_cong_tac(monkeypatch):
    manifest = json.loads((REPO / "manifests" / "hooks.json").read_text(encoding="utf-8"))
    row = [h for h in manifest["hooks"] if h["script"] == "check_reply.py"]
    assert row and row[0]["event"] == "Stop" and row[0]["id"] == "check-reply"
    monkeypatch.delenv("QNOS_DISABLED_HOOKS", raising=False)
    monkeypatch.setenv("QNOS_HOOK_PROFILE", "minimal")
    assert not hook_switch.enabled("check-reply")
    monkeypatch.setenv("QNOS_HOOK_PROFILE", "standard")
    assert hook_switch.enabled("check-reply")


def test_phien_tu_dong_khong_nguoi_thi_khong_chay(tmp_path, monkeypatch):
    """Ca đêm và signal brief chạy `claude -p` không người; chặn và bắt viết lại ở đó
    làm lệch kết quả của việc tự động. Claude Code đặt CLAUDE_CODE_SESSION_ATTENDED=0
    cho phiên loại này."""
    monkeypatch.setenv("CLAUDE_CODE_SESSION_ATTENDED", "0")
    code, _, calls = _run(tmp_path, llm_out=_flags(("NANG", "x")))
    assert code == 0 and calls == []


# ------------------------------------- lỗi do review mã nêu ngày 13/11/2026

def test_ban_ghi_he_thong_chen_khong_mo_luot_moi(tmp_path):
    meta = {"type": "user", "isMeta": True,
            "message": {"role": "user", "content": [{"type": "text", "text": "ghi chú hệ thống"}]}}
    note = _user("<task-notification>\n<task-id>x</task-id>\n</task-notification>")
    tp = _transcript(tmp_path, _user("hỏi"), _assistant(_text("câu trả lời")), meta, note)
    assert R.last_reply(str(tp)) == "câu trả lời"


def test_uu_tien_cau_tra_loi_do_claude_code_dua_thang(tmp_path):
    tp = _transcript(tmp_path, _user("hỏi"), _assistant(_text("đoạn giữa lượt " * 60)))
    calls = []
    R.run({"transcript_path": str(tp), "last_assistant_message": LONG + "bản cuối"},
          call_llm=lambda p: calls.append(p), log_path=tmp_path / "log.jsonl")
    assert "bản cuối" in calls[0]


def test_nhan_muc_co_viet_co_dau_van_duoc_nhan():
    out = json.dumps({"flags": [{"severity": "NẶNG", "quote": "x"},
                                {"severity": "nhẹ", "quote": "y"}]}, ensure_ascii=False)
    assert [f["severity"] for f in R.parse_flags(out)] == ["NANG", "NHE"]


def test_chu_thua_co_ngoac_nhon_sau_json_khong_lam_hong():
    out = _flags(("NANG", "x")) + "\nGhi chú: xem thêm {phụ lục}."
    assert len(R.parse_flags(out)) == 1


def test_so_chi_chu_may_doc_duoc(tmp_path):
    _run(tmp_path, llm_out=_flags(("NHE", "x")))
    assert (tmp_path / "log.jsonl").stat().st_mode & 0o077 == 0
