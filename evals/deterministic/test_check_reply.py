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
                 "QNOS_DISABLED_HOOKS", "QNOS_HOOK_PROFILE", R.VOTES_ENV,
                 SUITE_ENV):
        monkeypatch.delenv(name, raising=False)
    # Các ca dưới đây kiểm luật chặn, nên bật chế độ chặn; mặc định của hook là chỉ đo.
    monkeypatch.setenv(R.MODE_ENV, "block")
    # Phép kiểm cần câu lệnh của phiên chạy ở mọi câu trả lời dài, tức thêm một lần gọi
    # model. Các ca về lượt đọc chung đếm số lần gọi, nên mặc định bộ đề tắt loại phép kiểm
    # này; ca nào kiểm chính nó thì bật lại sổ thật bằng `_so_that`.
    monkeypatch.setattr(R, "load_lesson_checks",
                        lambda *a, **k: [c for c in REAL_LOAD(*a, **k) if not c.get("can_cau_lenh")])


def _so_that(monkeypatch):
    monkeypatch.setattr(R, "load_lesson_checks", REAL_LOAD)


REAL_LOAD = R.load_lesson_checks
SUITE_ENV = "QNOS_CHECK_REPLY_SUITE"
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
    # Câu trả lời cũ đã hiện trên màn hình: chỉ gửi đoạn viết lại, không gửi lại cả bài.
    assert "CHỈ gửi các đoạn đã viết lại" in msg and "không gửi lại cả câu trả lời" in msg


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
    assert code == 0 and len(calls) == R.VOTES


def test_phien_con_cua_chinh_hook_thi_khong_chay(tmp_path, monkeypatch):
    monkeypatch.setenv(R.CHILD_ENV, "1")
    code, _, calls = _run(tmp_path, llm_out=_flags(("NANG", "x")))
    assert code == 0 and calls == []


def test_tat_duoc_bang_bien_moi_truong(tmp_path, monkeypatch):
    monkeypatch.setenv("QNOS_DISABLED_HOOKS", "check-reply")
    code, _, calls = _run(tmp_path, llm_out=_flags(("NANG", "x")))
    assert code == 0 and calls == []


def test_mac_dinh_chi_do_khong_chan(tmp_path, monkeypatch):
    monkeypatch.delenv(R.MODE_ENV, raising=False)
    code, msg, calls = _run(tmp_path, llm_out=_flags(("NANG", "x")))
    assert code == 0 and len(calls) == R.VOTES
    row = json.loads((tmp_path / "log.jsonl").read_text(encoding="utf-8").splitlines()[-1])
    assert row["n_heavy"] == 1 and row["blocked"] is False


def test_che_do_dem_khong_chan(tmp_path, monkeypatch):
    monkeypatch.setenv("QNOS_CHECK_REPLY_MODE", "count")
    code, _, calls = _run(tmp_path, llm_out=_flags(("NANG", "x")))
    assert code == 0 and len(calls) == R.VOTES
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


# ----------- bản sửa 10/12/2026: model chấm biết câu lệnh và từ Giám đốc đã quen
# Đo trên 40 đoạn đã chấm tay: sáu đoạn bị nêu nhầm vì dùng từ Giám đốc đã quen
# hoặc vault đã đăng ký ("đọc lạnh", "Đứng đâu", "khuôn mới"...).

def test_lay_cau_lenh_that_gan_nhat_cua_nguoi_dung(tmp_path):
    note = _user("<task-notification>\n<task-id>x</task-id>\n</task-notification>")
    tp = _transcript(tmp_path, _user("hỏi cũ"), _assistant(_text("đáp cũ")),
                     _user("thử khuôn mới trên dữ liệu tháng 11"), _assistant(_text("đáp")), note)
    assert R.last_prompt(str(tp)) == "thử khuôn mới trên dữ liệu tháng 11"
    assert R.last_prompt(str(tmp_path / "khong-co.jsonl")) == ""


def test_loi_dan_mang_cau_lenh_cua_nguoi_doc():
    p = R.build_prompt("Đây là câu trả lời.", frozenset({"vsaf"}), "thử khuôn mới")
    assert "thử khuôn mới" in p
    assert "Đây là câu trả lời." in p
    assert R.build_prompt("x", frozenset(), "") .count("<<<") == 1   # không có câu lệnh thì bỏ khối đó


