"""Bộ đề cho mục sức khỏe ontology của báo cáo sáng: so với đêm trước, chỉ nêu điểm mới, tách hai phần."""

import json
import subprocess
import sys
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from llmops import ontology_health as oh

NOW = datetime(2026, 8, 2, 2, 17)


def item(key, part="design", value=1):
    return {"id": key, "part": part, "text": f"điểm {key}", "value": value}


def report(schema=(), data=(), data_error=""):
    return {"schema": {"error": "", "findings": list(schema)},
            "data": {"error": data_error, "findings": list(data)}}


def run(tmp_path, rep, now=NOW):
    return oh.run(now, state_file=tmp_path / "s.json", measure=lambda: rep)


def test_hai_phan_tach_rieng_va_dung_thu_tu(tmp_path):
    lines, _ = run(tmp_path, report([item("a")], [item("b", "data")]))
    text = "\n".join(lines)
    design, data = text.index("### 1. Thiết kế"), text.index("### 2. Dữ liệu")
    assert design < text.index("điểm a") < data < text.index("điểm b")


def test_dem_sau_chi_neu_diem_moi_va_diem_da_het(tmp_path):
    run(tmp_path, report([item("a"), item("b")]))
    lines, summary = run(tmp_path, report([item("b"), item("c")]), datetime(2026, 8, 3, 2, 17))
    text = "\n".join(lines)
    assert "**Mới:** điểm c" in text and "**Đã hết:** điểm a" in text and "điểm b" not in text
    assert summary == "2 điểm đang mở, 1 mới"


def test_so_tang_thi_neu_lai(tmp_path):
    run(tmp_path, report(data=[item("a", "data", 3)]))
    lines, _ = run(tmp_path, report(data=[item("a", "data", 5)]), datetime(2026, 8, 3))
    assert any("**Tăng từ 3 lên 5:** điểm a" in line for line in lines)


def test_nguon_tat_thi_khong_coi_la_da_het(tmp_path):
    run(tmp_path, report(data=[item("a", "data")]))
    lines, summary = run(tmp_path, report(data_error="tắt"), datetime(2026, 8, 3))
    text = "\n".join(lines)
    assert "Không đo được dữ liệu Grist" in text and "tắt" in text and "Đã hết" not in text
    assert "không đo được 1 nguồn" in summary
    lines, _ = run(tmp_path, report(data=[item("a", "data")]), datetime(2026, 8, 4))
    assert "**Mới:**" not in "\n".join(lines)


def test_chay_lai_cung_ngay_van_con_diem_moi(tmp_path):
    run(tmp_path, report([item("a")]))
    day = datetime(2026, 8, 3, 2, 17)
    first, _ = run(tmp_path, report([item("a"), item("b")]), day)
    again, _ = run(tmp_path, report([item("a"), item("b")]), day)
    assert first == again and "**Mới:** điểm b" in "\n".join(again)


def test_so_trang_thai_hong_thi_coi_nhu_dem_dau(tmp_path):
    (tmp_path / "s.json").write_text("{hong", encoding="utf-8")
    lines, _ = run(tmp_path, report([item("a")]))
    assert "**Mới:** điểm a" in "\n".join(lines)


def test_qua_nhieu_diem_moi_thi_cat_va_noi_con_bao_nhieu(tmp_path):
    lines, _ = run(tmp_path, report([item(f"k{i:02}") for i in range(oh.NEW_CAP + 4)]))
    assert sum("**Mới:**" in line for line in lines) == oh.NEW_CAP
    assert any("còn 4 điểm mới" in line for line in lines)


def test_may_kiem_hong_thi_nem_loi_de_ca_dem_ghi_lai(monkeypatch):
    monkeypatch.setattr(oh.subprocess, "run",
                        lambda *a, **k: subprocess.CompletedProcess(a, 1, stdout="", stderr="Traceback\nImportError: x"))
    try:
        oh.measure_vault()
    except RuntimeError as exc:
        assert "ImportError: x" in str(exc)
    else:
        raise AssertionError("phải ném lỗi")


def test_bao_cao_sang_co_muc_ontology():
    from llmops.night_shift import write_report
    text = write_report(NOW, {}, [], {}, ontology_lines=["### 1. Thiết kế", "- **Mới:** điểm a"])
    assert "## Sức khỏe ontology" in text and "điểm a" in text
    assert "Sức khỏe ontology" not in write_report(NOW, {}, [], {})
