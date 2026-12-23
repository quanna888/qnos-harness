"""Bộ đề cho thang đo trưởng thành harness (ticket Thang đo trưởng thành harness) —
5 chiều chấm bằng số đếm tất định trên vết, bộ đếm theo luật, đề cử luật hết việc.
Hai phép nghiệm thu của ticket nằm ở đây: cùng kho vết cho cùng điểm (hàm thuần,
không ngẫu nhiên), và một thay đổi có chủ ý chỉ làm đổi đúng chiều liên quan."""

import sys
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from llmops.maturity_scale import (DEAD_RULE_PERIODS, PERIOD_DAYS, ZONES,
                               turns_in_period, score_dimensions, rule_counters,
                               zone_touches, nominate_dead_rules, upsert_series,
                               format_scoreboard)

NOW = datetime(2026, 8, 6, 12, 0)


def _turn(ts="2026-08-05T10:00:00.000Z", gate=None, violations=None, hook_blocks=None,
          wrote=None, wrote_abs=None, session="s1", seq=1):
    return {"ts": ts, "gate": gate or [], "violations": violations or [],
            "hook_blocks": hook_blocks or [], "wrote": wrote or [], "wrote_abs": wrote_abs or [],
            "session": session, "seq": seq}


# ------------------------------------------------------------- cửa sổ kỳ

def test_loc_luot_theo_ky():
    rows = [_turn(ts="2026-08-05T10:00:00.000Z"),      # trong kỳ 7 ngày
            _turn(ts="2026-07-20T10:00:00.000Z")]       # ngoài kỳ
    assert len(turns_in_period(rows, NOW, 7)) == 1
    assert 1 <= PERIOD_DAYS <= 30


# ------------------------------------------------------------- 5 chiều

def _base_turns():
    return [
        _turn(gate=[{"target": "(C) *", "verdict": "pass", "missing": []}],
              wrote=["(C) A.md"]),
        _turn(gate=[{"target": "(C) *", "verdict": "violations",
                     "missing": ["(C) Chuẩn văn bản.md"]}],
              violations=[{"kind": "tra trước khi viết", "detail": "x"}],
              wrote=["(C) B.md"], seq=2),
        _turn(gate=[{"target": "06 Ontology/", "verdict": "not_loaded", "missing": []}],
              wrote=["(C) C.md"],
              violations=[{"kind": "format", "detail": "lint đỏ"}], seq=3),
        _turn(hook_blocks=[{"hook": "lint_on_write", "event": "PostToolUse", "reason": "x"}], seq=4),
    ]


def test_5_chieu_dem_dung_tren_vet_dung():
    dims = score_dimensions(_base_turns(), dataset_pass=(9, 10), instinct_delta=(2, 1))
    assert dims["understand"] == {"gate_turns": 3, "not_loaded_turns": 1}
    # lượt lỗi format KHÔNG tính vào chiều này — nó thuộc chiều kiểm chứng thay đổi
    assert dims["bounded"] == {"violation_turns": 1, "hook_blocks": 1}
    assert dims["validated"] == {"c_write_turns": 3, "format_fail_turns": 1}
    assert dims["delivery"] == {"passed": 9, "total": 10}
    assert dims["learning"] == {"new_instincts": 2, "promoted": 1}


def test_cung_kho_vet_cho_cung_diem():
    a = score_dimensions(_base_turns(), (9, 10), (2, 1))
    b = score_dimensions(_base_turns(), (9, 10), (2, 1))
    assert a == b


def test_thay_doi_co_chu_y_chi_lech_dung_chieu():
    before = score_dimensions(_base_turns(), (9, 10), (2, 1))
    extra = _base_turns() + [_turn(
        gate=[{"target": "(C) *", "verdict": "not_loaded", "missing": []}], seq=9)]
    after = score_dimensions(extra, (9, 10), (2, 1))
    assert after["understand"]["not_loaded_turns"] == before["understand"]["not_loaded_turns"] + 1
    for dim in ("bounded", "validated", "delivery", "learning"):
        assert after[dim] == before[dim]


# ------------------------------------------------------------- bộ đếm theo luật

def test_bo_dem_theo_luat_gom_theo_target():
    c = rule_counters(_base_turns())
    assert c["(C) *"] == {"pass": 1, "violations": 1, "not_loaded": 0}
    assert c["06 Ontology/"] == {"pass": 0, "violations": 0, "not_loaded": 1}


