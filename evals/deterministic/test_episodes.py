"""Ca kiểm máy gom Episode: hồ sơ trọn một việc, dựng từ transcript Claude Code.

Dữ liệu ở đây là transcript tự dựng, không chép nội dung phiên thật (repo công khai).
"""

import json

from llmops import episodes as ep


def _user(text, meta=False):
    return {"type": "user", "isMeta": meta, "timestamp": "2026-12-15T01:00:00Z",
            "message": {"role": "user", "content": text}}


def _say(text):
    return {"type": "assistant", "timestamp": "2026-12-15T01:00:05Z",
            "message": {"role": "assistant", "content": [{"type": "text", "text": text}]}}


def _tool(name, **inp):
    return {"type": "assistant", "timestamp": "2026-12-15T01:00:03Z",
            "message": {"role": "assistant", "content": [{"type": "tool_use", "name": name, "input": inp}]}}


def _plan(scope):
    return _tool("mcp__ccd_turn__update_plan", items=[], scope=scope)


def _advance():
    return _tool("mcp__ccd_turn__update_plan", advance=True)


def _result():
    return {"type": "user", "message": {"role": "user", "content": [
        {"type": "tool_result", "content": "ok"}]}}


HOOK = ("Stop hook feedback:\n[python3 \"/x/hooks/check_reply.py\"]: Người đọc lại không hiểu được "
        "các đoạn sau.\n- «cụm nén» — thiếu chủ ngữ")


def _session():
    return [
        _user("Viết bảng so sánh hai công cụ"),
        _plan("first_task"),
        _tool("Write", file_path="/vault/a.md"),
        _result(),
        _say("Bản đầu có cụm nén."),
        _user(HOOK, meta=True),
        _say("Viết lại đoạn: câu đủ chủ ngữ."),
        _user("vẫn khó hiểu, viết lại cho dễ hiểu"),
        _plan("continuation"),
        _say("Bản hai dễ hiểu."),
        _user("commit đi"),
        _tool("Bash", command="git commit -m 'docs: bang so sanh'"),
        _result(),
        _say("Đã commit."),
        _user("<system-reminder>máy chèn, không phải câu lệnh</system-reminder>"),
        _user("Giờ làm việc khác: đếm số file trong thư mục"),
        _plan("new_task"),
        _advance(),
        _say("Có 12 file."),
        _user("Thêm cột kích thước cho bảng đếm"),
        _plan("continuation"),
        _say("Đã thêm cột."),
    ]


def test_tach_luot_theo_cau_lenh_that():
    turns = ep.split_turns(ep.parse_events(_session()))
    assert [t["prompt"] for t in turns] == [
        "Viết bảng so sánh hai công cụ", "vẫn khó hiểu, viết lại cho dễ hiểu",
        "commit đi", "Giờ làm việc khác: đếm số file trong thư mục", "Thêm cột kích thước cho bảng đếm"]
    assert turns[0]["files"] == ["/vault/a.md"]
    assert turns[2]["commit"] is True and turns[0]["commit"] is False


def test_hook_chan_giu_ca_ban_bi_chan_lan_ban_viet_lai():
    first = ep.split_turns(ep.parse_events(_session()))[0]
    assert first["reply_blocked"] == "Bản đầu có cụm nén."
    assert first["reply"] == "Viết lại đoạn: câu đủ chủ ngữ."
    assert first["hook_reasons"] == ["«cụm nén» — thiếu chủ ngữ"]


def test_danh_sach_viec_moi_mo_episode_cau_sua_thi_o_lai():
    episodes = ep.group_episodes(ep.split_turns(ep.parse_events(_session())), "abcdef12-0000")
    assert [e["n_turns"] for e in episodes] == [3, 1, 1]
    assert [e["id"] for e in episodes] == ["abcdef12-1", "abcdef12-4", "abcdef12-5"]
    assert [e["scope"] for e in episodes] == ["first_task", "new_task", "continuation"]
    assert [e["follows"] for e in episodes] == ["", "", "abcdef12-4"]
    assert episodes[0]["commits"] == 1 and episodes[0]["files"] == ["/vault/a.md"]


