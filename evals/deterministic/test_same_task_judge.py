"""Ca kiểm máy phán cùng việc giữa hai Episode nối nhau bằng dấu tiếp nối. Model thay bằng hàm giả."""

import json

from llmops import same_task_judge as J


def _ep(eid, prompt, reply, skills=(), follows="", files=()):
    turn = {"seq": 1, "prompt": prompt, "reply": reply, "files": list(files), "at": "2026-12-16T01:00:00Z"}
    return {"id": eid, "skills": list(skills), "started": "2026-12-16T01:00:00Z",
            "segments": [{"id": eid, "follows": follows, "started": "2026-12-16T01:00:00Z", "turns": [turn]}]}


def _chain():
    return [_ep("a-1", "viết tham luận hội nghị", "đã dựng mạch kể tham luận", ["write-document"],
                files=["/x/(C) Tham luận.md"]),
            _ep("a-2", "sửa câu chốt tham luận", "đã sửa câu chốt", follows="a-1"),
            _ep("a-3", "làm tiếp điền số bộ công cụ QT 9.5.2", "đã điền số", follows="a-2")]


def test_moi_buoc_cua_chuoi_la_mot_cap_va_mang_ngu_canh_hai_doan():
    links = J.links(_chain())
    assert [(l["next"], l["prev"]) for l in links] == [("a-2", "a-1"), ("a-3", "a-2")]
    text = J.prompt_of(links[1])
    assert "điền số bộ công cụ" in text and "sửa câu chốt" in text and "đã sửa câu chốt" in text


def test_viec_co_skill_san_pham_khong_can_phan():
    eps = _chain()
    eps[1]["skills"] = ["build-deck"]
    assert [l["next"] for l in J.links(eps)] == ["a-3"]


def test_phan_roi_nho_khong_goi_lai():
    calls = []

    def fake(prompt):
        calls.append(prompt)
        cung = "QT 9.5.2" not in prompt.split("ĐOẠN SAU", 1)[1]
        return json.dumps({"cung_viec": cung, "ly_do": "x"})

    cache = {}
    verdicts, stats = J.judge_links(_chain(), call_fn=fake, cache=cache, cap=10)
    assert verdicts == {"a-2": True, "a-3": False}
    assert stats == {"moi": 2, "cache": 0, "loi": 0, "chua_phan": 0}
    verdicts, stats = J.judge_links(_chain(), call_fn=fake, cache=cache, cap=10)
    assert len(calls) == 2 and stats["cache"] == 2 and verdicts == {"a-2": True, "a-3": False}


def test_tran_so_lan_goi_va_tra_sai_khuon():
    verdicts, stats = J.judge_links(_chain(), call_fn=lambda p: "không phải json", cache={}, cap=1)
    assert verdicts == {} and stats == {"moi": 0, "cache": 0, "loi": 1, "chua_phan": 2}


def test_chuoi_khong_dan_toi_skill_san_pham_khong_can_phan():
    eps = _chain()
    eps[0]["skills"] = ["explain-options"]
    assert J.links(eps) == []
