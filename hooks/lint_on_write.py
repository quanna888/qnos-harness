"""Hook PostToolUse — chạy lint sau mỗi lần ghi file (C) trong vault, trả lỗi cho model tự sửa.

Claude Code gọi hook này sau mỗi Write/Edit, đưa JSON qua stdin (có tool_input.file_path).
Nếu file là (C) không thuộc thư mục miễn (Notes/Journals/Reviews/Templates/ADR/98 Ignore):
  1. chạy lint_document (chuẩn văn bản chung) — id hook: lint-on-write
  2. nếu là file EA (không phải artifact D): chạy lint_ea_artifact — id hook: lint-ea-artifact-on-write
Có lỗi → in ra stderr + exit 2: Claude Code đưa lỗi về cho model xử lý ngay trong phiên
(vòng tự sửa). Không lỗi / không thuộc diện / hook tự lỗi → exit 0 (fail open, không cản việc).

Hai id hook chung một script này — tắt riêng phần EA: QNOS_DISABLED_HOOKS=lint-ea-artifact-on-write.
Thân kiểm sống ở gate_calls.py (dùng chung với hook tổng kiểm kết phiên).
Đây là bản MÁY-SINH: sửa ở qnos-harness rồi chạy `make install` lại, KHÔNG sửa trong vault.
"""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from hooks import gate_calls, hook_gate
from llmops import checks

HOOK_ID = "lint-on-write"


def main() -> None:
    if not hook_gate.enabled(HOOK_ID):
        sys.exit(0)

    fp = (hook_gate.read_stdin().get("tool_input") or {}).get("file_path", "")
    if not fp or not checks.lintable(fp) or not Path(fp).exists():
        sys.exit(0)
    if gate_calls.is_wayfinder(fp):
        sys.exit(0)

    errors = gate_calls.lint_errors(fp, ea=hook_gate.enabled("lint-ea-artifact-on-write"))
    name = Path(fp).name
    if errors:
        print(f"Hàng rào chuẩn văn bản chặn: «{name}» còn lỗi lint máy. "
              f"Sửa các lỗi sau rồi ghi lại:\n" + "\n".join(errors), file=sys.stderr)
        sys.exit(2)
    # Marker để vết: thoát 0 im lặng thì không có attachment nào ghi lại lần kiểm này
    print(f"[qnos-harness] {HOOK_ID}: «{name}» sạch lint máy")
    sys.exit(0)


if __name__ == "__main__":
    main()
