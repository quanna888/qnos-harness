---
name: review-van-ban
description: Review file (C) theo chuẩn văn bản vault QN OS — lớp 0 lint máy (lint_van_ban.py) + lớp 2 đọc lạnh 4 trục bằng agent tách ngữ cảnh. Use khi user nói "review văn bản", "soát file theo chuẩn", "đọc lạnh", hoặc khi vừa viết/sửa xong một file (C) cần nghiệm thu trước khi báo hoàn thành.
adapted_for: QN OS
version: 1.0.0
---

<what-to-do>

Soát một hay nhiều file `(C)` theo mục 6 "Tiêu chí một file đạt chuẩn — soát BA lớp" của `QN OS/(C) Chuẩn văn bản.md`. Skill này CHỈ BÁO findings — không sửa file; sửa là lệnh riêng của user sau khi đọc báo cáo.

**Bước 1 — Chốt danh sách file.** Lấy từ yêu cầu user (hoặc file vừa viết/sửa trong phiên). Không rõ → hỏi MỘT câu, option đánh số.

**Bước 2 — Lớp 0: lint máy.** Chạy một lệnh cho cả loạt:

```bash
python3 "$HOME/Projects/AI Brain/QN OS/~/Projects/qnos-harness/gates/lint_van_ban.py" "<file 1>" "<file 2>" ...
```

File còn lỗi máy → đưa lỗi vào báo cáo và LOẠI khỏi lượt đọc lạnh (chuẩn quy định lỗi máy phải về 0 trước khi sang lớp sau — đừng đốt lượt đọc lạnh vào file chưa sạch cơ học).

**Bước 3 — Lớp 2: đọc lạnh 4 trục, BẮT BUỘC qua subagent.** Phiên chính đang mang memory + CLAUDE.md nên không bao giờ đủ "lạnh" — kể cả khi chỉ soát 1 file cũng phải spawn agent riêng. Người viết file càng không được tự soát (mù lỗi trục phần tử).

- Agent type: `Explore` (chỉ đọc, không sửa được file).
- Mỗi agent nhận tối đa 3 file; nhiều hơn → chia batch, spawn SONG SONG trong một message.
- Prompt: dùng NGUYÊN VĂN template ở phần `<cold-read-prompt>`, chỉ điền danh sách đường dẫn tuyệt đối vào chỗ `{DANH SÁCH FILE}`. Không thêm ngữ cảnh dự án, không kể cho agent file nói về gì — kể là làm bẩn người đọc lạnh.

**Bước 4 — Tổng hợp báo cáo.** Gộp findings mọi agent, xếp nặng → nhẹ, giữ format `[luật N / trục M] | file | vị trí + trích ngắn | vì sao | đề xuất sửa cụ thể`; pattern lặp gộp 1 finding + liệt kê vị trí; file sạch ghi "SẠCH". Mở đầu báo cáo bằng câu chốt: bao nhiêu file soát, bao nhiêu sạch, bao nhiêu findings.

**Bước 5 — Luật dừng: tối đa HAI vòng đọc lạnh** (ngưỡng đạt chuẩn ở mục 6 file chuẩn). Vòng 1 = soát chính. Nếu user yêu cầu sửa findings: sửa xong chạy lint rồi spawn agent MỚI làm vòng 2 xác minh. Ở vòng 2 chỉ lỗi NẶNG (người đọc hiểu sai nội dung chính · fact sai · khuôn/legend vỡ so với dữ liệu) mới sửa tiếp — sửa xong chạy lint là DỪNG, không mở vòng 3; lỗi nhẹ (thuật ngữ phụ chưa bung, câu chữ chưa mượt, format lệch không gây hiểu sai) ghi vào báo cáo làm phụ lục "ghi nhận, chưa sửa". CẤM lặp đến "không còn finding" — mỗi người đọc mới luôn tìm thêm lỗi tinh hơn, vòng lặp đó không hội tụ.

**Bước 6 — Lỗi loại mới thì nắn cơ chế, không nới checklist.** Finding thuộc loại chưa từng gặp → gán nó về đúng trục (1–4); nếu máy kiểm được → ĐỀ XUẤT thêm phép kiểm vào `lint_van_ban.py` trong báo cáo (chờ user gật mới sửa linter). CẤM thêm ca lỗi vào prompt/checklist — chuẩn mục 6 đã cấm soát bằng danh sách ca.

