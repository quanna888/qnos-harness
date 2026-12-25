# Khuôn tờ trình đầu tư mua sắm

Tờ trình đầu tư mua sắm xin người có thẩm quyền phê duyệt chủ trương và kinh phí để đơn vị có được một tài sản hoặc một dịch vụ công nghệ. Khuôn dưới đây chưng từ bộ tờ trình thật cùng loại: một bộ hồ sơ dự án đầu tư phần mềm trình Tập đoàn (tờ trình đề xuất chủ trương, tờ trình điều chỉnh, tờ trình thẩm định, tờ trình thẩm định nguồn vốn, kèm báo cáo kết quả thẩm định và quyết định phê duyệt), một tờ trình thuê ngoài dịch vụ sản xuất phần mềm cả năm đã được ký, và hai tờ trình kinh phí triển khai giải pháp cùng đối tác. Danh mục mẫu và bằng chứng của từng bẫy nằm trong ticket thiết kế của skill ở vault, không nằm ở đây vì repo này công khai.

## 1. Loại này gồm những việc gì

Tờ trình thuộc loại này khi nội dung chính là xin chi tiền cho một trong các việc sau: xây mới hoặc nâng cấp phần mềm, mua bản quyền hoặc thuê bao phần mềm, mua hạ tầng, thuê ngoài nhân công sản xuất phần mềm, thuê đối tác triển khai một giải pháp hoặc chạy thử nghiệm (POC, proof of concept: bản chạy thử để kiểm chứng trước khi đầu tư lớn).

Tờ trình KHÔNG thuộc loại này khi việc xin duyệt là một cách làm hoặc một chương trình không chi tiền mới đáng kể, ví dụ thí điểm một phương thức phát triển phần mềm, tổ chức một cuộc thi, chuyển dịch lao động. Các loại đó cần khuôn riêng; skill chưa có thì dừng và báo.

## 2. Hai nhánh nguồn vốn

Nguồn vốn quyết định khối kinh phí và chuỗi thủ tục sau tờ trình. Agent đề xuất nhánh, Giám đốc chốt ở điểm dừng thứ nhất; không chắc thì hỏi Phòng Tài chính Kế toán hoặc Phòng Đầu tư, ô để `⟨chờ chốt⟩`.

| Tiêu chí | Nhánh chi phí sản xuất kinh doanh (`operating`) | Nhánh vốn đầu tư (`capital`) |
|---|---|---|
| Khi nào | Mua dịch vụ, thuê ngoài nhân công, thuê đối tác làm POC, thuê bao bản quyền; không hình thành tài sản cố định | Hình thành tài sản (một hệ thống phần mềm hoàn chỉnh, hạ tầng); dự án phải nằm trong danh mục kế hoạch đầu tư năm đã duyệt |
| Khối kinh phí bắt buộc | Bảng hạng mục; tổng và bằng chữ; nguồn kinh phí ghi rõ hạng mục chi phí; ngân sách năm của đơn vị gồm kế hoạch, đã dùng (đã nghiệm thu cộng còn lại của hợp đồng hiện có), đề xuất lần này, còn lại; thời gian thực hiện; thanh toán theo nghiệm thu | Khối thông tin chung dự án (mục 4); tổng mức đầu tư năm khoản; phân bổ vốn theo kỳ; hiệu quả đầu tư có NPV, IRR, thời gian hoàn vốn khi dự án có doanh thu |
| Chuỗi thủ tục sau tờ trình | Phòng Đầu tư - Hành chính lựa chọn đối tác và ký hợp đồng theo quy chế mua sắm | Thẩm định chủ trương, phê duyệt chủ trương, lập báo cáo nghiên cứu khả thi hoặc dự án, kế hoạch lựa chọn nhà thầu, hợp đồng, nghiệm thu, quyết toán |
| Hồ sơ đi kèm | Phụ lục sở cứ tính toán, chỉ tiêu chất lượng và an toàn thông tin, mốc nghiệm thu | Báo cáo đề xuất chủ trương đầu tư, phụ lục hiệu quả đầu tư, tờ trình thẩm định nguồn vốn |

## 3. Thể thức

Thể thức theo Nghị định 30/2020/NĐ-CP về công tác văn thư, Phụ lục I, và theo cách các mẫu trình Tổng Giám đốc đang làm:

