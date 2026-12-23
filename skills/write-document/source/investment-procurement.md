# Lý lẽ dựng gói khuôn tờ trình đầu tư mua sắm

Gói khuôn `investment-procurement` của skill `write-document` mang khuôn, mẫu và ba script tính, soát, xuất của loại tờ trình này. Gói dựng trước dưới dạng một skill riêng; tên nút trong bảng dưới là tên nút của bản dựng đó, mục 9 của `references/investment-procurement.md` ghi nút tương ứng của `write-document`.

## Ý định

Giám đốc cần một skill viết tờ trình chia theo LOẠI tờ trình, không chia theo cấp phê duyệt; khuôn đầu tiên là tờ trình đầu tư mua sắm. Khuôn rút từ bảy văn bản thật cùng loại, trong đó có báo cáo kết quả thẩm định và quyết định phê duyệt của một dự án, nên khuôn biết người duyệt soi gì. Repo này công khai nên không chứa mẫu, số liệu hay tên người của mẫu; khuôn và bẫy được viết lại ở dạng tổng quát, còn danh mục mẫu thật nằm ở `learned/investment-procurement/nguon-mau-that.md`.

## Nút script và nút phán đoán, phép thử đã áp

Phép thử: logic của bước có phải là luật cố định trên dữ liệu có cấu trúc (bảng tra, phép tính, ngưỡng) không. Có thì là nút script. Phải hiểu nội dung hay chọn ca nào áp dụng thì là nút phán đoán.

| Nút | Loại | Lý do |
|---|---|---|
| classify-memo-type | phán đoán | Xếp một yêu cầu bằng lời vào loại tờ trình và nhánh nguồn vốn cần hiểu bản chất khoản chi; bảng loại thì đọc từ `references/memo-types.json`. |
| load-sources | phán đoán | Chọn nguồn nào liên quan và nguồn nào đã cũ. |
| lock-parameters | phán đoán, điểm dừng | Giám đốc chốt. |
| build-budget | phán đoán | Dịch báo giá và ước lượng (văn bản tự do) thành hạng mục có cấu trúc. |
| compute-budget | script `compute_budget.py` | Tổng, thuế GTGT, bằng chữ, dự phòng làm tròn lên, phân bổ theo kỳ có kỳ cuối nhận phần làm tròn, ngân sách còn lại, NPV, IRR, thời gian hoàn vốn: toàn phép tính cố định. Đây là chỗ mẫu thật hỏng nhiều nhất. |
| draft-memo | phán đoán | Viết luận chứng. |
| appraisal-review | phán đoán | Chấm sáu trục thẩm định cần đọc hiểu. |
| check-memo | script `check_memo.py` | Đủ khối và thứ tự, đánh số liền mạch, ngày có thật, chữ khớp số, số lạ, văn bản đã bị thay, ô chưa điền: toàn luật cứng trên văn bản. |
| polish-and-lint | phán đoán cộng gate có sẵn | humanizer là phán đoán; `lint_document.py` là gate của harness. |
| director-review | điểm dừng | Giám đốc duyệt. |
| export-docx | script `export_memo_docx.py` | Bỏ phần vault, gọi pandoc, dàn trang cố định. |

Không script hóa việc chọn nhánh nguồn vốn dù có bảng tiêu chí, vì đầu vào của bảng ("có hình thành tài sản không", "có trong kế hoạch đầu tư năm không") là phán đoán và thường phải hỏi Phòng Tài chính Kế toán. Không script hóa định mức chi phí quản lý dự án và tư vấn: định mức theo bảng của cơ quan ban hành, có thể đã đổi; script nhận số đã tính và chỉ áp hai tỷ lệ khai ở `rules`.

`check_memo.py` so khớp khối trên cả từng dòng lẫn đoạn đã nối, vì tờ trình cũ chuyển từ DOC thì mỗi dòng là một đoạn còn bản chuyển từ PDF thì một câu bị ngắt thành nhiều dòng. Khối mang `heading: true` chỉ tính khi đoạn ngắn như tiêu đề, để câu nhắc trong thân bài không được tính là có mục.

## Phân loại nội dung nguồn

| Nội dung nguồn | Xếp loại | Về đâu |
|---|---|---|
| Thể thức khối đầu, trích yếu, câu kết, nơi nhận của các mẫu | Mapped | `references/investment-procurement.md` mục 3, `templates/investment-procurement/memo.md` |
| Khối nội dung của tờ trình đề xuất chủ trương dự án, tờ trình thuê ngoài, hai tờ trình kinh phí với đối tác | Mapped | mục 4 của khuôn, `references/memo-types.json` |
| Hai nhánh nguồn vốn | Mapped | mục 2 của khuôn |
| Cách tính tổng mức đầu tư năm khoản, giám sát theo tỷ lệ quản lý dự án, dự phòng làm tròn lên | Mapped | `compute_budget.py`, tỷ lệ khai ở `rules` của `budget.json` |
| Bảng hiệu quả đầu tư NPV, IRR, thời gian hoàn vốn có chiết khấu | Mapped | `compute_budget.py` mục cash_flow |
| Sáu trục của báo cáo kết quả thẩm định chủ trương | Mapped | mục 5 của khuôn, nút appraisal-review |
| Các lỗi tìm thấy trong mẫu | Mapped | mục 6 của khuôn, `check_memo.py`, `references/legal-basis.json` |
| Quyết định phê duyệt chủ trương | Mapped | dùng để kiểm căn cứ pháp luật hiện hành; trường của khối thông tin chung khớp nội dung quyết định |
| Tờ trình điều chỉnh chủ trương, tờ trình thẩm định báo cáo, tờ trình thẩm định nguồn vốn | Deliberate drop | Đây là văn bản đi kèm trong chuỗi thủ tục nhánh vốn đầu tư, dùng lại khối thông tin chung; để thành khuôn riêng khi Giám đốc cần. |
| Báo cáo đề xuất chủ trương đầu tư | Deliberate drop | Văn bản dài khác loại, không phải tờ trình. |
| Số liệu, tên người, tên đối tác, mức giá của mẫu | Deliberate drop | Repo công khai; bằng chứng giữ ở `learned/investment-procurement/nguon-mau-that.md`. |

## Kiểm thử

- Bộ đề máy: `evals/deterministic/test_write_approval_memo_scripts.py`, dữ liệu tổng hợp tái hiện đúng các mẫu lỗi.
- Đối chiếu mẫu thật chạy trên máy Giám đốc, ngoài repo: script tính ra đúng từng đồng tổng mức đầu tư, NPV, IRR, thời gian hoàn vốn của một dự án đã được phê duyệt, và ngân sách còn lại của một tờ trình thuê ngoài đã ký; script soát bắt lại dòng bằng chữ lệch số, số hiệu luật sai, mục trùng số và ngày không có thật trong mẫu.
- Kiểm thử chức năng bằng agent mới trên ba ca (thuê ngoài thiếu số ngân sách, POC báo giá ngoại tệ, dự án đầu tư không có doanh thu): mỗi lỗi script tìm được đã thành ca hồi quy trong bộ đề.
