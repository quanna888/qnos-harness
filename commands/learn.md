---
description: Chưng cất vòng học của harness — sổ lessons.md → kho instinct, rồi in kho và độ phủ hai cửa nạp
---

Chạy vòng học của qnos-harness rồi báo kết quả gọn cho Giám đốc:

1. Chạy `make -C ~/Projects/qnos-harness learn` bằng Bash.
2. Đọc output: liệt kê instinct MỚI được chưng (nếu có) kèm nguồn (tay / vết), điểm tin cậy, và từ khóa kích hoạt nếu bài có. Instinct cũ chỉ đếm tổng.
3. Dòng "không có bài học mới — kết quả hợp lệ" là kết quả bình thường, không phải lỗi: bài học không có ca thật đứng sau thì không ép ra. Báo đúng câu đó, đừng đi tìm việc để chưng.
4. Thuật lại hai dòng độ phủ cuối output: bao nhiêu bài đi cửa đầu phiên (không từ khóa, cạnh tranh 6 suất), bao nhiêu bài đi cửa theo lệnh (có từ khóa), và phân bố nhãn hiệu quả. Có bài `no_effect` hoặc `hurt` thì nói rõ: bài đó đã rời cửa nạp và nằm ở cờ đỏ ca đêm, cần cơ chế thay cho lời dặn.
5. Nếu có gợi ý gom cụm thành skill mới → nêu ra, kèm nhắc: cửa ra phải qua `make release`.

Không sửa kho instinct bằng tay trong lệnh này — chỉ chạy máy và thuật lại. Muốn thêm từ khóa kích hoạt cho một bài: sửa mục tương ứng trong `QN OS/tasks/lessons.md` (dòng `**Từ khóa kích hoạt:**`), rồi chạy lại lệnh này.
