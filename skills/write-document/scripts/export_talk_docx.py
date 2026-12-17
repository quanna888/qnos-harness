#!/usr/bin/env python3
"""Xuất file script (C) ra DOCX để cầm đọc: bỏ frontmatter, ba câu mở đầu cho
vault, callout luật vận hành và mục Căn cứ; giữ bảng thông số, phần, khối slide.

Dùng:  python3 export_talk_docx.py <script.md> <đích.docx>
Cần pandoc trong PATH. Không sửa file nguồn.
"""
from __future__ import annotations

import re
import subprocess
import sys
import tempfile
from pathlib import Path

VAULT_ONLY_PREFIX = ("**File này là gì:**", "**Dùng khi nào:**", "**Đứng đâu:**")


def strip_vault_parts(text: str) -> str:
    body = re.sub(r"^---\n.*?\n---\n", "", text, count=1, flags=re.DOTALL)
    kept: list[str] = []
    in_callout = in_can_cu = False
    for line in body.splitlines():
        if line.startswith("> [!note]-"):
            in_callout = True
            continue
        if in_callout:
            if line.startswith(">"):
                continue
            in_callout = False
        if line.startswith("#") and "Căn cứ" in line:
            in_can_cu = True
            continue
        if in_can_cu and line.startswith("#"):
            in_can_cu = False
        if in_can_cu or line.startswith(VAULT_ONLY_PREFIX):
            continue
        kept.append(line)
    return "\n".join(kept).strip() + "\n"


def main() -> None:
    if len(sys.argv) != 3:
        sys.exit("dùng: export_talk_docx.py <script.md> <đích.docx>")
    source, target = Path(sys.argv[1]), Path(sys.argv[2])
    cleaned = strip_vault_parts(source.read_text(encoding="utf-8"))
    with tempfile.NamedTemporaryFile("w", suffix=".md", delete=False, encoding="utf-8") as tmp:
        tmp.write(cleaned)
    subprocess.run(["pandoc", tmp.name, "-f", "gfm", "-o", str(target)], check=True)
    print(f"đã xuất {target}")


if __name__ == "__main__":
    main()
