# Bản đồ quy trình làm việc — sinh máy từ khai báo skill

**File này là gì:** bản chiếu 5 ô (việc · đầu vào · công cụ · kỹ thuật · tiêu chuẩn xong) của mọi skill trong harness, sinh máy theo khuôn vùng kiến thức BABOK v3 (khóa kho `babok-knowledge-area`). **Dùng khi nào:** cần nhìn toàn cảnh làm việc gì thì nạp gì, dùng công cụ nào, đạt chuẩn khi nào. **Đứng đâu:** bản gốc khai báo sống trong repo qnos-harness (frontmatter SKILL.md + manifests/skill-foundations.json); file này chỉ là bản chiếu, sửa skill rồi chạy `python3 tools/gen_process_map.py`, không sửa tay đây.

## Skill nhà (hợp đồng trong frontmatter)

### build-deck

| Ô | Nội dung |
|---|---|
| Việc | Dựng bộ slide PPTX từ nội dung đã chốt, biên dịch theo AIP thành đồ thị mười nút. Chốt một câu cho mỗi slide, phác hình bằng sáu ý (vật cần thấy, vật đó đổi ra sao, đường nối mang nghĩa gì, thứ phải nổi nhất, câu hỏi người xem phải tự trả lời được từ hình, đáp án), khai nguồn cho mọi số trên slide, trình Giám đốc duyệt bảng phác trước khi vẽ, vẽ chính vật đó bằng các khối PowerPoint dùng chung, soát hình học bằng máy, rồi cho một agent chỉ xem ảnh trả lời câu hỏi của từng slide |
| Đầu vào (sản phẩm tiêu thụ) | nội dung đã chốt của bài trình bày: file văn bản, dàn ý, hoặc lời Giám đốc giao · người xem là ai và cần làm gì sau khi xem |
| Nguồn tra cứu & công cụ | tra cứu: scripts/deck_kit.js, trước nút draw-figure |
| Kỹ thuật (khóa kho căn cứ) | `conclusion-first` Kết luận trước (Minto Pyramid; BLUF) · `mayer-multimedia-principles` Nguyên lý học đa phương tiện: dạy từ khóa trước, chia nhỏ, đánh dấu ý chính, bỏ thứ không liên quan, đặt chữ cạnh hình (multimedia learning principles) · `cold-read-review` Soát bằng người ngoài cuộc: một phiên đọc riêng không mang ngữ cảnh của người viết (cold read review) · `model-as-source` Mô hình làm nguồn, tài liệu là bản chiếu (model as source, docs as view) · `poka-yoke` Chống sai tại nguồn (poka-yoke, mistake-proofing) · `aip-skill-graph` Skill của agent biểu diễn thành đồ thị thực thi có kiểm lược đồ: nút là bước chạy script hoặc bước phán đoán, cạnh là đầu vào đầu ra có kiểu (Agent Instruction Protocol, AIP) |
| Tiêu chuẩn xong | — |

### build-slide-from-image

| Ô | Nội dung |
|---|---|
| Việc | Dựng slide PPTX sửa được giống một hoặc nhiều ảnh mẫu (screenshot, infographic, sơ đồ kiến trúc, ảnh chụp deck Canva). Deck có script build pptxgenjs thì thêm slide vào script; deck không có script build hoặc dựng lại cả deck từ loạt ảnh thì chạy chế độ python-pptx (chữ thành text box, khung thành shape, hình minh họa cắt rời đặt đúng tọa độ gốc) |
| Đầu vào (sản phẩm tiêu thụ) | — |
| Nguồn tra cứu & công cụ | — |
| Kỹ thuật (khóa kho căn cứ) | — (skill thuần công cụ, không viện khung) |
| Tiêu chuẩn xong | — |

### explain-concept

