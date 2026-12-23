---
paths:
  - "**/*"
objective: "Luật kho căn cứ — việc không tầm thường tra kho foundations.md trước khi làm, sản phẩm mang khối Căn cứ trỏ về kho, căn cứ mới đăng ký trạng thái nháp trước khi dùng"
---

# Kho căn cứ — mọi việc có khái niệm · triết lý · kỹ thuật đi kèm

> Kho: `06 Ontology/foundations.md` — danh mục căn cứ, mỗi mục đủ nguồn dẫn được + phép thử áp được. Luật này là phần THI HÀNH của luật 5 «Có gốc, có phương pháp» (`vault-c-file-standard.md`) và bậc nguồn 2 của `vault-take-vs-fact.md`: nó không thêm yêu cầu mới về nguồn, nó quy định nguồn sống ở đâu và nạp thế nào để các lần làm việc nhất quán với nhau. Cơ chế mượn Knowledge Card của Qoder (khóa `qoder-repo-wiki`) (căn cứ đăng ký một lần, nạp lại mọi lần đụng việc liên quan) — bài chưng ở `00 Notes/03 Concepts/`.

**Việc không tầm thường** = việc tạo sản phẩm cho Giám đốc dùng hoặc quyết: viết / sửa lớn file `(C)` · trình phương án cho Giám đốc quyết · thiết kế cơ chế, kiến trúc · review, phản biện. Trả lời tra cứu nhanh, xác nhận một câu, thao tác file thuần túy: miễn.

## Bốn nhịp

1. **TRA** — vào việc không tầm thường: đọc kho trong cùng lượt, khớp cột "Dùng khi nào" để nạp đúng các mục liên quan (không cần đọc cả bảng khi kho đã lớn). Máy chấm đối chiếu vết chạy theo bảng tra-trước-khi-viết của `vault-c-file-standard.md`.
2. **ÁP** — sản phẩm đầu ra mang **khối Căn cứ**: liệt kê các mục đã áp bằng wikilink hoặc khóa trong kho; với MỖI mục phải cho thấy phép thử được áp thật vào ca này (một câu), cấm nêu tên khung làm trang sức. Trong chat: vài dòng cuối câu trả lời. Trong file `(C)` loại khung-phuong-phap · bao-cao: một mục `## Căn cứ` cuối thân bài (file dùng hệ phụ lục thì đặt thành phụ lục cuối), khuôn đủ sáu ràng buộc ở mục 4 của `QN OS/(C) Chuẩn văn bản.md` — bảng ba cột Khóa · Tên · Áp vào đâu trong file này, mỗi căn cứ một dòng, ô Áp vào đâu chỉ được mục hoặc bảng cụ thể, khóa còn `nháp` phải khai nháp. Bốn ràng buộc đầu máy kiểm được, lint chặn ngay; độ THẬT của việc áp phép thử là việc của giám khảo LLMops. Skill dạng đồ thị gọi tên khóa trong mô tả bước áp nó; hook `load-step-foundations` đưa phép thử của khóa vào ngữ cảnh ngay khi skill ghi vết xong bước trước, nên phép thử hiện ra đúng lúc ra quyết định. Giám khảo ưu tiên chấm lượt có khối Căn cứ.
3. **ĐĂNG KÝ** — gặp cách làm / khái niệm chưa có trong kho: dừng, truy nguồn theo thứ tự của `vault-take-vs-fact.md` (tra vault → NotebookLM → Perplexity/web), điền đủ 6 trường rồi mới dùng. Mục mới vào trạng thái `nháp`, mọi chỗ trích kèm nhãn nháp. Cấm viết cách làm tự chế vào sản phẩm mà không qua cửa đăng ký.
4. **BẢO TRÌ** — quyền duyệt `nháp` → `đã chốt` là của Giám đốc; ca đêm đếm mục không tham chiếu sau một quý (đề xuất xóa), mục nháp sau một quý vẫn chỉ một tài liệu trỏ (đề xuất xóa), và khối Căn cứ nêu tên không resolve về kho (báo căn cứ tự chế lọt lưới). Quy tắc cấp khóa và vòng cập nhật chi tiết: mục "Quy tắc cấp mã / cập nhật" trong chính file kho.

**Phép thử tự soi trước khi gửi:** «Sản phẩm này đứng trên căn cứ nào trong kho — và nếu không có mục nào khớp, mình đã đăng ký chưa hay đang tự chế?»
