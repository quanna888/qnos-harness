"""Bộ đề cho máy dò điểm mù (hạng mục 4 ticket Nhịp bảo trì đêm) — ba máy dò
tất định trên hàm thuần, và hàng rào «cấm dòng mơ hồ»: mỗi dòng điểm mù phải
mang tên file cụ thể."""

import sys
from datetime import datetime, timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from llmops.blind_spots import (NGUONG_SO_SONG_NGAY, la_so_song, tim_nhan_treo,
                            tim_wikilink, wikilink_gay)

NOW = datetime(2026, 8, 2)


# ------------------------------------------------------- dò 1: sổ sống cũ

def test_nhan_dien_so_song_qua_frontmatter():
    assert la_so_song('---\nloai: so-song\nstatus: đã chốt\n---\nthân') is True
    assert la_so_song('---\nloai: "so-song"\n---\nthân') is True
    assert la_so_song('---\nloai: bao-cao\n---\nthân') is False
    assert la_so_song('không frontmatter') is False


def test_nguong_so_song_hop_ly():
    assert 7 <= NGUONG_SO_SONG_NGAY <= 90


# ------------------------------------------------------- dò 2: nhãn treo

def test_tim_nhan_treo_bat_todo_fixme():
    text = "mở đầu\n- TODO: bổ sung nguồn\ncâu thường\nFIXME chỗ này sai\n"
    hits = tim_nhan_treo(text)
    assert len(hits) == 2
    assert hits[0][0] == 2 and "TODO" in hits[0][1]


def test_tim_nhan_treo_khong_bat_chu_thuong_giua_tu():
    assert tim_nhan_treo("máy autodone chạy tốt, fixmeup là tên hàm") == []


# ------------------------------------------------------- dò 3: wikilink gãy

def test_tim_wikilink_bo_heading_va_alias():
    text = "xem [[GOALS]] và [[(C) D — Applications Map#Trụ 3]] cùng [[entity-names|tên]]"
    assert tim_wikilink(text) == ["GOALS", "(C) D — Applications Map", "entity-names"]


def test_tim_wikilink_pipe_escape_trong_bang():
    text = "| ô bảng [[ADR/ADR-011 — Tách bản đồ\\|ADR-011]] |"
    assert tim_wikilink(text) == ["ADR/ADR-011 — Tách bản đồ"]


def test_wikilink_gay_so_voi_kho_ten():
    stems = {"GOALS", "entity-names"}
    assert wikilink_gay(["GOALS", "khong-ton-tai", "entity-names"], stems) == ["khong-ton-tai"]


def test_wikilink_gay_chuan_hoa_duong_dan_va_duoi_md():
    stems = {"(C) Mô hình unit-economics", "deck.pptx"}
    assert wikilink_gay(["../03 System/(C) Mô hình unit-economics.md"], stems) == []
    assert wikilink_gay(["deck.pptx"], stems) == []
    assert wikilink_gay(["../x/khong-co.md"], stems) == ["../x/khong-co.md"]


# ------------------------------------- hàng rào: cấm dòng mơ hồ không tên file

def test_moi_dong_diem_mu_mang_ten_nguon_cu_the():
    from llmops.blind_spots import dong_diem_mu
    dong = dong_diem_mu("so-song-cu", "(C) Sổ nhu cầu.md", "43 ngày không cập nhật")
    assert "(C) Sổ nhu cầu.md" in dong and "43 ngày" in dong
    try:
        dong_diem_mu("so-song-cu", "", "mơ hồ không tên file")
        assert False, "phải từ chối dòng không tên nguồn"
    except ValueError:
        pass
