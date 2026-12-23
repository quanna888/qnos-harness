# Nguồn và lý lẽ biên dịch write-document theo AIP

Thư mục này giữ lược đồ mà thân YAML của `SKILL.md` khớp, cùng lý lẽ dựng skill, theo quy ước AIP (Agent Instruction Protocol, bản v0.3a3).

| File | Vai |
|---|---|
| `procedure.schema.json` | Lược đồ AIP loại procedure, chép nguyên từ kho AIP; `metadata.aip.schemaId` trong SKILL.md trỏ đúng `$id` của file này. |
| `README.md` | File này: ý định, cách chia nút, những gì chưa dựng. |

## Ý định

Giám đốc cần một pipeline chung cho mọi loại báo cáo và tờ trình gửi cấp trên, vì thứ tự làm việc giống nhau giữa các loại: chốt mục tiêu, thu thập đầu vào, dựng theo khuôn, chấm theo tiêu chuẩn, xuất bản gửi đi, rút bài học. Repo này công khai nên không chứa câu văn, số liệu hay tên người thật; nửa học được của gói khuôn (file mẫu giọng, file bài học của loại, bảng nguồn) nằm trong thư mục `learned/<loại>/` của skill, thư mục này bị `.gitignore` chặn.

Phép đo quyết định giữ hay bỏ pipeline: sau năm văn bản cùng loại, tỷ lệ câu Giám đốc phải sửa phải thấp hơn văn bản đầu tiên. Tỷ lệ này bằng số câu khác nhau giữa bản agent viết và bản gửi đi, chia cho tổng số câu của bản agent viết, và do script tính.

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

Mỗi việc viết chỉ có một cách làm: mọi loại văn bản gửi người đọc chạy qua `write-document`, phần riêng của loại nằm trong gói khuôn. Loại `investment-procurement` giữ file reference, template, bảng khối bắt buộc và ba script tính, soát, xuất ngay trong thư mục skill; lý lẽ dựng gói ở `source/investment-procurement.md`. Hai loại góp ý dự thảo văn bản của cấp trên dùng chung một lớp nội dung và ba chương trình lập bảng bố cục, kiểm bảng đề nghị sửa, sinh hai văn bản; lý lẽ dựng gói ở `source/draft-comment.md`. Lời nói theo slide (lớp thể thức talk) có khuôn `references/talk-script-form.md` và chế độ speech-for-existing-deck cho bài đã có deck. Bài có slide chạy chuỗi talk-with-slides của run-workflow.

## Sáu chặng và thứ mỗi chặng trao cho chặng sau

Mỗi chặng ghi kết quả ra file trong thư mục hồ sơ và chặng sau chỉ đọc file, nên chặng nào hỏng thì chạy lại từ đúng chặng đó. Khuôn từng file của thư mục hồ sơ ở `references/stage-contracts.md`.

| Chặng | Nhận vào | Làm ra | Điều kiện qua chặng |
|---|---|---|---|
| 1. Chốt mục tiêu | Một đến hai câu của Giám đốc về người đọc và việc người đọc cần làm | Bảng mục tiêu: người đọc và việc họ cần làm, câu chốt, mạch kể, bằng chứng mỗi luận điểm cần | Giám đốc chọn một trong tối đa ba phương án mạch kể |
| 2. Thu thập đầu vào | Bảng mục tiêu | File dữ liệu, mỗi dòng là một bằng chứng gắn với đúng một luận điểm | Luận điểm nào cũng có bằng chứng, hoặc được đánh dấu đang chờ ai |
| 3. Dựng theo khuôn | Bảng mục tiêu, file dữ liệu, gói khuôn của loại văn bản | Bản nội dung nháp | Mọi khối bắt buộc của khuôn có nội dung, mọi luận điểm có chỗ đứng |
| 4. Chấm theo tiêu chuẩn | Bản nội dung nháp, file dữ liệu, bảng mục tiêu | Bảng kết quả chấm năm lớp | Hai lớp script chấm về 0 lỗi, ba lớp đọc hiểu không còn lỗi nặng |
| 5. Xuất bản gửi đi | Bản nội dung đã chấm | Bản agent viết được khóa, bản Giám đốc duyệt, file ở định dạng gửi đi | Giám đốc duyệt bản nội dung |
| 6. Rút bài học (chưa dựng) | Thư mục hồ sơ, một dòng kết quả sau khi gửi | Các dòng bổ sung vào gói khuôn, tỷ lệ câu Giám đốc sửa | Bản Giám đốc thật sự gửi đã về thư mục hồ sơ |

Ba luật nối các chặng:

1. **Mục tiêu điều khiển việc thu thập.** Chặng 2 chỉ thu thập thứ bảng mục tiêu đòi. Bằng chứng không gắn được vào luận điểm nào thì không vào file dữ liệu.
2. **Bằng chứng trái với câu chốt thì quay về chặng 1.** Agent phải tìm cả số đi ngược luận điểm. Số không đỡ được câu chốt thì pipeline dừng và báo Giám đốc sửa mạch kể.
3. **Văn bản lặp lại theo kỳ dùng lại bảng mục tiêu của kỳ trước.** Pipeline bỏ qua phần nghiên cứu và phần chọn mạch kể, chỉ hỏi lại khi Giám đốc muốn đổi.

