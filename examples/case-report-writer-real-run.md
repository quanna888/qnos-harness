# Ca mẫu — thợ mới chạy thật và bị máy chấm hợp đồng ngay lượt đầu

**Kịch bản:** phiên headless giao "tổng hợp nhanh số lượt việc trong kho vết" — model tự route sang agent `report-writer`.

**Diễn biến ghi trong vết (phiên 7380f0c4):**
1. Vết subagent xác nhận `agentType: report-writer` — đúng thợ.
2. Thợ kéo số tươi từ `traces/turn-traces.jsonl` bằng lệnh trong CÙNG lượt, kèm lệnh kéo trong câu trả lời; không ghi file (đúng vai tổng hợp nhanh).
3. `make trace` xong, máy chấm hợp đồng 7 mục chấm lượt này: "chính sách dùng tool: ĐẠT — tool dùng nằm trọn trong khai báo".

**Vì sao là mẫu:** thợ mới sinh ra là chịu chấm ngay từ lượt đầu, không cần lắp thêm gì — vì hợp đồng 7 mục + frontmatter `tools` là thứ máy chấm đọc được. Viết thợ mới hãy theo đúng khuôn này.
