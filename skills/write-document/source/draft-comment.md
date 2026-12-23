# Lý lẽ dựng gói khuôn góp ý dự thảo

Gói này phục vụ việc góp ý một dự thảo văn bản của cấp trên, ra hai sản phẩm: văn bản góp ý và bài phát biểu tại hội nghị. Nó đúc từ một ca thật: Giám đốc góp ý một dự thảo nghị quyết, qua ba bản văn bản góp ý và hai bản bài phát biểu mới được duyệt. File này ghi vì sao gói có hình dạng hiện tại. Cách dùng ở `references/draft-comment-content.md`.

## Ba lỗi của ca thật và chỗ gói chặn từng lỗi

| Lỗi đã xảy ra | Nguyên nhân | Chỗ gói chặn |
|---|---|---|
| Câu đề nghị mang chỉ tiêu nội bộ, tên công nghệ và số liệu nghiên cứu | Viết khi chưa có file dự thảo, lấy độ chi tiết của kế hoạch đơn vị làm chuẩn | Nút state-purpose dừng khi chưa có file; `check_proposals.py` so số và tên trong câu đề nghị với toàn văn dự thảo |
| Ô vị trí thiếu phần và mục | Ô vị trí viết theo cách người viết nhớ văn bản | `check_proposals.py` bắt buộc đủ phần, mục, tên mục, trang và đối chiếu với bảng bố cục |
| Hai văn bản lệch nhau sau mỗi vòng sửa | Văn bản góp ý và bài phát biểu viết tay riêng, sửa bản này quên bản kia | Một bảng `proposals.json`, `render_proposals.py` sinh cả hai |

Hai lỗi còn lại của ca thật máy không chặn được: dùng từ chỉ thước đo chưa rõ nghĩa và nêu điều người nghe coi là đương nhiên. Chúng thành hai phép thử bằng đọc ở mục 3 của `references/draft-comment-content.md`.

## Vì sao một lớp nội dung ghép hai lớp thể thức

Bảng đăng ký `references/report-types.json` tách thể thức (theo loại văn bản) khỏi nội dung (theo mục đích), theo khóa `faceted-classification` (nháp) của kho căn cứ. Phép thử của khóa đó: đổi giá trị của một mặt có buộc đổi giá trị của mặt kia không. Ở ca này thì không: cùng một bảng các chỗ đề nghị sửa in ra được cả văn bản góp ý lẫn bài phát biểu, và bài phát biểu về việc khác (không phải góp ý dự thảo) vẫn dùng được thể thức phát biểu. Vì vậy có một lớp nội dung `draft-comment` và hai lớp thể thức `comment-letter`, `meeting-remarks`, ghép thành hai loại.

Việc tính, soát và sinh bản nội dung không đổi theo thể thức, nên ba chương trình `map_draft.py`, `check_proposals.py`, `render_proposals.py` khai ở lớp nội dung. `load_type_package.py` gộp script của lớp nội dung với đường xuất của lớp thể thức.

## Vì sao không dùng khuôn Tham luận

Tham luận (`references/talk-format.md`) là bài nói có slide của người đứng đầu đơn vị, bắt buộc phần đặt vấn đề, phần kết và lời cảm ơn. Bài phát biểu góp ý không có slide, không có các phần đó, và mỗi ý kiến mang một bảng đối chiếu. Hai thể thức chỉ chung chương trình chuyển Markdown sang DOCX (`export_talk_docx.py`) và chương trình đếm từ (`count_slide_words.py`); mỗi chương trình thêm một lựa chọn thay vì lập bản thứ hai.

## Vì sao tính lại số thứ tự và số trang từ file DOCX

Trong file Word, số thứ tự của danh sách đánh tự động không nằm trong chữ của đoạn; chuyển sang Markdown bằng công cụ có sẵn thì mất số trang. Người góp ý lại cần cả hai để ghi "nhiệm vụ 3 (trang 9)". `map_draft.py` đọc thẳng XML của file: tính số thứ tự từ `word/numbering.xml` và đếm dấu ngắt trang Word ghi ở lần dàn trang cuối. Ở ca thật, phép kiểm số trang đã bắt được một ô vị trí ghi hai trang cho một đoạn nằm trọn trong một trang.

## Chưa dựng

- Khối đầu và khối ký của văn bản góp ý theo thể thức văn bản của đơn vị gửi.
- Đọc số thứ tự khai trong style của đoạn, và danh sách đánh số lồng trong một điểm.
- Bước trình Giám đốc duyệt từng dòng hiện làm trong chat; chưa có trang duyệt riêng.
- Đối chiếu khuôn văn bản góp ý với bản gốc Hướng dẫn 29-HD/VPTW; căn cứ `vptw-hd29-comment-synthesis` còn ở trạng thái nháp.
