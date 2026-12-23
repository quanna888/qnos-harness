# Khuôn thể thức: văn bản góp ý

Lớp thể thức của văn bản một đơn vị gửi cơ quan soạn thảo để tham gia ý kiến vào một dự thảo. Khuôn này đang ở trạng thái chưa đủ: bố cục ba phần đã có căn cứ, nhưng chưa có văn bản thật nào do Giám đốc duyệt và gửi đi theo khuôn. Các phần còn thiếu ghi ở `missing_parts` của loại `draft-comment-letter` trong `references/report-types.json`.

## Bố cục ba phần

| Phần | Nội dung | Nguồn trong bảng các chỗ đề nghị sửa |
|---|---|---|
| Dòng Kính gửi và câu căn cứ | Nơi nhận; số và ngày văn bản đề nghị góp ý; tên và phiên bản dự thảo; đơn vị góp ý | `letter.recipient`, `letter.request_ref`, `draft`, `sender` |
| I. Nhận xét chung | Mức nhất trí với dự thảo; nhận xét về bố cục và chất lượng; các ý kiến lớn, mỗi ý một câu chốt kèm câu tóm | `letter.general_remarks`, `statement` và `summary` của từng ý kiến |
| II. Góp ý cụ thể | Từng chỗ đề nghị sửa, xếp theo trình tự bố cục của dự thảo, gom theo phần và mục. Mỗi chỗ ghi: vị trí và trang, lý do, nội dung hiện tại nguyên văn, câu đề nghị | Các dòng đã duyệt |
| III. Đề xuất, kiến nghị | Điều đề nghị cơ quan soạn thảo làm tiếp | `letter.recommendations` |

Bố cục ba phần và yêu cầu ghi nguyên văn kèm vị trí lấy từ Hướng dẫn 29-HD/VPTW ngày 09/12/2024 của Văn phòng Trung ương Đảng về tổng hợp ý kiến góp ý vào các dự thảo văn kiện Đại hội XIV. Hướng dẫn đó viết cho bản tổng hợp ý kiến của một cấp ủy. Áp bố cục ấy cho văn bản góp ý của một đơn vị là suy luận của Claude: cơ quan soạn thảo sẽ tổng hợp theo đúng ba phần này, nên văn bản gửi lên cùng bố cục thì họ ghép được ngay. Suy luận này chưa đối chiếu với một văn bản góp ý thật đã gửi.

## Điều chưa biết thì để ô chờ

Nơi nhận và số văn bản đề nghị góp ý chưa có thì máy in `⟨chờ chốt: ...⟩` vào đúng chỗ. Không suy nơi nhận từ tên dự thảo.

## Khác bài phát biểu ở đâu

Văn bản góp ý xếp theo thứ tự của dự thảo, bài phát biểu xếp theo ý kiến. Văn bản góp ý xưng tên đơn vị, bài phát biểu xưng "tôi". Câu trích, câu đề nghị và ô vị trí của hai văn bản là một, do `scripts/render_proposals.py` in ra từ cùng một bảng.

## Đường xuất

Xuất DOCX bằng `scripts/export_talk_docx.py` qua `scripts/export_format.py`. Bản DOCX chưa có khối đầu và khối ký theo thể thức văn bản của đơn vị gửi; văn thư hoàn thiện hai khối đó.
