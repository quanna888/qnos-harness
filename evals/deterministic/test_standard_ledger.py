"""Bộ đề cho sổ dấu chuẩn (hạng mục 2 ticket Hai máy dò cấp kho) — dấu đổi khi
một trong hai file nguồn đổi, sổ đọc/ghi được, và máy dò báo đúng file lệch dấu."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from llmops.standard_ledger import bam, doc_so, dong_so, ghi_so, lech


# ----------------------------------------------------------------- chuỗi băm

def test_bam_on_dinh_voi_cung_dau_vao():
    assert bam("chuẩn", "linter") == bam("chuẩn", "linter")


def test_bam_doi_khi_bat_ky_nguon_nao_doi():
    goc = bam("chuẩn", "linter")
    assert bam("chuẩn sửa", "linter") != goc
    assert bam("chuẩn", "linter sửa") != goc


def test_bam_phan_biet_thu_tu_nguon():
    assert bam("a", "b") != bam("b", "a")


def test_bam_ngan_va_hex():
    d = bam("a", "b")
    assert len(d) == 12 and all(c in "0123456789abcdef" for c in d)


# --------------------------------------------------------------------- sổ ghi

def test_doc_so_tra_dau_theo_duong_dan(tmp_path):
    p = tmp_path / "standard-ledger.jsonl"
    p.write_text(dong_so("a.md", "aaa", "2026-08-04T00:00:00") + "\n"
                 + dong_so("b.md", "bbb", "2026-08-04T00:00:00") + "\n",
                 encoding="utf-8")
    assert doc_so(p) == {"a.md": "aaa", "b.md": "bbb"}


def test_doc_so_dong_sau_thang_dong_truoc_cung_file(tmp_path):
    p = tmp_path / "standard-ledger.jsonl"
    p.write_text(dong_so("a.md", "cũ", "2026-08-01T00:00:00") + "\n"
                 + dong_so("a.md", "mới", "2026-08-04T00:00:00") + "\n",
                 encoding="utf-8")
    assert doc_so(p) == {"a.md": "mới"}


def test_doc_so_file_chua_ton_tai_tra_rong(tmp_path):
    assert doc_so(tmp_path / "chưa có.jsonl") == {}


def test_doc_so_bo_qua_dong_hong(tmp_path):
    p = tmp_path / "standard-ledger.jsonl"
    p.write_text("{không phải json}\n" + dong_so("a.md", "aaa", "x") + "\n",
                 encoding="utf-8")
    assert doc_so(p) == {"a.md": "aaa"}


def test_ghi_so_roi_doc_lai_khop(tmp_path):
    p = tmp_path / "standard-ledger.jsonl"
    ghi_so(p, {"a.md": "aaa", "b.md": "bbb"}, "dau12", "2026-08-04T00:00:00")
    assert doc_so(p) == {"a.md": "aaa", "b.md": "bbb"}


# ------------------------------------------------------------ máy dò lệch dấu

def test_lech_bat_dung_file_co_dau_khac_dau_hien_hanh():
    so = {"a.md": "cũ", "b.md": "nay", "c.md": "cũ"}
    assert lech(so, "nay") == ["a.md", "c.md"]


def test_lech_so_rong_thi_khong_bao_gi():
    assert lech({}, "nay") == []


def test_lech_moi_file_khop_thi_rong():
    assert lech({"a.md": "nay"}, "nay") == []


# ------------------------------- luật cứng: gieo không ghi đè dấu đã có

def test_gieo_khong_ghi_de_dau_cu(tmp_path, monkeypatch):
    """Chạy lại trong ca đêm không được xóa tín hiệu lệch của file đang chờ đọc."""
    from llmops import standard_ledger as dc

    p = tmp_path / "standard-ledger.jsonl"
    ghi_so(p, {"QN OS/(C) A.md": "dấu cũ"}, "dấu cũ", "2026-08-01T00:00:00")
    monkeypatch.setattr(dc, "SO_FILE", p)
    monkeypatch.setattr(dc, "dau_hien_hanh", lambda: "dấu mới")
    monkeypatch.setattr(dc, "_ung_vien", lambda: [])

    dem = dc.gieo()
    assert doc_so(p) == {"QN OS/(C) A.md": "dấu cũ"}
    assert dem["moi"] == 0


def test_danh_dau_tat_ca_chi_doi_dau_khong_them_file(tmp_path, monkeypatch):
    """Đường thoát cho thay đổi thuần hình thức: đóng dấu lại mọi file đang trong
    sổ, không nạp thêm file nào — người quyết «thay đổi này không đòi đọc lại»."""
    from llmops import standard_ledger as dc

    p = tmp_path / "standard-ledger.jsonl"
    ghi_so(p, {"QN OS/(C) A.md": "cũ", "QN OS/(C) B.md": "cũ"}, "cũ", "2026-08-01T00:00:00")
    monkeypatch.setattr(dc, "SO_FILE", p)
    monkeypatch.setattr(dc, "dau_hien_hanh", lambda: "mới")

    so_luong = dc.danh_dau_tat_ca()
    assert so_luong == 2
    assert doc_so(p) == {"QN OS/(C) A.md": "mới", "QN OS/(C) B.md": "mới"}
    assert lech(doc_so(p), "mới") == []


def test_danh_dau_tat_ca_so_rong_thi_khong_lam_gi(tmp_path, monkeypatch):
    from llmops import standard_ledger as dc

    p = tmp_path / "standard-ledger.jsonl"
    monkeypatch.setattr(dc, "SO_FILE", p)
    monkeypatch.setattr(dc, "dau_hien_hanh", lambda: "mới")
    assert dc.danh_dau_tat_ca() == 0


def test_danh_dau_dong_dau_lai_mot_file(tmp_path, monkeypatch):
    from llmops import standard_ledger as dc

    p = tmp_path / "standard-ledger.jsonl"
    ghi_so(p, {"QN OS/(C) A.md": "dấu cũ", "QN OS/(C) B.md": "dấu cũ"},
           "dấu cũ", "2026-08-01T00:00:00")
    monkeypatch.setattr(dc, "SO_FILE", p)
    monkeypatch.setattr(dc, "dau_hien_hanh", lambda: "dấu mới")

    dc.danh_dau("QN OS/(C) A.md")
    assert doc_so(p) == {"QN OS/(C) A.md": "dấu mới", "QN OS/(C) B.md": "dấu cũ"}