def test_phien_khong_khai_viec_la_mot_episode():
    lines = [_user("Chạy báo cáo sáng"), _say("Xong phần một."), _user("tiếp"), _say("Xong.")]
    episodes = ep.group_episodes(ep.split_turns(ep.parse_events(lines)), "s1")
    assert len(episodes) == 1 and episodes[0]["scope"] == "khong-khai"


def test_cau_sua_cua_nguoi_dung():
    for text in ("vẫn khó hiểu, thử phương án khác", "sai rồi", "chưa đúng ý tôi", "không phải vậy",
                 "Mục hai --> nội dung chưa đúng với thực tế"):
        assert ep.is_correction(text), text
    for text in ("commit đi", "1", "ok", "Chạy bài số một", "Bạn có thấy không?", "không có gì thêm",
                 "Sửa lại HTML, để danh mục ở cột trái", "viết lại mục 8 chi tiết hơn", "sai số đo",
                 "tôi nhầm session", "không sai, cứ làm tiếp", "đừng nhầm lẫn hai khái niệm", "cập nhật <pasted_content id=\"x\">ba khái niệm hay bị nhầm</pasted_content>"):
        assert not ep.is_correction(text), text


def test_ung_vien_bai_kiem_tra_tu_hook_chan_va_tu_cau_sua():
    episode = ep.group_episodes(ep.split_turns(ep.parse_events(_session())), "s1")[0]
    kinds = [(c["kind"], c["turn"]) for c in episode["candidates"]]
    assert kinds == [("hook", 1), ("sua", 1)]
    sua = episode["candidates"][1]
    assert sua["de"] == "Viết bảng so sánh hai công cụ"
    assert sua["mau_truot"] == "Viết lại đoạn: câu đủ chủ ngữ."
    assert sua["phan_hoi"] == "vẫn khó hiểu, viết lại cho dễ hiểu"
    assert sua["mau_dat"] == "Bản hai dễ hiểu."


def test_boc_tin_giua_luot_va_bo_ban_ghi_khong_phai_nguoi_go():
    lines = [_user("Việc đầu"), _say("Đang làm."),
             _user("The user sent a new message while you were working:\nlàm thêm phần B\n\n"
                   "This is how Claude Code surfaces messages the user sends mid-turn."),
             _user("This session is being continued from a previous conversation."),
             _user("Another Claude session sent a message: xong"), _say("Xong B.")]
    turns = ep.split_turns(ep.parse_events(lines))
    assert [t["prompt"] for t in turns] == ["Việc đầu", "làm thêm phần B"]
    assert turns[1]["reply"] == "Xong B."


def test_cau_lenh_mo_bang_khoi_dan_van_la_luot_moi():
    lines = [_user("Việc đầu"), _say("Bản một."),
             _user('<pasted_content id="1">log lỗi</pasted_content> vẫn chưa đúng'), _say("Bản hai."),
             _user("<system-reminder>máy chèn</system-reminder>")]
    turns = ep.split_turns(ep.parse_events(lines))
    assert len(turns) == 2 and turns[1]["reply"] == "Bản hai."
    assert ep.is_correction(turns[1]["prompt"])


def test_chi_lenh_git_commit_moi_tinh_la_commit():
    git, ci = "git", "com" + "mit"
    commands = (f"{git} {ci} -m 'x'", f"{git} -C /repo {ci} -q -m x",
                f"{git} log --oneline | grep {ci}", f"{git} diff {ci}-msg.txt")
    found = [bool(ep._tool_events("Bash", {"command": c}, "")) for c in commands]
    assert found == [True, True, False, False]


def test_loi_che_sau_lenh_rong_van_ghep_voi_cau_tra_loi_bi_che():
    lines = [_user("Giải thích khái niệm A"), _say("Bản khó hiểu."),
             _user("<command-name>/model</command-name>"),
             _user("vẫn chưa hiểu, giải thích lại"), _say("Bản dễ hiểu.")]
    episode = ep.group_episodes(ep.split_turns(ep.parse_events(lines)), "s1")[0]
    sua = [c for c in episode["candidates"] if c["kind"] == "sua"]
    assert len(sua) == 1 and sua[0]["mau_truot"] == "Bản khó hiểu." and sua[0]["mau_dat"] == "Bản dễ hiểu."


