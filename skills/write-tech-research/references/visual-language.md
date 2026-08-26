# Ngôn ngữ trực quan của bài nghiên cứu

Tài liệu này chưng từ bộ mẫu 25 trang cheat sheet về RAG mà Giám đốc chọn làm chuẩn trình bày. Giữ lại CÁCH GIẢI THÍCH TRỰC QUAN của mẫu; đổi chất liệu từ nét viết tay sang vector sạch, phẳng, trung tính (quyết định đã chốt trong ticket thiết kế). Mọi hình trong bài phải thuộc một trong các khuôn dưới đây.

## Nguyên tắc chung

1. Hình để GIẢI THÍCH, không để trang trí — mỗi hình trả lời đúng một câu hỏi của người đọc; hình không trả lời được câu hỏi nào thì bỏ.
2. Mọi hình có nhãn chữ: hộp có tên, mũi tên quan trọng có chú thích, không hình câm.
3. Mỗi bài 1–2 hình đinh vẽ SVG (đầu tư bố cục), còn lại Mermaid (dễ sửa). Danh sách hình chốt ở bước dàn ý, không vẽ ngoài danh sách.
4. Chú thích một câu ngay dưới hình: hình này cho thấy gì. Người đọc lướt chỉ xem hình + chú thích vẫn nắm được ý.

## Bảng màu và nét (cho SVG tự sinh)

| Vai | Giá trị |
|---|---|
| Nền | trắng `#ffffff`, khối nền phụ xám nhạt `#f5f6f8` |
| Chữ chính, viền hộp | xám đậm `#2d3748` |
| Màu nhấn chính (hộp trọng tâm, mũi tên chính) | xanh navy `#2b6cb0` |
| Màu nhấn phụ (khối phụ trợ) | tím nhạt `#805ad5` |
| Tích cực (lợi ích, dấu đạt) | xanh lá `#2f855a` |
| Tiêu cực (hạn chế, điểm nghẽn) | đỏ gạch `#c53030` |
| Nét | viền 1.5px, góc bo 6px, font sans-serif hệ thống, không đổ bóng, không gradient |

Mermaid để theme mặc định của Obsidian, không ép màu — bản HTML vẽ lại thành SVG theo bảng màu trên.

## Khuôn hình theo việc

| Khi cần cho thấy | Khuôn | Chất liệu |
|---|---|---|
| Toàn cảnh X hoạt động thế nào | Sơ đồ luồng hộp-mũi-tên: đầu vào bên trái, đầu ra bên phải, 5–8 hộp, vòng phản hồi vẽ nét đứt | Hình đinh SVG (thường là hình đầu bài) |
| Trình tự các bước bên trong | Chuỗi bước đánh số 1..n, mỗi bước một câu ngắn | Mermaid `flowchart` hoặc danh sách số trong thân bài |
| Kiến trúc nhiều tầng | Sơ đồ dọc: mỗi tầng một hàng, hộp trong tầng đặt ngang, chú thích một câu bên phải mỗi tầng | Hình đinh SVG |
| Một ví dụ chạy từ đầu đến cuối | Bảng 2 cột: cột trái là tầng/bước, cột phải là dữ liệu thật của ví dụ tại tầng đó | Bảng markdown |
| Lợi ích và hạn chế | Hai cột đặt cạnh nhau, mỗi ý một dòng | Bảng markdown 2 cột trong vault; HTML dựng thành 2 thẻ cạnh nhau, tiêu đề thẻ mang màu xanh lá / đỏ gạch |
| So sánh các lựa chọn thị trường | Bảng: mỗi hàng một sản phẩm, cột theo tiêu chí; khai khuôn cột trước khi đổ dòng (luật chuẩn văn bản) | Bảng markdown; nếu là hình đinh thì SVG có tô màu ô nổi bật |
| Quan hệ mạng lưới (đồ thị, hệ sinh thái) | Nút tròn nối cạnh, nhãn trên cạnh | Mermaid `graph` |

## Bẫy đã biết

- Mẫu gốc KHÔNG trích dẫn nguồn — bài của ta thì bắt buộc (quyết định đã chốt); đừng bắt chước mẫu ở điểm này.
- Mẫu nhồi 300–500 chữ một trang vì là cheat sheet; bài văn xuôi không nhồi hình kiểu đó — hình chen vào đúng chỗ thân bài đang giải thích.
- Mermaid trong HTML xuất: KHÔNG nhúng mermaid.js (file phình, cần mạng với một số cấu hình) — vẽ lại thành SVG nội tuyến theo bảng màu trên.
