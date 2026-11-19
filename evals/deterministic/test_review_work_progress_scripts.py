"""Bộ đề máy cho phần tất định của skill review-work-progress (rà soát công việc bốn bước).

Hàm thuần nạp thẳng từ file script, chạy trên dict dòng việc dựng tay; không đọc GSheet, pipeline hay vault thật.
"""
from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
SCRIPTS = REPO / "skills" / "review-work-progress" / "scripts"
CFG = {"gsheet": {"spreadsheet_id": "SID", "gids": {"nvtt": 111, "dept": 222}},
       "summary": {"max_words": 120, "required_sections": ["Kết luận", "Cần Giám đốc quyết"],
                   "aggregate_marker": "theo kết quả bước"}}


def _load(name: str):
    spec = importlib.util.spec_from_file_location(f"rwp_{name}", SCRIPTS / f"{name}.py")
    mod = importlib.util.module_from_spec(spec)
    sys.modules[f"rwp_{name}"] = mod
    spec.loader.exec_module(mod)
    return mod


tr = _load("task_rows")
plan = _load("check_plan_data")
prog = _load("check_progress")
concl = _load("conclude_progress")
block = _load("check_blockers")
cblock = _load("conclude_blockers")
summ = _load("check_summary")


def row(ref, month, viec="Việc A", unit="P.A", **kw):
    base = {"ref": ref, "link": tr.row_link(CFG, ref), "don_vi": unit, "ten_sp": "SP", "viec": viec,
            "trang_thai": "On Track", "phase": "Test", "tien_do": 50.0, "month": month, "key": f"{ref.split(':')[0]}|{viec}",
            "done": False, "on_track": True, "risk": False, "deadline": None, "phase_key": "test", "plan": "",
            "result": "", "kho_khan": "", "giai_phap": "", "de_xuat": ""}
    base.update(kw)
    return base


# ---------------------------------------------------------------- task_rows

def test_row_link_mo_dung_tab_va_dong():
    assert tr.row_link(CFG, "dept:347") == "https://docs.google.com/spreadsheets/d/SID/edit#gid=222&range=A347"


# ---------------------------------------------------------------- bước 1

def test_dong_bien_mat_chi_dem_dong_chua_done():
    rows = {"dept": [row("dept:10", "2026-09", "Việc A"), row("dept:11", "2026-09", "Việc B", done=True),
                     row("dept:12", "2026-09", "Việc C"), row("dept:20", "2026-10", "Việc C")]}
    out = plan.missing_rows(rows, "2026-10", "2026-09")
    assert [x["ref"] for x in out["P.A"]] == ["dept:10"]


# ---------------------------------------------------------------- bước 2

def _progress_case():
    return {"dept": [
        row("dept:1", "2026-09", "Việc A", plan="Xong SIT"), row("dept:2", "2026-10", "Việc A", result="Xong SIT"),
        row("dept:3", "2026-09", "Việc B", plan="Xong dev"), row("dept:4", "2026-10", "Việc B", result="Đang dev"),
        row("dept:5", "2026-09", "Việc C"), row("dept:6", "2026-10", "Việc C", deadline="2026-10-30"),
        row("dept:7", "2026-09", "Việc D", plan="Chạy test"),
        row("dept:8", "2026-10", "Việc D", result="Chưa thực hiện", done=True, on_track=False, trang_thai="Done"),
    ]}


def test_progress_checks_bat_qua_han_dung_yen_va_cap_cham():
    raw = prog.progress_checks(_progress_case(), "2026-10", "2026-09", "2026-11-06")
    assert [x["ref"] for x in raw["overdue"]] == ["dept:6"]
    assert {x["ref"] for x in raw["stalled"]} == {"dept:2", "dept:4", "dept:6"}
    assert {x["ref"] for x in raw["pairs"]} == {"dept:2", "dept:4", "dept:8"}


def test_conclude_bo_dung_yen_khi_dat_va_gan_xanh_gia():
    raw = prog.progress_checks(_progress_case(), "2026-10", "2026-09", "2026-11-06")
    grades = {"dept:2": {"label": "dat"}, "dept:4": {"label": "khong_dat"}, "dept:8": {"label": "khong_dat"}}
    assert concl.validate_grades(raw, grades) == []
    out = concl.conclude(raw, grades)
    assert out["stalled_dropped"] == ["dept:2"]
    assert {x["ref"] for x in out["false_green"]} == {"dept:4", "dept:6"}
    assert [x["ref"] for x in out["done_conflict"]] == ["dept:8"]


def test_conclude_dung_khi_thieu_nhan():
    raw = prog.progress_checks(_progress_case(), "2026-10", "2026-09", "2026-11-06")
    errs = concl.validate_grades(raw, {"dept:2": {"label": "dat"}, "dept:4": {"label": "tot"}})
    assert any("dept:8" in e for e in errs) and any("tot" in e for e in errs)


def test_o_phan_tram_trong_hai_ky_khong_tinh_dung_yen():
    rows = {"dept": [row("dept:1", "2026-09", "Việc A", tien_do=None), row("dept:2", "2026-10", "Việc A", tien_do=None)]}
    assert prog.progress_checks(rows, "2026-10", "2026-09", "2026-11-06")["stalled"] == []


