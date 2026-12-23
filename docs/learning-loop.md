# Cơ chế vòng học

Vòng học biến một lần Giám đốc sửa thành bài học được nạp lại đúng lúc, và biến lỗi lặp lại thành phép kiểm máy chạy. Cơ chế đi qua bốn khối: sổ bài học của vault (`tasks/lessons.md`) là nơi ghi tay, `llmops/learning_loop.py` chưng sổ thành kho bài học, hai hook trong `hooks/` nạp bài vào phiên, ca đêm trong `llmops/night_shift.py` báo bài mang nhãn xấu.

## Khuôn bản ghi và hai cửa nạp

Khuôn mượn giao thức phản tỉnh của Harness² (Google Research, arXiv 2610.14224, hàm `experience()` trong `harness2/core/prompts.py`): bài học phải có tình huống kích hoạt, bằng chứng và nhãn hiệu quả, không chỉ điểm tin cậy.

- **Bản ghi** (`~/.config/qnos/instincts/instinct-store.jsonl`, khóa tiếng Anh): `content` · `cue` (danh sách từ khóa kích hoạt) · `evidence` · `verdict` (`confounded` mặc định · `helped` · `no_effect` · `hurt`) · `verdict_at` · `verdict_note`, cộng sáu trường cũ. `learning_loop.normalize_instinct` bù mặc định lúc đọc nên kho cũ không cần chuyển đổi.
- **Chưng từ sổ** (`learning_loop.distill_from_lessons`): lời dặn lấy từ nhãn «Luật rút ra» hoặc «Suy ra» (kể cả «Suy ra (mốc kích hoạt)»); bằng chứng từ «Lỗi» / «Chuyện xảy ra» / «Bối cảnh»; từ khóa từ «Từ khóa kích hoạt», tách bằng dấu chấm giữa; dòng «TÁI PHẠM» đặt `verdict = no_effect`. Khi trộn vào kho, `cue` và `evidence` theo sổ; `verdict` do người đặt (có `verdict_at`) thì máy không ghi đè.
- **Hai cửa nạp**, cùng ngưỡng 0,7 và cùng luật loại nhãn `no_effect` / `hurt`: `hooks/load_instincts.py` (SessionStart) nạp tối đa 6 bài KHÔNG có `cue`; `hooks/load_instincts_for_prompt.py` (UserPromptSubmit) nạp tối đa 3 bài có một từ khóa nằm trong câu lệnh vừa gõ, mỗi bài một lần trong một phiên (sổ đã nạp ở `~/.config/qnos/instincts/prompt-injected/<session>.json`, tự dọn sau 7 ngày). Thêm từ khóa cho một bài là chuyển nó từ cửa đầu phiên sang cửa theo lệnh.
- **Cửa ra cho nhãn xấu:** `learning_loop.red_flags` liệt kê bài sống mang `no_effect` / `hurt`; ca đêm không in danh sách này; gọi hàm khi dọn kho lời dặn. `make learn` khi không có bài mới in «không có bài học mới — kết quả hợp lệ» kèm hai dòng độ phủ (`coverage_lines`).
- **Bài học gắn với một thư mục** không nạp cố định đầu phiên: nó chuyển thành luật vùng trong `rules/area/`, nạp theo `paths:` khi phiên chạm thư mục đó.
- **Vi phạm luật tra-trước-viết không sinh bài học.** Bài học chưng từ đó chỉ là bản chép lại của chính luật đang bị vi phạm; tín hiệu này là tín hiệu do code chấm trong hồ sơ việc (`llmops/signals.py`).
