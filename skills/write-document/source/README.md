# Nguồn và lý lẽ biên dịch write-document theo AIP

Thư mục này giữ lược đồ mà thân YAML của `SKILL.md` khớp, cùng lý lẽ dựng skill, theo quy ước AIP (Agent Instruction Protocol, bản v0.3a3).

| File | Vai |
|---|---|
| `procedure.schema.json` | Lược đồ AIP loại procedure, chép nguyên từ kho AIP; `metadata.aip.schemaId` trong SKILL.md trỏ đúng `$id` của file này. |
| `README.md` | File này: ý định, cách chia nút, những gì chưa dựng. |

## Ý định

Giám đốc cần một pipeline chung cho mọi loại báo cáo và tờ trình gửi cấp trên, vì thứ tự làm việc giống nhau giữa các loại: chốt mục tiêu, thu thập đầu vào, dựng theo khuôn, chấm theo tiêu chuẩn, xuất bản gửi đi, rút bài học. Thiết kế đầy đủ nằm ở ticket trong vault, `03 Projects/Harness vận hành vault/(C) Ticket — Pipeline chung viết báo cáo và tờ trình trên ba đồ thị.md`. Repo này công khai nên không chứa câu văn, số liệu hay tên người thật; nửa học được của gói khuôn (file mẫu giọng, file bài học của loại, bảng nguồn) nằm trong vault.

Ba cơ chế mượn từ tài liệu "Standard Pipeline Plugin Deep Dive" của dự án mã nguồn mở Ever Works (`github.com/ever-co/ever-works`): mỗi bước khai rõ thứ nó cần và thứ nó làm ra, dữ liệu tách khỏi bản trình bày, và chạy lại theo kỳ trên bản đang có.

## Nút script và nút phán đoán, phép thử đã áp

Phép thử: logic của bước có phải là luật cố định trên dữ liệu có cấu trúc (bảng tra, phép tính, ngưỡng) không. Có thì là nút script. Phải hiểu nội dung hay chọn ca nào áp dụng thì là nút phán đoán. Bước chờ Giám đốc trả lời là điểm dừng.

| Chặng | Nút script | Nút phán đoán | Điểm dừng |
|---|---|---|---|
| 1. Chốt mục tiêu | `start-run`, `load-type-package`, `query-past-documents` | `research-storytelling`, `research-topic`, `propose-storylines` | `state-purpose`, `lock-goal` |
| 2. Thu thập đầu vào | `find-evidence-in-graph`, `pull-live-data`, `list-missing-by-owner`, `compute-derived` | `plan-evidence`, `read-vault-sources`, `check-counter-evidence` | |
| 3. Dựng theo khuôn | | `map-storyline-to-template`, `draft-document` | |
| 4. Chấm theo tiêu chuẩn | `check-numbers`, `check-form` | `check-purpose`, `challenge-as-approver`, `check-voice` | |
| 5. Xuất bản gửi đi | `freeze-agent-draft`, `export-format` | | `director-review`, `receive-sent-version` |
| Đóng lần chạy | `end-run` | | |

Hai nút mang trường `script` nhưng có phần phán đoán đi kèm: `pull-live-data` gọi script kéo số của project sở hữu văn bản (script đó nằm ngoài skill nên nút không khai `script`), và `check-counter-evidence` để model tìm bằng chứng trái rồi mới chạy `evidence.py validate`.

## Cạnh lùi

Lược đồ AIP v0.3a3 không có cú pháp cho cạnh quay lui, nên năm cạnh lùi ghi trong mô tả của nút phát và nút đích:

| Nút phát | Điều kiện | Nút đích |
|---|---|---|
| `check-counter-evidence` | `evidence.py validate` thoát mã 4: có bằng chứng trái với luận điểm. | `lock-goal` |
| `check-numbers` | Bài có số lệch với file dữ liệu, hoặc có số mà file dữ liệu không có. | `compute-derived` |
| `check-form` | Bài thiếu khối bắt buộc, hoặc một luận điểm không được mục nào nêu. | `draft-document` |
| `check-purpose` | Agent đọc lại không nói lại được câu chốt sau một vòng sửa. | `lock-goal` |
| `check-voice` | Câu lệch giọng ở mức nặng, và loại đã có từ ba văn bản mẫu. | `draft-document` |

Mỗi lần chạy đi cạnh lùi tối đa hai vòng, tính gộp cả năm cạnh.

## Gói khuôn mượn file của skill khác

Mỗi việc viết chỉ có một cách làm: mọi loại văn bản gửi người đọc chạy qua `write-document`, phần riêng của loại nằm trong gói khuôn. Loại `investment-procurement` giữ file reference, template, bảng khối bắt buộc và ba script tính, soát, xuất ngay trong thư mục skill; lý lẽ dựng gói ở `source/investment-procurement.md`. Lời nói theo slide (lớp thể thức talk) có khuôn `references/talk-script-form.md` và chế độ speech-for-existing-deck cho bài đã có deck. Bài có slide chạy chuỗi talk-with-slides của run-workflow.

## Chưa dựng ở bản này

- Chặng 6 (ghi kết quả sau khi gửi, so từng câu, đề xuất và ghi bài học): thuộc đợt 2 của ticket.
- Câu hỏi thật vào Neo4j: `scripts/query_graph.py` trả danh sách rỗng cho tới khi có script nạp hồ sơ ở đợt 2.
- File mẫu giọng: nút `check-voice` chỉ chấm theo luật cấm sẵn có cho tới khi một loại có ba văn bản mẫu.
- Gói khuôn của loại `ops-report` còn thiếu bốn phần, liệt kê ở trường `missing_parts` của bảng đăng ký.
