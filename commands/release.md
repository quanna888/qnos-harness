---
description: Mở nghi thức phát hành harness vào vault — bộ đề xanh, diff vật hóa, chờ Giám đốc duyệt trong chat
---

Mở nghi thức release gate của qnos-harness — TUYỆT ĐỐI không tự duyệt thay Giám đốc:

1. Chạy `make -C ~/Projects/qnos-harness eval` — bộ đề đỏ thì DỪNG, báo ca đỏ, không đi tiếp.
2. Chạy `make -C ~/Projects/qnos-harness release` (KHÔNG kèm `YES=1`) — lệnh sẽ in diff vật hóa rồi từ chối vì không có tty.
3. Trình diff cho Giám đốc trong chat: file MỚI / ĐỔI / giữ nguyên.
4. CHỈ khi Giám đốc gõ duyệt trong chat → chạy lại `make -C ~/Projects/qnos-harness release YES=1`. Không có duyệt thì dừng ở bước 3.
