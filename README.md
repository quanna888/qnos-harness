# qnos-harness

Harness vận hành vault QN OS: Claude Code + Fable là cỗ máy chính, repo này là toàn bộ máy móc quản trị quanh nó — quy trình từng loại việc, hợp đồng agent, cổng kiểm, vết chạy, bộ đề và dashboard.

Bản thiết kế đã duyệt (quyết định thắng code): `AI Brain/QN OS/03 Projects/Harness vận hành vault/(C) Thiết kế harness — intent và kiến trúc.md`. Chi tiết thi công: [docs/kien-truc.md](docs/kien-truc.md).

## Bắt đầu từ đâu

```bash
make dashboard   # gom vết 7 ngày theo LƯỢT + chấm 4 phép kiểm + mở dashboard (file://)
make serve       # như trên nhưng phục vụ tại http://localhost:9831
make eval        # chạy bộ đề máy
```

Dashboard = bàn khám nghiệm theo lượt: dán câu văn sai vào ô tìm → nhảy đến lượt đã viết nó; sơ đồ kiến trúc hiện trạng thái của một lượt để khoanh vùng nguyên nhân (luật tra-trước-viết sống trong CLAUDE.md của vault, máy chấm phân biệt "vi phạm" với "luật chưa nạp"). Chi tiết: [docs/kien-truc.md](docs/kien-truc.md).

## Cấu trúc

| Thư mục | Vai |
|---|---|
| `skills/` | Mỗi loại việc một skill — quy trình cho model + phần khai cho máy chấm |
| `agents/` | Mỗi thợ một hợp đồng 7 mục (vai trò · quy trình · bảo mật · format · tiêu chí dừng · tool · thiếu dữ liệu) |
| `tools/` | Đồ nghề tất định cho agent dùng lúc làm việc (tra ontology, NotebookLM, GSheet…) |
| `gates/` | Máy kiểm chạy trên sản phẩm (lint, kiểm EA…) |
| `llmops/` | Bộ gom vết · bộ chấm · dashboard |
| `evals/` | Bộ đề máy `deterministic/` · bộ đề giám khảo `judged/` · ca hồi quy `dataset/` |
| `install/` | Bộ vật hóa — sinh `.claude/` (hook, agent, skill) vào vault, gắn nhãn generated |
| `traces/` | Vết chạy từng lượt việc (máy sinh, không commit) |

Quan hệ với vault AI Brain theo hướng materialized: sửa gì cũng sửa ở repo này rồi `make install` sinh lại vào vault; vault chỉ nhận bản máy-sinh + sản phẩm đầu ra `(C)`.

Trạng thái build: Đợt 1 — LLMops v0 (quan sát trước, bộ thợ sau). Hình mẫu tham chiếu: [waku-agent](https://github.com/ShenSeanChen/waku-agent) (bản fork đổi tên `qnos` tại `~/Projects/qnos-agent`).
