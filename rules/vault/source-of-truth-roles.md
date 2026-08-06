---
paths:
  - "**/*"
objective: "Luật SoT hai cấp của vault QN OS — mỗi loại nội dung một repo chủ, bốn luật cấp vault, bộ vai ba chân của mỗi repo"
---

# Nguồn sự thật (SoT) — luật hai cấp & bộ vai ba chân

> SoT (source of truth) = nơi duy nhất giữ bản gốc một loại thông tin; mọi nơi khác chỉ **wikilink** hoặc **render tự động** (Dataview / script). Không tồn tại đường "chép tay" hợp lệ — mọi bản chép tay tìm thấy đều là bug. Quyết định nền + cơ sở lý thuyết: `07 EA Artifacts/ADR/ADR-016`.

## Cấp Vault — mỗi loại nội dung một repo chủ

| Loại nội dung | Repo chủ (bản gốc duy nhất) | Nơi khác làm gì |
|---|---|---|
| Định nghĩa khái niệm · tên gọi chuẩn · ngôn ngữ chung | `06 Ontology/` (object-types · vocabulary · entity-names) | Wikilink sang, không chép văn bản |
| Kiến trúc năng lực & hệ thống TTCN | `07 EA Artifacts/` (D = SoT danh sách hệ thống) | Wikilink; bảng khác join qua ID của D |
| Chiến lược đã cam kết | `02 Chess Moves/` | Trích dẫn tên file + mục, không chép nội dung |
| Việc phải làm · trạng thái vận hành | `03 Projects/` (từng project) · `_Backlog` của EA | Không rải TODO vào tài liệu trạng thái |
| Cách làm cho Claude (skill · agent · luật · máy kiểm) | repo `qnos-harness` — vật hóa vào `QN OS/.claude/` qua release gate | Gọi bản vật hóa, không sửa tay |
| Mẫu tài liệu | `99 Templates/` | Duplicate, không sửa gốc |
| Ghi chép theo thời gian (note, journal, review) | `00 Notes/` · `01 Journals/` · `04 Reviews/` | Là ảnh chụp lịch sử — được phép "trùng" vì có ngày |

**Bốn luật cấp Vault:**
1. **Tham chiếu chéo:** cần nội dung của repo khác → wikilink sang bản chủ; cấm chép câu chữ.
2. **Phân xử khi hai nơi nói khác nhau:** tên/định nghĩa → Ontology thắng · danh sách hệ thống → artifact D thắng · chiến lược → Chess Moves thắng. Bản ở nơi có chủ quyền là bản đúng; bản kia đổi thành link — không "hòa giải" bằng cách sửa cả hai.
3. **Thăng cấp:** ý tưởng chín trong Notes/Journals → đưa lên repo chủ tương ứng; note gốc giữ nguyên làm lịch sử, không thành bản chủ song song.
4. **ADR = sổ log quyết định, KHÔNG phải luật sống:** quyết định muốn có hiệu lực vận hành → chép phần luật vào bộ luật của Claude (file luật vùng trong `QN OS/.claude/rules/`, hoặc CLAUDE.md của project liên quan). Tài liệu nội dung trỏ số ADR chỉ để nêu lý do quyết định (rationale); không viện ADR làm luật hay làm nguồn định nghĩa trong thân bài.

## Cấp repo — bộ vai ba chân

**Repo** = 8 thư mục cấp một (trừ `98 Ignore/`; thư mục skill cũ đã giải thể về repo qnos-harness) + **từng project trong `03 Projects/`**. Mỗi repo đủ ba vai:

| Vai | File | Nằm đâu | CẤM chứa |
|---|---|---|---|
| Người mới đọc lần đầu | `README.md` | Trong repo | Luật vận hành · danh mục file · định nghĩa khái niệm |
| Người đang tìm | Index | Trong repo | Mô tả chép tay (phải là bảng Dataview đọc frontmatter) · lịch sử |
| Luật delta cho Claude | File luật vùng `area-<tên>.md` | Tập trung tại `QN OS/.claude/rules/` — bản máy-sinh từ repo qnos-harness, gate nạp theo `paths:` | Lặp luật vault · mô tả từng file · TODO |

- Riêng **từng project trong `03 Projects/`**: vai luật vẫn là `CLAUDE.md` nằm trong thư mục project (sửa tay, không qua qnos-harness) — nhịp đổi theo dự án nhanh hơn nhịp phát hành luật.
- **README mỗi repo cấp một mang một dòng trỏ** tới file luật vùng của mình (`Luật Claude của repo này: QN OS/.claude/rules/area-<tên>.md — bản gốc ở qnos-harness, sửa qua make release`).
- **README mỗi repo mang một wikilink tới Index của chính repo mình.** README cấm chứa danh mục file, nên nó phải mở ĐƯỜNG sang nơi có danh mục — không có đường đó thì người đọc lần đầu phải tự đoán tên file mới tìm được Index. Wikilink chứ không phải đường dẫn trần: chỉ wikilink mới vào đồ thị liên kết, nên máy dò cô lập của `llmops/wikilink_adjacency.py` mới kiểm được luật này.
- Sửa luật vùng: sửa bản gốc trong repo qnos-harness rồi `make release`; bản trong vault mang `generated_from:` và bị hook chặn sửa tay.
- **Tên Index chuẩn** (file tạo mới): `(C) 00 — <Tên repo> Index.md`. File đang có vai Index (`_registry.md` của Ontology) giữ tên, khai vai trong file luật vùng của repo mình.
- **Hợp đồng frontmatter tối thiểu** (file nội dung "sống"; note/journal có ngày được miễn): `objective:` (một câu — file để làm gì) + `status:` + `loai:` — giá trị hợp lệ ở luật chuẩn viết file `(C)` (`vault-c-file-standard.md` cùng thư mục).
