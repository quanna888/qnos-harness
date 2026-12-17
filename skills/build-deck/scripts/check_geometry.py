#!/usr/bin/env python3
"""Soát hình học của một file PPTX: chữ tràn ô, chữ dưới ngưỡng, hai ô chữ chồng nhau, chữ chạy vào dưới
một khối hình mà không nằm gọn trong khối, vật thể ra ngoài khổ.

Chỉ dùng thư viện chuẩn. Bề rộng chữ là ước lượng theo nhóm ký tự của Arial, nên kết quả "không
lỗi" vẫn phải soát thêm bằng ảnh. Ô mang tên "note" (dòng nguồn, số trang) được miễn ngưỡng cỡ chữ.

  check_geometry.py <file.pptx> [--min-size 14] [--json]     mã thoát 1 khi có lỗi
"""
from __future__ import annotations

import argparse
import json
import re
import sys
import unicodedata
import zipfile
from pathlib import Path
from xml.etree import ElementTree as ET

A = "{http://schemas.openxmlformats.org/drawingml/2006/main}"
P = "{http://schemas.openxmlformats.org/presentationml/2006/main}"
EMU = 914400
MIN_SIZE = 14   # cỡ nhỏ nhất của nhãn phụ và nguồn trên bộ slide đã được duyệt
LINE = 1.2          # chiều cao một dòng so với cỡ chữ
SLACK = 1.05        # cho phép ước lượng chữ cao hơn ô 5%
EDGE = 0.02         # sai số làm tròn ở mép trang, inch
OVERLAP = 0.15      # phần giao tối thiểu so với ô nhỏ hơn để tính là chồng
NARROW, WIDE = set("iljtfrI.,:;'|!()[] "), set("mwMW%")


def _char_width(ch: str) -> float:
    base = unicodedata.normalize("NFD", ch)[0]
    if base in NARROW:
        return 0.3
    if base in WIDE:
        return 0.87
    return 0.7 if base.isupper() else 0.55


def _lines(text: str, size: float, width: float, bold: bool, spacing: float) -> int:
    """Số dòng sau khi ngắt theo từ trong bề rộng tính bằng inch."""
    limit, count, used = width * 72, 1, 0.0
    for word in text.split(" "):  # dấu cách không ngắt giữ hai từ trên cùng dòng
        w = sum(_char_width(c) * size * (1.06 if bold else 1) + spacing for c in word)
        gap = 0.3 * size if used else 0
        if used and used + gap + w > limit:
            count, used = count + 1, w
        else:
            used += gap + w
    return count


def _box(shape) -> tuple[float, float, float, float] | None:
    xfrm = next((e for e in shape.iter() if e.tag in (A + "xfrm", P + "xfrm")), None)
    if xfrm is None or xfrm.find(A + "off") is None or xfrm.find(A + "ext") is None:
        return None
    off, ext = xfrm.find(A + "off"), xfrm.find(A + "ext")
    return tuple(int(v) / EMU for v in (off.get("x"), off.get("y"), ext.get("cx"), ext.get("cy")))


def _text_block(shape, width: float) -> tuple[str, float, float, float]:
    """(toàn bộ chữ, cỡ nhỏ nhất, bề cao cần, bề rộng dòng dài nhất)."""
    texts, smallest, need, widest = [], float("inf"), 0.0, 0.0
    for para in shape.iter(A + "p"):
        runs = [(r.findtext(A + "t") or "", r.find(A + "rPr")) for r in para.iter(A + "r")]
        line = "".join(t for t, _ in runs)
        if not line.strip():
            continue
        props = [p for _, p in runs if p is not None and p.get("sz")]
        size = max((int(p.get("sz")) / 100 for p in props), default=18)
        smallest = min(smallest, min((int(p.get("sz")) / 100 for p in props), default=18))
        bold = any(p.get("b") == "1" for p in props)
        spacing = max((int(p.get("spc", 0)) / 100 for p in props), default=0)
        n = _lines(line, size, width, bold, spacing)
        need += n * size * LINE / 72
        full = sum(_char_width(c) * size * (1.06 if bold else 1) + spacing for c in line) / 72
        widest = max(widest, width if n > 1 else full)
        texts.append(line)
    return " ".join(texts), smallest, need, widest


