"""Ca kiểm cho llmops/reply_flags.py: đếm đoạn bị chấm nặng theo tuần từ sổ hook check_reply."""

import json
from datetime import datetime, timezone

from llmops import reply_flags as F
from llmops.night_shift import write_report

NOW = datetime(2026, 12, 16, 3, 0, tzinfo=timezone.utc)


def _row(at, answered=2, heavy=0, one=0, votes=2):
    row = {"at": at, "answered": answered, "n_heavy": heavy, "n_light": 0, "blocked": False}
    if votes:
        row.update(votes=votes, n_heavy_one_vote=one)
    return row


def test_dem_theo_tuan_lui_tu_hom_nay():
    rows = [
        _row("2026-12-15T10:00:00+00:00", heavy=1),            # tuần này, hai lượt cùng nêu
        _row("2026-12-14T10:00:00+00:00", one=2),              # tuần này, chỉ một lượt nêu
        _row("2026-12-13T10:00:00+00:00"),                     # tuần này, sạch
        _row("2026-12-08T10:00:00+00:00", heavy=1),            # tuần trước
        _row("2026-11-01T10:00:00+00:00", heavy=1),            # ngoài cửa sổ bốn tuần
    ]
    weeks = F.weekly(rows, NOW)
    assert len(weeks) == F.WEEKS
    assert (weeks[0]["read"], weeks[0]["heavy_any"], weeks[0]["heavy_both"]) == (3, 2, 1)
    assert (weeks[1]["read"], weeks[1]["heavy_any"]) == (1, 1)
    assert weeks[3]["read"] == 0


def test_lan_doc_hong_khong_tinh():
    weeks = F.weekly([_row("2026-12-15T10:00:00+00:00", answered=False, heavy=1)], NOW)
    assert weeks[0]["read"] == 0 and weeks[0]["heavy_any"] == 0


def test_dong_cu_mot_luot_doc_khong_tinh_vao_cot_hai_luot():
    # Trước 11/12/2026 hook đọc một lượt: dòng không có trường votes.
    weeks = F.weekly([_row("2026-12-15T10:00:00+00:00", answered=True, heavy=1, votes=None)], NOW)
    assert weeks[0]["heavy_any"] == 1 and weeks[0]["two_vote_read"] == 0


def test_bang_co_ty_le_tren_100_va_tuan_moi_nhat_truoc():
    rows = [_row("2026-12-15T10:00:00+00:00", heavy=1), _row("2026-12-15T11:00:00+00:00"),
            _row("2026-12-15T12:00:00+00:00"), _row("2026-12-15T13:00:00+00:00")]
    lines = F.report_lines(F.weekly(rows, NOW))
    assert lines[0].startswith("| Tuần |")
    assert "| 10/12 đến 16/12 | 4 | 1 | 25 | 1 |" in lines
    assert lines.index("| 10/12 đến 16/12 | 4 | 1 | 25 | 1 |") == 2


def test_tuan_khong_co_lan_doc_ghi_gach():
    lines = F.report_lines(F.weekly([], NOW))
    assert "| 10/12 đến 16/12 | 0 | 0 | không có | không có |" in lines


def test_run_doc_so_that_tren_dia(tmp_path):
    log = tmp_path / "log.jsonl"
    log.write_text(json.dumps(_row("2026-12-15T10:00:00+00:00", heavy=1)) + "\nhỏng\n",
                   encoding="utf-8")
    lines = F.run(NOW, log)
    assert "| 10/12 đến 16/12 | 1 | 1 | 100 | 1 |" in lines


def test_run_khong_co_so_tra_rong(tmp_path):
    assert F.run(NOW, tmp_path / "khong-co.jsonl") == []


def test_bao_cao_sang_co_muc_doan_kho_hieu_va_giai_nghia_muc_nang():
    body = write_report(NOW, {"x": "ok"}, [], {}, reply_flag_lines=["| Tuần |"])
    assert "## Đoạn khó hiểu trong câu trả lời" in body
    assert "không nắm được ý chính" in body and "25" in body and "15" in body
    assert "## Đoạn khó hiểu" not in write_report(NOW, {}, [], {})
