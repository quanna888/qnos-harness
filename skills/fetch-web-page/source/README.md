# Lý lẽ thiết kế của fetch-web-page

Skill nhận một đường link và ghi một file Markdown. Nó thay skill `defuddle` nhập từ ngoài, vốn dừng lại khi trang trả về trống.

## Ba bước lấy trang

| Bước | Vì sao có bước này |
|---|---|
| Tải thường, lọc bằng defuddle | Nhanh, không mở trình duyệt; đủ cho đa số trang tài liệu và bài báo |
| Chrome chạy ẩn, lọc bằng cùng defuddle | Trang dựng nội dung bằng JavaScript chỉ có chữ sau khi trình duyệt chạy mã |
| Dừng và báo | Trang đã chọn chặn máy đọc thì người quyết bước tiếp, script không tìm đường vòng |

Script tự tải trang thay vì gọi lệnh `defuddle parse <link>`, vì cần mã HTTP để nhận ra trang chặn và cần số chữ hiện trên trang để cảnh báo khi file thiếu. Phần lọc nội dung gọi hàm `Defuddle` trong gói defuddle.

Trang trả mã 401, 403, 407, 429 hoặc 451 thì script dừng ngay ở lần tải thường. Thử lại bằng Chrome là đổi danh tính để vượt lời từ chối, kể cả khi Chrome mở được.

## Các ngưỡng

| Hằng số | Giá trị | Ý nghĩa |
|---|---|---|
| `MIN_WORDS` | 50 | Dưới mức này coi như chưa lấy được nội dung, chuyển sang Chrome |
| `SHORT_PAGE_WORDS` | 200 | Chỉ trang ngắn hơn mức này mới bị xét là trang chặn hay trang đăng nhập theo chữ, để bài viết nói về CAPTCHA không bị chặn nhầm |
| `DEADLINE_MS` | 60 giây | Hạn chót cho cả lượt mở Chrome, để trang treo không giữ script chạy mãi |
| `LOW_COVERAGE` | 0,3 | File giữ dưới 30% số chữ hiện trên trang thì cảnh báo. Trang ngắn nhiều thanh điều hướng vẫn đủ bài ở mức 44%, nên không đặt ngưỡng một nửa |

Các giá trị là ước lượng ban đầu, chỉnh khi có ca sai thật.

## Giới hạn đã biết

- Trang tải thường được trên 50 từ mà phần chính vẫn chờ JavaScript thì script không tự nhận ra. Người gọi dùng `--render`.
- defuddle có thể bỏ chi tiết nhỏ quanh bài, ví dụ tên tác giả của từng câu trích.
- defuddle có sẵn cách lấy nội dung X (Twitter), Reddit, YouTube qua dịch vụ khác. Script tắt phần này (`useAsync: false`) để link không bị gửi cho bên thứ ba, nên bài đăng X không lấy được, video YouTube chỉ ra tiêu đề và phần mô tả. Lời thoại video thì dùng skill `markitdown`.

## Nút script và nút phán đoán

| Nút | Loại | Lý do |
|---|---|---|
| choose-path | phán đoán | Nơi lưu tùy việc user đang làm |
| fetch | script | Chọn cách tải và nhận ra trang chặn là luật cố định |
| handle-block | người quyết | Mở trang chặn cần user đồng ý hoặc tự đăng nhập |
| check-output | phán đoán | Đủ hay thiếu tùy phần user cần |
