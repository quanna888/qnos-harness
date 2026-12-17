"""Cổng bật/tắt hook theo mức chạy — dùng chung cho mọi hook, đọc biến môi trường.

QNOS_HOOK_PROFILE   = minimal | standard (mặc định) | strict
QNOS_DISABLED_HOOKS = danh sách id hook bị tắt, phân cách dấu phẩy
Quy ước chép từ everything-claude-code (ECC_HOOK_PROFILE / ECC_DISABLED_HOOKS), đổi tiền tố.
"""

from __future__ import annotations

import json
import os
import sys

_RANK = {"minimal": 0, "standard": 1, "strict": 2}

# id hook → mức chạy tối thiểu để hook bật (khai ở hooks/README.md mục Tùy biến)
_MIN_PROFILE = {
    "block-generated-file-edit": 0,   # an toàn — bật ở mọi mức
    "guard-agent-write-zone": 0,      # an toàn — hàng rào vùng ghi của agent, bật ở mọi mức
    "lint-on-write": 1,
    "lint-ea-artifact-on-write": 1,
    "check-session-end": 1,
    "check-reply": 1,             # model rẻ đọc lại câu trả lời cuối lượt, chặn cờ nặng
    "load-instincts": 1,           # tiêm bài học vòng học vào đầu phiên (bài không có từ khóa)
    "load-instincts-for-prompt": 1,  # tiêm bài học có từ khóa kích hoạt khớp câu lệnh vừa gõ
    "load-step-foundations": 1,  # nạp phép thử căn cứ cho bước kế tiếp của skill dạng đồ thị
    "catch-up-night-shift": 1,         # lưới chạy bù ca đêm — kích tiến trình nền khi quá hạn
    "warn-no-read-zone": 2,      # chỉ nhắc — mức strict mới bật
}


def enabled(hook_id: str) -> bool:
    disabled = {t.strip() for t in os.environ.get("QNOS_DISABLED_HOOKS", "").split(",") if t.strip()}
    if hook_id in disabled:
        return False
    profile = os.environ.get("QNOS_HOOK_PROFILE", "standard").strip().lower()
    return _RANK.get(profile, 1) >= _MIN_PROFILE.get(hook_id, 1)


def read_stdin() -> dict:
    """Đọc JSON Claude Code đưa qua stdin; đầu vào hỏng trả dict rỗng (fail open)."""
    try:
        return json.load(sys.stdin)
    except (json.JSONDecodeError, ValueError):
        return {}
