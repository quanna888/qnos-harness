# Rules

Cấu trúc hai lớp:

- `common/` — luật chung mọi ngôn ngữ, **luôn nạp** mọi phiên. Gồm cả `communication-style.md` (giao thức trả lời) và `behavior.md` (hành vi coding + workflow + task management).
- `<ngôn ngữ>/` (typescript, python, golang, rust, java, kotlin, swift, dart, cpp, csharp, php, perl, web) — mở rộng luật common, **chỉ nạp khi phiên đụng file khớp** `paths:` khai trong frontmatter từng file.

Quy ước:

- File ngôn ngữ mở đầu bằng dòng `> This file extends [common/xxx.md](../common/xxx.md) ...` và PHẢI có frontmatter `paths:`.
- Khi luật ngôn ngữ lệch luật common: luật ngôn ngữ thắng (specific overrides general).
- Rules = chuẩn/checklist áp rộng; Skills (`~/.claude/skills/`) = hướng dẫn sâu theo việc. Rules nói *what*, skills nói *how*.
- Thêm ngôn ngữ mới: tạo thư mục, mỗi file đủ 2 quy ước trên.

Nguồn gốc bộ rules: everything-claude-code (github.com/affaan-m/ECC), đã tinh chỉnh cá nhân. Bản đồ tổng: `~/.claude/CLAUDE.md`.
