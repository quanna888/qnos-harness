---
objective: "<Một câu tiếng Việt thường — lời dẫn cho bài trình bày gì, nói trước ai.>"
status: "nháp"
loai: "bao-cao"
---
# (C) Script — <Tên bài trình bày>

**File này là gì:** lời Giám đốc sẽ nói theo từng slide của deck <tên deck, wikilink nếu deck có file trong vault>.

**Dùng khi nào:** cầm đọc khi trình bày; sửa lời là sửa file này rồi xuất lại bản DOCX.

**Đứng đâu:** thuộc project <tên project>; số liệu lấy từ <nguồn chữ và số của bài>.

> [!note]- Luật vận hành (cho Claude)
> Slide thắng script: số thứ tự và tiêu đề khối phải trùng deck. Mọi con số trong lời phải tra được về slide hoặc nguồn chữ và số khai ở câu "Đứng đâu". Một bài một bộ xưng hô theo bảng thông số. Sửa xong thì chạy `scripts/count_slide_words.py` rồi `scripts/export_talk_docx.py` của skill `write-document`; không sửa tay bản DOCX.

## Thông số

| Thông số | Giá trị |
|---|---|
| Người nghe | <Ban Tổng Giám đốc / hội nghị ...> |
| Thời lượng | <khoảng N phút> |
| Hình thức | Kịch bản lời nói theo trình tự <N> slide |
| Xưng hô | <"em" + "chúng ta" + "TTCN" / "tôi" + "chúng tôi"> |
| Thông điệp cả bài | <một câu> |

## PHẦN MỞ ĐẦU

**Slide 1 – <Tên slide trên deck>**

> **Câu chốt:** <một câu người nghe nhớ sau slide này>

<Kính thưa ... Hôm nay <đơn vị> xin báo cáo ...>

**Slide 2 – Mục lục**

> **Câu chốt:** <bài đi theo mạch gì>

Báo cáo gồm <N> phần. Thứ nhất, <...>. Thứ hai, <...>. Và cuối cùng là <...>.

*Chuyển ý:* <câu bắc sang phần 1>

## I. <TÊN PHẦN 1>

**Slide 3 – <Tên slide trên deck>**

> **Câu chốt:** <một câu>

<Đoạn 1: câu chốt nói ra miệng.>

<Đoạn 2: bằng chứng có số kèm mốc so sánh, **số in đậm**.>

<Đoạn 3: bài toán tiếp theo hoặc câu bắc sang slide sau.>

## <Các phần tiếp theo, mỗi slide một khối như trên>

## Slide cuối – Kết thúc

**Slide <N> – Kết thúc**

> **Câu chốt:** <thông điệp hai vế: năm cũ đã làm gì, năm mới phải chuyển thành gì>

Trên đây là toàn bộ <tên bài>. Nếu phải chốt lại bằng một thông điệp, <xưng hô> xin nhấn mạnh: **<thông điệp>**.

<Đơn vị> kính đề nghị <người nghe> xem xét và cho ý kiến chỉ đạo về <cái gì>.

<Câu chào kết.>

## Căn cứ

| Khóa | Tên | Áp vào đâu trong file này |
|---|---|---|
| `conclusion-first` | Kết luận trước | Mỗi khối slide mở bằng dòng Câu chốt rồi mới tới bằng chứng |
| `plain-language` | Ngôn ngữ dễ hiểu | Lời nói câu dưới 20 từ, chủ động, thuật ngữ kèm nghĩa ở lần đầu |
| `take-vs-fact` | Gắn nhãn nguồn gốc mệnh đề | Mọi con số trong lời truy về slide hoặc nguồn khai ở câu Đứng đâu |
| `humanizer-signs-of-ai` | Soát dấu hiệu văn máy | Toàn bộ lời nói qua skill humanizer trước khi trình |
| `vds-slide-blueprint` | Khuôn báo cáo chiến lược VDS | Phần và khối slide bám trang ngăn phần và tiêu đề kết luận của deck |