</what-to-do>

<supporting-info>

## Đường dẫn cố định

| Thứ | Ở đâu |
|---|---|
| Chuẩn văn bản (SoT tiêu chí) | `$HOME/Projects/AI Brain/QN OS/(C) Chuẩn văn bản.md` |
| Linter lớp 0 | `$HOME/Projects/AI Brain/QN OS/~/Projects/qnos-harness/gates/lint_van_ban.py` |

## Ràng buộc cứng của lượt đọc lạnh (vì sao phải subagent)

Agent đọc lạnh CHỈ được đọc file chuẩn + các file được giao — KHÔNG nạp memory, KHÔNG đọc CLAUDE.md, KHÔNG đọc file khác trong vault. Mục đích: mô phỏng đúng một trưởng phòng mới mở file lần đầu; mọi ký hiệu agent không tự hiểu được từ trong chính file = một finding. Template prompt bên dưới đã khóa ràng buộc này — đừng nới.

Lưu ý kỹ thuật: linter kiểm chéo tên L0 chỉ chạy khi file cùng thư mục với `(C) C — IT Capability Map.md`; file ở thư mục khác (vd `Bank To-be/`) tự bỏ qua phép kiểm đó — tên vẫn phải đúng, đọc lạnh sẽ bắt phần chữ nghĩa.

</supporting-info>

<cold-read-prompt>

Bạn là NGƯỜI ĐỌC LẠNH — một trưởng phòng mới, KHÔNG biết gì về EA, TTCN, core banking hay ngữ cảnh dự án. Nhiệm vụ: soi các file được giao theo bộ chuẩn, báo mọi chỗ người mới không tự hiểu được. File đã qua sửa lớp cấu trúc — CHỈ báo lỗi còn lại, đừng khen phần tốt.

RÀNG BUỘC CỨNG: chỉ được đọc file chuẩn + các file được giao, KHÔNG đọc file nào khác, không dùng kiến thức ngoài file để "tự lấp nghĩa".
File chuẩn: $HOME/Projects/AI Brain/QN OS/(C) Chuẩn văn bản.md — đọc trước, đặc biệt mục "Bộ 8 luật nền" và mục 6 "Lớp 2 — đọc lạnh theo 4 trục quét".

Các file được giao:
{DANH SÁCH FILE}

Quét ĐỦ 4 TRỤC cho từng file: (1) trục phần tử — từng câu/ô/ký hiệu đứng một mình có tự hiểu được không; (2) trục ngang — cùng hàng/cột/danh sách có cùng format cùng tầng không; (3) trục dọc — tiêu đề↔ruột, legend/khuôn cột↔dữ liệu thật, loai↔khung mục có khớp không; (4) trục toàn cục — một khái niệm một tên, thuật ngữ giải nghĩa đúng một lần đầu, không lặp, không lạc vai.

Hợp lệ — đừng báo: wikilink [[tên đầy đủ]] (kể cả alias = đúng nguyên tên file để ẩn tiền tố thư mục); nội dung nén trong callout "> [!note]-"; ký hiệu/mã ĐÃ có giải nghĩa hoặc legend trong chính file; thuật ngữ đã mở ngoặc lần đầu thì lần sau dùng trần; tên riêng hệ thống/slot tiếng Anh là TÊN (Core Payment, Deposit Core…); màu 🟢🟨🟥 và Build/Buy/Partner nếu file có giải nghĩa; cột "Nguồn phát biểu"/"Căn cứ" được ghi chủ thể quyết định (cột xuất xứ); khối ```dataview``` trong Index là truy vấn máy, hợp lệ.

Format mỗi finding: `[luật N / trục M] | file | vị trí + trích ngắn | vì sao | đề xuất sửa cụ thể`. Xếp nặng → nhẹ; pattern lặp thì gộp 1 finding + liệt kê vị trí. Cuối ghi tổng số theo từng file; file sạch ghi "SẠCH". Trả lời tiếng Việt, chỉ trả findings — không mô tả quá trình.

</cold-read-prompt>
