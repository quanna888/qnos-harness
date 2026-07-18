"""Hook PostToolUse — chạy lint sau mỗi lần ghi file (C) trong vault, trả lỗi cho model tự sửa.

Claude Code gọi hook này sau mỗi Write/Edit, đưa JSON qua stdin (có tool_input.file_path).
Nếu file là (C) không thuộc thư mục miễn (Notes/Journals/Reviews/Templates/ADR/98 Ignore):
  1. chạy lint_van_ban (chuẩn văn bản chung)
  2. nếu là file EA (không phải artifact D): chạy ea_lint (mã hệ / bộ giải pháp)
Có lỗi → in ra stderr + exit 2: Claude Code đưa lỗi về cho model xử lý ngay trong phiên
(vòng tự sửa). Không lỗi / không thuộc diện / hook tự lỗi → exit 0 (fail open, không cản việc).

Đây là bản MÁY-SINH: sửa ở qnos-harness rồi chạy `make install` lại, KHÔNG sửa trong vault.
"""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from gates import ea_lint
from llmops import checks
from llmops.config import EA_D_PATH, EA_DIR_SEGMENT, LINTER


def _is_wayfinder(fp: str) -> bool:
    """File wayfinder (map / ticket) có frontmatter `wayfinder:` — khuôn riêng
    (status open/closed, ngày, ghi vết quyết định là ĐẶC THÙ), nằm ngoài chuẩn văn bản (C)."""
    try:
        with open(fp, encoding="utf-8") as fh:
            if fh.readline().strip() != "---":
                return False
            for _ in range(30):
                line = fh.readline()
                if not line or line.strip() == "---":
                    return False
                if line.startswith("wayfinder:"):
                    return True
    except OSError:
        pass
    return False


def main() -> None:
    try:
        data = json.load(sys.stdin)
    except (json.JSONDecodeError, ValueError):
        sys.exit(0)

    fp = (data.get("tool_input") or {}).get("file_path", "")
    if not fp or not checks.lintable(fp) or not Path(fp).exists():
        sys.exit(0)
    if _is_wayfinder(fp):
        sys.exit(0)

    errors: list[str] = []

    try:
        proc = subprocess.run([sys.executable, str(LINTER), fp],
                              capture_output=True, text=True, timeout=60)
        if proc.returncode != 0:
            lines = [ln for ln in proc.stdout.splitlines() if ln.strip()]
            errors += ["  " + ln.strip() for ln in lines[1:]]  # bỏ dòng tiêu đề "✗ <file>"
    except (OSError, subprocess.SubprocessError):
        pass

    if EA_DIR_SEGMENT in fp and Path(fp).name != EA_D_PATH.name:
        try:
            for f in ea_lint.lint_file(fp):
                errors.append(f"  [{f['loai']}] {f['chi_tiet']}")
        except (OSError, ValueError):
            pass

    if errors:
        name = Path(fp).name
        print(f"Hàng rào chuẩn văn bản chặn: «{name}» còn lỗi lint máy. "
              f"Sửa các lỗi sau rồi ghi lại:\n" + "\n".join(errors), file=sys.stderr)
        sys.exit(2)
    sys.exit(0)


if __name__ == "__main__":
    main()