def test_tu_da_quen_doc_them_tu_file_rieng(tmp_path, monkeypatch):
    f = tmp_path / "known-terms.txt"
    f.write_text("# ghi chú\nđọc lạnh\n\nĐứng đâu\n", encoding="utf-8")
    monkeypatch.setattr(R, "KNOWN_TERMS_FILE", f)
    words = R.known_words()
    assert "đọc lạnh" in words and "Đứng đâu" in words and "# ghi chú" not in words
    monkeypatch.setattr(R, "KNOWN_TERMS_FILE", tmp_path / "khong-co.txt")
    assert "đọc lạnh" not in R.known_words()


def test_hook_dua_cau_lenh_vao_loi_dan(tmp_path):
    tp = _transcript(tmp_path, _user("thử khuôn mới trên dữ liệu tháng 11"), _assistant(_text(LONG)))
    calls = []
    R.run({"transcript_path": str(tp), "session_id": "s1"},
          call_llm=lambda p: calls.append(p), log_path=tmp_path / "log.jsonl")
    assert "thử khuôn mới trên dữ liệu tháng 11" in calls[0]


# ----------- 11/12/2026: chỉ chặn khi hai lượt đọc cùng nêu nặng một đoạn
# Đo ngày 10/12/2026: cùng một lời dặn, chạy hai lần thì 19 trên 40 câu trả lời đổi
# giữa chặn và không chặn. Hook nay cho model đọc hai lượt cùng lúc và chỉ chặn đoạn
# mà cả hai lượt cùng xếp vào mức nặng.

def _run_votes(tmp_path, outs, **data):
    tp = _transcript(tmp_path, _user("hỏi"), _assistant(_text(LONG)))
    it = iter(outs)
    lock_free = []

    def fake(prompt):
        lock_free.append(prompt)
        return next(it)

    code, msg = R.run({"transcript_path": str(tp), "session_id": "s1", **data},
                      call_llm=fake, log_path=tmp_path / "log.jsonl", parallel=False)
    row = json.loads((tmp_path / "log.jsonl").read_text(encoding="utf-8").splitlines()[-1])
    return code, msg, row


def test_hai_luot_cung_neu_nang_mot_doan_thi_chan(tmp_path):
    a = _flags(("NANG", "node khối lượng thuê ngoài giữ cả hai thuộc tính"))
    b = _flags(("NANG", "khối lượng thuê ngoài giữ cả hai thuộc tính, công việc và hệ"))
    code, msg, row = _run_votes(tmp_path, [a, b])
    assert code == 2 and "giữ cả hai thuộc tính" in msg
    assert row["n_heavy"] == 1 and row["n_heavy_one_vote"] == 0 and row["blocked"] is True


def test_chi_mot_luot_neu_nang_thi_khong_chan(tmp_path):
    a = _flags(("NANG", "vòng đọc lạnh đầu tìm ra sáu lỗi nặng"))
    b = _flags(("NHE", "vòng đọc lạnh đầu tìm ra sáu lỗi nặng"))
    code, _, row = _run_votes(tmp_path, [a, b])
    assert code == 0
    assert row["n_heavy"] == 0 and row["n_heavy_one_vote"] == 1 and row["blocked"] is False


def test_hai_luot_neu_nang_hai_doan_khac_nhau_thi_khong_chan(tmp_path):
    a = _flags(("NANG", "sổ nỗ lực ở sheet năm chưa có cột mã việc"))
    b = _flags(("NANG", "bốn điểm chờ Giám đốc quyết là sáu, mười một"))
    code, _, row = _run_votes(tmp_path, [a, b])
    assert code == 0 and row["n_heavy"] == 0 and row["n_heavy_one_vote"] == 2


def test_mot_luot_khong_tra_loi_thi_khong_chan(tmp_path):
    code, _, row = _run_votes(tmp_path, [_flags(("NANG", "đoạn khó hiểu thứ nhất của bài")), None])
    assert code == 0 and row["answered"] == 1 and row["blocked"] is False


def test_dat_mot_luot_thi_ve_cach_cu(tmp_path, monkeypatch):
    monkeypatch.setenv("QNOS_CHECK_REPLY_VOTES", "1")
    code, _, row = _run_votes(tmp_path, [_flags(("NANG", "đoạn khó hiểu thứ nhất của bài"))])
    assert code == 2 and row["n_heavy"] == 1


def test_gop_hai_luot_la_ham_thuan():
    a = [{"severity": "NANG", "quote": "token một run", "kind": "a", "reason": "x"}]
    b = [{"severity": "NANG", "quote": "runtime tách rời, token một run", "kind": "c", "reason": "y"}]
    assert [f["quote"] for f in R.confirmed_heavy([a, b])] == ["token một run"]
    assert R.confirmed_heavy([a, []]) == []
    assert R.confirmed_heavy([a]) == a


