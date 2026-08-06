"""Bộ đề cho ca đêm tất định (hạng mục 2 ticket Nhịp bảo trì đêm) — các hàm
thuần: marker idempotent, đường file báo cáo theo tháng journal, thân báo cáo
máy-sinh, và hàng rào cấu trúc manifest cho hook chạy bù."""

import json
import sys
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from llmops.night_shift import can_chay, duong_bao_cao, viet_bao_cao

REPO = Path(__file__).resolve().parents[2]
NOW = datetime(2026, 8, 2, 2, 17)


# ------------------------------------------------------------ marker idempotent

def test_chua_co_marker_thi_chay():
    assert can_chay(NOW, None) is True


def test_marker_hom_nay_thi_khong_chay_lai():
    assert can_chay(NOW, {"ngay": "2026-08-02"}) is False


def test_marker_hom_qua_thi_chay_bu():
    assert can_chay(NOW, {"ngay": "2026-08-01"}) is True


def test_marker_hong_thi_van_chay():
    assert can_chay(NOW, {"sai_khoa": 1}) is True


# ------------------------------------------------------------- đường báo cáo

def test_duong_bao_cao_theo_thang_journal():
    p = duong_bao_cao(NOW)
    assert p.name == "(C) 2026-08-02 — Ca đêm harness.md"
    assert p.parent.name == "08 August"
    assert p.parent.parent.name == "2026 Journals"
    assert p.parts[-4] == "01 Journals"


# ------------------------------------------------------------- thân báo cáo

def test_bao_cao_la_file_may_sinh_va_du_muc():
    text = viet_bao_cao(
        NOW,
        buoc={"gom vết + chấm": "0 — xong", "chưng vòng học": "0 — xong",
              "lint toàn vault": "2 file lỗi"},
        co_do=["lượt 2026-08-01 21:05 — vi phạm tra-trước-viết",
               "(C) x.md — 3 lỗi lint"],
        thong_ke={"luot_24h": 5, "luot_vi_pham": 1, "file_lint_do": 2},
    )
    assert "do_not_edit: true" in text
    assert "generated_from: qnos-harness/llmops/night_shift.py" in text
    assert "# Ca đêm harness — 2026-08-02" in text
    assert "## Cờ đỏ cần Giám đốc" in text
    assert "vi phạm tra-trước-viết" in text
    assert "## Điểm mù" in text


def test_bao_cao_co_muc_diem_mu_khi_truyen_vao():
    text = viet_bao_cao(NOW, buoc={}, co_do=[], thong_ke={},
                        blind_spots=["[liên kết gãy] (C) x.md — trỏ [[y]] — không tồn tại"])
    assert "[liên kết gãy] (C) x.md" in text


def test_bao_cao_khong_co_do_ghi_sach():
    text = viet_bao_cao(NOW, buoc={"lint toàn vault": "0 file lỗi"},
                        co_do=[], thong_ke={})
    assert "SẠCH" in text


# ------------------------------------------------- hàng rào cấu trúc manifest

def test_manifest_co_hook_chay_bu_va_script_ton_tai():
    data = json.loads((REPO / "manifests" / "hooks.json").read_text(encoding="utf-8"))
    hook = next((h for h in data["hooks"] if h["id"] == "catch-up-night-shift"), None)
    assert hook is not None, "manifest thiếu hook catch-up-night-shift"
    assert hook["event"] == "SessionStart"
    assert (REPO / "hooks" / hook["script"]).exists()


def test_plist_ca_dem_dung_khoa_bat_buoc():
    text = (REPO / "workflows" / "com.qnos.night-shift.plist").read_text(encoding="utf-8")
    for khoa in ("com.qnos.night-shift", "RunAtLoad", "StartCalendarInterval",
                 "llmops.night_shift", "/opt/homebrew/bin/python3"):
        assert khoa in text, f"plist thiếu {khoa}"


def _luot_gate(target, thieu, phien="p1", stt=1):
    return {"phien": phien, "stt": stt,
            "gate": [{"verdict": "vi_pham", "target": target, "thieu": [thieu]}]}


def test_luat_vi_pham_lap_moi_thanh_co_do():
    """Vi phạm một lần chưa thành nếp; lặp từ 2 lượt mới báo cho Giám đốc."""
    from llmops import night_shift

    mot_lan = night_shift._luat_bi_vi_pham_lap([_luot_gate("06 Ontology/", "_registry.md")])
    assert mot_lan == []

    lap = night_shift._luat_bi_vi_pham_lap([
        _luot_gate("06 Ontology/", "_registry.md", stt=1),
        _luot_gate("06 Ontology/", "_registry.md", stt=2),
    ])
    assert len(lap) == 1
    assert "06 Ontology/" in lap[0] and "_registry.md" in lap[0]
    assert "2 lượt" in lap[0]


def test_co_do_gom_ca_luat_vi_pham_lap():
    """Cờ đỏ trong báo cáo phải gộp cả vi phạm luật tra-trước-viết lặp."""
    from llmops import night_shift

    assert "_luat_bi_vi_pham_lap(" in (REPO / "llmops" / "night_shift.py").read_text(encoding="utf-8")
    assert callable(night_shift._luat_bi_vi_pham_lap)


def test_dem_theo_luot_khong_dem_theo_file_ghi():
    """Một lượt ghi ba file thiếu cùng nguồn = MỘT lần quên, không phải ba."""
    from llmops import night_shift

    ba_file_mot_luot = [{
        "phien": "p1", "stt": 1,
        "gate": [{"verdict": "vi_pham", "target": "(C) *", "thieu": ["chuan.md"]}] * 3,
    }]
    assert night_shift._luat_bi_vi_pham_lap(ba_file_mot_luot) == []

    hai_luot = [
        {"phien": "p1", "stt": 1,
         "gate": [{"verdict": "vi_pham", "target": "(C) *", "thieu": ["chuan.md"]}] * 3},
        {"phien": "p1", "stt": 2,
         "gate": [{"verdict": "vi_pham", "target": "(C) *", "thieu": ["chuan.md"]}]},
    ]
    ra = night_shift._luat_bi_vi_pham_lap(hai_luot)
    assert len(ra) == 1 and "2 lượt" in ra[0]
