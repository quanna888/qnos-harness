# AI Brain — luật cấp project (mọi session)

> File này nạp cho MỌI phiên Claude trong repo AI Brain. Luật chung vault + luật vùng: `QN OS/.claude/rules/` (máy-sinh từ qnos-harness, sửa qua make release); bối cảnh vault: `QN OS/CLAUDE.md`; luật riêng từng project: CLAUDE.md của project đó.

## Trình vấn đề cho Giám đốc quyết định (BẮT BUỘC)

Khi đưa ra vấn đề cần Giám đốc quyết, message phải trình bày ĐỦ 3 phần — thiếu phần nào là chưa được hỏi:

1. **Vấn đề** — hiện tượng cụ thể, chỉ rõ nằm ở FILE nào + mục nào (tên file đầy đủ kèm đường dẫn — chữ cái artifact như B/C/D/H/I gọi tắt chỉ được dùng SAU khi đã nêu tên file đầy đủ trong cùng message).
2. **Nguyên nhân gốc** — vì sao vấn đề tồn tại; truy đến gốc (quyết định nào, thiếu cơ chế nào), không dừng ở triệu chứng.
3. **Các giải pháp đề xuất** — mỗi giải pháp đủ 4 ý:
   - **Nguyên lý áp dụng** — dựa trên nguyên tắc / chuẩn / khung nào (nêu tên nguồn).
   - **Vì sao chọn** — lý do nguyên lý đó khớp ca này.
   - **Hoạt động ra sao** — cơ chế sau khi áp: cái gì đổi, ai/file nào bị ảnh hưởng, vận hành thế nào.
   - **Trade-off** — được gì, mất gì; không có giải pháp nào miễn phí.

   Giải pháp khuyến nghị đặt ĐẦU, ghi rõ "(khuyến nghị)". Mô tả dài / nhiều tầng quan hệ → **visualize** (diagram/widget) thay vì text dài.

Cách hỏi giữ theo giao thức chung: MỘT vấn đề mỗi lần · option đánh số · luôn kèm dòng mời Giám đốc tự gõ nếu không option nào hợp.
