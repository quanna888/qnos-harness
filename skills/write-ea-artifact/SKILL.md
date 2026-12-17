---
name: write-ea-artifact
description: Quy trình sửa / viết một artifact EA của TTCN (thư mục "QN OS/07 EA Artifacts/") theo đúng chuẩn — nạp đúng nguồn trước khi viết, viết theo chuẩn văn bản, để hàng rào lint soát. Dùng khi user muốn tạo/sửa nội dung một artifact EA (A–I, target architecture, factory, knowledge base), hoặc nói "sửa EA", "cập nhật artifact D/B/C…". Không dùng để REVIEW EA (dùng ea-reviewer).
techniques: [togaf]
inputs:
  - "artifact EA đích trong 07 EA Artifacts + yêu cầu sửa của Giám đốc"
nap_bat_buoc:
  - "QN OS/.claude/rules/area-07-ea-artifacts.md (luật vùng khai các nguồn phải tra)"
gates: [lint_document]
---

# Sửa artifact EA — quy trình tra → viết → soát

Skill này đóng khuôn cách sửa một artifact EA cho đúng, không drift. Nó KHÔNG chép lại luật EA — luật sống ở `QN OS/.claude/rules/area-07-ea-artifacts.md`; skill này chỉ bắt đi đúng thứ tự và nạp đúng nguồn.

Bản MÁY-SINH từ qnos-harness (`skills/write-ea-artifact/SKILL.md`). Sửa ở đó rồi `make install`.

## Khi nào dùng
User muốn tạo mới hoặc sửa nội dung một artifact trong `QN OS/07 EA Artifacts/`. Nếu là việc REVIEW (soi chất lượng EA) → dùng agent `ea-reviewer`, không phải skill này.

## Bước 1 — TRA (bắt buộc, trước khi viết)
Đọc trước khi Edit/Write, KHÔNG viết tên/mã từ trí nhớ:
1. `QN OS/.claude/rules/area-07-ea-artifacts.md` — luật EA (phong cách sạch · B vs C · nguồn sự thật · quy trình); nạp tự động khi chạm file EA, đọc lại khi cần tra mục cụ thể.
2. Nguồn sự thật theo việc đang làm (luật EA mục 7): `(C) D — Applications Map.md` (mã hệ + Bộ giải pháp), `QN OS/06 Ontology/entity-names.md` (tên chuẩn), `(C) H — To-be Bank System Landscape.md` (slot to-be).
3. Chính artifact đang sửa (đọc trọn phần liên quan trước khi đổi).

Đây là bước hay bị bỏ nhất — LLMops đã bắt nhiều phiên "sửa EA mà không tra D/entity-names trước". Không bỏ.

## Bước 2 — VIẾT
- Giao cho agent `ea-writer` (mang hợp đồng 7 mục) nếu là ca sửa gọn tự chứa; hoặc viết trực tiếp trong phiên nếu cần bàn khung với Giám đốc.
- Theo chuẩn văn bản (luật `vault-c-file-standard.md` trong `QN OS/.claude/rules/` (nạp tự động)) + luật EA. Đi từng dòng chốt KHUNG với Giám đốc trước khi bóc chi tiết.
- Thay đổi cấu trúc / cấp mã / mapping đơn vị: DỪNG, trình Giám đốc quyết, không tự chốt.

## Bước 3 — SOÁT
- Hàng rào lint tự chạy sau mỗi lần ghi (hook `lint_on_write`): `lint_document` + `lint_ea_artifact`. Lint chặn → sửa ngay rồi ghi lại.
- Cần soát sâu chất lượng EA (ngoài lint máy) → gọi agent `ea-reviewer` (rubric R1–R7 + 10 lăng kính). Cần soát chuẩn văn bản bằng người ngoài cuộc (agent không mang ngữ cảnh của người viết) → skill `review-c-file`.
- Sau lượt làm việc, giám khảo LLM (model đọc vết lượt mà không mang ngữ cảnh của phiên) chấm thêm ba mục (vai trò đúng chất · xử lý khi thiếu dữ liệu · căn cứ có phép thử) trên dashboard LLMops — truy vết điểm ở ô LLM-as-judge.

## Xong khi
Lint máy sạch · khung đã được Giám đốc chốt (nếu đổi cấu trúc) · không còn tên/mã viết từ trí nhớ.
