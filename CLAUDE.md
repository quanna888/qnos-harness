# qnos-harness — luật làm việc trong repo

Repo này là BẢN GỐC duy nhất của harness vận hành vault QN OS; vault chỉ nhận bản máy-sinh qua `make release`. Cấm sửa bản trong vault (`QN OS/.claude/` và các file mang `generated_from:`) — sửa ở đây rồi phát hành.

## Bản đồ thư mục

| Thư mục | Vai |
|---|---|
| `agents/` | Hợp đồng 7 mục của đội thợ (frontmatter `tools` + `model` là cưỡng chế cứng) |
| `skills/` | Quy trình từng loại việc — thân cho model, frontmatter cho máy chấm |
| `commands/` | Shim mỏng gọi máy trong phiên (`/hoc` …) — ruột ở Makefile/llmops, không chứa logic |
| `rules/` | Bản gốc luật vault — MỌI file bắt buộc có frontmatter `paths:` (luật chung dùng `"**/*"`; rule cấp project không có `paths:` sẽ KHÔNG được nạp) |
| `hooks/` | Script hook Claude Code (exit 2 = chặn; pass phải in marker `[qnos-harness] <id>: …`) |
| `manifests/` | `hooks.json` + `files.json` — danh mục cài; sửa danh mục ở ĐÂY, không hard-code vào install.py |
| `mcp-configs/` | Template MCP với placeholder env — TUYỆT ĐỐI không secret trong repo, không vật hóa |
| `examples/` | Ca mẫu đã nghiệm thu — chỉ đọc tham chiếu, không cài đi đâu |
| `workflows/` | Automation máy chạy: pre-commit chạy bộ đề, chuỗi trace → hoc → release |
| `plugins/` | Tài liệu + marketplace đóng gói plugin (manifest chuẩn ở `.claude-plugin/`) |
| `install/` | `install.py` (vật hóa theo manifest) + `release.py` (nghi thức 4 bước) |
| `llmops/` · `evals/` · `gates/` · `instincts/` · `traces/` | Máy chấm, bộ đề, cổng kiểm, kho instinct, vết chạy |

## Luật làm việc

1. **Sửa luật vault** → sửa file trong `rules/` rồi `make release` (bộ đề xanh + Giám đốc duyệt); KHÔNG sửa bản vật hóa trong vault.
2. **Chạy `make eval` trước khi commit** — pre-commit trong `workflows/` tự chặn commit đỏ.
3. **Bài học kỹ thuật mới** (bug thật tìm được khi build) → thành ca hồi quy trong `evals/deterministic/` hoặc `evals/dataset/` ngay trong cùng đợt sửa.
4. **Thêm/bớt hook hay file vật hóa** → sửa `manifests/*.json`; `install.py` chỉ đọc manifest.
5. **SoT thiết kế là ticket trong vault** (`QN OS/03 Projects/Harness vận hành vault/`) — đổi thiết kế thì sửa ticket trước, sửa code sau; `docs/` chỉ chứa tài liệu kỹ thuật nội bộ repo.
6. **Đặt tên skill và agent**: tên tiếng Anh, khuôn động từ cộng đối tượng (`review-document`, `write-ops-report`), chữ thường và gạch ngang, tối đa 64 ký tự, không chứa từ khóa dành riêng `claude` / `anthropic`; trường `name:` phải trùng tên thư mục skill hoặc tên file agent. Từ khóa kích hoạt bằng tiếng Việt nằm ở `description:`, không nằm ở tên. Skill nhập từ GitHub giữ nguyên tên gốc và PHẢI khai `source:` hoặc `upstream:` trong frontmatter để máy phân biệt với skill tự viết. Ba phép kiểm trong `evals/deterministic/test_agents_skills.py` chặn tên lệch.

7. **Tổ chức bên trong một skill** (bám khuôn thư mục của Anthropic, trang `platform.claude.com/docs/en/agents-and-tools/agent-skills/best-practices`, mục "Progressive disclosure patterns" và "Runtime environment"): gốc thư mục skill chỉ chứa `SKILL.md` và tài liệu kèm dạng markdown; **script chạy được (`.py` `.js` `.sh`) vào `scripts/`** · tài liệu tham chiếu dài vào `references/` · bộ xương chép-ra-rồi-sửa vào `templates/<tên-việc>/` · định nghĩa chuỗi bước vào `workflows/`. Tên thư mục con phải nói đúng vai của thứ bên trong, cấm tên tự chế theo ẩn dụ (`deck-harness` là ca đã sửa). `SKILL.md` PHẢI khai mọi file kèm và khi nào dùng — file không được nhắc trong `SKILL.md` thì phiên sau coi như không tồn tại. Skill nhập từ ngoài giữ layout của bản gốc. Hai phép kiểm trong `evals/deterministic/test_agents_skills.py` chặn tên thư mục con lạ và script để lạc ở gốc.

## Bảng lệnh

`make install` vật hóa vào vault · `make trace` gom vết + chấm · `make dashboard` / `make serve` xem khám nghiệm · `make eval` bộ đề máy · `make hoc` chưng vòng học · `make release` phát hành qua cổng (`YES=1` chỉ khi Giám đốc đã duyệt trước trong chat).
