#!/usr/bin/env python3
"""Hai lớp chấm bằng script của chặng 4 trong write-document: số và hình thức.

  numbers --dossier <thư mục hồ sơ> --draft <bản nội dung>
          -> báo số có trong bài mà file dữ liệu không có (quay về compute-derived)
  form    --dossier <thư mục hồ sơ> --draft <bản nội dung> --type <loại>
          -> báo khối bắt buộc còn thiếu theo gói khuôn (quay về draft-document)
Kết quả của mỗi lớp thay cho kết quả cũ của chính lớp đó trong findings.json.
Mã thoát: 0 = đạt; 1 = có lỗi hoặc không đọc được file; 2 = loại chưa đăng ký; 3 = gói khuôn thiếu file.

Loại văn bản có script soát riêng trong gói khuôn (ví dụ check_memo.py của tờ trình)
thì chạy script đó cho cả hai lớp; script này là mặc định cho loại chưa có script riêng.

Lớp số soát các số "có nghĩa": số có dấu ngăn nghìn, số từ bốn chữ số, số thập phân và tỷ
lệ phần trăm, kể cả số âm và số trong đề mục. Số được so theo GIÁ TRỊ với file dữ liệu, nên
"12,5%" khớp dòng ghi "12,5". Không soát: số đếm nhỏ dưới bốn chữ số không kèm %, số mục,
ngày tháng, số hiệu văn bản dạng 29/2026, và năm đứng ngay sau chữ "năm". Số viết kiểu Anh
(12.5%, 1,234,567) bị báo là sai kiểu viết.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from decimal import Decimal
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import evidence  # noqa: E402
import load_type_package  # noqa: E402

BACK_TO = {"numbers": "compute-derived", "form": "draft-document",
           "purpose": "lock-goal", "challenge": "draft-document", "voice": "draft-document"}
SIGN = r"(?<![\w.,/])[-−]?"
VN = r"(?:\d{1,3}(?:\.\d{3})+(?:,\d+)?|\d+,\d+)"
NUMBER = re.compile(
    SIGN + r"(?:" + VN + r"|\d+)\s?%"                 # tỷ lệ phần trăm
    r"|" + SIGN + VN + r"(?![\d/])"                    # có dấu ngăn nghìn hoặc dấu phẩy thập phân
    r"|" + SIGN + r"\d{4,}(?![\d/.,-])"               # số nguyên từ bốn chữ số
)
MALFORMED = re.compile(
    r"(?<![\w.,/])[-−]?\d+\.\d{1,2}\s?%"              # thập phân kiểu Anh kèm %
    r"|(?<![\w.,/])[-−]?\d{1,3}(?:,\d{3}){2,}(?![\d])"  # ngăn nghìn bằng dấu phẩy
)
SKIP = re.compile(
    r"\b\d{1,2}/\d{1,2}(?:/\d{2,4})?\b"               # ngày tháng
    r"|\b\d{4}-\d{2}(?:-\d{2})?\b"                    # ngày dạng ISO
    r"|\b\d{1,4}/\d{4}\b"                             # quý 3/2026, số hiệu 29/2026
    r"|(?i:\bnăm\s+)\d{4}\b"                          # năm 2027
)


def _value(token: str) -> Decimal | None:
    try:
        return evidence.to_number(token.replace("−", "-"))
    except evidence.EvidenceError:
        return None


def numbers_in(text: str) -> list[tuple[str, Decimal]]:
    """Các số có nghĩa trong một đoạn: (chuỗi như trong bài, giá trị)."""
    cleaned = MALFORMED.sub(" ", SKIP.sub(" ", text))
    found = []
    for m in NUMBER.finditer(cleaned):
        token = re.sub(r"\s", "", m.group(0))
        value = _value(token)
        if value is not None:
            found.append((token, value))
    return found


def malformed_in(text: str) -> list[str]:
    return [re.sub(r"\s", "", m.group(0)) for m in MALFORMED.finditer(SKIP.sub(" ", text))]


def allowed_values(rows: list[dict]) -> set[Decimal]:
    allowed: set[Decimal] = set()
    for row in rows:
        raw = row.get("value")
        if raw in (None, ""):
            continue
        direct = _value(str(raw))
        if direct is not None:
            allowed.add(direct)
        allowed.update(value for _, value in numbers_in(str(raw)))
    return allowed


def unknown_numbers(draft_text: str, rows: list[dict]) -> list[dict]:
    allowed = allowed_values(rows)
    found = []
    for lineno, line in enumerate(draft_text.splitlines(), 1):
        for token in malformed_in(line):
            found.append({"number": token, "line": lineno, "code": "malformed-number"})
        for token, value in numbers_in(line):
            if value not in allowed:
                found.append({"number": token, "line": lineno, "code": "unknown-number"})
    return found


def missing_blocks(draft_text: str, blocks: list[dict]) -> dict:
    report = {"errors": [], "warnings": []}
    for block in blocks:
        try:
            present = re.search(block["pattern"], draft_text, re.IGNORECASE | re.MULTILINE)
        except (KeyError, re.error) as exc:
            raise ValueError(f"Khối '{block.get('id', '?')}' trong gói khuôn khai pattern hỏng: {exc}") from exc
        if present:
            continue
        key = "errors" if block.get("level", "error") == "error" else "warnings"
        report[key].append({"id": block["id"], "label": block.get("label", block["id"])})
    return report


# Tên giải pháp viết dạng "Tên: Nghĩa": Tên giữ tầm và phạm vi việc lớn, Nghĩa là một câu
# có động từ nói việc gì thay đổi. Chỉ soát lần nhắc đầu của mỗi giải pháp.
_SO_THU_TU = {"nhất": 1, "một": 1, "hai": 2, "ba": 3, "bốn": 4, "tư": 4, "năm": 5, "sáu": 6}
_TEN_GIAI_PHAP = re.compile(
    r"Giải pháp\s+(?:thứ\s+)?(nhất|một|hai|ba|bốn|tư|năm|sáu|\d+)\s*(?:là|:)\s*", re.IGNORECASE)
NGHIA_TOI_THIEU = 6  # số chữ tối thiểu của phần Nghĩa


def unnamed_solutions(draft_text: str) -> list[dict]:
    """Lần nhắc đầu của mỗi giải pháp phải có dạng "Tên: Nghĩa", phần Nghĩa đủ một câu."""
    seen: set[int] = set()
    found = []
    for no, line in enumerate(draft_text.splitlines(), start=1):
        for m in _TEN_GIAI_PHAP.finditer(line):
            key = m.group(1).lower()
            so = _SO_THU_TU.get(key) or int(key)
            if so in seen:
                continue
            seen.add(so)
            rest = line[m.end():].lstrip("*").strip()
            ten, _, nghia = rest.partition(":")
            nghia = nghia.replace("*", "").strip(" .,;")
            if len(nghia.split()) < NGHIA_TOI_THIEU:
                found.append({"code": "solution-name-without-meaning", "where": f"dòng {no}",
                              "detail": f"giải pháp {so} «{ten.replace('*', '').strip()[:60]}» thiếu phần "
                                        f"nghĩa: viết «Tên: một câu nói việc gì thay đổi, từ đâu sang đâu»"})
    return found


def record(path: Path, layer: str, findings: list[dict]) -> list[dict]:
    """Ghi kết quả một lớp chấm vào findings.json, thay kết quả cũ của chính lớp đó."""
    path = Path(path)
    try:
        existing = json.loads(path.read_text(encoding="utf-8")) if path.exists() else []
    except ValueError:
        existing = []
    kept = [f for f in existing if isinstance(f, dict) and f.get("layer") != layer]
    merged = kept + [{"layer": layer, "back_to": BACK_TO[layer], **f} for f in findings]
    path.write_text(json.dumps(merged, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return merged


def _run_numbers(dossier: Path, draft: str) -> list[dict]:
    rows = evidence.load_rows(dossier / "evidence.json")
    return [{"code": f["code"], "where": f"dòng {f['line']}", "detail": f["number"]}
            for f in unknown_numbers(draft, rows)]


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("cmd", choices=("numbers", "form"))
    p.add_argument("--dossier", required=True)
    p.add_argument("--draft", required=True)
    p.add_argument("--type", dest="type_key")
    p.add_argument("--run")
    args = p.parse_args(argv)
    dossier = Path(args.dossier)
    try:
        draft = Path(args.draft).read_text(encoding="utf-8")
        if args.cmd == "numbers":
            findings = _run_numbers(dossier, draft)
        else:
            if not args.type_key:
                p.error("lệnh form cần --type")
            pkg = load_type_package.load(args.type_key)
            if pkg.get("missing_files"):
                print(f"DỪNG: gói khuôn trỏ file không tồn tại: {pkg['missing_files']}", file=sys.stderr)
                return 3
            report = missing_blocks(draft, pkg["blocks"])
            findings = [{"code": "missing-block", "where": "cả bài", "detail": b["label"]} for b in report["errors"]]
            findings += unnamed_solutions(draft)
            for b in report["warnings"]:
                print(f"CẢNH BÁO: nên có khối {b['label']}", file=sys.stderr)
    except load_type_package.UnknownType as exc:
        print(f"DỪNG: {exc}", file=sys.stderr)
        return 2
    except OSError as exc:
        print(f"LỖI: không đọc được file: {exc.filename}: {exc.strerror}", file=sys.stderr)
        return 1
    except (evidence.EvidenceError, ValueError) as exc:
        print(f"LỖI: {exc}", file=sys.stderr)
        return 1
    record(dossier / "findings.json", args.cmd, findings)
    print(json.dumps(findings, ensure_ascii=False, indent=2))
    return 1 if findings else 0


if __name__ == "__main__":
    sys.exit(main())
