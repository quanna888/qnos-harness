"""Bộ gom vết — đọc bản ghi phiên Claude Code, đúc thành vết theo lượt việc.

Nguồn: transcript JSONL mà Claude Code tự ghi cho mỗi phiên (mọi tool call,
mọi file đọc/ghi đều nằm trong đó — sự kiện thật, không phải model tự khai).
Một lần quét sinh cả hai thứ:
  - trường CHẤM cho llmops.checks (danh sách sự kiện + file đã ghi);
  - trường SƠ ĐỒ cho dashboard (model · tool hay dùng · số lượt · bộ nhớ nạp…).
Đầu ra: traces/luot-viec.jsonl — mỗi dòng một phiên.

Chạy: python3 -m llmops.collector [--days 7]
"""

from __future__ import annotations

import argparse
import json
import re
import time
from collections import Counter
from datetime import datetime
from pathlib import Path

from llmops import checks
from llmops.config import (
    DEFAULT_DAYS,
    SKIP_CMDS,
    TRACE_FILE,
    TRACES_DIR,
    TRANSCRIPT_DIRS,
    WRITE_TOOLS,
)

_CMD_RE = re.compile(r"<command-name>/?([^<]+)</command-name>")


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


def _fmt_tokens(n: int) -> str:
    if n >= 1_000_000:
        return f"{n / 1_000_000:.1f}M"
    if n >= 1_000:
        return f"{n / 1_000:.0f}k"
    return str(n)


def _minutes(first_ts: str | None, last_ts: str | None) -> int:
    try:
        t0 = datetime.fromisoformat((first_ts or "").replace("Z", "+00:00"))
        t1 = datetime.fromisoformat((last_ts or "").replace("Z", "+00:00"))
        return max(0, int((t1 - t0).total_seconds() // 60))
    except ValueError:
        return 0


def extract_session(path: Path) -> dict:
    """Một file transcript → bản ghi phiên: meta + sự kiện tool + trường sơ đồ."""
    events: list[dict] = []
    first_ts = last_ts = None
    first_prompt = ""
    n_user = n_think = n_reply = n_compact = 0
    mem_recall = mem_write = 0
    tokens_out = 0
    models: Counter = Counter()
    tools: Counter = Counter()
    skills: list[str] = []
    read_files: set[str] = set()
    prompts: list[str] = []   # log data: câu lệnh Giám đốc gõ
    replies: list[str] = []   # log data: dòng đầu mỗi lần trả lời
    tools_detail: list[dict] = []  # log data: {t: tool, x: nhãn, p: đường dẫn file để trỏ tới}

    for row in _iter_lines(path):
        ts = row.get("timestamp") or ""
        if ts:
            first_ts = first_ts or ts
            last_ts = ts
        rtype = row.get("type")
        msg = row.get("message") or {}
        content = msg.get("content")

        if rtype == "user":
            if isinstance(content, str):
                if content.startswith("<") or "Caveat:" in content:
                    mem_recall += content.count("Recalled memories")
                    n_compact += content.count("Compacted")
                    for cmd in _CMD_RE.findall(content):
                        if cmd.strip() not in SKIP_CMDS:
                            skills.append(cmd.strip())
                else:
                    n_user += 1
                    mem_recall += content.count("Recalled memories")
                    clean = " ".join(content.split())
                    if not first_prompt:
                        first_prompt = clean[:110]
                    if len(prompts) < 40:
                        prompts.append(clean[:160])
            elif isinstance(content, list):
                for block in content:
                    if isinstance(block, dict) and block.get("type") == "text":
                        mem_recall += str(block.get("text", "")).count("Recalled memories")
        elif rtype == "assistant":
            model = msg.get("model")
            if model and "synthetic" not in str(model):
                models[model] += 1
            usage = msg.get("usage") or {}
            tokens_out += usage.get("output_tokens", 0)
            has_tool = has_text = False
            first_text = ""
            for block in content or []:
                if not isinstance(block, dict):
                    continue
                btype = block.get("type")
                if btype == "tool_use":
                    has_tool = True
                    name = block.get("name", "")
                    inp = block.get("input") or {}
                    tools[name] += 1
                    if name == "Skill" and inp.get("skill"):
                        skills.append(str(inp["skill"]))
                    if name == "Read" and isinstance(inp.get("file_path"), str):
                        read_files.add(inp["file_path"])
                    if name in WRITE_TOOLS and "/memory/" in str(inp.get("file_path", "")):
                        mem_write += 1
                    if len(tools_detail) < 60:
                        fp = next((inp[k] for k in ("file_path", "notebook_path", "path")
                                   if isinstance(inp.get(k), str)), "")
                        label = fp or str(inp.get("command") or inp.get("pattern") or inp.get("skill") or "")
                        tools_detail.append({"t": name, "x": label[:130], "p": fp})
                    event = _tool_event(ts, block)
                    if event:
                        events.append(event)
                elif btype == "text":
                    has_text = True
                    first_text = first_text or str(block.get("text", ""))
            n_think += 1
            if has_text and not has_tool:
                n_reply += 1
                line = first_text.strip().split("\n", 1)[0][:160]
                if line and len(replies) < 30:
                    replies.append(line)
        elif rtype == "summary":
            n_compact += 1

    skill_names = sorted(set(skills))
    # log data từng vùng — bấm ô trên dashboard xem danh sách + trỏ tới file thật.
    # Lưu đường dẫn ĐẦY ĐỦ (không cắt basename) để dashboard tạo link file://.
    reads_list = [e["text"].split(" | ")[0]
                  for e in events if e["tool"] == "Read" and e.get("text")][:40]
    mem_files = [e["file_path"] for e in events
                 if e.get("file_path") and "/memory/" in e["file_path"]][:30]
    return {
        "phien": path.stem,
        "nguon": path.parent.name,
        "log_path": str(path),
        "bat_dau": first_ts,
        "ket_thuc": last_ts,
        "cau_lenh_user": n_user,
        "mo_ta": first_prompt,
        "su_kien": events,
        # trường sơ đồ (dashboard đọc)
        "model": (models.most_common(1)[0][0] if models else "?").replace("claude-", ""),
        "n_think": n_think,
        "n_reply": n_reply,
        "n_read": len(read_files),
        "tools_top": tools.most_common(3),
        "tools_total": sum(tools.values()),
        "tools_khac": max(0, len(tools) - 3),
        "mem_recall": mem_recall,
        "mem_write": mem_write,
        "skills_n": len(skill_names),
        "skills": ", ".join(skill_names[:2]) + ("…" if len(skill_names) > 2 else ""),
        "n_compact": n_compact,
        "tokens_out": _fmt_tokens(tokens_out),
        "phut": _minutes(first_ts, last_ts),
        # log data chi tiết (bấm ô để xem + trỏ tới file)
        "chi_tiet": {
            "prompts": prompts, "tools": tools_detail, "replies": replies,
            "reads": reads_list, "skills": skill_names, "mem_files": mem_files,
        },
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
