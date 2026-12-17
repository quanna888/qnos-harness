# Cách trình bày chung của bộ slide

File này giữ các luật áp cho cả bộ slide, rút từ bộ Giám đốc đã duyệt. Cách bày của từng slide nằm ở patterns.json và tra bằng `scripts/pick_pattern.py`. Đọc file này ở nút `draw-figure`.

## Cách bày chung của cả bộ

- Trên tiêu đề có một dòng nhỏ ghi tên phần, để người nghe biết đang ở đâu trong bài.
- Slide có câu kết thì câu đó nằm trong dải đỏ đặc, chữ trắng, ở cuối trang.
- Vấn đề và giải pháp giữ nguyên số thứ tự và tên ở mọi slide nhắc lại chúng.
- Biểu tượng nét mảnh đi kèm nhãn chữ, không đứng thay nhãn.
- Cỡ chữ trên khổ 20 x 11,25 inch: tiêu đề 36, ý chính 22 đến 28, chữ giải thích 18 đến 22, nhãn phụ và nguồn 14 đến 16, số chứng minh 48 đến 80.

## Thứ Giám đốc tự bỏ khi sửa tay

Rút từ phép so bản máy dựng với bản Giám đốc sửa rồi duyệt. Tự bỏ các thứ này trước khi trình.

- Nhãn phụ chỉ để đối chiếu, khi slide khác đã nói quan hệ đó.
- Dòng mô tả dưới tên mục ở trang mục lục.
- Chi tiết nhỏ trong lộ trình và mục tiêu từng kỳ; mỗi ô giữ một việc chính.
- Con số hiện trạng trong câu cam kết, khi đích đã đủ rõ.

## Cách cập nhật thư viện và file này

Cập nhật ở nút `record-result`, sau khi Giám đốc nói duyệt hoặc bác.

| Chuyện xảy ra | Việc phải làm |
|---|---|
| Giám đốc duyệt hoặc bác một slide dùng mẫu của thư viện | Chạy `pick_pattern.py record` cho mẫu đó. Mẫu được duyệt nhiều lên đầu danh sách, mẫu bị bác nhiều xuống cuối |
| Giám đốc nói vì sao bác | Sửa avoid_when hoặc layout của mẫu đó bằng lời chung |
| Slide vẽ mới (pattern none) được duyệt | Thêm một mẫu vào patterns.json, sources là approved, approved là 1 |
| Giám đốc chỉ ra một lỗi của hình mà câu kiểm của mẫu không bắt được | Sửa hoặc thêm câu kiểm ở trường checks, nhiều nhất ba câu, câu nào cũng phải trả lời được chỉ bằng ảnh slide |
| Muốn thêm mẫu từ sách hay bài viết | Chỉ thêm khi nêu được câu hỏi mà chưa mẫu nào trong thư viện trả lời tốt; ghi nguồn đã đọc |
| Một câu hỏi có quá sáu mẫu | Bộ đề báo lỗi. Gộp mẫu trùng hoặc bỏ mẫu bị bác, không nới giới hạn |
| Giám đốc bỏ hay chê một thứ lặp ở nhiều slide | Ghi vào mục "Thứ Giám đốc tự bỏ khi sửa tay" |

Hai file nằm trong repo công khai, nên không ghi tên, số hay câu chữ của nội dung thật.
