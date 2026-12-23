#!/usr/bin/env python3
"""Kiểm bảng các chỗ đề nghị sửa của một văn bản góp ý so với dự thảo gốc.

Mỗi dòng của bảng là một chỗ đề nghị sửa: vị trí trong dự thảo, câu hiện tại,
câu đề nghị, lý do. Chương trình đối chiếu với bảng bố cục do map_draft.py lập:
  - câu hiện tại phải trùng nguyên văn dự thảo (bỏ qua khác biệt về khoảng trắng,
    kiểu dấu nháy và kiểu gạch nối), và nằm đúng phần, mục, điểm đã khai;
  - ô vị trí đủ phần, mục, tên mục, số trang; số trang gồm đủ các trang chứa câu
    trích và không vượt ra ngoài các trang của điểm đã khai;
  - câu đề nghị không chứa con số hay tên viết bằng chữ Latin mà dự thảo không có,
    trừ khi dòng đó khai rõ trong allow_new;
  - dòng nào cũng có lý do, có câu đề nghị, và câu đề nghị khác câu hiện tại.
Dòng chưa được Giám đốc duyệt (approved khác true) là cảnh báo, không phải lỗi.

Chạy: check_proposals.py <proposals.json> [--outline <outline.json>] [--json]
Thiếu --outline thì lấy đường dẫn ở draft.outline, tính từ thư mục của proposals.json.
Mã thoát: 0 = không lỗi; 3 = thiếu file hoặc file hỏng; 4 = có lỗi.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from map_draft import normalize  # noqa: E402

SAME_GLYPH = str.maketrans({"“": '"', "”": '"', "„": '"', "‘": "'", "’": "'", "–": "-", "—": "-"})
NUMBER = re.compile(r"\d+(?:[.,]\d+)*")
WORD = re.compile(r"[^\W_]+")


def fold(text: str) -> str:
    return normalize(text or "").translate(SAME_GLYPH)


def format_location(loc: dict) -> str:
    """Ô vị trí viết đủ: phần, mục kèm tên mục, điểm, trang."""
    parts = [loc.get("part"), f'mục {loc.get("section")} "{loc.get("section_title")}"', loc.get("label")]
    pages = ", ".join(str(p) for p in loc.get("pages") or [])
    return f'{", ".join(p for p in parts if p)} (trang {pages})'


def vocabulary(outline: dict) -> dict:
    text = " ".join(f'{p["label"]} {p["text"]}' for p in outline["paragraphs"])
    text = fold(text)
    return {"words": {w.lower() for w in WORD.findall(text)}, "numbers": set(NUMBER.findall(text))}


def foreign_terms(text: str, vocab: dict, allow: list[str]) -> tuple[list[str], list[str]]:
    """Con số và tên viết bằng chữ Latin có trong câu đề nghị mà dự thảo không có."""
    text = fold(text)
    numbers = [n for n in NUMBER.findall(text) if n not in vocab["numbers"] and n not in allow]
    names = [w for w in WORD.findall(text)
             if w.isascii() and not w.isdigit() and len(w) > 1 and w != w.lower()
             and w.lower() not in vocab["words"] and w not in allow]
    return sorted(set(numbers)), sorted(set(names))


def _where(p: dict) -> str:
    bits = [p["part"], f'mục {p["section"]}' if p["section"] else None,
            f'điểm {p["item"]}' if p["item"] else None]
    return f'{", ".join(b for b in bits if b)} (trang {p["page_start"]})'


def _quote_pages(p: dict, start: int, end: int) -> list[int]:
    first = p["page_start"] + sum(1 for b in p["breaks"] if b <= start)
    last = p["page_start"] + sum(1 for b in p["breaks"] if b < end)
    return list(range(first, last + 1))


def _whole(text: str, at: int, quote: str) -> bool:
    """Câu trích không được bắt đầu hay kết thúc ở giữa một từ hoặc một con số."""
    end = at + len(quote)
    cut_head = quote[0].isalnum() and at > 0 and text[at - 1].isalnum()
    cut_tail = quote[-1].isalnum() and end < len(text) and text[end].isalnum()
    return not (cut_head or cut_tail)


def _find_all(paragraphs: list[dict], quote: str) -> list[tuple[dict, int]]:
    """Mọi chỗ câu trích xuất hiện trọn từ trong các đoạn đã cho."""
    hits = []
    for p in paragraphs:
        text, at = fold(p["text"]), -1
        while (at := text.find(quote, at + 1)) >= 0:
            if _whole(text, at, quote):
                hits.append((p, at))
    return hits


def _pick(hits: list[tuple[dict, int]], quote: str, declared: set[int]) -> tuple[dict, list[int]]:
    """Câu trích lặp lại nhiều chỗ thì nhận chỗ nằm trong các trang đã khai; không có thì lấy chỗ đầu."""
    placed = [(p, _quote_pages(p, at, at + len(quote))) for p, at in hits]
    return next(((p, pages) for p, pages in placed if set(pages) <= declared), placed[0])


def _scope(loc: dict, outline: dict) -> tuple[list[dict], list[tuple[str, str]]]:
    """Các đoạn thuộc đúng phần, mục, điểm đã khai; kèm lỗi nếu ô vị trí thiếu hoặc không khớp."""
    has_parts = any(p["part"] for p in outline["paragraphs"])
    missing = [name for name, need in (("phần", has_parts and not loc.get("part")),
                                       ("mục", not loc.get("section")),
                                       ("tên mục", not loc.get("section_title")),
                                       ("số trang", not loc.get("pages"))) if need]
    if missing:
        return [], [("location-incomplete", f"Ô vị trí thiếu: {', '.join(missing)}.")]
    scope = [p for p in outline["paragraphs"]
             if p["section"] == loc["section"] and (not has_parts or p["part"] == loc["part"])]
    if not scope:
        return [], [("section-not-found", f'Dự thảo không có {loc.get("part") or ""} mục {loc["section"]}.')]
    title = scope[0]["section_title"] or ""
    if fold(title).casefold() != fold(loc["section_title"]).casefold():
        return [], [("section-not-found",
                     f'Mục {loc["section"]} trong dự thảo tên là "{title}", bảng khai "{loc["section_title"]}".')]
    if loc.get("item"):
        scope = [p for p in scope if p["item"] == str(loc["item"])]
        if not scope:
            return [], [("item-not-found", f'Mục {loc["section"]} không có điểm {loc["item"]}.')]
    return scope, []


def _check_current(row: dict, scope: list[dict], outline: dict) -> tuple[list, list[int], int | None]:
    """Trả lỗi về câu hiện tại, các trang chứa câu trích, và thứ tự của dòng trong dự thảo."""
    current = row.get("current") or {}
    quotes = [fold(q) for q in current.get("quotes") or [] if fold(q)]
    errors, pages, anchors = [], set(), []
    declared = set((row.get("location") or {}).get("pages") or [])
    for quote in quotes:
        hits = _find_all(scope, quote)
        if hits:
            paragraph, found = _pick(hits, quote, declared)
            pages.update(found)
            anchors.append(paragraph["index"])
            continue
        elsewhere = _find_all(outline["paragraphs"], quote)
        tail = f"Câu này nằm ở {_where(elsewhere[0][0])}." if elsewhere else "Dự thảo không có câu này."
        errors.append(("quote-not-found", f'Câu hiện tại không trùng nguyên văn ở vị trí đã khai: "{quote[:60]}". {tail}'))
    if not quotes:
        if not fold(current.get("note")):
            errors.append(("no-current", "Dòng không trích câu nào thì phải có ghi chú tả nội dung hiện tại."))
        anchors = [p["index"] for p in scope[:1]]
    return errors, sorted(pages), min(anchors) if anchors else None


def _check_pages(loc: dict, quoted: list[int], scope: list[dict]) -> list:
    """Trang đã khai phải gồm đủ các trang chứa câu trích và nằm trong các trang của điểm đã khai."""
    declared = set(loc.get("pages") or [])
    within = {n for p in scope for n in range(p["page_start"], p["page_end"] + 1)}
    if not set(quoted) <= declared:
        return [("page-mismatch", f"Bảng khai trang {sorted(declared)}, câu trích nằm ở trang {quoted}.")]
    if not declared <= within:
        return [("page-mismatch", f"Bảng khai trang {sorted(declared)}, điểm này chỉ nằm ở trang {sorted(within)}.")]
    return []


def _check_proposed(row: dict, vocab: dict) -> list:
    proposed = row.get("proposed") or {}
    texts = [t for t in proposed.get("texts") or [] if fold(t)]
    errors = []
    if not texts:
        errors.append(("no-proposed", "Dòng chưa có câu đề nghị."))
    quotes = {fold(q) for q in (row.get("current") or {}).get("quotes") or []}
    if any(fold(t) in quotes for t in texts):
        errors.append(("same-text", "Câu đề nghị trùng câu hiện tại, không sửa gì."))
    if not fold(row.get("reason")):
        errors.append(("no-reason", "Dòng chưa có lý do đề nghị sửa."))
    numbers, names = foreign_terms(" ".join([proposed.get("lead") or "", proposed.get("tail") or ""] + texts), vocab, row.get("allow_new") or [])
    if numbers:
        errors.append(("foreign-number", f"Câu đề nghị có con số dự thảo không có: {', '.join(numbers)}. "
                                         "Bỏ số, hoặc khai trong allow_new nếu Giám đốc chủ ý đưa số mới."))
    if names:
        errors.append(("foreign-name", f"Câu đề nghị có tên dự thảo không dùng: {', '.join(names)}. "
                                       "Đổi sang từ của dự thảo, hoặc khai trong allow_new."))
    return errors


def check(proposals: dict, outline: dict) -> dict:
    vocab = vocabulary(outline)
    report = {"errors": [], "warnings": [], "rows": []}
    for i, opinion in enumerate(proposals.get("opinions") or [], start=1):
        for j, row in enumerate(opinion.get("proposals") or [], start=1):
            loc = row.get("location") or {}
            scope, errors = _scope(loc, outline)
            pages, anchor = sorted(loc.get("pages") or []), None
            if scope:
                found, quoted, anchor = _check_current(row, scope, outline)
                errors += found + ([] if found else _check_pages(loc, quoted, scope))
            errors += _check_proposed(row, vocab)
            report["errors"] += [{"opinion": i, "row": j, "code": c, "message": m} for c, m in errors]
            if row.get("approved") is not True:
                report["warnings"].append({"opinion": i, "row": j, "code": "unapproved",
                                           "message": "Dòng chưa được Giám đốc duyệt."})
            report["rows"].append({"opinion": i, "row": j, "pages": pages, "anchor": anchor})
    if not report["rows"]:
        report["errors"].append({"opinion": 0, "row": 0, "code": "empty", "message": "Bảng chưa có dòng nào."})
    return report


class ShapeError(ValueError):
    """Bảng các chỗ đề nghị sửa hoặc bảng bố cục không đúng khuôn."""


def _need(ok: bool, where: str, what: str) -> None:
    if not ok:
        raise ShapeError(f"{where}: {what}")


def validate_shape(proposals, outline) -> None:
    """Dừng sớm với lời báo chỉ đúng chỗ khi file không theo khuôn templates/draft-comment/proposals.json."""
    _need(isinstance(outline, dict) and isinstance(outline.get("paragraphs"), list), "outline.json",
          "phải là bảng bố cục do map_draft.py ghi")
    _need(isinstance(proposals, dict), "proposals.json", "phải là một đối tượng JSON")
    for key in ("draft", "letter", "remarks"):
        _need(isinstance(proposals.get(key) or {}, dict), key, "phải là một đối tượng")
    for key in ("title", "version"):
        _need(isinstance((proposals.get("draft") or {}).get(key), str), f"draft.{key}", "phải là một chuỗi")
    for key in ("scope", "sender"):
        _need(isinstance(proposals.get(key), str), key, "phải là một chuỗi")
    _need(isinstance(proposals.get("opinions"), list), "opinions", "phải là một danh sách")
    for i, opinion in enumerate(proposals["opinions"], start=1):
        where = f"ý kiến {i}"
        _need(isinstance(opinion, dict) and isinstance(opinion.get("statement"), str), where, "thiếu statement")
        _need(isinstance(opinion.get("proposals"), list), where, "proposals phải là một danh sách")
        for j, row in enumerate(opinion["proposals"], start=1):
            at = f"{where}, dòng {j}"
            _need(isinstance(row, dict) and isinstance(row.get("location"), dict), at, "location phải là một đối tượng")
            for key in ("current", "proposed"):
                _need(isinstance(row.get(key) or {}, dict), at, f"{key} phải là một đối tượng")
            pages = row["location"].get("pages") or []
            _need(isinstance(pages, list) and all(type(n) is int for n in pages), at, "pages phải là danh sách số nguyên")


def load_pair(proposals_path: Path, outline_path: Path | None) -> tuple[dict, dict]:
    proposals = json.loads(Path(proposals_path).read_text(encoding="utf-8"))
    if not isinstance(proposals, dict):
        raise ShapeError("proposals.json: phải là một đối tượng JSON")
    if outline_path is None:
        rel = (proposals.get("draft") or {}).get("outline")
        if not rel:
            raise FileNotFoundError("chưa có --outline và proposals.json chưa khai draft.outline")
        outline_path = Path(proposals_path).parent / rel
    outline = json.loads(Path(outline_path).read_text(encoding="utf-8"))
    validate_shape(proposals, outline)
    return proposals, outline


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("proposals")
    parser.add_argument("--outline")
    parser.add_argument("--json", action="store_true", help="in báo cáo dạng JSON")
    args = parser.parse_args(argv)
    try:
        proposals, outline = load_pair(Path(args.proposals), Path(args.outline) if args.outline else None)
    except ShapeError as exc:
        print(f"DỪNG: bảng sai khuôn, {exc}. Khuôn ở templates/draft-comment/proposals.json.", file=sys.stderr)
        return 3
    except (OSError, json.JSONDecodeError) as exc:
        print(f"DỪNG: không đọc được bảng hoặc bảng bố cục: {exc}", file=sys.stderr)
        return 3
    report = check(proposals, outline)
    if args.json:
        print(json.dumps(report, ensure_ascii=False, indent=1))
    else:
        for kind, label in (("errors", "LỖI"), ("warnings", "CẢNH BÁO")):
            for f in report[kind]:
                print(f'{label}  ý kiến {f["opinion"]}, dòng {f["row"]}  [{f["code"]}]  {f["message"]}')
        print(f'{len(report["rows"])} dòng, {len(report["errors"])} lỗi, {len(report["warnings"])} cảnh báo')
    return 4 if report["errors"] else 0


if __name__ == "__main__":
    sys.exit(main())
