# Khối gates — máy kiểm chạy trên một file sản phẩm

Mỗi máy kiểm nhận một file, trả danh sách lỗi; cùng đầu vào thì ra cùng kết quả. Hook `lint_on_write` gọi các máy này mỗi lần agent ghi file, ca đêm gọi chúng trên toàn vault, người dùng gọi tay từ dòng lệnh. Bản đồ cả sản phẩm ở `docs/architecture.md`.

| File | Kiểm gì |
|---|---|
| `lint_document.py` | File `(C)` của vault theo chuẩn văn bản: phần đầu file, khung mục, bảng, mã không kèm tên. Hai phép kiểm tham chiếu trần và xuất xứ lẫn trong thân bài chỉ chạy khi có cờ `--quet-tham-chieu` |
| `lint_ea_artifact.py` | Artifact kiến trúc doanh nghiệp: mã tham chiếu phải có thật trong danh mục hệ thống của vault |
| `lint_prose.py` | Đoạn văn trợ lý vừa viết: các phép kiểm tất định về chữ |
| `reply_checks.json` | Danh mục phép kiểm câu trả lời mà hook `check_reply` đọc; mỗi phép khai chế độ chặn hay chỉ đếm |

Thêm phép kiểm thì thêm ca trong `evals/deterministic/` trước.
