#!/usr/bin/env python3
"""Sinh bản nội dung của văn bản góp ý và của bài phát biểu từ một bảng các chỗ đề nghị sửa.

Một bảng, hai văn bản: câu hiện tại, câu đề nghị và ô vị trí chỉ gõ một lần trong
proposals.json, nên hai văn bản không lệch nhau. Bài phát biểu xếp theo ý kiến;
văn bản góp ý xếp theo thứ tự bố cục của dự thảo. Chỉ dòng Giám đốc đã duyệt
(approved là true) mới vào văn bản. Bảng còn lỗi theo check_proposals.py thì dừng,
không sinh gì.

Chạy: render_proposals.py <proposals.json> [--outline <outline.json>]
          [--remarks <bài phát biểu.md>] [--letter <văn bản góp ý.md>] [--rate 250]
Mã thoát: 0 = đã sinh; 3 = thiếu file hoặc file hỏng; 4 = bảng còn lỗi hoặc chưa có dòng nào được duyệt.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import check_proposals as cp  # noqa: E402
from count_slide_words import count_spoken_words  # noqa: E402

ORDINALS = ("Thứ nhất", "Thứ hai", "Thứ ba", "Thứ tư", "Thứ năm",
            "Thứ sáu", "Thứ bảy", "Thứ tám", "Thứ chín", "Thứ mười")
WAITING = "⟨chờ chốt: {}⟩"
MINUTES_SLOT = "{{minutes}}"


def _cell(text: str) -> str:
    return " ".join(text.split()).replace("|", "\\|")


def current_text(row: dict) -> str:
    current = row.get("current") or {}
    quoted = [f'"{q.strip()}"' for q in current.get("quotes") or [] if q.strip()]
    return "; ".join(quoted + ([current["note"].strip()] if (current.get("note") or "").strip() else []))


def proposed_text(row: dict) -> str:
    proposed = row.get("proposed") or {}
    quoted = "; ".join(f'"{t.strip()}"' for t in proposed.get("texts") or [] if t.strip())
    lead, tail = ((proposed.get(k) or "").strip() for k in ("lead", "tail"))
    return " ".join(part for part in (lead, quoted, tail) if part)


def _approved(proposals: dict, outline: dict) -> list[dict]:
    """Các dòng đã duyệt, mỗi dòng kèm số ý kiến và thứ tự của nó trong dự thảo."""
    report = cp.check(proposals, outline)
    anchors = {(r["opinion"], r["row"]): r["anchor"] for r in report["rows"]}
    rows = []
    for i, opinion in enumerate(proposals.get("opinions") or [], start=1):
        for j, row in enumerate(opinion.get("proposals") or [], start=1):
            if row.get("approved") is True:
                anchor = anchors.get((i, j))
                rows.append({"opinion": i, "row": row, "order": anchor if anchor is not None else 10**9})
    return rows


def _heading(opinion: dict, index: int, total: int) -> str:
    if opinion.get("heading"):
        return opinion["heading"].strip()
    statement = opinion["statement"].strip()
    if total == 1:
        return statement
    first = statement.split()[0]
    start = statement if first.isupper() and len(first) > 1 else statement[0].lower() + statement[1:]
    return f"{ORDINALS[index]}, {start}" if index < len(ORDINALS) else statement


def render_remarks(proposals: dict, outline: dict, rate: int = 250) -> str:
    draft, remarks = proposals["draft"], proposals.get("remarks") or {}
    rows = _approved(proposals, outline)
    kept = [(i, o) for i, o in enumerate(proposals.get("opinions") or [], start=1)
            if any(r["opinion"] == i for r in rows)]
    blocks = [f'# Phát biểu góp ý {draft["title"]}',
              f'**Nội dung:** {proposals["scope"]}. Thời lượng khoảng {MINUTES_SLOT} phút. Dưới mỗi ý kiến là '
              f'bảng đối chiếu nội dung hiện tại của dự thảo ({draft["version"]}) với câu chữ đề nghị sửa.',
              remarks.get("greeting") or WAITING.format("lời chào"),
              remarks.get("opening") or WAITING.format("đoạn mở")]
    for order, (number, opinion) in enumerate(kept):
        table = [f'| Vị trí trong dự thảo | Nội dung hiện tại | {opinion.get("proposed_header") or "Đề nghị sửa"} |',
                 "|---|---|---|"]
        table += [f'| {_cell(cp.format_location(r["row"]["location"]))} | {_cell(current_text(r["row"]))} '
                  f'| {_cell(proposed_text(r["row"]))} |' for r in rows if r["opinion"] == number]
        blocks += [f"## {_heading(opinion, order, len(kept))}", (opinion.get("argument") or "").strip(),
                   "\n".join(table)]
    blocks.append(remarks.get("closing") or WAITING.format("lời kết"))
    text = "\n\n".join(b for b in blocks if b) + "\n"
    minutes = max(1, round(count_spoken_words(text) / rate))
    return text.replace(MINUTES_SLOT, str(minutes))


def _letter_item(row: dict) -> str:
    loc = row["location"]
    pages = ", ".join(str(p) for p in loc.get("pages") or [])
    label = (loc.get("label") or "").strip()
    head = f"{label[0].upper()}{label[1:]} (trang {pages})" if label else f"Trang {pages}"
    return (f'**{head}.** {row["reason"].strip()}\n\n'
            f"- Nội dung hiện tại: {current_text(row)}\n"
            f"- Đề nghị sửa: {proposed_text(row)}")


def render_letter(proposals: dict, outline: dict) -> str:
    draft, letter = proposals["draft"], proposals.get("letter") or {}
    rows = sorted(_approved(proposals, outline), key=lambda r: r["order"])
    used = {r["opinion"] for r in rows}
    blocks = [f'# Ý kiến góp ý {draft["title"]}',
              f'**Kính gửi:** {letter.get("recipient") or WAITING.format("nơi nhận")}',
              f'Thực hiện {letter.get("request_ref") or WAITING.format("số và ngày văn bản đề nghị góp ý")} về việc '
              f'tham gia ý kiến vào {draft["title"]} ({draft["version"]}), {proposals["sender"]} có ý kiến như sau:',
              "## I. NHẬN XÉT CHUNG", *(letter.get("general_remarks") or [])]
    numbered = [o for i, o in enumerate(proposals.get("opinions") or [], start=1) if i in used]
    blocks.append("\n".join(f'{n}. **{o["statement"].strip().rstrip(".")}.** {(o.get("summary") or "").strip()}'.rstrip()
                            for n, o in enumerate(numbered, start=1)))
    blocks.append("## II. GÓP Ý CỤ THỂ")
    groups: dict[tuple, list[dict]] = {}
    for r in rows:
        loc = r["row"]["location"]
        groups.setdefault((loc.get("part"), loc["section"]), []).append(r["row"])
    for n, ((part, section), items) in enumerate(groups.items(), start=1):
        place = ", ".join(p for p in (part, f'mục {section} "{items[0]["location"]["section_title"]}"') if p)
        blocks += [f"### {n}. {place}", *(_letter_item(row) for row in items)]
    blocks += ["## III. ĐỀ XUẤT, KIẾN NGHỊ",
               *(letter.get("recommendations") or [WAITING.format("đề xuất, kiến nghị")])]
    return "\n\n".join(b for b in blocks if b) + "\n"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("proposals")
    parser.add_argument("--outline")
    parser.add_argument("--remarks", help="file đích của bài phát biểu")
    parser.add_argument("--letter", help="file đích của văn bản góp ý")
    parser.add_argument("--rate", type=int, default=250, help="từ một phút")
    args = parser.parse_args(argv)
    try:
        proposals, outline = cp.load_pair(Path(args.proposals), Path(args.outline) if args.outline else None)
    except cp.ShapeError as exc:
        print(f"DỪNG: bảng sai khuôn, {exc}. Khuôn ở templates/draft-comment/proposals.json.", file=sys.stderr)
        return 3
    except (OSError, json.JSONDecodeError) as exc:
        print(f"DỪNG: không đọc được bảng hoặc bảng bố cục: {exc}", file=sys.stderr)
        return 3
    report = cp.check(proposals, outline)
    if report["errors"]:
        for f in report["errors"]:
            print(f'LỖI  ý kiến {f["opinion"]}, dòng {f["row"]}  [{f["code"]}]  {f["message"]}', file=sys.stderr)
        print("DỪNG: bảng còn lỗi, chưa sinh văn bản nào.", file=sys.stderr)
        return 4
    skipped = len(report["warnings"])
    if skipped == len(report["rows"]):
        print("DỪNG: chưa có dòng nào được Giám đốc duyệt.", file=sys.stderr)
        return 4
    for target, render in ((args.remarks, lambda: render_remarks(proposals, outline, args.rate)),
                           (args.letter, lambda: render_letter(proposals, outline))):
        if target:
            Path(target).write_text(render(), encoding="utf-8")
            print(f"đã sinh {target}")
    if skipped:
        print(f"Bỏ qua {skipped} dòng chưa duyệt.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
