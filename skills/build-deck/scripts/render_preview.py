#!/usr/bin/env python3
"""Xuất ảnh từng slide của một file PPTX bằng Quick Look của macOS để soát bằng mắt.

Quick Look chỉ chụp slide đầu, nên script chép file ra thư mục tạm, mỗi bản đưa một slide lên đầu,
rồi chụp. Các ảnh slide-NN.png cũ trong thư mục ảnh bị thay, nên dùng một thư mục riêng. Không mở Keynote hay PowerPoint, nên không đụng tài liệu người dùng đang mở.

  render_preview.py <file.pptx> <thư mục ảnh> [--size 1400]     -> slide-01.png, slide-02.png, …
"""
from __future__ import annotations

import argparse
import re
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path

LIST = re.compile(r"(<p:sldIdLst>)(.*?)(</p:sldIdLst>)", re.DOTALL)
ITEM = re.compile(r"<p:sldId\b[^>]*?(?:/>|>.*?</p:sldId>)", re.DOTALL)
TIMEOUT = 60


def slide_count(presentation: str) -> int:
    m = LIST.search(presentation)
    return len(ITEM.findall(m.group(2))) if m else 0


def slide_first(presentation: str, index: int) -> str:
    """presentation.xml với slide thứ index (đếm từ 0) đứng đầu, các slide khác giữ thứ tự."""
    m = LIST.search(presentation)
    items = ITEM.findall(m.group(2))
    ordered = [items[index]] + items[:index] + items[index + 1:]
    return presentation[:m.start(2)] + "".join(ordered) + presentation[m.end(2):]


def _copy_with(source: Path, target: Path, presentation: str) -> None:
    with zipfile.ZipFile(source) as src, zipfile.ZipFile(target, "w", zipfile.ZIP_DEFLATED) as dst:
        for info in src.infolist():
            data = presentation.encode("utf-8") if info.filename == "ppt/presentation.xml" else src.read(info.filename)
            dst.writestr(info.filename, data)


def render(pptx: Path, out: Path, size: int = 1400) -> list[Path]:
    with zipfile.ZipFile(pptx) as z:
        presentation = z.read("ppt/presentation.xml").decode("utf-8")
    if not slide_count(presentation):
        raise RuntimeError("file không có slide nào")
    out.mkdir(parents=True, exist_ok=True)
    for old in out.glob("slide-[0-9][0-9].png"):
        old.unlink()
    images = []
    with tempfile.TemporaryDirectory() as tmp:
        for i in range(slide_count(presentation)):
            copy = Path(tmp) / f"slide-{i + 1:02d}.pptx"
            _copy_with(pptx, copy, slide_first(presentation, i))
            subprocess.run(["qlmanage", "-t", "-s", str(size), "-o", tmp, str(copy)], capture_output=True, timeout=TIMEOUT)
            shot = Path(f"{copy}.png")
            if not shot.exists():
                raise RuntimeError(f"Quick Look không chụp được slide {i + 1}")
            images.append(out / f"{copy.stem}.png")
            images[-1].write_bytes(shot.read_bytes())
    return images


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("pptx", type=Path)
    p.add_argument("out", type=Path)
    p.add_argument("--size", type=int, default=1400)
    args = p.parse_args()
    if not args.pptx.is_file():
        print(f"Không có file {args.pptx}", file=sys.stderr)
        return 2
    try:
        images = render(args.pptx, args.out, args.size)
    except FileNotFoundError as e:
        print(f"Thiếu lệnh qlmanage (chỉ có trên macOS): {e}", file=sys.stderr)
        return 2
    except (OSError, KeyError, zipfile.BadZipFile, RuntimeError, subprocess.TimeoutExpired) as e:
        print(f"Không xuất được ảnh: {e}", file=sys.stderr)
        return 1
    print("\n".join(map(str, images)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
