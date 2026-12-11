#!/usr/bin/env python3
"""Soát và tính file dữ liệu evidence.json của một văn bản (chặng 2 của write-document).

Mỗi dòng của file dữ liệu là một bằng chứng gắn với đúng một luận điểm trong
bảng mục tiêu goal.md. Ba lệnh:
  validate --dossier <thư mục hồ sơ>   -> soát khuôn, báo luận điểm chưa có bằng chứng, luận điểm bị bằng chứng trái
  missing  --dossier <thư mục hồ sơ>   -> gom bằng chứng đang chờ theo người giữ
  derive   --dossier <thư mục hồ sơ>   -> tính các dòng có công thức rồi ghi lại file
Mã thoát của validate: 0 = đúng khuôn; 1 = sai khuôn hoặc file hỏng; 4 = có bằng chứng trái
với luận điểm (quay về lock-goal). Luận điểm chưa có bằng chứng được báo trong kết quả nhưng
không đổi mã thoát, vì thiếu thì ghi thiếu chứ pipeline không dừng.

Số viết kiểu Việt Nam: dấu chấm ngăn nghìn, dấu phẩy thập phân, có thể kèm %. Số viết kiểu
khác (1.5, 1e5) bị từ chối để không đọc nhầm.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from decimal import ROUND_HALF_UP, Decimal
from pathlib import Path

SOURCE_KINDS = ("live", "owner-held", "vault", "external")
STATUSES = ("available", "waiting", "unreachable")
RELATIONS = ("supports", "contradicts")
OPS = ("sum", "diff", "ratio", "quotient", "product")
REQUIRED = ("id", "claim", "relation", "content", "source_kind", "status")
ENUMS = (("source_kind", SOURCE_KINDS), ("status", STATUSES), ("relation", RELATIONS))
HEADING = re.compile(r"^#{1,6}\s+(.*)$")
CLAIM_ROW = re.compile(r"^\|\s*(\d+)\s*\|\s*([^|]+?)\s*\|")
VN_NUMBER = re.compile(r"^-?(?:\d{1,3}(?:\.\d{3})+|\d+)(?:,\d+)?$")


class EvidenceError(Exception):
    """Lỗi dữ liệu trong file dữ liệu; thông điệp đọc được cho người."""


def goal_claims(goal_text: str) -> dict[str, str]:
    """Đọc bảng luận điểm dưới đề mục 'Mạch kể' của goal.md: số luận điểm -> câu luận điểm."""
    claims: dict[str, str] = {}
    in_section = False
    for line in goal_text.splitlines():
        heading = HEADING.match(line)
        if heading:
            in_section = heading.group(1).strip().lower().startswith("mạch kể")
            continue
        m = CLAIM_ROW.match(line) if in_section else None
        if m:
            claims[m.group(1)] = m.group(2)
    return claims


def _empty(value) -> bool:
    return value is None or value == ""


def _formula_errors(rid: str, formula) -> list[str]:
    if not isinstance(formula, dict) or formula.get("op") not in OPS \
            or not isinstance(formula.get("of"), list) or not formula["of"]:
        return [f"{rid}: formula phải có op thuộc {list(OPS)} và of là danh sách mã dòng không rỗng"]
    return []


def validate(rows: list[dict], claims: dict[str, str]) -> dict:
    errors: list[str] = []
    seen: set = set()
    for i, row in enumerate(rows, 1):
        rid = row.get("id") or f"dòng {i}"
        if row.get("id") in seen:
            errors.append(f"{rid}: mã dòng trùng với một dòng trước")
        seen.add(row.get("id"))
        for field in REQUIRED:
            if _empty(row.get(field)):
                errors.append(f"{rid}: thiếu trường {field}")
        for field, allowed in ENUMS:
            if not _empty(row.get(field)) and row[field] not in allowed:
                errors.append(f"{rid}: {field} '{row[field]}' ngoài bộ {list(allowed)}")
        if not _empty(row.get("claim")) and str(row["claim"]) not in claims:
            errors.append(f"{rid}: luận điểm '{row['claim']}' không có trong bảng mục tiêu")
        if row.get("status") == "available" and _empty(row.get("value")) and "formula" not in row:
            errors.append(f"{rid}: status available nhưng chưa có giá trị")
        if row.get("status") == "waiting" and _empty(row.get("owner")):
            errors.append(f"{rid}: status waiting phải ghi owner là người giữ bằng chứng")
        if "formula" in row:
            errors.extend(_formula_errors(rid, row["formula"]))
    held = [r for r in rows if r.get("status") == "available"]
    supported = {str(r.get("claim")) for r in held if r.get("relation") == "supports"}
    contradicted = {str(r.get("claim")) for r in held if r.get("relation") == "contradicts"}
    return {
        "errors": errors,
        "claims_without_evidence": [c for c in claims if c not in supported],
        "contradicted_claims": [c for c in claims if c in contradicted],
    }


def missing_by_owner(rows: list[dict]) -> dict[str, list[dict]]:
    grouped: dict[str, list[dict]] = {}
    for row in rows:
        if row.get("status") == "waiting":
            grouped.setdefault(row.get("owner") or "chưa rõ người giữ", []).append(row)
    return grouped


def to_number(value) -> Decimal:
    """Đọc số viết kiểu Việt Nam; từ chối mọi dạng khác bằng EvidenceError."""
    text = re.sub(r"\s", "", str(value)).rstrip("%")
    if not VN_NUMBER.match(text):
        raise EvidenceError(
            f"Không đọc được số từ giá trị '{value}': cần dấu chấm ngăn nghìn và dấu phẩy thập phân")
    return Decimal(text.replace(".", "").replace(",", "."))


def format_number(n: Decimal) -> str:
    """Viết số kiểu Việt Nam, giữ phần thập phân, bỏ số 0 thừa ở cuối."""
    text = format(n.normalize(), "f")
    sign = "-" if text.startswith("-") else ""
    whole, _, frac = text.lstrip("-").partition(".")
    grouped = f"{int(whole):,}".replace(",", ".")
    return sign + grouped + (f",{frac}" if frac else "")


def _compute(rid: str, formula: dict, operands: list[Decimal]) -> str:
    op = formula["op"]
    if op == "sum":
        return format_number(sum(operands, Decimal(0)))
    if op == "product":
        result = Decimal(1)
        for operand in operands:
            result *= operand
        return format_number(result.quantize(Decimal("0.1"), rounding=ROUND_HALF_UP))
    if len(operands) != 2:
        raise EvidenceError(f"{rid}: công thức '{op}' cần đúng hai dòng, đang có {len(operands)}")
    if op == "diff":
        return format_number(operands[0] - operands[1])
    if operands[1] == 0:
        raise EvidenceError(f"{rid}: công thức {op} chia cho dòng có giá trị 0")
    if op == "quotient":
        return format_number((operands[0] / operands[1]).quantize(Decimal("0.1"), rounding=ROUND_HALF_UP))
    pct = (operands[0] / operands[1] * 100).quantize(Decimal("0.1"), rounding=ROUND_HALF_UP)
    return format_number(pct) + "%"


def derive(rows: list[dict]) -> list[dict]:
    """Tính các dòng có trường formula theo thứ tự phụ thuộc. Trả danh sách dòng mới, không sửa đầu vào."""
    by_id: dict = {}
    for row in rows:
        if not isinstance(row, dict) or _empty(row.get("id")):
            raise EvidenceError("Mỗi dòng của file dữ liệu phải là một object có trường id")
        by_id[row["id"]] = row
    done: dict = {}
    visiting: set = set()

    def value_of(rid) -> str:
        if rid in done:
            return done[rid]
        row = by_id.get(rid)
        if row is None:
            raise EvidenceError(f"Công thức trỏ dòng '{rid}' không có trong file dữ liệu")
        if "formula" not in row:
            if _empty(row.get("value")):
                raise EvidenceError(f"Công thức trỏ dòng '{rid}' chưa có số")
            done[rid] = row["value"]
            return done[rid]
        problems = _formula_errors(rid, row["formula"])
        if problems:
            raise EvidenceError(problems[0])
        if rid in visiting:
            raise EvidenceError(f"{rid}: các công thức trỏ vòng vào nhau")
        visiting.add(rid)
        operands = [to_number(value_of(ref)) for ref in row["formula"]["of"]]
        visiting.discard(rid)
        done[rid] = _compute(rid, row["formula"], operands)
        return done[rid]

    out = []
    for row in rows:
        if "formula" in row:
            out.append({**row, "value": value_of(row["id"]), "status": "available"})
        else:
            out.append(dict(row))
    return out


def load_rows(path: Path) -> list[dict]:
    try:
        rows = json.loads(Path(path).read_text(encoding="utf-8"))
    except OSError as exc:
        raise EvidenceError(f"Không đọc được file dữ liệu {path}: {exc.strerror}") from exc
    except ValueError as exc:
        raise EvidenceError(f"File dữ liệu {path} không phải JSON hợp lệ: {exc}") from exc
    if not isinstance(rows, list) or not all(isinstance(r, dict) for r in rows):
        raise EvidenceError(f"File dữ liệu {path} phải là một danh sách các object")
    return rows


def load_claims(dossier: Path) -> dict[str, str]:
    try:
        claims = goal_claims((Path(dossier) / "goal.md").read_text(encoding="utf-8"))
    except OSError as exc:
        raise EvidenceError(f"Không đọc được goal.md trong {dossier}: {exc.strerror}") from exc
    if not claims:
        raise EvidenceError("goal.md chưa có luận điểm nào dưới đề mục 'Mạch kể'")
    return claims


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("cmd", choices=("validate", "missing", "derive"))
    p.add_argument("--dossier", required=True)
    p.add_argument("--run")
    args = p.parse_args(argv)
    dossier = Path(args.dossier)
    path = dossier / "evidence.json"
    try:
        rows = load_rows(path)
        if args.cmd == "validate":
            report = validate(rows, load_claims(dossier))
            print(json.dumps(report, ensure_ascii=False, indent=2))
            if report["errors"]:
                return 1
            return 4 if report["contradicted_claims"] else 0
        if args.cmd == "missing":
            print(json.dumps(missing_by_owner(rows), ensure_ascii=False, indent=2))
            return 0
        path.write_text(json.dumps(derive(rows), ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        print(path)
        return 0
    except EvidenceError as exc:
        print(f"LỖI: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
