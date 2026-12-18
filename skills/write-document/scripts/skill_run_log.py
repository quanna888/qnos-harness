#!/usr/bin/env python3
"""Ghi vết một lần chạy skill dạng đồ thị theo từng nút (đợt A của thiết kế ba đồ thị).

Bản dùng chung của mọi skill dạng đồ thị: skill khác gọi ../write-document/scripts/skill_run_log.py,
không chép thêm bản riêng.

Mỗi sự kiện một dòng JSON, gom theo `run_id`; bộ nạp đồ thị ngữ cảnh đọc lại
và dựng MemoryRun / MemoryStep. File đích: `$QNOS_SKILL_RUNS` nếu đặt, mặc định
`~/Projects/qnos-harness/traces/skill-runs.jsonl` (traces/*.jsonl đã gitignore).
Đường dẫn mặc định ghi tuyệt đối, vì script này còn chạy từ bản vật hóa trong vault
(`QN OS/.claude/skills/write-document/`), nơi thư mục cha không phải repo harness.

Ba lệnh, đều chạy bằng Python thuần:
  start --skill <tên> [--session <id>] [--turn <số>]      -> in run_id ra stdout
  step  --run <run_id> --node <tên nút> --status ok|fail|skip [--branch <nhánh>] [--note <câu>]
  end   --run <run_id> --status ok|fail [--note <câu>]
"""
from __future__ import annotations

import argparse
import json
import os
import secrets
import sys
from datetime import datetime, timezone
from pathlib import Path

STATUSES = ("ok", "fail", "skip")


HARNESS_TRACES = Path.home() / "Projects" / "qnos-harness" / "traces"


def runs_file() -> Path:
    env = os.environ.get("QNOS_SKILL_RUNS")
    if env:
        return Path(env).expanduser()
    return HARNESS_TRACES / "skill-runs.jsonl"


def _now() -> str:
    return datetime.now(timezone.utc).astimezone().isoformat(timespec="seconds")


def append(record: dict, path: Path | None = None) -> None:
    path = path or runs_file()
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as fh:
        fh.write(json.dumps(record, ensure_ascii=False) + "\n")


def cmd_start(args: argparse.Namespace) -> int:
    run_id = f"{datetime.now().strftime('%Y%m%d-%H%M%S')}-{secrets.token_hex(2)}"
    append({"ts": _now(), "event": "start", "run_id": run_id, "skill": args.skill,
            "session": args.session or os.environ.get("CLAUDE_CODE_SESSION_ID"),
            "turn": args.turn})
    print(run_id)
    return 0


def cmd_step(args: argparse.Namespace) -> int:
    append({"ts": _now(), "event": "step", "run_id": args.run, "node": args.node,
            "status": args.status, "branch": args.branch, "note": args.note})
    return 0


def cmd_end(args: argparse.Namespace) -> int:
    append({"ts": _now(), "event": "end", "run_id": args.run, "status": args.status,
            "note": args.note})
    return 0


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("start")
    s.add_argument("--skill", required=True)
    s.add_argument("--session")
    s.add_argument("--turn", type=int)
    s.set_defaults(fn=cmd_start)
    st = sub.add_parser("step")
    st.add_argument("--run", required=True)
    st.add_argument("--node", required=True)
    st.add_argument("--status", required=True, choices=STATUSES)
    st.add_argument("--branch")
    st.add_argument("--note")
    st.set_defaults(fn=cmd_step)
    e = sub.add_parser("end")
    e.add_argument("--run", required=True)
    e.add_argument("--status", required=True, choices=("ok", "fail"))
    e.add_argument("--note")
    e.set_defaults(fn=cmd_end)
    return p


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        return args.fn(args)
    except OSError as exc:
        print(f"skill_run_log: không ghi được vết: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
