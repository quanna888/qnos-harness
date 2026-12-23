#!/usr/bin/env python3
"""Xuất file script (C) ra DOCX để cầm đọc: bỏ frontmatter, ba câu mở đầu cho
vault, callout luật vận hành và mục Căn cứ; giữ bảng thông số, phần, khối slide.

Dùng:  python3 export_talk_docx.py <script.md> <đích.docx> [--table-borders]
Cần pandoc trong PATH. Không sửa file nguồn. Thêm --table-borders thì mọi bảng
trong file Word được kẻ viền; lớp thể thức nào cần thì khai ở export_args trong
references/report-types.json.
"""
from __future__ import annotations

import re
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path

BORDERS = "<w:tblBorders>" + "".join(
    f'<w:{side} w:val="single" w:sz="4" w:space="0" w:color="808080"/>'
    for side in ("top", "left", "bottom", "right", "insideH", "insideV")) + "</w:tblBorders>"

TABLE_PROPS = re.compile(r"<w:tblPr\s*/>|<w:tblPr>(.*?)</w:tblPr>", re.DOTALL)
AFTER_BORDERS = re.compile(r"<w:(?:shd|tblLayout|tblCellMar|tblLook|tblCaption|tblDescription)\b")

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


def _bordered(match: re.Match) -> str:
    """Chèn viền vào một khối thuộc tính bảng, đúng thứ tự phần tử chuẩn OOXML quy định."""
    inner = match.group(1) or ""
    if "<w:tblBorders" in inner:
        return match.group(0)
    later = AFTER_BORDERS.search(inner)
    at = later.start() if later else len(inner)
    return f"<w:tblPr>{inner[:at]}{BORDERS}{inner[at:]}</w:tblPr>"


def add_table_borders(docx: Path) -> int:
    """Kẻ viền cho mọi bảng chưa có viền của file Word; trả số bảng đã kẻ."""
    docx = Path(docx)
    with zipfile.ZipFile(docx) as source:
        items = [(info, source.read(info.filename)) for info in source.infolist()]
    count, rebuilt = 0, []
    for info, data in items:
        if info.filename == "word/document.xml":
            xml = data.decode("utf-8")
            done = TABLE_PROPS.sub(_bordered, xml)
            count = done.count("<w:tblBorders>") - xml.count("<w:tblBorders>")
            data = done.encode("utf-8")
        rebuilt.append((info, data))
    bordered = docx.with_name(docx.name + ".tmp")
    with zipfile.ZipFile(bordered, "w", zipfile.ZIP_DEFLATED) as target:
        for info, data in rebuilt:
            target.writestr(info, data)
    bordered.replace(docx)
    return count


def main() -> None:
    args = [a for a in sys.argv[1:] if a != "--table-borders"]
    if len(args) != 2:
        sys.exit("dùng: export_talk_docx.py <script.md> <đích.docx> [--table-borders]")
    source, target = Path(args[0]), Path(args[1])
    cleaned = strip_vault_parts(source.read_text(encoding="utf-8"))
    with tempfile.NamedTemporaryFile("w", suffix=".md", delete=False, encoding="utf-8") as tmp:
        tmp.write(cleaned)
    subprocess.run(["pandoc", tmp.name, "-f", "gfm", "-o", str(target)], check=True)
    if "--table-borders" in sys.argv[1:]:
        print(f"đã kẻ viền {add_table_borders(target)} bảng")
    print(f"đã xuất {target}")


if __name__ == "__main__":
    main()
