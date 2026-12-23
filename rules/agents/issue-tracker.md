---
paths:
  - "tasks/**"
objective: "Quy ước tracker của vault cho skill wayfinder — ticket là file markdown trong QN OS/tasks, không dùng .scratch mặc định của bộ skill"
status: active
---

# Issue tracker — local markdown theo quy ước vault QN OS

File này là "tracker doc" mà skill `mattpocock-skills:wayfinder` đi tìm. Nó ghi ở dòng 25 của SKILL.md: "Consult the tracker doc's 'Wayfinding operations' section for how _this_ repo expresses them. If no tracker has been provided, default to the local-markdown tracker." Mặc định đó dùng `.scratch/`, sai với vault, nên phải có file này.

Repo AI Brain không có git remote, nên không có GitHub Issues. Ticket sống thành file markdown trong `QN OS/tasks/<effort-slug>/`. Quy ước dưới đây là quy ước ĐANG CHẠY, không phải mặc định của bộ skill. Danh sách effort đang có: liệt kê thư mục `QN OS/tasks/`; effort xong việc thì xóa cả thư mục, không lưu trữ. Cấm tạo thư mục `.scratch/` song song.

## Conventions

- Một effort một thư mục: `QN OS/tasks/<effort-slug>/`
- Bản đồ effort: `QN OS/tasks/<effort-slug>/map.md`
- Ticket: một file một ticket tại `QN OS/tasks/<effort-slug>/tickets/NN — Tên ticket bằng tiếng Việt.md`, số đếm từ `01`. Dấu phân cách là em-dash `—` có space hai bên, khớp quy ước đặt tên file của vault. Không bao giờ gộp nhiều ticket vào một file.
- Tài liệu phụ trợ (digest nghiên cứu, bảng số): `QN OS/tasks/<effort-slug>/assets/`
- Trạng thái và phân loại nằm trong frontmatter, không nằm trong thân bài:

```yaml
---
label: wayfinder:research
status: open
assignee: QN (phiên 2026-08-07)
blocked_by: []
---
```

- `status:` thuộc bộ từ đóng `open | closed`
- `label:` ghi loại ticket, dạng `wayfinder:<loại>`. Các loại đang dùng: `research`, `grilling`, `write`, `decide`, `task`, `prototype`, `review`, `synthesis`. Bản đồ mang `label: wayfinder:map`
- `blocked_by:` là danh sách số ticket chặn, ví dụ `blocked_by: [03, 05]`. Rỗng thì viết `[]`
- Thân ticket mở bằng `## Question`. Khi giải xong, câu trả lời viết dưới `## Resolution`
- Hội thoại và ghi chú thêm nối xuống cuối file

## Khi một skill nói "publish to the issue tracker"

Tạo file mới trong `QN OS/tasks/<effort-slug>/tickets/`, tạo thư mục nếu chưa có. Đặt tên theo khuôn `NN — Tên ticket bằng tiếng Việt.md`.

## Khi một skill nói "fetch the relevant ticket"

Đọc file tại đường dẫn được trỏ. Giám đốc thường đưa thẳng số ticket hoặc tên ticket.

## Wayfinding operations

Dùng bởi skill `wayfinder`. Bản đồ là một file, mỗi ticket là một file con.

- **Map**: `QN OS/tasks/<effort-slug>/map.md`, frontmatter `label: wayfinder:map`. Thân bài gồm các mục `## Destination`, `## Notes`, `## Decisions so far`, và mục ghi phần chưa rõ.
- **Child ticket**: `QN OS/tasks/<effort-slug>/tickets/NN — Tên ticket.md`, câu hỏi đặt dưới `## Question`.
- **Blocking**: trường `blocked_by:` trong frontmatter. Một ticket hết bị chặn khi mọi ticket nó liệt kê đã `status: closed`.
- **Frontier**: quét `QN OS/tasks/<effort-slug>/tickets/`, lấy ticket có `status: open`, không có `assignee:`, và mọi `blocked_by:` đã closed. Số nhỏ hơn đi trước.
- **Claim**: điền `assignee:` và lưu file TRƯỚC khi bắt tay làm.
- **Resolve**: viết câu trả lời dưới `## Resolution`, đặt `status: closed`, rồi nối một dòng trỏ ngữ cảnh (gist kèm link ticket) vào mục `## Decisions so far` của `map.md`.

## Ràng buộc riêng của vault

- Ticket và map là file làm việc trong `QN OS/tasks/`, KHÔNG mang tiền tố `(C)` và không phải chịu chuẩn văn bản file `(C)`.
- Kết quả cuối của một effort (báo cáo, thiết kế) là file `(C)` đặt trong repo chủ tương ứng, không đặt trong `tasks/`. Luật nguồn sự thật: `QN OS/.claude/rules/vault-source-of-truth-roles.md`.
- Bộ skill có ba skill khác cũng đọc tracker (`to-tickets`, `to-spec`, `triage`) và một skill chỉ dùng cho code (`code-review`). Vault chưa dùng bốn skill đó, nên chưa khai bộ nhãn triage. Ngày nào dùng `triage` thì thêm trường `triage:` vào frontmatter ticket, giá trị lấy nguyên năm vai của bộ skill (`needs-triage`, `needs-info`, `ready-for-agent`, `ready-for-human`, `wontfix`), không đè lên trường `label:` đang giữ loại ticket.
