"""Bộ đề máy cho bốn script tất định của skill track-signals (bản AIP, đợt A thiết kế ba đồ thị).

Hàm thuần được nạp thẳng từ file script; không chạm Gmail, Telegram hay vault thật.
"""
from __future__ import annotations

import importlib.util
import json
import sys
from datetime import date, datetime, timezone, timedelta
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[2]
SCRIPTS = REPO / "skills" / "track-signals" / "scripts"


def _load(name: str):
    base = REPO / "skills" / "write-document" / "scripts" if name == "skill_run_log" else SCRIPTS
    spec = importlib.util.spec_from_file_location(name, base / f"{name}.py")
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


# ---------------------------------------------------------------- skill_run_log

def test_run_log_ghi_ba_su_kien_gom_theo_run_id(tmp_path, monkeypatch, capsys):
    monkeypatch.setenv("QNOS_SKILL_RUNS", str(tmp_path / "skill-runs.jsonl"))
    m = _load("skill_run_log")
    assert m.main(["start", "--skill", "track-signals", "--session", "s1", "--turn", "3"]) == 0
    run_id = capsys.readouterr().out.strip()
    assert run_id
    assert m.main(["step", "--run", run_id, "--node", "compute-window", "--status", "ok"]) == 0
    assert m.main(["step", "--run", run_id, "--node", "fetch-email", "--status", "skip", "--note", "thiếu token"]) == 0
    assert m.main(["end", "--run", run_id, "--status", "ok"]) == 0
    rows = [json.loads(l) for l in (tmp_path / "skill-runs.jsonl").read_text(encoding="utf-8").splitlines()]
    assert [r["event"] for r in rows] == ["start", "step", "step", "end"]
    assert {r["run_id"] for r in rows} == {run_id}
    assert rows[0]["skill"] == "track-signals" and rows[0]["turn"] == 3
    assert rows[2]["status"] == "skip" and rows[2]["note"] == "thiếu token"


def test_run_log_tu_choi_status_la(tmp_path, monkeypatch):
    monkeypatch.setenv("QNOS_SKILL_RUNS", str(tmp_path / "x.jsonl"))
    m = _load("skill_run_log")
    with pytest.raises(SystemExit):
        m.main(["step", "--run", "r", "--node", "n", "--status", "done"])


# ---------------------------------------------------------------- compute_window

CONFIG = {
    "sources": {
        "email": {"enabled": True, "runner": "$HOME/x/python", "fetch_script": "~/x/gmail_fetch.py",
                  "query": "newer_than:2d", "max_per_day": 50, "max_cap": 150},
        "meeting": {"enabled": True, "path": "00 Notes/05 Meeting note", "max": 15},
        "telegram": {"enabled": True, "runner": "/usr/bin/python3", "skill_dir": "~/.claude/skills/telegram-reader",
                     "days": 2, "max_groups": 15, "per_chat_limit": 300,
                     "hotlist": {"size": 20, "lookback_days": 30, "refresh_days": 7},
                     "exclude_chats": ["xã giao"]},
        "jira": {"enabled": False},
    },
    "triage": {"threshold": "fyi"},
    "enrich": {"only_tiers": ["action_required", "decision_needed"]},
    "carry_over": {"max_age_days": 14},
    "output": {"path": "01 Journals/{YYYY} Journals/{MM MonthName}", "filename": "(C) {date} — Signal Brief.md"},
    "state": {"file": "~/.config/qnos/track-signals/.state.json"},
}


def test_compute_window_tu_state_last_run():
    pytest.importorskip("yaml")
    m = _load("compute_window")
    now = datetime(2026, 11, 9, 8, 0, tzinfo=timezone(timedelta(hours=7)))
    state = {"last_run": "2026-11-06T10:15:00+07:00", "hotlist": {"computed_at": "2026-10-20T08:00:00+07:00"}}
    out = m.compute(CONFIG, state, now)
    assert out["since_source"] == "state.last_run"
    assert out["window_days"] == 3
    assert out["email"]["max"] == 150  # 50 × 3 chạm trần 150
    assert out["telegram"]["hotlist_stale"] is True  # 20 ngày > refresh 7
    assert out["output"]["path"] == "01 Journals/2026 Journals/11 November"
    assert out["output"]["filename"] == "(C) 2026-11-09 — Signal Brief.md"
    assert out["telegram"]["exclude_chats"] == ["xã giao"]
    assert "$HOME" not in out["email"]["runner"] and "~" not in out["telegram"]["skill_dir"]


def test_compute_window_khong_state_lay_config():
    pytest.importorskip("yaml")
    m = _load("compute_window")
    now = datetime(2026, 11, 9, 8, 0, tzinfo=timezone(timedelta(hours=7)))
    out = m.compute(CONFIG, None, now)
    assert out["since_source"] == "config.email.query"
    assert out["window_days"] == 2 and out["email"]["max"] == 100
    assert out["telegram"]["hotlist_stale"] is True
    assert out["jira"]["enabled"] is False


# ---------------------------------------------------------------- carry_over

