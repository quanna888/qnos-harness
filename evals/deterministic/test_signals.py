"""Bốn kết luận của việc: tín hiệu người và code xác nhận, tín hiệu AI chỉ gây nghi."""
from llmops import jobs, signals


def _job(turns, status=jobs.CLOSED, sessions=("abcdef1234",)):
    return {"id": "abcdef12-1", "title": "Viết báo cáo", "sessions": list(sessions), "status": status,
            "started": "2026-12-20T08:00:00Z", "ended": "2026-12-20T09:00:00Z",
            "requests": [{"at": "2026-12-20T08:00:00Z", "prompt": "Viết báo cáo", "turns": turns}]}


def _turn(seq=1, **kw):
    return {"seq": seq, "at": f"2026-12-20T08:0{seq}:00Z", "prompt": "Viết báo cáo tháng", "reply": "Đây là báo cáo",
            "files": [], "violations": [], "mark": False, **kw}


AI_STEP = {"step_key": "k1", "step": {"same_job": True, "correction": True, "error": "Claude báo số chưa kiểm"}}


def _verdict(job, reviews=(), lessons=(), flags=()):
    return signals.annotate([job], list(lessons), list(reviews), list(flags))[0]


def test_viec_da_chot_khong_tin_hieu_hong_la_dat():
    assert _verdict(_job([_turn()]))["verdict"] == signals.PASS
    assert _verdict(_job([_turn()], status=jobs.OPEN))["verdict"] == signals.UNKNOWN


def test_dau_sua_cua_giam_doc_la_hong_da_xac_nhan():
    out = _verdict(_job([_turn(), _turn(2, mark=True, prompt="Sai số rồi #sua")]))
    assert out["verdict"] == signals.FAIL and out["signals"][0]["grader"] == signals.HUMAN


def test_cau_sua_do_model_nhan_chi_la_nghi_hong():
    out = _verdict(_job([_turn(), _turn(2, **AI_STEP)]))
    assert out["verdict"] == signals.SUSPECT and out["signals"][0]["text"] == "Claude báo số chưa kiểm"


def test_giam_doc_bam_dung_thi_xac_nhan_bam_nham_thi_bo():
    job = _job([_turn(), _turn(2, **AI_STEP)])
    right = [{"sheet": "2026-W52", "item": "s:k1", "verdict": "dung", "at": "1"}]
    wrong = [{"sheet": "2026-W52", "item": "s:k1", "verdict": "nham", "at": "1"}]
    assert _verdict(job, right)["verdict"] == signals.FAIL
    assert _verdict(job, wrong)["verdict"] == signals.PASS


def test_phep_kiem_file_con_vi_pham_o_lan_ghi_cuoi_la_hong():
    bad = {"kind": "tra trước khi viết", "detail": "thiếu tra", "path": "/v/a.md"}
    still = _job([_turn(files=["/v/a.md"], violations=[bad])])
    fixed = _job([_turn(files=["/v/a.md"], violations=[bad]), _turn(2, files=["/v/a.md"])])
    not_loaded = _job([_turn(files=["/v/a.md"], violations=[{"kind": "luật chưa nạp", "path": "/v/a.md"}])])
    assert _verdict(still)["verdict"] == signals.FAIL and _verdict(still)["signals"][0]["grader"] == signals.CODE
    assert _verdict(fixed)["verdict"] == signals.PASS
    assert _verdict(not_loaded)["verdict"] == signals.PASS


def test_muc_so_bai_hoc_noi_vao_viec_qua_ma_phien():
    text = ("## 2026-12-20 — Báo số chưa kiểm\n\n- **Pattern:** Claude báo số\n- **Mã phiên:** abcdef12\n"
            "- **Nhóm lỗi:** bao-so-chua-kiem\n\n## 2026-12-21 — Mục không có mã phiên\n\n- **Pattern:** x\n")
    lessons = signals.parse_lessons(text)
    assert [l["session"] for l in lessons] == ["abcdef12", ""] and lessons[0]["group"] == "bao-so-chua-kiem"
    out = _verdict(_job([_turn()]), lessons=lessons)
    assert out["verdict"] == signals.FAIL and len(out["signals"]) == 1