## Gói khuôn của một loại văn bản và nơi đặt từng phần

Gói khuôn là bộ file riêng của một loại văn bản, tách thành hai nửa. Nửa cố định là mã, khuôn và mẫu đã làm sạch, nằm trong kho và lên GitHub. Nửa học được chứa câu văn và số liệu thật, nằm trong `learned/<loại>/`: thư mục này ở trong kho để đi theo `make release` vào vault, nhưng bị `.gitignore` chặn nên không lên GitHub và không có lịch sử git.

| Thành phần | Chặng dùng | Nơi đặt | Ai cập nhật |
|---|---|---|---|
| Dòng đăng ký loại văn bản trong `references/report-types.json` | Chặng 1 | Kho | Người dựng loại mới |
| Bộ xương các mục và danh sách khối bắt buộc | Chặng 3 và chặng 4 | Kho | Người dựng loại mới |
| Script tính số và script soát riêng của loại | Chặng 2 và chặng 4 | Kho | Người dựng loại mới |
| Thể thức và công thức câu | Chặng 3 | Kho | Người dựng loại mới |
| Danh mục văn bản thật đã dùng để rút khuôn, kèm lỗi thật tìm thấy trong đó | Lúc dựng gói | `learned/<loại>/` | Người dựng loại mới |
| Bảng nguồn: bằng chứng nào do đơn vị nào giữ | Chặng 2 | `learned/<loại>/` | Chặng 6 |
| File mẫu giọng: các cặp câu agent viết và câu Giám đốc sửa thành, kèm luật giữ lâu rút ra | Chặng 3 và chặng 4 | `learned/<loại>/` | Chặng 6 |
| File bài học của loại: lỗi từng gặp và câu người duyệt từng hỏi lại | Chặng 4 | `learned/<loại>/` | Chặng 6 |

Loại chưa có gói thì nút `load-type-package` dừng và báo. Khuôn của một loại được đúc khi Giám đốc làm một văn bản thật thuộc loại đó, không dựng trước. Hai loại có cùng năm câu trả lời của khung năm câu hỏi thì dùng chung một gói.

## Bốn lựa chọn thiết kế và cái giá

| Lựa chọn | Giá trị | Cái giá |
|---|---|---|
| Tên skill | `write-document`, đặt theo sản phẩm "văn bản gửi người đọc" theo điều 8 của `CLAUDE.md` ở gốc kho | Chữ `document` dành riêng cho sản phẩm này; skill soát file `(C)` mang tên `review-c-file` |
| Nơi đặt nửa học được của gói khuôn | `learned/<loại>/` trong skill, bị `.gitignore` chặn | Máy khác clone kho về không có nửa này; lịch sử chỉ có ở bản chép sang vault |
| Cách bản gửi đi về lại pipeline | Giám đốc thả file cuối vào thư mục hồ sơ, tên có chữ `ban-gui` | Thêm một thao tác tay sau mỗi văn bản; quên thả thì văn bản đó không đóng góp cho việc học |
| Căn cứ của cơ chế học giọng văn | Khóa `learning-from-user-edits` trong kho căn cứ của vault | Nguồn chính thử trên người dùng giả lập; ca thật đầu tiên mới cho biết cơ chế có chạy không |

## Phần đã thiết kế, chưa dựng

Ba phần dưới đã có thiết kế nhưng mã chưa có. Kiến trúc ba đồ thị mà chúng dựa vào (chỉ script được ghi Neo4j, agent chỉ đọc) là kiến trúc chung của harness, không lặp lại ở đây.

**Chặng 6, rút bài học.** Sau khi Giám đốc thả bản gửi đi vào thư mục hồ sơ, script so bản agent viết với bản gửi đi theo từng câu và tính tỷ lệ câu Giám đốc sửa. Agent xếp mỗi chỗ sửa vào loại giữ lâu hoặc loại chỉ của văn bản này, đề xuất bài học, Giám đốc duyệt, rồi bài học ghi vào đúng một file của `learned/<loại>/`.

**Hồ sơ văn bản chiếu vào Neo4j.** Một script nạp đọc các thư mục hồ sơ và `learned/<loại>/`, dựng bảy nhãn mang tiền tố `Memory`. Script chỉ xóa node mang bảy nhãn này có mã lượt nạp cũ. Bảy nhãn này không phải object type của ontology.

