# Cơ chế ba đồ thị

Harness dùng ba đồ thị để việc của agent dự đoán được, quản trị được và mang đi được. Cả ba nằm trong một database Neo4j trên máy, và Neo4j chỉ là bản chiếu: xóa đi rồi nạp lại từ nguồn thì ra y hệt. Căn cứ: khóa `aip-skill-graph` và `cqrs-read-model` trong kho căn cứ của vault.

## Ba đồ thị

| Đồ thị | Chứa gì | Nguồn sự thật | Trạng thái |
|---|---|---|---|
| Thực thi | Skill dưới dạng nút và cạnh; từng lần chạy qua các nút | Khối YAML trong `skills/<tên>/SKILL.md`; file vết `traces/skill-runs.jsonl` | Đã dựng cho các skill khai `metadata.aip.schemaId` |
| Ngữ cảnh | Bộ nhớ của agent: lượt đã làm, file đã ghi, bài học, hồ sơ văn bản | `traces/turn-traces.jsonl`; kho bài học; thư mục hồ sơ của từng văn bản | Mới có phần skill và lần chạy; phần lượt, bài học và hồ sơ văn bản chưa nạp |
| Tri thức | Dữ liệu nghiệp vụ dạng thực thể và quan hệ | Ontology và nguồn dữ liệu của vault | Đã dựng, do script của vault nạp |

## Ba lợi ích và phép đo

| Lợi ích | Cơ chế | Phép đo |
|---|---|---|
| Dự đoán được | Bước đã có script thì script chạy, model không làm lại; bước rẽ nhánh khai kiểu đầu vào và đầu ra; bộ kiểm lược đồ chặn skill sai từ lúc viết | Nhiều lần chạy cùng một skill đi cùng chuỗi nút |
| Quản trị được | Mỗi lần chạy ghi thành chuỗi nút kèm trạng thái và nhánh đã đi | Câu hỏi "nhánh nào chưa bao giờ đi", "lượt nào ghi file này" trả lời được bằng một câu Cypher |
| Mang đi được | Skill là thư mục trong git; đồ thị trong Neo4j chỉ là bản chiếu | Xóa đồ thị rồi nạp lại ra cùng số node |

## Bốn lớp theo chiều dữ liệu chảy

```
Lớp 1  NƠI GHI: người và script sửa, git giữ lịch sử
       vault: ontology, dữ liệu nghiệp vụ, hồ sơ văn bản
       kho này: SKILL.md, vết lượt, vết lần chạy skill
       kho bài học ngoài git
Lớp 2  SCRIPT NẠP: chỉ script được ghi Neo4j
Lớp 3  NEO4J: một database, ba vùng nhãn
       vùng schema · vùng bản chiếu · vùng Memory*
Lớp 4  CỬA ĐỌC: MCP chỉ đọc, script hỏi Cypher
```

Bốn luật giữ ranh giới:

1. Không có đường nào từ agent ghi thẳng vào Neo4j. Agent muốn ghi nhớ thì ghi vào sổ bài học hoặc để vết ghi tự nhiên; script nạp đưa vào đồ thị.
2. Nhãn của vùng bộ nhớ bắt buộc mang tiền tố `Memory`. Không ghi thuộc tính lên node của vùng bản chiếu.
3. Cạnh từ vùng `Memory` sang vùng bản chiếu chỉ dùng kiểu `TOUCHED`; cấm chiều ngược. Node bản chiếu không tồn tại thì không dựng cạnh, không tạo node giả.
4. Mỗi script nạp chỉ xóa node mang nhãn của mình có mã lượt nạp cũ, nên nạp lại một vùng không phá vùng khác.

Mọi skill phải chạy được khi Neo4j tắt: nút hỏi đồ thị không có trả lời thì trả danh sách rỗng và đi tiếp.

## Đồ thị thực thi

Skill giữ thư mục chuẩn Agent Skills; thân `SKILL.md` là một khối YAML mô tả đồ thị theo AIP (Agent Instruction Protocol, bản v0.3a3), kiểm bằng lược đồ JSON ở `skills/<tên>/source/procedure.schema.json`.

Hai loại nút phân biệt bằng một phép thử: bước này đã có lệnh chạy ra cùng kết quả mỗi lần chưa. Có thì là nút script, model không tự làm lại. Chưa thì là nút phán đoán, model làm, nhưng đầu ra phải đúng kiểu đã khai để nút sau nhận được. Bước chờ Giám đốc trả lời là điểm dừng.

Runtime vẫn là Claude Code. Mỗi lần chạy ghi vào `traces/skill-runs.jsonl` theo sự kiện, mỗi sự kiện một dòng mang chung mã lần chạy: một dòng mở, mỗi nút một dòng (trạng thái, nhánh, thời điểm), một dòng đóng. Script ghi vết là `skill_run_log.py` trong thư mục `scripts/` của skill. Hook `load_step_foundations` đọc vết này để đưa phép thử của căn cứ vào ngữ cảnh đúng lúc nút kế tiếp cần.

Nhãn trong Neo4j: `MemorySkill`, `MemorySkillNode` (cạnh `HAS_NODE`, `EDGE`), `MemoryRun`, `MemoryStep` (cạnh `OF_SKILL`, `FIRST_STEP`, `NEXT`, `AT_NODE`).

## Đồ thị ngữ cảnh, phần đã thiết kế mà chưa dựng

Vết lượt và kho bài học chiếu vào Neo4j thành bốn nhãn, do một script nạp chạy trong ca đêm ngay sau bước gom vết:

| Nhãn | Nguồn | Cạnh |
|---|---|---|
| `MemorySession` | Vết lượt, trường phiên | Là đích của `IN_SESSION` |
| `MemoryTurn` | Mỗi dòng vết lượt | `IN_SESSION` tới MemorySession; `NEXT` tới lượt sau; `WROTE` tới MemoryFile; `USED_SKILL` tới MemorySkill; `TOUCHED` tới node bản chiếu |
| `MemoryFile` | File lượt đã ghi | Không phát cạnh |
| `MemoryLesson` | Mỗi dòng kho bài học | `DERIVED_FROM` tới lượt sinh ra bài; `INJECTED_IN` tới lượt được nạp bài |

Cạnh `TOUCHED` dựng bằng quy tắc máy, không bằng model: quét mã và tên của thực thể nghiệp vụ trong câu lệnh và trong đường dẫn file đã ghi.

Kho bài học giữ vai nguồn sự thật về bài học; đồ thị chỉ chiếu lại. Vì vậy harness không dùng thư viện bộ nhớ ngoài cho phép agent ghi thẳng vào Neo4j. Cái giá: chưa có tìm theo nghĩa bằng vector.

Hồ sơ văn bản của skill `write-document` chiếu thành bảy nhãn riêng, thiết kế ở `skills/write-document/source/README.md`.

## Chỗ lệch đang có

Các script nạp và script sinh hình đồ thị skill hiện nằm trong thư mục ghi chép của vault, chưa nằm trong kho này.