| Ô | Nội dung |
|---|---|
| Việc | Giúp Giám đốc tìm hiểu một thứ mới (khái niệm, cơ chế, khung, sản phẩm, đoạn tài liệu) mà đáp án đã có sẵn trong nguồn, biên dịch theo AIP thành đồ thị sáu nút của hoạt động Tìm hiểu. Xác định Giám đốc hỏi gì và đã biết gì, đọc nguồn và ghi tên tệp cùng tên mục cho từng ý, định khung một câu, giải thích theo thứ tự khái niệm, nguyên tắc, cơ chế với một ví dụ đi xuyên và đoạn ELI5 cho phần phức tạp, đặt một câu kiểm hiểu, rồi đề xuất đăng ký thuật ngữ mới quay lại nhiều lần |
| Đầu vào (sản phẩm tiêu thụ) | câu hỏi của Giám đốc về một thứ chưa hiểu, kèm nguồn được chỉ nếu có (tệp, mục, đường link) |
| Nguồn tra cứu & công cụ | — |
| Kỹ thuật (khóa kho căn cứ) | `mayer-multimedia-principles` Nguyên lý học đa phương tiện: dạy từ khóa trước, chia nhỏ, đánh dấu ý chính, bỏ thứ không liên quan, đặt chữ cạnh hình (multimedia learning principles) · `worked-example-effect` Hiệu ứng ví dụ mẫu: một ví dụ cụ thể giải trọn vẹn qua mọi bước dạy hiệu quả hơn mô tả trừu tượng (worked example effect) · `ai-assisted-skill-formation` Dùng AI khi đang học một kỹ năng làm giảm mức nắm kỹ năng, trừ khi người học tự hiểu bài trước hoặc hỏi AI để hiểu chứ không để giao việc (AI-assisted skill formation) · `bloom-taxonomy` Thang phân loại nhận thức Bloom bản hiệu chỉnh (revised Bloom's taxonomy) |
| Tiêu chuẩn xong | — |

### improve-harness

| Ô | Nội dung |
|---|---|
| Việc | Sửa hoặc thêm một thành phần của harness (skill, chế độ, script, luật, hook, luồng) theo luật "một việc, một cách làm", biên dịch theo AIP thành đồ thị bảy nút. Trước khi sửa, lập bảng mọi thành phần đang làm cùng việc, mỗi dòng ghi gỡ, nhập vào cách mới, hoặc giữ kèm lý do là việc khác; Giám đốc duyệt bảng rồi mới sửa; script soát bảng đã xử lý hết rồi mới báo xong |
| Đầu vào (sản phẩm tiêu thụ) | thay đổi định làm trong harness, hoặc lệnh lập bảng trùng việc cho cả bộ skill |
| Nguồn tra cứu & công cụ | — |
| Kỹ thuật (khóa kho căn cứ) | `poka-yoke` Chống sai tại nguồn (poka-yoke, mistake-proofing) · `aip-skill-graph` Skill của agent biểu diễn thành đồ thị thực thi có kiểm lược đồ: nút là bước chạy script hoặc bước phán đoán, cạnh là đầu vào đầu ra có kiểu (Agent Instruction Protocol, AIP) |
| Tiêu chuẩn xong | — |

### research-technology

| Ô | Nội dung |
|---|---|
| Việc | Quy trình viết bài nghiên cứu về một sản phẩm hoặc một công nghệ — nghiên cứu hỗn hợp nguồn (tài liệu user đưa + máy tự tìm), dàn ý chốt với Giám đốc, bài văn xuôi tiếng Việt chuẩn (C) kèm hình vector vẽ bằng skill diagram-design, sinh kèm bản HTML tự chứa để gửi đi |
| Đầu vào (sản phẩm tiêu thụ) | chủ đề nghiên cứu (một sản phẩm hoặc một công nghệ) · tài liệu user đưa sẵn nếu có (PDF, link, ghi chú) — thiếu thì máy tự tìm toàn bộ · digest có nguồn của agent researcher — đầu ra vòng nghiên cứu · dàn ý Giám đốc chốt (mục + hình dự kiến + độ dài) |
| Nguồn tra cứu & công cụ | tra cứu: skills/research-technology/references/visual-language.md · tra cứu: skills/research-technology/templates/research-article/article.md · agent nghiên cứu `researcher` · agent thi công `research-article-writer` · gate `lint_document` · vòng nghiên cứu: có |
| Kỹ thuật (khóa kho căn cứ) | `take-vs-fact` Gắn nhãn nguồn gốc mệnh đề (take vs fact) · `humanizer-signs-of-ai` Soát dấu hiệu văn máy (Signs of AI writing) |
| Tiêu chuẩn xong | Dàn ý và bản nháp đã qua duyệt (hoặc chế độ chạy thẳng) · lint máy sạch · bài markdown `status: nháp` nằm ở `00 Notes/01 Working/` · file HTML tự chứa mở được khi không có mạng, hình hiển thị đủ (chỉ kiểu chữ được phép đổi) · mọi số liệu truy được về digest. |

### review-c-file

| Ô | Nội dung |
|---|---|
| Việc | Review file (C) theo chuẩn văn bản vault QN OS — lớp 0 lint máy (lint_document.py) + lớp 2 soát bằng người ngoài cuộc (agent không mang ngữ cảnh của người viết) theo 4 trục |
| Đầu vào (sản phẩm tiêu thụ) | file (C) vừa viết / sửa cần nghiệm thu — đầu ra của việc viết đứng trước |
| Nguồn tra cứu & công cụ | tra cứu: QN OS/(C) Chuẩn văn bản.md (mục 6 — tiêu chí soát ba lớp) · gate `lint_document` |
| Kỹ thuật (khóa kho căn cứ) | `cold-read-review` Soát bằng người ngoài cuộc: một phiên đọc riêng không mang ngữ cảnh của người viết (cold read review) |
| Tiêu chuẩn xong | — |

### revise-from-feedback

| Ô | Nội dung |
|---|---|
| Việc | Sửa một sản phẩm đã ghi thành file theo góp ý của Giám đốc, biên dịch theo AIP thành đồ thị mười ba nút. Nhắc lại góp ý bằng đoạn trích và vị trí, xếp loại góp ý để chọn mức chạy, chụp số và đề mục trước khi sửa, tìm nguyên nhân gốc, tìm chỗ cùng lỗi trong file, tra sổ bài học theo địa chỉ và từ khóa, sửa đúng phạm vi, so số trước và sau bằng script, kiểm lại đúng chỗ đã lỗi, soát bằng máy, ghi bài học và soát mục sổ bằng script, rồi báo theo khuôn sáu phần. Góp ý nhận qua chat, hoặc qua comment trên trang duyệt artifact ở chế độ artifact-review (bộ slide kèm lời nói). Dùng cho mọi loại sản phẩm (văn bản (C), artifact EA, ontology, nguồn slide, skill) khi user nói "sửa theo góp ý", "chỗ này sai", "viết lại cho dễ hiểu", "chưa đúng ý", "sửa lại đoạn này", "Giám đốc góp ý", hoặc trả lại một file kèm nhận xét. |
| Đầu vào (sản phẩm tiêu thụ) | góp ý của Giám đốc, nguyên văn · đường dẫn file sản phẩm bị góp ý · nguồn gốc của sản phẩm: dòng nguồn của bảng số, skill đã tạo ra nó, khuôn đã dùng |
| Nguồn tra cứu & công cụ | tra cứu: QN OS/tasks/lessons.md, phần mở đầu giải nghĩa các nhãn, trước nút record-lesson · tra cứu: SKILL.md của skill đã tạo ra sản phẩm (ví dụ write-document, write-ea-artifact, build-deck) khi sản phẩm có khuôn hoặc máy kiểm riêng · gate `lint_document` |
| Kỹ thuật (khóa kho căn cứ) | `pstack-bug-fix-playbook` Quy trình sửa lỗi theo bằng chứng của pstack: tái hiện lỗi trên đúng bề mặt, khoanh nguyên nhân bằng loại trừ giả thuyết, sửa nhỏ nhất mà bằng chứng biện minh, kiểm lại trên đúng chỗ đã lỗi, báo kết quả theo khuôn · `five-whys` Truy nguyên nhân gốc bằng chuỗi hỏi tại sao (5 Whys) · `poka-yoke` Chống sai tại nguồn (poka-yoke, mistake-proofing) · `harness2-lesson-protocol` Giao thức ghi bài học có tình huống kích hoạt, nhãn hiệu quả và bằng chứng (Harness² experience record) · `take-vs-fact` Gắn nhãn nguồn gốc mệnh đề (take vs fact) · `plain-language` Ngôn ngữ dễ hiểu (Plain Language) · `aip-skill-graph` Skill của agent biểu diễn thành đồ thị thực thi có kiểm lược đồ: nút là bước chạy script hoặc bước phán đoán, cạnh là đầu vào đầu ra có kiểu (Agent Instruction Protocol, AIP) · `single-source-of-truth` Một sự thật một nơi (single source of truth) · `model-as-source` Mô hình làm nguồn, tài liệu là bản chiếu (model as source, docs as view) |
| Tiêu chuẩn xong | — |

### run-workflow

| Ô | Nội dung |
|---|---|
| Việc | Engine chạy chuỗi skill theo định nghĩa YAML trong workflows/ - mỗi step gọi đúng 1 skill, tuần tự, có luật dừng/tiếp khi lỗi |
| Đầu vào (sản phẩm tiêu thụ) | tên workflow hoặc trigger phrase user nói |
| Nguồn tra cứu & công cụ | tra cứu: workflows/*.yaml trong skill (định nghĩa chuỗi step) |
| Kỹ thuật (khóa kho căn cứ) | — (skill thuần công cụ, không viện khung) |
| Tiêu chuẩn xong | — |

### sync-action-items

| Ô | Nội dung |
|---|---|
| Việc | Sync 2 chiều giữa state của track-signals (.state.json open_items) và block ⚡ trong "03 Projects/Quản lý TTCN/Action Items — All.md". Chiều xuống - render open_items thành checkbox Tasks; chiều lên - user tick ✅ thì đánh resolved trong state |
| Đầu vào (sản phẩm tiêu thụ) | open_items trong .state.json của track-signals — đầu ra step 1 workflow signal-daily · 03 Projects/Quản lý TTCN/Action Items — All.md (block đích hai chiều) |
| Nguồn tra cứu & công cụ | — |
| Kỹ thuật (khóa kho căn cứ) | — (skill thuần công cụ, không viện khung) |
| Tiêu chuẩn xong | — |

### sync-meeting-notes

| Ô | Nội dung |
|---|---|
| Việc | Trích nội dung từ link Fireflies (transcript + summary + action items) và điền vào Meeting Note template trong vault. Local-only, không cloud, không git. |
| Đầu vào (sản phẩm tiêu thụ) | link Fireflies user đưa |
| Nguồn tra cứu & công cụ | tra cứu: QN OS/99 Templates/(C) Meeting Note.md (schema đích) |
| Kỹ thuật (khóa kho căn cứ) | — (skill thuần công cụ, không viện khung) |
| Tiêu chuẩn xong | — |

### track-signals

| Ô | Nội dung |
|---|---|
| Việc | Radar tín hiệu cho Giám đốc TTCN, biên dịch theo AIP thành đồ thị mười ba nút. Quét Email, Telegram, meeting note (Jira tạm tắt) trong một cửa sổ chung, đối chiếu với state các lần trước, chấm tier đa trục bám ontology, làm giàu từ vault, rồi ghi brief markdown vào journal và cập nhật state |
| Đầu vào (sản phẩm tiêu thụ) | nguồn sống: Email · Telegram · meeting note trong vault (Jira tạm tắt) · .state.json của skill (surfaced_ids + open_items + hotlist kỳ trước) |
| Nguồn tra cứu & công cụ | tra cứu: config.yaml của skill qua scripts/compute_window.py (nguồn nào bật, trần, đường ghi brief) · tra cứu: references/connectors.md · references/triage-and-enrich.md · templates/brief-template.md khi tới nút tương ứng |
| Kỹ thuật (khóa kho căn cứ) | `aip-skill-graph` Skill của agent biểu diễn thành đồ thị thực thi có kiểm lược đồ: nút là bước chạy script hoặc bước phán đoán, cạnh là đầu vào đầu ra có kiểu (Agent Instruction Protocol, AIP) |
| Tiêu chuẩn xong | — |

### track-work-progress

| Ô | Nội dung |
|---|---|
| Việc | Rà soát công việc TTCN bốn bước trên GSheet Sản xuất, biên dịch theo AIP thành đồ thị mười bốn nút. Bước 1 kiểm dữ liệu kế hoạch đúng và đủ (khuôn sheet, hợp đồng nội dung, cỡ hạt, dòng biến mất), bước 2 kiểm tiến độ (quá hạn, đứng yên, kế hoạch kỳ trước so với kết quả kỳ này, xanh giả), bước 3 kiểm vướng mắc (cột Khó khăn, vướng mắc ẩn, đối chiếu Signal Brief, phòng im lặng), bước 4 viết bản tổng lược ngắn có link thẳng tới dòng GSheet rồi máy kiểm trước khi ghi vào vault |
| Đầu vào (sản phẩm tiêu thụ) | GSheet Sản xuất (bindings.md, MonthlyReportSource.C): hai sheet 1.NV trong tam và 2.BC theo linh vuc · state Signal Brief (open_items) cho phần đối chiếu vướng mắc |
| Nguồn tra cứu & công cụ | tra cứu: config.yaml của skill (đường pipeline, mã tab GSheet, trần độ dài bản tổng lược, đích ghi) · tra cứu: references/grading-rules.md khi tới ba nút phán đoán; templates/summary-template.md khi tới nút write-summary |
| Kỹ thuật (khóa kho căn cứ) | `aip-skill-graph` Skill của agent biểu diễn thành đồ thị thực thi có kiểm lược đồ: nút là bước chạy script hoặc bước phán đoán, cạnh là đầu vào đầu ra có kiểu (Agent Instruction Protocol, AIP) · `iso-25012-data-quality` Mô hình chất lượng dữ liệu: dữ liệu tốt khi chính xác, đầy đủ, nhất quán, tin được và kịp thời (ISO/IEC 25012 Data Quality Model) |
| Tiêu chuẩn xong | — |

### write-agent-rules

| Ô | Nội dung |
|---|---|
| Việc | Viết hoặc sửa CLAUDE.md trong vault QN OS — file luật cho Claude ở cấp repo, project hay thư mục con |
| Đầu vào (sản phẩm tiêu thụ) | repo / project đích + các tình huống Claude từng làm sai ở vùng đó (tasks/lessons.md, memory) |
| Nguồn tra cứu & công cụ | tra cứu: CLAUDE.md cha của vùng đích (luật chung — để chỉ viết delta) |
| Kỹ thuật (khóa kho căn cứ) | `no-op-rule-test` Phép thử luật vô tác dụng (no-op test cho luật và tài liệu) |
| Tiêu chuẩn xong | — |

### write-document

| Ô | Nội dung |
|---|---|
| Việc | Viết văn bản gửi người đọc (mọi loại gồm báo cáo, tờ trình, và các loại được đăng ký thêm trong references/report-types.json) theo một pipeline chung năm chặng, biên dịch theo AIP thành đồ thị 27 nút. Chặng 1 chốt mục tiêu (vì sao viết, người đọc cần làm gì, câu chốt, mạch kể) sau một vòng nghiên cứu cách kể và chủ đề; chặng 2 thu thập bằng chứng theo từng luận điểm vào một file dữ liệu; chặng 3 xếp mạch kể vào khuôn của loại văn bản rồi viết; chặng 4 chấm năm lớp (số, hình thức, mục đích, phản biện, giọng văn); chặng 5 khóa bản agent viết, trình Giám đốc duyệt và dựng bản gửi đi. Phần khác nhau giữa các loại văn bản nằm trong gói khuôn đăng ký ở references/report-types.json; loại đã có gói đủ là tờ trình đầu tư mua sắm; loại báo cáo vận hành, loại tham luận chiến lược (ghép lớp thể thức Tham luận với lớp nội dung Chiến lược) và loại bài chào khách hàng có slide (ghép lớp Tham luận với lớp nội dung Chào hàng) và loại tin tuyển dụng có gói chưa đủ. Bài có slide chạy trong chuỗi talk-with-slides của run-workflow; bài đã có deck chỉ cần lời nói thì chạy chế độ speech-for-existing-deck |
| Đầu vào (sản phẩm tiêu thụ) | một đến hai câu của Giám đốc: người đọc là ai, họ cần quyết hay cần biết điều gì · nguồn bằng chứng: số đang sống trên GSheet và dashboard của project, số do các phòng giữ, quyết định và tài liệu trong vault, nguồn ngoài từ vòng nghiên cứu · gói khuôn của loại văn bản trong references/report-types.json |
| Nguồn tra cứu & công cụ | tra cứu: skills/write-document/references/stage-contracts.md · tra cứu: skills/write-document/references/report-types.json · tra cứu: file reference và template của loại văn bản, do nút load-type-package trả về · gate `lint_document` · vòng nghiên cứu: có |
| Kỹ thuật (khóa kho căn cứ) | `aip-skill-graph` Skill của agent biểu diễn thành đồ thị thực thi có kiểm lược đồ: nút là bước chạy script hoặc bước phán đoán, cạnh là đầu vào đầu ra có kiểu (Agent Instruction Protocol, AIP) · `cold-read-review` Soát bằng người ngoài cuộc: một phiên đọc riêng không mang ngữ cảnh của người viết (cold read review) · `take-vs-fact` Gắn nhãn nguồn gốc mệnh đề (take vs fact) · `plain-language` Ngôn ngữ dễ hiểu (Plain Language) · `humanizer-signs-of-ai` Soát dấu hiệu văn máy (Signs of AI writing) · `model-as-source` Mô hình làm nguồn, tài liệu là bản chiếu (model as source, docs as view) · `poka-yoke` Chống sai tại nguồn (poka-yoke, mistake-proofing) |
| Tiêu chuẩn xong | — |

### write-ea-artifact

| Ô | Nội dung |
|---|---|
| Việc | Quy trình sửa / viết một artifact EA của TTCN (thư mục "QN OS/07 EA Artifacts/") theo đúng chuẩn — nạp đúng nguồn trước khi viết, viết theo chuẩn văn bản, để hàng rào lint soát |
| Đầu vào (sản phẩm tiêu thụ) | artifact EA đích trong 07 EA Artifacts + yêu cầu sửa của Giám đốc |
| Nguồn tra cứu & công cụ | tra cứu: QN OS/.claude/rules/area-07-ea-artifacts.md (luật vùng khai các nguồn phải tra) · gate `lint_document` |
| Kỹ thuật (khóa kho căn cứ) | `togaf` Khung kiến trúc TOGAF (The Open Group Architecture Framework) |
| Tiêu chuẩn xong | Lint máy sạch · khung đã được Giám đốc chốt (nếu đổi cấu trúc) · không còn tên/mã viết từ trí nhớ. |

### write-repo-docs

| Ô | Nội dung |
|---|---|
| Việc | Viết hoặc sửa README.md và Index của một repo trong vault QN OS |
| Đầu vào (sản phẩm tiêu thụ) | repo đích cần bộ ba (cấu trúc thư mục + file chủ chốt đọc trong phiên) |
| Nguồn tra cứu & công cụ | tra cứu: QN OS/.claude/rules/vault-source-of-truth-roles.md (luật SoT hai cấp) · tra cứu: khuon-readme.md · khuon-index.md trong skill |
| Kỹ thuật (khóa kho căn cứ) | `no-op-rule-test` Phép thử luật vô tác dụng (no-op test cho luật và tài liệu) |
| Tiêu chuẩn xong | — |

## Skill ngoại (hợp đồng ở overlay — luật hai đường theo quyền sở hữu file)

### grill-with-ontology — hợp đồng ở overlay

| Ô | Nội dung |
|---|---|
| Việc | Grilling session bắt buộc đi qua ontology của QN OS — chất vấn plan/design, đối chiếu với entity-names + domain-glossary + object-types + Chess Moves/ADR đã có, update ontology inline khi term được chốt |
| Đầu vào (sản phẩm tiêu thụ) | plan / design / concept cần stress-test |
| Nguồn tra cứu & công cụ | tra cứu: 06 Ontology (entity-names · domain-glossary · object-types) + Chess Moves và ADR đã có |
| Kỹ thuật (khóa kho căn cứ) | `take-vs-fact` Gắn nhãn nguồn gốc mệnh đề (take vs fact) · `foundry-ontology` Chuẩn ontology Palantir Foundry |
| Tiêu chuẩn xong | — |

### html-anything — hợp đồng ở overlay

| Ô | Nội dung |
|---|---|
| Việc | Convert .md content into a polished single-file HTML page using one of 13 curated templates (dashboards, reports, decks, docs). Use when the user asks to generate, render, or convert markdown into a styled HTML view, slide deck, or visual report. |
| Đầu vào (sản phẩm tiêu thụ) | file .md nội dung cần render thành trang HTML |
| Nguồn tra cứu & công cụ | bộ template HTML đóng gói trong skill |
| Kỹ thuật (khóa kho căn cứ) | — (skill thuần công cụ, không viện khung) |
| Tiêu chuẩn xong | — |

### markitdown — hợp đồng ở overlay

| Ô | Nội dung |
|---|---|
| Việc | Convert PDF / DOCX / PPTX / XLSX / HTML / image / audio / YouTube → Markdown bằng Microsoft MarkItDown. Local-only, dùng venv riêng. Pipe ra stdout hoặc ghi file để Claude đọc tiếp. |
| Đầu vào (sản phẩm tiêu thụ) | file nguồn user đưa: PDF · DOCX · PPTX · XLSX · HTML · ảnh · audio · link YouTube |
| Nguồn tra cứu & công cụ | binary markitdown trong .venv riêng của skill |
| Kỹ thuật (khóa kho căn cứ) | — (skill thuần công cụ, không viện khung) |
| Tiêu chuẩn xong | — |

### humanizer — plugin ngoài repo — hợp đồng ở overlay

| Ô | Nội dung |
|---|---|
| Việc | plugin everything-claude-code, cài cấp user |
| Đầu vào (sản phẩm tiêu thụ) | văn bản cần gỡ dấu hiệu văn máy |
| Nguồn tra cứu & công cụ | danh mục dấu hiệu văn máy theo hướng dẫn Signs of AI writing của Wikipedia, đóng gói trong skill |
| Kỹ thuật (khóa kho căn cứ) | `humanizer-signs-of-ai` Soát dấu hiệu văn máy (Signs of AI writing) |
| Tiêu chuẩn xong | — |