def test_cham_vung_theo_duong_dan_ghi():
    turns = [_turn(wrote_abs=["/Users/x/Projects/AI Brain/QN OS/06 Ontology/a.md"]),
             _turn(wrote_abs=["/Users/x/Projects/AI Brain/QN OS/06 Ontology/b.md",
                              "/Users/x/Projects/AI Brain/QN OS/03 Projects/p/c.md"], seq=2)]
    t = zone_touches(turns)
    assert t["06-ontology"] == 2 and t["03-projects"] == 1 and t["00-notes"] == 0
    assert set(ZONES) == {"00-notes", "01-journals", "02-chess-moves", "03-projects",
                          "04-reviews", "06-ontology", "07-ea-artifacts", "99-templates"}


# ------------------------------------------------------------- đề cử luật hết việc

def test_de_cu_luat_het_viec_can_du_ky_lien_tiep():
    khong_cham = {z: 0 for z in ZONES}
    co_cham = dict(khong_cham, **{"06-ontology": 3})
    # chưa đủ kỳ → None (không đề cử non)
    assert nominate_dead_rules([khong_cham], DEAD_RULE_PERIODS) is None
    # đủ kỳ, vùng 06-ontology có chạm → mọi vùng khác bị đề cử, nó thì không
    noms = nominate_dead_rules([co_cham] * DEAD_RULE_PERIODS, DEAD_RULE_PERIODS)
    assert "06-ontology" not in noms and "04-reviews" in noms
    # một kỳ giữa chừng có chạm là thoát đề cử
    assert "04-reviews" not in nominate_dead_rules(
        [khong_cham, dict(khong_cham, **{"04-reviews": 1}), khong_cham], DEAD_RULE_PERIODS)


# ------------------------------------------------------------- chuỗi điểm

def test_chuoi_diem_ghi_de_theo_ngay():
    s = upsert_series([{"date": "2026-08-01", "x": 1}], {"date": "2026-08-01", "x": 2})
    assert s == [{"date": "2026-08-01", "x": 2}]
    s = upsert_series(s, {"date": "2026-08-02", "x": 3})
    assert [e["date"] for e in s] == ["2026-08-01", "2026-08-02"]


def test_bang_diem_hai_ky_canh_nhau():
    cur = {"date": "2026-08-06",
           "dims": score_dimensions(_base_turns(), (9, 10), (2, 1))}
    prev = {"date": "2026-07-30",
            "dims": score_dimensions(_base_turns()[:1], (10, 10), (0, 0))}
    lines = format_scoreboard(cur, prev)
    text = "\n".join(lines)
    assert "2026-08-06" in text and "2026-07-30" in text
    assert "luật chưa nạp" in text     # chiều hiểu nhiệm vụ gọi bằng tên thật
    assert format_scoreboard(cur, None)     # kỳ đầu chưa có kỳ trước vẫn ra bảng


# ------------------------- hai kỳ chấm bằng hai bộ luật thì không so được

from llmops.maturity_scale import comparable

_DIMS = {"understand": {"gate_turns": 10, "not_loaded_turns": 0},
         "bounded": {"violation_turns": 1, "hook_blocks": 0},
         "validated": {"c_write_turns": 9, "format_fail_turns": 0},
         "delivery": {"passed": 1, "total": 1},
         "learning": {"new_instincts": 2, "promoted": 0}}


def _entry(date: str, stamp: str | None) -> dict:
    return {"date": date, "period_days": 7, "standard_stamp": stamp, "dims": _DIMS}


def test_cung_bo_luat_thi_so_duoc():
    assert comparable(_entry("2026-08-07", "abc123"), _entry("2026-08-06", "abc123")) is True


def test_khac_bo_luat_thi_khong_so_duoc():
    assert comparable(_entry("2026-08-07", "def456"), _entry("2026-08-06", "abc123")) is False


def test_ky_cu_chua_ghi_dau_chuan_thi_khong_so_duoc():
    assert comparable(_entry("2026-08-07", "abc123"), _entry("2026-08-06", None)) is False
    assert comparable(_entry("2026-08-07", None), _entry("2026-08-06", None)) is False


def test_chua_co_ky_truoc_thi_khong_so_duoc():
    assert comparable(_entry("2026-08-07", "abc123"), None) is False


def test_bang_diem_khac_bo_luat_thi_o_ky_truoc_khong_in_so():
    from llmops.maturity_scale import format_scoreboard
    lines = format_scoreboard(_entry("2026-08-07", "def456"), _entry("2026-08-06", "abc123"))
    body = "\n".join(lines)
    assert "bộ luật đã đổi" in body
    assert body.count("không so được") >= 5      # đủ năm chiều, không sót ô nào
    assert "abc123" in body and "def456" in body


def test_bang_diem_cung_bo_luat_van_in_so_ky_truoc():
    from llmops.maturity_scale import format_scoreboard
    body = "\n".join(format_scoreboard(_entry("2026-08-07", "abc123"), _entry("2026-08-06", "abc123")))
    assert "không so được" not in body
    assert "9 lượt" in body or "0/9 lượt" in body
