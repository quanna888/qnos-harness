"""Hook PreToolUse (Write|Edit) — chặn sửa ĐÈ file gốc: template trong 99 Templates/
và file máy-sinh (frontmatter `do_not_edit: true` / `generated_from:`).

Ba ranh giới phạm vi (chốt ở ticket thiết kế trong vault, chép lại ở hooks/README.md):
  1. Chỉ bắt tool Write/Edit của model (sửa tay) — script sinh chạy qua Bash không thuộc phạm vi.
  2. `99 Templates/` chỉ chặn sửa đè file ĐANG TỒN TẠI; tạo template mới vẫn ghi được.
  3. `98 Ignore/` không nằm ở đây — thùng rác mềm chỉ bảo vệ chiều đọc (hook warn_no_read_zone).

Chặn = exit 2: tool không chạy, lý do trả về model để nó đổi hướng ngay trong phiên.
Đây là bản MÁY-SINH cấu hình: sửa ở qnos-harness rồi chạy `make install`, KHÔNG sửa trong vault.
"""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from hooks import hook_switch

HOOK_ID = "block-generated-file-edit"
TEMPLATE_SEGMENT = "/99 Templates/"


def _is_generated(fp: str) -> bool:
    """File có frontmatter đánh dấu máy-sinh không (do_not_edit: true / generated_from:)."""
    try:
        with open(fp, encoding="utf-8") as fh:
            if fh.readline().strip() != "---":
                return False
            for _ in range(40):
                line = fh.readline()
                if not line or line.strip() == "---":
                    return False
                if line.startswith("do_not_edit:") and "true" in line.lower():
                    return True
                if line.startswith("generated_from:"):
                    return True
    except OSError:
        pass
    return False


def main() -> None:
    if not hook_switch.enabled(HOOK_ID):
        sys.exit(0)

    fp = (hook_switch.read_stdin().get("tool_input") or {}).get("file_path", "")
    if not fp or not Path(fp).exists():
        sys.exit(0)  # file mới → không phải sửa đè, cho qua

    name = Path(fp).name
    if TEMPLATE_SEGMENT in fp:
        print(f"Hàng rào vùng cấm chặn: «{name}» là template gốc trong 99 Templates/ — "
              "cấm sửa đè (sửa gốc là phá template, mọi lần dùng sau đều sai). "
              "Cần bản dùng thì duplicate ra thư mục đích; thật sự cần sửa gốc thì xin phép "
              "Giám đốc rồi chạy phiên với QNOS_DISABLED_HOOKS=block-generated-file-edit.",
              file=sys.stderr)
        sys.exit(2)

    if _is_generated(fp):
        print(f"Hàng rào vùng cấm chặn: «{name}» là file MÁY-SINH "
              "(frontmatter do_not_edit/generated_from) — không vá tay, bản vá sẽ bị lần "
              "sinh sau đè mất. Muốn đổi nội dung: sửa script sinh trong repo nguồn rồi "
              "chạy sinh lại (script chạy qua Bash không bị hook này chặn).",
              file=sys.stderr)
        sys.exit(2)

    # Marker để vết: hook thoát 0 im lặng thì Claude Code KHÔNG ghi attachment —
    # "đã kiểm và cho qua" sẽ không phân biệt được với "không chạy" trên dashboard.
    print(f"[qnos-harness] {HOOK_ID}: đã kiểm «{name}» — cho qua")
    sys.exit(0)


if __name__ == "__main__":
    main()
