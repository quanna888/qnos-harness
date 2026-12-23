"""Hồ sơ việc ba tầng: cắt lượt, gom yêu cầu, chia việc, trạng thái kết thúc."""
import json
from datetime import datetime, timezone

from llmops import jobs, step_judge

NOW = datetime(2026, 12, 23, 12, tzinfo=timezone.utc)


def _user(text, at, sid="s1", uuid=None):
    return {"type": "user", "timestamp": at, "sessionId": sid, "uuid": uuid or f"u-{at}-{text[:8]}",
            "message": {"role": "user", "content": text}}


def _bot(at, text="", tools=(), sid="s1"):
    content = ([{"type": "text", "text": text}] if text else []) + [
        {"type": "tool_use", "id": f"t{i}", "name": n, "input": inp} for i, (n, inp) in enumerate(tools)]
    return {"type": "assistant", "timestamp": at, "sessionId": sid, "uuid": f"a-{at}",
            "message": {"role": "assistant", "content": content, "usage": {"input_tokens": 10, "output_tokens": 5}}}


def _write(tmp_path, name, rows):
    path = tmp_path / f"{name}.jsonl"
    path.write_text("\n".join(json.dumps(r, ensure_ascii=False) for r in rows) + "\n", encoding="utf-8")
    return path


def _turn(seq, prompt, at="2026-12-20T08:00:00Z", **kw):
    base = {"seq": seq, "at": at, "kind": "prompt", "prompt": prompt, "reply": "đã làm xong phần này",
            "files": [], "skills": [], "commit": False, "new_plan": False, "scope": "", "tok_in": 0,
            "tok_out": 0, "mark": False}
    return {**base, **kw}


def test_cat_luot_bo_lenh_san_co_va_dong_may_chen(tmp_path):
    rows = [_user("<system-reminder>nhắc</system-reminder>", "2026-12-20T08:00:00Z"),
            _user("Viết báo cáo tháng cho tôi", "2026-12-20T08:00:01Z"),
            _bot("2026-12-20T08:00:02Z", "Đây là báo cáo.", [("Write", {"file_path": "/x/bao-cao.md"})]),
            _user("<command-name>/model</command-name>", "2026-12-20T08:00:03Z"),
            _user("Stop hook feedback: viết lại", "2026-12-20T08:00:04Z"),
            _user("ok", "2026-12-20T08:00:05Z"),
            _bot("2026-12-20T08:00:06Z", "Xong.", [("Bash", {"command": "git commit -m x"})])]
    turns, parent = jobs.scan_session(_write(tmp_path, "s1", rows))
    assert [t["prompt"] for t in turns] == ["Viết báo cáo tháng cho tôi", "ok"] and parent == ""
    assert turns[0]["files"] == ["/x/bao-cao.md"] and turns[0]["reply"] == "Đây là báo cáo."
    assert turns[1]["commit"] and turns[0]["tok_in"] == 10
    assert "violations" in turns[0] and "gate" in turns[0]


def test_tin_gui_giua_luot_khong_tinh_hai_lan(tmp_path):
    queued = {"type": "attachment", "timestamp": "2026-12-20T08:00:03Z", "sessionId": "s1", "uuid": "q1",
              "attachment": {"type": "queued_command", "origin": {"kind": "human"}, "prompt": "thêm mục rủi ro vào"}}
    rows = [_user("Viết báo cáo tháng cho tôi", "2026-12-20T08:00:01Z"), _bot("2026-12-20T08:00:02Z", "Đang viết."),
            queued, _user("thêm mục rủi ro vào", "2026-12-20T08:00:04Z"), _bot("2026-12-20T08:00:05Z", "Đã thêm.")]
    turns, _ = jobs.scan_session(_write(tmp_path, "s1", rows))
    assert len(turns) == 2


