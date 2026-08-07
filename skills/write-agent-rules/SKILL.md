---
name: write-agent-rules
description: Viết hoặc sửa CLAUDE.md trong vault QN OS — file luật cho Claude ở cấp repo, project hay thư mục con. Dùng khi tạo repo/project mới cần CLAUDE.md, khi được yêu cầu viết/sửa/review CLAUDE.md, hoặc khi luật trong CLAUDE.md bị chê thừa/trùng/không đổi hành vi.
techniques: [no-op-rule-test]
inputs:
  - "repo / project đích + các tình huống Claude từng làm sai ở vùng đó (tasks/lessons.md, memory)"
nap_bat_buoc:
  - "CLAUDE.md cha của vùng đích (luật chung — để chỉ viết delta)"
---

Skill này áp cho HAI loại file luật cùng phương pháp: (a) **CLAUDE.md của từng project** trong `03 Projects/` (sửa tay tại chỗ), và (b) **file luật vùng** `rules/area/*.md` trong repo qnos-harness (bản gốc của `QN OS/.claude/rules/area-*.md`, phát hành qua `make release`). Cả hai là **cấu hình cho agent viết bằng văn xuôi**: mỗi dòng phải đổi hành vi của Claude trong vùng đó, và chỉ chứa luật **delta** — luật khiến Claude làm KHÁC đi so với luật chung (bộ `vault-*.md` trong `QN OS/.claude/rules/`, và trên nữa là CLAUDE.md toàn cục); luật gần nhất thắng khi xung đột. Luật vùng repo cấp một KHÔNG sửa trong vault — sửa nguồn ở qnos-harness.

## Thước đo duy nhất: no-op test

Một luật chỉ được ở lại nếu Claude KHÔNG có nó sẽ làm khác đi. "Không sửa ngược journal cũ" đổi hành vi thật → giữ. "Viết cẩn thận, rõ ràng" → Claude mặc định đã thế → xóa cả dòng, không gọt chữ.

## Xuất xứ của fact — ba loại nguồn

Mỗi câu khẳng định trong CLAUDE.md phải có xuất xứ thuộc một trong ba loại:

1. **Quan sát trong phiên** (output của `ls`/read/grep vừa chạy) — dùng thẳng.
2. **Ký ức** (memory, tóm tắt phiên cũ, context) — CHƯA phải fact: chạy một lệnh kiểm để chuyển thành loại 1 rồi mới được viết. Ký ức hay sai kiểu "quan hệ khái niệm đội lốt cấu trúc thật" (vụ chuỗi-4-tầng ở README Chess Moves: hai "tầng" hóa ra là note DRAFT chưa thăng cấp).
3. **Mô hình khái niệm / dự kiến** — được viết, nhưng phải gắn nhãn đúng bản chất ("quan hệ khái niệm", "dự kiến", "DRAFT chưa thăng cấp"), không được viết như cấu trúc đang tồn tại.

## Quy trình

1. **Đào luật từ hành vi thật, không bịa luật đẹp.** Đọc: CLAUDE.md cha · cấu trúc thư mục thật (`ls`) · 2–3 file nội dung chủ chốt · memory/lessons về những lần Claude từng làm sai trong repo này. Ghi mỗi fact/tình huống kèm **cột nguồn** (lệnh nào, file nào) — fact trống cột nguồn thì chưa được dùng. **Xong khi:** liệt kê được ≥3 tình huống cụ thể mà Claude không có luật sẽ làm sai (đó chính là danh sách luật), và mọi fact đều có nguồn loại 1.
2. **Viết theo cấu trúc bắt buộc** (mục dưới).
3. **Chấm từng luật bằng no-op test**; luật trượt thì xóa cả dòng. **Xong khi:** mọi luật còn lại đều trỏ được về một tình huống ở bước 1.
4. **Verify:** grep đối chiếu từ khóa với CLAUDE.md cha — zero luật trùng; mọi đường dẫn/tên file nhắc tới tồn tại thật (`ls`). **Xong khi:** zero trùng, zero link gãy.

## Cấu trúc bắt buộc

1. Frontmatter `objective:` + `status:`; file luật vùng trong harness thêm `paths:` — BẮT BUỘC, rule cấp project không có `paths:` sẽ không được nạp (luật vùng gate `"<vùng>/**"`).
2. H1 + một dòng trỏ luật chung: bộ `vault-*.md` trong `QN OS/.claude/rules/`.
3. `## Chủ quyền` — nếu repo là bản chủ của loại nội dung nào: nói rõ loại nội dung + luật phân xử ("nội dung lệch nhau thì bản ở đây thắng").
4. Khai bộ ba: Index là file nào, truy vấn trường frontmatter nào.
5. `## Luật riêng` — mỗi luật một mục đánh số, xếp theo tần suất dùng.

## Cách viết một luật

- Thể khẳng định (làm X); chỉ giữ điều cấm khi không nói xuôi được, và cấm phải kèm hành-vi-thay-thế.
- Luật nào kiểm được thì ghi luôn cách kiểm (chạy script nào, nhìn output nào, bảng nào lộ vi phạm).
- Quy trình sau-khi-sửa (regen sơ đồ, cập nhật registry…) viết thành chuỗi bước đánh số — không viết thành đoạn văn.
- Giọng: tiếng Việt, câu ngắn; thuật ngữ buộc dùng giải nghĩa một câu ngay lần đầu.

## Đạt vs chưa đạt

- Chưa đạt: *"Append-only: không sửa ngược journal cũ."* — cấm trần, không nói làm gì thay thế.
- Đạt: *"Journal là ảnh chụp: cần đính chính → viết entry mới, wikilink về entry cũ; file cũ giữ nguyên."*

## Checklist trước khi nộp

- [ ] Mọi luật qua no-op test và trỏ được về một tình huống thật
- [ ] Mọi câu khẳng định có xuất xứ loại 1 (quan sát trong phiên) hoặc mang nhãn đúng bản chất (loại 3)
- [ ] Zero luật trùng với CLAUDE.md cha (đã grep đối chiếu)
- [ ] Có khai Index + trường truy vấn
- [ ] Luật kiểm được đều kèm cách kiểm
- [ ] Mọi đường dẫn/tên file tồn tại thật
