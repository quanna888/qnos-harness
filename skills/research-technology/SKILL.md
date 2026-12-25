---
name: research-technology
description: Quy trình viết bài nghiên cứu về một sản phẩm hoặc một công nghệ — nghiên cứu hỗn hợp nguồn (tài liệu user đưa + máy tự tìm), dàn ý chốt với Giám đốc, bài văn xuôi tiếng Việt chuẩn (C) kèm hình vector vẽ bằng skill diagram-design, sinh kèm bản HTML tự chứa để gửi đi. Dùng khi user nói "viết bài nghiên cứu", "nghiên cứu công nghệ", "nghiên cứu sản phẩm", "phân tích công nghệ X".
vong_nghien_cuu: co
agent_thi_cong: research-article-writer
agent_nghien_cuu: researcher
nap_bat_buoc:
  - "skills/research-technology/references/visual-language.md"
  - "skills/research-technology/templates/research-article/article.md"
gates: [lint_document]
techniques: [take-vs-fact, humanizer-signs-of-ai]
inputs:
  - "chủ đề nghiên cứu (một sản phẩm hoặc một công nghệ)"
  - "tài liệu user đưa sẵn nếu có (PDF, link, ghi chú) — thiếu thì máy tự tìm toàn bộ"
  - "digest có nguồn của agent researcher — đầu ra vòng nghiên cứu"
  - "dàn ý Giám đốc chốt (mục + hình dự kiến + độ dài)"
---

# Viết bài nghiên cứu — nguồn → digest → dàn ý → viết → xuất HTML

Skill này đóng khuôn loại việc viết bài nghiên cứu sản phẩm/công nghệ: viết một lần dùng nhiều kênh (nội bộ, công khai, vault). Bản chính tiếng Việt kèm tóm tắt tiếng Anh; hình vector sạch vẽ bằng skill `diagram-design` theo ngôn ngữ trực quan đã chưng từ bộ mẫu. Phần khai frontmatter ở trên là hợp đồng cho máy chấm; thân dưới là quy trình cho model.

Bản MÁY-SINH từ qnos-harness (`skills/research-technology/SKILL.md`). Sửa ở đó rồi `make release`.

## Khi nào dùng
User cần bài nghiên cứu có chiều sâu về một sản phẩm hoặc công nghệ. Nếu là báo cáo vận hành từ số liệu sống → skill `write-document`, loại báo cáo vận hành. Nếu là tham luận chiến lược của Giám đốc → workflow `talk-with-slides` của skill `run-workflow`.

## File kèm

| File | Vai |
|---|---|
| `templates/research-article/article.md` | Bộ xương bài markdown chuẩn (C) loại `bao-cao`, 8 mục mềm — chép ra rồi điền, không sửa bản gốc |
| `templates/research-article/article.html` | Bộ xương HTML tự chứa — CSS sẵn, chỗ cắm nội dung và hình |
| `references/visual-language.md` | Ngôn ngữ trực quan: bảng tra cần cho thấy gì thì dùng loại hình nào của skill `diagram-design`, hồ sơ màu `qn-os`, cách nhúng hình vào bài |

## Hai chế độ chạy
- **Mặc định:** dừng duyệt ở HAI chặng — sau Bước 3 (dàn ý) và sau Bước 5 (trước khi xuất HTML). Mỗi chặng hỏi Giám đốc bằng MỘT câu, option đánh số.
- **Chạy thẳng:** user nói "chạy thẳng" / "không cần duyệt" ngay từ đầu → bỏ cả hai điểm dừng, giao trọn gói, Giám đốc soát ở bản cuối.

## Bước 1 — NGUỒN
Nhận chủ đề + tài liệu user đưa (nếu có). Đọc lướt tài liệu đưa sẵn để nắm phạm vi; liệt kê câu hỏi nghiên cứu còn thiếu nguồn trả lời.

## Bước 2 — DIGEST
Chủ đề rộng thì chia thành 3 đến 5 câu hỏi không chồng nhau, mỗi câu giao một agent `researcher` và cho chạy song song trong cùng một lượt; chủ đề hẹp thì giao một agent. Lời giao cho mỗi agent nói rõ câu hỏi của nó và những câu agent khác đang làm, để không tìm trùng. Phiên chính gộp các digest thành một, bỏ ý trùng; hai nguồn mâu thuẫn thì giữ cả hai và ghi vào mục "Khoảng trống".

Việc của mỗi agent `researcher` (hợp đồng 7 mục): trong vault trước, ngoài web sau, chưng thành digest mỗi ý một dòng kèm xuất xứ. Tài liệu user đưa cũng chưng vào digest cùng chuẩn nguồn. Con số chính kèm nguyên văn từ nguồn gốc; trần lượt tra web nằm ở mục 2 của hợp đồng agent. Digest có mục "Khoảng trống" khai câu hỏi chưa có nguồn.

## Bước 3 — DÀN Ý (điểm dừng 1)
Từ digest, dựng dàn ý: chọn mục từ khuôn 8 mục mềm của template (bỏ mục không hợp — bài về sản phẩm cụ thể và bài về lớp công nghệ không cần cùng bộ mục), đề xuất độ dài, và danh sách hình dự kiến (mỗi hình: loại theo `references/visual-language.md` + một câu nó cho thấy gì). Trình Giám đốc duyệt. Sai định hướng chặn ở đây, không để đến bản nháp.

## Bước 4 — VIẾT + VẼ
Giao agent `research-article-writer` (hợp đồng 7 mục): chép bộ xương `templates/research-article/article.md` thành file mới trong `QN OS/00 Notes/04 Research/<chủ đề>/`, viết từ digest + dàn ý đã chốt. Hình vẽ bằng skill `diagram-design` với hồ sơ màu `qn-os`, loại hình tra ở `references/visual-language.md`; mỗi hình xuất thêm file `.svg` đặt cạnh bài. Số liệu gắn link nguồn tại câu; nhận định tách khỏi fact (kỹ thuật take-vs-fact); văn qua các pattern humanizer. File để `status: nháp`.

## Bước 5 — SOÁT (điểm dừng 2)
Hàng rào lint tự chạy sau mỗi lần ghi; lỗi sửa ngay. Tự soát: mọi mục dàn ý có thân bài · mọi số có nguồn · mọi hình có nhãn · tóm tắt tiếng Anh khớp kết luận tiếng Việt. Trình Giám đốc bản nháp; sửa theo góp ý đến khi duyệt.

## Bước 6 — XUẤT HTML
Chép bộ xương `templates/research-article/article.html`, đổ nội dung bài đã duyệt: ruột `<svg>` của mỗi hình dán thẳng vào file HTML, KHÔNG trỏ ra file ảnh ngoài và KHÔNG nhúng thư viện JavaScript nào. File HTML đặt cạnh bài markdown, cùng tên đuôi `.html`. Không mạng vẫn phải mở được và hiện đủ hình; riêng phông chữ được phép nạp từ Google Fonts, mỗi khai báo phông kèm phông dự phòng hệ thống đứng sau (luật đã nới, xem `references/visual-language.md`). User muốn xem nhanh thì đăng thêm artifact — artifact là tùy chọn, file HTML mới là bản chuẩn.

## Xong khi
Dàn ý và bản nháp đã qua duyệt (hoặc chế độ chạy thẳng) · lint máy sạch · bài markdown `status: nháp` nằm ở `00 Notes/04 Research/<chủ đề>/` · file HTML tự chứa mở được khi không có mạng, hình hiển thị đủ (chỉ kiểu chữ được phép đổi) · mọi số liệu truy được về digest.
