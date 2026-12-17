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
    base = {"session_full": "p1", "session": "p1", "seq": 1, "ts": "2026-01-01T00:00:00Z",
            "prompt": "sửa artifact D", "wrote": ["(C) D.md"], "tool_counts": [["Edit", 1]],
            "o": {"agent": [{"n": "trả lời", "c": "đã sửa xong"}]},
            "violations": [], "gate": [], "hooks": {"group": []}, "subs": []}
    base.update(over)
    base["contract"] = contract.score(base, wl=WL)
    base["contract_summary"] = contract.summarize(base["contract"])
    return base


def test_can_cham_chi_luot_ghi_file():
    assert cold_read_judge.needs_scoring(_rec())
    assert not cold_read_judge.needs_scoring(_rec(wrote=[]))


def test_de_bai_du_thanh_phan_va_kem_hop_dong():
    rec = _rec(subs=[{"kind": "ea-writer", "description": "sửa D"}])
    de = cold_read_judge.prompt_of(rec, contract_text_full="HỢP ĐỒNG 7 MỤC CỦA EA-WRITER")
    for phai_co in ("sửa artifact D", "(C) D.md", "ea-writer", "HỢP ĐỒNG 7 MỤC",
                    "role", "missing_data", "foundations", "not_applicable"):
        assert phai_co in de


def test_parse_verdict_chap_nhan_json_lan_chu():
    out = 'Đây là điểm:\n{"role": {"verdict": "pass", "reason": "đúng vai"},' \
          ' "missing_data": {"verdict": "not_applicable", "reason": "không phát sinh"}}'
    scores = cold_read_judge.parse_verdict(out)
    assert scores["role"]["verdict"] == "pass"
    assert scores["missing_data"]["verdict"] == "not_applicable"


def test_parse_verdict_loai_khuon_sai():
    assert cold_read_judge.parse_verdict("không phải json") is None
    assert cold_read_judge.parse_verdict('{"role": {"verdict": "tuyet_voi"}}') is None
    assert cold_read_judge.parse_verdict('{"role": {"verdict": "pass", "reason": "x"}}') is None
    # mục foundations có mặt nhưng verdict lạ → loại cả bản điểm
    assert cold_read_judge.parse_verdict(
        '{"role": {"verdict": "pass", "reason": "x"},'
        ' "missing_data": {"verdict": "pass", "reason": "x"},'
        ' "foundations": {"verdict": "trang_suc"}}') is None


def test_parse_verdict_nhan_du_3_muc():
    scores = cold_read_judge.parse_verdict(
        '{"role": {"verdict": "pass", "reason": "đúng vai"},'
        ' "missing_data": {"verdict": "not_applicable", "reason": "không phát sinh"},'
        ' "foundations": {"verdict": "violations", "reason": "viện Minto mà không áp phép thử"}}')
    assert scores["foundations"]["verdict"] == "violations"


def test_merge_thay_3_muc_va_tinh_lai_tom_tat():
    rec = _rec()
    assert rec["contract_summary"]["n_judged"] == 3
    cold_read_judge.merge(rec, {"role": {"verdict": "pass", "reason": "đúng vai"},
                          "missing_data": {"verdict": "violations", "reason": "đoán bừa"},
                          "foundations": {"verdict": "pass", "reason": "phép thử áp thật"}},
                    "claude-haiku")
    section = {m["section"]: m for m in rec["contract"]}
    assert section["vai trò của agent"]["verdict"] == "pass"
    assert "giám khảo: đoán bừa" in section["xử lý khi thiếu dữ liệu"]["detail"]
    assert section["căn cứ có phép thử"]["verdict"] == "pass"
    assert rec["contract_summary"]["n_judged"] == 0
    assert rec["cold_read_judge"]["model"] == "haiku"


def test_merge_diem_cu_trong_cache_thieu_muc_foundations_van_chay():
    rec = _rec()
    cold_read_judge.merge(rec, {"role": {"verdict": "pass", "reason": "đúng vai"},
                          "missing_data": {"verdict": "pass", "reason": "ok"}},
                    "claude-haiku")
    section = {m["section"]: m for m in rec["contract"]}
    assert section["căn cứ có phép thử"]["verdict"] == "pending_judge"
    assert rec["contract_summary"]["n_judged"] == 1


def test_nap_dung_cache_va_ton_trong_tran(tmp_path, monkeypatch):
    monkeypatch.setattr(cold_read_judge, "JUDGE_FILE", tmp_path / "gk.json")
    monkeypatch.setattr(cold_read_judge, "TRACES_DIR", tmp_path)
    monkeypatch.setenv("QNOS_JUDGE", "1")
    monkeypatch.setenv("QNOS_JUDGE_MAX", "1")
    call_count = []

    def call_fn(prompt):
        call_count.append(prompt)
        return json.dumps({"role": {"verdict": "pass", "reason": "ok"},
                           "missing_data": {"verdict": "not_applicable", "reason": "ok"}})

    r1 = _rec(seq=1, ts="2026-01-01T00:00:00Z")
    r2 = _rec(seq=2, ts="2026-01-02T00:00:00Z")
    sessions = [{"turns": [r1, r2]}]
    cold_read_judge.load_judgements(sessions, call_fn=call_fn)
    assert len(call_count) == 1                       # trần 1 → chỉ chấm lượt mới nhất
    assert "cold_read_judge" in r2 and "cold_read_judge" not in r1

    cold_read_judge.load_judgements([{"turns": [_rec(seq=2, ts="2026-01-02T00:00:00Z")]}], call_fn=call_fn)
    assert len(call_count) == 1                       # lượt đã chấm → dùng cache, không gọi lại


def test_nap_tat_sinh_moi_chi_dung_cache(tmp_path, monkeypatch):
    monkeypatch.setattr(cold_read_judge, "JUDGE_FILE", tmp_path / "gk.json")
    monkeypatch.setattr(cold_read_judge, "TRACES_DIR", tmp_path)
    monkeypatch.setenv("QNOS_JUDGE", "0")
    call_count = []
    cold_read_judge.load_judgements([{"turns": [_rec()]}], call_fn=lambda p: call_count.append(p))
    assert not call_count


def test_uu_tien_cham_luot_co_vien_can_cu(tmp_path, monkeypatch):
    monkeypatch.setattr(cold_read_judge, "JUDGE_FILE", tmp_path / "gk.json")
    monkeypatch.setattr(cold_read_judge, "TRACES_DIR", tmp_path)
    monkeypatch.setenv("QNOS_JUDGE", "1")
    monkeypatch.setenv("QNOS_JUDGE_MAX", "1")
    prompts = []

    def call_fn(prompt):
        prompts.append(prompt)
        return json.dumps({"role": {"verdict": "pass", "reason": "ok"},
                           "missing_data": {"verdict": "not_applicable", "reason": "ok"}})

    cu = _rec(seq=1, ts="2026-01-01T00:00:00Z",
              o={"agent": [{"n": "trả lời", "c": "xong.\n\n## Căn cứ\n\n| `poka-yoke` | x | y |"}]})
    moi = _rec(seq=2, ts="2026-01-02T00:00:00Z")
    cold_read_judge.load_judgements([{"turns": [cu, moi]}], call_fn=call_fn)
    assert "cold_read_judge" in cu and "cold_read_judge" not in moi


def test_nhan_ra_luot_vien_can_cu():
    assert cold_read_judge.cites_foundations(
        _rec(o={"agent": [{"n": "trả lời", "c": "## Căn cứ\n| `five-whys` |"}]}))
    assert not cold_read_judge.cites_foundations(_rec())
