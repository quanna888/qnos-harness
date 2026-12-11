#!/usr/bin/env python3
"""Tra sổ bài học theo từ khóa, và soát một mục sổ có đủ nhãn bắt buộc.

Dùng ở nút find-past-lessons và check-lesson-entry của skill revise-from-feedback.
Sổ là `QN OS/tasks/lessons.md`; mỗi mục mở bằng `## YYYY-MM-DD — Tên bài` và mang các
nhãn in đậm. Cách bóc nhãn khớp máy chưng `llmops/learning_loop.py` của harness; bản
này tự chứa vì nó còn chạy từ bản vật hóa trong vault, nơi không import được llmops.

Hai lệnh, Python thuần, in JSON ra stdout:
  find  [--ledger <sổ>] --keywords <từ> [<từ> ...] [--limit N]
  check [--ledger <sổ>] [--title <một phần tên bài>] [--repeat]
        mặc định soát đủ nhãn của mục cuối sổ; --repeat chỉ soát dòng TÁI PHẠM
`check` exit 1 khi mục thiếu nhãn; exit 2 khi không đọc được sổ.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
import unicodedata
from pathlib import Path

DEFAULT_LEDGER = Path.home() / "Projects" / "AI Brain" / "QN OS" / "tasks" / "lessons.md"

EVIDENCE_LABELS = ("Lỗi", "Chuyện xảy ra", "Bối cảnh")
CONTENT_LABELS = ("Luật rút ra", "Suy ra")
ROOT_CAUSE_LABEL = "Root cause"
CUE_LABEL = "Từ khóa kích hoạt"
WORK_GROUP_LABEL = "Nhóm công việc"
FIX_TARGET_LABEL = "Cấu phần phải sửa"
# Bốn chiều harness, bản đồ ở `QN OS/tasks/vong-hoc-sau-buoc/assets/nhom-cong-viec.md`.
DIMENSIONS = ("Ngữ cảnh", "Điều khiển", "Hành động", "Quan sát")
_HEAD = re.compile(r"^(\d{4}-\d{2}-\d{2})\s+—\s+(.+)$")
_REPEAT = re.compile(r"\*\*TÁI PHẠM", re.IGNORECASE)
# Khuôn dòng tái phạm theo phần mở đầu sổ: in đậm, có ngày; dấu hai chấm trong hay
# ngoài phần in đậm đều đã có trong sổ thật.
_REPEAT_LINE = re.compile(r"^- \*\*TÁI PHẠM \d{4}-\d{2}-\d{2}:?\*\*")
_CUE_SEPARATORS = re.compile(r"[·;,\n]")
DEFAULT_LIMIT = 5


def _norm(s: str) -> str:
    return unicodedata.normalize("NFC", " ".join(s.lower().split()))


def _field(part: str, labels: tuple[str, ...]) -> str:
    for label in labels:
        m = re.search(rf"\*\*{re.escape(label)}(?:\s*\([^)]*\))?:\*\*\s*(.+?)(?=\n- \*\*|\n## |\Z)",
                      part, re.DOTALL)
        if m:
            return " ".join(m.group(1).split())
    return ""


def _cue(raw: str) -> list[str]:
    seen: list[str] = []
    for tok in _CUE_SEPARATORS.split(raw or ""):
        t = _norm(tok).strip("`\"'«» ")
        if t and t not in seen:
            seen.append(t)
    return seen


def parse(text: str) -> list[dict]:
    """Hàm thuần: mỗi mục `## ` của sổ thành một bản ghi."""
    entries = []
    for part in re.split(r"^## ", text, flags=re.MULTILINE)[1:]:
        head = part.splitlines()[0].strip()
        m = _HEAD.match(head)
        entries.append({
            "date": m.group(1) if m else "",
            "title": m.group(2).strip() if m else head,
            "evidence": _field(part, EVIDENCE_LABELS),
            "root_cause": _field(part, (ROOT_CAUSE_LABEL,)),
            "rule": _field(part, CONTENT_LABELS),
            "cue": _cue(_field(part, (CUE_LABEL,))),
            "work_group": _field(part, (WORK_GROUP_LABEL,)),
            "fix_target": _field(part, (FIX_TARGET_LABEL,)),
            "has_repeat_marker": bool(_REPEAT.search(part)),
            "repeat_lines": [ln for ln in part.splitlines() if "TÁI PHẠM" in ln.upper()],
        })
    return entries


def _hits(entry: dict, keywords: list[str]) -> list[str]:
    """Từ khóa nào xuất hiện NGUYÊN TỪ trong tên bài, từ khóa kích hoạt hoặc lời dặn."""
    haystack = _norm(" ".join([entry["title"], " · ".join(entry["cue"]), entry["rule"]]))
    found = []
    for k in keywords:
        kn = _norm(k)
        if kn and re.search(rf"(?<!\w){re.escape(kn)}(?!\w)", haystack):
            found.append(k)
    return found


def find(entries: list[dict], keywords: list[str], limit: int = DEFAULT_LIMIT) -> list[dict]:
    """Mục có ít nhất một từ trúng, xếp theo số từ trúng rồi mục mới trước."""
    scored = [dict(e, hits=_hits(e, keywords)) for e in entries]
    scored = [e for e in scored if e["hits"]]
    scored.sort(key=lambda e: (len(e["hits"]), e["date"]), reverse=True)
    return scored[:limit]


def check(entry: dict) -> list[str]:
    """Danh sách nhãn thiếu hoặc sai khuôn; rỗng là đạt."""
    problems = []
    if not entry["date"]:
        problems.append("tiêu đề phải theo khuôn `## YYYY-MM-DD — Tên bài`")
    if not entry["evidence"]:
        problems.append("thiếu nhãn Chuyện xảy ra (hoặc Lỗi)")
    if not entry["root_cause"]:
        problems.append("thiếu nhãn Root cause")
    if not entry["rule"]:
        problems.append("thiếu nhãn Suy ra (hoặc Luật rút ra)")
    if not entry["work_group"]:
        problems.append("thiếu nhãn Nhóm công việc")
    if not entry["fix_target"]:
        problems.append("thiếu nhãn Cấu phần phải sửa")
    elif not entry["fix_target"].startswith(DIMENSIONS):
        problems.append("Cấu phần phải sửa phải mở bằng một trong bốn chiều: " + ", ".join(DIMENSIONS))
    return problems


def check_repeat(entry: dict) -> list[str]:
    """Soát dòng TÁI PHẠM của một mục cũ: phải có, và mọi dòng đều đúng khuôn.
    Không đòi các nhãn khác, vì mục cũ viết trước khi sổ có đủ nhãn như bây giờ."""
    if not entry["repeat_lines"]:
        return ["mục chưa có dòng TÁI PHẠM"]
    bad = [ln for ln in entry["repeat_lines"] if not _REPEAT_LINE.match(ln.strip())]
    return [f"dòng TÁI PHẠM sai khuôn `- **TÁI PHẠM YYYY-MM-DD:** <ca>`: {ln.strip()[:60]}" for ln in bad]


def _read(path: str | None) -> list[dict]:
    return parse(Path(path or DEFAULT_LEDGER).read_text(encoding="utf-8"))


def _cmd_find(args: argparse.Namespace) -> int:
    print(json.dumps(find(_read(args.ledger), args.keywords, args.limit), ensure_ascii=False, indent=1))
    return 0


def _cmd_check(args: argparse.Namespace) -> int:
    entries = _read(args.ledger)
    if args.title:
        picked = [e for e in entries if _norm(args.title) in _norm(e["title"])]
        if not picked:
            print(json.dumps({"title": args.title, "problems": ["không tìm thấy mục"]}, ensure_ascii=False))
            return 1
        entry = picked[-1]
    elif entries:
        entry = entries[-1]
    else:
        print(json.dumps({"title": "", "problems": ["sổ chưa có mục nào"]}, ensure_ascii=False))
        return 1
    problems = check_repeat(entry) if args.repeat else check(entry)
    print(json.dumps({"title": entry["title"], "problems": problems}, ensure_ascii=False, indent=1))
    return 1 if problems else 0


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd", required=True)
    f = sub.add_parser("find")
    f.add_argument("--ledger")
    f.add_argument("--keywords", nargs="+", required=True)
    f.add_argument("--limit", type=int, default=DEFAULT_LIMIT)
    f.set_defaults(fn=_cmd_find)
    c = sub.add_parser("check")
    c.add_argument("--ledger")
    c.add_argument("--title")
    c.add_argument("--repeat", action="store_true",
                   help="chỉ soát dòng TÁI PHẠM của mục cũ, không đòi các nhãn khác")
    c.set_defaults(fn=_cmd_check)
    return p


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        return args.fn(args)
    except OSError as exc:
        print(f"lessons_ledger: không đọc được sổ: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