# ---------------------------------------------------------------- bước 3

def test_blocker_bo_thang_sau_ky_ra_soat():
    rows = {"dept": [row("dept:1", "2026-10", "Việc A", kho_khan="Chờ proxy"),
                     row("dept:2", "2026-11", "Việc A", kho_khan="Chờ proxy")]}
    out = block.blocker_checks(rows, "2026-10", "2026-09", set(), "chờ", _split, lambda u, s: f"{u}|{s}")
    assert out["issues"][0]["months"] == 1 and out["issues"][0]["first_month"] == "2026-10"


def _split(text):
    return [s.strip() for s in str(text or "").split(";") if s.strip()]


def test_blocker_keo_dai_do_theo_dong_khi_cau_doi_chu():
    rows = {"dept": [
        row("dept:1", "2026-09", "Việc A", kho_khan="Từ 16/09: chờ proxy"),
        row("dept:2", "2026-10", "Việc A", kho_khan="Từ 16/10: chờ proxy", de_xuat="Không"),
        row("dept:3", "2026-10", "Việc B", unit="P.B", result="Pending theo yêu cầu kinh doanh"),
        row("dept:4", "2026-10", "Việc C", unit="P.B", de_xuat="Mở registry", giai_phap="Đổi mirror", kho_khan="Thiếu tài khoản"),
    ]}
    out = block.blocker_checks(rows, "2026-10", "2026-09", set(), "pending|chờ", _split, lambda u, s: f"{u}|{s}")
    assert [x["ref"] for x in out["persistent_rows"]] == ["dept:2"]
    assert all(i["months"] == 1 for i in out["issues"])  # đo theo câu thì không thấy kéo dài
    assert [x["ref"] for x in out["hidden"]] == ["dept:3"]
    assert [x["ref"] for x in out["need_bgd"]] == ["dept:4"]
    no_way = {i["issue"]: i["no_way_out"] for i in out["issues"]}
    assert no_way == {"Từ 16/10: chờ proxy": True, "Thiếu tài khoản": False}


def test_phong_im_lang_va_phong_khai_thieu():
    raw = {"units": ["P.A", "P.B", "P.C"], "units_declared": ["P.A"],
           "hidden": [{"ref": "dept:3", "don_vi": "P.B"}], "issues": [], "persistent_rows": [], "need_bgd": []}
    smap = {"items": [{"unit": "P.A", "issue": "IDOR", "on_sheet": False}, {"unit": "P.A", "issue": "Proxy", "on_sheet": True}]}
    assert cblock.validate_signal_map(raw, smap) == []
    out = cblock.conclude(raw, smap)
    assert [u["don_vi"] for u in out["silent_units"]] == ["P.B"]
    assert [u["don_vi"] for u in out["partial_units"]] == ["P.A"]
    assert cblock.validate_signal_map(raw, {"items": [{"unit": "P.X", "issue": "x", "on_sheet": True}]})


# ---------------------------------------------------------------- bước 4

GOOD = """**Kết luận:** phòng A báo đẹp hơn thực tế.

**Cần Giám đốc quyết**
- Chốt phương án VEGA ([VTAds](https://docs.google.com/spreadsheets/d/SID/edit#gid=222&range=A347)).
- 16 dòng chưa Done biến mất, theo kết quả bước 1.
"""


def test_check_summary_dat():
    res = summ.check(GOOD, {"dept:347"}, CFG)
    assert res["pass"], res["errors"]


def test_check_summary_bat_loi():
    bad = GOOD.replace("**Kết luận:**", "Tóm lại:") + "- Việc lạ dept:12\n- [X](https://docs.google.com/spreadsheets/d/SID/edit#gid=222&range=A999)\n"
    errs = summ.check(bad, {"dept:347"}, CFG)["errors"]
    assert any("Kết luận" in e for e in errs)
    assert any("không trỏ nguồn" in e for e in errs)
    assert any("dept:999" in e for e in errs)
    assert any("mã dòng tự chế" in e for e in errs)
    long = GOOD + "- " + "chữ " * 200 + "theo kết quả bước 2\n"
    assert any("trần" in e for e in summ.check(long, {"dept:347"}, CFG)["errors"])


def test_known_refs_lay_ca_ref_va_rows():
    refs = summ.known_refs({"a": [{"ref": "dept:1"}], "b": {"rows": ["nvtt:2"]}})
    assert refs == {"dept:1", "nvtt:2"}


def test_ma_gsheet_lay_tu_bindings_khi_config_khong_ghi(tmp_path):
    """Repo công khai: config không ghi mã GSheet, skill tra mã qua ontology_binding của pipeline trong vault."""
    (tmp_path / "ontology_binding.py").write_text(
        "def resolve_sources(root):\n    return {'C': {'sid': 'SID-TU-BINDINGS'}}\n", encoding="utf-8")
    cfg = {"pipeline_scripts": str(tmp_path), "gsheet": {"source": "C", "gids": {"nvtt": 1, "dept": 2}}}
    assert tr.spreadsheet_id(cfg) == "SID-TU-BINDINGS"
    assert "SID-TU-BINDINGS" in tr.row_link(cfg, "dept:9")