def _ink(shape, box, need: float, widest: float) -> tuple[float, float, float, float]:
    """Vùng chữ thật chiếm trong ô, tính theo canh lề, để hai ô rộng có chữ ngắn không bị báo chồng."""
    x, y, w, h = box
    body = next(shape.iter(A + "bodyPr"), None)
    anchor = body.get("anchor", "t") if body is not None else "t"
    align = next((p.get("algn") for p in shape.iter(A + "pPr") if p.get("algn")), "l")
    tw, th = min(w, widest), min(h, need)
    return (x + {"ctr": (w - tw) / 2, "r": w - tw}.get(align, 0), y + {"ctr": (h - th) / 2, "b": h - th}.get(anchor, 0), tw, th)


def _intersection(a, b) -> float:
    w = min(a[0] + a[2], b[0] + b[2]) - max(a[0], b[0])
    h = min(a[1] + a[3], b[1] + b[3]) - max(a[1], b[1])
    return w * h if w > 0 and h > 0 else 0.0


def _check_slide(no: int, root, page: tuple[float, float], min_size: float) -> list[dict]:
    issues, inks, solids = [], [], []
    add = lambda code, detail: issues.append({"slide": no, "code": code, "detail": detail})  # noqa: E731
    tree = root.find(f"{P}cSld/{P}spTree")
    for shape in tree if tree is not None else []:
        box = _box(shape)
        if box is None:
            continue
        name = next((e.get("name", "") for e in shape.iter(P + "cNvPr")), "")
        x, y, w, h = box
        if x < -EDGE or y < -EDGE or x + w > page[0] + EDGE or y + h > page[1] + EDGE:
            add("off-canvas", f"{name}: ô {x:.2f}, {y:.2f}, rộng {w:.2f}, cao {h:.2f} inch")
        text, smallest, need, widest = _text_block(shape, w)
        if not text:
            if name.startswith("shape") and w > 0.05 and h > 0.05:   # bỏ qua đường kẻ và mũi tên
                solids.append(box)
            continue
        if smallest < min_size and not name.startswith("note"):
            add("small-text", f"cỡ {smallest:g}: {text[:60]}")
        if need > h * SLACK:
            add("overflow", f"cần {need:.2f} inch, ô cao {h:.2f}: {text[:60]}")
        inks.append((text, _ink(shape, box, need, widest)))
    for i, (ta, a) in enumerate(inks):
        for tb, b in inks[i + 1:]:
            if _intersection(a, b) > OVERLAP * min(a[2] * a[3], b[2] * b[3]):
                add("text-overlap", f"'{ta[:40]}' chồng '{tb[:40]}'")
    for t, a in inks:
        for b in solids:
            if _intersection(a, b) > OVERLAP * a[2] * a[3] and not _inside(a, b):
                add("text-shape-overlap", f"'{t[:40]}' chạy vào dưới khối ở {b[0]:.2f}, {b[1]:.2f}")
                break
    return issues


def _inside(a, b) -> bool:
    """Ô chữ a nằm gọn trong khối b, cho phép lệch mép một chút."""
    return a[0] >= b[0] - EDGE and a[1] >= b[1] - EDGE and a[0] + a[2] <= b[0] + b[2] + EDGE and a[1] + a[3] <= b[1] + b[3] + EDGE


def check(path: Path, min_size: float = MIN_SIZE) -> list[dict]:
    with zipfile.ZipFile(path) as z:
        size = ET.fromstring(z.read("ppt/presentation.xml")).find(P + "sldSz")
        page = (int(size.get("cx")) / EMU, int(size.get("cy")) / EMU)
        names = sorted((n for n in z.namelist() if re.fullmatch(r"ppt/slides/slide\d+\.xml", n)),
                       key=lambda n: int(re.search(r"\d+", n.rsplit("/", 1)[1])[0]))
        return [i for n in names for i in _check_slide(int(re.search(r"slide(\d+)\.xml", n)[1]), ET.fromstring(z.read(n)), page, min_size)]


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("pptx", type=Path)
    p.add_argument("--min-size", type=float, default=MIN_SIZE)
    p.add_argument("--json", action="store_true")
    args = p.parse_args()
    try:
        issues = check(args.pptx, args.min_size)
    except (OSError, KeyError, AttributeError, zipfile.BadZipFile, ET.ParseError) as e:
        print(f"Không đọc được file PPTX: {e}", file=sys.stderr)
        return 2
    if args.json:
        print(json.dumps(issues, ensure_ascii=False, indent=1))
    else:
        print("\n".join(f"slide {i['slide']} · {i['code']} · {i['detail']}" for i in issues) or "hình học sạch")
    return 1 if issues else 0


if __name__ == "__main__":
    sys.exit(main())