# ------------- phiên làm bài của máy chạy bộ bài vẫn được đọc lại (15/12/2026)

def test_phien_chay_bo_bai_van_chay_khi_khong_nguoi(tmp_path, monkeypatch):
    """Máy chạy bộ bài mở phiên `claude -p` (không người) và đặt biến riêng để hook
    vẫn đọc lại; ca đêm không đặt biến này nên vẫn được bỏ qua."""
    monkeypatch.setenv("CLAUDE_CODE_SESSION_ATTENDED", "0")
    monkeypatch.setenv(SUITE_ENV, "1")
    code, _, calls = _run(tmp_path, llm_out=_flags(("NANG", "x")))
    assert code == 2 and len(calls) == R.VOTES


def test_phien_chay_bo_bai_doi_viet_lai_ca_cau_tra_loi(tmp_path, monkeypatch):
    """Máy chấm chỉ đọc câu trả lời cuối của phiên, nên ở phiên chạy bộ bài hook đòi
    gửi lại toàn bộ câu trả lời đã sửa, không chỉ các đoạn viết lại."""
    monkeypatch.setenv("CLAUDE_CODE_SESSION_ATTENDED", "0")
    monkeypatch.setenv(SUITE_ENV, "1")
    code, msg, _ = _run(tmp_path, llm_out=_flags(("NANG", "các báo cáo")))
    assert code == 2 and "các báo cáo" in msg
    assert "Gửi lại TOÀN BỘ câu trả lời" in msg
    assert "CHỈ gửi các đoạn đã viết lại" not in msg


# ------------------------------------------- phép kiểm của bài học lặp lại

def test_phep_kiem_chan_bat_ma_tro_va_chan_khong_can_model(tmp_path, monkeypatch):
    monkeypatch.setenv(R.MODE_ENV, "count")
    code, msg, calls = _run(tmp_path, reply="Việc TV-122 chậm nhất tuần.", llm_out=_flags())
    assert code == 2 and "TV-122" in msg and "Viết lại đoạn:" in msg and calls == []
    row = json.loads((tmp_path / "log.jsonl").read_text(encoding="utf-8").splitlines()[-1])
    assert row["lesson_checks"][0]["id"] == "ma-dung-tro" and row["blocked"] is True


def test_phep_kiem_che_do_dem_chi_ghi_so(tmp_path):
    code, msg, calls = _run(tmp_path, reply=LONG + " Xem `map.md`.", llm_out=_flags())
    assert code == 0
    row = json.loads((tmp_path / "log.jsonl").read_text(encoding="utf-8").splitlines()[-1])
    assert [c["id"] for c in row["lesson_checks"]] == ["file-thieu-link"]


def test_cau_hoi_haiku_chi_hoi_khi_cau_tra_loi_ket_bang_phuong_an(tmp_path):
    reply = LONG + "\n\nAnh chọn hướng nào?\n1. Làm A.\n2. Làm B.\n\nAnh cũng có thể gõ cách khác."
    code, msg, calls = _run(tmp_path, reply=reply, llm_out=_flags())
    asked = [c for c in calls if "đọc gì" in c]
    assert len(asked) == 1
    _, _, calls = _run(tmp_path, reply=LONG, llm_out=_flags())
    assert not [c for c in calls if "đọc gì" in c]


def test_da_qua_mot_vong_viet_lai_thi_phep_kiem_khong_chan_nua(tmp_path):
    code, _, _ = _run(tmp_path, reply="Việc TV-122 chậm nhất.", llm_out=_flags(), stop_hook_active=True)
    assert code == 0


def test_so_dang_ky_phep_kiem_dung_khuon(monkeypatch):
    _so_that(monkeypatch)
    reg = R.load_lesson_checks()
    assert {c["id"] for c in reg} == {"ma-dung-tro", "file-thieu-link", "phuong-an-thieu-co-che",
                                      "ten-chua-nhac-nghia"}
    for c in reg:
        assert c["loai"] in ("mau", "haiku") and c["che_do"] in ("chan", "dem") and c["mo_ta"]



# ---- phép kiểm cần câu lệnh của phiên: tên người đọc chưa từng dùng mà không nhắc nghĩa
# Đối chứng 24/12/2026 trên 238 câu đạt và 208 câu hỏng: 388 trên 615 lần một tên bị nêu
# khó hiểu là tên đã dùng ở câu trả lời trước trong phiên. Lượt đọc chung không thấy
# các câu lệnh trước nên không biết tên nào người đọc đã dùng.

