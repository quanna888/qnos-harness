#!/usr/bin/env python3
"""Đếm số từ lời nói của từng khối slide trong file script và ước thời lượng.

Dùng:  python3 count_slide_words.py <script.md> [--rate 250] [--whole]
Khối slide bắt đầu bằng dòng `**Slide N – ...**`; dòng tiêu đề, dòng Câu chốt
và dòng Chuyển ý không tính là lời nói. Hệ số mặc định 250 từ một phút suy từ
script tham luận quý III/2026 (xem references/talk-script-form.md mục 6).

Bài nói không có slide (phát biểu ý kiến tại hội nghị) thì thêm --whole: đếm cả
bài, bỏ tên bài, dòng thông số dạng `**Nhãn:** ...`, bảng và khối trích.
"""
from __future__ import annotations

import argparse
import re
from pathlib import Path

SLIDE_HEAD = re.compile(r"^\*\*Slide\s+(\d+)\s*[–\-—]\s*(.+?)\*\*\s*$")
SKIP_LINE = re.compile(r"^(>|\*Chuyển ý:\*|#|\|)")
NOT_SPOKEN = re.compile(r"^(>|\||#\s|\*\*[^*]+:\*\*)")


def count_spoken_words(text: str) -> int:
    """Số từ nói thành tiếng của một bài không chia slide."""
    body = re.sub(r"\A---\n.*?\n---\n", "", text, count=1, flags=re.DOTALL)
    lines = [line.strip() for line in body.splitlines()]
    spoken = [line.lstrip("#").strip() for line in lines if line and not NOT_SPOKEN.match(line)]
    return sum(len(re.sub(r"[*_`]", "", line).split()) for line in spoken)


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
    parser.add_argument("--whole", action="store_true", help="đếm cả bài, cho bài nói không có slide")
    args = parser.parse_args()
    if args.whole:
        total = count_spoken_words(Path(args.script).read_text(encoding="utf-8"))
        print(f"Cả bài {total} từ, ước {total / args.rate:.1f} phút ở {args.rate} từ/phút")
        return
    blocks = count_blocks(Path(args.script).read_text(encoding="utf-8"))
    total = sum(w for _, _, w in blocks)
    for number, title, w in blocks:
        flag = "  <- dài" if w > 400 else ""
        print(f"Slide {number:>3}  {w:>5} từ  {title[:50]}{flag}")
    print(f"\nTổng {len(blocks)} slide, {total} từ, ước {total / args.rate:.1f} phút ở {args.rate} từ/phút")


if __name__ == "__main__":
    main()
