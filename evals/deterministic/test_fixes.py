"""Sổ bản sửa: đếm trước và sau phát hành trên việc cùng loại, kết luận có điều kiện."""
from datetime import datetime, timezone

import pytest

from llmops import error_groups as eg
from llmops import fixes, signals

TYPE = {"activity": "Tạo mới", "product": "file"}
RELEASE = "2026-12-10T00:00:00+00:00"


def _jobs(prefix, day, n, verdict=signals.PASS, job_type=TYPE):
    return [{"id": f"{prefix}-{i}", "started": f"2026-12-{day:02d}T08:{i:02d}:00Z", "type": job_type, "verdict": verdict}
            for i in range(n)]


def _ledger(case_jobs):
    cases = [{"id": j, "job": j, "at": "", "text": ""} for j in case_jobs]
    return {"groups": [{"id": "nhom-1", "name": "x", "status": eg.OPEN, "cases": cases, "cause": None,
                        "ticket": {"status": "duyệt"}}], "unsorted": []}


def _fix():
    return fixes.add([], "nhom-1", "máy kiểm", "thêm phép kiểm số", "Tạo mới · file", "abc1234", RELEASE)


def test_moi_nhom_loi_chi_mot_ban_sua_dang_theo_doi():
    rows = _fix()
    assert rows[0]["status"] == fixes.WATCHING and fixes.watching(rows) == {"nhom-1"}
    with pytest.raises(ValueError):
        fixes.add(rows, "nhom-1", "lời dặn", "thêm câu", "Tạo mới · file", "def", RELEASE)


def test_dem_viec_cung_loai_hai_phia_gio_phat_hanh():
    jobs = _jobs("b", 5, 4) + _jobs("a", 12, 3) + _jobs("khac", 12, 5, job_type={"activity": "Nghiên cứu", "product": "file"})
    before, after = fixes.measure(_fix()[0], jobs, _ledger(["b-0", "b-1", "a-0"])["groups"][0])
    assert before == {"jobs": 4, "cases": 2} and after == {"jobs": 3, "cases": 1}


def test_du_muoi_viec_ma_ti_le_giam_thi_co_tac_dung_va_dong_nhom():
    jobs = _jobs("b", 5, 10) + _jobs("a", 12, 10)
    ledger = _ledger(["b-0", "b-1", "b-2", "b-3", "a-0"])
    rows, ledger, concluded = fixes.evaluate(_fix(), jobs, ledger, datetime(2026, 12, 13, tzinfo=timezone.utc))
    assert rows[0]["status"] == fixes.WORKED and concluded[0]["after"] == {"jobs": 10, "cases": 1}
    assert ledger["groups"][0]["status"] == eg.CLOSED


def test_ti_le_khong_giam_thi_khong_tac_dung_va_mo_lai_phieu():
    jobs = _jobs("b", 5, 10) + _jobs("a", 12, 10)
    rows, ledger, _ = fixes.evaluate(_fix(), jobs, _ledger(["b-0", "a-0", "a-1"]), datetime(2026, 12, 13, tzinfo=timezone.utc))
    assert rows[0]["status"] == fixes.FAILED
    assert ledger["groups"][0]["ticket"] is None and "bậc cao hơn" in ledger["groups"][0]["note"]


def test_chua_du_viec_thi_tiep_tuc_theo_doi_het_han_thi_ket_luan():
    jobs = _jobs("b", 5, 10) + _jobs("a", 12, 2)
    ledger = _ledger(["b-0"])
    rows, _, concluded = fixes.evaluate(_fix(), jobs, ledger, datetime(2026, 12, 13, tzinfo=timezone.utc))
    assert rows[0]["status"] == fixes.WATCHING and concluded == []
    rows, _, _ = fixes.evaluate(_fix(), jobs, ledger, datetime(2026, 12, 25, tzinfo=timezone.utc))
    assert rows[0]["status"] == fixes.TOO_EARLY


def test_ti_le_dat_cua_loai_viec_tut_sau_phat_hanh_thi_bao():
    jobs = _jobs("b", 5, 6) + _jobs("a", 12, 2) + _jobs("af", 13, 4, verdict=signals.FAIL)
    flags = fixes.pass_rate_drops(jobs, RELEASE)
    assert len(flags) == 1 and "6/6" in flags[0] and "2/6" in flags[0]
    assert fixes.pass_rate_drops(_jobs("b", 5, 6) + _jobs("a", 12, 6), RELEASE) == []


def test_truoc_ban_sua_khong_co_ca_thi_chua_ket_luan_duoc():
    # Trước 0 trên 12, sau 0 trên 10: không so được, không được kết luận "không tác dụng" rồi mở lại phiếu.
    before, after = {"jobs": 12, "cases": 0}, {"jobs": 10, "cases": 0}
    assert fixes.conclude(_fix()[0], before, after, datetime(2026, 12, 30, tzinfo=timezone.utc)) == fixes.TOO_EARLY


def test_ghi_ban_sua_thieu_nhom_hoac_gio_sai_khuon_thi_tu_choi():
    for bad in (("", "Tạo mới · file", RELEASE), ("nhom-1", "", RELEASE), ("nhom-1", "Tạo mới · file", "hôm qua")):
        with pytest.raises(ValueError):
            fixes.add([], bad[0], "máy kiểm", "x", bad[1], "abc", bad[2])
