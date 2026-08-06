"""Bộ đề cho llmops/session_recap.py — cache theo (phiên, số lượt), không gọi LLM thật."""
import json

import pytest

from llmops import session_recap


def _session(pid: str, n_turns: int, prompt: str = "làm việc A") -> dict:
    return {
        "id8": pid[:8],
        "turns": [
            {"session_full": pid, "seq": i + 1, "prompt": prompt,
             "wrote": ["a.md"], "o": {"agent": [{"n": "trả lời", "c": "xong bước " + str(i + 1)}]}}
            for i in range(n_turns)
        ],
    }


@pytest.fixture
def cache_file(tmp_path, monkeypatch):
    f = tmp_path / "session-recap.json"
    monkeypatch.setattr(session_recap, "RECAP_FILE", f)
    monkeypatch.setattr(session_recap, "TRACES_DIR", tmp_path)
    return f


def test_sinh_moi_va_ghi_cache(cache_file):
    s = _session("p1-full", 3)
    session_recap.load_recaps([s], call_fn=lambda de: "recap p1")
    assert s["recap"] == "recap p1"
    cache = json.loads(cache_file.read_text(encoding="utf-8"))
    assert cache["p1-full"] == {"n": 3, "recap": "recap p1"}


def test_trung_cache_khong_goi_lai(cache_file):
    cache_file.write_text(json.dumps({"p1-full": {"n": 3, "recap": "bản cũ"}}), encoding="utf-8")
    call_count = []
    s = _session("p1-full", 3)
    session_recap.load_recaps([s], call_fn=lambda de: call_count.append(de) or "mới")
    assert s["recap"] == "bản cũ" and call_count == []


def test_co_luot_moi_thi_sinh_lai(cache_file):
    cache_file.write_text(json.dumps({"p1-full": {"n": 3, "recap": "bản cũ"}}), encoding="utf-8")
    s = _session("p1-full", 5)
    session_recap.load_recaps([s], call_fn=lambda de: "bản mới")
    assert s["recap"] == "bản mới"
    assert json.loads(cache_file.read_text(encoding="utf-8"))["p1-full"]["n"] == 5


def test_llm_loi_giu_ban_cu(cache_file):
    cache_file.write_text(json.dumps({"p1-full": {"n": 3, "recap": "bản cũ"}}), encoding="utf-8")
    s = _session("p1-full", 5)
    session_recap.load_recaps([s], call_fn=lambda de: None)
    assert s["recap"] == "bản cũ"  # hiển thị tạm bản cũ
    assert json.loads(cache_file.read_text(encoding="utf-8"))["p1-full"]["n"] == 3  # cache giữ nguyên, lần sau thử lại


def test_tat_sinh_bang_env(cache_file, monkeypatch):
    monkeypatch.setenv("QNOS_RECAP", "0")
    call_count = []
    s = _session("p1-full", 2)
    session_recap.load_recaps([s], call_fn=lambda de: call_count.append(de) or "x")
    assert call_count == [] and s["recap"] == ""


def test_de_bai_co_lenh_file_va_cau_chot():
    s = _session("p1-full", 2, prompt="sửa slide 20")
    de = session_recap._prompt_of(s["turns"])
    assert "sửa slide 20" in de and "a.md" in de and "xong bước 2" in de
