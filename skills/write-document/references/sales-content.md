# Khuôn nội dung theo mục đích: Chào hàng

Lớp nội dung cho bài trình bày chào một khách hàng cụ thể, ghép với lớp thể thức `talk` thành loại `sales-deck`. Bài chạy trong chuỗi talk-with-slides của run-workflow: write-document viết nội dung và lời nói theo slide, build-deck dựng slide, revise-from-feedback ở chế độ artifact-review lo vòng duyệt bằng comment. Gói này chưa đủ: khối bắt buộc của lớp nội dung sẽ rút từ bài chào khách thật kế tiếp.

## 1. Mở thư mục dự án của khách trước chặng 1

Bài chào khách là việc một lần, có hạn chót. Mở dự án riêng trong `03 Projects/` theo mẫu wayfinder: bản đồ ghi đích, hạn chót, quyết định đã chốt, ticket và phần chưa đặc tả được, kèm bộ ba README, CLAUDE và Index. Luật riêng của khách (giọng kể, ranh giới thương mại, ví dụ "chỉ nói giá trị, không đưa giá hay phí") ghi vào CLAUDE.md của dự án khách, không rải trong ticket. Thư mục hồ sơ của write-document nằm trong dự án này.

## 2. Nguồn và luật số (chặng 1 và chặng 2)

- research-topic giao agent researcher đúc hồ sơ về khách: thị trường của khách, đối thủ, hệ sinh thái, số liệu nền. Mỗi mục có nguồn; số vênh giữa các nguồn tách riêng.
- Mọi con số lên slide phải có dòng trong evidence.json truy về hồ sơ này. Số không có trong hồ sơ thì không lên slide.
- Danh mục giải pháp trỏ về bản đồ Sản phẩm và Năng lực khách hàng của bộ EA (artifact I), không chép bảng sang.

## 3. Chốt câu chuyện (lock-goal)

Phiên chất vấn cùng Giám đốc, cấm tự trả lời thay. Chốt bốn điều:

| Điều phải chốt | Yêu cầu |
|---|---|
| Người nhận và mục tiêu của buổi trình | Một mục tiêu duy nhất cho buổi trình |
| Mạch kể | Khách tự thấy mình trong câu chuyện; không mổ xẻ điểm yếu của khách trước mặt họ |
| Con số mở bài | Lấy từ hồ sơ nghiên cứu khách |
| Vai các bên | Ai trình phần nào, đối tác đứng ở đâu |

Kết quả ghi vào goal.md và mục "Quyết định đã chốt" của bản đồ dự án. Mạch trình bày (các phần lớn) chốt trước, nội dung từng slide viết sau.

## 4. Bản chủ do Giám đốc giữ

Bản chủ dàn slide có thể nằm trên công cụ của Giám đốc (ví dụ Canva). Khi đó Claude chỉ viết nội dung, không sửa bản chủ, và bước dựng slide của chuỗi chỉ dựng bản để duyệt.

## 5. Lời nói hai thứ tiếng

Lời nói có hai bản: tiếng Việt để Giám đốc duyệt, tiếng của người nghe (ví dụ tiếng Anh) để trình. Cả hai qua skill humanizer trước khi chốt. Bản tiếng của người nghe dịch từ bản tiếng Việt đã duyệt, không viết riêng.

## 6. Đóng dự án

Mọi ticket ghi kết quả và chuyển trạng thái đóng; bản đồ thêm dòng "Đích đạt" trỏ tới deck và lời nói bản cuối; dọn file thử nghiệm, giữ deck và lời nói.
