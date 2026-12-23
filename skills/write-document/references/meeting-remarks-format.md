# Khuôn thể thức: phát biểu ý kiến tại hội nghị

Lớp thể thức của bài phát biểu ngắn của một đại biểu tại hội nghị, khi hội nghị lấy ý kiến về một văn bản. Bài này không có slide và không phải Tham luận (`references/talk-format.md`): người nói tham gia ý kiến vào văn bản của người khác, không trình bày chủ trương của đơn vị mình. Khuôn đúc từ một bài phát biểu thật Giám đốc đã duyệt; mẫu nằm ở `learned/draft-comment/`, ngoài repo.

## Thể thức bắt buộc

| Khối | Nội dung | Vì sao |
|---|---|---|
| Tên bài | "Phát biểu góp ý" kèm tên dự thảo | Người cầm bản in biết bài nói về văn bản nào |
| Dòng nội dung | Phạm vi góp ý, thời lượng tính bằng phút nói, phiên bản dự thảo được đối chiếu | Người nói biết mình có bao lâu; người đọc biết bảng đối chiếu theo bản nào |
| Lời chào | Dòng "Kính thưa" theo thành phần hội nghị | Thông lệ phát biểu tại hội nghị |
| Đoạn mở | Mức nhất trí với dự thảo, điểm đồng tình cụ thể, số ý kiến sẽ tham gia | Người chủ trì biết ngay bài có mấy ý |
| Mỗi ý kiến một mục | Tiêu đề là câu chốt của ý kiến, đánh thứ tự bằng chữ ("Thứ nhất", "Thứ hai"); một đoạn lập luận; một bảng đối chiếu | Người nghe theo được từng ý; người ghi biên bản chép được câu chốt |
| Bảng đối chiếu | Ba cột: vị trí trong dự thảo, nội dung hiện tại, đề nghị sửa | Câu chữ cụ thể nằm cạnh câu hiện tại, ban soạn thảo dò được ngay |
| Lời kết | Một đến hai câu: gửi câu chữ cụ thể bằng văn bản, hết ý kiến, cảm ơn | Bài phát biểu ngắn không có phần kết riêng |

Không có: slide, phần đặt vấn đề, phần lộ trình, lời cam kết của đơn vị, lời chúc, số và ký hiệu văn bản, khối ký.

## Bảng đối chiếu

Bảng in ra để cầm theo và để gửi ban soạn thảo; người nói không đọc bảng thành tiếng. Vì vậy đoạn lập luận phía trên bảng phải tự đủ nghĩa khi nghe: nêu đề nghị bằng lời và gọi vị trí theo cách nói ("nhiệm vụ 3", "giải pháp 8").

Ô vị trí viết đủ phần, mục kèm tên mục, điểm, rồi tới trang. Ô nội dung hiện tại là đoạn trích nguyên văn trong dấu nháy; chỗ dự thảo chưa có nội dung thì tả bằng một câu. Ô đề nghị sửa là câu chữ đề nghị trong dấu nháy, có thể kèm một lời dẫn ngắn như "Giữ nguyên, bổ sung cuối đoạn:".

Ba ô này do `scripts/render_proposals.py` in ra từ bảng các chỗ đề nghị sửa; không gõ tay.

## Độ dài và giọng

Thời lượng tính trên phần nói thành tiếng, khoảng 250 từ một phút; `scripts/count_slide_words.py --whole` đếm và bỏ qua bảng. Bài quá thời lượng thì bớt ý kiến hoặc rút đoạn lập luận, không nói nhanh hơn.

Giọng của một đại biểu tham gia ý kiến: xưng "tôi", dùng "tôi đề nghị", "tôi xin tham gia"; mở mỗi ý bằng điều dự thảo đã làm được rồi mới tới chỗ cần bổ sung. Câu trọn ý, nói được trong một hơi. Số liệu trong đoạn lập luận lấy từ chính dự thảo.

## Đường xuất

Bản cầm đọc xuất DOCX bằng `scripts/export_talk_docx.py` với tham số `--table-borders` để bảng đối chiếu có viền; tham số này khai ở `export_args` của lớp thể thức trong `references/report-types.json`, nên gọi qua `scripts/export_format.py` là đủ.
