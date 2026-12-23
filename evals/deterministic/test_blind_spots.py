"""Bộ đề cho máy dò điểm mù (hạng mục 4 ticket Nhịp bảo trì đêm) — ba máy dò
tất định trên hàm thuần, và hàng rào «cấm dòng mơ hồ»: mỗi dòng điểm mù phải
mang tên file cụ thể."""

import sys
from datetime import datetime, timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from llmops.blind_spots import (LIVING_DOC_STALE_DAYS, is_living_doc, find_dangling_labels,
                            find_wikilinks, broken_wikilinks)

NOW = datetime(2026, 8, 2)


# ------------------------------------------------------- dò 1: sổ sống cũ

def test_nhan_dien_so_song_qua_frontmatter():
    assert is_living_doc('---\nloai: so-song\nstatus: đã chốt\n---\nthân') is True
    assert is_living_doc('---\nloai: "so-song"\n---\nthân') is True
    assert is_living_doc('---\nloai: bao-cao\n---\nthân') is False
    assert is_living_doc('không frontmatter') is False


def test_so_song_da_dong_khong_con_phai_lon_dan():
    assert is_living_doc('---\nloai: so-song\nstatus: closed\n---\nthân') is False
    assert is_living_doc('---\nloai: "so-song"\nstatus: "closed"\n---\nthân') is False
    assert is_living_doc('---\nloai: so-song\nstatus: open\n---\nthân') is True


def test_nguong_so_song_hop_ly():
    assert 7 <= LIVING_DOC_STALE_DAYS <= 90


# ------------------------------------------------------- dò 2: nhãn treo

def test_tim_nhan_treo_bat_todo_fixme():
    text = "mở đầu\n- TODO: bổ sung nguồn\ncâu thường\nFIXME chỗ này sai\n"
    hits = find_dangling_labels(text)
    assert len(hits) == 2
    assert hits[0][0] == 2 and "TODO" in hits[0][1]


def test_tim_nhan_treo_khong_bat_chu_thuong_giua_tu():
    assert find_dangling_labels("máy autodone chạy tốt, fixmeup là tên hàm") == []


# ------------------------------------------------------- dò 3: wikilink gãy

def test_tim_wikilink_bo_heading_va_alias():
    text = "xem [[GOALS]] và [[(C) D — Applications Map#Trụ 3]] cùng [[entity-names|tên]]"
    assert find_wikilinks(text) == ["GOALS", "(C) D — Applications Map", "entity-names"]


def test_tim_wikilink_pipe_escape_trong_bang():
    text = "| ô bảng [[ADR/ADR-011 — Tách bản đồ\\|ADR-011]] |"
    assert find_wikilinks(text) == ["ADR/ADR-011 — Tách bản đồ"]


def test_wikilink_gay_so_voi_kho_ten():
    stems = {"GOALS", "entity-names"}
    assert broken_wikilinks(["GOALS", "khong-ton-tai", "entity-names"], stems) == ["khong-ton-tai"]


def test_wikilink_gay_chuan_hoa_duong_dan_va_duoi_md():
    stems = {"(C) Mô hình unit-economics", "deck.pptx"}
    assert broken_wikilinks(["../03 System/(C) Mô hình unit-economics.md"], stems) == []
    assert broken_wikilinks(["deck.pptx"], stems) == []
    assert broken_wikilinks(["../x/khong-co.md"], stems) == ["../x/khong-co.md"]


# ------------------------------------- hàng rào: cấm dòng mơ hồ không tên file

def test_moi_blind_spot_rows_mang_ten_nguon_cu_the():
    from llmops.blind_spots import blind_spot_rows
    line = blind_spot_rows("so-song-cu", "(C) Sổ nhu cầu.md", "43 ngày không cập nhật")
    assert "(C) Sổ nhu cầu.md" in line and "43 ngày" in line
    try:
        blind_spot_rows("so-song-cu", "", "mơ hồ không tên file")
        assert False, "phải từ chối dòng không tên nguồn"
    except ValueError:
        pass


