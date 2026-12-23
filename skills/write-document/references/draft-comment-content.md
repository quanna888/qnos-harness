# Khuôn nội dung: góp ý dự thảo văn bản của cấp trên

Lớp nội dung dùng khi đơn vị được gửi một dự thảo (nghị quyết, quy chế, kế hoạch, biểu mẫu) để lấy ý kiến, và Giám đốc cần gửi văn bản góp ý hoặc phát biểu góp ý tại hội nghị. Lớp này ghép với hai lớp thể thức: `references/comment-letter-format.md` cho văn bản góp ý và `references/meeting-remarks-format.md` cho bài phát biểu. Lý lẽ dựng gói ở `source/draft-comment.md`.

## 1. Sản phẩm trung tâm là bảng các chỗ đề nghị sửa

Nội dung của cả hai văn bản nằm trong một file dữ liệu, `proposals.json`, đặt trong thư mục hồ sơ. Khuôn của file ở `templates/draft-comment/proposals.json`. Văn bản góp ý và bài phát biểu đều do máy sinh từ file này, nên một câu trích hay một ô vị trí chỉ gõ một lần.

| Tầng | Trường | Nội dung |
|---|---|---|
| Cả bảng | `draft`, `scope`, `sender` | Tên và phiên bản dự thảo, phạm vi góp ý, đơn vị góp ý |
| Cả bảng | `letter`, `remarks` | Phần chữ riêng của từng thể thức: nơi nhận, nhận xét chung, kiến nghị; lời chào, đoạn mở, lời kết |
| Ý kiến | `statement`, `argument`, `summary` | Câu chốt của ý kiến, đoạn lập luận để nói, câu tóm để viết |
| Dòng đề nghị sửa | `location` | Phần, mục kèm tên mục, điểm, cách gọi điểm đó, số trang |
| Dòng đề nghị sửa | `current` | Đoạn trích nguyên văn dự thảo; không trích được thì ghi chú tả nội dung hiện tại |
| Dòng đề nghị sửa | `proposed`, `reason` | Câu đề nghị và lý do, mỗi thứ viết một lần |
| Dòng đề nghị sửa | `allow_new`, `approved` | Số hay tên Giám đốc chủ ý đưa vào dù dự thảo không có; dấu Giám đốc đã duyệt dòng |

Mỗi dòng là một chỗ sửa. Một ý kiến có thể kéo theo nhiều dòng ở nhiều mục của dự thảo.

## 2. Bốn phép kiểm bằng máy

`scripts/check_proposals.py` đối chiếu bảng với bảng bố cục dự thảo do `scripts/map_draft.py` lập. Bảng còn lỗi thì `scripts/render_proposals.py` không sinh văn bản.

| Phép kiểm | Máy làm gì | Lỗi nó chặn |
|---|---|---|
| Câu hiện tại trùng nguyên văn | Tìm từng đoạn trích trong đúng phần, mục, điểm đã khai; chỉ bỏ qua khác biệt về khoảng trắng, kiểu dấu nháy, kiểu gạch nối | Trích theo trí nhớ, trích từ bản dự thảo cũ, trích nhầm mục |
| Ô vị trí đủ và khớp | Bắt buộc có phần, mục, tên mục, số trang; tên mục phải trùng dự thảo; số trang phải gồm đủ các trang chứa đoạn trích và không vượt ra ngoài các trang của điểm đã khai | Ô vị trí chỉ ghi "điểm ba, trang 8" khiến người cầm văn bản không dò ra |
| Câu đề nghị không có số hay tên lạ | So con số và tên viết bằng chữ Latin trong câu đề nghị với toàn văn dự thảo | Đưa chỉ tiêu nội bộ, tên công nghệ, số liệu nghiên cứu vào văn bản của cấp trên |
| Số phút nói | `scripts/count_slide_words.py --whole` đếm từ nói thành tiếng, không tính bảng | Bài phát biểu dài quá thời lượng được giao |

Số trang lấy theo lần dàn trang cuối của Word lưu trong file. Người nhận mở file bằng phần mềm khác thì số trang có thể lệch; khi đó phần, mục, điểm vẫn đủ để dò.

## 3. Ba phép thử bằng đọc

Máy không chấm được ba điều sau. Chấm ở nút challenge-as-approver và check-voice, từng dòng một.