NAME_CHECK = {"id": "ten-thu", "loai": "haiku", "che_do": "dem", "khi": ".", "can_cau_lenh": True,
              "mo_ta": "tên chưa nhắc nghĩa", "cau_hoi": "Có tên nào chưa nhắc nghĩa không?"}


def test_gom_moi_cau_lenh_that_cua_phien(tmp_path):
    note = _user("<task-notification>x</task-notification>")
    tool = {"type": "user", "message": {"role": "user", "content": [
        {"type": "tool_result", "content": "kết quả lệnh"}]}}
    tp = _transcript(tmp_path, _user("lập bảng trùng việc"), _assistant(_text("đáp")), note, tool,
                     _user("duyệt bảng"), _assistant(_text("đáp")))
    assert R.user_prompts(str(tp)) == ["lập bảng trùng việc", "duyệt bảng"]
    assert R.last_prompt(str(tp)) == "duyệt bảng"
    assert R.user_prompts(str(tmp_path / "khong-co.jsonl")) == []


def test_phep_kiem_can_cau_lenh_nhan_cau_lenh_va_tu_da_quen():
    calls = []
    R.lesson_checks("Máy dò chuỗi vẫn chờ.", lambda p: calls.append(p), [NAME_CHECK],
                    prompts=["lập bảng trùng việc", "duyệt bảng"], known=frozenset({"ca đêm"}))
    assert len(calls) == 1
    assert "lập bảng trùng việc" in calls[0] and "duyệt bảng" in calls[0] and "ca đêm" in calls[0]
    assert "Máy dò chuỗi vẫn chờ." in calls[0]


def test_phep_kiem_khong_khai_can_cau_lenh_thi_khong_nhan_cau_lenh():
    calls = []
    plain = {**NAME_CHECK, "can_cau_lenh": False}
    R.lesson_checks("Máy dò chuỗi vẫn chờ.", lambda p: calls.append(p), [plain],
                    prompts=["lập bảng trùng việc"], known=frozenset())
    assert "lập bảng trùng việc" not in calls[0]


def test_cau_lenh_cua_phien_dai_thi_giu_phan_gan_nhat():
    calls = []
    prompts = ["câu đầu phiên rất cũ"] + ["x" * 900] * 20 + ["câu mới nhất"]
    R.lesson_checks("Trả lời.", lambda p: calls.append(p), [NAME_CHECK], prompts=prompts, known=frozenset())
    assert "câu mới nhất" in calls[0] and "câu đầu phiên rất cũ" not in calls[0]


def test_moi_ten_vi_pham_ghi_mot_dong():
    out = json.dumps({"vi_pham": True, "ten": ["máy dò chuỗi", "điểm 53"], "doan": "x"}, ensure_ascii=False)
    hits = R.lesson_checks("Máy dò chuỗi chờ điểm 53.", lambda p: out, [NAME_CHECK], prompts=[], known=frozenset())
    assert [(h["id"], h["quote"]) for h in hits] == [("ten-thu", "máy dò chuỗi"), ("ten-thu", "điểm 53")]
    one = json.dumps({"vi_pham": True, "doan": "cả đoạn"}, ensure_ascii=False)
    assert [h["quote"] for h in R.lesson_checks("x", lambda p: one, [NAME_CHECK], prompts=[], known=frozenset())] == ["cả đoạn"]


def test_hook_dua_moi_cau_lenh_cua_phien_cho_phep_kiem_ten(tmp_path, monkeypatch):
    monkeypatch.setenv(R.MODE_ENV, "count")
    _so_that(monkeypatch)
    tp = _transcript(tmp_path, _user("gom nhóm lỗi tháng 12"), _assistant(_text("đáp")),
                     _user("chọn nhóm đầu"), _assistant(_text(LONG)))
    calls = []

    def fake(prompt):
        calls.append(prompt)
        return json.dumps({"vi_pham": True, "ten": ["cờ nặng"], "flags": []}, ensure_ascii=False)

    code, _ = R.run({"transcript_path": str(tp), "session_id": "s1"}, call_llm=fake,
                    log_path=tmp_path / "log.jsonl")
    assert code == 0                                      # chế độ đếm: không chặn
    assert [c for c in calls if "gom nhóm lỗi tháng 12" in c and "chọn nhóm đầu" in c]
    row = json.loads((tmp_path / "log.jsonl").read_text(encoding="utf-8").splitlines()[-1])
    assert {"id": "ten-chua-nhac-nghia", "quote": "cờ nặng"}.items() <= {
        k: v for h in row["lesson_checks"] if h["id"] == "ten-chua-nhac-nghia" for k, v in h.items()}.items()

