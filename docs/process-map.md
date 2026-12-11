# Bản đồ quy trình làm việc — sinh máy từ khai báo skill

**File này là gì:** bản chiếu 5 ô (việc · đầu vào · công cụ · kỹ thuật · tiêu chuẩn xong) của mọi skill trong harness, sinh máy theo khuôn vùng kiến thức BABOK v3 (khóa kho `babok-knowledge-area`). **Dùng khi nào:** cần nhìn toàn cảnh làm việc gì thì nạp gì, dùng công cụ nào, đạt chuẩn khi nào. **Đứng đâu:** bản gốc khai báo sống trong repo qnos-harness (frontmatter SKILL.md + manifests/skill-foundations.json); file này chỉ là bản chiếu, sửa skill rồi chạy `python3 tools/gen_process_map.py`, không sửa tay đây.

## Skill nhà (hợp đồng trong frontmatter)

### write-ea-artifact

| Ô | Nội dung |
|---|---|
| Việc | Quy trình sửa / viết một artifact EA của TTCN (thư mục "QN OS/07 EA Artifacts/") theo đúng chuẩn — nạp đúng nguồn trước khi viết, viết theo chuẩn văn bản, để hàng rào lint soát |
| Đầu vào (sản phẩm tiêu thụ) | artifact EA đích trong 07 EA Artifacts + yêu cầu sửa của Giám đốc |
| Nguồn tra cứu & công cụ | tra cứu: QN OS/.claude/rules/area-07-ea-artifacts.md (luật vùng khai các nguồn phải tra) · gate `lint_document` |
| Kỹ thuật (khóa kho căn cứ) | `togaf` Khung kiến trúc TOGAF (The Open Group Architecture Framework) |
| Tiêu chuẩn xong | Lint máy sạch · khung đã được Giám đốc chốt (nếu đổi cấu trúc) · không còn tên/mã viết từ trí nhớ. |

### build-deck-from-images

| Ô | Nội dung |
|---|---|
| Việc | Tái tạo slide/sơ đồ từ một ảnh (screenshot, infographic, sơ đồ kiến trúc) thành slide PPTX editable — chữ thành text box, khung/pill thành shape, hình minh họa cắt rời từng ảnh đặt đúng tọa độ gốc |
| Đầu vào (sản phẩm tiêu thụ) | ảnh gốc user gửi, hoặc link Canva để script chụp · deck PPTX đích nếu chèn vào deck có sẵn |
| Nguồn tra cứu & công cụ | tra cứu: scripts/pptx_kit.py trong skill (bộ đồ nghề lưới tọa độ · cắt hình · dựng shape và text box) |
| Kỹ thuật (khóa kho căn cứ) | — (skill thuần công cụ, không viện khung) |
| Tiêu chuẩn xong | — |

### review-c-file

| Ô | Nội dung |
|---|---|
| Việc | Review file (C) theo chuẩn văn bản vault QN OS — lớp 0 lint máy (lint_document.py) + lớp 2 đọc lạnh 4 trục bằng agent tách ngữ cảnh |
| Đầu vào (sản phẩm tiêu thụ) | file (C) vừa viết / sửa cần nghiệm thu — đầu ra của việc viết đứng trước |
| Nguồn tra cứu & công cụ | tra cứu: QN OS/(C) Chuẩn văn bản.md (mục 6 — tiêu chí soát ba lớp) · gate `lint_document` |
| Kỹ thuật (khóa kho căn cứ) | `cold-read-review` Soát bằng phiên đọc lạnh tách ngữ cảnh (cold read review) |
| Tiêu chuẩn xong | — |

### track-work-progress

