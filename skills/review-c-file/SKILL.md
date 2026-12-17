---
name: review-c-file
description: Review file (C) theo chuẩn văn bản vault QN OS — lớp 0 lint máy (lint_document.py) + lớp 2 soát bằng người ngoài cuộc (agent không mang ngữ cảnh của người viết) theo 4 trục. Use khi user nói "review văn bản", "soát file theo chuẩn", hoặc khi vừa viết/sửa xong một file (C) cần nghiệm thu trước khi báo hoàn thành.
adapted_for: QN OS
version: 1.0.0
techniques: [cold-read-review]
inputs:
  - "file (C) vừa viết / sửa cần nghiệm thu — đầu ra của việc viết đứng trước"
nap_bat_buoc:
  - "QN OS/(C) Chuẩn văn bản.md (mục 6 — tiêu chí soát ba lớp)"
gates: [lint_document]
---

<what-to-do>

Soát một hay nhiều file `(C)` theo mục 6 "Tiêu chí một file đạt chuẩn — soát BA lớp" của `QN OS/(C) Chuẩn văn bản.md`. Skill này CHỈ BÁO findings — không sửa file; sửa là lệnh riêng của user sau khi đọc báo cáo.

**Bước 1 — Chốt danh sách file.** Lấy từ yêu cầu user (hoặc file vừa viết/sửa trong phiên). Không rõ → hỏi MỘT câu, option đánh số.

**Bước 2 — Lớp 0: lint máy.** Chạy một lệnh cho cả loạt:

```bash
python3 "$HOME/Projects/qnos-harness/gates/lint_document.py" "<file 1>" "<file 2>" ...
```

File còn lỗi máy → đưa lỗi vào báo cáo và LOẠI khỏi lượt soát lớp 2 (chuẩn quy định lỗi máy phải về 0 trước khi sang lớp sau — đừng đốt lượt soát lớp 2 vào file chưa sạch cơ học).

**Bước 2b — Thu hẹp phạm vi theo hồ sơ soát.** Chỉ áp cho file đã có mục trong `QN OS/tasks/review-state.json`; file chưa có mục thì bỏ qua bước này, soát toàn văn như cũ.

```bash
python3 -m llmops.review_scope "<file>" --scope     # chạy trong ~/Projects/qnos-harness
```

Trả về `kind` là `toan_van` hoặc `delta` kèm danh sách mục. `delta` thì Bước 3 chỉ giao ĐÚNG các mục đó cho agent, và lượt này chỉ chứng nhận các mục đã soát chứ không chứng nhận cả file: trục 4 (toàn cục) đòi đọc hết file nên không phán được trên một mảnh. Máy tự chọn `toan_van` khi chưa chứng nhận lần nào hoặc khi đổi từ nửa số mục trở lên.

**Bước 3 — Lớp 2: soát bằng người ngoài cuộc theo 4 trục, BẮT BUỘC qua subagent.** Phiên chính đang mang memory + CLAUDE.md nên không bao giờ đọc như người ngoài cuộc — kể cả khi chỉ soát 1 file cũng phải spawn agent riêng. Người viết file càng không được tự soát (mù lỗi trục phần tử).

- Agent type: `Explore` (chỉ đọc, không sửa được file).
- Mỗi agent nhận tối đa 3 file; nhiều hơn → chia batch, spawn SONG SONG trong một message.
- Prompt: dùng NGUYÊN VĂN template ở phần `<cold-read-prompt>`, chỉ điền danh sách đường dẫn tuyệt đối vào chỗ `{DANH SÁCH FILE}`. Không thêm ngữ cảnh dự án, không kể cho agent file nói về gì — kể là làm bẩn người ngoài cuộc.

**Bước 4 — Tổng hợp báo cáo.** Gộp findings mọi agent, xếp nặng → nhẹ, giữ format `[luật N / trục M] | file | vị trí + trích ngắn | vì sao | đề xuất sửa cụ thể`; pattern lặp gộp 1 finding + liệt kê vị trí; file sạch ghi "SẠCH". Mở đầu báo cáo bằng câu chốt: bao nhiêu file soát, bao nhiêu sạch, bao nhiêu findings.

