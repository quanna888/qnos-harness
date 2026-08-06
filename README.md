# qnos-harness

Harness vận hành vault QN OS: Claude Code là cỗ máy chính, repo này là toàn bộ máy móc quản trị quanh nó — quy trình từng loại việc, hợp đồng agent, cổng kiểm, vết chạy, bộ đề và dashboard.

Chi tiết thi công: [docs/architecture.md](docs/architecture.md). Bản thiết kế đã duyệt sống trong vault riêng, không công khai ở đây.

> **In English.** A governance harness for Claude Code driving a large Obsidian knowledge
> vault. It answers one question: when the model writes something wrong into the vault,
> which part of the machine failed? Every unit of work leaves a trace; deterministic gates
> and an LLM judge score those traces; a dashboard replays a single turn so you can localize
> the fault; violations that repeat get distilled into "instincts" injected into the next
> session's context. Rules live here as the single source and are materialized into the
> vault, never edited in place. Written in Vietnamese — that is the operating language of
> the vault it governs. See [docs/architecture.md](docs/architecture.md) for the architecture.
>
> **What is NOT here:** the vault content itself, session traces, and the learned instinct
> store. Those are one person's real work data and live outside this repo (traces are
> gitignored; the instinct store sits in `~/.config/qnos/instincts/`). What ships is the
> machinery plus a sample of each data shape.

## Bắt đầu từ đâu

```bash
make dashboard   # gom vết 7 ngày theo LƯỢT + chấm 4 phép kiểm + mở dashboard (file://)
make serve       # như trên nhưng phục vụ tại http://localhost:9831
make eval        # chạy bộ đề máy
```

Dashboard = bàn khám nghiệm theo lượt: dán câu văn sai vào ô tìm → nhảy đến lượt đã viết nó; sơ đồ kiến trúc hiện trạng thái của một lượt để khoanh vùng nguyên nhân (luật tra-trước-viết sống trong CLAUDE.md của vault, máy chấm phân biệt "vi phạm" với "luật chưa nạp"). Chi tiết: [docs/architecture.md](docs/architecture.md).

## Cấu trúc

| Thư mục | Vai |
|---|---|
| `skills/` | Mỗi loại việc một skill — quy trình cho model + phần khai cho máy chấm |
| `agents/` | Mỗi thợ một hợp đồng 7 mục (vai trò · quy trình · bảo mật · format · tiêu chí dừng · tool · thiếu dữ liệu) |
| `tools/` | Đồ nghề tất định cho agent dùng lúc làm việc (tra ontology, NotebookLM, GSheet…) |
| `gates/` | Máy kiểm chạy trên sản phẩm (lint, kiểm EA…) |
| `llmops/` | Bộ gom vết · bộ chấm · dashboard |
| `evals/` | Bộ đề máy `deterministic/` · bộ đề giám khảo `judged/` · ca hồi quy `dataset/` |
| `commands/` | Shim mỏng gọi máy trong phiên (`/learn` · `/instinct-status` · `/release`) |
| `rules/` | BẢN GỐC luật vault — vật hóa về `QN OS/.claude/rules/` + 2 hub CLAUDE.md; mọi file bắt buộc có `paths:` |
| `hooks/` | Script hook Claude Code (exit 2 = chặn, marker khi cho qua) |
| `manifests/` | `hooks.json` + `files.json` — danh mục cài máy đọc, install.py chỉ đọc từ đây |
| `mcp-configs/` | Template MCP placeholder env — không secret, không vật hóa |
| `examples/` | Ca mẫu đã nghiệm thu — chỉ đọc tham chiếu |
| `workflows/` | Automation máy chạy: pre-commit chặn commit đỏ (`make git-hooks`) |
| `plugins/` + `.claude-plugin/` | Đóng gói plugin Claude Code (commands · agents · skills; hooks + rules vẫn qua make install/release) |
| `install/` | Bộ vật hóa `install.py` + nghi thức phát hành `release.py` |
| `instincts/` | Mẫu định dạng kho instinct; kho thật ở `~/.config/qnos/instincts/` (tiêm đầu phiên qua hook SessionStart) |
| `traces/` | Vết chạy từng lượt việc (máy sinh, không commit) |

Quan hệ với vault AI Brain theo hướng materialized: sửa gì cũng sửa ở repo này rồi `make install` sinh lại vào vault; vault chỉ nhận bản máy-sinh + sản phẩm đầu ra `(C)`.

Trạng thái build: Đợt 1 — LLMops v0 (quan sát trước, bộ thợ sau). Hình mẫu tham chiếu: [waku-agent](https://github.com/ShenSeanChen/waku-agent) (bản fork đổi tên `qnos` tại `~/Projects/qnos-agent`).
