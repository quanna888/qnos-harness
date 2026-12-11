# Ngôn ngữ trực quan của bài nghiên cứu

Tài liệu này chưng từ bộ mẫu 25 trang cheat sheet về RAG mà Giám đốc chọn làm chuẩn trình bày. Giữ lại CÁCH GIẢI THÍCH TRỰC QUAN của mẫu; đổi chất liệu từ nét viết tay sang vector sạch, phẳng, trung tính (quyết định đã chốt trong ticket thiết kế). Mọi hình trong bài vẽ bằng skill `diagram-design`, không vẽ tay, không dùng Mermaid.

## Nguyên tắc chung

1. Hình để GIẢI THÍCH, không để trang trí — mỗi hình trả lời đúng một câu hỏi của người đọc; hình không trả lời được câu hỏi nào thì bỏ.
2. Mọi hình có nhãn chữ: hộp có tên, mũi tên quan trọng có chú thích, không hình câm.
3. Danh sách hình chốt ở bước dàn ý, không vẽ ngoài danh sách. Mỗi hình khai trước hai thứ: loại hình lấy từ bảng tra bên dưới, và một câu nó cho thấy gì.
4. Chú thích một câu ngay dưới hình: hình này cho thấy gì. Người đọc lướt chỉ xem hình + chú thích vẫn nắm được ý.
5. Mỗi hình chỉ có MỘT trọng tâm. Skill `diagram-design` giữ luật một-màu-nhấn: màu nhấn dành cho 1 tới 2 thứ người đọc phải nhìn thấy trước, phần còn lại để màu trung tính.

## Công cụ vẽ và hồ sơ màu

Skill `diagram-design` (plugin `diagram-design@diagram-design`) vẽ ra file HTML tự chứa, mỗi file một hình, SVG nội tuyến trong ruột file.

Bài nghiên cứu dùng hồ sơ màu `qn-os`, không dùng hồ sơ mặc định của skill. Hồ sơ đó nằm ở `~/.diagram-design/profiles/qn-os.md` và mang đúng bảng màu vault đã chốt: nền trắng `#ffffff`, khối nền phụ xám nhạt `#f5f6f8`, chữ và viền xám đậm `#2d3748`, nhấn chính xanh navy `#2b6cb0`, nhấn phụ tím nhạt `#805ad5`, cùng hai màu trạng thái xanh lá `#2f855a` và đỏ gạch `#c53030`.

Cách nạp hồ sơ: nói với skill `diagram-design` là dùng profile `qn-os`, hoặc chạy lệnh `/diagram-design:profile load qn-os`. Kiểm trước khi vẽ hình đầu tiên của bài; vẽ nhầm hồ sơ mặc định thì hình ra màu cam, lệch nhận diện.

## Bảng tra: cần cho thấy gì thì dùng loại hình nào

Cách đọc bảng: cột "Khi cần cho thấy" là câu hỏi của người đọc; cột "Loại hình" là tên loại khai với skill `diagram-design`, viết đúng chữ đó; cột "Ghi chú" nói ràng buộc riêng khi dùng.

| Khi cần cho thấy | Loại hình | Ghi chú |
|---|---|---|
| Toàn cảnh sản phẩm hoặc công nghệ hoạt động thế nào | `architecture` | Thường là hình đầu bài. 5 tới 8 hộp, đầu vào bên trái, đầu ra bên phải |
| Kiến trúc xếp thành nhiều tầng | `layers` | Mỗi tầng một hàng, một câu chú thích bên phải mỗi tầng |
| Chuỗi bước có rẽ nhánh và điều kiện | `flowchart` | Dùng khi có điểm quyết định; không có rẽ nhánh thì dùng `process` |
| Quy trình nhiều bên cùng tham gia | `swimlane` hoặc `process` | `swimlane` khi cần thấy ai làm bước nào; `process` khi thứ tự quan trọng hơn người làm |
| Các bên trao đổi qua lại theo thời gian | `sequence` | Hợp với luồng gọi API, luồng xác thực |
| Dữ liệu chảy qua các chặng xử lý | `data-flow` | Hợp với đường ống dữ liệu, luồng huấn luyện mô hình |
| Số lượng tách nhánh rồi gộp lại | `sankey` | Chỉ dùng khi có số thật; không có số thì dùng `data-flow` |
| Vòng lặp tự tăng cường | `loop` | Vẽ rõ đường phản hồi ngược |
| Trạng thái và điều kiện chuyển trạng thái | `state` | |
| Mốc tiến hoá của một công nghệ theo thời gian | `timeline` | |
| Định vị các lựa chọn trên hai trục | `quadrant` | Khai tên hai trục trước khi đặt điểm |
| Mức trưởng thành theo chuỗi giá trị | `wardley` | Dùng khi bài bàn chuyện tự làm hay đi mua |
| So sánh một sản phẩm trên nhiều tiêu chí | `radar` | Tối đa 6 tiêu chí, nhiều hơn thì đọc không ra |
| So sánh số giữa các lựa chọn | `bar` | |
| Xu hướng một chỉ số theo thời gian | `line` | |
| Phần trong tổng thể theo diện tích | `treemap` | |
| Phân rã thứ bậc | `tree` (rẽ nhánh) hoặc `nested` (lồng trong nhau) | |
| Nguyên nhân gom theo nhóm dẫn tới một kết quả | `fishbone` | |
| Phụ thuộc giữa các cấu phần | `dependency` | |
| Mô hình dữ liệu, thực thể và quan hệ | `er` | |
| Triển khai ở đâu, vùng mạng nào | `deployment` | |

