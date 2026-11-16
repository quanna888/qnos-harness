---
description: Xem kho instinct của vòng học — bài nào nạp đầu phiên, bài nào chờ từ khóa trong câu lệnh, nhãn hiệu quả ra sao; tắt hoặc đặt nhãn cho một bài
---

Xem trạng thái kho instinct của qnos-harness:

1. Chạy `python3 -m llmops.learning_loop --show` trong `~/Projects/qnos-harness` bằng Bash.
2. Trình bảng gọn: instinct · nguồn (tay/vết) · tin cậy · cửa nạp · nhãn hiệu quả. Ký hiệu trong output: `➤` = đang nạp đầu phiên (tin cậy ≥ 0.7, tối đa 6, chỉ bài không có từ khóa) · `»` = chờ câu lệnh chứa một từ khóa của bài (tối đa 3 mỗi lượt) · `·` = sống nhưng chưa tới lượt · `✗` = đã tắt. Đuôi `[từ khóa: …]` là danh sách từ khóa kích hoạt; đuôi `[no_effect]` hoặc `[hurt]` là bài đã rời cửa nạp.
3. Giám đốc muốn tắt instinct nào → hỏi lý do tắt, rồi chạy `python3 -m llmops.learning_loop --disable <id> --reason "<lý do>"`. Lệnh từ chối chạy khi thiếu lý do. Nhắc rằng trạng thái tắt do người đặt sẽ không bị máy bật lại, và lý do đó bám theo bài học kể cả khi bản chưng sau đổi mã băm.
4. Giám đốc muốn đặt nhãn hiệu quả cho một bài → chạy `python3 -m llmops.learning_loop --verdict <id> <nhãn> --note "<lý do>"`, nhãn thuộc bộ `helped · hurt · no_effect · confounded`. Nhãn người đặt thắng nhãn máy suy từ sổ. `no_effect` và `hurt` đưa bài ra khỏi mọi cửa nạp và lên cờ đỏ ca đêm; muốn bài nạp lại thì đặt lại `confounded` hoặc `helped` kèm lý do.
5. Giám đốc muốn bài nạp theo lệnh thay vì đầu phiên → không sửa kho; thêm dòng `**Từ khóa kích hoạt:** từ · từ` vào mục của bài trong `QN OS/tasks/lessons.md` rồi chạy `/learn`.
