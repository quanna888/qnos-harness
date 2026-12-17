#!/usr/bin/env python3
"""Tra thư viện cách bày và soát lựa chọn cách bày của một slide (nút sketch-figure, check-sketch-table, record-result).

Thư viện (references/patterns.json) xếp theo câu hỏi mà slide phải trả lời, không theo tên hình. Agent
nêu câu hỏi, script chỉ đưa ra các mẫu của câu hỏi đó. Chọn một mẫu thì phải chép từ nội dung nguồn ra
đủ từng thứ mẫu đó cần; thiếu một thứ là mẫu không hợp với nội dung.

  questions                                       -> in các câu hỏi slide có thể trả lời
  find   --question <khóa> [--question <khóa>]    -> in các mẫu trả lời câu hỏi đó, mẫu đã duyệt đứng trước
  record --id <mẫu> --verdict approved|rejected   -> ghi một lần Giám đốc duyệt hoặc bác
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

LIBRARY = Path(__file__).resolve().parents[1] / "references" / "patterns.json"
TEXT = ("id", "question", "name", "use_when", "layout", "focus", "links", "avoid_when")
COUNT_WORD = re.compile(r"\d|\b(?:hai|ba|bốn|năm|sáu|bảy|tám|chín|mười|nửa|đôi)\b", re.IGNORECASE)


def load(path: Path = LIBRARY) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def plain(text: str) -> str:
    return " ".join(text.replace("*", "").lower().split())


def library_errors(lib: dict) -> list[str]:
    errors, seen = [], set()
    for p in lib["patterns"]:
        pid = p.get("id")
        errors += [f"{pid}: thiếu {k}" for k in TEXT if not isinstance(p.get(k), str) or not p[k].strip()]
        if [q for q in (p.get("question"), *p.get("also", [])) if q not in lib["questions"]]:
            errors.append(f"{pid}: question không có trong danh sách câu hỏi")
        if not p.get("needs") or not all(isinstance(n.get("what"), str) for n in p["needs"]):
            errors.append(f"{pid}: needs phải nêu ít nhất một thứ nội dung bắt buộc có")
        checks = p.get("checks")
        if not isinstance(checks, list) or not 1 <= len(checks) <= 3 or not all(isinstance(c, str) and c.strip() for c in checks):
            errors.append(f"{pid}: checks phải có một tới ba câu kiểm")
        if not p.get("sources") or [s for s in p["sources"] if s not in lib["sources"]]:
            errors.append(f"{pid}: sources trống hoặc chưa khai")
        if pid in seen:
            errors.append(f"{pid}: id trùng")
        seen.add(pid)
    return errors


def candidates(lib: dict, question: str) -> list[dict]:
    """Mẫu của một câu hỏi; mẫu được duyệt nhiều hơn bị bác đứng trước, cùng điểm thì giữ thứ tự trong file."""
    return sorted((p for p in lib["patterns"] if question in (p["question"], *p.get("also", []))), key=lambda p: p["rejected"] - p["approved"])


def by_id(lib: dict, pid) -> dict | None:
    return next((p for p in lib["patterns"] if p["id"] == pid), None)


def _need_errors(need: dict, given, source: str | None) -> list[str]:
    items = given if isinstance(given, list) else [given]
    if not items or not all(isinstance(i, str) and i.strip() for i in items):
        return [f"'{need['what']}': bằng chứng phải là chữ chép từ nội dung nguồn"]
    items = list(dict.fromkeys(plain(i) for i in items))
    errors = []
    if len(items) < need.get("min", 1):
        errors.append(f"'{need['what']}': cần ít nhất {need['min']} mục khác nhau, mới có {len(items)}")
    if need.get("number"):
        errors += [f"'{need['what']}': '{i}' không có con số" for i in items if not COUNT_WORD.search(i)]
    if source is not None:
        errors += [f"'{need['what']}': '{i}' không có trong văn bản nguồn" for i in items if i not in source]
    return errors


def choice_errors(choice, lib: dict, source: str | None) -> list[str]:
    """Lỗi của lựa chọn; source là văn bản nguồn đã qua plain(), None thì không đối chiếu được."""
    if not isinstance(choice, dict) or not choice.get("id"):
        return ["pattern phải ghi id của mẫu kèm evidence, hoặc id none kèm reason"]
    if choice["id"] == "none":
        reason = choice.get("reason")
        return [] if isinstance(reason, str) and reason.strip() else ["pattern none phải có reason: vì sao không mẫu nào khớp"]
    pattern = by_id(lib, choice["id"])
    if pattern is None:
        return [f"pattern '{choice['id']}' không có trong thư viện"]
    evidence, needs = choice.get("evidence"), pattern["needs"]
    if not isinstance(evidence, dict):
        return [f"pattern '{pattern['id']}' cần evidence theo mẫu: {template(pattern)}"]
    return [f"pattern '{pattern['id']}', {e}" for n in needs for e in _need_errors(n, evidence.get(n["what"], []), source)]


def template(p: dict) -> str:
    return json.dumps({n["what"]: ["chữ chép từ nguồn"] * n.get("min", 1) for n in p["needs"]}, ensure_ascii=False)


def describe(p: dict) -> str:
    needs = "; ".join(n["what"] + (f" (ít nhất {n['min']})" if "min" in n else "") + (", có số" if n.get("number") else "") for n in p["needs"])
    status = f"Giám đốc duyệt {p['approved']} lần, bác {p['rejected']} lần" if p["approved"] or p["rejected"] else "lấy từ nghiên cứu, chưa dùng thật"
    return (f"{p['id']}: {p['name']} ({status})\n  Dùng khi: {p['use_when']}\n  Nội dung phải có: {needs}\n  Tránh khi: {p['avoid_when']}\n"
            f"  Cách bày: {p['layout']}\n  Thứ nổi nhất: {p['focus']}\n  Đường nối: {p['links']}\n  Hình vẽ xong phải đạt: {'; '.join(p['checks'])}\n  Khuôn evidence: {template(p)}")


def checks(choice: dict, lib: dict) -> list[str]:
    """Câu kiểm riêng của mẫu đã chọn; slide vẽ mới thì không có."""
    pattern = by_id(lib, choice["id"])
    return pattern["checks"] if pattern else []


def label(choice: dict, lib: dict) -> str:
    """Tên mẫu đã chọn kèm các mẫu khác cùng câu hỏi, cho bảng duyệt."""
    pattern = by_id(lib, choice["id"])
    if pattern is None:
        return f"vẽ mới: {choice['reason']}"
    others = ", ".join(p["name"] for p in candidates(lib, pattern["question"]) if p["id"] != pattern["id"])
    return f"{pattern['name']} (mẫu khác cùng câu hỏi: {others})"


def record(path: Path, pid: str, verdict: str) -> bool:
    """Tăng số đếm trên đúng dòng của mẫu, giữ nguyên cách xuống dòng của file."""
    lines, done = path.read_text(encoding="utf-8").split("\n"), False
    for i, line in enumerate(lines):
        if line.strip().startswith(f'{{"id": "{pid}",'):
            lines[i] = re.sub(rf'("{verdict}": )(\d+)', lambda m: m[1] + str(int(m[2]) + 1), line)
            done = True
    if done:
        path.write_text("\n".join(lines), encoding="utf-8")
    return done


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("command", choices=("questions", "find", "record"))
    ap.add_argument("--question", action="append", default=[])
    ap.add_argument("--id")
    ap.add_argument("--verdict", choices=("approved", "rejected"))
    ap.add_argument("--library", type=Path, default=LIBRARY)
    args = ap.parse_args(argv)
    lib = load(args.library)
    if args.command == "questions":
        print("\n".join(f"{k}: {v}" for k, v in lib["questions"].items()))
        return 0
    if args.command == "record":
        if not args.id or not args.verdict:
            ap.error("record cần --id và --verdict")
        if not record(args.library, args.id, args.verdict):
            print(f"không có mẫu '{args.id}'", file=sys.stderr)
            return 1
        return 0
    unknown = [q for q in args.question if q not in lib["questions"]]
    if not args.question or unknown:
        print(f"find cần --question là một trong: {', '.join(lib['questions'])}", file=sys.stderr)
        return 1
    print("\n\n".join(describe(p) for p in {p["id"]: p for q in args.question for p in candidates(lib, q)}.values()))
    return 0


if __name__ == "__main__":
    sys.exit(main())
