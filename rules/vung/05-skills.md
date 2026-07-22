---
paths:
  - "05 Skills/**"
objective: "Luật delta repo 05 Skills — credentials không đọc, skill chết xóa hẳn, rubric ea-reviewer là bản chủ ở đây"
status: active
---

# 05 Skills — luật riêng (delta)

> Luật chung toàn vault (SoT hai cấp · chuẩn viết file (C) · vùng đặc biệt · GOALS) nạp tự động từ các file `vault-*.md` cùng thư mục `QN OS/.claude/rules/` — file này chỉ ghi phần riêng của vùng.

## Chủ quyền

Bản chủ của "cách làm cho Claude" trong vault — trong đó **rubric review EA** sống ở file `(C) ea-reviewer — Chuẩn vai & Rubric review EA.md` tại đây; agent definition `.claude/agents/ea-reviewer.md` chỉ trỏ về. Sửa tiêu chí review → sửa rubric ở đây, đừng sửa trong agent definition.

## Bộ ba

Index = `(C) 00 — Skills Index.md` — bảng file gốc truy vấn `objective:`; skill thư mục chỉ đếm độ lớn.

## Luật riêng

1. **`credentials.json` ở gốc repo là file bí mật:** không đọc, không trích nội dung, không đưa vào Index hay bất kỳ bảng nào.
2. **Skill chết → xóa hẳn** file/thư mục VÀ xóa mọi chỗ trỏ tới nó (Index, tài liệu, memory) — không giữ tombstone. Kiểm: grep tên skill vừa xóa trên toàn vault phải về 0.
3. **Skill mới scaffold khi có nhu cầu thật** (có consumer gọi ngay), không tạo sẵn "cho đủ bộ".
4. **Skill dạng thư mục mang đồ nghề riêng bên trong** (ví dụ `signal-brief` có venv + script Gmail): sửa skill loại này thì đọc file định nghĩa trong thư mục nó trước, đừng sửa mò script.
