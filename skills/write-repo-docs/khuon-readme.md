# Khuôn README.md — định hướng cho người đọc lần đầu

README trả lời đúng 3 câu trong 60 giây đọc: repo này là **gì** · **vì sao** nó tồn tại trong QN OS · đọc **gì trước tiên**.

## Cấu trúc bắt buộc

1. Frontmatter: `objective:` (một câu, phải chứa fact riêng) + `status:`.
2. H1 = tên repo + định danh ngắn.
3. Đoạn mở 2–4 câu: là gì + vì sao + nếu repo là bản chủ của loại nội dung nào trong vault thì nói thẳng ("repo chủ của chiến lược đã cam kết").
4. `## Bắt đầu đọc từ đâu` — thứ tự đọc THẬT: tối đa 4 mục, mỗi mục = một file/thư mục cụ thể + nửa câu lý-do-đọc.

## Quy tắc

- Nêu ít nhất 1 con số hoặc ví dụ đặc trưng của repo khi có (28 object, ~1000 man-month, 22 sản phẩm…).
- Quan hệ với repo khác nói bằng chiều dữ liệu ("Gap Map ăn danh sách hệ từ D"), không nói chung chung ("liên kết chặt chẽ").
- Luật vận hành, danh mục file, định nghĩa khái niệm có nhà riêng (CLAUDE.md · Index · 06 Ontology) — README chỉ trỏ một câu.

## Đạt vs chưa đạt

- Chưa đạt: *"Nơi chứa nguyên liệu của QN OS: ghi nhanh, meeting note, concept."* — đúng với mọi kho note trên đời.
- Đạt: *"Meeting note giao ban CBQL nằm ở `05 Meeting note/` theo tên `YYYY-MM-DD <seq> Daily Meeting TTCN.md`; ý tưởng chín thăng cấp lên Ontology/EA/Chess Moves — chuẩn tài liệu SDLC 12 nguyên lý đã đi con đường đó từ Quick note."*

## Checklist trước khi nộp

- [ ] Người mới đọc 60 giây trả lời được 3 câu: gì / vì sao / đọc gì trước
- [ ] Mọi câu qua test fact riêng
- [ ] Không có luật vận hành, không có danh mục file
- [ ] Mọi tên file/thư mục nhắc tới tồn tại thật (đã `ls` kiểm)
