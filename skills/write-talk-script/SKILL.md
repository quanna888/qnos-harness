---
name: write-talk-script
description: Quy trình viết lời dẫn thuyết trình (script) theo từng slide cho bài trình bày của Giám đốc TTCN — nạp deck đã có và quyển thuyết minh, chốt câu chốt từng slide với Giám đốc, viết lời nói theo khuôn chưng từ hai script thật, soát bằng lint và humanizer, xuất bản DOCX để cầm đọc. Dùng khi user nói "viết script thuyết trình", "viết lời dẫn cho deck", "kịch bản nói cho slide", "script báo cáo", "lời thuyết minh từng slide".
vong_nghien_cuu: khong
nap_bat_buoc:
  - "skills/write-talk-script/references/script-form.md"
  - "skills/write-talk-script/templates/talk-script/script.md"
gates: [lint_document]
techniques: [conclusion-first, plain-language, take-vs-fact, humanizer-signs-of-ai, vds-slide-blueprint]
inputs:
  - "deck đã dựng (file .pptx hoặc script build pptxgenjs trong pptx-src/ của project)"
  - "nguồn chữ và số của deck (quyển thuyết minh, file khung slide, báo cáo tháng) — số trong script chỉ lấy từ đây"
  - "bốn thông số Giám đốc chốt: người nghe · thời lượng · xưng hô · thông điệp một câu của cả bài"
  - "bảng câu chốt từng slide Giám đốc duyệt (điểm dừng 1)"
---

# Viết lời dẫn thuyết trình — nạp deck → chốt câu chốt → viết → soát → xuất DOCX

Skill này đóng khuôn loại việc viết lời Giám đốc sẽ nói khi đứng trước từng slide. Đầu vào là deck đã có, đầu ra là một file `(C)` trong project của bài và một bản DOCX cùng nội dung để cầm đọc. Khuôn lời nói chưng từ hai script thật Giám đốc đã dùng (script báo cáo kế hoạch năm 2027 trước Ban Tổng Giám đốc và script tham luận sơ kết quý III/2026); phần khai frontmatter ở trên là hợp đồng cho máy chấm, thân dưới là quy trình cho model.

Bản MÁY-SINH từ qnos-harness (`skills/write-talk-script/SKILL.md`). Sửa ở đó rồi `make release`.

## Khi nào dùng

User đã có deck và cần lời để nói theo từng slide. Nếu chưa có deck mà cần bài văn xuôi định hướng → skill `write-strategy-talk`. Nếu là deck chào một khách hàng cụ thể → skill `write-sales-deck` (bước kịch bản nói của skill đó dùng lại khuôn ở đây). Nếu chỉ cần sửa chữ trên slide → sửa script build của deck, không phải việc của skill này.

## File kèm

| File | Vai | Dùng khi |
|---|---|---|
| `references/script-form.md` | Khuôn lời nói chưng từ hai script thật: cấu trúc khối theo slide, giọng, công thức mở và kết, độ dài, danh sách lỗi hay gặp | Đọc TRƯỚC khi viết bất kỳ khối nào; đối chiếu lại ở bước soát |
| `templates/talk-script/script.md` | Bộ xương file `(C)` đạt chuẩn văn bản: frontmatter, ba câu mở đầu, bảng thông số, khối slide mẫu, mục Căn cứ | Chép ra project của bài rồi điền, không sửa bản gốc |
| `scripts/count_slide_words.py` | Đếm số từ từng khối slide và ước thời lượng nói theo hệ số trong `script-form.md` | Sau khi viết xong thân, trước điểm dừng 2 |
| `scripts/export_docx.py` | Bỏ phần đầu file dành cho vault (frontmatter, ba câu mở đầu, callout, mục Căn cứ) rồi gọi pandoc ra DOCX | Bước xuất, sau khi Giám đốc duyệt thân |

## Bước 1 — NẠP

Đọc theo thứ tự, thiếu thứ nào thì dừng hỏi Giám đốc MỘT câu một lượt:

