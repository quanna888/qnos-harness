# Khuôn Index — bảng sống tra cứu

Index = **khung phân loại** (phần viết tay — thứ duy nhất Index là bản chủ) + **bảng sống** (Dataview đọc frontmatter — phần máy, không sửa tay).

## Cấu trúc bắt buộc

1. Frontmatter `objective:` + `status:`.
2. H1 theo chuẩn tên `(C) 00 — <Tên repo> Index`.
3. Khung phân loại: 2–5 dòng nói cách đọc repo THẬT — file chính là gì, nhóm nào chứa gì, thứ tự đọc. Đây là phần mang fact riêng; bảng máy không thay được nó.
4. Mỗi bảng Dataview một H2, và H2 đặt tên bằng **câu hỏi thật** mà bảng trả lời.

## Quy tắc Dataview

- `FROM` = đường dẫn thư mục thật, đã kiểm bằng `ls` trước khi viết.
- Loại trừ bộ ba: `WHERE file.name != "README" AND file.name != "CLAUDE" AND !contains(file.name, "Index")`.
- Tên cột tiếng Việt. Ô trống do file chưa khai frontmatter = tín hiệu việc-phải-làm; chú thích điều đó MỘT lần ngay trên bảng.
- Một bảng phải trả lời một câu hỏi Giám đốc thực sự hỏi ("move nào chưa chốt?", "tháng này project nào im ắng?"). Bảng không ai hỏi thì bỏ — kể cả bảng đếm-file-theo-thư-mục nếu nó không phục vụ quyết định nào.

## Đạt vs chưa đạt

- Chưa đạt: hai bảng "file mới nhất" + "đếm theo thư mục" dán nguyên xi vào mọi repo bất kể repo hỏi gì.
- Đạt (Chess Moves): một bảng "Move nào draft, move nào đã chốt?" — đúng câu Giám đốc cần trước mỗi lần grill; cột = nội-dung-một-câu + trạng thái + lần sửa cuối.

## Checklist trước khi nộp

- [ ] Khung phân loại chứa fact riêng về cách đọc repo
- [ ] Mỗi H2 là một câu hỏi thật; bảng dưới nó trả lời đúng câu đó
- [ ] `FROM` đúng đường dẫn thật; đã mở Obsidian reading view xác nhận bảng chạy (hoặc ghi rõ chưa kiểm được)
