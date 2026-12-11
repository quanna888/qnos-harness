---
name: write-sales-deck
description: Quy trình làm slide bán hàng cho một khách hàng cụ thể — mở effort wayfinder, nghiên cứu khách có nguồn, grilling khung câu chuyện với Giám đốc, chốt dàn rồi dựng deck PPTX editable kèm kịch bản nói. Dùng khi user nói "làm slide bán hàng", "deck chào khách", "proposal trình khách hàng X".
vong_nghien_cuu: co
agent_nghien_cuu: researcher
nap_bat_buoc:
  - "CLAUDE.md của project khách hàng (tạo mới nếu chưa có)"
  - "07 EA Artifacts/(C) I — Bản đồ Sản phẩm ↔ Năng lực khách hàng.md"
gates: [lint_document]
techniques: [take-vs-fact, humanizer-signs-of-ai]
inputs:
  - "hồ sơ nghiên cứu khách — digest của agent researcher (đầu ra vòng nghiên cứu)"
  - "khung câu chuyện Giám đốc chốt qua grilling"
---

# Viết sales deck — mở effort → nghiên cứu → grilling → dàn → dựng → kịch bản

Skill này đóng khuôn loại việc làm slide bán hàng cho MỘT khách hàng: câu chuyện do Giám đốc chốt qua grilling, số liệu truy được về hồ sơ nghiên cứu, deck là PowerPoint native sửa được từng chữ. Phần khai frontmatter ở trên là hợp đồng cho máy chấm; thân dưới là quy trình cho model. Ca mẫu đã nghiệm thu: một effort proposal hợp tác với ngân hàng khách hàng; thiết kế gốc ở ticket "Skill write-sales-deck và khung 5 câu hỏi workflow" (project Harness vận hành vault).

Bản MÁY-SINH từ qnos-harness (`skills/write-sales-deck/SKILL.md`). Sửa ở đó rồi `make release`.

## Khi nào dùng

User cần bộ tài liệu chào hàng cho một khách cụ thể (deck + kịch bản trình bày). Nếu chỉ cần bài trình bày định hướng không gắn khách → skill `write-strategy-talk`. Nếu chỉ cần tái tạo một slide từ ảnh → skill `build-deck-from-images` trực tiếp.

## Bước 1 — MỞ EFFORT

Effort sales deck là loại một-lần-có-deadline → dựng theo mẫu wayfinder: project riêng trong `03 Projects/` với wayfinder map (đích · deadline · quyết định đã chốt · ticket · chưa đặc tả được) và bộ ba README/CLAUDE/Index. Luật riêng per khách (giọng kể, ranh giới thương mại — ví dụ "thuần giá trị, không đưa giá/phí") ghi vào CLAUDE.md của project khách, KHÔNG ghi rải trong ticket.

## Bước 2 — NGHIÊN CỨU KHÁCH

Giao agent `researcher` đúc hồ sơ dẫn chứng: thị trường của khách, đối thủ, hệ sinh thái, số liệu nền. Sản phẩm là MỘT file hồ sơ có nguồn từng mục, số vênh nguồn tách riêng. Luật cứng: mọi con số xuất hiện trong slide phải truy được về hồ sơ này — số không có trong hồ sơ thì không lên slide.

## Bước 3 — GRILLING KHUNG CÂU CHUYỆN

Phiên cùng Giám đốc (ticket type grilling — CẤM tự trả lời thay): chốt người nhận và mục tiêu duy nhất của buổi trình · mạch kể (khách phải tự thấy mình trong câu chuyện, không mổ xẻ điểm yếu khách trước mặt họ) · con số mở bài · vai các bên. Kết quả ghi vào mục "Quyết định đã chốt" của map.

## Bước 4 — DÀN SLIDE VÀ NỘI DUNG

Chốt mạch trình bày (các phần lớn) với Giám đốc TRƯỚC, viết nội dung từng slide SAU. Nội dung bám hai nguyên liệu: hồ sơ nghiên cứu (bước 2) và tài sản vault — danh mục giải pháp trỏ về bản đồ Sản phẩm ↔ Năng lực khách hàng của bộ EA, không chép bảng. Bản chủ dàn slide có thể là công cụ của Giám đốc (Canva) — khi đó Claude chỉ viết nội dung, không sửa bản chủ.

## Bước 5 — DỰNG DECK EDITABLE

PowerPoint native bằng bộ đồ nghề `pptx_kit.py` (thư mục skill `build-deck-from-images`): chữ là text box, khung/pill là shape, hình minh họa cắt rời đặt đúng tọa độ. Có ảnh mẫu (từ Canva, từ tham khảo) thì chạy đúng quy trình 6 bước của skill `build-deck-from-images`. Nghiệm thu bằng máy + mắt: QA chồng chữ (`text_overlaps`) và render QuickLook từ CHÍNH template deck so với bản mẫu. Ghi file đích: kiểm file khóa PowerPoint (`lockfile_of`) trước khi báo xong.

## Bước 6 — KỊCH BẢN NÓI VÀ ĐÓNG EFFORT

Kịch bản trình bày hai bản: tiếng Việt để Giám đốc duyệt, tiếng của người nghe (Anh…) để trình — cả hai qua skill humanizer trước khi chốt. Đóng effort: mọi ticket ghi Resolution + status closed, map thêm dòng "Đích đạt" trỏ sản phẩm cuối, dọn file thử nghiệm (giữ deck + script).

## Xong khi

Deck bản chốt được Giám đốc duyệt · mọi số trên slide truy được về hồ sơ nghiên cứu · kịch bản nói đủ hai bản đã humanize · toàn bộ ticket đóng, map ghi đích đạt · lint máy sạch trên các file (C) của effort.
