# Rules

Hai lớp:

- `common/` — luật chung mọi việc. Năm file nạp mọi phiên: `communication-style.md` (giao thức trả lời), `behavior.md` (cách làm việc, agent, ghi việc, git), `coding-style.md` (viết mã và tự soát), `testing.md`, `security.md`. Riêng `hooks.md` chỉ nạp khi đụng file hook hoặc settings.
- `<ngôn ngữ>/` (typescript, python, java, web) — mở rộng luật common, chỉ nạp khi phiên đụng file khớp `paths:` trong frontmatter.

Quy ước:

- File ngôn ngữ mở đầu bằng dòng `> This file extends [common/xxx.md](../common/xxx.md) ...` và PHẢI có frontmatter `paths:`.
- Luật ngôn ngữ lệch luật common thì luật ngôn ngữ thắng.
- Rules nói *what*, skills (`~/.claude/skills/`) nói *how*.

Nhà gốc: `qnos-harness/rules/user/`, phát hành ra `~/.claude/rules` bằng `make release`. Sửa ở nhà gốc, không sửa bản phát hành. Bảng điểm từng file luật chạy khi cần bằng `make tables` trong kho harness.