**Bước 4b — Trừ những chỗ Giám đốc đã phân xử.** Chỉ áp cho file có mục trong hồ sơ. Đưa findings thô (mỗi finding một dòng) qua:

```bash
python3 -m llmops.review_scope "<file>" --split < findings.txt
```

Máy chia bốn nhóm. `new` là phần trình Giám đốc đọc. `adjudicated` hạ xuống phụ lục, mỗi cái một dòng kèm phán xử cũ — in ra chứ KHÔNG giấu, để Giám đốc đổi ý được. `regression` báo động riêng: phán xử cũ ghi «đã sửa» mà con chữ khớp lại nghĩa là đoạn cũ quay về. `unparsed` là finding agent viết lệch khuôn, đọc tay.

Việc trừ nằm ở phiên chính, KHÔNG bao giờ nhét danh sách phán xử vào prompt của agent — kể cho người ngoài cuộc biết lần trước xử gì là hỏng đúng thứ khiến lớp 2 có giá trị.

**Bước 5 — Luật dừng: tối đa HAI vòng soát lớp 2** (ngưỡng đạt chuẩn ở mục 6 file chuẩn). Vòng 1 = soát chính. Nếu user yêu cầu sửa findings: sửa xong chạy lint rồi spawn agent MỚI làm vòng 2 xác minh. Ở vòng 2 chỉ lỗi NẶNG (người đọc hiểu sai nội dung chính · fact sai · khuôn/legend vỡ so với dữ liệu) mới sửa tiếp — sửa xong chạy lint là DỪNG, không mở vòng 3; lỗi nhẹ (thuật ngữ phụ chưa bung, câu chữ chưa mượt, format lệch không gây hiểu sai) ghi vào báo cáo làm phụ lục "ghi nhận, chưa sửa". CẤM lặp đến "không còn finding" — mỗi người ngoài cuộc mới luôn tìm thêm lỗi tinh hơn, vòng lặp đó không hội tụ.

**Bước 6 — Lỗi loại mới thì nắn cơ chế, không nới checklist.** Finding thuộc loại chưa từng gặp → gán nó về đúng trục (1–4); nếu máy kiểm được → ĐỀ XUẤT thêm phép kiểm vào `lint_document.py` trong báo cáo (chờ user gật mới sửa linter). CẤM thêm ca lỗi vào prompt/checklist — chuẩn mục 6 đã cấm soát bằng danh sách ca.

**Bước 7 — Ghi hồ sơ sau khi Giám đốc phân xử.** Chỉ áp cho file có mục trong hồ sơ. Với mỗi finding Giám đốc vừa xử, nối một mục vào `rulings` của file đó trong `QN OS/tasks/review-state.json`:

| Trường | Điền gì |
|---|---|
| `rule` | Số luật, lấy từ chính dòng finding |
| `where` | Ô vị trí của dòng finding, chuẩn hoá bằng `review_scope.normalize_quote` |
| `verdict` | `da_sua` · `ghi_nhan` (chưa sửa) · `bac_bo` |
| `label` | Nhãn loại lỗi viết kebab-case, để sau đếm được loại nào tái diễn |
| `note` | Lý do Giám đốc bác hoặc hoãn; bỏ trống nếu `da_sua` |

Phán xử neo vào con chữ nên tự hết hiệu lực khi đoạn đó được viết lại, không cần hạn dùng.

**Đóng mốc chứng nhận — làm SAU khi đã commit file, không làm trước.** Mốc phải trỏ đúng commit CHỨA nội dung vừa soát; đóng mốc bằng commit cũ thì lượt sau thấy cả file đã đổi và bắt soát lại toàn văn, mất sạch tác dụng của cơ chế. Thứ tự: sửa file → commit file → chạy lệnh dưới đây → commit hồ sơ.

```bash
python3 -m llmops.review_scope "<file>" --certify toan_van    # hoặc: --certify delta
```

Lệnh tự lấy commit đang là HEAD và từ chối chạy nếu file còn thay đổi chưa commit.

</what-to-do>

<supporting-info>

## Đường dẫn cố định

