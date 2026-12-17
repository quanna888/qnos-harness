---
paths:
  - "03 Projects/**"
objective: "Luật delta repo 03 Projects — project mới sinh từ template có sẵn bộ ba, việc quản sâu về đúng project, số liệu chỉ trỏ nguồn"
status: active
---

# 03 Projects — luật riêng (delta)

> Luật chung toàn vault (SoT hai cấp · chuẩn viết file (C) · vùng đặc biệt · GOALS) nạp tự động từ các file `vault-*.md` cùng thư mục `QN OS/.claude/rules/` — file này chỉ ghi phần riêng của vùng.

## Chủ quyền

Bản chủ của "việc phải làm & trạng thái vận hành" toàn vault (riêng việc của bộ EA sống ở `07 EA Artifacts/_Backlog.md`).

## Bộ ba

Index = `(C) 00 — Projects Index.md` — đọc frontmatter `objective:` + `status:` từ README của từng project.

## Luật riêng

1. **Project mới = duplicate `(PROJECT TEMPLATE)/`** rồi thay hết placeholder `<Tên project>` — kể cả bên trong 2 câu truy vấn Dataview của file Index. Kiểm: grep `"<Tên"` trong thư mục project mới phải về 0.
2. **README mỗi project giữ frontmatter `objective:` + `status:`** — bảng Projects Index đọc từ đó; ô trống trong bảng là project vi phạm, lộ ngay.
3. **Việc quản sâu về đúng project:** headcount/lương → `Quản lý nhân sự` · nghiệm thu man-month → `Thuê ngoài PTPM` · P&L, tham số định giá → `Quản lý hiệu quả sản xuất`; project `Quản lý TTCN` chỉ nhận bản tổng hợp điều hành — một việc không ghi chi tiết ở hai project.
4. **Số liệu vận hành sống ở GSheet/dashboard nguồn** — tài liệu trong project trỏ link + mã nguồn dữ liệu, không chép bảng số vào tài liệu trạng thái (số chép tay sẽ trôi so với nguồn ngay tháng sau).
5. **Project xong vai thì chuyển nguyên thư mục vào `98 Ignore/03 Projects đã đóng/`**, không giữ trong `03 Projects/` với trạng thái đóng. Trước khi chuyển, mọi luật hay nguồn mà file đang dùng còn lấy từ project đó phải chuyển về repo chủ của loại nội dung ấy (bảng ở mục "Cấp Vault — mỗi loại nội dung một repo chủ" của `vault-source-of-truth-roles.md`), không chép sang một project khác. Kiểm: grep tên project ngoài `01 Journals/`, `02 Chess Moves (Long-Term Planning)/`, `04 Reviews/`, `tasks/` và `98 Ignore/` phải về 0.
