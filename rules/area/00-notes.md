---
paths:
  - "00 Notes/**"
objective: "Luật delta repo 00 Notes — hai kiểu tên meeting note, nhãn DRAFT khi trích, đường thăng cấp, bảy câu hỏi xếp file"
status: active
---

# 00 Notes — luật riêng (delta)

> Luật chung toàn vault (SoT hai cấp · chuẩn viết file (C) · vùng đặc biệt · GOALS) nạp tự động từ các file `vault-*.md` cùng thư mục `QN OS/.claude/rules/` — file này chỉ ghi phần riêng của vùng.

## Bộ ba

Index = `(C) 00 — Notes Index.md` — bảng theo thời gian, note có ngày được miễn frontmatter.

## Luật riêng

1. **Hai kiểu tên trong `05 Meeting note/`:** daily giao ban = `YYYY-MM-DD <số thứ tự> Daily Meeting TTCN.md` (ví dụ `2026-06-12 1 Daily Meeting TTCN.md`); meeting khác = `YYYY-MM-DD — Tên.md` (em-dash). Kiểm: `ls "00 Notes/05 Meeting note"` — file lệch hai mẫu này là đặt tên sai.
2. **Trích bản nháp chiến lược ở `01 Working/` phải kèm nhãn trạng thái:** các bản nháp ở đây ("Tương lai TTCN (DRAFT)", "Chiến lược xuất khẩu (DRAFT)"…) là DRAFT chưa thăng cấp — khi nhắc trong tài liệu/chat, ghi rõ "(DRAFT ở 01 Working, chưa thăng cấp)", đừng viết như kiến trúc đã chốt. (Bài học: README Chess Moves từng trích chúng như "tầng" chính thức.)
3. **Thăng cấp:** ý chín → chép phần đã chín lên repo chủ (Ontology · EA · Chess Moves · Projects) + wikilink ngược về note gốc; note gốc giữ nguyên vai lịch sử.
4. **Xếp file mới theo bảy câu hỏi, khớp câu đầu tiên thì dừng:**
   1. File do người ngoài viết và không sửa (sách, báo cáo hãng, deck đối tác) → `06 Books/`.
   2. File ghi lại một buổi họp → `05 Meeting note/`.
   3. File chưng từ một video → `07 Videos/`.
   4. File soạn để gửi cho một người nhận hoặc để ra một quyết định (tờ trình, proposal, phiếu giao việc, nháp chiến lược, bài đánh giá) → `01 Working/`, mỗi việc một thư mục.
   5. Bài nghiên cứu có nguồn về thị trường, công nghệ, sản phẩm → `04 Research/<chủ đề>/`.
   6. Khái niệm, nguyên lý, phương pháp dùng lại ở nhiều việc → `03 Concepts/`.
   7. Không khớp câu nào → `02 Quick note/` (hộp đến; không đoán loại).
5. **File phụ đi theo file chủ:** hình, bản HTML và file nguồn của một bài nằm chung thư mục với bài đó. Bài nghiên cứu sinh ra từ một việc vẫn về `04 Research/`; hồ sơ việc trong `01 Working/` trỏ sang bằng wikilink, không giữ bản thứ hai.
6. **Việc trong `01 Working/` đã gửi xong** → chuyển thư mục việc vào `01 Working/_Đã xong/`. Không tạo thư mục cấp một mới trong `00 Notes/`.
