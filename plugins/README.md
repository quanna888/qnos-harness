# plugins — đóng gói phân phối

Repo này đóng gói được thành plugin Claude Code chuẩn: manifest ở `.claude-plugin/plugin.json`; máy khác cài bằng cơ chế plugin (`/plugin` trong phiên tương tác, nguồn = đường dẫn repo hoặc marketplace.json ở đây).

Phạm vi plugin: `commands/` · `agents/` · `skills/` tự nạp theo chuẩn plugin. **Hooks và rules KHÔNG đi qua plugin** — chúng gắn vào vault cụ thể (settings.json + `.claude/rules/` của QN OS), máy nhận phải chạy `make install` / `make release` từ repo. Đây là giới hạn chủ đích: luật vault chỉ vào vault qua release gate có người duyệt.
