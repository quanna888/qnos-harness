# Kiến trúc thi công — ghi chú kỹ thuật

Tài liệu này ghi cách hiện thực; quyết định thiết kế (intent 8 thuộc tính, 6 mảnh, 3 đợt) sống ở bản thiết kế trong vault — lệch nhau thì bản trong vault thắng.

## Nguồn dữ liệu của LLMops

- **Transcript JSONL của Claude Code** (`~/.claude/projects/<slug dự án>/*.jsonl`): mỗi phiên một file, mỗi dòng một sự kiện (message, tool_use, tool_result). Đây là sự kiện máy ghi — không phải model tự khai.
- Hai slug đang quét: `-Users-nguyenquan-Projects-AI-Brain` và `-Users-nguyenquan-Projects-AI-Brain-QN-OS` (khai ở `llmops/config.py`).
- Đợt 2 sẽ bổ sung nguồn thứ hai: sự kiện hook (PreToolUse/PostToolUse/Stop) do chính harness cài — vừa ép luật vừa phát vết giàu hơn.

## Đường ống v0

```
collector.py  đọc transcript → sự kiện gọn {ts, tool, text, file_path}
checks.py     chấm 3 phép: bảo mật · format (gọi lint_van_ban) · tra-trước-viết
              → traces/luot-viec.jsonl (mỗi dòng một phiên)
dashboard.py  → dashboard/index.html (tự chứa, mở local)
```

## Giới hạn v0 — biết mà không giấu

- "Lượt việc" v0 = một phiên; chưa cắt phiên dài thành từng lượt lệnh riêng.
- Phép chấm "tra trước khi viết" là heuristic theo thứ tự sự kiện trong phiên — phát hiện, không phán quyết; người xem dashboard kết luận.
- Phép chấm format lint TRẠNG THÁI HIỆN TẠI của file (không phải trạng thái lúc phiên kết thúc) — file đã được phiên sau sửa sạch thì không còn tính lỗi.
- Vi phạm bảo mật chỉ khoanh vùng; Giám đốc chỉ định trực tiếp là ngoại lệ hợp lệ mà máy không phân biệt được.

## Quy ước code

- Python thuần stdlib, không thư viện ngoài; hàm chấm là hàm thuần để bộ đề trong `evals/deterministic/` kiểm được.
- Đường dẫn/hằng số chỉ khai ở `llmops/config.py`.
- Nhãn hiển thị trên dashboard bằng tiếng Việt đầy đủ, không mã tự chế.