# ------------------------------------------------- dò 7: nguồn đổi (phiếu nguồn)

from llmops.blind_spots import (URL_SOURCE_STALE_DAYS, parse_source_ticket,
                            is_url_source, source_newer, url_source_stale)


def test_boc_phieu_nguon_du_ba_truong():
    text = ('---\nobjective: "x"\nsources:\n'
            '  - "QN OS/07 EA Artifacts/(C) D — Applications Map.md"\n'
            '  - "https://docs.qoder.com"\n'
            'sources_checked: 2026-07-30\n'
            'intent_notes: "chưng cho người quyết adopt, không chép marketing"\n'
            '---\nthân')
    t = parse_source_ticket(text)
    assert t["sources"] == ["QN OS/07 EA Artifacts/(C) D — Applications Map.md",
                            "https://docs.qoder.com"]
    assert t["sources_checked"] == "2026-07-30"
    assert t["intent_notes"].startswith("chưng cho người quyết")


def test_file_khong_khai_sources_tra_none():
    assert parse_source_ticket('---\nobjective: "x"\n---\nthân') is None
    assert parse_source_ticket('không frontmatter') is None


def test_phan_loai_nguon_url_va_duong_dan():
    assert is_url_source("https://docs.qoder.com") is True
    assert is_url_source("http://example.com/a") is True
    assert is_url_source("QN OS/GOALS.md") is False
    assert is_url_source("~/Projects/qnos-harness") is False


def test_nguon_doi_khi_commit_nguon_moi_hon_lan_sua_cuoi():
    assert source_newer(200.0, 100.0) is True
    assert source_newer(100.0, 200.0) is False
    assert source_newer(100.0, 100.0) is False


def test_nguon_web_bao_theo_tuoi_moc_tra():
    now = datetime(2026, 8, 6)
    assert url_source_stale("2026-07-30", now, 90) is None
    assert url_source_stale("2026-04-01", now, 90) == 127
    assert url_source_stale("mốc hỏng", now, 90) is None
    assert 30 <= URL_SOURCE_STALE_DAYS <= 180


# --------------------------------- luật «mỗi dòng một sự kiện»: lệch dấu chuẩn

from llmops.blind_spots import INLINE_NAMES_CAP, stamp_drift_rows

LEDGER_HINT = "traces/standard-ledger.jsonl"


def test_lech_dau_it_file_thi_goi_ten_tung_file():
    rows = stamp_drift_rows(["(C) A.md", "(C) B.md"], "abc123", LEDGER_HINT)
    assert len(rows) == 2
    assert "(C) A.md" in rows[0] and "abc123" in rows[0]


def test_lech_dau_dong_file_thi_gop_thanh_mot_dong_mang_so_luong():
    files = [f"(C) {i}.md" for i in range(112)]
    rows = stamp_drift_rows(files, "16876d3c25e9", LEDGER_HINT)
    assert len(rows) == 1
    assert "112 file" in rows[0]
    assert "16876d3c25e9" in rows[0]
    assert LEDGER_HINT in rows[0]
    assert "llmops.standard_ledger" in rows[0]


def test_lech_dau_khong_file_thi_khong_co_dong_nao():
    assert stamp_drift_rows([], "abc123", LEDGER_HINT) == []


def test_nguong_goi_ten_tung_file_du_nho_de_khong_lan_bao_cao():
    assert 1 <= INLINE_NAMES_CAP <= 5


def test_moi_loai_diem_mu_co_nhan_tieng_viet():
    """Báo cáo sáng không in mã máy thô (luật cấm mã trong văn cho người đọc)."""
    from llmops.blind_spots import blind_spot_rows
    assert blind_spot_rows("can-cu-nhap-het-han", "`k`", "x").startswith("[căn cứ nháp quá hạn]")
