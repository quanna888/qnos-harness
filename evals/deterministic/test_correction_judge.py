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
    assert len(calls) == 2 and stats == {"moi": 2, "cache": 0, "loi": 0, "chua_cham": 0, "dau_sua": 0, "model_bat": 0}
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
    assert stats == {"moi": 0, "cache": 1, "loi": 0, "chua_cham": 1, "dau_sua": 0, "model_bat": 0}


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
    text = "\n".join(J.sample_table(rows))
    assert text.startswith("### Cặp 1") and "a/b" in text


def _ep_lam_lai():
    t1 = {**_turn(1, "viết báo cáo tháng", "bản nháp A"), "files": ["/v/bao-cao.md"], "skills": ["write-document"]}
    t2 = {**_turn(2, "đoạn mở chưa đúng ý", "đã sửa đoạn mở"), "files": ["/v/bao-cao.md"], "skills": []}
    t3 = {**_turn(3, "tên file là gì?", "bao-cao.md"), "files": [], "skills": []}
    seg = {"id": "s2-1", "turns": [t1, t2, t3], "candidates": [], "n_corrections": 0}
    return {"id": "s2-1", "segments": [seg], "candidates": [], "n_corrections": 0}


def test_cap_mang_viec_goc_viec_vua_lam_va_viec_lam_sau():
    p1, p2 = J.pairs(_ep_lam_lai())
    assert p1["viec_goc"] == "viết báo cáo tháng"
    assert p1["truoc"] == {"skills": ["write-document"], "files": ["bao-cao.md"]}
    assert p1["sau"] == {"files": ["bao-cao.md"], "lam_lai": ["bao-cao.md"]}
    assert p2["sau"] == {"files": [], "lam_lai": []}
    assert J.describe_after(p1["sau"]) == "ghi lại file đã ghi trước đó: bao-cao.md"


def test_model_chi_doc_cau_tra_loi_va_cau_ke_tiep_khoa_giu_nhu_ban_dau():
    # Giám đốc soát hai mẫu 30 cặp: lời dặn thêm ngữ cảnh chấm thừa nhiều hơn, nên model giữ
    # lời dặn ban đầu; khóa giữ công thức ban đầu để bộ nhớ chấm cũ vẫn dùng được.
    p1, _ = J.pairs(_ep_lam_lai())
    text = J.prompt_of(p1)
    assert "viết báo cáo tháng" not in text and "đoạn mở chưa đúng ý" in text
    assert p1["key"] == J.key("bản nháp A", "đoạn mở chưa đúng ý")


def test_mau_soat_moi_cap_mot_muc_du_ngu_canh():
    eps = [_ep_lam_lai()]
    cache = {}
    J.judge_all(eps, call_fn=lambda p: '{"la_cau_sua": true, "ly_do": "a|b", "dang": "sai noi dung"}',
                cache=cache, cap=10)
    text = "\n".join(J.sample_table(J.sample(eps, cache, n=2)))
    assert text.count("### Cặp ") == 2
    for nhan in ("Việc gốc", "Lượt trước Claude đã làm", "Lượt sau Claude làm", "Giám đốc chấm"):
        assert nhan in text
    assert "a/b" in text and "bao-cao.md" in text


def test_mau_moi_bo_cap_da_soat_o_mau_truoc():
    eps = [_ep_lam_lai()]
    cache = {}
    J.judge_all(eps, call_fn=lambda p: '{"la_cau_sua": false, "ly_do": "x", "dang": "khac"}', cache=cache, cap=10)
    rows = J.sample(eps, cache, n=5, exclude_prompts={"đoạn mở chưa đúng ý"})
    assert [r["prompt"] for r in rows] == ["tên file là gì?"]


def _ep_dau_sua():
    seg = {"id": "s3-1", "turns": [_turn(1, "dựng phương pháp phân bổ chi phí", "Anh duyệt bản nháp chưa?"),
                                   _turn(2, "chưa sửa gì cả, làm xong việc thiết kế đã #sua", "đã làm tiếp"),
                                   _turn(3, "commit", "đã commit")],
           "candidates": [], "n_corrections": 0}
    return {"id": "s3-1", "segments": [seg], "candidates": [], "n_corrections": 0}


def test_dau_sua_la_nhan_giam_doc_de_len_ket_qua_model():
    calls = []

    def fake(prompt):
        calls.append(prompt)
        return '{"la_cau_sua": false, "ly_do": "x", "dang": "khac"}'

    eps, stats = J.judge_all([_ep_dau_sua()], call_fn=fake, cache={}, cap=10)
    assert all("#sua" not in c for c in calls)            # model chấm câu đã gỡ dấu, để đo được nó
    turn = eps[0]["segments"][0]["turns"][1]
    assert turn["correction"]["la_cau_sua"] is True and turn["correction"]["nguon"] == "giam-doc"
    assert turn["correction"]["model"] is False
    assert eps[0]["n_corrections"] == 1
    assert stats["dau_sua"] == 1 and stats["model_bat"] == 0


def test_bo_do_tu_khoa_nhan_dau_sua():
    from llmops.episodes import is_correction
    assert is_correction("làm xong việc thiết kế đã #sua") and is_correction("#sửa bỏ đoạn này")
    assert not is_correction("đặt tên nhánh #suaxe") and not is_correction("làm xong việc thiết kế đã")
    assert not is_correction("Dựng dấu #sua")             # nói về cái dấu, không phải gắn dấu
