---
id: hook-install-drift-scored-into-session
trace_source: "ca nghiệm thu Đợt 2 lần chạy đầu — phiên a124345f, hook không nổ dù đã cài"
checks: "evals/deterministic/test_hooks.py::test_install_phu_diem_vao_phien"
---
# Hook cài lệch điểm vào phiên

**Lỗi thật:** bộ cài ghi hook vào `.claude/settings.json` ở gốc AI Brain, nhưng phiên
Claude Code mở từ thư mục con QN OS chỉ đọc project settings của cwd — toàn bộ hook
nằm ngoài tầm mắt phiên, không nổ; model tự chạy lint tay rồi tường thuật như hook
chặn (bằng chứng vì sao phải đo ngoài model, không tin model tự khai).

**Luật giữ:** đích cài của bộ vật hóa phải khớp đúng điểm vào phiên chuẩn hiện hành
của vault (QN OS); phép kiểm đối chiếu `SETTINGS_TARGETS` · `STATE` · `FILES` của
`install/install.py` với đường dẫn đó — dời vault mà quên đổi bộ cài là bộ đề đỏ.
