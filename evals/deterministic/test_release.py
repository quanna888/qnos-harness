"""Bộ đề máy cho release gate — kiểm nghi thức bốn bước bằng hàm tiêm,
không chạy pytest lồng, không đụng vault thật.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from install import release


def _cham_vet():
    goi = {"vat": 0, "so": 0}

    def vat():
        goi["vat"] += 1

    def so(counts, da_duyet):
        goi["so"] += 1

    return goi, vat, so


def test_bo_de_do_thi_chan_khong_dung_vault():
    goi, vat, so = _cham_vet()
    rc = release.main([], bo_de=lambda: (1, {"passed": 5, "failed": 2}),
                      hoi=lambda d: True, vat=vat, so=so)
    assert rc == 1 and goi["vat"] == 0 and goi["so"] == 0


def test_nguoi_duyet_tu_choi_thi_vault_nguyen_ven(monkeypatch):
    monkeypatch.setattr(release, "diff_vat_hoa", lambda: ["giữ nguyên x"])
    goi, vat, so = _cham_vet()
    rc = release.main([], bo_de=lambda: (0, {"passed": 60, "failed": 0}),
                      hoi=lambda d: False, vat=vat, so=so)
    assert rc == 2 and goi["vat"] == 0


def test_xanh_va_xac_nhan_thi_vat_hoa_va_ghi_so(monkeypatch):
    monkeypatch.setattr(release, "diff_vat_hoa", lambda: ["ĐỔI x"])
    goi, vat, so = _cham_vet()
    rc = release.main(["--yes"], bo_de=lambda: (0, {"passed": 60, "failed": 0}),
                      hoi=release.xac_nhan, vat=vat, so=so)
    assert rc == 0 and goi["vat"] == 1 and goi["so"] == 1


def test_khong_tty_khong_yes_la_tu_choi(monkeypatch):
    monkeypatch.setattr(release.sys.stdin, "isatty", lambda: False)
    assert release.xac_nhan(da_duyet_truoc=False) is False
    assert release.xac_nhan(da_duyet_truoc=True) is True


def test_diff_vat_hoa_phan_biet_moi_doi_giu(tmp_path, monkeypatch):
    src_doi = tmp_path / "a.md"; src_doi.write_text("MỚI", encoding="utf-8")
    dst_doi = tmp_path / "vault_a.md"; dst_doi.write_text("CŨ", encoding="utf-8")
    src_giu = tmp_path / "b.md"; src_giu.write_text("y", encoding="utf-8")
    dst_giu = tmp_path / "vault_b.md"; dst_giu.write_text("y", encoding="utf-8")
    src_moi = tmp_path / "c.md"; src_moi.write_text("z", encoding="utf-8")
    monkeypatch.setattr(release.inst, "FILES", [
        (src_doi, dst_doi), (src_giu, dst_giu), (src_moi, tmp_path / "chua_co.md")])
    dong = release.diff_vat_hoa()
    assert dong[0].startswith("ĐỔI") and dong[1].startswith("giữ nguyên") \
        and dong[2].startswith("MỚI")


def test_file_lac_bao_file_khong_co_ban_nguon(tmp_path):
    """Vật hóa không dọn, nên file nằm trong vault mà không có bản nguồn phải được
    báo ở bước diff của release — ca đã trả giá: bộ dựng deck nhiều slide nằm ngoài
    git một tuần vì không ai thấy."""
    from install.release import file_lac

    src = tmp_path / "nguon"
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

    assert file_lac(src, dst) == ["deck-harness/common.py"]


def test_file_lac_thu_muc_dich_chua_ton_tai(tmp_path):
    from install.release import file_lac
    src = tmp_path / "nguon"
    src.mkdir()
    assert file_lac(src, tmp_path / "chua-co") == []