| Ô | Nội dung |
|---|---|
| Việc | Rà soát công việc TTCN bốn bước trên GSheet Sản xuất, biên dịch theo AIP thành đồ thị mười bốn nút. Bước 1 kiểm dữ liệu kế hoạch đúng và đủ (khuôn sheet, hợp đồng nội dung, cỡ hạt, dòng biến mất), bước 2 kiểm tiến độ (quá hạn, đứng yên, kế hoạch kỳ trước so với kết quả kỳ này, xanh giả), bước 3 kiểm vướng mắc (cột Khó khăn, vướng mắc ẩn, đối chiếu Signal Brief, phòng im lặng), bước 4 viết bản tổng lược ngắn có link thẳng tới dòng GSheet rồi máy kiểm trước khi ghi vào vault |
| Đầu vào (sản phẩm tiêu thụ) | GSheet Sản xuất (bindings.md, MonthlyReportSource.C): hai sheet 1.NV trong tam và 2.BC theo linh vuc · state Signal Brief (open_items) cho phần đối chiếu vướng mắc |
| Nguồn tra cứu & công cụ | tra cứu: config.yaml của skill (đường pipeline, mã tab GSheet, trần độ dài bản tổng lược, đích ghi) · tra cứu: references/grading-rules.md khi tới ba nút phán đoán; templates/summary-template.md khi tới nút write-summary |
| Kỹ thuật (khóa kho căn cứ) | `aip-skill-graph` Skill của agent biểu diễn thành đồ thị thực thi có kiểm lược đồ: nút là bước chạy script hoặc bước phán đoán, cạnh là đầu vào đầu ra có kiểu (Agent Instruction Protocol, AIP) · `iso-25012-data-quality` Mô hình chất lượng dữ liệu: dữ liệu tốt khi chính xác, đầy đủ, nhất quán, tin được và kịp thời (ISO/IEC 25012 Data Quality Model) |
| Tiêu chuẩn xong | — |

### revise-from-feedback

| Ô | Nội dung |
|---|---|
| Việc | Sửa một sản phẩm đã ghi thành file theo góp ý của Giám đốc, biên dịch theo AIP thành đồ thị mười ba nút. Nhắc lại góp ý bằng đoạn trích và vị trí, xếp loại góp ý để chọn mức chạy, chụp số và đề mục trước khi sửa, tìm nguyên nhân gốc, tìm chỗ cùng lỗi trong file, tra sổ bài học xem lỗi đã từng gặp chưa, sửa đúng phạm vi, so số trước và sau bằng script, kiểm lại đúng chỗ đã lỗi, soát bằng máy, ghi bài học và soát mục sổ bằng script, rồi báo theo khuôn sáu phần. Dùng cho mọi loại sản phẩm (văn bản (C), artifact EA, ontology, nguồn slide, skill) khi user nói "sửa theo góp ý", "chỗ này sai", "viết lại cho dễ hiểu", "chưa đúng ý", "sửa lại đoạn này", "Giám đốc góp ý", hoặc trả lại một file kèm nhận xét. |
| Đầu vào (sản phẩm tiêu thụ) | góp ý của Giám đốc, nguyên văn · đường dẫn file sản phẩm bị góp ý · nguồn gốc của sản phẩm: dòng nguồn của bảng số, skill đã tạo ra nó, khuôn đã dùng |
| Nguồn tra cứu & công cụ | tra cứu: QN OS/tasks/lessons.md, phần mở đầu giải nghĩa các nhãn, trước nút record-lesson · tra cứu: SKILL.md của skill đã tạo ra sản phẩm (ví dụ write-approval-memo, write-ea-artifact) khi sản phẩm có khuôn hoặc máy kiểm riêng · gate `lint_document` |
| Kỹ thuật (khóa kho căn cứ) | `pstack-bug-fix-playbook` Quy trình sửa lỗi theo bằng chứng của pstack: tái hiện lỗi trên đúng bề mặt, khoanh nguyên nhân bằng loại trừ giả thuyết, sửa nhỏ nhất mà bằng chứng biện minh, kiểm lại trên đúng chỗ đã lỗi, báo kết quả theo khuôn · `five-whys` Truy nguyên nhân gốc bằng chuỗi hỏi tại sao (5 Whys) · `poka-yoke` Chống sai tại nguồn (poka-yoke, mistake-proofing) · `harness2-lesson-protocol` Giao thức ghi bài học có tình huống kích hoạt, nhãn hiệu quả và bằng chứng (Harness² experience record) · `take-vs-fact` Gắn nhãn nguồn gốc mệnh đề (take vs fact) · `plain-language` Ngôn ngữ dễ hiểu (Plain Language) · `aip-skill-graph` Skill của agent biểu diễn thành đồ thị thực thi có kiểm lược đồ: nút là bước chạy script hoặc bước phán đoán, cạnh là đầu vào đầu ra có kiểu (Agent Instruction Protocol, AIP) |
| Tiêu chuẩn xong | — |

