#!/usr/bin/env python3
"""Soát bảng phác hình của một bộ slide trước khi vẽ (nút check-sketch-table).

Mỗi slide hình mang câu chốt và bản phác sáu ý: vật cần thấy, vật đó đổi ra sao, đường nối mang
nghĩa gì, thứ phải nổi nhất, câu hỏi người xem phải tự trả lời được từ hình, và đáp án; kèm pattern là
cách bày chọn từ thư viện (pick_pattern.py) cùng bằng chứng lấy từ nội dung nguồn. Số liệu
trên slide khai ở facts kèm loại số và câu nguyên văn trong văn bản nguồn (source_doc). Hình của từng slide là một hàm trong file figures.js
đặt cạnh deck.json, khóa của hàm là mã slide.

  check   <deck.json> [--sketch-only]          -> in lỗi; mã thoát 1 khi có lỗi, 2 khi file hỏng;
                                                  --sketch-only bỏ qua hàm vẽ, dùng trước khi vẽ
  table   <deck.json>                          -> in bảng phác hình cho Giám đốc duyệt, chưa cần hàm vẽ
  titles  <deck.json>                          -> in dãy tiêu đề, để người đọc lại thử kể mạch bài
  facts   <deck.json> --pptx <file>            -> in số có trên slide đã dựng mà chưa khai ở facts; mã thoát 1 khi có
  ask     <deck.json>                          -> in câu hỏi cho người xem, không kèm đáp án
  checks  <deck.json>                          -> in câu kiểm riêng của mẫu từng slide dùng, đưa sau khi người xem đã trả lời ask
  compare <deck.json> --readings <doc.json>    -> đặt đáp án cạnh câu người xem trả lời từ ảnh;
                                                  mã thoát 1 khi có câu kiểm của mẫu sai hoặc chưa trả lời
"""
from __future__ import annotations

import argparse
import json
import re
import sys
import xml.etree.ElementTree as ET
import zipfile
from pathlib import Path

import pick_pattern

KINDS = ("cover", "contents", "statement", "figure")
SKETCH = ("object", "change", "relation", "focus", "question", "answer")
FACT = ("value", "kind", "quote")
FACT_KINDS = ("thực tế", "mục tiêu", "bên ngoài", "giả định")
COUNTS = "đôi|rưỡi|hai|ba|bốn|năm|sáu|bảy|tám|chín|mười"
# Số nhân bằng chữ, phần trăm, số từ hai chữ số, hoặc một chữ số có đơn vị theo sau
NUMBER = re.compile(rf"gấp (?:{COUNTS})\b|một nửa|một phần (?:{COUNTS})\b|\d[\d.,]*\d(?:\s?%)?|\d\s?%|\d(?= [^\W\d])", re.IGNORECASE)
NOT_A_FACT = re.compile(r"(?:19|20)\d\d|0\d")   # năm và số thứ tự dạng 01
TEXT = ("id", "kind", "message", "title", "kicker", "bar", "source")
NEEDS = {"cover": ("title",), "contents": ("title", "content"), "statement": ("message", "title", "content"),
         "figure": ("id", "message", "title", "sketch")}
ID = re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)*")


def _blank(value) -> bool:
    return value is None or (isinstance(value, str) and not value.strip()) or value in ([], {})


def _norm(text: str) -> str:
    return " ".join(text.lower().split())


def numbers(text: str) -> list[str]:
    return [m.replace(" %", "%") for m in NUMBER.findall(text) if not NOT_A_FACT.fullmatch(m)]


def _missing(text: str, slide: dict) -> list[str]:
    """Số có trong text mà slide chưa khai ở facts."""
    known = {n.lower() for f in slide.get("facts") or [] for n in numbers(f["value"])}
    return [n for n in dict.fromkeys(numbers(text)) if n.lower() not in known]


