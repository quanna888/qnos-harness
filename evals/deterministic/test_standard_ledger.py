"""Bộ đề cho sổ dấu chuẩn (hạng mục 2 ticket Hai máy dò cấp kho) — dấu đổi khi
một trong hai file nguồn đổi, sổ đọc/ghi được, và máy dò báo đúng file lệch dấu."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from llmops.standard_ledger import hash_of, read_ledger, ledger_row, write_ledger, drift_of


# ----------------------------------------------------------------- chuỗi băm

def test_bam_on_dinh_voi_cung_dau_vao():
    assert hash_of("chuẩn", "linter") == hash_of("chuẩn", "linter")


def test_bam_doi_khi_bat_ky_nguon_nao_doi():
    goc = hash_of("chuẩn", "linter")
    assert hash_of("chuẩn sửa", "linter") != goc
    assert hash_of("chuẩn", "linter sửa") != goc


def test_bam_phan_biet_thu_tu_nguon():
    assert hash_of("a", "b") != hash_of("b", "a")


def test_bam_ngan_va_hex():
    d = hash_of("a", "b")
    assert len(d) == 12 and all(c in "0123456789abcdef" for c in d)


# --------------------------------------------------------------------- sổ ghi

def test_doc_so_tra_dau_theo_duong_dan(tmp_path):
    p = tmp_path / "standard-ledger.jsonl"
    p.write_text(ledger_row("a.md", "aaa", "2026-08-04T00:00:00") + "\n"
                 + ledger_row("b.md", "bbb", "2026-08-04T00:00:00") + "\n",
                 encoding="utf-8")
    assert read_ledger(p) == {"a.md": "aaa", "b.md": "bbb"}


def test_doc_so_dong_sau_thang_dong_truoc_cung_file(tmp_path):
    p = tmp_path / "standard-ledger.jsonl"
    p.write_text(ledger_row("a.md", "cũ", "2026-08-01T00:00:00") + "\n"
                 + ledger_row("a.md", "mới", "2026-08-04T00:00:00") + "\n",
                 encoding="utf-8")
    assert read_ledger(p) == {"a.md": "mới"}


def test_doc_so_file_chua_ton_tai_tra_rong(tmp_path):
    assert read_ledger(tmp_path / "chưa có.jsonl") == {}


def test_doc_so_bo_qua_dong_hong(tmp_path):
    p = tmp_path / "standard-ledger.jsonl"
    p.write_text("{không phải json}\n" + ledger_row("a.md", "aaa", "x") + "\n",
                 encoding="utf-8")
    assert read_ledger(p) == {"a.md": "aaa"}


def test_ghi_so_roi_doc_lai_khop(tmp_path):
    p = tmp_path / "standard-ledger.jsonl"
    write_ledger(p, {"a.md": "aaa", "b.md": "bbb"}, "dau12", "2026-08-04T00:00:00")
    assert read_ledger(p) == {"a.md": "aaa", "b.md": "bbb"}


# ------------------------------------------------------------ máy dò lệch dấu

def test_lech_bat_dung_file_co_dau_khac_current_stamp():
    ledger = {"a.md": "cũ", "b.md": "nay", "c.md": "cũ"}
    assert drift_of(ledger, "nay") == ["a.md", "c.md"]


def test_lech_so_rong_thi_khong_bao_gi():
    assert drift_of({}, "nay") == []


def test_lech_moi_file_khop_thi_rong():
    assert drift_of({"a.md": "nay"}, "nay") == []


# ------------------------------- luật cứng: gieo không ghi đè dấu đã có

def test_gieo_khong_ghi_de_dau_cu(tmp_path, monkeypatch):
    """Chạy lại trong ca đêm không được xóa tín hiệu lệch của file đang chờ đọc."""
    from llmops import standard_ledger as dc

    p = tmp_path / "standard-ledger.jsonl"
    write_ledger(p, {"QN OS/(C) A.md": "dấu cũ"}, "dấu cũ", "2026-08-01T00:00:00")
    monkeypatch.setattr(dc, "LEDGER_FILE", p)
    monkeypatch.setattr(dc, "current_stamp", lambda: "dấu mới")
    monkeypatch.setattr(dc, "_candidates", lambda: [])

    count = dc.seed()
    assert read_ledger(p) == {"QN OS/(C) A.md": "dấu cũ"}
    assert count["new"] == 0


def test_mark_tat_ca_chi_doi_dau_khong_them_file(tmp_path, monkeypatch):
    """Đường thoát cho thay đổi thuần hình thức: đóng dấu lại mọi file đang trong
    sổ, không nạp thêm file nào — người quyết «thay đổi này không đòi đọc lại»."""
    from llmops import standard_ledger as dc

    p = tmp_path / "standard-ledger.jsonl"
    write_ledger(p, {"QN OS/(C) A.md": "cũ", "QN OS/(C) B.md": "cũ"}, "cũ", "2026-08-01T00:00:00")
    monkeypatch.setattr(dc, "LEDGER_FILE", p)
    monkeypatch.setattr(dc, "current_stamp", lambda: "mới")

    count = dc.mark_all()
    assert count == 2
    assert read_ledger(p) == {"QN OS/(C) A.md": "mới", "QN OS/(C) B.md": "mới"}
    assert drift_of(read_ledger(p), "mới") == []


def test_mark_tat_ca_so_rong_thi_khong_lam_gi(tmp_path, monkeypatch):
    from llmops import standard_ledger as dc

    p = tmp_path / "standard-ledger.jsonl"
    monkeypatch.setattr(dc, "LEDGER_FILE", p)
    monkeypatch.setattr(dc, "current_stamp", lambda: "mới")
    assert dc.mark_all() == 0


def test_mark_dong_dau_lai_mot_file(tmp_path, monkeypatch):
    from llmops import standard_ledger as dc

    p = tmp_path / "standard-ledger.jsonl"
    write_ledger(p, {"QN OS/(C) A.md": "dấu cũ", "QN OS/(C) B.md": "dấu cũ"},
           "dấu cũ", "2026-08-01T00:00:00")
    monkeypatch.setattr(dc, "LEDGER_FILE", p)
    monkeypatch.setattr(dc, "current_stamp", lambda: "dấu mới")

    dc.mark("QN OS/(C) A.md")
    assert read_ledger(p) == {"QN OS/(C) A.md": "dấu mới", "QN OS/(C) B.md": "dấu cũ"}
