---
name: write-repo-docs
description: Viết hoặc sửa README.md và Index của một repo trong vault QN OS. Dùng khi tạo repo/project mới, khi được yêu cầu viết/sửa/review README hay Index, hoặc khi rà chất lượng bộ ba theo luật SoT hai cấp. Riêng CLAUDE.md dùng skill write-agent-rules.
techniques: [no-op-rule-test]
inputs:
  - "repo đích cần bộ ba (cấu trúc thư mục + file chủ chốt đọc trong phiên)"
nap_bat_buoc:
  - "QN OS/.claude/rules/vault-source-of-truth-roles.md (luật SoT hai cấp)"
  - "khuon-readme.md · khuon-index.md trong skill"
---

Bộ vai ba chân là giao diện của một repo: README (định hướng — cho người đọc lần đầu) · file luật vùng `QN OS/.claude/rules/area-<tên>.md` (luật delta — cho Claude; bản gốc ở qnos-harness, riêng project trong 03 Projects vẫn là CLAUDE.md tại chỗ) · Index (tra cứu — bảng sống). Luật SoT hai cấp — file nào là **bản chủ** của gì — sống ở `QN OS/CLAUDE.md` mục "Nguồn sự thật (SoT)"; skill này không lặp luật đó, chỉ giữ nghề viết.

## Thước đo duy nhất: fact riêng

Một câu chỉ được đứng trong bộ ba nếu nó **sai khi đem sang repo khác**. Câu đúng với mọi repo ("bảng sống, tự cập nhật", "nơi chứa ghi chép") là câu rỗng — thay bằng fact riêng: tên file thật, con số thật, nhịp làm việc thật, ví dụ thật. Đây là phiên bản tài-liệu của no-op test: dòng nào không đổi được hiểu biết của người đọc thì trả token vô ích.

## Quy trình

1. **Đào facts trước, viết sau.** Đọc: luật `vault-source-of-truth-roles.md` trong `QN OS/.claude/rules/` · file luật vùng hiện có của repo (`area-<tên>.md`, hoặc CLAUDE.md nếu là project) · cấu trúc thư mục thật (`ls`) · 2–3 file nội dung chủ chốt của repo. Ghi mỗi fact kèm **cột nguồn** (lệnh nào, file nào trong phiên này); fact đến từ memory/ký ức phải chạy lệnh kiểm chuyển thành quan-sát-trong-phiên trước, quan hệ khái niệm phải mang nhãn "khái niệm/dự kiến" chứ không viết như cấu trúc thật. **Xong khi:** ghi ra được ≥5 fact riêng của repo (file chủ chốt tên gì, thư mục con nào chứa gì, nhịp làm việc, con số đặc trưng, quan hệ với repo khác) và mọi fact đều có cột nguồn.
2. **Viết theo khuôn** — mở đúng khuôn cho file đang viết, chỉ khuôn đó:
   - README → [khuon-readme.md](khuon-readme.md)
   - Index → [khuon-index.md](khuon-index.md)
   - Luật vùng / CLAUDE.md project → chuyển sang skill `write-agent-rules` (nghề riêng: luật delta + no-op test)
3. **Tự chấm từng câu:** "câu này có sai nếu đem sang repo khác không?" — câu không sai thì nạp fact riêng vào hoặc xóa cả câu (xóa cả câu, không gọt chữ). **Xong khi:** mọi câu còn lại chứa fact riêng VÀ checklist cuối khuôn tương ứng tick đủ.
4. **Verify bằng máy.** Mọi tên file/tài liệu nhắc tới — kể cả nhắc trong câu văn, không chỉ wikilink — phải tồn tại thật và ĐÚNG VỊ TRÍ như câu văn mô tả (`ls`/`find`); câu truy vấn Dataview có `FROM` đúng đường dẫn thư mục thật; frontmatter đủ `objective:` + `status:` (repo có schema riêng thì theo schema repo đó). Fact lấy từ memory là ký ức, không phải hiện trạng — kiểm lại trên vault trước khi viết thành câu. **Xong khi:** zero link gãy, zero tên file/vị trí sai, zero fact-từ-memory chưa kiểm.

## Giọng viết (giao thức của Giám đốc — áp cho cả ba file)

- Kết luận trước, chi tiết sau; câu ngắn, chủ động; tiếng Việt là chính.
- Thuật ngữ buộc dùng → giải nghĩa ngay lần đầu, một câu. Tên file/mục gọi đầy đủ — mã tham chiếu trần (kiểu "§3", "W2") không tồn tại trong vault này.
- Ẩn dụ tách thành ghi chú riêng, thân bài dùng ngôn ngữ thẳng.

## Luật dòng trỏ (repo cấp một)

README mỗi repo cấp một phải có đúng một dòng: `Luật Claude của repo này: QN OS/.claude/rules/area-<tên>.md — bản gốc ở qnos-harness, sửa qua make release.` — bù cho việc luật không còn nằm trong thư mục.