- Khối đầu hai cột: trái là tên cơ quan chủ quản, tên đơn vị trình, dòng `Số: /TTr-<đơn vị cấp trên>-<đơn vị trình>` để trống số; phải là quốc hiệu, tiêu ngữ, `Hà Nội, ngày tháng năm <năm>`.
- Trình Tổng Giám đốc Tổng công ty thì khối trái có thêm ô `PHÊ DUYỆT / Ngày tháng năm / TỔNG GIÁM ĐỐC` cho người duyệt ký.
- Dòng `TỜ TRÌNH`, rồi dòng trích yếu mở bằng `Về việc` và một động từ phê duyệt: `Về việc phê duyệt chủ trương và kinh phí ...`, `Về việc đầu tư kinh phí triển khai ...`.
- `Kính gửi: <chức danh người duyệt>.`
- Cuối văn bản: câu kết, khối `Nơi nhận` (Như trên; đơn vị phối hợp để thực hiện; Lưu), khối ký của đơn vị trình và các đơn vị đồng trình hoặc thẩm định.

## 4. Khối nội dung bắt buộc, theo thứ tự

`scripts/check_memo.py` kiểm các khối này theo danh mục ở `references/memo-types.json`. Tên mục được phép khác các mẫu dưới đây, miễn giữ vai và thứ tự.

1. **Căn cứ.** Hai đến năm dòng, mỗi dòng mở bằng `Căn cứ`, dòng cuối kết bằng dấu phẩy. Thứ tự: văn bản pháp luật hoặc quy chế (nhánh vốn đầu tư bắt buộc có) · kế hoạch sản xuất kinh doanh hoặc kế hoạch đầu tư năm đã được duyệt · chủ trương hoặc kết luận của cấp trên, có số hiệu và ngày · báo giá hoặc đề xuất của đối tác, có phiên bản và ngày · chức năng, nhiệm vụ của đơn vị trình.
2. **Câu dẫn.** `<Đơn vị trình> kính trình <người duyệt> xem xét, phê duyệt <nội dung trích yếu>, cụ thể như sau:`
3. **Tóm tắt** (nên có). Hai đến ba câu: bỏ ra bao nhiêu tiền, trong bao lâu, mua lại được gì, tiền đi theo điều kiện gì.
4. **Sự cần thiết.** Thực trạng có số đo → việc gì xảy ra nếu không chi → vì sao chọn cách này → vì sao làm bây giờ. Gắn với kế hoạch năm hoặc Chess Move đã chốt. Khi khoản chi là một cấu phần phần mềm, lý do chọn tự xây, mua hay mã nguồn mở chạy theo thang năm câu hỏi của căn cứ `build-buy-oss-ladder`. Khi khoản chi là thuê ngoài nhân công, lý do chọn tự đào tạo, tuyển hay thuê mượn người chạy theo căn cứ `build-buy-borrow`. Sự cần thiết phải nói vì sao hệ thống hoặc năng lực cần có, không liệt kê hợp đồng.
5. **Mục tiêu và phạm vi.** Mỗi mục tiêu có chỉ số, ngưỡng, cách đo. Phạm vi nói việc sẽ làm. Câu `Phạm vi phê duyệt:` nói rõ tờ trình KHÔNG xin cái gì, ví dụ triển khai chính thức hay mở rộng sẽ trình riêng.
6. **Nội dung và kinh phí.**
   - Bảng hạng mục dán từ `markdown` của `compute_budget.py`: số thứ tự, nội dung, đơn vị tính, khối lượng, đơn giá, thành tiền.
   - Sở cứ của khối lượng và đơn giá cho từng hạng mục: ước lượng nỗ lực, báo giá, đơn giá đã được duyệt, định mức.
   - Tổng kinh phí kèm trạng thái thuế lấy từ `vat_note` (khai bằng `vat_status` trong `budget.json`), kèm dòng `(Bằng chữ: ...)` chép từ `grand_total_words`.
   - Ngoại tệ: ghi tỷ giá tham khảo và câu chốt tỷ giá tại thời điểm thanh toán. Đối tác nước ngoài còn chịu thuế nhà thầu nước ngoài; script không tính khoản này, tờ trình ghi ⟨chờ chốt⟩ để Phòng Tài chính Kế toán xác nhận báo giá đã gồm hay chưa.
   - Nguồn vốn hoặc nguồn kinh phí, cùng khối riêng của nhánh ở mục 2.
   - Phương thức thanh toán theo mốc nghiệm thu.
   - Nhánh vốn đầu tư thêm mục `DANH MỤC HỒ SƠ KÈM THEO` trước câu kết, và khối thông tin chung dự án: tên dự án, nhóm dự án, người quyết định chủ trương đầu tư, người quyết định đầu tư, chủ đầu tư và đại diện chủ đầu tư, địa điểm, tổng mức đầu tư (số và chữ) chia năm khoản, nguồn vốn, ngành và lĩnh vực, thời gian thực hiện, hình thức đầu tư, đối tượng thụ hưởng, hình thức quản lý dự án, đơn vị lập dự án, phân công các cơ quan trong chuỗi thủ tục.