def _check_facts(slide: dict, source: str | None) -> list[str]:
    facts = slide.get("facts") or []
    if not isinstance(facts, list) or not all(isinstance(f, dict) and all(isinstance(f.get(k), str) and f[k].strip() for k in FACT) for f in facts):
        return [f"facts phải là danh sách, mỗi dòng có {', '.join(FACT)}"]
    errors = [f"facts '{f['value']}': kind phải là một trong {list(FACT_KINDS)}" for f in facts if f["kind"] not in FACT_KINDS]
    for f in facts:
        quote = _plain(f["quote"])
        if [n for n in numbers(f["value"]) if n.lower() not in [q.lower() for q in numbers(quote)]]:
            errors.append(f"facts '{f['value']}': câu nguồn không chứa số này")
        if source is not None and quote not in source:
            errors.append(f"facts '{f['value']}': câu nguồn không có trong văn bản nguồn")
    if source is not None and not errors:
        shown = "\n".join(slide.get(k) or "" for k in ("title", "message", "bar"))
        errors += [f"số '{n}' chưa khai ở facts" for n in _missing(shown, slide)]
    return errors


_plain = pick_pattern.plain


def _check_sketch(sketch, title: str, source: str | None) -> list[str]:
    if not isinstance(sketch, dict):
        return [f"sketch phải là một khối có {', '.join(SKETCH)}"]
    errors = [f"sketch thiếu {k}" for k in SKETCH if _blank(sketch.get(k)) or not isinstance(sketch.get(k), str)]
    if not errors and re.search(rf"(?<!\w){re.escape(_norm(sketch['answer']))}(?!\w)", _norm(title)):
        errors.append("đáp án nằm sẵn trong tiêu đề; người xem đọc tiêu đề là trả lời được, không cần nhìn hình")
    return errors + pick_pattern.choice_errors(sketch.get("pattern"), pick_pattern.load(), source)


def _check_slide(slide: dict, defined: str | None, source: str | None) -> list[str]:
    kind = slide.get("kind")
    if kind not in KINDS:
        return [f"kind '{kind}' không có; chọn một trong {list(KINDS)}"]
    errors = [f"thiếu {k}" for k in NEEDS[kind] if _blank(slide.get(k))]
    errors += [f"{k} phải là chữ" for k in TEXT if slide.get(k) is not None and not isinstance(slide[k], str)]
    if kind == "figure" and not _blank(slide.get("sketch")):
        errors += _check_sketch(slide["sketch"], slide["title"] if isinstance(slide.get("title"), str) else "", source)
    if errors:
        return errors
    content = slide.get("content")
    if kind == "cover" and content is not None and not isinstance(content, dict):
        return ["content của trang bìa phải là một khối có trường"]
    if kind == "statement" and _blank(content.get("text") if isinstance(content, dict) else None):
        return ["content của trang chữ lớn thiếu text"]
    if kind == "contents":
        rows = content.get("rows") if isinstance(content, dict) else None
        if not isinstance(rows, list) or not rows or not all(isinstance(r, dict) and isinstance(r.get("title"), str) and r["title"].strip() for r in rows):
            return ["content của mục lục cần rows là danh sách, mỗi dòng có title"]
    if kind != "figure":
        return []
    if not ID.fullmatch(slide["id"]):
        errors.append(f"id '{slide['id']}' chỉ được gồm chữ thường không dấu, số và gạch nối")
    elif defined is not None and not re.search(rf"""(?<![\w$-])(["']?){re.escape(slide['id'])}\1\s*:""", defined):
        errors.append(f"figures.js chưa có hàm vẽ cho '{slide['id']}'")
    return errors


def shape_errors(deck) -> list[str]:
    """Lỗi khuôn ngoài cùng; còn lỗi ở đây thì không lệnh nào đọc tiếp được."""
    if not isinstance(deck, dict):
        return ["deck.json phải là một khối có title, figures và slides"]
    slides = deck.get("slides")
    if not isinstance(slides, list) or not slides:
        return ["bộ slide chưa có slide nào"]
    errors = [] if isinstance(deck.get("title"), str) and deck["title"].strip() else ["bộ slide thiếu title"]
    return errors + [f"slide {n} phải là một khối có trường" for n, s in enumerate(slides, 1) if not isinstance(s, dict)]


def _figures_text(deck: dict, base: Path) -> str | None:
    name = deck.get("figures")
    if not isinstance(name, str) or not (base / name).is_file():
        return None
    code = (base / name).read_text(encoding="utf-8")
    return re.sub(r"/\*.*?\*/|//[^\n]*", "", code, flags=re.DOTALL)   # hàm nằm trong chú thích không tính


