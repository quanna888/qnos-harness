"""Bảng điểm từng file luật cấp người dùng — luật nào nạp nhiều mà ít khi áp.

Luật cấp người dùng có nhà ở rules/user của repo này, phát hành ra ~/.claude/rules
qua `make release`. Bảng điểm mượn phép thử của trace2rules (github.com/rkkautsar/trace2rules):
một luật chỉ đáng giữ khi vết phiên cho thấy nó thực sự được dùng. Chỉ mượn phương pháp,
không cài công cụ.

Nguồn: vết từng lượt traces/turn-traces.jsonl và sổ bài học QN OS/tasks/lessons.md.
  nạp  luật không khai `paths:` nạp ở mọi lượt; luật có `paths:` nạp khi vết ghi "luật nạp vào"
  áp   lượt có tín hiệu khớp loại việc của luật (bảng APPLIES_ON); luật nền BASE không chấm

Ba luật đề xuất (máy chỉ đề xuất, Giám đốc duyệt):
  revise       từ hai bài học có "Cấu phần phải sửa" gọi đường dẫn của file luật
  retire       vết phủ đủ một quý, luật nạp mà chưa áp lượt nào
  conditional  vết phủ đủ một quý, luật nạp mọi lượt, tỷ lệ áp dưới ngưỡng, loại việc gắn với
               đuôi file (viết mã, sửa hook) → nạp theo `paths:`
  relocate     như trên nhưng loại việc là hành động (commit, gọi agent) → skill hoặc hook

Giới hạn: lệnh Bash chỉ được nhận là viết mã khi có dạng ghi file (chuyển hướng, sed -i,
heredoc vào python). Ghi file bằng script Python chạy riêng không thấy được.

Chạy:  python3 -m llmops.rule_scorecard
"""
from __future__ import annotations

import json
import re
from collections import defaultdict
from datetime import datetime, timezone

from llmops.config import REPO_ROOT, TRACE_FILE, TRACES_DIR
from llmops.skill_scorecard import _jsonl, _ledger, _span_days

RULES_DIR = REPO_ROOT / "rules" / "user"
OUT_FILE = TRACES_DIR / "rule-scorecard.json"
THRESHOLD = 2
QUARTER_DAYS = 90
APPLY_RATIO = 0.2

# Luật nền áp ở mọi câu trả lời, không có tín hiệu riêng để đếm.
BASE = {"README.md", "common/communication-style.md", "common/behavior.md"}

# Tín hiệu cho biết một lượt rơi vào loại việc mà file luật nói tới.
APPLIES_ON = {
    "common/coding-style.md": "code", "common/testing.md": "code",
    "common/code-review.md": "code", "common/development-workflow.md": "code",
    "common/patterns.md": "code", "common/security.md": "code",
    "common/git-workflow.md": "git", "common/agents.md": "agent",
    "common/performance.md": "agent", "common/hooks.md": "hooks",
}

CODE_EXT = {".py", ".js", ".mjs", ".ts", ".tsx", ".jsx", ".sh", ".java", ".css", ".html", ".vue"}
_EXT = re.compile(r"[\w./-]+(\.(?:py|mjs|js|tsx|ts|jsx|sh|java|css|html|vue))\b")
_WRITES = re.compile(r">>?|sed -i|tee |write_text|<<")
_COMMIT = re.compile(r"\bgit\s+commit\b")

RULE_LABELS = {
    "revise": "Sửa nội dung luật",
    "retire": "Đề xuất xóa file luật",
    "conditional": "Chuyển sang nạp theo điều kiện (khai `paths:`)",
    "relocate": "Chuyển thành skill hoặc hook, gọi khi cần",
}

# Tín hiệu gắn được với đuôi file thì nạp theo `paths:`; tín hiệu theo hành động thì không.
FILE_SIGNALS = {"code", "hooks"}


def _paths(text: str) -> list[str] | None:
    if not text.startswith("---\n"):
        return None
    head = text[4:].split("\n---", 1)[0]
    if "paths:" not in head:
        return None
    return re.findall(r'^\s*-\s*"?([^"\n]+)"?\s*$', head.split("paths:", 1)[1], re.M)


def rule_files() -> dict[str, list[str] | None]:
    return {str(p.relative_to(RULES_DIR)): _paths(p.read_text(encoding="utf-8"))
            for p in sorted(RULES_DIR.rglob("*.md"))}


def turn_signals(turn: dict) -> set[str]:
    out: set[str] = set()
    for path in turn.get("wrote_abs") or []:
        ext = "." + path.rsplit(".", 1)[-1] if "." in path else ""
        if ext in CODE_EXT:
            out |= {"code", "ext:" + ext}
        if "/hooks/" in path or path.endswith("settings.json"):
            out.add("hooks")
    for item in (turn.get("o") or {}).get("tools") or []:
        if item.get("n") != "Bash":
            continue
        cmd = item.get("c") or ""
        if _COMMIT.search(cmd):
            out.add("git")
        if _WRITES.search(cmd):
            exts = {m for m in _EXT.findall(cmd)}
            if exts:
                out |= {"code"} | {"ext:" + e for e in exts}
    if any(name in {"Agent", "Task"} for name, _ in turn.get("tool_counts") or []):
        out.add("agent")
    return out