7. **Hiệu quả.** Định lượng, có số đo gốc. Nhánh vốn đầu tư có doanh thu: NPV, IRR, thời gian hoàn vốn từ `compute_budget.py`, ghi tỷ suất chiết khấu. Nhánh chi phí: giờ công tiết kiệm, chi phí tránh được, hoặc quyết định mà khoản chi này mua được căn cứ. Liệt kê những thứ còn giá trị kể cả khi mục tiêu không đạt.
8. **Tổ chức thực hiện.** Phân công theo vai, mỗi vai một gạch đầu dòng:
   - Đơn vị trình chủ trì, làm đầu mối với đối tác, nghiệm thu kỹ thuật.
   - Đơn vị chủ nghiệp vụ xác nhận kết quả nghiệp vụ.
   - Phòng Đầu tư - Hành chính lựa chọn đối tác và ký hợp đồng theo quy chế.
   - Phòng Tài chính Kế toán cấp kinh phí và thanh toán theo nghiệm thu.
   - Phòng Công nghệ thông tin lo kết nối và an toàn thông tin.

   Sau phân công là lộ trình theo mốc và chế độ báo cáo.
9. **Đề xuất, kiến nghị.** Ghi `Không` nếu không có.
10. **Câu kết.** `<Đơn vị trình> kính trình <người duyệt> xem xét, phê duyệt./.`
11. **Nơi nhận và khối ký.**
12. **Phụ lục.** Bốn phụ lục:
    - Phụ lục 1: sở cứ tính toán và giá trị mang lại theo từng nhóm công việc.
    - Phụ lục 2: chỉ tiêu chất lượng, công nghệ, an toàn thông tin.
    - Phụ lục 3: mốc nghiệm thu và KPI.
    - Phụ lục 4: nguồn của mọi số liệu dẫn trong phần Sự cần thiết và Hiệu quả.

## 5. Người duyệt soi gì

Chưng từ một báo cáo kết quả thẩm định chủ trương đầu tư thật. Trước khi trình, agent tự chấm tờ trình theo đúng sáu trục này và ghi chỗ yếu vào danh sách cho Giám đốc:

| Trục thẩm định | Câu hỏi agent tự trả lời |
|---|---|
| Sự cần thiết | Bỏ khoản chi này thì việc gì hỏng, đo bằng số nào? |
| Tuân thủ pháp luật và quy chế | Mọi văn bản ở dòng Căn cứ còn hiệu lực chưa, hồ sơ kèm có đủ theo quy chế không? |
| Phù hợp chiến lược và kế hoạch | Khoản chi có trong kế hoạch năm đã duyệt không; tên dự án có khớp tên trong danh mục kế hoạch không? |
| Phân loại và thẩm quyền | Nhánh vốn đầu tư: dự án thuộc nhóm nào, ai quyết chủ trương, ai quyết đầu tư? Nhánh chi phí: người ký có đúng thẩm quyền với mức tiền này không? |
| Nội dung cơ bản | Mục tiêu, quy mô, phương án kỹ thuật, cách xác định tổng mức hoặc tổng kinh phí, nguồn vốn, tiến độ có khớp nhau không? |
| Hiệu quả | Hiệu quả có số đo gốc và cách đo lại sau nghiệm thu không? |

Ba phép soát thêm, rút từ ba lần thử chức năng của skill:

- **Khoản xin có lệch kết quả then chốt của Chess Move không?** Ví dụ Move đặt thuê ngoài theo cách cũ về 0 mà tờ trình xin thêm thuê ngoài; lệch thì nói thẳng trong Sự cần thiết vì sao khoản này không thuộc "cách cũ", hoặc đưa vào danh sách cho Giám đốc.
- **Có tờ trình khác đang chạy cùng phạm vi không?** Tìm tờ trình nháp trong vault (tên file chứa "Tờ trình"), Action Items và Signal Brief gần nhất; trùng thì đề xuất gộp hoặc khoanh phạm vi để không đếm tiền hai lần.
- **Người duyệt ở cấp nào?** Trình cấp Tập đoàn thì đơn vị trình thường là Tổng Công ty, không phải Trung tâm; chưa rõ thì để ⟨chờ chốt⟩ ở khối đầu, câu dẫn và câu kết.

## 6. Bẫy đã gặp trong mẫu thật

Mỗi bẫy dưới đây đã xảy ra ít nhất một lần trong bộ mẫu. `check_memo.py` bắt được những bẫy có ghi "máy bắt".

- **Số và chữ lệch nhau** (máy bắt). Một tờ trình đã ký ghi tổng bằng số theo bản tính mới nhưng dòng bằng chữ vẫn là tổng của bản tính trước. Bằng chữ phải chép từ `grand_total_words`, không tự đọc số.
- **Một khoản mang hai giá trị** (máy bắt bằng cảnh báo số lạ). Phần thông tin chung ghi một giá trị, bảng phân bổ theo kỳ ghi giá trị lệch một đến hai đồng vì làm tròn. Phân bổ lấy từ `compute_budget.py`, kỳ cuối nhận phần làm tròn để tổng khớp tuyệt đối.
- **Căn cứ viện luật đã hết hiệu lực** (máy bắt với văn bản có trong `references/legal-basis.json`). Một tờ trình viện luật đã bị thay, trong khi hội đồng thẩm định và quyết định phê duyệt của cùng dự án viện luật mới. Một mẫu khác viết sai cả năm trong số hiệu luật.
- **Khối thông tin chủ đầu tư chép từ tờ trình cũ.** Địa chỉ trụ sở, cấp bậc và chức danh người đứng đầu đã đổi giữa hai văn bản cách nhau vài tháng. Khối cố định phải kiểm lại từng dòng, không chép nguyên. Mẫu để học thể thức là bản đã ký có số, không phải bản nháp.
- **Đánh số mục trùng và ngày không có thật** (máy bắt). Hai mục cùng mang số II, hai mục con cùng số 5, mốc tổng kết ghi ngày 30/02.
- **Nhãn bảng lệch tham số.** Dòng nhãn ghi giá trị hiện tại với một tỷ suất chiết khấu, công thức dùng tỷ suất khác. Nhãn có tham số thì sinh cùng số từ script.
- **Dự án lệch kế hoạch năm.** Dự án lập chủ trương chậm, trượt khỏi kế hoạch đầu tư năm cũ, bị yêu cầu bổ sung vào danh mục năm mới; tên dự án đổi giữa các văn bản phải giải trình.
- **Thiếu bằng chữ, thiếu hiệu quả, thiếu nơi nhận** (máy bắt). Bản nháp trình kinh phí với đối tác hay bỏ ba khối này.
- **Phạm vi phê duyệt để mở.** Không có câu khoanh thì người duyệt hiểu là đang cam kết cả đợt mở rộng sau. Luôn viết câu `Phạm vi phê duyệt:`.

## 7. Giọng văn

Văn hành chính, câu ngắn, một ý một câu. Các công thức cố định giữ nguyên chữ: `kính trình`, `xem xét, phê duyệt`, `cụ thể như sau`, `./.`. Skill humanizer chỉ áp cho đoạn luận chứng (Sự cần thiết, Hiệu quả), không động vào công thức thể thức. Viết tắt chỉ dùng sau khi đã viết đủ lần đầu kèm chữ tắt trong ngoặc, ví dụ `Trung tâm Công nghệ (TTCN)`. Số tiền ngăn nghìn bằng dấu chấm. Tên hệ thống, đơn vị, sản phẩm lấy dạng canonical ở `06 Ontology/entity-names.md` của vault.

