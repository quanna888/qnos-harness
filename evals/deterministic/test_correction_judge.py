"""Ca kiểm máy chấm câu sửa bằng model rẻ. Model thay bằng hàm giả; dữ liệu tự dựng."""

import json

from llmops import correction_judge as J


def _turn(seq, prompt, reply, brief=False):
    return {"seq": seq, "prompt": prompt, "reply": reply, "brief": brief, "reply_blocked": "",
            "hook_reasons": [], "hooks": [], "at": f"2026-12-1{seq}T01:00:00Z"}


def _episode():
    seg = {"id": "s1-1", "turns": [_turn(1, "viết báo cáo", "bản nháp A"),
                                   _turn(2, "1", "đã chọn 1"),
                                   _turn(3, "không phải hướng đó, tìm điểm hỏng của cơ chế", "bản B"),
                                   _turn(4, "commit", "đã commit")],
           "candidates": [{"kind": "hook", "turn": 1}], "n_corrections": 0}
    return {"id": "s1-1", "segments": [seg], "candidates": [], "n_corrections": 0}


def test_cap_cham_bo_cau_chon_phuong_an_va_lay_cau_tra_loi_ngay_truoc():
    pairs = J.pairs(_episode())
    assert [(p["reply"], p["prompt"]) for p in pairs] == [
        ("đã chọn 1", "không phải hướng đó, tìm điểm hỏng của cơ chế"), ("bản B", "commit")]


def test_model_cham_roi_tinh_lai_so_cau_sua_va_ung_vien():
    calls = []

    def fake(prompt):
        calls.append(prompt)
        sua = "cơ chế" in prompt.split("CÂU KẾ TIẾP", 1)[1]
        return json.dumps({"la_cau_sua": sua, "ly_do": "x", "dang": "sai cach lam" if sua else "khac"})

    eps, stats = J.judge_all([_episode()], call_fn=fake, cache={}, cap=10)
    assert len(calls) == 2 and stats == {"moi": 2, "cache": 0, "loi": 0, "chua_cham": 0}
    ep = eps[0]
    assert ep["n_corrections"] == 1 and ep["segments"][0]["n_corrections"] == 1
    sua = [c for c in ep["candidates"] if c["kind"] == "sua"]
    assert len(sua) == 1 and sua[0]["mau_truot"] == "đã chọn 1" and sua[0]["dang"] == "sai cach lam"
    assert sua[0]["segment"] == "s1-1"
    assert ep["segments"][0]["turns"][2]["correction"]["la_cau_sua"] is True
    assert _episode()["n_corrections"] == 0          # dữ liệu vào không bị sửa tại chỗ


def test_cache_khong_goi_lai_va_vuot_tran_thi_lui_ve_tu_khoa():
    cache = {}
    J.judge_all([_episode()], call_fn=lambda p: '{"la_cau_sua": false, "ly_do": "x", "dang": "khac"}',
                cache=cache, cap=1)
    assert len(cache) == 1
    eps, stats = J.judge_all([_episode()], call_fn=lambda p: None, cache=cache, cap=0)
    assert stats == {"moi": 0, "cache": 1, "loi": 0, "chua_cham": 1}


def test_doc_ket_qua_model_sai_khuon_thi_bo():
    assert J.parse("không phải json") is None
    assert J.parse('```json\n{"la_cau_sua": true, "ly_do": "a", "dang": "kho hieu"}\n```')["la_cau_sua"] is True


def test_mau_soat_uu_tien_cap_model_va_tu_khoa_cham_khac_nhau():
    eps = [_episode()]
    cache = {}
    J.judge_all(eps, call_fn=lambda p: '{"la_cau_sua": true, "ly_do": "a|b", "dang": "sai cach lam"}',
                cache=cache, cap=10)
    rows = J.sample(eps, cache, n=1)
    assert len(rows) == 1 and rows[0]["tu_khoa"] is False and rows[0]["model"] is True
    lines = J.sample_table(rows)
    assert lines[0].startswith("| STT |") and "a/b" in lines[2] and lines[2].count("|") == lines[0].count("|")
