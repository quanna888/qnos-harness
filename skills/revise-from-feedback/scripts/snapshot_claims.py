#!/usr/bin/env python3
"""Chụp số và đề mục của một văn bản trước khi sửa, rồi so với bản sau khi sửa.

Dùng ở nút snapshot-claims và compare-claims của skill revise-from-feedback. Ở mức
"viết lại văn", không số hay đề mục nào được mất (removed rỗng), số thêm mới chỉ được
nằm trong vùng đã sửa; ở mức "sửa theo góp ý", mọi số đổi phải nằm trong vùng đã sửa.
Script chỉ báo chỗ lệch kèm số dòng; xét số đổi có đúng phạm vi không là phán đoán của agent.

Hai bản được dóng theo DÒNG trước khi so số: số trong dòng không đổi coi như giữ nguyên,
số chỉ được so trong khối dòng đã đổi. Nhờ vậy số mới thêm ở mục 3 được báo ở mục 3,
không bị gán nhầm sang một lần xuất hiện khác cùng giá trị ở mục 4. Số mất mang số dòng
của bản TRƯỚC, số mới mang số dòng của bản SAU.

Hai lệnh, Python thuần:
  take    <file> -o <snapshot.json>       chụp bản trước khi sửa
  compare <snapshot.json> <file>          so; exit 0 khi không lệch, 1 khi lệch
Exit 2 khi không đọc hoặc ghi được file.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from collections import Counter
from difflib import SequenceMatcher
from pathlib import Path

# Số kiểu Việt: 1.234,5 · 87% · 31/01/2027 · 4/2026. Dấu chấm cuối câu không dính
# vào số vì nhóm lặp đòi chữ số ngay sau dấu phân cách.
NUMBER = re.compile(r"\d+(?:[.,/]\d+)*%?")
HEADING = re.compile(r"^#{1,6}\s+\S")
CONTEXT_WIDTH = 80


def _body_start(lines: list[str]) -> int:
    """Chỉ số dòng đầu tiên sau frontmatter; không có frontmatter thì 0."""
    if lines and lines[0].strip() == "---":
        for i in range(1, len(lines)):
            if lines[i].strip() == "---":
                return i + 1
    return 0


def take(text: str) -> dict:
    """Hàm thuần: danh sách số (kèm số dòng, ngữ cảnh) và danh sách đề mục."""
    lines = text.splitlines()
    numbers, headings = [], []
    start = _body_start(lines)
    for idx in range(start, len(lines)):
        line = lines[idx]
        if HEADING.match(line):
            headings.append(line.strip())
        for m in NUMBER.finditer(line):
            numbers.append({"token": m.group(0), "line": idx + 1,
                            "context": line.strip()[:CONTEXT_WIDTH]})
    return {"numbers": numbers, "headings": headings, "first_line": start + 1,
            "lines": lines[start:]}


def _numbers_in(lines: list[str], first_line: int) -> list[dict]:
    out = []
    for i, line in enumerate(lines):
        for m in NUMBER.finditer(line):
            out.append({"token": m.group(0), "line": first_line + i,
                        "context": line.strip()[:CONTEXT_WIDTH]})
    return out


def _aligned_diff(before: dict, after: dict) -> tuple[list[dict], list[dict]]:
    """Dóng hai bản theo dòng, chỉ so số trong các khối dòng đã đổi."""
    b_lines, a_lines = before["lines"], after["lines"]
    removed, added = [], []
    matcher = SequenceMatcher(None, b_lines, a_lines, autojunk=False)
    for tag, i1, i2, j1, j2 in matcher.get_opcodes():
        if tag == "equal":
            continue
        r, a = _diff(_numbers_in(b_lines[i1:i2], before["first_line"] + i1),
                     _numbers_in(a_lines[j1:j2], after["first_line"] + j1))
        removed.extend(r)
        added.extend(a)
    return removed, added


def _diff(before: list[dict], after: list[dict]) -> tuple[list[dict], list[dict]]:
    """So theo bội số của từng số: số lặp ba lần mà còn hai thì báo mất một."""
    left = Counter(c["token"] for c in after)
    removed = []
    for c in before:
        if left[c["token"]] > 0:
            left[c["token"]] -= 1
        else:
            removed.append(c)
    right = Counter(c["token"] for c in before)
    added = []
    for c in after:
        if right[c["token"]] > 0:
            right[c["token"]] -= 1
        else:
            added.append(c)
    return removed, added


def compare(before: dict, after: dict) -> dict:
    if "lines" in before and "lines" in after:
        removed, added = _aligned_diff(before, after)
    else:
        removed, added = _diff(before["numbers"], after["numbers"])
    h_before, h_after = Counter(before["headings"]), Counter(after["headings"])
    headings_removed = list((h_before - h_after).elements())
    headings_added = list((h_after - h_before).elements())
    changed = bool(removed or added or headings_removed or headings_added)
    return {"changed": changed, "removed": removed, "added": added,
            "headings_removed": headings_removed, "headings_added": headings_added}


def _cmd_take(args: argparse.Namespace) -> int:
    snap = take(Path(args.file).read_text(encoding="utf-8"))
    Path(args.output).write_text(json.dumps(snap, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"đã chụp {len(snap['numbers'])} số, {len(snap['headings'])} đề mục")
    return 0


def _cmd_compare(args: argparse.Namespace) -> int:
    before = json.loads(Path(args.snapshot).read_text(encoding="utf-8"))
    result = compare(before, take(Path(args.file).read_text(encoding="utf-8")))
    print(json.dumps(result, ensure_ascii=False, indent=1))
    return 1 if result["changed"] else 0


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd", required=True)
    t = sub.add_parser("take")
    t.add_argument("file")
    t.add_argument("-o", "--output", required=True)
    t.set_defaults(fn=_cmd_take)
    c = sub.add_parser("compare")
    c.add_argument("snapshot")
    c.add_argument("file")
    c.set_defaults(fn=_cmd_compare)
    return p


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        return args.fn(args)
    except (OSError, json.JSONDecodeError) as exc:
        print(f"snapshot_claims: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
