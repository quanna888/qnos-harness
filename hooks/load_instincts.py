"""Hook SessionStart — tiêm instinct tin cậy cao vào đầu mỗi phiên vault.

Đọc kho vòng học (~/.config/qnos/instincts/instinct-store.jsonl), chọn instinct sống có tin cậy
đạt ngưỡng (tối đa 6 — quy ước chép từ everything-claude-code), in ra stdout:
Claude Code đưa stdout của hook SessionStart vào NGỮ CẢNH phiên — bài học các
phiên trước thành lời dặn tự động của phiên này.

Đây là cửa nạp đầu phiên: chỉ nạp bài KHÔNG có từ khóa kích hoạt (bài áp cho mọi
việc). Bài có từ khóa chờ ở cửa theo lệnh `load_instincts_for_prompt.py`, hiện ra
khi câu lệnh chứa từ khóa đó. Chính sách chọn ở `llmops.learning_loop.pick_to_inject`:
xoay vòng theo sổ lần nạp `~/.config/qnos/instincts/session-injected.json`, bài lâu
chưa được nạp đứng trước; mở lại phiên cũ thì nạp lại đúng bộ bài phiên đó đã có.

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
    data = hook_switch.read_stdin()
    injected = learning_loop.pick_for_session(
        learning_loop.read_store(), str(data.get("session_id", "")),
        str(data.get("source", "startup")))
    if not injected:
        sys.exit(0)
    print(f"[qnos-harness] load-instincts: {len(injected)} bài học từ kho vòng học "
          "(các phiên trước đúc lại — áp vào phiên này):")
    for i in injected:
        print(f"- {i['content']} (nguồn: {i['source']} · tin cậy {i['confidence']:.2f})")
    sys.exit(0)


if __name__ == "__main__":
    main()
