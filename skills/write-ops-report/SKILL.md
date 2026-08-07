---
name: write-ops-report
description: Quy trình viết báo cáo vận hành / tổng hợp từ dữ liệu sống — xác định nguồn, kéo số trong cùng lượt bằng script có sẵn, viết theo khuôn báo cáo với dòng nguồn từng bảng. Dùng khi user nói "viết báo cáo", "tổng hợp số liệu", "báo cáo tháng / tuần".
vong_nghien_cuu: khong
agent_thi_cong: report-writer
nap_bat_buoc:
  - "CLAUDE.md của project sở hữu báo cáo"
  - "QN OS/99 Templates/(C) Template — Báo cáo.md"
gates: [lint_document]
techniques: [take-vs-fact]
inputs:
  - "số liệu sống kéo trong cùng lượt từ nguồn của project (GSheet · dashboard · kho vết)"
---

# Viết báo cáo — nguồn → kéo → viết → soát

Skill này đóng khuôn loại việc viết báo cáo từ dữ liệu: số chỉ được kéo tươi từ nguồn sống trong cùng lượt, tài liệu trỏ nguồn thay vì chép bảng số chết. Phần khai frontmatter ở trên là hợp đồng cho máy chấm; thân dưới là quy trình cho model. Không có vòng nghiên cứu.

Bản MÁY-SINH từ qnos-harness (`skills/write-ops-report/SKILL.md`). Sửa ở đó rồi `make release`.

## Khi nào dùng
User cần báo cáo vận hành, báo cáo kỳ, tổng hợp số liệu từ nguồn có sẵn. Nếu cần lập luận chiến lược có dẫn chứng ngoài → skill `write-strategy-talk`.

## Bước 1 — NGUỒN
Đọc CLAUDE.md của project sở hữu báo cáo để biết nguồn dữ liệu sống (GSheet · dashboard · kho vết · DB xuất) và script kéo số có sẵn. Project có script thì PHẢI dùng script đó — không tự viết lại đường kéo dữ liệu.

## Bước 2 — KÉO
Giao agent `report-writer` (mang hợp đồng 7 mục). Mọi con số kéo trong CÙNG lượt; số không kéo được thì không xuất hiện — ô thiếu ghi "[nguồn không truy cập được lúc viết]".

## Bước 3 — VIẾT
Tạo mới thì duplicate template `QN OS/99 Templates/(C) Template — Báo cáo.md` (không viết tay từ đầu, không sửa template gốc). Bảng khai khuôn cột trước, đổ dữ liệu sau; mỗi khối số kèm dòng nguồn (link + thời điểm kéo); nhận định tách khỏi số. File để `status: nháp`.

## Bước 4 — SOÁT
Hàng rào lint tự chạy sau mỗi lần ghi; lỗi sửa ngay. Giám khảo đọc lạnh chấm ba mục (vai trò · xử lý thiếu dữ liệu · căn cứ có phép thử) trên dashboard LLMops sau lượt.

## Xong khi
Mọi số truy được về lệnh kéo trong lượt · mọi bảng có dòng nguồn · lint máy sạch · bản nháp chờ Giám đốc duyệt.
