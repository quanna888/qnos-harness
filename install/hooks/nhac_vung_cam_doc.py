"""Hook PreToolUse (Read) — nhắc luật khi đọc `98 Ignore/` (thùng rác mềm của vault).

Không chặn cứng: luật vault cho phép đọc khi Giám đốc chỉ định trực tiếp tên file,
và máy không phân biệt được phiên có chỉ định hay không — nên chỉ nhắc (exit 0 + stderr).
Chỉ bật ở mức QNOS_HOOK_PROFILE=strict.
Đây là bản MÁY-SINH cấu hình: sửa ở qnos-harness rồi chạy `make install`, KHÔNG sửa trong vault.
"""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from install.hooks import hook_gate

HOOK_ID = "nhac-vung-cam-doc"
IGNORE_SEGMENT = "/98 Ignore/"


def main() -> None:
    if not hook_gate.enabled(HOOK_ID):
        sys.exit(0)

    fp = (hook_gate.read_stdin().get("tool_input") or {}).get("file_path", "")
    if fp and IGNORE_SEGMENT in fp:
        print("Nhắc luật vault: file này nằm trong 98 Ignore/ (thùng rác mềm — không tự "
              "đọc / tham chiếu / tổng hợp khi build context). Chỉ đọc tiếp nếu Giám đốc "
              "chỉ định trực tiếp tên file này; không suy luận mở rộng sang file khác trong đó.",
              file=sys.stderr)
    sys.exit(0)


if __name__ == "__main__":
    main()
