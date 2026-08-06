"""Hook SessionStart — tiêm instinct tin cậy cao vào đầu mỗi phiên vault.

Đọc kho vòng học (~/.config/qnos/instincts/instinct-store.jsonl), chọn instinct sống có tin cậy
đạt ngưỡng (tối đa 6 — quy ước chép từ everything-claude-code), in ra stdout:
Claude Code đưa stdout của hook SessionStart vào NGỮ CẢNH phiên — bài học các
phiên trước thành lời dặn tự động của phiên này.

Kho rỗng / chưa chưng cất → im lặng, không tốn một dòng ngữ cảnh.
Đây là bản MÁY-SINH cấu hình: sửa ở qnos-harness rồi `make release`, KHÔNG sửa trong vault.
"""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from hooks import hook_switch
from llmops import learning_loop

HOOK_ID = "load-instincts"


def main() -> None:
    if not hook_switch.enabled(HOOK_ID):
        sys.exit(0)
    tiem = learning_loop.chon_tiem(learning_loop.doc_kho())
    if not tiem:
        sys.exit(0)
    print(f"[qnos-harness] load-instincts: {len(tiem)} bài học từ kho vòng học "
          "(các phiên trước đúc lại — áp vào phiên này):")
    for i in tiem:
        print(f"- {i['noi_dung']} (nguồn: {i['nguon']} · tin cậy {i['tin_cay']:.2f})")
    sys.exit(0)


if __name__ == "__main__":
    main()