1. **Deck**: file `.pptx` (đọc bằng skill `markitdown` hoặc python-pptx) hoặc script build trong `pptx-src/`. Lập danh sách slide theo đúng số thứ tự và tiêu đề trên deck. Slide thắng script: tiêu đề và số liệu trên slide là mốc, lời nói bám theo, không bịa thêm slide.
2. **Nguồn chữ và số**: quyển thuyết minh, file khung slide, báo cáo tháng mà CLAUDE.md của project chỉ định. Mọi con số trong script phải tra được về một trong các nguồn này hoặc về chính slide; số không có nguồn thì không nói.
3. **Script cũ cùng loại** trong project hoặc trong thư mục Giám đốc chỉ (bản `.docx` đọc bằng pandoc). Có script cũ thì giọng và xưng hô bám theo bản gần nhất.
4. **Bốn thông số**: người nghe · thời lượng · xưng hô ("em" trước Ban Tổng Giám đốc nội bộ, "tôi" trước hội nghị đông người, theo hai mẫu thật) · thông điệp một câu của cả bài. Thông điệp cả bài phải khớp `GOALS.md` và Chess Move đã chốt, cấm tự chế trục chiến lược.

## Bước 2 — CHỐT CÂU CHỐT TỪNG SLIDE (điểm dừng 1)

Lập bảng ba cột: số slide · tiêu đề trên deck · câu chốt một câu Giám đốc sẽ muốn người nghe nhớ sau slide đó. Đưa Giám đốc duyệt bảng này TRƯỚC khi viết thân, vì sửa một câu rẻ hơn sửa bốn mươi khối lời. Slide ngăn phần và slide mục lục ghi câu chốt là câu dẫn vào phần.

## Bước 3 — VIẾT

Chép `templates/talk-script/script.md` vào thư mục project của bài, tên `(C) Script — <tên bài>.md`. Viết từng khối theo khuôn ở `references/script-form.md`: mỗi slide một khối, mở bằng câu chốt, rồi bằng chứng có số, rồi một câu bắc sang slide sau. Lời nói viết cho tai nghe: câu dưới 20 từ, chủ động, đánh số "Thứ nhất, thứ hai" hoặc "Một là, hai là" khi liệt kê, số liệu và câu chốt in đậm để mắt bắt được khi đang đứng nói. Không đọc lại gạch đầu dòng trên slide; lời nói bổ sung nghĩa cho slide chứ không lặp slide.

Chạy `python3 scripts/count_slide_words.py <file.md>` để xem số từ từng slide và tổng thời lượng ước tính; lệch thời lượng Giám đốc chốt thì cắt ở slide dài nhất trước.

## Bước 4 — SOÁT (điểm dừng 2)

Hàng rào lint tự chạy sau mỗi lần ghi; lỗi thì sửa ngay. Rồi qua skill `humanizer` cho toàn bộ lời nói. Cuối cùng tự đọc to một lượt theo danh sách lỗi hay gặp ở cuối `references/script-form.md`: câu dài phải lấy hơi hai lần, ẩn dụ người nghe không hiểu, thuật ngữ tiếng Anh chưa kèm nghĩa, hai slide liền nhau mở cùng một kiểu câu. Trình Giám đốc bản thân đầy đủ; file giữ `status: nháp`, Giám đốc đọc và tự đổi trạng thái.

## Bước 5 — XUẤT DOCX

Giám đốc duyệt xong thì chạy `python3 scripts/export_docx.py <file.md> <đích.docx>`; script bỏ phần đầu file dành cho vault và mục Căn cứ, giữ nguyên bảng thông số, phần, khối slide. Bản DOCX đặt cạnh file `(C)` trong project; Giám đốc cần bản ở thư mục khác (ví dụ Downloads) thì chép thêm, bản trong project vẫn là bản gốc. Sửa lời sau đó là sửa file `(C)` rồi xuất lại, không sửa tay DOCX.

## Xong khi

Danh sách slide trong script khớp một-một với deck · bảng câu chốt đã được Giám đốc duyệt · mọi con số truy được về slide hoặc nguồn chữ và số · thời lượng ước tính nằm trong mức Giám đốc chốt · lint máy sạch · lời nói đã qua humanizer · bản DOCX sinh từ file `(C)` ở trạng thái nháp chờ Giám đốc.
