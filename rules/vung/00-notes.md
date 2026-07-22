---
paths:
  - "00 Notes/**"
objective: "Luật delta repo 00 Notes — hai kiểu tên meeting note, nhãn DRAFT khi trích, đường thăng cấp"
status: active
---

# 00 Notes — luật riêng (delta)

> Luật chung toàn vault (SoT hai cấp · chuẩn viết file (C) · vùng đặc biệt · GOALS) nạp tự động từ các file `vault-*.md` cùng thư mục `QN OS/.claude/rules/` — file này chỉ ghi phần riêng của vùng.

## Bộ ba

Index = `(C) 00 — Notes Index.md` — bảng theo thời gian, note có ngày được miễn frontmatter.

## Luật riêng

1. **Hai kiểu tên trong `05 Meeting note/`:** daily giao ban = `YYYY-MM-DD <số thứ tự> Daily Meeting TTCN.md` (ví dụ `2026-06-12 1 Daily Meeting TTCN.md`); meeting khác = `YYYY-MM-DD — Tên.md` (em-dash). Kiểm: `ls "00 Notes/05 Meeting note"` — file lệch hai mẫu này là đặt tên sai.
2. **Trích nội dung từ `02 Quick note/` phải kèm nhãn trạng thái:** các bản nháp chiến lược ở đây ("Tương lai TTCN (DRAFT)", "Chiến lược xuất khẩu (DRAFT)"…) là DRAFT chưa thăng cấp — khi nhắc trong tài liệu/chat, ghi rõ "(DRAFT ở Quick note, chưa thăng cấp)", đừng viết như kiến trúc đã chốt. (Bài học: README Chess Moves từng trích chúng như "tầng" chính thức.)
3. **Thăng cấp:** ý chín → chép phần đã chín lên repo chủ (Ontology · EA · Chess Moves · Projects) + wikilink ngược về note gốc; note gốc giữ nguyên vai lịch sử.
4. **`04 Procedures/` và `07 Videos/` đang rỗng** — cần lưu loại nội dung đó thì dùng đúng thư mục này thay vì tạo thư mục mới.