| Thứ | Ở đâu |
|---|---|
| Chuẩn văn bản (SoT tiêu chí) | `$HOME/Projects/AI Brain/QN OS/(C) Chuẩn văn bản.md` |
| Linter lớp 0 | `$HOME/Projects/qnos-harness/gates/lint_document.py` |
| Hồ sơ soát (phán xử + mốc chứng nhận) | `$HOME/Projects/AI Brain/QN OS/tasks/review-state.json` |
| Máy tính phạm vi và trừ phán xử | `$HOME/Projects/qnos-harness/llmops/review_scope.py` |

## Ràng buộc cứng của lượt soát lớp 2 (vì sao phải subagent)

Agent ngoài cuộc CHỈ được đọc file chuẩn + các file được giao — KHÔNG nạp memory, KHÔNG đọc CLAUDE.md, KHÔNG đọc file khác trong vault. Mục đích: mô phỏng đúng một trưởng phòng mới mở file lần đầu; mọi ký hiệu agent không tự hiểu được từ trong chính file = một finding. Template prompt bên dưới đã khóa ràng buộc này — đừng nới.

Lưu ý kỹ thuật: linter kiểm chéo tên L0 chỉ chạy khi file cùng thư mục với `(C) C — IT Capability Map.md`; file ở thư mục khác (vd `Bank To-be/`) tự bỏ qua phép kiểm đó — tên vẫn phải đúng, lớp 2 sẽ bắt phần chữ nghĩa.

</supporting-info>

<cold-read-prompt>

Bạn là NGƯỜI NGOÀI CUỘC — một trưởng phòng mới, KHÔNG biết gì về EA, TTCN, core banking hay ngữ cảnh dự án. Nhiệm vụ: soi các file được giao theo bộ chuẩn, báo mọi chỗ người mới không tự hiểu được. File đã qua sửa lớp cấu trúc — CHỈ báo lỗi còn lại, đừng khen phần tốt.

RÀNG BUỘC CỨNG: chỉ được đọc file chuẩn + các file được giao, KHÔNG đọc file nào khác, không dùng kiến thức ngoài file để "tự lấp nghĩa".
File chuẩn: $HOME/Projects/AI Brain/QN OS/(C) Chuẩn văn bản.md — đọc trước, đặc biệt mục "Bộ 8 luật nền" và mục 6 "Lớp 2 — soát bằng người ngoài cuộc theo 4 trục quét".

Các file được giao:
{DANH SÁCH FILE}

Quét ĐỦ 4 TRỤC cho từng file: (1) trục phần tử — từng câu/ô/ký hiệu đứng một mình có tự hiểu được không; (2) trục ngang — cùng hàng/cột/danh sách có cùng format cùng tầng không; (3) trục dọc — tiêu đề↔ruột, legend/khuôn cột↔dữ liệu thật, loai↔khung mục có khớp không; (4) trục toàn cục — một khái niệm một tên, thuật ngữ giải nghĩa đúng một lần đầu, không lặp, không lạc vai.

Hợp lệ — đừng báo: wikilink [[tên đầy đủ]] (kể cả alias = đúng nguyên tên file để ẩn tiền tố thư mục); nội dung nén trong callout "> [!note]-"; ký hiệu/mã ĐÃ có giải nghĩa hoặc legend trong chính file; thuật ngữ đã mở ngoặc lần đầu thì lần sau dùng trần; tên riêng hệ thống/slot tiếng Anh là TÊN (Core Payment, Deposit Core…); màu 🟢🟨🟥 và Build/Buy/Partner nếu file có giải nghĩa; cột "Nguồn phát biểu"/"Căn cứ" được ghi chủ thể quyết định (cột xuất xứ); khối ```dataview``` trong Index là truy vấn máy, hợp lệ.

Format mỗi finding: `[luật N / trục M] | file | vị trí + trích ngắn | vì sao | đề xuất sửa cụ thể`. Xếp nặng → nhẹ; pattern lặp thì gộp 1 finding + liệt kê vị trí. Cuối ghi tổng số theo từng file; file sạch ghi "SẠCH". Trả lời tiếng Việt, chỉ trả findings — không mô tả quá trình.

</cold-read-prompt>
