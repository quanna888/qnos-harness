"""Bộ gom vết — đọc bản ghi phiên Claude Code, đúc thành vết theo lượt việc.

Nguồn: transcript JSONL mà Claude Code tự ghi cho mỗi phiên (mọi tool call,
mọi file đọc/ghi đều nằm trong đó — sự kiện thật, không phải model tự khai).
Đầu ra: traces/luot-viec.jsonl — mỗi dòng một phiên, kèm kết quả chấm
của llmops.checks.

Chạy: python3 -m llmops.collector [--days 7]
"""

from __future__ import annotations

import argparse
import json
import time
from pathlib import Path

from llmops import checks
from llmops.config import (
    DEFAULT_DAYS,
    TRACE_FILE,
    TRACES_DIR,
    TRANSCRIPT_DIRS,
    WRITE_TOOLS,
)


def _iter_lines(path: Path):
    with open(path, encoding="utf-8", errors="replace") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            try:
                yield json.loads(line)
            except json.JSONDecodeError:
                continue


def _tool_event(ts: str, block: dict) -> dict | None:
    """Một tool call trong transcript → một sự kiện gọn cho bộ chấm."""
    name = block.get("name") or ""
    inp = block.get("input") or {}
    if not name:
        return None
    parts = []
    for key in ("file_path", "path", "pattern", "command", "skill", "notebook_path"):
        val = inp.get(key)
        if isinstance(val, str) and val:
            parts.append(val)
    event = {"ts": ts, "tool": name, "text": " | ".join(parts)}
    if name in WRITE_TOOLS and isinstance(inp.get("file_path"), str):
        event["file_path"] = inp["file_path"]
    return event


def extract_session(path: Path) -> dict:
    """Một file transcript → bản ghi phiên: meta + danh sách sự kiện tool."""
    events: list[dict] = []
    first_ts = last_ts = None
    first_prompt = ""
    n_user = 0
    n_sidechain = 0
    for row in _iter_lines(path):
        ts = row.get("timestamp") or ""
        if ts:
            first_ts = first_ts or ts
            last_ts = ts
        rtype = row.get("type")
        msg = row.get("message") or {}
        if rtype == "user":
            content = msg.get("content")
            if isinstance(content, str) and content and not content.startswith("<"):
                if "Caveat:" not in content:
                    n_user += 1
                    if not first_prompt:
                        first_prompt = " ".join(content.split())[:110]
        elif rtype == "assistant":
            if row.get("isSidechain"):
                n_sidechain += 1
            for block in msg.get("content") or []:
                if isinstance(block, dict) and block.get("type") == "tool_use":
                    event = _tool_event(ts, block)
                    if event:
                        events.append(event)
    return {
        "phien": path.stem,
        "nguon": path.parent.name,
        "bat_dau": first_ts,
        "ket_thuc": last_ts,
        "cau_lenh_user": n_user,
        "mo_ta": first_prompt,
        "su_kien": events,
    }


def collect(days: int = DEFAULT_DAYS) -> list[dict]:
    """Gom mọi phiên có hoạt động trong `days` ngày gần nhất, kèm kết quả chấm."""
    cutoff = time.time() - days * 86400
    records: list[dict] = []
    lint_cache: dict[str, dict] = {}
    for tdir in TRANSCRIPT_DIRS:
        if not tdir.is_dir():
            continue
        for path in sorted(tdir.glob("*.jsonl")):
            if path.stat().st_mtime < cutoff:
                continue
            record = extract_session(path)
            if not record["su_kien"] and record["cau_lenh_user"] == 0:
                continue
            checks.annotate(record, lint_cache)
            records.append(record)
    records.sort(key=lambda r: r.get("ket_thuc") or "", reverse=True)
    return records


def main() -> None:
    parser = argparse.ArgumentParser(description="Gom vết phiên Claude Code")
    parser.add_argument("--days", type=int, default=DEFAULT_DAYS)
    args = parser.parse_args()

    records = collect(args.days)
    TRACES_DIR.mkdir(exist_ok=True)
    with open(TRACE_FILE, "w", encoding="utf-8") as f:
        for record in records:
            slim = dict(record)
            slim["su_kien"] = len(record["su_kien"])
            f.write(json.dumps(slim, ensure_ascii=False) + "\n")

    n_viol = sum(len(r["vi_pham"]) for r in records)
    print(f"✓ {len(records)} phiên ({args.days} ngày) → {TRACE_FILE}")
    print(f"  vi phạm bắt được: {n_viol}")


if __name__ == "__main__":
    main()
