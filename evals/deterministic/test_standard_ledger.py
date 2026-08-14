"""Bộ đề cho sổ dấu chuẩn (hạng mục 2 ticket Hai máy dò cấp kho) — dấu đổi khi
một trong hai file nguồn đổi, sổ đọc/ghi được, và máy dò báo đúng file lệch dấu."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

import json
from datetime import datetime

import pytest

from llmops.standard_ledger import (drift_of, hash_of, ledger_row, read_ledger,
                                    read_ledger_rows, write_ledger_rows)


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
    write_ledger_rows(p, {"a.md": {"stamp": "aaa", "at": "2026-08-04T00:00:00"},
                          "b.md": {"stamp": "bbb", "at": "2026-08-04T00:00:00"}})
    assert read_ledger(p) == {"a.md": "aaa", "b.md": "bbb"}


def test_ghi_so_giu_at_rieng_tung_dong(tmp_path):
    """Mỗi dòng giữ ngày đóng dấu của riêng nó qua một vòng đọc rồi ghi.

    Ca hồi quy: bản cũ nhận MỘT tham số `at` rồi gán cho mọi dòng, còn máy đọc
    thì bỏ luôn cột đó — nên mỗi lần ghi lại sổ, ngày đóng dấu của file cũ bị
    viết đè thành hôm nay. Câu hỏi «file này được đọc lại lần cuối khi nào»
    thành không trả lời được dù sổ có cột ngày.
    """
    p = tmp_path / "standard-ledger.jsonl"
    write_ledger_rows(p, {"a.md": {"stamp": "aaa", "at": "2026-08-01T00:00:00"},
                          "b.md": {"stamp": "bbb", "at": "2026-08-14T00:00:00"}})
    rows = read_ledger_rows(p)
    assert rows["a.md"]["at"] == "2026-08-01T00:00:00"
    assert rows["b.md"]["at"] == "2026-08-14T00:00:00"

    write_ledger_rows(p, rows)
    assert read_ledger_rows(p) == rows


def test_doc_so_dong_thieu_cot_at_van_doc_duoc(tmp_path):
    """Sổ cũ ghi trước đợt sửa này vẫn đọc được, cột ngày để rỗng."""
    p = tmp_path / "standard-ledger.jsonl"
    p.write_text(json.dumps({"file": "a.md", "stamp": "aaa"}) + "\n", encoding="utf-8")
    assert read_ledger_rows(p) == {"a.md": {"stamp": "aaa", "at": ""}}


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
    write_ledger_rows(p, {"QN OS/(C) A.md": {"stamp": "dấu cũ", "at": "2026-08-01T00:00:00"}})
    monkeypatch.setattr(dc, "LEDGER_FILE", p)
    monkeypatch.setattr(dc, "current_stamp", lambda: "dấu mới")
    monkeypatch.setattr(dc, "_candidates", lambda: [])

    count = dc.seed()
    assert read_ledger(p) == {"QN OS/(C) A.md": "dấu cũ"}
    assert count["new"] == 0


def test_gieo_khong_doi_ngay_dong_dau_cua_file_da_co(tmp_path, monkeypatch):
    """Ca hồi quy: gieo mỗi đêm không được viết đè ngày đóng dấu của file cũ.

    Ngày đó là bằng chứng «lần cuối người đọc lại file này», ghi đè thành hôm
    nay là mất bằng chứng mà không ai thấy.
    """
    from llmops import standard_ledger as dc

    p = tmp_path / "standard-ledger.jsonl"
    write_ledger_rows(p, {"QN OS/(C) A.md": {"stamp": "dấu cũ", "at": "2026-08-01T00:00:00"}})
    monkeypatch.setattr(dc, "LEDGER_FILE", p)
    monkeypatch.setattr(dc, "current_stamp", lambda: "dấu mới")
    monkeypatch.setattr(dc, "_candidates", lambda: [])

    dc.seed(now=datetime(2026, 8, 14, 3, 0, 0))
    assert read_ledger_rows(p)["QN OS/(C) A.md"]["at"] == "2026-08-01T00:00:00"


def test_mark_tat_ca_chi_doi_dau_khong_them_file(tmp_path, monkeypatch):
    """Đường thoát cho thay đổi thuần hình thức: đóng dấu lại mọi file đang trong
    sổ, không nạp thêm file nào — người quyết «thay đổi này không đòi đọc lại»."""
    from llmops import standard_ledger as dc

    p = tmp_path / "standard-ledger.jsonl"
    write_ledger_rows(p, {"QN OS/(C) A.md": {"stamp": "cũ", "at": "2026-08-01T00:00:00"},
                          "QN OS/(C) B.md": {"stamp": "cũ", "at": "2026-08-01T00:00:00"}})
    monkeypatch.setattr(dc, "LEDGER_FILE", p)
    monkeypatch.setattr(dc, "EVENTS_FILE", tmp_path / "standard-ledger-events.jsonl")
    monkeypatch.setattr(dc, "current_stamp", lambda: "mới")

    count = dc.mark_all("sửa wikilink, không đụng tám luật nền")
    assert count == 2
    assert read_ledger(p) == {"QN OS/(C) A.md": "mới", "QN OS/(C) B.md": "mới"}
    assert drift_of(read_ledger(p), "mới") == []


def test_mark_tat_ca_thieu_ly_do_thi_tu_choi(tmp_path, monkeypatch):
    """Đóng dấu lại toàn sổ là tuyên bố miễn đọc lại — không cho tuyên bố trống."""
    from llmops import standard_ledger as dc

    p = tmp_path / "standard-ledger.jsonl"
    write_ledger_rows(p, {"QN OS/(C) A.md": {"stamp": "cũ", "at": "2026-08-01T00:00:00"}})
    monkeypatch.setattr(dc, "LEDGER_FILE", p)
    monkeypatch.setattr(dc, "EVENTS_FILE", tmp_path / "standard-ledger-events.jsonl")
    monkeypatch.setattr(dc, "current_stamp", lambda: "mới")

    for thieu in ("", "   ", None):
        with pytest.raises(ValueError):
            dc.mark_all(thieu)
    assert read_ledger(p) == {"QN OS/(C) A.md": "cũ"}, "từ chối thì sổ phải nguyên vẹn"


def test_mark_tat_ca_ghi_su_kien_thu_hoi(tmp_path, monkeypatch):
    """Miễn đọc lại bao nhiêu file, vì lý do gì, phải còn dấu vết sau này đọc được."""
    from llmops import standard_ledger as dc

    p = tmp_path / "standard-ledger.jsonl"
    su_kien = tmp_path / "standard-ledger-events.jsonl"
    write_ledger_rows(p, {"QN OS/(C) A.md": {"stamp": "cũ", "at": "2026-08-01T00:00:00"},
                          "QN OS/(C) B.md": {"stamp": "mới", "at": "2026-08-10T00:00:00"}})
    monkeypatch.setattr(dc, "LEDGER_FILE", p)
    monkeypatch.setattr(dc, "EVENTS_FILE", su_kien)
    monkeypatch.setattr(dc, "current_stamp", lambda: "mới")

    dc.mark_all("thêm ví dụ vào bản chuẩn", now=datetime(2026, 8, 14, 9, 30, 0))
    dong = [json.loads(x) for x in su_kien.read_text(encoding="utf-8").splitlines() if x.strip()]
    assert len(dong) == 1
    assert dong[0] == {"at": "2026-08-14T09:30:00", "action": "mark_all",
                       "to_stamp": "mới", "files": 2, "drifted": 1,
                       "reason": "thêm ví dụ vào bản chuẩn"}


def test_su_kien_ghi_boi_khong_de_len_dong_cu(tmp_path, monkeypatch):
    """Sổ sự kiện chỉ bồi thêm — lần thu hồi trước không bị lần sau xóa."""
    from llmops import standard_ledger as dc

    p = tmp_path / "standard-ledger.jsonl"
    su_kien = tmp_path / "standard-ledger-events.jsonl"
    write_ledger_rows(p, {"QN OS/(C) A.md": {"stamp": "cũ", "at": "2026-08-01T00:00:00"}})
    monkeypatch.setattr(dc, "LEDGER_FILE", p)
    monkeypatch.setattr(dc, "EVENTS_FILE", su_kien)
    monkeypatch.setattr(dc, "current_stamp", lambda: "mới")

    dc.mark_all("lần một", now=datetime(2026, 8, 14, 9, 0, 0))
    dc.mark_all("lần hai", now=datetime(2026, 8, 14, 10, 0, 0))
    ly_do = [json.loads(x)["reason"]
             for x in su_kien.read_text(encoding="utf-8").splitlines() if x.strip()]
    assert ly_do == ["lần một", "lần hai"]


def test_mark_tat_ca_giu_ngay_cua_file_dang_dung_dau(tmp_path, monkeypatch):
    """File đã đúng dấu hiện hành thì không đổi gì, kể cả ngày đóng dấu."""
    from llmops import standard_ledger as dc

    p = tmp_path / "standard-ledger.jsonl"
    write_ledger_rows(p, {"QN OS/(C) A.md": {"stamp": "cũ", "at": "2026-08-01T00:00:00"},
                          "QN OS/(C) B.md": {"stamp": "mới", "at": "2026-08-10T00:00:00"}})
    monkeypatch.setattr(dc, "LEDGER_FILE", p)
    monkeypatch.setattr(dc, "EVENTS_FILE", tmp_path / "standard-ledger-events.jsonl")
    monkeypatch.setattr(dc, "current_stamp", lambda: "mới")

    dc.mark_all("đổi hình thức", now=datetime(2026, 8, 14, 9, 30, 0))
    rows = read_ledger_rows(p)
    assert rows["QN OS/(C) B.md"]["at"] == "2026-08-10T00:00:00"
    assert rows["QN OS/(C) A.md"]["at"] == "2026-08-14T09:30:00"


def test_mark_tat_ca_so_rong_thi_khong_lam_gi(tmp_path, monkeypatch):
    from llmops import standard_ledger as dc

    p = tmp_path / "standard-ledger.jsonl"
    su_kien = tmp_path / "standard-ledger-events.jsonl"
    monkeypatch.setattr(dc, "LEDGER_FILE", p)
    monkeypatch.setattr(dc, "EVENTS_FILE", su_kien)
    monkeypatch.setattr(dc, "current_stamp", lambda: "mới")
    assert dc.mark_all("sổ rỗng") == 0
    assert not su_kien.exists(), "không đổi gì thì không ghi sự kiện"


def test_mark_dong_dau_lai_mot_file(tmp_path, monkeypatch):
    from llmops import standard_ledger as dc

    p = tmp_path / "standard-ledger.jsonl"
    write_ledger_rows(p, {"QN OS/(C) A.md": {"stamp": "dấu cũ", "at": "2026-08-01T00:00:00"},
                          "QN OS/(C) B.md": {"stamp": "dấu cũ", "at": "2026-08-01T00:00:00"}})
    monkeypatch.setattr(dc, "LEDGER_FILE", p)
    monkeypatch.setattr(dc, "current_stamp", lambda: "dấu mới")

    dc.mark("QN OS/(C) A.md", now=datetime(2026, 8, 14, 9, 30, 0))
    assert read_ledger(p) == {"QN OS/(C) A.md": "dấu mới", "QN OS/(C) B.md": "dấu cũ"}
    rows = read_ledger_rows(p)
    assert rows["QN OS/(C) A.md"]["at"] == "2026-08-14T09:30:00"
    assert rows["QN OS/(C) B.md"]["at"] == "2026-08-01T00:00:00", \
        "đóng dấu một file không được đổi ngày của file khác"