def test_carry_over_phan_loai_moi_da_biet_dang_treo_qua_tuoi():
    m = _load("carry_over")
    state = {
        "surfaced_ids": ["email:a", "email:b", "tg:1:9"],
        "open_items": [
            {"id": "email:b", "title": "Treo mới", "first_seen": "2026-11-01", "status": "open", "tier": "action_required"},
            {"id": "tg:1:9", "title": "Treo lâu", "first_seen": "2026-10-01", "status": "open", "tier": "decision_needed"},
            {"id": "email:z", "title": "Đã xong", "first_seen": "2026-10-20", "status": "resolved"},
            {"id": "tg:keep", "title": "Giữ dù cũ", "first_seen": "2026-09-01", "status": "open",
             "tier": "action_required", "keep_reason": "chưa vá"},
        ],
    }
    signals = [{"id": "email:a"}, {"id": "email:b"}, {"id": "email:new"}, {"title": "không id"}]
    out = m.classify(signals, state, 14, date(2026, 11, 9))
    assert out["new"] == ["email:new"]
    assert out["dropped_seen"] == ["email:a"]
    assert out["seen_again_open"] == ["email:b"]
    assert [r["id"] for r in out["carry_over"]] == ["tg:keep", "email:b"]  # tuổi giảm dần
    assert out["carry_over"][0]["kept_past_age"] is True
    assert out["carry_over"][1]["age_days"] == 8 and out["carry_over"][1]["seen_again"] is True
    assert [r["id"] for r in out["expired_now"]] == ["tg:1:9"]
    assert out["counts"]["signals"] == 4


# ---------------------------------------------------------------- write_output

def test_write_output_ghi_moi_roi_noi_them_va_cap_nhat_state(tmp_path):
    m = _load("write_output")
    now1 = datetime(2026, 11, 9, 8, 0, tzinfo=timezone(timedelta(hours=7)))
    target = tmp_path / "brief.md"
    draft = "---\ntype: track-signals\n---\n# Brief\n\nnội dung\n"
    assert m.write_brief(target, draft, now1) is False
    assert target.read_text(encoding="utf-8") == draft
    assert m.write_brief(target, draft, now1.replace(hour=14)) is True
    text = target.read_text(encoding="utf-8")
    assert "## (cập nhật 14:00)" in text and text.count("type: track-signals") == 1

    state = {"surfaced_ids": ["email:a"],
             "open_items": [
                 {"id": "email:a", "title": "cũ", "first_seen": "2026-11-01", "status": "open", "tier": "fyi"},
                 {"id": "tg:old", "title": "đã xong trước", "first_seen": "2026-10-01", "status": "resolved",
                  "closed_at": "2026-11-06T10:15:00+07:00"},
                 {"id": "tg:legacy", "title": "xong không mốc", "first_seen": "2026-10-01", "status": "expired"},
             ],
             "hotlist": {"groups": [1]}}
    new_state = m.update_state(
        state, now=now1, brief_rel="01 Journals/x.md", surfaced=["email:a", "email:new"],
        open_items=[{"id": "email:a", "title": "cũ cập nhật", "tier": "action_required", "link": "u"},
                    {"id": "email:new", "title": "mới", "tier": "decision_needed", "link": "v", "source": "email"}],
        resolved=["email:a"], expired=[])
    assert new_state["last_run"] == now1.isoformat(timespec="seconds")
    assert new_state["surfaced_ids"] == ["email:a", "email:new"]
    by_id = {o["id"]: o for o in new_state["open_items"]}
    assert "tg:old" not in by_id  # đã giữ một chu kỳ, xóa
    assert by_id["tg:legacy"]["closed_at"] == now1.isoformat(timespec="seconds")  # bản ghi cũ giữ thêm một chu kỳ
    assert by_id["email:a"]["status"] == "resolved" and by_id["email:a"]["title"] == "cũ cập nhật"
    assert by_id["email:new"]["status"] == "open" and by_id["email:new"]["first_seen"] == "2026-11-09"
    assert new_state["hotlist"] == {"groups": [1]}  # không chạm hotlist
    assert state["surfaced_ids"] == ["email:a"]  # không đột biến đầu vào


def test_write_output_cli_ghi_file_va_state(tmp_path):
    m = _load("write_output")
    vault = tmp_path / "vault"
    state_file = tmp_path / "state.json"
    window = {"output": {"path": "01 Journals/2026 Journals/11 November", "filename": "(C) 2026-11-09 — Signal Brief.md"},
              "state_file": str(state_file)}
    (tmp_path / "window.json").write_text(json.dumps(window), encoding="utf-8")
    (tmp_path / "brief.md").write_text("# Brief\n", encoding="utf-8")
    (tmp_path / "surfaced.json").write_text(json.dumps(["email:1"]), encoding="utf-8")
    (tmp_path / "open.json").write_text(json.dumps([{"id": "email:1", "title": "t", "tier": "action_required"}]), encoding="utf-8")
    rc = m.main(["--brief", str(tmp_path / "brief.md"), "--window", str(tmp_path / "window.json"),
                 "--surfaced", str(tmp_path / "surfaced.json"), "--open-items", str(tmp_path / "open.json"),
                 "--vault", str(vault), "--now", "2026-11-09T08:00:00+07:00"])
    assert rc == 0
    assert (vault / "01 Journals/2026 Journals/11 November/(C) 2026-11-09 — Signal Brief.md").exists()
    st = json.loads(state_file.read_text(encoding="utf-8"))
    assert st["surfaced_ids"] == ["email:1"] and st["open_items"][0]["status"] == "open"
    assert st["last_brief"].endswith("Signal Brief.md")


def test_carry_over_tu_ghi_vet_khi_co_run(tmp_path, monkeypatch):
    monkeypatch.setenv("QNOS_SKILL_RUNS", str(tmp_path / "runs.jsonl"))
    m = _load("carry_over")
    (tmp_path / "sig.json").write_text("[]", encoding="utf-8")
    (tmp_path / "state.json").write_text(json.dumps({"surfaced_ids": [], "open_items": []}), encoding="utf-8")
    assert m.main(["--signals", str(tmp_path / "sig.json"), "--state", str(tmp_path / "state.json"), "--run", "r-test"]) == 0
    rows = [json.loads(l) for l in (tmp_path / "runs.jsonl").read_text(encoding="utf-8").splitlines()]
    assert rows and rows[-1]["event"] == "step" and rows[-1]["node"] == "carry-over" and rows[-1]["run_id"] == "r-test"
