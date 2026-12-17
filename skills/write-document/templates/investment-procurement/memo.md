---
objective: "<Một câu tiếng Việt thường: tờ trình xin ai phê duyệt khoản chi gì, bao nhiêu, để làm gì.>"
status: "nháp"
loai: "bao-cao"
---
# (C) Tờ trình — <trích yếu ngắn>

**File này là gì:** bản nội dung của tờ trình xin <người duyệt> phê duyệt <khoản chi>, làm nguồn để xuất bản DOCX trình ký.

**Dùng khi nào:** Giám đốc duyệt nội dung trước khi xuất DOCX; các ô ⟨chờ chốt⟩ do Giám đốc điền trước khi phát hành.

**Đứng đâu:** <nguồn nội dung, mỗi wikilink kèm nửa câu giải thích file đó là gì>; số liệu kinh phí sinh từ file `budget.json` cùng thư mục bằng `scripts/compute_budget.py` của skill `write-document`.

> [!note]- Luật vận hành (cho Claude)
> File này là nguồn nội dung của tờ trình; bản DOCX dựng từ đây bằng `scripts/export_memo_docx.py` của skill `write-document`, sửa nội dung thì sửa ở đây rồi xuất lại. Mọi số tiền lấy từ `computed.json` do `compute_budget.py` sinh từ `budget.json` cùng thư mục: sửa số thì sửa `budget.json`, chạy lại script, dán lại bảng; không gõ tay số trong file này. Ô ⟨chờ chốt⟩ chỉ Giám đốc điền. Soát bằng `check_memo.py` sau mỗi lần sửa.

## Kết luận trước

<Ba đến năm câu cho Giám đốc: xin ai duyệt gì, tổng bao nhiêu và nguồn nào, mua lại được gì, rủi ro được khoanh thế nào, còn những ô ⟨chờ chốt⟩ nào.>

---

| <TÊN CƠ QUAN CHỦ QUẢN><br>**<TÊN ĐƠN VỊ TRÌNH>**<br>Số: /TTr-<đơn vị cấp trên>-<đơn vị trình><br><br>**PHÊ DUYỆT**<br>Ngày tháng năm <năm><br>**<CHỨC DANH NGƯỜI DUYỆT>** | **CỘNG HÒA XÃ HỘI CHỦ NGHĨA VIỆT NAM**<br>**Độc lập - Tự do - Hạnh phúc**<br>*Hà Nội, ngày tháng năm <năm>* |
|---|---|

**TỜ TRÌNH**

**Về việc <phê duyệt chủ trương và kinh phí ...>**

Kính gửi: <Chức danh người duyệt>.

Căn cứ <kế hoạch sản xuất kinh doanh hoặc kế hoạch đầu tư năm đã được duyệt>;

Căn cứ <chủ trương hoặc kết luận của cấp trên, có số hiệu và ngày>;

Căn cứ <báo giá hoặc đề xuất của đối tác, phiên bản và ngày; bỏ dòng này nếu không có>;

Căn cứ chức năng, nhiệm vụ của <đơn vị trình>,

<Đơn vị trình> kính trình <người duyệt> xem xét, phê duyệt <nội dung trích yếu>, cụ thể như sau:

**Tóm tắt.** <Bỏ ra bao nhiêu, trong bao lâu, mua lại được gì, tiền đi theo điều kiện gì.>

## I. SỰ CẦN THIẾT

### 1. Thực trạng

<Thực trạng bằng số đo, mỗi số có nguồn ở Phụ lục 4. Việc gì xảy ra nếu không chi.>

### 2. Vì sao chọn phương án này

<Tự xây, mua, thuê ngoài hay hợp tác đối tác, và lý do theo thang năm câu hỏi build-buy-oss-ladder. Vì sao làm bây giờ, gắn kế hoạch năm hoặc Chess Move đã chốt.>

## II. MỤC TIÊU VÀ PHẠM VI

### 1. Mục tiêu

- <Mục tiêu 1: chỉ số, ngưỡng, cách đo.>

### 2. Phạm vi

<Việc sẽ làm.>

**Phạm vi phê duyệt:** <tờ trình chỉ xin ...; việc ... sẽ trình riêng trên cơ sở kết quả ...>.

## III. NỘI DUNG VÀ KINH PHÍ ĐỀ XUẤT

### 1. Hạng mục và kinh phí

<Dán nguyên trường markdown của computed.json: bảng hạng mục, dòng tổng, dòng bằng chữ, dòng quy đổi ngoại tệ nếu có.>

### 2. Sở cứ tính toán

<Sở cứ khối lượng và đơn giá từng hạng mục; chi tiết ở Phụ lục 1.>

### 3. Nguồn kinh phí và ngân sách

Nguồn kinh phí: <chi phí sản xuất kinh doanh năm ..., hạng mục ... | vốn đầu tư ...>.

<Nhánh chi phí: dán khối ngân sách năm từ computed.json; chưa có số thì để ⟨chờ chốt⟩ cho từng dòng kế hoạch, đã dùng, còn lại. Nhánh vốn đầu tư: xóa đoạn này, giữ khối THÔNG TIN CHUNG DỰ ÁN ngay dưới.>

### THÔNG TIN CHUNG DỰ ÁN

<Chỉ nhánh vốn đầu tư; nhánh chi phí xóa cả mục này.>

