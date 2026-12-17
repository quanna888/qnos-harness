#!/usr/bin/env python3
"""Đếm số từ lời nói của từng khối slide trong file script và ước thời lượng.

Dùng:  python3 count_slide_words.py <script.md> [--rate 250]
Khối slide bắt đầu bằng dòng `**Slide N – ...**`; dòng tiêu đề, dòng Câu chốt
và dòng Chuyển ý không tính là lời nói. Hệ số mặc định 250 từ một phút suy từ
script tham luận quý III/2026 (xem references/talk-script-form.md mục 6).
"""
from __future__ import annotations

import argparse
import re
from pathlib import Path

SLIDE_HEAD = re.compile(r"^\*\*Slide\s+(\d+)\s*[–\-—]\s*(.+?)\*\*\s*$")
SKIP_LINE = re.compile(r"^(>|\*Chuyển ý:\*|#|\|)")


def count_blocks(text: str) -> list[tuple[str, str, int]]:
    blocks: list[tuple[str, str, int]] = []
    current: tuple[str, str] | None = None
    words = 0
    for line in text.splitlines():
        head = SLIDE_HEAD.match(line.strip())
        if head:
            if current:
                blocks.append((*current, words))
            current, words = (head.group(1), head.group(2)), 0
            continue
        if current and line.strip() and not SKIP_LINE.match(line.strip()):
            words += len(re.sub(r"[*_`]", "", line).split())
    if current:
        blocks.append((*current, words))
    return blocks


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("script")
    parser.add_argument("--rate", type=int, default=250, help="từ một phút")
    args = parser.parse_args()
    blocks = count_blocks(Path(args.script).read_text(encoding="utf-8"))
    total = sum(w for _, _, w in blocks)
    for number, title, w in blocks:
        flag = "  <- dài" if w > 400 else ""
        print(f"Slide {number:>3}  {w:>5} từ  {title[:50]}{flag}")
    print(f"\nTổng {len(blocks)} slide, {total} từ, ước {total / args.rate:.1f} phút ở {args.rate} từ/phút")


if __name__ == "__main__":
    main()
