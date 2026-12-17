#!/usr/bin/env python3
"""Xuất file (C) tờ trình ra DOCX để trình ký: bỏ phần dành cho vault, dàn trang
theo khung thể thức văn bản hành chính.

Bỏ: frontmatter, ba câu mở đầu cho vault, callout luật vận hành, mục "Kết luận
trước", "Bảng thuật ngữ", "Căn cứ". Giữ: toàn bộ tờ trình và phụ lục.
Dàn trang: phông Times New Roman cỡ 13, lề trên 20 mm, dưới 20 mm, trái 30 mm,
phải 15 mm (Nghị định 30/2020/NĐ-CP, Phụ lục I); căn giữa dòng TỜ TRÌNH, dòng
trích yếu và dòng Kính gửi. Bản DOCX là bản để văn thư hoàn thiện thể thức (ô số,
chữ ký, đóng dấu), không phải bản phát hành.

Dùng:  python3 export_memo_docx.py <tờ-trình.md> <đích.docx>
Cần pandoc trong PATH. Không sửa file nguồn.
"""
from __future__ import annotations

import re
import shutil
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path

VAULT_LEADS = ("**File này là gì:**", "**Dùng khi nào:**", "**Đứng đâu:**")
MEMO_START = re.compile(r"CỘNG H[OÒ]A XÃ HỘI|^\W*TỜ TRÌNH\W*$")
VAULT_SECTIONS = re.compile(r"^#{1,3}\s+(Kết luận trước|Bảng thuật ngữ|Căn cứ|Phụ lục [A-ZĐ]\s*—\s*Căn cứ)\s*$")
FONT = '<w:rFonts w:ascii="Times New Roman" w:hAnsi="Times New Roman" w:eastAsia="Times New Roman" w:cs="Times New Roman"/>'
# Khổ A4, 1 mm = 56,7 twip
PAGE = ('<w:pgSz w:w="11906" w:h="16838"/>'
        '<w:pgMar w:top="1134" w:right="850" w:bottom="1134" w:left="1701" w:header="720" w:footer="720" w:gutter="0"/>')
# pandoc bỏ thẻ <br> thô khi xuất DOCX; thay bằng mốc chữ rồi đổi mốc thành ngắt dòng thật trong XML
BR_TAG = re.compile(r"<br\s*/?>", re.IGNORECASE)
BR_MARK = "@@BR@@"
CENTER_TEXT = re.compile(r"^(TỜ TRÌNH|Về việc\b|V/v\b|Kính gửi\b)")


def strip_vault_parts(text: str) -> str:
    """Bỏ phần dành cho vault. Mục của vault kết thúc ở tiêu đề cùng cấp hoặc cao hơn, ở đường
    kẻ ngang, hoặc ở dòng mở tờ trình; tiêu đề con bên trong mục vẫn thuộc mục và bị bỏ."""
    body = re.sub(r"^---\n.*?\n---\n", "", text, count=1, flags=re.DOTALL)
    kept: list[str] = []
    level, in_callout = 0, False
    for line in body.splitlines():
        if VAULT_SECTIONS.match(line.strip()):
            level = len(line.strip()) - len(line.strip().lstrip("#"))
            continue
        if level:
            h = re.match(r"^(#{1,6})\s", line)
            if (h and len(h.group(1)) <= level) or line.strip() == "---" or MEMO_START.search(line):
                level = 0
                if line.strip() == "---":
                    continue
            else:
                continue
        if line.startswith(VAULT_LEADS):
            continue
        if line.startswith("> [!note]"):
            in_callout = True
            continue
        if in_callout and line.startswith(">"):
            continue
        in_callout = False
        if re.match(r"^#\s+\(C\)", line):
            continue  # tiêu đề file của vault, không phải của tờ trình
        kept.append(line)
    return "\n".join(kept).strip() + "\n"


def build_reference(path: Path) -> None:
    data = subprocess.run(["pandoc", "--print-default-data-file", "reference.docx"],
                          check=True, capture_output=True).stdout
    path.write_bytes(data)
    patch_zip(path, {"word/styles.xml": patch_styles})