Skill có đủ 39 loại; bảng trên là các loại hợp bài nghiên cứu. Cần loại ngoài bảng thì tra danh sách của skill, và ghi loại đó vào dàn ý trước khi vẽ.

Có ba thứ KHÔNG vẽ bằng `diagram-design`, để nguyên dạng bảng markdown vì đọc bằng bảng nhanh hơn nhìn hình: một ví dụ chạy từ đầu đến cuối (bảng 2 cột: tầng hoặc bước · dữ liệu thật tại tầng đó), lợi ích và hạn chế (bảng 2 cột), so sánh sản phẩm trên thị trường theo nhiều tiêu chí (bảng, khai khuôn cột trước khi đổ dòng).

## Nhúng hình vào bài

Skill vẽ ra file HTML. Bài cần file `.svg` rời, nên sau khi vẽ xong phải xuất thêm: chạy `/diagram-design:export-diagram <file html>` để lấy file `.svg` đặt cạnh.

- **Bài markdown trong vault:** nhúng file `.svg` bằng cú pháp ảnh markdown. Tên file theo bài: `<tên bài> — <tên hình>.svg`, đặt cùng thư mục với bài.
- **Bản HTML xuất đi:** dán thẳng ruột `<svg>` vào file HTML, không trỏ ra file ngoài. File HTML phải tự chứa mọi hình.

## Luật phông chữ (đã nới)

File `.svg` do skill xuất ra nạp phông chữ từ máy chủ Google Fonts, tức cần mạng thì chữ mới hiện đúng kiểu. Giám đốc đã nới luật cho phép việc này. Phạm vi nới đúng một thứ là PHÔNG CHỮ, kèm hai ràng buộc giữ nguyên:

- Mọi thứ khác vẫn phải nằm trong file: cấm nhúng thư viện JavaScript ngoài, cấm trỏ ảnh ra máy chủ ngoài, cấm nạp bảng kiểu ngoài. Hình phải hiện đủ khi không có mạng, chỉ kiểu chữ được phép đổi.
- Mỗi khai báo phông phải có phông dự phòng hệ thống đứng sau. Không mạng thì chữ rơi về phông hệ thống và vẫn đọc được; thiếu dự phòng thì chữ vỡ bố cục.

## Bẫy đã biết

- Mẫu gốc KHÔNG trích dẫn nguồn — bài của ta thì bắt buộc (quyết định đã chốt); đừng bắt chước mẫu ở điểm này.
- Mẫu nhồi 300 tới 500 chữ một trang vì là cheat sheet; bài văn xuôi không nhồi hình kiểu đó — hình chen vào đúng chỗ thân bài đang giải thích.
- Vẽ hình đầu tiên mà quên nạp hồ sơ `qn-os` thì cả bộ hình ra màu cam mặc định của skill. Kiểm hồ sơ TRƯỚC khi vẽ, không sửa màu từng hình sau.
- Skill hỏi một câu chọn hồ sơ màu ở lần vẽ đầu trong một project mới. Trả lời bằng cách chọn hồ sơ `qn-os`, đừng bấm qua bằng lựa chọn dùng bản mặc định.