def check(deck, base: Path, need_figures: bool = True) -> list[str]:
    wrong = shape_errors(deck)
    if wrong:
        return wrong
    source, name = None, deck.get("source_doc")
    if name is not None:
        if not isinstance(name, str) or not (base / name).is_file():
            return [f"không thấy văn bản nguồn '{name}' khai ở source_doc"]
        source = _plain((base / name).read_text(encoding="utf-8"))
    figures, errors, seen = _figures_text(deck, base) if need_figures else None, [], set()
    if need_figures and figures is None and any(s.get("kind") == "figure" for s in deck["slides"]):
        errors.append("thiếu file hàm vẽ: khai figures trong deck.json, file đặt cạnh deck.json")
    for no, slide in enumerate(deck["slides"], 1):
        wrong = _check_slide(slide, figures, source)
        errors += [f"slide {no}: {e}" for e in wrong + ([] if any("phải là chữ" in e for e in wrong) else _check_facts(slide, source))]
        key = slide.get("id")
        if isinstance(key, str) and key in seen:
            errors.append(f"slide {no}: id '{key}' trùng với slide trước")
        seen.add(key)
    return errors


def _cell(text) -> str:
    return str(text or "").replace("|", "\\|").replace("\n", " ")


def _figure_rows(deck: dict):
    return [(n, s) for n, s in enumerate(deck["slides"], 1) if s.get("kind") == "figure"]


def table(deck: dict) -> str:
    rows = ["| Slide | Câu chốt | Vật cần thấy | Vật đó đổi ra sao | Đường nối nghĩa là gì | Thứ phải nổi nhất | Người xem phải trả lời được | Đáp án | Số trên slide | Cách bày |",
            "|---|---|---|---|---|---|---|---|---|---|"]
    fact = lambda s: "; ".join(f"{f['value']} ({f['kind']})" for f in s.get("facts") or []) or "không có"  # noqa: E731
    lib = pick_pattern.load()
    rows += [f"| {n} | {_cell(s['message'])} | {_cell(s['sketch']['object'])} | {_cell(s['sketch']['change'])} | "
             f"{_cell(s['sketch']['relation'])} | {_cell(s['sketch']['focus'])} | "
             f"{_cell(s['sketch']['question'])} | {_cell(s['sketch']['answer'])} | {_cell(fact(s))} | {_cell(pick_pattern.label(s['sketch']['pattern'], lib))} |" for n, s in _figure_rows(deck)]
    return "\n".join(rows)


def titles(deck: dict) -> str:
    return "\n".join(f"{n}. {s.get('title', '')}" for n, s in enumerate(deck["slides"], 1))


def undeclared(deck: dict, pptx: Path) -> list[str]:
    """Số nằm trên slide đã dựng mà deck.json chưa khai; bỏ qua ô note (số trang, dòng nguồn)."""
    a, p = "{http://schemas.openxmlformats.org/drawingml/2006/main}", "{http://schemas.openxmlformats.org/presentationml/2006/main}"
    errors = []
    with zipfile.ZipFile(pptx) as z:
        for no, slide in enumerate(deck["slides"], 1):
            shapes = ET.fromstring(z.read(f"ppt/slides/slide{no}.xml")).iter(p + "sp")
            shown = [("".join(t.text or "" for t in para.iter(a + "t"))) for sp in shapes
                     if not next((e.get("name", "") for e in sp.iter(p + "cNvPr")), "").startswith("note") for para in sp.iter(a + "p")]
            errors += [f"slide {no}: số '{n}' trên slide chưa khai ở facts" for n in _missing("\n".join(shown), slide)]
    return errors


def questions(deck: dict) -> dict[str, str]:
    return {str(n): s["sketch"]["question"] for n, s in _figure_rows(deck)}


def pattern_checks(deck: dict) -> dict[str, list[str]]:
    lib = pick_pattern.load()
    found = {str(n): pick_pattern.checks(s["sketch"]["pattern"], lib) for n, s in _figure_rows(deck)}
    return {n: c for n, c in found.items() if c}