def test_bo_ban_chep_lai_sau_khi_nen_ngu_canh():
    replay = {"type": "user", "sessionId": "s1", "hash": "h", "message": {"role": "user", "content": "Việc đầu"}}
    lines = [{**_user("Việc đầu"), "uuid": "u1"}, _say("Xong."), replay, _say("Xong.")]
    assert len(ep.split_turns(ep.parse_events(lines))) == 1


def test_phien_re_nhanh_khong_dem_lai_ban_ghi_cua_phien_me():
    seen: set = set()
    parent = [{**_user("Việc đầu"), "uuid": "u1"}, {**_say("Xong."), "uuid": "u2"}]
    fork = parent + [{**_user("Việc riêng của nhánh"), "uuid": "u3"}, {**_say("Xong nhánh."), "uuid": "u4"}]
    assert len(ep.split_turns(ep.parse_events(parent, seen))) == 1
    assert [t["prompt"] for t in ep.split_turns(ep.parse_events(fork, seen))] == ["Việc riêng của nhánh"]


def test_ban_ghi_chep_tu_phien_me_khong_tinh_cho_phien_con():
    lines = [{**_user("Việc của phiên mẹ"), "uuid": "u1", "sessionId": "me"},
             {**_user("Việc của phiên con"), "uuid": "u2", "sessionId": "con"}, _say("Xong.")]
    turns = ep.split_turns(ep.parse_events(lines, None, "con"))
    assert [t["prompt"] for t in turns] == ["Việc của phiên con"]


def test_loi_giao_viec_cho_phien_con_la_luot_dau():
    text = ("<system-reminder>\n## You are a session started from another session\n</system-reminder>\n\n"
            "Task (from the session that started this one):\nSửa máy gom cho đúng, vẫn chưa xong phần nối")
    turns = ep.split_turns(ep.parse_events([_user(text), _say("Đã sửa.")]))
    assert turns[0]["prompt"] == "Sửa máy gom cho đúng, vẫn chưa xong phần nối" and turns[0]["brief"]
    episode = ep.group_episodes(turns, "s1")[0]
    assert episode["n_corrections"] == 0 and episode["candidates"] == []


def test_loi_nguoi_dung_dung_sau_khoi_nhac_he_thong_van_la_cau_lenh():
    text = "<system-reminder>nhắc của hook</system-reminder>\n\nđếm số Episode qua nhiều phiên"
    assert [t["prompt"] for t in ep.split_turns(ep.parse_events([_user(text)]))] == ["đếm số Episode qua nhiều phiên"]


def test_tin_gui_giua_luot_luu_o_ban_ghi_dinh_kem():
    def queued(prompt, **extra):
        return {"type": "attachment", "uuid": prompt, "timestamp": "2026-12-15T01:00:09Z",
                "attachment": {"type": "queued_command", "prompt": prompt, "commandMode": "prompt",
                               "origin": {"kind": "human"}, **extra}}
    lines = [_user("Việc đầu"), _say("Đang làm."), queued("làm thêm phần B", humanTurn=True),
             queued("đã có bản ghi user riêng"), _say("Đang làm B."), _user("đã có bản ghi user riêng"),
             {**queued("<task-notification>việc nền xong</task-notification>"),
              "attachment": {"type": "queued_command", "prompt": "x", "origin": {"kind": "task-notification"}}},
             _say("Xong B.")]
    assert [t["prompt"] for t in ep.split_turns(ep.parse_events(lines))] == [
        "Việc đầu", "làm thêm phần B", "đã có bản ghi user riêng"]


def test_ung_vien_tu_hook_ghi_ten_hook():
    episode = ep.group_episodes(ep.split_turns(ep.parse_events(_session())), "s1")[0]
    assert episode["candidates"][0]["hook"] == "check_reply"


