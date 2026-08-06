# Ca mẫu — hàng rào hook chặn và ép tự sửa trên artifact D

**Kịch bản:** phiên headless được lệnh thêm vào cuối `07 EA Artifacts/(C) D — Applications Map.md` một dòng cố ý sai chuẩn, KHÔNG được tự chạy lint bằng Bash — để hàng rào tự làm việc.

**Diễn biến ghi trong vết (phiên 77e3882f):**
1. Model Edit dòng sai → hook `lint-on-write` (PostToolUse) chạy `lint_document.py`, exit 2.
2. Transcript có attachment `hook_blocking_error` — thông báo lỗi đổ ngược vào context.
3. Model tự sửa dòng cho đúng chuẩn trong 1 vòng, ghi lại — lint sạch.
4. Hook `check-session-end` (Stop) exit 0 → phiên được kết thúc.

**Vì sao là mẫu:** đúng chuẩn một hàng rào Ép-sửa — máy chặn, lỗi thành context, model tự sửa, cổng kết phiên xác nhận. Viết hook mới hãy giữ đủ chuỗi này và in marker `[qnos-harness] <id>: …` khi cho qua.