def test_hook_chan_ghi_ten_hook_va_cau_tra_loi_bi_chan(tmp_path):
    block = {"type": "attachment", "timestamp": "2026-12-20T08:00:03Z", "sessionId": "s1", "uuid": "h1",
             "attachment": {"type": "hook_blocking_error", "hookEvent": "Stop",
                            "blockingError": {"blockingError": "[python3 hooks/check_reply.py]: đoạn 2 khó hiểu"}}}
    rows = [_user("Giải thích cơ chế này", "2026-12-20T08:00:01Z"), _bot("2026-12-20T08:00:02Z", "Bản một."),
            block, _bot("2026-12-20T08:00:04Z", "Bản hai.")]
    turns, _ = jobs.scan_session(_write(tmp_path, "s1", rows))
    assert turns[0]["hook_blocks"] == [{"hook": "check_reply", "event": "Stop", "reason": "đoạn 2 khó hiểu"}]
    assert turns[0]["reply_blocked"] == "Bản một." and turns[0]["reply"] == "Bản hai."


def test_loi_dap_ngan_thuoc_yeu_cau_dang_mo():
    turns = [_turn(1, "Viết báo cáo tháng"), _turn(2, "1"), _turn(3, "Sửa mục hai cho rõ hơn"), _turn(4, "commit")]
    requests = jobs.group_requests(turns)
    assert [len(r["turns"]) for r in requests] == [2, 2]


def test_viec_moi_khi_claude_khai_hoac_may_phan_khac_viec():
    turns = [_turn(1, "Viết báo cáo tháng"), _turn(2, "Sửa mục hai cho rõ hơn"),
             _turn(3, "Giờ dựng slide hội nghị", new_plan=True, scope="new_task"),
             _turn(4, "Tra giúp tôi giá core banking", step={"same_job": False, "correction": False})]
    groups = jobs.split_jobs(jobs.group_requests(turns))
    assert [len(g) for g in groups] == [2, 1, 1]


def test_trang_thai_da_chot_dung_dang_mo():
    wrote = _turn(1, "Viết báo cáo", files=["/x/a.md"])
    assert jobs.close_state([wrote, _turn(2, "commit", commit=True)], False, NOW)[0] == jobs.CLOSED
    assert jobs.close_state([wrote], True, NOW) == (jobs.CLOSED, "Giám đốc sang việc khác mà không sửa")
    assert jobs.close_state([_turn(1, "Sai rồi #sua", mark=True)], True, NOW)[0] == jobs.OPEN
    old = _turn(1, "Viết báo cáo", at="2026-12-01T08:00:00Z")
    assert jobs.close_state([old], False, NOW)[0] == jobs.STALLED
    assert jobs.close_state([wrote], False, NOW)[0] == jobs.OPEN


def test_phien_re_nhanh_noi_viec_cuoi_cua_phien_me():
    mother = [_turn(1, "Viết báo cáo tháng")]
    child = [_turn(1, "Sửa mục hai cho rõ hơn"), _turn(2, "Dựng slide hội nghị", new_plan=True, scope="new_task")]
    out = jobs.assemble([("me", mother, ""), ("con", child, "me")], {}, [], NOW)
    assert [j["sessions"] for j in out] == [["me", "con"], ["con"]]
    assert out[0]["n_requests"] == 2 and out[0]["status"] == jobs.CLOSED


def test_phien_ban_harness_la_lan_phat_hanh_truoc_luc_mo_viec():
    releases = [{"at": "2026-12-01T00:00:00+00:00", "commit": "aaa"}, {"at": "2026-12-21T00:00:00+00:00", "commit": "bbb"}]
    assert jobs.harness_at("2026-12-20T08:00:00Z", releases) == "aaa"
    assert jobs.harness_at("2026-12-22T08:00:00Z", releases) == "bbb"


def test_buoc_noi_mang_ma_bam_va_nhan_loi_phan():
    turns = [_turn(1, "Viết báo cáo tháng"), _turn(2, "Chỗ này sai số liệu rồi")]
    pairs = jobs.step_pairs(turns)
    assert len(pairs) == 1 and turns[1]["step_key"] == pairs[0]["key"]
    cache, stats = step_judge.judge(pairs, {}, cap=5, call_fn=lambda p: '{"cung_viec": true, "la_cau_sua": true, "loi": "Claude báo số chưa kiểm"}')
    assert cache[pairs[0]["key"]] == {"same_job": True, "correction": True, "error": "Claude báo số chưa kiểm"}
    assert stats["moi"] == 1
    again, stats = step_judge.judge(pairs, cache, cap=5, call_fn=lambda p: 1 / 0)
    assert again == cache and stats["cache"] == 1


