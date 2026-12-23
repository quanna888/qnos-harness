#!/usr/bin/env python3
"""Lập bảng bố cục của một dự thảo: mỗi đoạn kèm phần, mục, điểm và số trang.

Đầu vào là file DOCX của dự thảo cần góp ý. Đầu ra là file JSON để
check_proposals.py đối chiếu từng câu trích và từng ô vị trí. Số thứ tự do Word
đánh tự động không nằm trong chữ của đoạn, nên chương trình tính lại từ
word/numbering.xml. Số trang lấy theo dấu ngắt trang Word ghi ở lần dàn trang
cuối; mở file trên máy khác rồi lưu lại thì số trang có thể đổi.

Giới hạn: chưa đọc số thứ tự khai trong style của đoạn; danh sách đánh số lồng
trong một điểm sẽ được coi là điểm mới; chưa xử lý danh sách khai đếm lại theo
cấp (lvlRestart), kiểu số pháp lý (isLgl) và định nghĩa lại cả cấp trong
lvlOverride; chữ trong hộp văn bản (text box) không được đọc; mục lục gõ tay ở
đầu file sẽ bị coi là các mục thật.

Chạy: map_draft.py <dự thảo.docx> -o <outline.json>
Mã thoát: 0 = đã ghi; 3 = không đọc được file.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
import unicodedata
import zipfile
import zlib
from pathlib import Path
from xml.etree import ElementTree as ET

W = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
MAX_XML_BYTES = 50 * 1024 * 1024
MC = "{http://schemas.openxmlformats.org/markup-compatibility/2006}"
NOT_BODY_TEXT = {W + "txbxContent", MC + "Fallback", W + "moveFrom", W + "del"}
PART = re.compile(r"^(phần thứ \w+|phần [ivxlc\d]+|chương [ivxlc\d]+)(?:\s*[:.–-]\s*(\S.*))?$", re.IGNORECASE)
PART_MAX_CHARS = 150
SECTION_FORMATS = {"upperRoman"}
ITEM_FORMATS = {"decimal"}
ROMAN = re.compile(r"^(X{0,3}(?:IX|IV|V?I{0,3}))\.\s+(\S.*)$")
DECIMAL = re.compile(r"^(\d+(?:\.\d+)*)[.)]\s+(\S.*)$")
ROMAN_DIGITS = ((10, "X"), (9, "IX"), (5, "V"), (4, "IV"), (1, "I"))


class DraftError(Exception):
    """Không đọc được dự thảo; thông báo nói rõ phải sửa gì."""


def normalize(text: str) -> str:
    text = unicodedata.normalize("NFC", text).replace("\u00a0", " ")
    return re.sub(r"\s+", " ", text).strip()


def _roman(n: int) -> str:
    out = ""
    for value, sign in ROMAN_DIGITS:
        while n >= value:
            out, n = out + sign, n - value
    return out


def _format(n: int, fmt: str) -> str:
    if fmt == "decimal":
        return str(n)
    if fmt in ("upperRoman", "lowerRoman"):
        return _roman(n) if fmt == "upperRoman" else _roman(n).lower()
    if fmt in ("upperLetter", "lowerLetter"):
        letter = chr(ord("A") + (n - 1) % 26)
        return letter if fmt == "upperLetter" else letter.lower()
    return ""


def _val(node, tag: str, default=None):
    child = node.find(W + tag) if node is not None else None
    return child.get(W + "val") if child is not None else default


def read_numbering(xml: bytes | None) -> dict:
    """Trả {"abstracts": {id: {ilvl: (fmt, lvlText, start)}}, "nums": {numId: (id, {ilvl: start})}}."""
    if not xml:
        return {"abstracts": {}, "nums": {}}
    root = ET.fromstring(xml)
    abstracts = {
        a.get(W + "abstractNumId"): {
            int(lvl.get(W + "ilvl")): (_val(lvl, "numFmt", "decimal"), _val(lvl, "lvlText", ""),
                                       int(_val(lvl, "start", "1")))
            for lvl in a.findall(W + "lvl")}
        for a in root.findall(W + "abstractNum")}
    nums = {}
    for num in root.findall(W + "num"):
        overrides = {int(o.get(W + "ilvl")): int(_val(o, "startOverride"))
                     for o in num.findall(W + "lvlOverride") if _val(o, "startOverride") is not None}
        nums[num.get(W + "numId")] = (_val(num, "abstractNumId"), overrides)
    return {"abstracts": abstracts, "nums": nums}


class Counter:
    """Đếm số thứ tự tự động như Word: các danh sách chung một khuôn đếm nối nhau,
    trừ khi danh sách khai đếm lại từ đầu."""

    def __init__(self, numbering: dict):
        self.numbering = numbering
        self.counts: dict[str, dict[int, int]] = {}
        self.restarted: set[tuple[str, int]] = set()

    def label(self, num_id: str, ilvl: int) -> tuple[str, str]:
        """Trả (số thứ tự như Word in ra, kiểu số của cấp đó)."""
        abstract_id, overrides = self.numbering["nums"].get(num_id, (None, {}))
        levels = self.numbering["abstracts"].get(abstract_id)
        if not levels or ilvl not in levels:
            return "", ""
        counts = self.counts.setdefault(abstract_id, {})
        if ilvl in overrides and (num_id, ilvl) not in self.restarted:
            self.restarted.add((num_id, ilvl))
            counts[ilvl] = overrides[ilvl] - 1
        counts[ilvl] = counts.get(ilvl, levels[ilvl][2] - 1) + 1
        for deeper in [k for k in counts if k > ilvl]:
            del counts[deeper]
        fmt, pattern, _ = levels[ilvl]
        if fmt in ("bullet", "none"):
            return "", fmt
        return re.sub(r"%(\d)", lambda m: self._level_text(levels, counts, int(m.group(1)) - 1), pattern), fmt

    @staticmethod
    def _level_text(levels: dict, counts: dict, level: int) -> str:
        fmt, _, start = levels.get(level, ("decimal", "", 1))
        return _format(counts.get(level, start), fmt)


def _offset(raw: str) -> int:
    """Số ký tự của phần chữ đứng trước một dấu ngắt trang, tính cả dấu cách cuối."""
    return len(normalize(raw + "x")) - 1


def _own_nodes(node):
    """Các nút con cháu của một đoạn, bỏ hộp văn bản, bản dự phòng và chữ đã bị dời hay xóa."""
    for child in node:
        if child.tag in NOT_BODY_TEXT:
            continue
        yield child
        yield from _own_nodes(child)


def _scan(paragraph, use_rendered: bool) -> tuple[str, list[int]]:
    """Chữ của đoạn và vị trí các dấu ngắt trang, tính theo số ký tự đứng trước."""
    raw, breaks = "", []
    for node in _own_nodes(paragraph):
        if node.tag == W + "t":
            raw += node.text or ""
        elif node.tag == W + "noBreakHyphen":
            raw += "-"
        elif node.tag == W + "tab":
            raw += " "
        elif node.tag == W + "br":
            if node.get(W + "type") == "page":
                if not use_rendered:
                    breaks.append(_offset(raw))
            else:
                raw += " "
        elif node.tag == W + "lastRenderedPageBreak" and use_rendered:
            breaks.append(_offset(raw))
    return normalize(raw), breaks


def _auto_label(paragraph, counter: Counter) -> tuple[str, str]:
    num_pr = paragraph.find(f"{W}pPr/{W}numPr")
    num_id = _val(num_pr, "numId")
    if num_pr is None or num_id in (None, "0"):
        return "", ""
    return counter.label(num_id, int(_val(num_pr, "ilvl", "0")))


def _split_label(text: str, auto: tuple[str, str]) -> tuple[str, str, str]:
    """Trả (nhãn, chữ, loại nhãn): loại là "section" (số La Mã), "item" (số thường) hoặc ""."""
    if auto[0]:
        kind = "section" if auto[1] in SECTION_FORMATS else "item" if auto[1] in ITEM_FORMATS else ""
        return auto[0], text, kind
    roman = ROMAN.match(text)
    if roman and roman.group(1) and len(text) <= 200:
        return roman.group(1) + ".", roman.group(2), "section"
    decimal = DECIMAL.match(text)
    if decimal:
        return decimal.group(1) + ".", decimal.group(2), "item"
    return "", text, ""


def _read_entry(z: zipfile.ZipFile, name: str, path: Path) -> bytes:
    if z.getinfo(name).file_size > MAX_XML_BYTES:
        raise DraftError(f"{path.name}: phần {name} lớn hơn {MAX_XML_BYTES // 2**20} MB, không đọc.")
    return z.read(name)


def _open(path: Path) -> tuple[bytes, bytes | None]:
    try:
        with zipfile.ZipFile(path) as z:
            doc = _read_entry(z, "word/document.xml", path)
            has_numbering = "word/numbering.xml" in z.namelist()
            return doc, _read_entry(z, "word/numbering.xml", path) if has_numbering else None
    except (zipfile.BadZipFile, KeyError, OSError, ValueError, RuntimeError, zlib.error) as exc:
        raise DraftError(f"{path.name} không phải file docx đọc được ({exc}). "
                         "Dự thảo dạng PDF, doc cũ hoặc file có mật khẩu thì lưu lại thành docx bằng Word trước.") from exc


class _Outline:
    """Gom từng đoạn thành một dòng của bảng bố cục, nhớ phần, mục, điểm đang đứng."""

    def __init__(self, counter: Counter, use_rendered: bool):
        self.counter, self.use_rendered = counter, use_rendered
        self.state = {"part": None, "part_title": None, "section": None, "section_title": None, "item": None}
        self.want_part_title = False
        self.rows: list[dict] = []

    def _place(self, label: str, text: str, kind: str) -> None:
        part = PART.match(text) if not label and len(text) <= PART_MAX_CHARS else None
        if self.want_part_title and text:
            self.state, self.want_part_title = {**self.state, "part_title": text}, False
        elif part:
            self.state = {"part": part.group(1), "part_title": part.group(2), "section": None,
                          "section_title": None, "item": None}
            self.want_part_title = part.group(2) is None
        elif kind == "section":
            self.state = {**self.state, "section": label.rstrip("."), "section_title": text, "item": None}
        elif kind == "item":
            self.state = {**self.state, "item": label.rstrip(".)")}

    def add(self, paragraph, page: int) -> int:
        """Ghi một đoạn bắt đầu ở trang đã cho; trả trang mà đoạn kế tiếp bắt đầu."""
        full, breaks = _scan(paragraph, self.use_rendered)
        label, text, kind = _split_label(full, _auto_label(paragraph, self.counter))
        typed = len(full) - len(text)  # số gõ tay bị tách khỏi chữ thì dời vị trí ngắt trang theo
        breaks = [max(0, b - typed) for b in breaks]
        inner = [b for b in breaks if 0 < b < len(text)]
        page += sum(1 for b in breaks if b == 0)
        self._place(label, text, kind)
        self.rows.append({"index": len(self.rows), "label": label, "text": text, **self.state,
                          "page_start": page, "page_end": page + len(inner), "breaks": inner})
        return page + len(inner) + sum(1 for b in breaks if b > 0 and b >= len(text))


def _walk(node, page: int, outline: _Outline) -> int:
    """Đi qua thân văn bản theo thứ tự đọc. Các ô của một hàng bảng nằm cạnh nhau,
    nên cùng bắt đầu ở một trang và hàng kết thúc ở trang xa nhất của các ô."""
    for child in node:
        if child.tag in NOT_BODY_TEXT:
            continue
        if child.tag == W + "p":
            page = outline.add(child, page)
        elif child.tag == W + "tr":
            page = max([_walk(cell, page, outline) for cell in child], default=page)
        else:
            page = _walk(child, page, outline)
    return page


def read_outline(path: Path) -> dict:
    path = Path(path)
    doc_xml, num_xml = _open(path)
    try:
        body = ET.fromstring(doc_xml)
        counter = Counter(read_numbering(num_xml))
    except (ET.ParseError, ValueError, TypeError) as exc:
        raise DraftError(f"{path.name}: XML bên trong file hỏng ({exc}).") from exc
    use_rendered = b"lastRenderedPageBreak" in doc_xml
    outline = _Outline(counter, use_rendered)
    pages = _walk(body, 1, outline)
    return {"source": path.name, "pages": pages, "pages_from_layout": use_rendered, "paragraphs": outline.rows}


def headings(outline: dict) -> list[str]:
    lines, seen = [], set()
    for p in outline["paragraphs"]:
        key = (p["part"], p["section"])
        if key in seen or not (p["part"] or p["section"]):
            continue
        seen.add(key)
        title = p["section_title"] if p["section"] else p["part_title"]
        where = f"mục {p['section']}" if p["section"] else "(mở đầu phần)"
        lines.append(f"trang {p['page_start']:>3}  {p['part'] or ''}  {where}  {title or ''}".rstrip())
    return lines


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("docx")
    parser.add_argument("-o", "--out", required=True)
    args = parser.parse_args(argv)
    try:
        outline = read_outline(Path(args.docx))
    except DraftError as exc:
        print(f"DỪNG: {exc}", file=sys.stderr)
        return 3
    Path(args.out).write_text(json.dumps(outline, ensure_ascii=False, indent=1), encoding="utf-8")
    print("\n".join(headings(outline)))
    print(f"\n{len(outline['paragraphs'])} đoạn, {outline['pages']} trang -> {args.out}")
    if not outline["pages_from_layout"]:
        print("CẢNH BÁO: file không có dấu dàn trang của Word; số trang chỉ tính theo ngắt trang gõ tay.",
              file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
