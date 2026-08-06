"""Bộ đề máy cho release gate — kiểm nghi thức bốn bước bằng hàm tiêm,
không chạy pytest lồng, không đụng vault thật.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from install import release


def _score_trace():
    call_fn = {"materialized": 0, "ledger": 0}

    def materialize():
        call_fn["materialized"] += 1

    def ledger(counts, approved):
        call_fn["ledger"] += 1

    return call_fn, materialize, ledger


def test_bo_de_do_thi_chan_khong_dung_vault():
    call_fn, materialize, ledger = _score_trace()
    rc = release.main([], suite=lambda: (1, {"passed": 5, "failed": 2}),
                      ask=lambda d: True, materialize=materialize, ledger=ledger)
    assert rc == 1 and call_fn["materialized"] == 0 and call_fn["ledger"] == 0


def test_nguoi_duyet_tu_choi_thi_vault_nguyen_ven(monkeypatch):
    monkeypatch.setattr(release, "materialize_diff", lambda: ["giữ nguyên x"])
    call_fn, materialize, ledger = _score_trace()
    rc = release.main([], suite=lambda: (0, {"passed": 60, "failed": 0}),
                      ask=lambda d: False, materialize=materialize, ledger=ledger)
    assert rc == 2 and call_fn["materialized"] == 0


def test_xanh_va_xac_nhan_thi_vat_hoa_va_ghi_so(monkeypatch):
    monkeypatch.setattr(release, "materialize_diff", lambda: ["ĐỔI x"])
    call_fn, materialize, ledger = _score_trace()
    rc = release.main(["--yes"], suite=lambda: (0, {"passed": 60, "failed": 0}),
                      ask=release.confirm, materialize=materialize, ledger=ledger)
    assert rc == 0 and call_fn["materialized"] == 1 and call_fn["ledger"] == 1


def test_khong_tty_khong_yes_la_tu_choi(monkeypatch):
    monkeypatch.setattr(release.sys.stdin, "isatty", lambda: False)
    assert release.confirm(pre_approved=False) is False
    assert release.confirm(pre_approved=True) is True


def test_diff_vat_hoa_phan_biet_moi_doi_giu(tmp_path, monkeypatch):
    src_doi = tmp_path / "a.md"; src_doi.write_text("MỚI", encoding="utf-8")
    dst_swapped = tmp_path / "vault_a.md"; dst_swapped.write_text("CŨ", encoding="utf-8")
    src_giu = tmp_path / "b.md"; src_giu.write_text("y", encoding="utf-8")
    dst_giu = tmp_path / "vault_b.md"; dst_giu.write_text("y", encoding="utf-8")
    src_moi = tmp_path / "c.md"; src_moi.write_text("z", encoding="utf-8")
    monkeypatch.setattr(release.inst, "FILES", [
        (src_doi, dst_swapped), (src_giu, dst_giu), (src_moi, tmp_path / "chua_co.md")])
    lines = release.materialize_diff()
    assert lines[0].startswith("ĐỔI") and lines[1].startswith("giữ nguyên") \
        and lines[2].startswith("MỚI")


def test_file_lac_bao_file_khong_co_ban_nguon(tmp_path):
    """Vật hóa không dọn, nên file nằm trong vault mà không có bản nguồn phải được
    báo ở bước diff của release — ca đã trả giá: bộ dựng deck nhiều slide nằm ngoài
    git một tuần vì không ai thấy."""
    from install.release import stray_files

    src = tmp_path / "source"
    dst = tmp_path / "vault"
    (src / "scripts").mkdir(parents=True)
    (dst / "scripts").mkdir(parents=True)
    (src / "SKILL.md").write_text("x", encoding="utf-8")
    (dst / "SKILL.md").write_text("x", encoding="utf-8")
    (src / "scripts" / "co-nguon.py").write_text("x", encoding="utf-8")
    (dst / "scripts" / "co-nguon.py").write_text("x", encoding="utf-8")
    # ba ca chỉ có ở vault: 1 file lạc thật, 1 rác chạy máy, 1 log
    (dst / "deck-harness").mkdir()
    (dst / "deck-harness" / "common.py").write_text("x", encoding="utf-8")
    (dst / ".venv").mkdir()
    (dst / ".venv" / "pyvenv.cfg").write_text("x", encoding="utf-8")
    (dst / "chay.log").write_text("x", encoding="utf-8")

    assert stray_files(src, dst) == ["deck-harness/common.py"]


def test_file_lac_thu_muc_dich_chua_ton_tai(tmp_path):
    from install.release import stray_files
    src = tmp_path / "source"
    src.mkdir()
    assert stray_files(src, tmp_path / "chua-co") == []