## 8. Nguồn theo khối

Bước gom nguồn đi qua từng khối của mục 4 theo bảng dưới, không gom một lượt chung. Cột Nguồn trong vault ghi đường dẫn tính từ thư mục `QN OS/`; cột Ai giữ khi vault không có ghi đơn vị phải hỏi, và mọi ô rơi vào cột này trở thành câu hỏi ở điểm dừng thứ nhất, không chờ tới lúc viết. Đường dẫn trỏ tới chỗ không còn tồn tại thì báo Giám đốc để sửa bảng này, không tự đoán chỗ mới.

| Khối | Nguồn trong vault hoặc tài liệu Giám đốc đưa | Ai giữ khi vault không có |
|---|---|---|
| 1. Khối đầu và thể thức | Bản tờ trình ĐÃ KÝ có số gần nhất gửi cùng người duyệt, do Giám đốc chỉ chỗ (bản nháp trong vault không dùng làm mẫu thể thức); tên đơn vị dạng canonical ở `06 Ontology/entity-names.md` | Văn thư của đơn vị trình giữ ký hiệu văn bản và chức danh người ký hiện hành |
| 2. Căn cứ | Kết luận cấp trên tìm trong Signal Brief ở `01 Journals/` và meeting note ở `00 Notes/05 Meeting note/`; báo giá do Giám đốc đưa; văn bản pháp luật tra trên cổng văn bản pháp luật rồi đối chiếu `references/legal-basis.json` | Phòng Tài chính Kế toán giữ số hiệu kế hoạch sản xuất kinh doanh năm; Phòng Đầu tư - Hành chính giữ quy chế mua sắm và kế hoạch đầu tư năm |
| 3. Tóm tắt | Rút từ khối 4, 6, 7 | Không cần nguồn riêng |
| 4. Sự cần thiết | Số thực trạng ở `03 Projects/Quản lý TTCN/03 Monthly Reports/` và `03 Projects/Quản lý hiệu quả sản xuất/02 Dashboard & Báo cáo/`; chiến lược ở `GOALS.md` và Chess Move đang `committed` trong `02 Chess Moves (Long-Term Planning)/`; lý do mua hay tự xây ở `07 EA Artifacts/ADR/`; hệ thống đã có ở `07 EA Artifacts/(C) D — Applications Map.md`; bài nghiên cứu liên quan ở `00 Notes/04 Research/` | Đơn vị chủ nghiệp vụ giữ số đo vận hành chưa vào báo cáo tháng |
| 5. Mục tiêu và phạm vi | Kết quả then chốt năm trong Chess Move đang `committed`; phạm vi theo báo giá | Số đo gốc chưa có thì mục tiêu ghi "đo tại mốc nghiệm thu đầu tiên" |
| 6. Kinh phí và nguồn vốn | Báo giá hoặc ước lượng nỗ lực do Giám đốc đưa; đơn giá ở `03 Projects/Quản lý hiệu quả sản xuất/03 System/(C) Rate Card — Tham số định giá.md` và object `06 Ontology/object-types/UnitRate.md`; man-month thuê ngoài đã dùng ở `03 Projects/Quản lý nguồn lực sản xuất/03 Dashboard & Báo cáo/` (lấy tháng mới nhất) | Phòng Tài chính Kế toán giữ kế hoạch năm, phần đã nghiệm thu, phần còn lại của hợp đồng hiện có; Phòng Đầu tư - Hành chính giữ danh mục kế hoạch đầu tư năm, quy chế phân cấp, định mức chi phí quản lý dự án và tư vấn |
| 7. Hiệu quả | Bộ chỉ số bốn nhóm ở `03 Projects/Quản lý hiệu quả sản xuất/`; số đo gốc từ báo cáo tháng | Đơn vị kinh doanh giữ doanh thu dự kiến cho bảng dòng tiền |
| 8. Tổ chức thực hiện | Tên phòng ở object `06 Ontology/object-types/Department.md`; mốc theo báo giá | Đơn vị trình |
| 9 đến 11. Kiến nghị, câu kết, nơi nhận và khối ký | Bản tờ trình đã ký cùng người duyệt | Văn thư |
| 12. Phụ lục | Sở cứ lấy từ ước lượng của đối tác; mốc và KPI lấy theo báo giá | Phòng Công nghệ thông tin giữ chỉ tiêu an toàn thông tin |

