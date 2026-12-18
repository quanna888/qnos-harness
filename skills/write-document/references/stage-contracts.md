# Hợp đồng giữa sáu chặng của write-document

File này ghi khuôn của các file trong thư mục hồ sơ và luật nối các chặng. Thiết kế đầy đủ nằm ở ticket trong vault: `03 Projects/Harness vận hành vault/(C) Ticket — Pipeline chung viết báo cáo và tờ trình trên ba đồ thị.md`.

## 1. Thư mục hồ sơ

Mỗi văn bản là một thư mục nằm trong project sở hữu văn bản đó. Script `dossier.py start` tạo thư mục.

| File | Chặng ghi | Nội dung |
|---|---|---|
| `document.json` | Chặng 1, chặng 5 và chặng 6 | Tên, loại, người đọc, kỳ, mã lần chạy, mã mạch kể, khung đã dùng, ngày gửi, kết quả sau khi gửi, tỷ lệ câu Giám đốc sửa |
| `goal.md` | Chặng 1 | Bảng mục tiêu (luận đề của Giám đốc, tài liệu nguồn, phạm vi, câu chốt, mạch kể), khuôn ở `templates/goal.md` |
| `evidence.json` | Chặng 2 | File dữ liệu, mỗi dòng một bằng chứng |
| `agent-draft.md` | Chặng 5 | Bản agent viết, bị khóa chỉ đọc |
| `(C) <tên văn bản>.md` | Chặng 3 và chặng 5 | Bản nội dung |
| `findings.json` | Chặng 4 | Kết quả năm lớp chấm |

## 2. Một dòng của file dữ liệu

```json
{
  "id": "e1",
  "claim": "2",
  "relation": "supports",
  "content": "Ngân sách năm còn lại",
  "value": "⟨chờ chốt⟩",
  "source": "Phòng Tài chính Kế toán",
  "source_kind": "owner-held",
  "status": "waiting",
  "owner": "Phòng Tài chính Kế toán"
}
```

- `claim` là số luận điểm trong bảng "Mạch kể" của `goal.md`.
- `relation` thuộc `supports | contradicts`. Agent phải tìm cả bằng chứng trái.
- `source_kind` thuộc `live | owner-held | vault | external`: số đang sống trong hệ thống, số do một phòng giữ, tài liệu trong vault, nguồn ngoài.
- `status` thuộc `available | waiting | unreachable`. Dòng `waiting` phải có `owner`.
- Dòng dẫn xuất khai `formula`, ví dụ `{"op": "sum", "of": ["e2", "e3"]}`, với `op` thuộc `sum | diff | ratio | quotient | product` (`ratio` ra tỷ lệ phần trăm, `quotient` ra thương và `product` ra tích, đều làm tròn một chữ số thập phân). Script `evidence.py derive` tính, agent không tính.
- Dòng lấy từ GSheet ghi link ô và giờ kéo trong `source`.

## 3. Bốn luật của chặng 2

1. Chỉ thu thập thứ bảng mục tiêu đòi. Bằng chứng không gắn được vào luận điểm nào thì không vào file.
2. Số dẫn xuất do script tính.
3. Thiếu thì ghi thiếu: `status` là `waiting`, `value` để trống, văn bản ghi `⟨chờ chốt⟩`. Pipeline không dừng.
4. Bằng chứng trái với câu chốt thì quay về `lock-goal`.

## 4. Năm lớp chấm của chặng 4

| Lớp | Nút | Ai chấm | Lỗi quay về nút |
|---|---|---|---|
| Số | `check-numbers` | Script | `compute-derived` |
| Hình thức | `check-form` | Script | `draft-document` |
| Mục đích | `check-purpose` | Agent riêng, chỉ được đọc văn bản | `lock-goal` |
| Phản biện | `challenge-as-approver` | Agent riêng đóng vai người duyệt | Không có cạnh lùi; điểm yếu đưa vào danh sách cho Giám đốc |
| Giọng văn | `check-voice` | Agent riêng so với file mẫu giọng | `draft-document`, chỉ khi loại có từ ba văn bản mẫu |

Hai lớp script phải sạch rồi mới chạy ba lớp đọc hiểu. Agent viết bài không chạy ba lớp đọc hiểu. Mỗi lần chạy đi cạnh lùi tối đa hai vòng, tính gộp mọi cạnh; hết hai vòng thì dừng và đưa Giám đốc danh sách lỗi còn lại.

Cách chạy lớp mục đích: giao một agent chỉ nhận đường dẫn bản nội dung, hỏi bốn câu "Câu chốt của văn bản là gì", "Người đọc phải làm gì sau khi đọc", "Các luận điểm chính là gì", "Với mỗi tên vấn đề và tên giải pháp, việc gì thay đổi, từ đâu sang đâu". Tên nào agent không nói lại được thì ghi không đạt và lùi về `draft-document`. Phiên chính so câu trả lời với `goal.md` và ghi từng dòng mục tiêu là đạt hay không đạt vào `findings.json`.

Cách chạy lớp giọng văn theo số văn bản đã thu của loại:

| Số văn bản đã thu | Cách chấm |
|---|---|
| Chưa có văn bản nào | Chỉ chấm theo luật cấm ở mục "Tầng 5" của `~/.claude/rules/common/communication-style.md` |
| Một đến hai văn bản | So thêm với các cặp câu đã thu, ghi rõ mẫu còn ít |
| Từ ba văn bản trở lên | Chấm theo file mẫu giọng, lỗi nặng thì quay về `draft-document` |

## 5. Cách hỏi Giám đốc ở điểm dừng

Mỗi lần hỏi một câu, phương án đánh số, phương án khuyến nghị đặt đầu, kèm dòng mời tự gõ. Hỏi bằng văn bản thường. Phương án mạch kể trình tối đa ba, mỗi phương án có câu chốt viết sẵn; Giám đốc chọn trên câu cụ thể, không chọn trên tên khung.
