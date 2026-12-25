"""Soát tờ phân tích vấn đề của skill solve-problem, và dựng bản một trang cho người đọc.

  check  <to-phan-tich.json>   in từng lỗi; mã thoát 0 khi sạch, 1 khi còn lỗi, 2 khi không đọc được file
  render <to-phan-tich.json>   in bản markdown một trang ra stdout; tờ còn lỗi thì in lỗi ra stderr, mã thoát 1

Tờ phân tích là một JSON, bộ xương ở templates/problem-sheet/problem-sheet.json:
  problem, goal, tool_assumed
  beliefs: [{id, text, status: checked | inherited, evidence}]
  limits:  [{text, origin, set_by, kind: real | inherited}]
  options: [{name, built_from: [id của dòng checked], in_use, small_test,
             trim: {requirements, delete, simplify, accelerate, automate}}]
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

BELIEF_STATUSES = ("checked", "inherited")
LIMIT_KINDS = ("real", "inherited")
TRIM_STEPS = ("requirements", "delete", "simplify", "accelerate", "automate")
STEP_LABELS = {
    "requirements": "Hỏi lại yêu cầu",
    "delete": "Xóa phần thừa",
    "simplify": "Đơn giản hóa",
    "accelerate": "Tăng tốc",
    "automate": "Tự động hóa",
}
STATUS_LABELS = {"checked": "Đã kiểm", "inherited": "Thừa hưởng"}
KIND_LABELS = {"real": "Thật", "inherited": "Thừa hưởng"}


def _text(value: object) -> str:
    return value.strip() if isinstance(value, str) else ""


def _normalized(value: object) -> str:
    return " ".join(_text(value).casefold().split()).rstrip(".!?;, ")


def _label(labels: dict[str, str], value: object) -> str:
    return labels.get(value, "") if isinstance(value, str) else ""


def _rows(sheet: dict, key: str) -> list[tuple[int, dict]]:
    """Các dòng là đối tượng của một danh sách, kèm số thứ tự tính từ 1 trong tờ."""
    value = sheet.get(key)
    if not isinstance(value, list):
        return []
    return [(i, row) for i, row in enumerate(value, 1) if isinstance(row, dict)]


def _check_shape(sheet: dict) -> list[str]:
    errors = []
    for key in ("beliefs", "limits", "options"):
        value = sheet.get(key)
        if key in sheet and not isinstance(value, list):
            errors.append(f"{key}: phải là một danh sách")
        elif isinstance(value, list):
            errors += [f"{key} dòng {i}: phải là một đối tượng JSON"
                       for i, row in enumerate(value, 1) if not isinstance(row, dict)]
    return errors


def _check_goal(sheet: dict) -> list[str]:
    errors = [f"{key}: còn trống" for key in ("problem", "goal") if not _text(sheet.get(key))]
    goal, tool = _normalized(sheet.get("goal")), _normalized(sheet.get("tool_assumed"))
    if goal and goal == tool:
        errors.append("goal: đang ghi đúng công cụ định dùng; viết lại thành kết quả cần đạt")
    return errors


def _check_beliefs(beliefs: list[tuple[int, dict]]) -> list[str]:
    if not beliefs:
        return ["beliefs: chưa có dòng nào"]
    errors, seen = [], set()
    for i, b in beliefs:
        bid = _text(b.get("id"))
        label = bid or f"dòng {i}"
        if not bid:
            errors.append(f"beliefs {label}: thiếu mã ở id")
        elif bid in seen:
            errors.append(f"beliefs {label}: mã dòng trùng với một dòng trước")
        seen.add(bid)
        if not _text(b.get("text")):
            errors.append(f"beliefs {label}: thiếu nội dung")
        if b.get("status") not in BELIEF_STATUSES:
            errors.append(f"beliefs {label}: chưa đánh dấu status là {' hoặc '.join(BELIEF_STATUSES)}")
        elif b["status"] == "checked" and not _text(b.get("evidence")):
            errors.append(f"beliefs {label}: đánh dấu đã kiểm mà thiếu nguồn ở evidence")
    if not any(b.get("status") == "inherited" for _, b in beliefs):
        errors.append("beliefs: chưa tìm ra dòng thừa hưởng nào; liệt kê lại, gồm cả cách làm đang định chép")
    return errors


def _check_limits(limits: list[tuple[int, dict]]) -> list[str]:
    if not limits:
        return ["limits: chưa có giới hạn nào; ghi ít nhất giới hạn đang chặn lời giải"]
    errors = []
    for i, lim in limits:
        if not _text(lim.get("text")):
            errors.append(f"limits dòng {i}: thiếu nội dung")
        if not _text(lim.get("origin")):
            errors.append(f"limits dòng {i}: thiếu nguồn gốc ở origin")
        if lim.get("kind") not in LIMIT_KINDS:
            errors.append(f"limits dòng {i}: kind phải là {' hoặc '.join(LIMIT_KINDS)}")
    return errors


def _check_option(opt: dict, label: str, status_by_id: dict[str, object]) -> list[str]:
    errors = []
    built_from = opt.get("built_from") if isinstance(opt.get("built_from"), list) else []
    if not built_from:
        errors.append(f"options {label}: built_from chưa trỏ tới dòng đã kiểm nào")
    for bid in built_from:
        if not isinstance(bid, str) or bid not in status_by_id:
            errors.append(f"options {label}: built_from trỏ tới {bid}, dòng này không có trong beliefs")
        elif status_by_id[bid] != "checked":
            errors.append(f"options {label}: dựng trên {bid}, dòng này chưa được kiểm")
    if not isinstance(opt.get("in_use"), bool):
        errors.append(f"options {label}: in_use phải là true (đang có người dùng) hoặc false (chưa ai dùng)")
    if not _text(opt.get("small_test")):
        errors.append(f"options {label}: thiếu phép thử cỡ nhỏ ở small_test")
    trim = opt.get("trim") if isinstance(opt.get("trim"), dict) else {}
    missing = [step for step in TRIM_STEPS if not _text(trim.get(step))]
    if missing:
        errors.append(f"options {label}: trim còn thiếu bước {', '.join(missing)}")
    return errors


def _check_options(options: list[tuple[int, dict]], beliefs: list[tuple[int, dict]]) -> list[str]:
    if not options:
        return ["options: chưa có phương án nào"]
    status_by_id = {_text(b.get("id")): b.get("status") for _, b in beliefs if _text(b.get("id"))}
    errors = []
    for i, opt in options:
        name = _text(opt.get("name"))
        if not name:
            errors.append(f"options dòng {i}: thiếu tên phương án")
        errors.extend(_check_option(opt, name or f"dòng {i}", status_by_id))
    if not any(opt.get("in_use") is False for _, opt in options):
        errors.append("options: chưa có phương án nào chưa ai dùng (in_use: false)")
    return errors


def check_sheet(sheet: object) -> list[str]:
    """Trả danh sách lỗi của tờ phân tích; danh sách rỗng nghĩa là tờ đã đủ."""
    if not isinstance(sheet, dict):
        return ["tờ phân tích phải là một đối tượng JSON"]
    beliefs = _rows(sheet, "beliefs")
    return _check_goal(sheet) + _check_shape(sheet) + _check_beliefs(beliefs) \
        + _check_limits(_rows(sheet, "limits")) + _check_options(_rows(sheet, "options"), beliefs)


def _cell(value: object) -> str:
    """Chữ đặt được vào một ô bảng hay một dòng tiêu đề: một dòng, dấu gạch đứng đã thoát."""
    return " ".join(_text(value).split()).replace("\\", "\\\\").replace("|", "\\|")


def _table(header: tuple[str, ...], rows: list[tuple[str, ...]]) -> list[str]:
    lines = ["| " + " | ".join(header) + " |", "|" + "---|" * len(header)]
    return lines + ["| " + " | ".join(row) + " |" for row in rows] + [""]


def _render_option(opt: dict) -> list[str]:
    built_from = opt.get("built_from") if isinstance(opt.get("built_from"), list) else []
    trim = opt.get("trim") if isinstance(opt.get("trim"), dict) else {}
    return [f"### {_cell(opt.get('name'))}", ""] + _table(("Mục", "Nội dung"), [
        ("Tình trạng", "Đang có người dùng" if opt.get("in_use") is True else "Chưa ai dùng"),
        ("Dựng từ dòng", ", ".join(_cell(b) for b in built_from)),
        *((STEP_LABELS[step], _cell(trim.get(step))) for step in TRIM_STEPS),
        ("Phép thử cỡ nhỏ", _cell(opt.get("small_test"))),
    ])


def render_sheet(sheet: dict) -> str:
    """Dựng bản markdown một trang: vấn đề và mục tiêu, điều đang tin, giới hạn, phương án."""
    lines = ["# Tờ phân tích vấn đề", ""]
    lines += _table(("Mục", "Nội dung"), [
        ("Vấn đề", _cell(sheet.get("problem"))),
        ("Kết quả cần đạt", _cell(sheet.get("goal"))),
        ("Công cụ đang định dùng", _cell(sheet.get("tool_assumed"))),
    ])
    lines += ["## Điều đang tin về vấn đề", ""]
    lines += _table(("Mã", "Điều đang tin", "Đánh dấu", "Nguồn"), [
        (_cell(b.get("id")), _cell(b.get("text")), _label(STATUS_LABELS, b.get("status")), _cell(b.get("evidence")))
        for _, b in _rows(sheet, "beliefs")])
    lines += ["## Giới hạn và nguồn gốc", ""]
    lines += _table(("Giới hạn", "Từ đâu ra", "Ai đặt", "Loại"), [
        (_cell(lim.get("text")), _cell(lim.get("origin")), _cell(lim.get("set_by")), _label(KIND_LABELS, lim.get("kind")))
        for _, lim in _rows(sheet, "limits")])
    lines += ["## Phương án dựng từ các dòng đã kiểm", ""]
    for _, opt in _rows(sheet, "options"):
        lines += _render_option(opt)
    return "\n".join(lines)


def _load(path: Path) -> object:
    return json.loads(path.read_text(encoding="utf-8"))


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("cmd", choices=("check", "render"))
    parser.add_argument("sheet", type=Path)
    args = parser.parse_args(argv)
    try:
        sheet = _load(args.sheet)
    except (OSError, ValueError) as exc:
        print(f"Không đọc được tờ phân tích {args.sheet}: {exc}", file=sys.stderr)
        return 2
    errors = check_sheet(sheet)
    if errors and args.cmd == "render":
        print("Chưa dựng bản một trang vì tờ phân tích còn lỗi:", *errors, sep="\n", file=sys.stderr)
        return 1
    if args.cmd == "render":
        print(render_sheet(sheet))
        return 0
    print(*(errors or ["Tờ phân tích đã đủ."]), sep="\n")
    return 1 if errors else 0

if __name__ == "__main__":
    sys.exit(main())
