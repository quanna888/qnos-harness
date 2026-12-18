# Nguồn và lý lẽ biên dịch track-work-progress sang AIP

Skill này không biên dịch từ một bản văn xuôi có sẵn. Nó được dựng từ lịch sử một việc thật: Giám đốc nêu ý tưởng rà soát công việc bốn bước, Claude chạy thử từng bước trên dữ liệu kỳ 2026-10 của GSheet Sản xuất, Giám đốc duyệt điều chỉnh sau mỗi bước, rồi mới đóng gói. Thân YAML của `SKILL.md` theo quy ước AIP (Agent Instruction Protocol, bản v0.3a3).

| File | Vai |
|---|---|
| `procedure.schema.json` | Lược đồ AIP loại procedure, chép nguyên từ kho AIP; `metadata.aip.schemaId` trong SKILL.md trỏ đúng `$id` của file này. |
| `README.md` | File này: ý tưởng gốc, điều chỉnh đã duyệt, phép thử chia nút. |

## Ý tưởng gốc của Giám đốc

Bốn câu hỏi: dữ liệu lập kế hoạch khai báo công việc đã đúng và đủ chưa; tiến độ có đảm bảo không; vướng mắc có gì không; tổng lược ngắn gọn.

## Điều chỉnh đã duyệt qua lần chạy thử

| Bước | Điều chỉnh | Lý do thấy được khi chạy thử |
|---|---|---|
| 1 | Cổng khuôn sheet đứng đầu, là phép kiểm duy nhất được dừng quy trình | Phòng chèn cột "Giá trị mang lại" và sửa đè hai ô tiêu đề; script đọc theo vị trí ghi lệch mọi trường mà vẫn báo OK |
| 1 | Bỏ kiểm chéo Signal Brief theo tên sản phẩm | Hai cặp khớp đều là khớp nhầm |
| 1 | Đếm dòng CHƯA Done biến mất theo phòng, thay cho ngưỡng sụt 50% số dòng | Phần lớn dòng sụt là việc đã Done từ kỳ trước |
| 2 | Cờ đứng yên chỉ giữ khi nhãn chấm khác "dat" | % là tiến độ của phase hiện tại; việc tiến từ SIT sang UAT trong cùng phase Test |
| 2 | Máy chấm LLM chấm kế hoạch kỳ trước so với kết quả kỳ này theo bốn nhãn; "không so được" trả về bước 1 | Phép kiểm chữ không phân biệt được đạt với chép nguyên kế hoạch |
| 3 | Đo vướng mắc kéo dài theo dòng việc, không theo câu | Phòng viết lại câu mỗi tháng kèm ngày, khóa theo câu luôn thấy vướng mắc mới |
| 3 | Thêm phép kiểm phòng im lặng, đối chiếu Signal Brief theo nội dung | Hai phòng không khai khó khăn nào trong khi có dòng xanh giả và có mục trong Signal Brief |
| 4 | Link thẳng tới dòng GSheet thay cho mã dòng tự chế | Người đọc phải tự dò mã dạng "sheet 2, dòng 347" |
| 4 | Bản tổng lược do LLM viết, máy kiểm độ dài, nguồn từng ý, link trỏ đúng dòng trước khi ghi | Không để bước 4 thêm phát hiện không có trong ba bước |

## Nút script và nút phán đoán, phép thử đã áp

Phép thử: bước này đã có lệnh chạy ra cùng kết quả mỗi lần chưa. Có thì là nút script. Chưa, vì phải hiểu nội dung, thì là nút phán đoán.

| Nút | Loại | Lý do |
|---|---|---|
| start-run, end-run | script `../write-document/scripts/skill_run_log.py` | Ghi vết là việc máy. |
| prepare-period, check-sheet-layout, check-plan-data, check-progress, check-blockers | script | So khuôn, đếm, so ngày, ghép theo khóa: toàn luật cứng. |
| grade-plan-vs-result | phán đoán | Kết quả có đạt kế hoạch không là chuyện hiểu nghĩa câu. |
| conclude-progress, conclude-blockers | script | Luật ghép nhãn thành cờ là hàm cố định trên đầu vào đã chấm. |
| map-track-signals | phán đoán | Ghép vướng mắc hai nguồn theo nội dung; ghép theo chữ đã sinh khớp nhầm. |
| write-summary | phán đoán | Viết cho Giám đốc đọc. |
| check-summary, write-output | script | Kiểm khuôn bản tổng lược và ghi file theo luật cố định. |
