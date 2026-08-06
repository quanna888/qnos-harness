---
id: matcher-sessionstart-theo-nguon
nguon_vet: "ca nghiệm thu Đợt 3 hạng mục 3 — phiên 919df16b, hook load-instincts không nổ"
phep_kiem: "evals/deterministic/test_learning_loop.py::test_manifest_sessionstart_khong_dung_sao"
---
# Matcher SessionStart phải khai theo nguồn mở phiên

**Lỗi thật:** hook nạp instinct khai matcher `"*"` như các hook tool — nhưng sự kiện
SessionStart match theo NGUỒN mở phiên (`startup` / `resume` / `clear`), nên hook nằm
trong settings mà không bao giờ nổ; phiên mới không được tiêm bài học nào.

**Luật giữ:** entry SessionStart trong manifest cài phải khai matcher bằng danh sách
nguồn mở phiên, không dùng `"*"` — phép kiểm soát thẳng manifest của `install/install.py`.