def test_doan_kho_hieu_do_hook_neu_la_tin_hieu_ai():
    flag = {"session": "abcdef12", "at": "2026-12-20T08:30:00+00:00", "quote": "đoạn này"}
    out = _verdict(_job([_turn()]), flags=[flag])
    assert out["verdict"] == signals.SUSPECT and out["signals"][0]["item"] == "r:abcdef12:2026-12-20T08:30:00+00:00"


def test_ai_duoc_tin_khi_dung_tu_80_phan_tram_o_hai_phieu_lien_nhau():
    def sheet(name, right, wrong):
        return [{"sheet": name, "item": f"s:{name}{i}", "verdict": "dung" if i < right else "nham", "at": name}
                for i in range(right + wrong)]
    assert not signals.ai_trusted(sheet("W51", 9, 1))
    assert not signals.ai_trusted(sheet("W51", 9, 1) + sheet("W52", 5, 5))
    trusted = sheet("W51", 9, 1) + sheet("W52", 8, 2)
    assert signals.ai_trusted(trusted)
    assert _verdict(_job([_turn(), _turn(2, **AI_STEP)]), trusted)["verdict"] == signals.FAIL


def test_phieu_soat_chi_gom_tin_hieu_ai_chua_soat():
    job = _verdict(_job([_turn(), _turn(2, prompt="Chỗ này sai", **AI_STEP)]))
    queue = signals.review_queue([job], [])
    assert len(queue) == 1 and queue[0]["item"] == "s:k1" and queue[0]["reply"] == "Đây là báo cáo"
    done = [{"sheet": "W52", "item": "s:k1", "verdict": "nham", "at": "1"}]
    assert signals.review_queue([job], done) == []


def test_doan_kho_hieu_cua_cau_tra_loi_cuoi_van_gan_vao_viec():
    # Hook ghi cờ SAU khi Claude trả lời, tức sau giờ lượt cuối bắt đầu; việc một lượt vẫn phải nhận cờ.
    job = {**_job([_turn()]), "ended": "2026-12-20T08:01:00Z"}
    flag = {"session": "abcdef12", "at": "2026-12-20T08:03:00Z", "quote": "đoạn khó hiểu"}
    assert [s["kind"] for s in _verdict(job, flags=[flag])["signals"]] == ["đoạn khó hiểu do hook nêu"]
    nxt = {**_job([_turn()]), "id": "abcdef12-2", "started": "2026-12-20T08:02:00Z"}
    first, second = signals.annotate([job, nxt], [], [], [flag])
    assert first["signals"] == [] and len(second["signals"]) == 1


def test_mot_muc_so_bai_hoc_chi_lam_hong_mot_viec_cua_phien():
    days = ("2026-12-18", "2026-12-20", "2026-12-22")
    many = [{**_job([_turn()]), "id": f"abcdef12-{i}", "started": f"{d}T08:00:00Z"} for i, d in enumerate(days)]
    lesson = {"date": "2026-12-21", "title": "Báo số chưa kiểm", "session": "abcdef12", "group": "", "pattern": ""}
    out = signals.annotate(many, [lesson], [], [])
    assert [j["verdict"] == signals.FAIL for j in out] == [False, True, False]


def test_ai_da_duoc_tin_thi_tin_hieu_cua_no_thanh_ca():
    from llmops import error_groups as eg
    sig = [{"kind": "câu sửa do model nhận", "grader": signals.AI, "at": "", "item": "s:k1", "text": "báo số chưa kiểm"}]
    job = {"id": "a-1", "verdict": signals.FAIL, "signals": sig, "type": None}
    assert eg.cases_from([job]) == [] and len(eg.cases_from([{**job, "ai_trusted": True}])) == 1
