#!/usr/bin/env python3
"""Tính cửa sổ quét chung cho mọi nguồn của track-signals và dịch config thành tham số chạy.

Luật (chép từ Stage 1 của bản văn xuôi): since = state.last_run; chưa có state thì
lấy newer_than trong config.email.query. Mọi nguồn dùng CHUNG một mốc. Trần email
= max_per_day × số ngày cửa sổ, không quá max_cap. Hotlist Telegram coi là cũ khi
computed_at quá refresh_days.

Chạy bằng Python có PyYAML (venv của skill):
  compute_window.py --config config.yaml --state ~/.config/qnos/track-signals/.state.json [--now ISO]
In một JSON ra stdout; nút sau đọc JSON này, không đọc lại config.
"""
from __future__ import annotations

import argparse
import json
import math
import os
import re
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

import yaml

def _log_step(run_id: str | None, node: str, status: str, note: str | None = None) -> None:
    """Tự ghi vết nút của chính script này khi được truyền --run, để dấu thời gian là thật."""
    if not run_id:
        return
    try:
        sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "write-document" / "scripts"))
        from skill_run_log import append  # noqa: WPS433
        append({"ts": datetime.now().astimezone().isoformat(timespec="seconds"), "event": "step",
                "run_id": run_id, "node": node, "status": status, "branch": None, "note": note})
    except Exception as exc:  # không để lỗi ghi vết làm hỏng việc chính
        print(f"{Path(__file__).name}: không ghi được vết: {exc}", file=sys.stderr)


MONTH_EN = ["January", "February", "March", "April", "May", "June", "July",
            "August", "September", "October", "November", "December"]


def _expand(p: str | None) -> str | None:
    return os.path.expandvars(os.path.expanduser(p)) if p else p


def _parse_iso(s: str) -> datetime:
    d = datetime.fromisoformat(s)
    return d if d.tzinfo else d.replace(tzinfo=timezone.utc).astimezone()


def newer_than_days(query: str | None) -> int:
    m = re.search(r"newer_than:(\d+)d", query or "")
    return int(m.group(1)) if m else 2


def compute(config: dict, state: dict | None, now: datetime) -> dict:
    email = config.get("sources", {}).get("email", {}) or {}
    tele = config.get("sources", {}).get("telegram", {}) or {}
    meeting = config.get("sources", {}).get("meeting", {}) or {}
    jira = config.get("sources", {}).get("jira", {}) or {}

    if state and state.get("last_run"):
        since = _parse_iso(state["last_run"])
        since_source = "state.last_run"
    else:
        since = now - timedelta(days=newer_than_days(email.get("query")))
        since_source = "config.email.query"
    window_days = max(1, math.ceil((now - since).total_seconds() / 86400))

    email_max = min(int(email.get("max_per_day", 50)) * window_days, int(email.get("max_cap", 150)))

    hot = tele.get("hotlist", {}) or {}
    computed_at = (state or {}).get("hotlist", {}).get("computed_at") if state else None
    if computed_at:
        hotlist_stale = (now - _parse_iso(computed_at)) > timedelta(days=int(hot.get("refresh_days", 7)))
    else:
        hotlist_stale = True

    out_cfg = config.get("output", {}) or {}
    date = now.strftime("%Y-%m-%d")
    out_path = (out_cfg.get("path", "") .replace("{YYYY}", now.strftime("%Y"))
                .replace("{MM MonthName}", f"{now.strftime('%m')} {MONTH_EN[now.month - 1]}"))
    out_file = out_cfg.get("filename", "(C) {date} — Signal Brief.md").replace("{date}", date)

    return {
        "now": now.isoformat(timespec="seconds"),
        "date": date,
        "since": since.isoformat(timespec="seconds"),
        "since_source": since_source,
        "window_days": window_days,
        "email": {"enabled": bool(email.get("enabled")), "runner": _expand(email.get("runner")),
                  "fetch_script": _expand(email.get("fetch_script")), "max": email_max},
        "telegram": {"enabled": bool(tele.get("enabled")), "runner": tele.get("runner"),
                     "skill_dir": _expand(tele.get("skill_dir")), "days": window_days,
                     "max_groups": int(tele.get("max_groups", 15)),
                     "per_chat_limit": int(tele.get("per_chat_limit", 300)),
                     "hotlist_size": int(hot.get("size", 20)),
                     "hotlist_lookback_days": int(hot.get("lookback_days", 30)),
                     "hotlist_stale": hotlist_stale,
                     "exclude_chats": list(tele.get("exclude_chats", []) or [])},
        "meeting": {"enabled": bool(meeting.get("enabled")), "path": meeting.get("path"),
                    "max": int(meeting.get("max", 15))},
        "jira": {"enabled": bool(jira.get("enabled"))},
        "triage_threshold": (config.get("triage", {}) or {}).get("threshold", "fyi"),
        "enrich_only_tiers": list((config.get("enrich", {}) or {}).get("only_tiers", [])),
        "carry_over_max_age_days": int((config.get("carry_over", {}) or {}).get("max_age_days", 14)),
        "output": {"path": out_path, "filename": out_file},
        "state_file": _expand((config.get("state", {}) or {}).get("file")),
    }


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--config", required=True)
    ap.add_argument("--state", help="đường dẫn .state.json; thiếu hoặc không tồn tại thì dùng config")
    ap.add_argument("--now", help="ISO 8601, mặc định giờ hiện tại (dùng khi kiểm thử)")
    ap.add_argument("--run", help="mã lần chạy từ skill_run_log.py start; có thì script tự ghi vết nút compute-window")
    args = ap.parse_args(argv)
    try:
        config = yaml.safe_load(Path(args.config).read_text(encoding="utf-8")) or {}
    except (OSError, yaml.YAMLError) as exc:
        print(f"compute_window: không đọc được config: {exc}", file=sys.stderr)
        _log_step(args.run, "compute-window", "fail", str(exc))
        return 1
    state = None
    state_path = _expand(args.state) or _expand((config.get("state", {}) or {}).get("file"))
    if state_path and Path(state_path).exists():
        try:
            state = json.loads(Path(state_path).read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as exc:
            print(f"compute_window: state hỏng, dùng config: {exc}", file=sys.stderr)
    now = _parse_iso(args.now) if args.now else datetime.now().astimezone()
    print(json.dumps(compute(config, state, now), ensure_ascii=False, indent=2))
    _log_step(args.run, "compute-window", "ok")
    return 0


if __name__ == "__main__":
    sys.exit(main())
