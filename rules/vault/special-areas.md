---
paths:
  - "**/*"
objective: "Quy ước hai vùng đặc biệt của vault — 98 Ignore không tự đọc, 99 Templates không sửa gốc và cách dùng template"
---

# Hai vùng đặc biệt — 98 Ignore và 99 Templates

## Quy ước cho `98 Ignore/` (CRITICAL)

> **Claude TUYỆT ĐỐI không tự động đọc / tham chiếu / tổng hợp** từ folder này khi build context cho bất kỳ task nào.

- File trong đây là thứ Giám đốc không xóa hẳn nhưng không muốn ảnh hưởng đến công việc hiện tại (draft cũ, phế liệu, output thử nghiệm cần xem lại sau).
- Khi tổng hợp bối cảnh từ vault, Claude **bỏ qua** folder này hoàn toàn — kể cả khi search.
- **Ngoại lệ:** chỉ đọc khi Giám đốc chỉ định trực tiếp tên file cụ thể. Không tự suy luận để mở rộng sang file khác trong folder.

## Quy ước cho `99 Templates/` (CRITICAL)

> **Claude TUYỆT ĐỐI không tự edit** file template gốc trong folder này. Sửa template gốc = phá hỏng template → mọi lần dùng sau đều sai. Phải hỏi quyền trước khi edit.

**Cách Claude dùng template:**
1. Khi Giám đốc ra lệnh kiểu `"tạo meeting note mới cho buổi họp X"` → Claude **tự duplicate** template phù hợp (vd `(C) Meeting Note.md`) ra location đích, KHÔNG hỏi lại.
2. Đặt tên file mới theo format: `YYYY-MM-DD — [Tên ngắn].md` — **dấu em-dash `—`** (không phải hyphen `-`), có space hai bên. Ví dụ: `2026-05-08 — Họp review AI Agent Factory với BGĐ.md`. Em-dash dễ phân biệt date và tên hơn hyphen, và khớp với template gốc + file đã có trong `00 Notes/05 Meeting note/`.
3. File mới đặt ở đúng folder ngữ cảnh (vd meeting với 1 dự án → vào `03 Projects/<dự án>/`; meeting tổng → vào `01 Journals/` hoặc `00 Notes/`). Nếu không rõ — hỏi.
4. File template gốc giữ nguyên 100%. **Mọi thay đổi vào file vừa duplicate**, không phải template gốc.

**Chọn template nào:** danh sách sống ở `99 Templates/(C) 00 — Templates Index.md` (không chép lại đây). Hai luật chọn:
- Tạo file `(C)` mới → duplicate template `(C) Template — <Loại>.md` khớp giá trị `loai:` sẽ khai (danh-muc-tra-cuu · so-song · khung-phuong-phap · nguyen-tac-tham-chieu · adr · bao-cao), không viết tay từ đầu.
- Daily meeting TTCN → `(C) Daily Meeting TTCN.md`, file mới auto-move vào `00 Notes/05 Meeting note/` với naming `YYYY-MM-DD — daily TTCN — [Đơn vị].md`.