Ba phép soát thêm ở mục 5 cũng có nguồn cố định: kết quả then chốt ở Chess Move đang `committed`; tờ trình khác cùng phạm vi tìm bằng tên file chứa "Tờ trình" trong `00 Notes/` và `03 Projects/`, cộng `03 Projects/Quản lý TTCN/Action Items — All.md` và Signal Brief mới nhất.

## 9. Chạy loại này trong write-document

Đồ thị chung của write-document chạy loại này; bảng dưới ghi việc riêng của loại ở từng nút. Lệnh "scripts/..." chạy từ thư mục skill write-document.

| Nút của write-document | Việc riêng của tờ trình đầu tư mua sắm |
|---|---|
| state-purpose | Xếp yêu cầu vào loại trong `references/memo-types.json`; loại chưa có khuôn (thí điểm phương thức làm việc, tổ chức chương trình, nhân sự) thì dừng, không ép vào khuôn này. Đề xuất nhánh nguồn vốn theo mục 2 kèm một câu lý do; Giám đốc chốt ở lock-goal. |
| read-vault-sources | Đi qua từng khối theo bảng mục 8, khối độc lập gom song song. Mỗi khối ghi một dòng: nguồn đã dùng kèm ngày tài liệu, phần đã có, phần còn thiếu, ai giữ phần còn thiếu. Tờ trình cũ chỉ để học thể thức và phải là bản đã ký; khối cố định (địa chỉ, chức danh, căn cứ) chép sang thì kiểm lại từng dòng. |
| lock-goal | Trình kèm bảng thông số: đơn vị trình, người duyệt ở dòng Kính gửi, trích yếu, nhánh nguồn vốn, cách đáp ứng (tự xây, mua, thuê ngoài, hợp tác) kèm lý do theo thang build-buy-oss-ladder, tổng kinh phí dự kiến và nguồn của số, câu phạm vi phê duyệt, đơn vị đồng trình và đơn vị ký. Phần còn thiếu gom theo người giữ để Giám đốc xin số một lần cho mỗi phòng. |
| compute-derived | Chép `templates/investment-procurement/budget.json` vào thư mục hồ sơ và điền từ nguồn số; mỗi hạng mục có basis chỉ đúng tài liệu và phiên bản. Phần mềm không chịu thuế GTGT thì vat_rate 0; nhánh capital ghi group cho từng hạng mục và kiểm tỷ lệ giám sát, dự phòng theo định mức hiện hành trước khi điền rules. Khối chưa đủ số thì bỏ khỏi budget.json và để ⟨chờ chốt⟩. Chạy "python3 scripts/compute_budget.py <budget.json> -o <thư mục hồ sơ>/computed.json"; mã thoát 1 thì đọc errors, sửa budget.json, chạy lại. |
| draft-document | Chép `templates/investment-procurement/memo.md`; dán bảng và các dòng tổng, bằng chữ, ngân sách, phân bổ, NPV từ trường markdown của computed.json, không gõ tay số tiền. Nhánh capital thay mục ngân sách năm bằng khối thông tin chung dự án. |
| challenge-as-approver | Chấm sáu trục và ba phép soát thêm ở mục 5, soát chín bẫy ở mục 6. Văn bản ở dòng Căn cứ chưa kiểm hiệu lực thì tra cổng văn bản pháp luật hoặc để ⟨chờ chốt⟩. |
| check-numbers | Chạy "python3 scripts/check_memo.py <bản nội dung> --budget <computed.json>" tới khi 0 lỗi; cảnh báo ⟨chờ chốt⟩ được phép còn; số lạ thì đưa vào budget.json hoặc xóa khỏi bài. |
| export-format | Xuất bằng `scripts/export_memo_docx.py`. Bản DOCX là bản để văn thư hoàn thiện số, chữ ký, dấu. |

Chưa có báo giá mà cần bản gấp: viết đủ khung, ô tổng kinh phí và các hạng mục để ⟨chờ chốt⟩, không chạy compute_budget.py với số đoán. Không bỏ câu Phạm vi phê duyệt. Mục tiêu phải có chỉ số, ngưỡng và cách đo.