1. **Cùng giọng và cùng mức khái quát với dự thảo.** Đặt câu đề nghị cạnh hai đến ba đoạn của chính dự thảo. Câu đề nghị chi tiết hơn các đoạn đó (có mốc thời gian nội bộ, tên hệ thống, cách làm) thì viết lại ở mức định hướng.
2. **Không nêu điều người đọc coi là đương nhiên.** Hỏi: "người chủ trì hội nghị có coi điều này là hiển nhiên không?". Có thì bỏ dòng.
3. **Từ chỉ thước đo phải rõ đo bằng gì.** Các từ như hiệu quả, chất lượng, giá trị phải đi kèm đại lượng đo được. Cách gọi đại lượng lấy từ nguồn chuyên môn của lĩnh vực, tra ở vòng nghiên cứu, không tự đặt.

## 4. Bài học đã gặp

- Viết góp ý khi chưa có file dự thảo thì không có thước về giọng và mức khái quát. Chưa có file thì xin file trước.
- Chỉ tiêu, mốc thời gian và tên công nghệ của đơn vị thuộc kế hoạch của đơn vị. Chúng ở lại trong trao đổi với Giám đốc, không vào câu đề nghị.
- Ô vị trí viết cho người đang cầm bản in dò tìm: phần, mục kèm tên mục, điểm, rồi mới tới trang.

## 5. Chạy loại này trong write-document

Đồ thị chung của write-document chạy cả hai loại `draft-comment-letter` và `draft-comment-remarks`; bảng dưới ghi việc riêng ở từng nút. Lệnh "scripts/..." chạy từ thư mục skill write-document. Hai loại dùng chung một thư mục hồ sơ khi cùng góp ý một dự thảo.

| Nút của write-document | Việc riêng của loại góp ý dự thảo |
|---|---|
| state-purpose | Chưa có file DOCX của dự thảo thì dừng và xin file. Hỏi thêm: phạm vi góp ý, gửi văn bản hay phát biểu hay cả hai, thời lượng phát biểu, nơi nhận và số văn bản đề nghị góp ý. Thông tin chưa có thì ghi ⟨chờ chốt⟩, không đoán. |
| compute-derived | Chạy "python3 scripts/map_draft.py <dự thảo.docx> -o <thư mục hồ sơ>/outline.json". Đọc danh sách phần và mục máy in ra, đối chiếu với mục lục nhìn thấy trong file. |
| read-vault-sources | Đọc dự thảo theo bảng bố cục. Chép hai đến ba đoạn làm thước về giọng vào goal.md. |
| research-topic | Chỉ chạy khi một ý kiến dùng từ chỉ thước đo. Kết quả nghiên cứu ghi vào goal.md, không vào câu đề nghị. |
| lock-goal | Mạch kể là danh sách ý kiến, mỗi ý một câu chốt. Giám đốc chốt danh sách ý kiến trước khi lập bảng. |
| map-storyline-to-template | Chép `templates/draft-comment/proposals.json` vào thư mục hồ sơ và điền. Chạy "python3 scripts/check_proposals.py <proposals.json> --outline <outline.json>" tới khi 0 lỗi. Trình Giám đốc bảng các chỗ đề nghị sửa, mỗi dòng bốn ô: vị trí, câu hiện tại, câu đề nghị, lý do. Dòng nào Giám đốc duyệt thì đổi `approved` thành true. |
| draft-document | Chạy "python3 scripts/render_proposals.py <proposals.json> --outline <outline.json> --letter <file> --remarks <file>". Không gõ tay câu trích hay ô vị trí vào bản nội dung. Muốn đổi câu chữ thì sửa proposals.json rồi sinh lại. |
| check-numbers | Kết quả của check_proposals.py dùng cho lớp này. |
| check-form | Chạy "python3 scripts/check_draft.py form" với loại tương ứng để soát khối thể thức. Bài phát biểu chạy thêm "python3 scripts/count_slide_words.py <bài phát biểu> --whole" và so với thời lượng được giao. |
| challenge-as-approver, check-voice | Chấm ba phép thử ở mục 3 cho từng dòng. |
| export-format | Xuất bằng "python3 scripts/export_format.py --type <loại> --draft <bản nội dung> --out <file.docx>". Bài phát biểu được kẻ viền bảng. |

## Căn cứ

| Khóa | Áp vào đâu |
|---|---|
| `model-as-source` | Mục 1: câu trích và ô vị trí có một nguồn máy đọc được, hai văn bản là bản in ra từ nguồn đó. |
| `poka-yoke` | Mục 2: lỗi trích sai và lỗi số trang bị chặn bằng máy trước khi sinh văn bản. |
| `vptw-hd29-comment-synthesis` (nháp) | Mục 2 và lớp thể thức văn bản góp ý: ý kiến đề nghị sửa ghi nguyên văn và nêu rõ vị trí trong dự thảo; bố cục ba phần. |