def patch_styles(xml: str) -> str:
    xml = re.sub(r"<w:rFonts [^>]*/>", FONT, xml)
    xml = re.sub(r"<w:color [^>]*/>", "", xml)
    xml = re.sub(r'<w:sz w:val="\d+"/>', '<w:sz w:val="26"/>', xml)
    return re.sub(r'<w:szCs w:val="\d+"/>', '<w:szCs w:val="26"/>', xml)


def set_page(xml: str) -> str:
    """Đặt khổ A4 và lề theo Nghị định 30/2020: thay sectPr cuối thân nếu có, thêm mới nếu không."""
    body_end = xml.rfind("</w:body>")
    last = xml.rfind("<w:sectPr", 0, body_end)
    if last != -1 and xml.find("</w:p>", last, body_end) == -1:
        end = xml.find("</w:sectPr>", last)
        inner = re.sub(r"<w:pgSz [^>]*/>|<w:pgMar [^>]*/>", "", xml[last:end])
        inner = re.sub(r"(<w:sectPr[^>]*>)", r"\1" + PAGE, inner, count=1)
        return xml[:last] + inner + xml[end:]
    return xml[:body_end] + f"<w:sectPr>{PAGE}</w:sectPr>" + xml[body_end:]


def restore_breaks(xml: str) -> str:
    return xml.replace(BR_MARK, '</w:t></w:r><w:r><w:br/></w:r><w:r><w:t xml:space="preserve">')


def center_titles(xml: str) -> str:
    def fix(m: re.Match) -> str:
        para = m.group(0)
        text = "".join(re.findall(r"<w:t[^>]*>([^<]*)</w:t>", para)).strip()
        if not CENTER_TEXT.match(text) or "<w:jc " in para:
            return para
        if "<w:pPr>" in para:
            return para.replace("<w:pPr>", '<w:pPr><w:jc w:val="center"/>', 1)
        return re.sub(r"(<w:p(?: [^>]*)?>)", r'\1<w:pPr><w:jc w:val="center"/></w:pPr>', para, count=1)
    return re.sub(r"<w:p(?: [^>]*)?>.*?</w:p>", fix, xml, flags=re.DOTALL)


def patch_zip(path: Path, patches: dict) -> None:
    tmp = path.with_suffix(".tmp")
    with zipfile.ZipFile(path) as src, zipfile.ZipFile(tmp, "w", zipfile.ZIP_DEFLATED) as dst:
        for item in src.infolist():
            data = src.read(item.filename)
            if item.filename in patches:
                data = patches[item.filename](data.decode("utf-8")).encode("utf-8")
            dst.writestr(item, data)
    shutil.move(tmp, path)


def main() -> int:
    if len(sys.argv) != 3:
        print("dùng: export_memo_docx.py <tờ-trình.md> <đích.docx>", file=sys.stderr)
        return 1
    if shutil.which("pandoc") is None:
        print("thiếu pandoc trong PATH (cài: brew install pandoc)", file=sys.stderr)
        return 1
    source, target = Path(sys.argv[1]), Path(sys.argv[2])
    cleaned = strip_vault_parts(source.read_text(encoding="utf-8"))
    with tempfile.TemporaryDirectory() as tmpdir:
        md = Path(tmpdir) / "memo.md"
        ref = Path(tmpdir) / "reference.docx"
        md.write_text(BR_TAG.sub(BR_MARK, cleaned), encoding="utf-8")
        build_reference(ref)
        subprocess.run(["pandoc", str(md), "-f", "gfm", "--reference-doc", str(ref), "-o", str(target)],
                       check=True)
    patch_zip(target, {"word/document.xml": lambda x: set_page(restore_breaks(center_titles(x)))})
    with zipfile.ZipFile(target) as z:
        doc = z.read("word/document.xml").decode("utf-8")
    if BR_MARK in doc or "<w:pgMar " not in doc:
        print("lỗi: DOCX còn mốc ngắt dòng chưa đổi hoặc thiếu lề trang", file=sys.stderr)
        return 1
    print(f"đã xuất {target}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
