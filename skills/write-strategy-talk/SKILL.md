---
name: write-strategy-talk
description: Quy trình viết tham luận / bài trình bày chiến lược của Giám đốc TTCN — vòng nghiên cứu chưng digest có nguồn trước, chốt khung với Giám đốc, rồi thợ strategy-talk-writer viết từ digest. Dùng khi user nói "viết tham luận", "chuẩn bị bài trình bày / phát biểu", "bài cho hội nghị".
vong_nghien_cuu: co
agent_thi_cong: strategy-talk-writer
agent_nghien_cuu: researcher
nap_bat_buoc:
  - GOALS.md
  - "02 Chess Moves (Long-Term Planning)/(C) 00 — Chess Moves Index.md"
gates: [lint_document]
techniques: [take-vs-fact, humanizer-signs-of-ai]
inputs:
  - "digest có nguồn của agent researcher — đầu ra vòng nghiên cứu"
  - "khung bài Giám đốc chốt"
---

# Viết tham luận — nghiên cứu → chốt khung → viết → soát

Skill này đóng khuôn loại việc viết tham luận chiến lược: digest có nguồn đi trước, khung chốt với Giám đốc, thợ viết chỉ viết từ hai nguyên liệu đó. Phần khai frontmatter ở trên là hợp đồng cho máy chấm; thân dưới là quy trình cho model.

Bản MÁY-SINH từ qnos-harness (`skills/write-strategy-talk/SKILL.md`). Sửa ở đó rồi `make release`.

## Khi nào dùng
User cần một tham luận, bài phát biểu, bài trình bày định hướng. Nếu chỉ cần báo cáo số liệu → skill `write-ops-report`. Nếu là văn bản chiến lược nội bộ (Chess Move) → làm trực tiếp với Giám đốc theo luật `02 Chess Moves`.

## Bước 0 — VÒNG NGHIÊN CỨU (bắt buộc, trước mọi thứ)
Giao agent `researcher` câu hỏi nghiên cứu của bài. Kết quả là DIGEST: mỗi ý kèm xuất xứ, tách nhóm trong-vault / ngoài-web, có mục "Khoảng trống". Lưu digest lại (file nháp trong thư mục làm việc của bài) — thợ viết chỉ được viết từ digest này.

## Bước 1 — CHỐT KHUNG với Giám đốc
Nạp `GOALS.md` + Chess Moves Index để neo thông điệp vào chiến lược đã chốt (trục/thang/giai đoạn lấy từ mô hình đã có, cấm tự chế). Đề xuất khung bài (mở → luận điểm → kết) cho Giám đốc duyệt TRƯỚC khi viết thân — một câu hỏi mỗi lượt, option đánh số.

## Bước 2 — VIẾT
Giao agent `strategy-talk-writer` (mang hợp đồng 7 mục) digest + khung đã chốt. Luận điểm nào không có nguồn trong digest → bỏ hoặc đánh dấu "cần kiểm nguồn". File để `status: nháp`.

## Bước 3 — SOÁT
Hàng rào lint tự chạy sau mỗi lần ghi. Văn cho người phải qua skill humanizer trước khi trình Giám đốc chốt; cần đọc lạnh sâu → skill `review-document`. Giám khảo đọc lạnh chấm ba mục (vai trò · xử lý thiếu dữ liệu · căn cứ có phép thử) trên dashboard LLMops sau lượt.

## Xong khi
Digest có nguồn tồn tại · khung đã được Giám đốc chốt · mọi luận điểm truy được nguồn · lint máy sạch · bản humanize xong ở trạng thái nháp chờ Giám đốc.