def failed_checks(deck: dict, readings: dict) -> dict[str, list[str]]:
    """Câu kiểm không được trả lời true; thiếu câu trả lời tính là chưa soát, không tính là đạt."""
    failed = {}
    for n, checks in pattern_checks(deck).items():
        given = (readings.get(n) or {}).get("checks")
        given = given if isinstance(given, list) else []
        wrong = [f"{'sai' if i < len(given) and given[i] is False else 'chưa soát'}: {c}"
                 for i, c in enumerate(checks) if i >= len(given) or given[i] is not True]
        if wrong:
            failed[n] = wrong
    return failed


def compare_table(deck: dict, readings: dict) -> str:
    rows = ["| Slide | Câu chốt | Người xem đọc được | Câu hỏi | Đáp án | Người xem trả lời | Thứ phải nổi nhất | Người xem thấy trước tiên | Đường nối nghĩa là gì | Người xem hiểu đường nối | Nhãn và số đúng chỗ | Phép kiểm của mẫu |",
            "|---|---|---|---|---|---|---|---|---|---|---|---|"]
    failed, owned = failed_checks(deck, readings), pattern_checks(deck)
    for n, s in _figure_rows(deck):
        own = "; ".join(failed.get(str(n), [])) or ("đạt" if str(n) in owned else "không có, slide vẽ mới")
        seen = readings.get(str(n)) or {}
        mark = {True: "đạt", False: "không đạt"}.get(seen.get("q2"), "chưa soát")
        rows.append(f"| {n} | {_cell(s['message'])} | {_cell(seen.get('reading', 'chưa soát'))} | {_cell(s['sketch']['question'])} | "
                    f"{_cell(s['sketch']['answer'])} | {_cell(seen.get('answer', 'chưa soát'))} | "
                    f"{_cell(s['sketch']['focus'])} | {_cell(seen.get('first', 'chưa soát'))} | "
                    f"{_cell(s['sketch']['relation'])} | {_cell(seen.get('links', 'chưa soát'))} | {mark} | {_cell(own)} |")
    return "\n".join(rows)


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("command", choices=("check", "table", "titles", "facts", "ask", "checks", "compare"))
    p.add_argument("deck", type=Path)
    p.add_argument("--readings", type=Path)
    p.add_argument("--pptx", type=Path)
    p.add_argument("--sketch-only", action="store_true")
    args = p.parse_args(argv)
    if args.command == "compare" and not args.readings:
        p.error("compare cần --readings")
    if args.command == "facts" and not args.pptx:
        p.error("facts cần --pptx")
    try:
        deck = json.loads(args.deck.read_text(encoding="utf-8"))
        readings = json.loads(args.readings.read_text(encoding="utf-8")) if args.readings else {}
    except (OSError, ValueError) as e:   # ValueError gồm JSON hỏng và file không phải UTF-8
        print(f"Không đọc được file: {e}", file=sys.stderr)
        return 2
    wrong = shape_errors(deck)
    if not isinstance(readings, dict) or not all(isinstance(v, dict) for v in readings.values()):
        wrong = wrong + ['readings phải có dạng {"1": {"reading": …, "answer": …, "first": …, "links": …, "q2": true, "checks": [true]}}']
    if wrong:
        print("\n".join(wrong), file=sys.stderr)
        return 2
    errors = check(deck, args.deck.parent, need_figures=args.command == "check" and not args.sketch_only)
    if errors:
        print("\n".join(errors))
        return 1
    if args.command == "facts":
        try:
            stray = undeclared(deck, args.pptx)
        except (OSError, KeyError, zipfile.BadZipFile, ET.ParseError) as e:
            print(f"Không đọc được PPTX: {e}", file=sys.stderr)
            return 2
        print("\n".join(stray) or "mọi số trên slide đã khai kèm nguồn")
        return 1 if stray else 0
    out = {"titles": lambda: titles(deck), "check": lambda: f"bảng phác hình hợp lệ, {len(deck['slides'])} slide", "table": lambda: table(deck),
           "ask": lambda: json.dumps(questions(deck), ensure_ascii=False, indent=1),
           "checks": lambda: json.dumps(pattern_checks(deck), ensure_ascii=False, indent=1),
           "compare": lambda: compare_table(deck, readings)}[args.command]()
    print(out)
    return 1 if args.command == "compare" and failed_checks(deck, readings) else 0


if __name__ == "__main__":
    sys.exit(main())
