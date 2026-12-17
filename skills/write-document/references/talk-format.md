# Khuôn thể thức: Tham luận

Lớp thể thức của loại văn bản Tham luận: bài nói của người đứng đầu một đơn vị tại hội nghị, kèm slide. Tham luận không thuộc danh mục 29 loại văn bản hành chính của Nghị định 30/2020/NĐ-CP; thể thức lấy từ thông lệ văn kiện hội nghị, rút từ các tham luận thật đã thu (bảng mẫu nằm ở `learned/talk/genre-samples.md`, ngoài repo).

## Thể thức bắt buộc

| Khối | Nội dung | Vì sao |
|---|---|---|
| Bảng thông số trình bày | Hội nghị, người nghe, người trình bày, số slide, thời lượng tính bằng phút nói, xưng hô | Người cầm đọc biết nói với ai, bao lâu, xưng gì |
| Lời chào theo cấp | Các dòng "Kính thưa" từ cấp cao xuống | Mọi tham luận toàn văn đã thu đều mở như vậy |
| Đoạn mở bốn ý | Theo thứ tự: hiện trạng của đơn vị; cái được mất có số và nguồn; chủ đề kèm lý do chọn; các phần của bài | Thiếu chủ đề và lý do chọn thì người nghe không biết bài nói về gì; câu báo chủ đề trơn ("tôi xin tham luận về...") lại không giữ được người nghe |
| Thân chia phần đánh số La Mã | Đặt vấn đề, giải pháp, lộ trình | Người nghe theo được bài nói dài |
| Phần kết | Cam kết của đơn vị, lời chúc, lời cảm ơn | Mọi tham luận toàn văn đã thu đều kết như vậy |
| Trang bìa và mục lục | Slide 1 là trang bìa (tên đơn vị, tên bài, hội nghị). Slide 2 là mục lục, mỗi phần La Mã một dòng kèm số trang. Lời chào đi với trang bìa, câu báo các phần của bài đi với mục lục | Giám đốc yêu cầu hai trang riêng khi duyệt bộ slide tham luận thật đầu tiên |

Không có: số và ký hiệu văn bản, nơi nhận, khối ký.

## Mỗi slide một khối

Dòng tiêu đề `**Slide N: <tên>**`, rồi lời nói. Script cầm đọc chỉ chứa lời nói thành tiếng; câu chốt của từng slide nằm ở mạch kể trong `goal.md`, không in vào script. Lời nói in đậm câu chốt và con số. Liệt kê bằng "Một là, hai là" hoặc "Thứ nhất, thứ hai". Xưng "tôi, chúng tôi" trước hội nghị đông người.

## Giọng văn

Giọng lấy từ văn của chính người trình bày làm thước (file mẫu nằm ở `learned/talk/`, ngoài repo), không theo luật viết câu trả lời chat. Luật câu ngắn dưới 20 từ không áp. Luật soát văn máy chỉ áp phần không trái mẫu giọng; cặp "không chỉ… mà còn", "không phải… mà là" được dùng vừa phải khi văn mẫu có dùng.

Đặc điểm giọng phải có:

- Câu trọn ý, dùng từ đầy đủ và trang trọng; không để dấu hai chấm cắt câu thành danh sách.
- Câu mở nêu cái được mất của tổ chức người nghe; chủ đề đến sau, kèm lý do chọn.
- Mỗi khẳng định then chốt kèm lý do và điều người nghe nhận được.
- Giọng người đứng đầu tuyên bố lựa chọn của đơn vị mình.
- Mỗi câu nói trọn trong một hơi; câu có hai dấu chấm phẩy thì cắt.

## Đường xuất

Script cầm đọc xuất DOCX bằng `scripts/export_talk_docx.py` (bỏ phần chỉ dành cho vault). Khuôn lời nói theo từng slide (khối theo slide, công thức mở và kết, độ dài, lỗi hay gặp) ở `references/talk-script-form.md`; `scripts/count_slide_words.py` đếm số từ từng khối và ước thời lượng nói.

Bộ slide không do gói này dựng. Bài có slide chạy chuỗi talk-with-slides của run-workflow: tiêu đề từng slide trong bản nội dung là câu chốt của slide đó và phải khớp mạch kể trong goal.md; build-deck dựng slide từ các câu chốt ấy, không đặt câu chốt mới. Bài đã có deck sẵn thì chạy write-document ở chế độ speech-for-existing-deck.
