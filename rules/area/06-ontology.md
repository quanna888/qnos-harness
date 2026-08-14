---
paths:
  - "06 Ontology/**"
objective: "Luật riêng của repo 06 Ontology — bản chủ ngữ nghĩa (định nghĩa khái niệm, tên gọi, schema) của toàn vault"
status: active
---

# 06 Ontology — luật riêng (delta)

> Luật chung toàn vault (SoT hai cấp · chuẩn viết file (C) · vùng đặc biệt · GOALS) nạp tự động từ các file `vault-*.md` cùng thư mục `QN OS/.claude/rules/` — file này chỉ ghi phần riêng của vùng.

## Chủ quyền

Repo này là **repo chủ** của: định nghĩa khái niệm · tên gọi canonical (`entity-names.md`) · schema dữ liệu tổ chức. Khi tên hoặc định nghĩa xung đột giữa các tài liệu trong vault → **ontology thắng**.

## Bộ ba file của repo

- **Index = `_registry.md`** (file có trước chuẩn tên — giữ tên, khai vai tại đây).
- **README.md** = định hướng (repo là gì, đọc từ đâu). **CLAUDE.md** = file này.

## Schema frontmatter riêng (miễn chuẩn `objective:` của vault)

Object-types dùng schema Foundry: `id · apiName · displayName · pluralDisplayName · description · groups · status · visibility`. Trường mô-tả máy-đọc-được của repo này là `description:`.

## Luật riêng

1. **Bản chủ = các file .md + `runbook-body.html` (nguồn nội dung Sổ tay vận hành); bản sinh duy nhất = `(C) Sơ đồ ontology.html`** — hai tab: Sơ đồ + Sổ tay vận hành; deep-link `#s0`–`#s10` hoặc `#runbook` mở thẳng tab Sổ tay. SAU MỌI lần sửa nguồn phải chạy `python3 "(C) gen-so-do-ontology.py"` (offline, tự kiểm dangling link). Cấm sửa tay file HTML sinh ra.
2. **Định nghĩa viết kiểu ontology:** trả lời "MỘT instance là gì" + ví dụ. KHÔNG lấy mô tả tài liệu (objective của artifact EA) làm định nghĩa khái niệm — hai tầng khác nhau (bài học gốc của ADR-016).
3. **Ontology giữ SCHEMA, nguồn giữ DATA:** không chép danh sách instance vào repo này; instance sống ở nguồn (EA, Product Master, GSheet) qua `bindings.md`.
4. **Mọi thay đổi đi qua Action Type** (`action-types.md`): sửa schema = phần A; cổng thẩm quyền nghiệp vụ = phần B; Ontology Owner = Giám đốc.
5. **Phân xử status:** bảng trong `_registry.md` là bản chiếu; khi lệch với frontmatter của file object-types thì **frontmatter thắng**, sửa registry theo.
6. **Ranh giới với EA (`07 EA Artifacts/`):** EA giữ kiến trúc (artifact); ontology giữ ngữ nghĩa. EA cần định nghĩa → wikilink sang đây; ontology cần facts kiến trúc → binding `EASource.*`, không chép.
7. **Đổi status, hoặc thêm/đổi thuộc tính và liên kết của một object → cập nhật MỌI chỗ nhắc tên trong CÙNG một lần sửa.** Chạy `grep -rn "<TênObject>\|<apiName>"` toàn thư mục rồi sửa hết: `design.md` mục 10, `_registry.md`, `interfaces.md`, cột "Dùng ở" của `value-types.md`, phần properties, và runbook. Số đếm object, hàm, liên kết đồng bộ ngay trong lần sửa đó. Cùng một sự thật nằm rải nhiều file — sửa một chỗ rồi dừng là để lại lệch.
8. **Khai chỉ số hoặc hàm đo: phân biệt thước đo thường trực với chiến dịch đo.** Thước đo (standing) định nghĩa ở tầng quản trị thường trực, áp cho mọi đơn vị mọi kỳ. Chiến dịch đo (initiative) chỉ dùng thước tại một thời điểm hoặc phạm vi. Chiều phụ thuộc đúng: chiến dịch dùng thước; chiến dịch không bao giờ định nghĩa thước. Phép thử: "sáng kiến này kết thúc thì chỉ số còn ai dùng không?" — còn người dùng thì đừng buộc chỉ số vào sáng kiến.
9. **Nhập phân loại hoặc danh mục từ nguồn tham khảo bên ngoài: đối chiếu khung đã đăng ký trước khi nhập.** Khung trong `value-types.md` và `entity-names.md` thắng. Hạng mục của nguồn ngoài không khớp khung thì ghi làm biến thể, hoặc bỏ — không tự thêm hạng mục ngang hàng vào khung.
10. **Tham số đưa vào ontology phải kèm nguyên lý dẫn xuất.** Hệ số tổng hợp phải phân rã thành cấu phần có nghĩa — mẫu: 1,25 = 1 + phụ cấp 12% + hao hụt 8% + backfill 5%. Số nào cũng phải nói được nó từ đâu ra; số trần không có gốc thì không nhận.
11. **Định danh máy đặt bằng tiếng Anh (ADR-025):** tên object type PascalCase · apiName camelCase · thuộc tính snake_case · link/interface/value type/hàm cùng chính sách; `displayName` và văn xuôi giữ tiếng Việt; trường `id` (`ot-`/`if-`) là định danh bền không đổi khi rename; khóa payload của pipeline giữ tên cột nguồn cũ, map ở ADR-025. Gặp tên Việt cũ trong tài liệu → tra bảng map ADR-025, không tự đoán.
