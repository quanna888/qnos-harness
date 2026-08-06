"""Bộ đề cho kênh chưng transcript (hạng mục 3 ticket Nhịp bảo trì đêm) — các
hàm thuần: bóc JSON từ output model, biến bài học thành instinct ứng viên,
chọn phiên cần xử lý (cache + trần), và đề bài hai tầng lọc/chưng."""

import sys
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from llmops.distill_transcript import (TIN_CAY_TRANSCRIPT, bien_instinct, boc_json,
                                     chon_phien_can_xu_ly, de_bai_chung, de_bai_loc)

NOW = datetime(2026, 8, 2, 2, 30)

PHIEN = {
    "phien_full": "abc-123", "phien": "abc12345",
    "luot": [
        {"stt": 1, "prompt": "sửa artifact D thêm hệ mới", "ghi": ["(C) D.md"],
         "vi_pham": [{"loai": "tra trước khi viết", "chi_tiet": "thiếu tra D"}]},
        {"stt": 2, "prompt": "chạy lint lại", "ghi": [], "vi_pham": []},
    ],
}


# ---------------------------------------------------------------- bóc JSON

def test_boc_json_tran():
    assert boc_json('{"dang_gia": true}') == {"dang_gia": True}


def test_boc_json_trong_fence_va_van_ban_thua():
    out = 'Đây là kết quả:\n```json\n{"bai_hoc": [{"noi_dung": "x", "vet": "y"}]}\n```\nxong'
    assert boc_json(out) == {"bai_hoc": [{"noi_dung": "x", "vet": "y"}]}


def test_boc_json_hong_tra_none():
    assert boc_json("không phải json") is None


# ------------------------------------------------------------ biến instinct

def test_bien_instinct_du_truong_va_nguon_goc_tra_nguoc_duoc():
    ra = bien_instinct([{"noi_dung": "Trước khi sửa artifact D phải tra danh mục hệ",
                         "vet": "lượt 1 thiếu tra D"}], "abc12345", NOW)
    assert len(ra) == 1
    i = ra[0]
    assert i["nguon"] == "transcript"
    assert i["tin_cay"] == TIN_CAY_TRANSCRIPT
    assert i["trang_thai"] == "song"
    assert "abc12345" in i["vet"] and "2026-08-02" in i["vet"]
    assert len(i["id"]) == 8


def test_bien_instinct_bo_bai_hoc_rong_hoac_qua_ngan():
    ra = bien_instinct([{"noi_dung": "ngắn", "vet": "x"}, {"noi_dung": "", "vet": "y"}],
                       "abc12345", NOW)
    assert ra == []


# ----------------------------------------------------- chọn phiên + trần

def test_chon_phien_bo_phien_da_xu_ly_du_luot():
    cache = {"abc-123": {"n": 2, "dang_gia": False}}
    assert chon_phien_can_xu_ly([PHIEN], cache, tran=5) == []


def test_chon_phien_lay_lai_khi_co_luot_moi():
    cache = {"abc-123": {"n": 1, "dang_gia": False}}
    assert chon_phien_can_xu_ly([PHIEN], cache, tran=5) == [PHIEN]


def test_chon_phien_ton_trong_tran():
    nhieu = [dict(PHIEN, phien_full=f"p-{i}") for i in range(9)]
    assert len(chon_phien_can_xu_ly(nhieu, {}, tran=3)) == 3


# ---------------------------------------------------------------- đề bài

def test_de_bai_loc_ngan_va_co_prompt():
    db = de_bai_loc(PHIEN)
    assert "sửa artifact D" in db and "dang_gia" in db
    assert len(db) < 4000


def test_de_bai_chung_giau_hon_co_vi_pham():
    db = de_bai_chung(PHIEN)
    assert "sửa artifact D" in db and "tra trước khi viết" in db and "bai_hoc" in db