| Nhãn | Nguồn | Cạnh đi ra |
|---|---|---|
| `MemoryDocType` | Dòng đăng ký loại văn bản | Không phát cạnh |
| `MemoryDocument` | `document.json` | `OF_TYPE` tới MemoryDocType; `PRODUCED_BY` tới MemoryRun; `PREVIOUS` tới MemoryDocument của kỳ trước; `HAS_CLAIM` tới MemoryClaim |
| `MemoryClaim` | `goal.md`, mỗi luận điểm một node có thứ tự | `SUPPORTED_BY` và `CONTRADICTED_BY` tới MemoryEvidence |
| `MemoryEvidence` | `evidence.json`, mỗi dòng một node | `TOUCHED` tới node của bản chiếu dữ liệu nghiệp vụ |
| `MemoryFinding` | `findings.json`, mỗi lỗi một node có lớp chấm và mã lỗi | `FOUND_IN` tới MemoryDocument |
| `MemoryVoicePair` | File mẫu giọng, mỗi cặp câu một node | `FROM_DOCUMENT` tới MemoryDocument; `OF_TYPE` tới MemoryDocType |
| `MemoryDocLesson` | File bài học của loại và bảng nguồn | `APPLIES_TO` tới MemoryDocType; `DERIVED_FROM` tới MemoryDocument |

Nhãn `MemoryRun` là nhãn đang có của đồ thị thực thi, nên từ một văn bản đi được tới từng nút mà lần chạy đã qua. Cạnh `TOUCHED` dựng bằng quy tắc máy: dòng bằng chứng mang sẵn khóa của node bản chiếu, script ghép theo khóa đó.

**Câu hỏi thật vào đồ thị.** Pipeline phải chạy được khi Neo4j tắt, nên mỗi câu hỏi có đường lui. Hiện `scripts/query_graph.py` trả danh sách rỗng ở mọi câu.

| Chặng và nút | Câu hỏi | Khi Neo4j tắt |
|---|---|---|
| Chặng 1, `query-past-documents` | Các văn bản cùng loại gửi cùng người đọc đã dùng mạch kể nào, kết quả ra sao, người duyệt hỏi lại gì | Trả danh sách rỗng, mạch kể đề xuất chỉ từ nghiên cứu |
| Chặng 2, `find-evidence-in-graph` | Việc nào, vướng mắc nào thuộc hệ thống và đơn vị mà luận điểm nhắc tới | Trả danh sách rỗng, agent đọc thẳng nguồn |
| Chặng 2, `find-evidence-in-graph` | Kỳ trước văn bản này đã dùng bằng chứng nào cho cùng luận điểm | Script đọc `evidence.json` của thư mục hồ sơ kỳ trước |
| Chặng 4, `challenge-as-approver` | Người duyệt từng hỏi lại điều gì với loại văn bản này | Agent đọc file bài học của loại |
| Chặng 6 | Lỗi nào lặp lại ở từ hai văn bản trở lên, tỷ lệ câu Giám đốc sửa đang lên hay xuống | Script đọc các file `findings.json` và `document.json` |

Bản chiếu trong Neo4j là ảnh chụp của kỳ nạp gần nhất, nên đồ thị chỉ dùng để tìm và nối bằng chứng. Con số đưa vào văn bản vẫn do nút `pull-live-data` kéo từ nguồn sống trong lượt.

**Lớp chấm giọng văn theo mẫu.** Nút `check-voice` chạy theo số văn bản đã thu của loại:

| Số văn bản đã thu của một loại | Nút `check-voice` làm gì |
|---|---|
| Chưa có văn bản nào | Chỉ chấm theo luật cấm sẵn có của giao thức trả lời |
| Một đến hai văn bản | So thêm với các cặp câu đã thu, ghi rõ mẫu còn ít |
| Từ ba văn bản trở lên | Chấm theo file mẫu giọng, lỗi nặng thì quay về `draft-document` |

Gói khuôn của loại `ops-report` còn thiếu bốn phần, liệt kê ở trường `missing_parts` của bảng đăng ký.

## Căn cứ

Khóa tra trong kho căn cứ của vault (`06 Ontology/foundations.md`); trạng thái của khóa xem ở kho.

| Khóa | Áp vào đâu |
|---|---|
| `aip-skill-graph` | Chia bước thành nút script, nút phán đoán, điểm dừng và khai năm cạnh lùi |
| `phase-gate-process` | Cột "Điều kiện qua chặng" là cổng giữa các chặng |
| `conclusion-first` | Chặng 1 chốt câu chốt và mạch kể trước khi thu thập; `check-purpose` thử người đọc có rút ra đúng câu chốt không |
| `poka-yoke` | Hai nút script chấm số và hình thức chạy trước ba nút đọc hiểu |
| `cold-read-review` | Ba nút đọc hiểu của chặng 4 chạy bằng agent riêng không mang ngữ cảnh của phiên viết |
| `single-source-of-truth` | Mỗi thành phần của gói khuôn ở đúng một nơi |
| `model-as-source` | File dữ liệu và bản nội dung là nguồn; định dạng gửi đi và đồ thị dựng lại từ đó |
| `cqrs-read-model` | Neo4j là bản chiếu chỉ đọc, xóa đi nạp lại ra cùng kết quả |
| `learning-from-user-edits` | Chặng 6 và lớp chấm giọng văn |
| `measure-anything` | Tỷ lệ câu Giám đốc sửa là phép đo giữ hay bỏ pipeline |
