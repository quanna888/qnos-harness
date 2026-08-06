---
description: Xem kho instinct của vòng học — instinct nào đang được tiêm đầu phiên, điểm tin cậy bao nhiêu
---

Xem trạng thái kho instinct của qnos-harness:

1. Chạy `python3 -m llmops.learning_loop --show` trong `~/Projects/qnos-harness` bằng Bash.
2. Trình bảng gọn: instinct · nguồn (tay/vết) · tin cậy · đang tiêm đầu phiên hay không (ngưỡng ≥ 0.7, tối đa 6).
3. Giám đốc muốn tắt instinct nào → chạy `python3 -m llmops.learning_loop --disable <id>` theo yêu cầu, nhắc rằng trạng thái tắt do người đặt sẽ không bị máy bật lại.