def test_may_phan_tra_sai_khuon_thi_khong_ghi():
    pairs = [{"key": "k", "ask": "a", "reply": "r", "prompt": "p", "at": ""}]
    cache, stats = step_judge.judge(pairs, {}, cap=5, call_fn=lambda p: "không phải json")
    assert cache == {} and stats["loi"] == 1
    assert step_judge.parse('{"cung_viec": "co", "la_cau_sua": false}') is None


def test_luot_dau_gom_ca_hang_truoc_lenh(tmp_path):
    # Ca hồi quy: luật nạp lúc mở phiên đứng TRƯỚC câu lệnh đầu tiên trong transcript;
    # lượt đầu phải gom từ đầu file, bỏ là mất dấu luật đã nạp.
    loaded = {"type": "attachment", "timestamp": "2026-12-20T07:59:00Z", "sessionId": "s1", "uuid": "m1",
              "attachment": {"type": "nested_memory", "displayPath": "QN OS/CLAUDE.md", "content": {"content": "luật"}}}
    rows = [loaded, _user("câu lệnh đầu tiên của phiên", "2026-12-20T08:00:01Z"), _bot("2026-12-20T08:00:02Z", "Đã rõ.")]
    turns, _ = jobs.scan_session(_write(tmp_path, "s1", rows))
    assert len(turns) == 1 and turns[0]["loaded"] == ["QN OS/CLAUDE.md"]


def test_doc_lai_phien_con_khong_lam_mat_luot_cua_phien_me():
    # Việc nối hai phiên; phiên mẹ đã quá hạn đọc, phiên con còn mới: dựng lại phải giữ lượt của phiên mẹ.
    old = [{"id": "par-1", "sessions": ["par", "chi"], "started": "2026-11-01T08:00:00Z"}]
    assert jobs.reread_set({"chi"}, old, {"par", "chi"}) == {"par", "chi"}
    # transcript của phiên mẹ đã mất: việc giữ nguyên trong kho, không đọc lại phiên con
    assert jobs.reread_set({"chi", "moi"}, old, {"chi", "moi"}) == {"moi"}


def test_dong_ghi_do_trong_so_bi_bo_qua_khong_nem_loi(tmp_path, capsys):
    path = tmp_path / "so.jsonl"
    path.write_text('{"a": 1}\n{"a": 2, "b"', encoding="utf-8")
    assert jobs.load(path) == [{"a": 1}] and "dòng 2" in capsys.readouterr().err
    jobs.write_atomic(path, '{"a": 3}\n')
    assert jobs.load(path) == [{"a": 3}] and not (tmp_path / "so.jsonl.tmp").exists()


def test_token_cua_mot_tin_ghi_nhieu_dong_chi_cong_mot_lan(tmp_path):
    a, b = _bot("2026-12-20T08:00:02Z", "Phần một."), _bot("2026-12-20T08:00:03Z", "Phần hai.")
    a["message"]["id"] = b["message"]["id"] = "msg_1"
    turns, _ = jobs.scan_session(_write(tmp_path, "s1", [_user("Viết báo cáo tháng cho tôi", "2026-12-20T08:00:01Z"), a, b]))
    assert (turns[0]["tok_in"], turns[0]["tok_out"]) == (10, 5)


def test_phien_con_mo_dau_bang_viec_moi_thi_khong_ghep_vao_viec_cua_me():
    mother = [_turn(1, "Viết báo cáo tháng mười một cho tôi")]
    child = [_turn(1, "Soạn tờ trình mua máy chủ mới", at="2026-12-20T09:00:00Z", new_plan=True, scope="new_task")]
    out = jobs.assemble([("par", mother, ""), ("chi", child, "par")], {}, [], NOW)
    assert [j["sessions"] for j in out] == [["par"], ["chi"]]
    same = [_turn(1, "Sửa lại mục hai của báo cáo đó", at="2026-12-20T09:00:00Z")]
    out = jobs.assemble([("par", mother, ""), ("chi", same, "par")], {}, [], NOW)
    assert [j["sessions"] for j in out] == [["par", "chi"]]
