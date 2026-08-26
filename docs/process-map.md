# Bản đồ quy trình làm việc — sinh máy từ khai báo skill

**File này là gì:** bản chiếu 5 ô (việc · đầu vào · công cụ · kỹ thuật · tiêu chuẩn xong) của mọi skill trong harness, sinh máy theo khuôn vùng kiến thức BABOK v3 (khóa kho `babok-knowledge-area`). **Dùng khi nào:** cần nhìn toàn cảnh làm việc gì thì nạp gì, dùng công cụ nào, đạt chuẩn khi nào. **Đứng đâu:** bản gốc khai báo sống trong repo qnos-harness (frontmatter SKILL.md + manifests/skill-foundations.json); file này chỉ là bản chiếu, sửa skill rồi chạy `python3 tools/gen_process_map.py`, không sửa tay đây.

## Skill nhà (hợp đồng trong frontmatter)

### edit-ea-artifact

| Ô | Nội dung |
|---|---|
| Việc | Quy trình sửa / viết một artifact EA của TTCN (thư mục "QN OS/07 EA Artifacts/") theo đúng chuẩn — nạp đúng nguồn trước khi viết, viết theo chuẩn văn bản, để hàng rào lint soát |
| Đầu vào (sản phẩm tiêu thụ) | artifact EA đích trong 07 EA Artifacts + yêu cầu sửa của Giám đốc |
| Nguồn tra cứu & công cụ | tra cứu: QN OS/.claude/rules/area-07-ea-artifacts.md (luật vùng khai các nguồn phải tra) · gate `lint_document` |
| Kỹ thuật (khóa kho căn cứ) | `togaf` Khung kiến trúc TOGAF (The Open Group Architecture Framework) |
| Tiêu chuẩn xong | Lint máy sạch · khung đã được Giám đốc chốt (nếu đổi cấu trúc) · không còn tên/mã viết từ trí nhớ. |

### image-to-slides

| Ô | Nội dung |
|---|---|
| Việc | Tái tạo slide/sơ đồ từ một ảnh (screenshot, infographic, sơ đồ kiến trúc) thành slide PPTX editable — chữ thành text box, khung/pill thành shape, hình minh họa cắt rời từng ảnh đặt đúng tọa độ gốc |
| Đầu vào (sản phẩm tiêu thụ) | ảnh gốc user gửi, hoặc link Canva để script chụp · deck PPTX đích nếu chèn vào deck có sẵn |
| Nguồn tra cứu & công cụ | tra cứu: scripts/pptx_kit.py trong skill (bộ đồ nghề lưới tọa độ · cắt hình · dựng shape và text box) |
| Kỹ thuật (khóa kho căn cứ) | — (skill thuần công cụ, không viện khung) |
| Tiêu chuẩn xong | — |

### review-document

| Ô | Nội dung |
|---|---|
| Việc | Review file (C) theo chuẩn văn bản vault QN OS — lớp 0 lint máy (lint_document.py) + lớp 2 đọc lạnh 4 trục bằng agent tách ngữ cảnh |
| Đầu vào (sản phẩm tiêu thụ) | file (C) vừa viết / sửa cần nghiệm thu — đầu ra của việc viết đứng trước |
| Nguồn tra cứu & công cụ | tra cứu: QN OS/(C) Chuẩn văn bản.md (mục 6 — tiêu chí soát ba lớp) · gate `lint_document` |
| Kỹ thuật (khóa kho căn cứ) | `cold-read-review` Soát bằng phiên đọc lạnh tách ngữ cảnh (cold read review) |
| Tiêu chuẩn xong | — |

### run-workflow

| Ô | Nội dung |
|---|---|
| Việc | Engine chạy chuỗi skill theo định nghĩa YAML trong workflows/ - mỗi step gọi đúng 1 skill, tuần tự, có luật dừng/tiếp khi lỗi |
| Đầu vào (sản phẩm tiêu thụ) | tên workflow hoặc trigger phrase user nói |
| Nguồn tra cứu & công cụ | tra cứu: workflows/*.yaml trong skill (định nghĩa chuỗi step) |
| Kỹ thuật (khóa kho căn cứ) | — (skill thuần công cụ, không viện khung) |
| Tiêu chuẩn xong | — |

### signal-brief

| Ô | Nội dung |
|---|---|
| Việc | Port pipeline Horizon (Fetch → Dedup → Score → Enrich → Summarize → Output) cho Giám đốc TTCN. Quét Email/Telegram/Jira/Meeting note → chỉ nổi cái cần Giám đốc → ghi brief markdown vào vault. Skill này CHỈ sinh brief + cập nhật state; sync Action Items là skill sync-action-items. Thường chạy như step 1 của workflow signal-daily (trigger "signal brief", "quét signal", "brief hôm nay" — xem run-workflow), hoặc theo lịch. |
| Đầu vào (sản phẩm tiêu thụ) | nguồn sống: Email · Telegram · Jira · meeting note trong vault · .state.json của skill (dedup + open_items kỳ trước) |
| Nguồn tra cứu & công cụ | tra cứu: scripts + cấu hình nguồn trong skill (pipeline Fetch → Dedup → Score → Enrich → Summarize → Output) |
| Kỹ thuật (khóa kho căn cứ) | — (skill thuần công cụ, không viện khung) |
| Tiêu chuẩn xong | — |

### sync-action-items

| Ô | Nội dung |
|---|---|
| Việc | Sync 2 chiều giữa state của signal-brief (.state.json open_items) và block ⚡ trong "03 Projects/Quản lý TTCN/Action Items — All.md". Chiều xuống - render open_items thành checkbox Tasks; chiều lên - user tick ✅ thì đánh resolved trong state |
| Đầu vào (sản phẩm tiêu thụ) | open_items trong .state.json của signal-brief — đầu ra step 1 workflow signal-daily · 03 Projects/Quản lý TTCN/Action Items — All.md (block đích hai chiều) |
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

### write-tech-research

| Ô | Nội dung |
|---|---|
| Việc | Quy trình viết bài nghiên cứu về một sản phẩm hoặc một công nghệ — nghiên cứu hỗn hợp nguồn (tài liệu user đưa + máy tự tìm), dàn ý chốt với Giám đốc, bài văn xuôi tiếng Việt chuẩn (C) kèm hình vector, sinh kèm bản HTML tự chứa để gửi đi |
| Đầu vào (sản phẩm tiêu thụ) | chủ đề nghiên cứu (một sản phẩm hoặc một công nghệ) · tài liệu user đưa sẵn nếu có (PDF, link, ghi chú) — thiếu thì máy tự tìm toàn bộ · digest có nguồn của agent researcher — đầu ra vòng nghiên cứu · dàn ý Giám đốc chốt (mục + hình dự kiến + độ dài) |
| Nguồn tra cứu & công cụ | tra cứu: skills/write-tech-research/references/visual-language.md · tra cứu: skills/write-tech-research/templates/research-article/article.md · agent nghiên cứu `researcher` · agent thi công `research-article-writer` · gate `lint_document` · vòng nghiên cứu: có |
| Kỹ thuật (khóa kho căn cứ) | `take-vs-fact` Gắn nhãn nguồn gốc mệnh đề (take vs fact) · `humanizer-signs-of-ai` Soát dấu hiệu văn máy (Signs of AI writing) |
| Tiêu chuẩn xong | Dàn ý và bản nháp đã qua duyệt (hoặc chế độ chạy thẳng) · lint máy sạch · bài markdown `status: nháp` nằm ở `00 Notes/01 Working/` · file HTML tự chứa mở được offline, hình hiển thị đủ · mọi số liệu truy được về digest. |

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
