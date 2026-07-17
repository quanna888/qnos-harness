# Kiến trúc thi công — ghi chú kỹ thuật

Tài liệu này ghi cách hiện thực; quyết định thiết kế (intent 8 thuộc tính, 6 mảnh, 3 đợt) sống ở bản thiết kế trong vault — lệch nhau thì bản trong vault thắng.

## Nguồn dữ liệu của LLMops

- **Transcript JSONL của Claude Code** (`~/.claude/projects/<slug dự án>/*.jsonl`): mỗi phiên một file, mỗi dòng một sự kiện (message, tool_use, tool_result). Đây là sự kiện máy ghi — không phải model tự khai.
- Hai slug đang quét: `-Users-nguyenquan-Projects-AI-Brain` và `-Users-nguyenquan-Projects-AI-Brain-QN-OS` (khai ở `llmops/config.py`).
- Đợt 2 sẽ bổ sung nguồn thứ hai: sự kiện hook (PreToolUse/PostToolUse/Stop) do chính harness cài — vừa ép luật vừa phát vết giàu hơn.

## Đường ống v0

```
collector.py  đọc transcript MỘT LẦN → mỗi phiên sinh cả hai:
              · trường CHẤM: sự kiện gọn {ts, tool, text, file_path} + file đã ghi
              · trường SƠ ĐỒ: model · tool hay dùng · lượt suy nghĩ · bộ nhớ nạp · skill…
checks.py     chấm 4 phép: bảo mật · format (gọi lint_van_ban) · tra-trước-viết
              · mã EA (gọi gates/ea_lint — mã hệ/bộ giải pháp phải có trong artifact D)
              → traces/luot-viec.jsonl (mỗi dòng một phiên, có đủ hai nhóm trường)
dashboard.py  → dashboard/index.html (tự chứa, mở local)
```

## Dashboard — sơ đồ vẽ tay bóc log

Tab chính "Tổng quan" là sơ đồ VẼ TAY chép bố cục + phong cách từ `qnos-agent/docs/architecture.html` (khung đỏ Harness · cam Loop · xanh LLM Ops · tím hero · chữ Comic Sans · nét giấy nhàu). Tên phần giữ tiếng Anh (Working Memory, Retrieval Gate, Trace…) — thuật ngữ phổ biến, dễ hiểu hơn dịch. Mỗi `<text>` có `id` là chỗ JS đổ số của phiên đang chọn ở bộ chọn phiên đầu trang.

Ánh xạ phần sơ đồ ↔ số bóc từ log:
- Gateway = số câu lệnh · Ephemeral Run = User message / Chat history · Working Memory = mục nạp + file đọc.
- LLM agent = model thật + lượt suy nghĩ · Agentic Tools = 3 tool nhiều nhất + tổng · Reply = số lần trả lời.
- Retrieval Gate (hero) map thành **cổng nạp bộ nhớ thật của Claude Code**: memory được nhắc + skill tự kích hoạt (Claude Code không có cổng model-rẻ như qnos).
- 3 kho nhớ: Procedural (tên skill) · Semantic (nhắc / ghi mới) · Episodic (compact/summary) · trụ transcript = số sự kiện.
- LLM Ops: Trace + Deterministic (số vi phạm) + Observe (tokens · thời lượng · vi phạm) hiện số thật; LLM-as-judge · Gate · Release vẽ MỜ + nhãn "chưa lắp" (Đợt 3).

Đã bỏ theo chỉ đạo so với bản gốc: 3 tool ví dụ · cửa Voice/Telegram/Web · nhánh Consolidation + Summarizer · hero cards + footer · cost (chạy subscription).

## Giới hạn v0 — biết mà không giấu

- "Lượt việc" v0 = một phiên; chưa cắt phiên dài thành từng lượt lệnh riêng.
- Phép chấm "tra trước khi viết" là heuristic theo thứ tự sự kiện trong phiên — phát hiện, không phán quyết; người xem dashboard kết luận.
- Phép chấm format lint TRẠNG THÁI HIỆN TẠI của file (không phải trạng thái lúc phiên kết thúc) — file đã được phiên sau sửa sạch thì không còn tính lỗi.
- Vi phạm bảo mật chỉ khoanh vùng; Giám đốc chỉ định trực tiếp là ngoại lệ hợp lệ mà máy không phân biệt được.
- Chip System prompt không kèm số: transcript không ghi danh sách CLAUDE.md được nạp — không bịa.
- "memory tự nhắc" thường 0 vì memory chủ yếu vào từ đầu phiên qua MEMORY.md, ít khi nhắc giữa chừng.
- Thời lượng là giờ-treo-máy: phiên để qua đêm hiện "X giờ (phiên kéo dài)".

## Quy ước code

- Python thuần stdlib, không thư viện ngoài; hàm chấm là hàm thuần để bộ đề trong `evals/deterministic/` kiểm được.
- Đường dẫn/hằng số chỉ khai ở `llmops/config.py`.
- Nhãn hiển thị trên dashboard bằng tiếng Việt đầy đủ, không mã tự chế.
