# Nguồn và lý lẽ biên dịch track-signals sang AIP

Thư mục này giữ bản gốc và lược đồ mà thân YAML của `SKILL.md` được biên dịch từ đó, theo quy ước AIP (Agent Instruction Protocol, bản v0.3a3).

| File | Vai |
|---|---|
| `procedure.schema.json` | Lược đồ AIP loại procedure, chép nguyên từ kho AIP; `metadata.aip.schemaId` trong SKILL.md trỏ đúng `$id` của file này. |
| `SKILL.prose.md` | Bản văn xuôi của skill trước khi biên dịch. Giữ để đối chiếu đủ nội dung; không còn là bản chạy. |

## Vì sao biên dịch

Đợt A của bản thiết kế "Ba đồ thị cho agent trên máy Giám đốc" (vault, `00 Notes/01 Working/neo4j/`): skill nào có bước chạy script tất định thì để CLI chạy, model không suy lại; mỗi lần chạy ghi vết theo nút để đồ thị ngữ cảnh đọc được nhánh đã đi.

## Nút script và nút phán đoán, phép thử đã áp

Phép thử: bước này đã có lệnh chạy ra cùng kết quả mỗi lần chưa. Có thì là nút script. Chưa, vì phải hiểu nội dung, thì là nút phán đoán.

| Nút | Loại | Lý do |
|---|---|---|
| start-run, end-run | script `../write-document/scripts/skill_run_log.py` | Ghi vết là việc máy, không có phán đoán. |
| compute-window | script `compute_window.py` | Tính mốc `since`, số ngày, trần email, hotlist cũ hay không: toàn số học trên config và state. |
| fetch-email | script `gmail_fetch.py` (có sẵn) | Gọi Gmail API theo tham số, output đã map về Signal. |
| fetch-telegram | phán đoán | Gọi hai script có sẵn của skill telegram-reader, nhưng chọn tin nào thành Signal và gắn `needs_you` phải đọc nội dung. |
| fetch-meeting | phán đoán | Phải đọc file để rút phần quyết định làm excerpt. |
| normalize-signals | phán đoán | Gộp ba nguồn về một mảng Signal; phần cơ học nhưng nguồn telegram và meeting đã là văn bản đã đọc, tách script không bớt việc. |
| carry-over | script `carry_over.py` | Đối chiếu id với `surfaced_ids`, `open_items`, tính tuổi, gắn cờ quá hạn: toàn luật cứng. |
| merge-same-topic | phán đoán | Hai signal có cùng chủ đề không là chuyện hiểu nghĩa. |
| triage | phán đoán | Chấm năm trục cần đọc ontology và hiểu nội dung; bảng tier là hàm của trục nhưng đầu vào của hàm là phán đoán. |
| enrich | phán đoán | Soi vault, nối Chess Move, pattern của Giám đốc. |
| summarize | phán đoán | Viết cho Giám đốc đọc. |
| write-output | script `write_output.py` | Ghi file theo luật nối thêm, cập nhật state theo luật cố định. |

Không script hóa bảng tier dù nó là hàm cố định, vì đầu vào của hàm (needs_you, urgency, rag) là phán đoán; tách ra chỉ thêm một lần trao đổi JSON mà không bớt chỗ sai. Ghi ở đây để lần sau không hỏi lại.

## Phân loại nội dung bản gốc

Đi từng mục của `SKILL.prose.md`:

| Nội dung gốc | Xếp loại | Về đâu |
|---|---|---|
| Mở đầu, mục đích radar | Mapped | `purpose` |
| Schema Signal chung | Mapped | `references/connectors.md` |
| Stage 1 từng nguồn, cửa sổ quét | Mapped | `compute_window.py` (cửa sổ, trần) + `references/connectors.md` (lệnh từng nguồn) |
| Stage 2 cross-run carry-over | Mapped | `carry_over.py` |
| Stage 2 gộp cùng chủ đề, cảnh báo lặp, cập nhật đáng kể | Mapped | `references/triage-and-enrich.md` mục gộp |
| Stage 3 năm trục và bảng tier | Mapped | `references/triage-and-enrich.md` mục chấm tier |
| Stage 4 enrich hai chiều | Mapped | `references/triage-and-enrich.md` mục làm giàu |
| Stage 5 nguyên tắc trình bày và khuôn | Mapped | `templates/brief-template.md` |
| Stage 6 ghi file, state, báo lại | Mapped | `write_output.py` + nút end-run |
| Bảng "File kèm trong skill" | Mapped | `integrations` và mục dưới |
| Mục "Mở rộng" | Mapped | `integrations` (thêm nguồn, đổi lăng kính, push) |
| Frontmatter `type`, `status`, `inputs`, `nap_bat_buoc` | Giữ nguyên | Harness đọc các khóa này (bản đồ quy trình, máy chấm); AIP không cấm khóa gốc ngoài danh sách. |

Không có mục nào bị bỏ có chủ ý.

## File kèm trong skill (ngoài source)

| File | Vai |
|---|---|
| `config.yaml` | Tham số điều khiển: nguồn nào bật, ngưỡng, đường ghi brief. `compute_window.py` đọc, các nút sau không đọc lại. |
| `scripts/run.sh` | Điểm vào chạy tự động: gọi `claude -p` không tương tác, kéo Gmail trước rồi thực thi skill. File mà lịch launchd gọi. |
| `com.qnos.track-signals.plist` | Định nghĩa lịch launchd, trỏ vào `scripts/run.sh`. Bản đã cài nằm ở `~/Library/LaunchAgents/`. |
| `scripts/setup.sh` | Dựng `.venv` riêng của skill và kiểm thư viện. Chạy một lần khi đổi máy hoặc đổi bản Python. |
| `scripts/gmail_auth.py` | Lấy và làm mới refresh token Gmail; hướng dẫn cấp quyền ở `SETUP-gmail.md`. |
| `scripts/gmail_fetch.py` | Kéo thư theo cửa sổ, và kéo full thread khi nút enrich cần. |
| `scripts/rank_my_groups.py` | Xếp hạng nhóm Telegram theo mức tham gia của anh, dựng hotlist trong state. |
| `../write-document/scripts/skill_run_log.py` | Ghi vết lần chạy theo nút vào `traces/skill-runs.jsonl` của qnos-harness. |
| `scripts/compute_window.py` | Tính cửa sổ quét và dịch config thành tham số chạy (JSON). |
| `scripts/carry_over.py` | Đối chiếu signal với state các lần trước. |
| `scripts/write_output.py` | Ghi brief vào vault, cập nhật state. |

Thư mục `.venv/` và các file `*.log` là rác chạy máy, không phát hành và không commit. Bộ đề máy cho bốn script mới: `evals/deterministic/test_signal_brief_scripts.py`.

## Kiểm thử chức năng

Chưa chạy với agent mới trên dữ liệu thật, vì một lần chạy thật ghi brief vào vault và đổi state (có tác dụng phụ ngoài sandbox). Bốn script mới có bộ đề máy. Lần chạy thật đầu tiên theo lịch launchd sẽ là phép thử chức năng; đọc `last-run.log` và `traces/skill-runs.jsonl` sau lần đó.