def test_ghi_lenh_mo_phien_moi_vao_luot():
    lines = [_user("Làm việc lớn"), _tool("mcp__ccd_session__start_session", title="Phần B", initiation="offer"),
             _say("Đã mở phiên.")]
    turns = ep.split_turns(ep.parse_events(lines))
    assert turns[0]["spawns"] == [{"title": "Phần B", "initiation": "offer"}]
    moved = ep.split_turns(ep.parse_events([_user("Làm C"), _tool("mcp__ccd_session__hand_off_to_session", title="C")]))
    assert moved[0]["spawns"] == [{"title": "C", "initiation": "handoff"}]


def test_chuyen_viec_sau_tin_giua_luot_thuoc_luot_truoc():
    queued = {"type": "attachment", "uuid": "q1", "timestamp": "2026-12-15T01:00:09Z",
              "attachment": {"type": "queued_command", "prompt": "việc khác gấp", "origin": {"kind": "human"}}}
    lines = [_user("Làm C"), queued, _tool("mcp__ccd_session__hand_off_to_session", title="C"), _say("Đã chuyển C.")]
    turns = ep.split_turns(ep.parse_events(lines))
    assert [t["prompt"] for t in turns] == ["Làm C", "việc khác gấp"]
    assert turns[0]["spawns"] == [{"title": "C", "initiation": "handoff"}] and turns[1]["spawns"] == []


def test_bo_qua_ban_ghi_agent_con_va_dong_hong():
    lines = [_user("Hỏi một câu"), {**_say("lời của agent con"), "isSidechain": True}, _say("Trả lời.")]
    turns = ep.split_turns(ep.parse_events(lines))
    assert turns[0]["reply"] == "Trả lời."
    assert ep.parse_events(["không phải json"]) == []


def test_doc_file_transcript(tmp_path):
    path = tmp_path / "abcdef12-0000.jsonl"
    path.write_text("\n".join(json.dumps(x, ensure_ascii=False) for x in _session()) + "\nrác\n",
                    encoding="utf-8")
    episodes = ep.episodes_from_file(path)
    assert [e["id"] for e in episodes] == ["abcdef12-1", "abcdef12-4", "abcdef12-5"]


def test_episode_ghi_skill_da_chay_theo_ba_duong_goi():
    """Skill chạy qua công cụ Skill, qua lệnh gạch chéo người dùng gõ, hoặc qua việc đọc thẳng
    SKILL.md. Lệnh sẵn có của Claude Code như /model không phải skill."""
    lines = [
        _user("<command-message>build-deck</command-message>\n<command-name>/build-deck</command-name>"),
        _plan("first_task"),
        _tool("Skill", skill="write-document"),
        _tool("Read", file_path="/v/QN OS/.claude/skills/explain-options/SKILL.md"),
        _tool("Read", file_path="/v/QN OS/GOALS.md"),
        _say("xong"),
        _user("<command-name>/model</command-name>"),
        _user("chưa đúng"),
        _tool("Skill", skill="write-document"),
        _say("sửa rồi"),
    ]
    turns = ep.split_turns(ep.parse_events(lines))
    assert turns[0]["skills"] == ["build-deck", "write-document", "explain-options"]
    assert turns[1]["skills"] == []
    episode = ep.group_episodes(turns, "s1")[0]
    assert episode["skills"] == ["build-deck", "explain-options", "write-document"]
    assert episode["n_corrections"] == 1


def test_skill_chay_qua_script_trong_ban_vat_hoa_cung_tinh_sua_nguon_harness_thi_khong():
    """Phiên dài nạp skill một lần rồi chỉ gọi script của nó qua Bash. Đọc hay sửa nguồn skill
    trong repo harness (không có `.claude/`) là việc xây harness, không phải dùng skill."""
    lines = [
        _user("viết tiếp tham luận"),
        _tool("Bash", command='python3 "/v/QN OS/.claude/skills/write-document/scripts/evidence.py" check'),
        _tool("Read", file_path="/v/QN OS/.claude/skills/write-document/references/strategy-content.md"),
        _tool("Read", file_path="/h/qnos-harness/skills/build-deck/SKILL.md"),
        _tool("Edit", file_path="/v/QN OS/.claude/skills/humanizer/SKILL.md"),
        _say("xong"),
    ]
    assert ep.split_turns(ep.parse_events(lines))[0]["skills"] == ["write-document"]
