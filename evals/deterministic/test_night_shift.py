"""Ca đêm ba nhịp: dấu đã chạy, nhịp tuần, cờ đỏ, và một bước hỏng không làm sập cả ca."""
from datetime import datetime

from llmops import night_shift as ns

NOW = datetime(2026, 12, 23, 2, 17)


def test_hom_nay_da_chay_thi_thoi_dau_hong_thi_chay():
    assert ns.should_run(NOW, None) and ns.should_run(NOW, "hỏng")
    assert ns.should_run(NOW, {"date": "2026-12-22"})
    assert not ns.should_run(NOW, {"date": "2026-12-23"})


def test_nhip_tuan_chay_khi_trang_phieu_cua_tuan_nay_chua_dung():
    assert ns.weekly_due(NOW, None)
    assert ns.weekly_due(NOW, {"sheet": "2026-W51", "items": []})
    assert not ns.weekly_due(NOW, {"sheet": "2026-W52", "items": []})


def test_co_do_bao_mat_chi_tinh_luot_trong_24_gio():
    bad = [{"kind": "bảo mật", "detail": "Read chạm vùng cấm"}, {"kind": "tra trước khi viết", "detail": "x"}]
    turns = [{"job": "a-1", "seq": 2, "at": "2026-12-22T20:00:00Z", "violations": bad},
             {"job": "a-0", "seq": 1, "at": "2026-12-20T20:00:00Z", "violations": bad}]
    flags = ns.security_flags(turns, NOW)
    assert len(flags) == 1 and "a-1#2" in flags[0] and "vùng cấm" in flags[0]


def test_buoc_hong_thanh_co_do():
    steps = {"gom hồ sơ việc": "lỗi: OSError: x", "gắn tín hiệu": "12 việc", "gieo sổ dấu chuẩn": "exit 1 — hỏng",
             "chưng sổ bài học": "exit 0 — xong"}
    assert [f.split(":")[0] for f in ns.step_flags(steps)] == ["ca đêm hỏng ở bước gom hồ sơ việc",
                                                               "ca đêm hỏng ở bước gieo sổ dấu chuẩn"]


def test_mot_buoc_nem_loi_khong_lam_sap_ca():
    steps = {}
    assert ns._step(steps, "bước hỏng", lambda: 1 / 0) is None
    assert ns._step(steps, "bước tốt", lambda: "3 việc") == "3 việc"
    assert steps["bước hỏng"].startswith("lỗi: ZeroDivisionError") and steps["bước tốt"] == "3 việc"


def test_ca_dem_khong_con_viet_bao_cao_sang_va_khong_goi_may_da_go():
    source = open(ns.__file__, encoding="utf-8").read()
    for gone in ("write_report", "report_path", "turn_traces", "distill_transcript", "llmops.chain", "dashboard"):
        assert gone not in source, gone


def test_tat_qnos_night_llm_thi_khong_goi_model(monkeypatch, tmp_path):
    calls = {}
    monkeypatch.setattr(ns, "_build_glossary", lambda: "0 từ")
    monkeypatch.setattr(ns, "_chay_module", lambda args: "exit 0 — giả")
    from llmops import diagnosis, error_groups, fixes, jobs, signals, weekly_sheet
    monkeypatch.setattr(jobs, "build", lambda judge=False: calls.update(judge=judge) or ([], {"viec": 0, "phien": 0, "buoc_chua_phan": 0}))
    monkeypatch.setattr(jobs, "load", lambda *a: [])
    monkeypatch.setattr(jobs, "load_releases", lambda: [])
    monkeypatch.setattr(signals, "run", lambda: [])
    monkeypatch.setattr(error_groups, "run", lambda llm: calls.update(groups_llm=llm) or {"ca_moi": 0, "vao_nhom": 0, "chua_xep": 0})
    monkeypatch.setattr(fixes, "run", lambda now: [])
    monkeypatch.setattr(diagnosis, "run", lambda *a, **k: calls.update(diagnosis=True) or {})
    monkeypatch.setattr(weekly_sheet, "build", lambda now: {"items": []})
    monkeypatch.setattr(weekly_sheet, "ITEM_FILE", tmp_path / "khong-co.json")
    steps, red_flags, line = ns.run_night(NOW, llm=False, weekly=True)
    assert calls == {"judge": False, "groups_llm": False} and "dựng trang phiếu tuần" in steps
    assert red_flags == [] and line == ""


def test_buoc_goi_module_qua_gio_thanh_co_do_khong_lam_chet_ca(monkeypatch):
    import subprocess
    def boom(args):
        raise subprocess.TimeoutExpired(args, 1800)
    steps = {}
    assert ns._step(steps, "gieo sổ dấu chuẩn", lambda: boom(["x"])) is None
    assert ns.step_flags(steps)[0].startswith("ca đêm hỏng ở bước gieo sổ dấu chuẩn")
    source = open(ns.__file__, encoding="utf-8").read()
    assert 'steps["gieo sổ dấu chuẩn"] = _chay_module' not in source
