"""Bộ đề cho kênh chưng transcript (hạng mục 3 ticket Nhịp bảo trì đêm) — các
hàm thuần: bóc JSON từ output model, biến bài học thành instinct ứng viên,
chọn phiên cần xử lý (cache + trần), và đề bài hai tầng lọc/chưng."""

import sys
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from llmops.distill_transcript import (CONFIDENCE_TRANSCRIPT, instinct_variant, extract_json,
                                     pick_sessions_to_process, prompt_for_distill, prompt_for_filter)

NOW = datetime(2026, 8, 2, 2, 30)

PHIEN = {
    "session_full": "abc-123", "session": "abc12345",
    "turns": [
        {"seq": 1, "prompt": "sửa artifact D thêm hệ mới", "wrote": ["(C) D.md"],
         "violations": [{"kind": "tra trước khi viết", "detail": "thiếu tra D"}]},
        {"seq": 2, "prompt": "chạy lint lại", "wrote": [], "violations": []},
    ],
}


# ---------------------------------------------------------------- bóc JSON

def test_boc_json_tran():
    assert extract_json('{"worthwhile": true}') == {"worthwhile": True}


def test_boc_json_trong_fence_va_van_ban_thua():
    out = 'Đây là kết quả:\n```json\n{"lesson": [{"content": "x", "trace": "y"}]}\n```\nxong'
    assert extract_json(out) == {"lesson": [{"content": "x", "trace": "y"}]}


def test_boc_json_hong_tra_none():
    assert extract_json("không phải json") is None


# ------------------------------------------------------------ biến instinct

def test_bien_instinct_du_truong_va_nguon_goc_tra_nguoc_duoc():
    ra = instinct_variant([{"content": "Trước khi sửa artifact D phải tra danh mục hệ",
                         "trace": "lượt 1 thiếu tra D"}], "abc12345", NOW)
    assert len(ra) == 1
    i = ra[0]
    assert i["source"] == "transcript"
    assert i["confidence"] == CONFIDENCE_TRANSCRIPT
    assert i["status"] == "alive"
    assert "abc12345" in i["trace"] and "2026-08-02" in i["trace"]
    assert len(i["id"]) == 8


def test_bien_instinct_bo_bai_hoc_rong_hoac_qua_ngan():
    ra = instinct_variant([{"content": "ngắn", "trace": "x"}, {"content": "", "trace": "y"}],
                       "abc12345", NOW)
    assert ra == []


# ----------------------------------------------------- chọn phiên + trần

def test_chon_phien_bo_phien_da_xu_ly_du_luot():
    cache = {"abc-123": {"n": 2, "worthwhile": False}}
    assert pick_sessions_to_process([PHIEN], cache, cap=5) == []


def test_chon_phien_lay_lai_khi_co_luot_moi():
    cache = {"abc-123": {"n": 1, "worthwhile": False}}
    assert pick_sessions_to_process([PHIEN], cache, cap=5) == [PHIEN]


def test_chon_phien_ton_trong_tran():
    nhieu = [dict(PHIEN, phien_full=f"p-{i}") for i in range(9)]
    assert len(pick_sessions_to_process(nhieu, {}, cap=3)) == 3


# ---------------------------------------------------------------- đề bài

def test_de_bai_loc_ngan_va_co_prompt():
    db = prompt_for_filter(PHIEN)
    assert "sửa artifact D" in db and "worthwhile" in db
    assert len(db) < 4000


def test_de_bai_chung_giau_hon_co_violations():
    db = prompt_for_distill(PHIEN)
    assert "sửa artifact D" in db and "tra trước khi viết" in db and "lesson" in db
