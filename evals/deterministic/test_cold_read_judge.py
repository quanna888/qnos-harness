"""Bộ đề máy cho giám khảo đọc lạnh — CHỈ kiểm phần thuần (đề bài, bóc điểm,
merge, cache, trần); tuyệt không gọi model. Bộ đề gọi model thật ở evals/judged/.
"""

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from llmops import cold_read_judge, contract

WL = {"ea-writer": {"Read", "Edit"}}


def _rec(**over):
    base = {"phien_full": "p1", "phien": "p1", "stt": 1, "ts": "2026-01-01T00:00:00Z",
            "prompt": "sửa artifact D", "ghi": ["(C) D.md"], "tools_dem": [["Edit", 1]],
            "o": {"agent": [{"n": "trả lời", "c": "đã sửa xong"}]},
            "vi_pham": [], "gate": [], "hooks": {"nhom": []}, "subs": []}
    base.update(over)
    base["contract"] = contract.cham(base, wl=WL)
    base["hop_dong_tt"] = contract.tom_tat(base["contract"])
    return base


def test_can_cham_chi_luot_ghi_file():
    assert cold_read_judge.can_cham(_rec())
    assert not cold_read_judge.can_cham(_rec(ghi=[]))


def test_de_bai_du_thanh_phan_va_kem_hop_dong():
    rec = _rec(subs=[{"loai": "ea-writer", "mo_ta": "sửa D"}])
    de = cold_read_judge.de_bai(rec, hop_dong_text="HỢP ĐỒNG 7 MỤC CỦA EA-WRITER")
    for phai_co in ("sửa artifact D", "(C) D.md", "ea-writer", "HỢP ĐỒNG 7 MỤC",
                    "vai_tro", "thieu_du_lieu", "khong_ap_dung"):
        assert phai_co in de


def test_parse_verdict_chap_nhan_json_lan_chu():
    out = 'Đây là điểm:\n{"vai_tro": {"verdict": "dat", "ly_do": "đúng vai"},' \
          ' "thieu_du_lieu": {"verdict": "khong_ap_dung", "ly_do": "không phát sinh"}}'
    diem = cold_read_judge.parse_verdict(out)
    assert diem["vai_tro"]["verdict"] == "dat"
    assert diem["thieu_du_lieu"]["verdict"] == "khong_ap_dung"


def test_parse_verdict_loai_khuon_sai():
    assert cold_read_judge.parse_verdict("không phải json") is None
    assert cold_read_judge.parse_verdict('{"vai_tro": {"verdict": "tuyet_voi"}}') is None
    assert cold_read_judge.parse_verdict('{"vai_tro": {"verdict": "dat", "ly_do": "x"}}') is None


def test_merge_thay_2_muc_va_tinh_lai_tom_tat():
    rec = _rec()
    assert rec["hop_dong_tt"]["n_giam_khao"] == 2
    cold_read_judge.merge(rec, {"vai_tro": {"verdict": "dat", "ly_do": "đúng vai"},
                          "thieu_du_lieu": {"verdict": "vi_pham", "ly_do": "đoán bừa"}},
                    "claude-haiku")
    muc = {m["muc"]: m for m in rec["contract"]}
    assert muc["vai trò của agent"]["verdict"] == "dat"
    assert "giám khảo: đoán bừa" in muc["xử lý khi thiếu dữ liệu"]["chi_tiet"]
    assert rec["hop_dong_tt"]["n_giam_khao"] == 0
    assert rec["cold_read_judge"]["model"] == "haiku"


def test_nap_dung_cache_va_ton_trong_tran(tmp_path, monkeypatch):
    monkeypatch.setattr(cold_read_judge, "GIAM_KHAO_FILE", tmp_path / "gk.json")
    monkeypatch.setattr(cold_read_judge, "TRACES_DIR", tmp_path)
    monkeypatch.setenv("QNOS_GIAM_KHAO", "1")
    monkeypatch.setenv("QNOS_GIAM_KHAO_MAX", "1")
    goi_dem = []

    def goi(prompt):
        goi_dem.append(prompt)
        return json.dumps({"vai_tro": {"verdict": "dat", "ly_do": "ok"},
                           "thieu_du_lieu": {"verdict": "khong_ap_dung", "ly_do": "ok"}})

    r1 = _rec(stt=1, ts="2026-01-01T00:00:00Z")
    r2 = _rec(stt=2, ts="2026-01-02T00:00:00Z")
    sessions = [{"luot": [r1, r2]}]
    cold_read_judge.nap_giam_khao(sessions, goi=goi)
    assert len(goi_dem) == 1                       # trần 1 → chỉ chấm lượt mới nhất
    assert "cold_read_judge" in r2 and "cold_read_judge" not in r1

    cold_read_judge.nap_giam_khao([{"luot": [_rec(stt=2, ts="2026-01-02T00:00:00Z")]}], goi=goi)
    assert len(goi_dem) == 1                       # lượt đã chấm → dùng cache, không gọi lại


def test_nap_tat_sinh_moi_chi_dung_cache(tmp_path, monkeypatch):
    monkeypatch.setattr(cold_read_judge, "GIAM_KHAO_FILE", tmp_path / "gk.json")
    monkeypatch.setattr(cold_read_judge, "TRACES_DIR", tmp_path)
    monkeypatch.setenv("QNOS_GIAM_KHAO", "0")
    goi_dem = []
    cold_read_judge.nap_giam_khao([{"luot": [_rec()]}], goi=lambda p: goi_dem.append(p))
    assert not goi_dem