- Tên dự án: <khớp tên trong danh mục kế hoạch đầu tư năm>.
- Nhóm dự án: <...>.
- Người quyết định chủ trương đầu tư: <...>. Người quyết định đầu tư: <...>.
- Chủ đầu tư: <...>. Đại diện chủ đầu tư: <...>.
- Địa điểm đầu tư: <...>.
- Tổng mức đầu tư: <số từ computed.json> đồng (<đã bao gồm thuế GTGT>). (Bằng chữ: <grand_total_words>).
- Nguồn vốn đầu tư: <...>.
- Hình thức đầu tư: <...>. Hình thức quản lý dự án: <...>.
- Đối tượng thụ hưởng: <...>. Đơn vị lập dự án: <...>.

<Dán bảng tổng mức đầu tư và bảng phân bổ vốn từ computed.json.>

### 4. Thời gian thực hiện và thanh toán

Thời gian thực hiện: <...>. Thanh toán theo <mốc nghiệm thu ở Phụ lục 3>.

## IV. HIỆU QUẢ

<Định lượng có số đo gốc; nhánh vốn đầu tư có doanh thu dán dòng NPV, IRR, thời gian hoàn vốn từ computed.json. Liệt kê những thứ còn giá trị kể cả khi mục tiêu không đạt.>

## V. TỔ CHỨC THỰC HIỆN

### 1. Phân công

- **<Đơn vị trình>:** <chủ trì, đầu mối đối tác, nghiệm thu kỹ thuật, báo cáo>.
- **<Đơn vị chủ nghiệp vụ>:** <xác nhận kết quả nghiệp vụ>.
- **Phòng Đầu tư - Hành chính:** lựa chọn đối tác, đàm phán và ký hợp đồng theo quy chế mua sắm sau khi tờ trình được phê duyệt.
- **Phòng Tài chính Kế toán:** cấp kinh phí và thanh toán theo nghiệm thu thực tế.
- **Phòng Công nghệ thông tin:** <kết nối, an toàn thông tin, kiểm tra trước nghiệm thu>.

### 2. Lộ trình và báo cáo

<Mốc, thời gian, sản phẩm nghiệm thu; chế độ báo cáo.>

## VI. ĐỀ XUẤT, KIẾN NGHỊ

<Kiến nghị, hoặc "Không".>

## VII. DANH MỤC HỒ SƠ KÈM THEO

<Chỉ nhánh vốn đầu tư; nhánh chi phí xóa mục này. Thường gồm báo cáo đề xuất chủ trương đầu tư, phụ lục hiệu quả đầu tư, trích danh mục kế hoạch đầu tư năm.>

<Đơn vị trình> kính trình <người duyệt> xem xét, phê duyệt./.

| ***Nơi nhận:***<br>- Như trên;<br>- <Phòng phối hợp> (để thực hiện);<br>- Lưu: VT, <đơn vị>. | **<CHỨC DANH NGƯỜI KÝ ĐƠN VỊ TRÌNH>** |
|---|---|

<Khi có đơn vị đồng trình hoặc thẩm định, thêm hàng ký dưới đây; không có thì xóa.>

| **<ĐƠN VỊ TRÌNH>** | **<ĐƠN VỊ ĐỒNG TRÌNH 1>** | **<ĐƠN VỊ ĐỒNG TRÌNH 2>** |
|---|---|---|

## Phụ lục 1. Sở cứ tính toán và giá trị mang lại

<Theo từng nhóm công việc: nội dung, giá trị mang lại, sở cứ khối lượng, khối lượng, đơn giá, thành tiền.>

## Phụ lục 2. Chỉ tiêu chất lượng, công nghệ và an toàn thông tin

<...>

## Phụ lục 3. Mốc nghiệm thu và KPI

<Mốc, tiêu chí nghiệm thu, bên xác nhận, tỷ lệ thanh toán.>

## Phụ lục 4. Nguồn số liệu

<Mỗi số liệu dẫn ở Sự cần thiết và Hiệu quả: số, nguồn, ngày.>

## Bảng thuật ngữ

| Thuật ngữ | Nghĩa trong tờ trình này |
|---|---|
| <term> | <một câu> |

## Căn cứ

Bảng dưới liệt kê căn cứ đã đăng ký trong kho `06 Ontology/foundations.md` mà tờ trình này đứng trên; cột Khóa là khóa trong kho, cột Tên chép tên tiếng Việt từ kho, cột Áp vào đâu chỉ đúng chỗ phép thử của căn cứ được chạy trong file này.

| Khóa | Tên | Áp vào đâu trong file này |
|---|---|---|
| `take-vs-fact` | Gắn nhãn nguồn gốc mệnh đề | <mục Sự cần thiết và Hiệu quả: mỗi số có nguồn ở Phụ lục 4> |
| `build-buy-oss-ladder` | Thang năm câu hỏi quyết nguồn cung Build, Buy hay OSS cho cấu phần nền tảng | <mục I.2, khi khoản chi là cấu phần phần mềm; xóa dòng nếu không dùng> |
| `build-buy-borrow` | Ba đường lấp khoảng trống năng lực của người: tự đào tạo, tuyển ngoài, thuê mượn (nháp) | <mục I.2, khi khoản chi là thuê ngoài nhân công; xóa dòng nếu không dùng> |
| `decree-30-2020-document-format` | Thể thức văn bản hành chính theo Nghị định 30/2020/NĐ-CP (nháp) | <khối đầu, trích yếu, câu kết, nơi nhận của tờ trình> |