### run-workflow

| Ô | Nội dung |
|---|---|
| Việc | Engine chạy chuỗi skill theo định nghĩa YAML trong workflows/ - mỗi step gọi đúng 1 skill, tuần tự, có luật dừng/tiếp khi lỗi |
| Đầu vào (sản phẩm tiêu thụ) | tên workflow hoặc trigger phrase user nói |
| Nguồn tra cứu & công cụ | tra cứu: workflows/*.yaml trong skill (định nghĩa chuỗi step) |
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

### write-agent-rules

| Ô | Nội dung |
|---|---|
| Việc | Viết hoặc sửa CLAUDE.md trong vault QN OS — file luật cho Claude ở cấp repo, project hay thư mục con |
| Đầu vào (sản phẩm tiêu thụ) | repo / project đích + các tình huống Claude từng làm sai ở vùng đó (tasks/lessons.md, memory) |
| Nguồn tra cứu & công cụ | tra cứu: CLAUDE.md cha của vùng đích (luật chung — để chỉ viết delta) |
| Kỹ thuật (khóa kho căn cứ) | `no-op-rule-test` Phép thử luật vô tác dụng (no-op test cho luật và tài liệu) |
| Tiêu chuẩn xong | — |

### write-approval-memo

| Ô | Nội dung |
|---|---|
| Việc | Viết tờ trình xin phê duyệt (TTr) của Trung tâm Công nghệ theo khuôn của từng loại tờ trình, bản nội dung (C) trong vault kèm bản DOCX trình ký. Loại đã có khuôn là tờ trình đầu tư mua sắm, gồm xin chủ trương và kinh phí xây hoặc nâng cấp phần mềm, mua bản quyền, hạ tầng, thuê ngoài nhân công sản xuất phần mềm, thuê đối tác triển khai giải pháp hoặc POC, theo hai nhánh nguồn vốn là chi phí sản xuất kinh doanh và vốn đầu tư. Mọi con số sinh từ một file budget.json bằng script (tổng, thuế GTGT, bằng chữ, ngân sách còn lại, phân bổ theo kỳ, NPV, IRR); script soát khối bắt buộc, đánh số mục, ngày, số khớp chữ, văn bản pháp luật đã bị thay |
| Đầu vào (sản phẩm tiêu thụ) | yêu cầu của Giám đốc: xin ai duyệt khoản chi gì · nguồn số: báo giá hoặc ước lượng nỗ lực của đối tác, bảng đơn giá đã duyệt, ngân sách kế hoạch năm và phần đã dùng, kế hoạch đầu tư năm · nguồn luận chứng: kế hoạch năm, Chess Move, ADR liên quan, kết luận cấp trên có số hiệu · bảng thông số Giám đốc chốt ở điểm dừng thứ nhất |
| Nguồn tra cứu & công cụ | tra cứu: skills/write-approval-memo/references/memo-types.json · tra cứu: skills/write-approval-memo/references/investment-procurement.md · tra cứu: skills/write-approval-memo/templates/investment-procurement/memo.md · gate `lint_document` |
| Kỹ thuật (khóa kho căn cứ) | `take-vs-fact` Gắn nhãn nguồn gốc mệnh đề (take vs fact) · `build-buy-oss-ladder` Thang năm câu hỏi quyết nguồn cung Build, Buy hay OSS cho cấu phần nền tảng (sourcing ladder) · `build-buy-borrow` Ba đường lấp khoảng trống năng lực của NGƯỜI: tự đào tạo, tuyển ngoài, thuê mượn (build-buy-borrow) · `plain-language` Ngôn ngữ dễ hiểu (Plain Language) · `humanizer-signs-of-ai` Soát dấu hiệu văn máy (Signs of AI writing) · `decree-30-2020-document-format` Thể thức văn bản hành chính: khối quốc hiệu và tên cơ quan, số và ký hiệu, tên loại và trích yếu, nơi nhận, chữ ký, phông và lề trang (Decree 30/2020 on clerical work) · `discounted-cash-flow` Thẩm định đầu tư bằng dòng tiền chiết khấu: giá trị hiện tại ròng, tỷ suất hoàn vốn nội bộ, thời gian hoàn vốn có chiết khấu (discounted cash flow appraisal: NPV, IRR, discounted payback) · `aip-skill-graph` Skill của agent biểu diễn thành đồ thị thực thi có kiểm lược đồ: nút là bước chạy script hoặc bước phán đoán, cạnh là đầu vào đầu ra có kiểu (Agent Instruction Protocol, AIP) |
| Tiêu chuẩn xong | — |

### write-job-post

| Ô | Nội dung |
|---|---|
| Việc | Viết tin tuyển dụng (JD) cho một vị trí của TTCN — theo khuôn tin thật đang đăng trên thị trường Việt Nam, không theo khuôn kế hoạch tuyển nội bộ |
| Đầu vào (sản phẩm tiêu thụ) | dữ kiện vị trí do Giám đốc chốt ở bước chốt dữ kiện · tin tuyển thị trường cùng vai — vòng nghiên cứu kéo về trong lượt |
| Nguồn tra cứu & công cụ | tra cứu: references/mau-tin-tuyen-2026.md (bộ mẫu tin thật + khuôn rút ra) · vòng nghiên cứu: có |
| Kỹ thuật (khóa kho căn cứ) | `e-cf-competences` Khung năng lực nghề công nghệ thông tin châu Âu (European e-Competence Framework, e-CF) · `behavioural-anchors` Thang chấm neo bằng hành vi quan sát được (Behaviourally Anchored Rating Scales) |
| Tiêu chuẩn xong | Tin tuyển đủ bảy mục · zero dòng thuộc kế hoạch tuyển lẫn vào · bảng đối chiếu tối thiểu ba tin thị trường có nguồn · nếu việc gốc có phần nội bộ thì phần đó nằm ở văn bản riêng. |

### write-ops-report

| Ô | Nội dung |
|---|---|
| Việc | Quy trình viết báo cáo vận hành / tổng hợp từ dữ liệu sống — xác định nguồn, kéo số trong cùng lượt bằng script có sẵn, viết theo khuôn báo cáo với dòng nguồn từng bảng |
| Đầu vào (sản phẩm tiêu thụ) | số liệu sống kéo trong cùng lượt từ nguồn của project (GSheet · dashboard · kho vết) |
| Nguồn tra cứu & công cụ | tra cứu: CLAUDE.md của project sở hữu báo cáo · tra cứu: QN OS/99 Templates/(C) Template — Báo cáo.md · agent thi công `report-writer` · gate `lint_document` |
| Kỹ thuật (khóa kho căn cứ) | `take-vs-fact` Gắn nhãn nguồn gốc mệnh đề (take vs fact) |
| Tiêu chuẩn xong | Mọi số truy được về lệnh kéo trong lượt · mọi bảng có dòng nguồn · lint máy sạch · bản nháp chờ Giám đốc duyệt. |

### write-repo-docs

| Ô | Nội dung |
|---|---|
| Việc | Viết hoặc sửa README.md và Index của một repo trong vault QN OS |
| Đầu vào (sản phẩm tiêu thụ) | repo đích cần bộ ba (cấu trúc thư mục + file chủ chốt đọc trong phiên) |
| Nguồn tra cứu & công cụ | tra cứu: QN OS/.claude/rules/vault-source-of-truth-roles.md (luật SoT hai cấp) · tra cứu: khuon-readme.md · khuon-index.md trong skill |
| Kỹ thuật (khóa kho căn cứ) | `no-op-rule-test` Phép thử luật vô tác dụng (no-op test cho luật và tài liệu) |
| Tiêu chuẩn xong | — |

### write-sales-deck

| Ô | Nội dung |
|---|---|
| Việc | Quy trình làm slide bán hàng cho một khách hàng cụ thể — mở effort wayfinder, nghiên cứu khách có nguồn, grilling khung câu chuyện với Giám đốc, chốt dàn rồi dựng deck PPTX editable kèm kịch bản nói |
| Đầu vào (sản phẩm tiêu thụ) | hồ sơ nghiên cứu khách — digest của agent researcher (đầu ra vòng nghiên cứu) · khung câu chuyện Giám đốc chốt qua grilling |
| Nguồn tra cứu & công cụ | tra cứu: CLAUDE.md của project khách hàng (tạo mới nếu chưa có) · tra cứu: 07 EA Artifacts/(C) I — Bản đồ Sản phẩm ↔ Năng lực khách hàng.md · agent nghiên cứu `researcher` · gate `lint_document` · vòng nghiên cứu: có |
| Kỹ thuật (khóa kho căn cứ) | `take-vs-fact` Gắn nhãn nguồn gốc mệnh đề (take vs fact) · `humanizer-signs-of-ai` Soát dấu hiệu văn máy (Signs of AI writing) |
| Tiêu chuẩn xong | Deck bản chốt được Giám đốc duyệt · mọi số trên slide truy được về hồ sơ nghiên cứu · kịch bản nói đủ hai bản đã humanize · toàn bộ ticket đóng, map ghi đích đạt · lint máy sạch trên các file (C) của effort. |

### write-strategy-talk

| Ô | Nội dung |
|---|---|
| Việc | Quy trình viết tham luận / bài trình bày chiến lược của Giám đốc TTCN — vòng nghiên cứu chưng digest có nguồn trước, chốt khung với Giám đốc, rồi thợ strategy-talk-writer viết từ digest |
| Đầu vào (sản phẩm tiêu thụ) | digest có nguồn của agent researcher — đầu ra vòng nghiên cứu · khung bài Giám đốc chốt |
| Nguồn tra cứu & công cụ | tra cứu: GOALS.md · tra cứu: 02 Chess Moves (Long-Term Planning)/(C) 00 — Chess Moves Index.md · agent nghiên cứu `researcher` · agent thi công `strategy-talk-writer` · gate `lint_document` · vòng nghiên cứu: có |
| Kỹ thuật (khóa kho căn cứ) | `take-vs-fact` Gắn nhãn nguồn gốc mệnh đề (take vs fact) · `humanizer-signs-of-ai` Soát dấu hiệu văn máy (Signs of AI writing) |
| Tiêu chuẩn xong | Digest có nguồn tồn tại · khung đã được Giám đốc chốt · mọi luận điểm truy được nguồn · lint máy sạch · bản humanize xong ở trạng thái nháp chờ Giám đốc. |

### write-talk-script

| Ô | Nội dung |
|---|---|
| Việc | Quy trình viết lời dẫn thuyết trình (script) theo từng slide cho bài trình bày của Giám đốc TTCN — nạp deck đã có và quyển thuyết minh, chốt câu chốt từng slide với Giám đốc, viết lời nói theo khuôn chưng từ hai script thật, soát bằng lint và humanizer, xuất bản DOCX để cầm đọc |
| Đầu vào (sản phẩm tiêu thụ) | deck đã dựng (file .pptx hoặc script build pptxgenjs trong pptx-src/ của project) · nguồn chữ và số của deck (quyển thuyết minh, file khung slide, báo cáo tháng) — số trong script chỉ lấy từ đây · bốn thông số Giám đốc chốt: người nghe · thời lượng · xưng hô · thông điệp một câu của cả bài · bảng câu chốt từng slide Giám đốc duyệt (điểm dừng 1) |
| Nguồn tra cứu & công cụ | tra cứu: skills/write-talk-script/references/script-form.md · tra cứu: skills/write-talk-script/templates/talk-script/script.md · gate `lint_document` |
| Kỹ thuật (khóa kho căn cứ) | `conclusion-first` Kết luận trước (Minto Pyramid; BLUF) · `plain-language` Ngôn ngữ dễ hiểu (Plain Language) · `take-vs-fact` Gắn nhãn nguồn gốc mệnh đề (take vs fact) · `humanizer-signs-of-ai` Soát dấu hiệu văn máy (Signs of AI writing) · `vds-slide-blueprint` Khuôn báo cáo chiến lược VDS: mục lục N cột lặp làm trang ngăn phần, tiêu đề là câu kết luận, mỗi cột có câu chốt, tổng kết ba nhịp cơ hội, rủi ro, khuyến nghị, đề xuất đánh số (VDS report blueprint) |
| Tiêu chuẩn xong | Danh sách slide trong script khớp một-một với deck · bảng câu chốt đã được Giám đốc duyệt · mọi con số truy được về slide hoặc nguồn chữ và số · thời lượng ước tính nằm trong mức Giám đốc chốt · lint máy sạch · lời nói đã qua humanizer · bản DOCX sinh từ file `(C)` ở trạng thái nháp chờ Giám đốc. |

### research-technology

| Ô | Nội dung |
|---|---|
| Việc | Quy trình viết bài nghiên cứu về một sản phẩm hoặc một công nghệ — nghiên cứu hỗn hợp nguồn (tài liệu user đưa + máy tự tìm), dàn ý chốt với Giám đốc, bài văn xuôi tiếng Việt chuẩn (C) kèm hình vector vẽ bằng skill diagram-design, sinh kèm bản HTML tự chứa để gửi đi |
| Đầu vào (sản phẩm tiêu thụ) | chủ đề nghiên cứu (một sản phẩm hoặc một công nghệ) · tài liệu user đưa sẵn nếu có (PDF, link, ghi chú) — thiếu thì máy tự tìm toàn bộ · digest có nguồn của agent researcher — đầu ra vòng nghiên cứu · dàn ý Giám đốc chốt (mục + hình dự kiến + độ dài) |
| Nguồn tra cứu & công cụ | tra cứu: skills/research-technology/references/visual-language.md · tra cứu: skills/research-technology/templates/research-article/article.md · agent nghiên cứu `researcher` · agent thi công `research-article-writer` · gate `lint_document` · vòng nghiên cứu: có |
| Kỹ thuật (khóa kho căn cứ) | `take-vs-fact` Gắn nhãn nguồn gốc mệnh đề (take vs fact) · `humanizer-signs-of-ai` Soát dấu hiệu văn máy (Signs of AI writing) |
| Tiêu chuẩn xong | Dàn ý và bản nháp đã qua duyệt (hoặc chế độ chạy thẳng) · lint máy sạch · bài markdown `status: nháp` nằm ở `00 Notes/01 Working/` · file HTML tự chứa mở được khi không có mạng, hình hiển thị đủ (chỉ kiểu chữ được phép đổi) · mọi số liệu truy được về digest. |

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