def _loaded_files(turn: dict) -> list[str]:
    return [i.get("c") or "" for i in (turn.get("o") or {}).get("sys") or []
            if i.get("n") == "luật nạp vào"]


def _applies(rel: str, paths: list[str] | None, signals: set[str]) -> bool:
    if paths:
        return any("ext:" + "." + p.rsplit(".", 1)[-1] in signals for p in paths if "." in p)
    return APPLIES_ON.get(rel, "") in signals


def count_usage(turns: list[dict], rules: dict[str, list[str] | None]) -> dict:
    usage = {rel: {"loaded": 0, "applied": 0} for rel in rules if rel not in BASE}
    for t in turns:
        signals = turn_signals(t)
        loaded_now = _loaded_files(t)
        for rel, paths in rules.items():
            if rel in BASE:
                continue
            loaded = True if not paths else any(p.endswith(rel) for p in loaded_now)
            if loaded:
                usage[rel]["loaded"] += 1
            if loaded and _applies(rel, paths, signals):
                usage[rel]["applied"] += 1
    return usage


def lesson_signals(entries: list[dict], rules: dict) -> dict[str, list[str]]:
    named: dict[str, list[str]] = defaultdict(list)
    for e in entries:
        fix = e.get("fix_target", "")
        for rel in rules:
            if re.search(r"rules/" + re.escape(rel) + r"\b", fix):
                named[rel].append(e.get("title", ""))
    return dict(named)


def propose(usage: dict, rules: dict, named: dict, span_days: int,
            threshold: int = THRESHOLD) -> list[dict]:
    out = []
    for rel, titles in sorted(named.items()):
        if len(titles) >= threshold:
            out.append({"file": rel, "rule": "revise", "evidence": titles})
    if span_days < QUARTER_DAYS:
        return out
    for rel, u in sorted(usage.items()):
        if rules.get(rel) or not u["loaded"]:
            continue  # luật có `paths:` chỉ nạp khi đụng file khớp, đã rẻ; chỉ chấm luật nạp mọi lượt
        if not u["applied"]:
            out.append({"file": rel, "rule": "retire", "evidence": u})
        elif u["applied"] / u["loaded"] < APPLY_RATIO:
            rule = "conditional" if APPLIES_ON.get(rel) in FILE_SIGNALS else "relocate"
            out.append({"file": rel, "rule": rule, "evidence": u})
    return out


def render(proposals: list[dict], usage: dict, span_days: int) -> list[str]:
    lines = [f"Vết lượt phủ {span_days} ngày. Cột nạp là số lượt file luật có trong ngữ cảnh; "
             "cột áp là số lượt có loại việc mà file luật nói tới (viết mã, commit, gọi agent, "
             "sửa hook). Ba luật nền (README, communication-style, behavior) không chấm.", "",
             "| File luật | Nạp | Áp | Tỷ lệ áp |", "|---|---|---|---|"]
    for rel, u in sorted(usage.items(), key=lambda kv: -kv[1]["loaded"]):
        if not u["loaded"]:
            continue
        lines.append(f"| `{rel}` | {u['loaded']} | {u['applied']} | "
                     f"{round(100 * u['applied'] / u['loaded'])}% |")
    lines.append("")
    if not proposals:
        lines.append("Chưa có đề xuất nào cho file luật.")
    for p in proposals:
        ev = p["evidence"]
        why = (f"{len(ev)} bài học gọi tên file này" if isinstance(ev, list)
               else f"nạp {ev['loaded']} lượt, áp {ev['applied']} lượt")
        lines.append(f"- {RULE_LABELS[p['rule']]}: `{p['file']}` ({why}).")
    return lines


def run(now: datetime | None = None) -> tuple[list[str], list[dict]]:
    now = now or datetime.now(timezone.utc)
    ledger = _ledger()
    rules = rule_files()
    turns = _jsonl(TRACE_FILE)
    usage = count_usage(turns, rules)
    named = lesson_signals(ledger.parse(ledger.DEFAULT_LEDGER.read_text(encoding="utf-8")), rules)
    span = _span_days(turns, now)
    proposals = propose(usage, rules, named, span)
    OUT_FILE.write_text(json.dumps({"at": now.isoformat(timespec="seconds"), "span_days": span,
                                    "usage": usage, "proposals": proposals},
                                   ensure_ascii=False, indent=1), encoding="utf-8")
    return render(proposals, usage, span), proposals


if __name__ == "__main__":
    print("\n".join(run()[0]))
