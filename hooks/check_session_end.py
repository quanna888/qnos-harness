"""Hook Stop — tổng kiểm kết phiên: khám lại MỌI file (C) đã ghi trong phiên,
còn lỗi lint máy thì chặn kết phiên (exit 2), model phải sửa xong mới được dừng.

Nguồn danh sách file = transcript của chính phiên (Claude Code đưa `transcript_path`
qua stdin) — máy ghi, không phải model tự khai. Chống kẹt vòng lặp vô hạn: khi
`stop_hook_active` = true (đã qua một vòng sửa ở cổng này) mà vẫn còn lỗi thì hạ
xuống cảnh báo và cho kết phiên — hook lint-on-write vẫn ép sửa ở từng lần ghi sau.
Đây là bản MÁY-SINH cấu hình: sửa ở qnos-harness rồi chạy `make install`, KHÔNG sửa trong vault.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from hooks import gate_call, hook_switch
from llmops import turn_checks
from llmops.config import WRITE_TOOLS

HOOK_ID = "check-session-end"


def changed_files(transcript_path: str) -> list[str]:
    """Bóc từ transcript các file_path mà tool ghi (Write/Edit/NotebookEdit) đã đụng,
    theo thứ tự xuất hiện, không trùng. Hàm thuần trên file — bộ đề kiểm trực tiếp."""
    seen: list[str] = []
    try:
        lines = Path(transcript_path).read_text(encoding="utf-8").splitlines()
    except OSError:
        return seen
    for line in lines:
        try:
            obj = json.loads(line)
        except (json.JSONDecodeError, ValueError):
            continue
        content = (obj.get("message") or {}).get("content")
        if not isinstance(content, list):
            continue
        for block in content:
            if not (isinstance(block, dict) and block.get("type") == "tool_use"):
                continue
            if block.get("name") not in WRITE_TOOLS:
                continue
            fp = (block.get("input") or {}).get("file_path")
            if fp and fp not in seen:
                seen.append(fp)
    return seen


def main() -> None:
    if not hook_switch.enabled(HOOK_ID):
        sys.exit(0)

    data = hook_switch.read_stdin()
    tp = data.get("transcript_path", "")
    if not tp or not Path(tp).exists():
        sys.exit(0)

    ea = hook_switch.enabled("lint-ea-artifact-on-write")
    loi_theo_file: list[str] = []
    n_kiem = 0
    for fp in changed_files(tp):
        if not turn_checks.lintable(fp) or not Path(fp).exists() or gate_call.is_wayfinder(fp):
            continue
        n_kiem += 1
        errors = gate_call.lint_errors(fp, ea=ea)
        if errors:
            loi_theo_file.append(f"«{Path(fp).name}»:\n" + "\n".join(errors))

    if not loi_theo_file:
        # Marker để vết: thoát 0 im lặng thì không có attachment — máy chấm mục
        # "tiêu chí dừng" cần thấy lần chạy này để phân biệt đạt với không-chạy
        print(f"[qnos-harness] {HOOK_ID}: kết phiên qua cổng — đã khám {n_kiem} file (C)")
        sys.exit(0)

    if data.get("stop_hook_active"):
        print("Cổng kết phiên: vẫn còn lỗi lint máy sau một vòng sửa — cho kết phiên kèm "
              "cảnh báo (tránh kẹt vòng lặp). Danh sách còn lại:\n" + "\n".join(loi_theo_file),
              file=sys.stderr)
        sys.exit(0)

    print("Cổng kết phiên chặn: các file sau còn lỗi lint máy, sửa xong mới kết phiên "
          "được:\n" + "\n".join(loi_theo_file), file=sys.stderr)
    sys.exit(2)


if __name__ == "__main__":
    main()
